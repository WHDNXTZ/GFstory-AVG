"""Cache dated CN tables, official branding, and matched costume art for the offline build."""

import io
import json
import subprocess
from concurrent.futures import ThreadPoolExecutor

import requests
from PIL import Image
from fetch_content import CACHE, INDEX, MEDIA, ROOT, digest, fetch, read
from compile_content import resolve, write_json

DB = CACHE / "gf-data"
REV = "c6c763ca71e6f8450232fbd30e26900c51d2c09b"
ART_REV = (
    (INDEX / "griffin-revision.txt").read_text().strip()
    if (INDEX / "griffin-revision.txt").exists()
    else "c4aba36b7d2d8d6da08dfb11f5d805d57658deb1"
)
ART = (
    f"https://raw.githubusercontent.com/steve1316/gfl-archive-assets/{ART_REV}/tdolls/"
)
LOGO = "https://gf-cn.cdn.sunborngame.com/website/img_web/logo.png"
API = "https://gf-ogas.wiki/api.php"


def prepare_inputs():
    if not DB.exists():
        subprocess.run(
            [
                "git",
                "clone",
                "--filter=blob:none",
                "--no-checkout",
                "https://github.com/gf-data-tools/gf-data-ch.git",
                str(DB),
            ],
            check=True,
        )
        paths = [
            "/asset/avgtxt/",
            "/asset/profilesconfig/charactervoice.txt",
            "/asset/profilesconfig/newcharactervoice.txt",
        ]
        for name in ("gun", "skin", "organization", "mission", "story_util"):
            paths.extend([f"/stc/{name}.json", f"/asset/table/{name}.txt"])
        subprocess.run(
            ["git", "-C", str(DB), "sparse-checkout", "set", "--no-cone", *paths],
            check=True,
        )
        subprocess.run(["git", "-C", str(DB), "checkout", "--detach", REV], check=True)
    head = subprocess.check_output(
        ["git", "-C", str(DB), "rev-parse", "HEAD"], text=True
    ).strip()
    if head != REV:
        raise RuntimeError(
            f"{DB} must use the documented snapshot {REV}. Current HEAD: {head}"
        )
    shallow = subprocess.check_output(
        ["git", "-C", str(DB), "rev-parse", "--is-shallow-repository"], text=True
    ).strip()
    if shallow == "true":
        subprocess.run(
            ["git", "-C", str(DB), "fetch", "--unshallow", "origin"], check=True
        )
    manifest = INDEX / "griffin-manifest.json"
    if not manifest.is_file():
        manifest.write_bytes(
            fetch(ART.removesuffix("tdolls/") + "assets-manifest.json")
        )


def base_portrait(gun, portraits):
    alias = {54: "m16", 56: "sopii", 106: "fal"}.get(gun["id"], "")
    return next(
        (
            portraits[k]
            for k in (gun["code"].casefold(), gun["en_name"].casefold(), alias)
            if portraits.get(k)
        ),
        "",
    )


def table(name):
    return json.loads((DB / (name + ".json")).read_bytes())


def labels(name):
    return dict(
        line.split(",", 1)
        for line in (DB / f"asset/table/{name}.txt").read_text("utf-8-sig").splitlines()
        if "," in line
    )


def localized(value):
    return str(value or "").replace("//c", "，").replace("//n", "\n").strip()


def wiki(params):
    response = requests.get(API, params={"format": "json", **params}, timeout=(10, 30))
    response.raise_for_status()
    return response.json()


def wiki_file(names):
    result = wiki(
        {
            "action": "query",
            "titles": "|".join("File:" + n for n in names),
            "prop": "imageinfo",
            "iiprop": "url",
        }
    )
    return next(
        (
            x["imageinfo"][0]["url"]
            for x in result["query"]["pages"].values()
            if "imageinfo" in x
        ),
        "",
    )


def store_art(url):
    target = digest(url) + ".webp"
    path = MEDIA / target
    if not path.exists():
        buf = fetch(url)
        if not buf:
            return ""
        with Image.open(io.BytesIO(buf)) as image:
            im = image.convert("RGBA")
            bounds = im.getchannel("A").getbbox()
            if bounds:
                im = im.crop(bounds)
            im.thumbnail((1000, 1150), Image.Resampling.LANCZOS)
            temp = path.with_suffix(".part")
            im.save(temp, "WEBP", quality=81, method=3)
            temp.replace(path)
    return target


def main():
    prepare_inputs()
    logo = ROOT / "game/logo.png"
    if not logo.exists():
        logo.write_bytes(fetch(LOGO))
    guns = {g["id"]: g for g in table("stc/gun") if 0 < g["id"] < 2000}
    manifest = read("griffin-manifest.json")["dolls"]
    jobs = []
    for row in table("stc/skin"):
        owner, skin = row["fit_gun"], row["id"]
        if owner not in guns or row["is_hidden"] == 2:
            continue
        jobs.append((owner, skin))
    portraits = {
        k.casefold(): resolve("/images/" + v["0"]["path"])
        for k, v in read("characters.json").items()
        if v.get("0", {}).get("path")
    }
    existing = (
        read("supplemental-portraits.json")
        if (INDEX / "supplemental-portraits.json").is_file()
        else {}
    )
    jobs += [
        (n, 0)
        for n, gun in guns.items()
        if not base_portrait(gun, portraits) and str(n) not in existing
    ]
    index_path = INDEX / "costume-art.json"
    index = json.loads(index_path.read_bytes()) if index_path.exists() else {}

    def supply(job):
        owner, skin = job
        key = f"{owner}/{skin}"
        if key in index and (MEDIA / index[key]["image"]).is_file():
            return key, index[key]
        doll = manifest.get(str(owner), {})
        if (
            skin
            and "full" in doll.get("skins", {}).get(str(skin), {}).get("images", [])
        ) or (not skin and "full" in doll.get("normal", {}).get("images", [])):
            url = ART + str(owner) + (f"/skins/{skin}" if skin else "") + "/full.webp"
        else:
            stem = guns[owner]["code"] + ("_" + str(skin) if skin else "")
            url = wiki_file(
                ["pic_" + stem + ext for ext in (".png", "_x2048.png", ".webp")]
            )
        image = store_art(url) if url else ""
        return key, {"image": image, "url": url} if image else None

    def retry(job):
        try:
            return supply(job)
        except (requests.RequestException, OSError, ValueError) as error:
            print("retry on next run", job, str(error)[:100], flush=True)
            return f"{job[0]}/{job[1]}", None

    with ThreadPoolExecutor(9) as pool:
        for i, (key, obj) in enumerate(pool.map(retry, jobs), 1):
            if obj:
                index[key] = obj
            if i % 80 == 0:
                write_json(index_path, index)
                print(i, "/", len(jobs), flush=True)
    write_json(index_path, index)
    print(
        "unresolved",
        [job for job in jobs if f"{job[0]}/{job[1]}" not in index],
        flush=True,
    )


if __name__ == "__main__":
    main()
