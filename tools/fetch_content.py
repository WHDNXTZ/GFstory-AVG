"""Materialize gfStory's published chapter tree and its referenced assets for offline builds."""

from __future__ import annotations

import argparse
import hashlib
import io
import json
import threading
import time
from collections import Counter
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path, PurePosixPath
from urllib.parse import quote

import requests
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
CACHE = ROOT / ".build"
INDEX = CACHE / "index"
SCRIPTS = CACHE / "scripts"
MEDIA = ROOT / "game" / "media"
SITE = "https://gfstory.pages.dev/"
DATABASE = "https://raw.githubusercontent.com/gf-data-tools/gf-data-ch/bb7d32bf0c3a13698a8b3959ef4d07ca11a63e6b/"
INDEX_URLS = {
    "chapters.json": SITE + "stories/chapters.json",
    "stories.json": SITE + "stories/stories.json",
    "characters.json": SITE + "images/characters.json",
    "backgrounds.json": SITE + "images/backgrounds.json",
    "audio.json": SITE + "audio/audio.json",
    "guns.json": DATABASE + "stc/gun.json",
    "gun-text.txt": DATABASE + "asset/table/gun.txt",
    "org.json": DATABASE + "stc/organization.json",
    "org-text.txt": DATABASE + "asset/table/organization.txt",
}
local = threading.local()
# Some dialogue cues use an older name or an alternate prefix for the same effect.
AUDIO_ALIASES = {
    "avg_division_camera": "AVG_The_Division_Camera",
    "avg_division_flare_gun": "AVG_The_Division_Flare_Gun",
    "avg_the_division_grenade_explosion": "BT_The_Division_Grenade_Explosion",
    "gunfire": "AVG_Gunfire",
}


def fetch(url):
    if not hasattr(local, "session"):
        local.session = requests.Session()
        local.session.headers["User-Agent"] = "GFStory-Offline-Archive/1.0"
    for attempt in range(4):
        try:
            response = local.session.get(url, timeout=(12, 45))
            if response.status_code in (404, 410):
                return b""
            response.raise_for_status()
            if (
                response.content.lstrip()[:15]
                .lower()
                .startswith((b"<!doctype html", b"<html"))
            ):
                return b""
            return response.content
        except requests.RequestException:
            if attempt == 3:
                raise
            time.sleep(1.5 * (attempt + 1))


def read(name):
    return json.loads((INDEX / name).read_bytes())


def digest(key):
    return hashlib.sha256(key.encode("utf-8")).hexdigest()[:20]


def media_name(url):
    return digest(url) + (".m4a" if url.startswith("/audio/") else ".webp")


def base_portrait_keys(gun):
    # gfStory's M16A1/0 is costume 4506. The original AR Team art lives in M16/0.
    if gun["id"] == 54:
        return ("m16",)
    fallback = {56: "sopii", 106: "fal"}.get(gun["id"], "")
    return (gun["code"].casefold(), gun["en_name"].casefold(), fallback)


def chapter_files():
    return list(
        dict.fromkeys(
            f if isinstance(f, str) else f[0]
            for chapters in read("chapters.json").values()
            for ch in chapters
            for s in ch["stories"]
            for f in s["files"]
        )
    )


def script_path(key):
    return SCRIPTS / (digest(key) + ".txt")


def resources(script):
    urls = set()
    for line in script.splitlines()[:6]:
        for function in ("defineCharacters", "preloadResources"):
            prefix = "extern." + function + "("
            if line.startswith(prefix) and line.endswith(")"):
                payload = json.loads(json.loads(line[len(prefix) : -1]))
                if function == "defineCharacters":
                    urls.update(
                        s["url"] for c in payload for s in c["sprites"] if s.get("url")
                    )
                else:
                    urls.update(payload)
    return urls


def fetch_script(key):
    path = script_path(key)
    if not path.exists():
        data = fetch(SITE + "stories/" + quote(key, safe="/"))
        if not data or b"extern.defineCharacters(" not in data[:1000]:
            return key, set(), "upstream-missing"
        path.write_bytes(data)
    return key, resources(path.read_text(encoding="utf-8-sig")), "ok"


def fetch_media(url):
    path = MEDIA / media_name(url)
    if path.is_file():
        return "ok"
    if not url.startswith(("/audio/", "/images/")) or ".." in PurePosixPath(url).parts:
        raise ValueError("Unknown asset path " + url)
    data = fetch(SITE + quote(url.lstrip("/"), safe="/"))
    if not data:
        return "upstream-missing"
    tmp = path.with_suffix(".part")
    if url.startswith("/images/"):
        with Image.open(io.BytesIO(data)) as original:
            im = original.convert("RGBA")
            if not url.startswith("/images/background/"):
                bounds = im.getchannel("A").getbbox()
                if bounds:
                    im = im.crop(bounds)
            im.thumbnail(
                (1920, 1080) if url.startswith("/images/background/") else (1200, 1350),
                Image.Resampling.LANCZOS,
            )
            im.save(tmp, "WEBP", quality=84, method=3)
    else:
        if data[4:8] != b"ftyp":
            return "upstream-missing"
        tmp.write_bytes(data)
    tmp.replace(path)
    return "ok"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--workers", type=int, default=10)
    args = parser.parse_args()
    for directory in (INDEX, SCRIPTS, MEDIA):
        directory.mkdir(parents=True, exist_ok=True)
    for name, url in INDEX_URLS.items():
        path = INDEX / name
        if not path.exists():
            data = fetch(url)
            if not data:
                raise RuntimeError("Missing index: " + name)
            path.write_bytes(data)
    characters = {k.casefold(): v for k, v in read("characters.json").items()}
    requested, pending = set(), {}
    failures = {}
    counts = Counter()
    with (
        ThreadPoolExecutor(args.workers) as texts,
        ThreadPoolExecutor(args.workers) as media,
    ):

        def queue(url):
            if url and url not in requested:
                requested.add(url)
                pending[media.submit(fetch_media, url)] = url

        bgs = read("backgrounds.json")
        audio = read("audio.json")
        for alias in AUDIO_ALIASES.values():
            queue("/audio/" + audio[alias])
        for i in (17, 30, 36, 37, 38, 4, 1, 8, 20, 24, 25, 52, 70):
            if bgs.get(str(i)):
                queue("/images/" + bgs[str(i)])
        guns = read("guns.json")
        for g in sorted(guns, key=lambda gun: int(gun["id"]) != 55):
            if 0 < int(g["id"]) < 1000:
                portrait = next(
                    (
                        slot["path"]
                        for key in base_portrait_keys(g)
                        if (slot := characters.get(key, {}).get("0", {})).get("path")
                    ),
                    "",
                )
                if portrait:
                    queue("/images/" + portrait)
        jobs = {texts.submit(fetch_script, k): k for k in chapter_files()}
        for n, future in enumerate(as_completed(jobs), 1):
            key = jobs[future]
            try:
                _, urls, status = future.result()
                if status != "ok":
                    failures["stories/" + key] = status
                for url in sorted(urls):
                    queue(url)
            except Exception as e:
                failures["stories/" + key] = str(e)
            if n % 300 == 0 or n == len(jobs):
                print(
                    f"Scripts {n}/{len(jobs)}; queued art/audio {len(requested)}",
                    flush=True,
                )
        for n, future in enumerate(as_completed(pending), 1):
            url = pending[future]
            try:
                status = future.result()
                counts[status] += 1
                if status != "ok":
                    failures[url] = status
            except Exception as e:
                failures[url] = str(e)
            if n % 300 == 0 or n == len(pending):
                print(f"Media {n}/{len(pending)}; {dict(counts)}", flush=True)
    (CACHE / "fetch-report.json").write_text(
        json.dumps(failures, ensure_ascii=False, indent=2), "utf-8"
    )
    print(
        f"{len(failures)} missing or failed entries; see .build/fetch-report.json",
        flush=True,
    )
    if any(message != "upstream-missing" for message in failures.values()):
        raise SystemExit(1)


if __name__ == "__main__":
    main()
