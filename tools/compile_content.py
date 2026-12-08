"""Compile the published gfStory dialogue markup into local, inert reading data."""

import html
import json
import re
from functools import lru_cache
from pathlib import Path

from PIL import Image
from fetch_content import (
    AUDIO_ALIASES,
    MEDIA,
    ROOT,
    media_name,
    read,
)

DATA = ROOT / "game" / "data"
THUMBS = ROOT / "game" / "thumbs"
TYPES = {1: "HG", 2: "SMG", 3: "RF", 4: "AR", 5: "MG", 6: "SG"}
TEAMS = {"team_ar": "AR 小队", "team_404": "404 小队", "team_defy": "忤逆小队"}
NOTES = {
    55: [
        "M4A1 是 AR 小队的队长。离开实验室后，她要学会自己作决定，也要承担每个决定给同伴带来的后果。",
        "M4A1/Story",
    ],
    54: [
        "AR 小队中经验丰富的前辈。M4A1 刚担任队长时，M16A1 陪她建立起指挥同伴的信心。",
        "M16A1/Story",
    ],
    56: [
        "SOP II 喜欢摆弄机械，也会亲手制作小玩偶。在同伴面前，她对 AR 小队的感情一向直率。",
        "M4_SOPMOD_II/Story",
    ],
    57: [
        "ST AR-15 是 AR 小队的初始成员。保护 M4A1 的使命，贯穿了她与队友相处的日子。",
        "AR_Team",
    ],
    143: [
        "RO635 在初始四名成员之后加入 AR 小队。与 SOP II 一同度过的日子，使她们成为彼此格外信任的伙伴。",
        "RO635/Story",
    ],
}
CURATED = {
    "掐脖子": "最后通牒",
    "打海猫": "对峙",
    "打海猫2": "逼近",
    "m16开枪": "援手",
    "室内战斗": "突围",
    "antirain": "AR 小队",
    "storycg5": "包围圈",
    "404": "404 小队",
    "6cg-m4": "废墟中的 M4A1",
    "cg8-1": "废墟中的敬礼",
    "cg.2-6": "暗处的身影",
    "单挑": "交锋",
    "sfs": "铁血工造",
}
TAG = re.compile(r":([a-z]+)\[([^\]]*)\]\s*")
WHEN = re.compile(r"^\x60branch == 0 or branch == (\d+)\x60\s*")
CHOICE = re.compile(r"^\s*\x60branch = (\d+)\x60\s*$")


def write_json(file, data):
    file.parent.mkdir(parents=True, exist_ok=True)
    file.write_text(
        json.dumps(data, ensure_ascii=False, separators=(",", ":")), "utf-8"
    )


def plain(value):
    value = re.sub(r"<br\s*/?>|</p>\s*<p>", "\n", str(value), flags=re.I)
    return html.unescape(re.sub(r"<[^>]*>", "", value)).strip()


def safe_asset(url):
    if not url:
        return ""
    direct = media_name(url)
    return direct if (MEDIA / direct).is_file() else ""


@lru_cache(None)
def audio_by_name():
    return {k.casefold(): "/audio/" + v for k, v in read("audio.json").items()}


@lru_cache(None)
def resolve(url):
    name = safe_asset(url)
    if not name and url.startswith("/audio/"):
        stem = re.sub(r"<[^>]*>", "", Path(url).stem).casefold()
        stem = AUDIO_ALIASES.get(stem, stem).casefold()
        name = safe_asset(audio_by_name().get(stem, ""))
    return name


def compile_script(raw, portraits, actor_id=lambda name: 0):
    lines = raw.splitlines()
    cast = {}
    for line in lines[:4]:
        if line.startswith("extern.defineCharacters("):
            for char in json.loads(json.loads(line.split("(", 1)[1][:-1])):
                key = char["name"].casefold()
                for sprite in char["sprites"]:
                    path = resolve(sprite["url"]) or portraits.get(key, "")
                    cast[f"{key}/{sprite['name']}"] = path
    program, pending, choices, appearances = [], {}, [], set()
    bg_urls = []

    def flush_choices():
        if choices:
            program.append({"choices": list(choices)})
            choices.clear()

    for line in lines:
        if not line.strip() or line.startswith(("extern.", "\x60\x60\x60")):
            continue
        if line.startswith("- "):
            choices.append([len(choices) + 1, plain(line[2:]) or "……"])
            continue
        assign = CHOICE.match(line)
        if assign and choices and line.startswith(" "):
            choices[-1][0] = int(assign[1])
            continue
        flush_choices()
        if assign:
            program.append({"set": int(assign[1])})
            continue
        match = WHEN.match(line)
        if match:
            line = line[match.end() :]
        tags = {}
        while m := TAG.match(line):
            tags[m[1]] = m[2]
            line = line[m.end() :]
        if "background" in tags or "audio" in tags or "se" in tags:
            url = line.strip().replace("\\", "")
            if "background" in tags:
                pending["bg"] = resolve(url)
                bg_urls.append(url)
            if "audio" in tags:
                cue = Path(url).stem.casefold()
                if cue in {"bgm_pause", "bgm_unpause"}:
                    pending["pauseMusic"] = cue == "bgm_pause"
                else:
                    pending["music"] = "" if cue == "bgm_empty" else resolve(url)
            if "se" in tags and (asset := resolve(url)):
                pending.setdefault("sounds", []).append(asset)
            if tags.get("classes"):
                pending.setdefault("flags", []).extend(tags["classes"].split())
            continue
        event, pending = pending, {}
        if match:
            event["when"] = int(match[1])
        if tags.get("classes"):
            event.setdefault("flags", []).extend(tags["classes"].split())
        if tags.get("narrator"):
            event["speaker"] = plain(tags["narrator"])
        event["text"] = plain(line)
        sprites, met = [], set()
        speaker_id = actor_id(event.get("speaker", ""))
        if speaker_id:
            met.add(speaker_id)
            event["voiceActor"] = speaker_id
        for desc in tags.get("sprites", "").split("|"):
            parts = desc.split("/", 2)
            if len(parts) < 2 or not parts[0]:
                continue
            char = parts[0].casefold()
            appearances.add(char)
            actor = actor_id(char)
            asset = cast.get(f"{char}/{parts[1]}", "") or portraits.get(char, "")
            if asset:
                effects = parts[2].split(",") if len(parts) > 2 else []
                if actor and "stealth" not in effects:
                    met.add(actor)
                remote = f"{parts[0]}/{parts[1]}" in tags.get("remote", "").split("|")
                sprites.append(
                    [
                        asset,
                        "同时置暗" in effects or "暗" in effects,
                        remote,
                        "stealth" in effects,
                        actor,
                    ]
                )
        if sprites:
            event["sprites"] = sprites
        if met:
            event["met"] = sorted(met)
        event["text"] = event["text"].replace("//n", "\n").replace("//c", "，")
        program.append(event)
    flush_choices()
    if pending:
        program.append({**pending, "text": ""})
    return program, bg_urls, appearances


def thumb(asset, portrait=False):
    if not asset:
        return ""
    dest = THUMBS / asset
    if dest.exists():
        return asset
    with Image.open(MEDIA / asset) as source:
        im = source.convert("RGBA")
        w, h = im.size
        if portrait:
            # Center the card crop on the upper silhouette, including off-center poses.
            probe = (
                im.getchannel("A")
                .crop((0, 0, w, max(1, int(h * 0.31))))
                .resize((100, 1))
            )
            weights = list(probe.getdata())
            center = (
                w
                * sum((i + 0.5) * a for i, a in enumerate(weights))
                / (100 * (sum(weights) or 1))
            )
            height = min(h, max(int(h * 0.49), int(w * 0.38)))
            width = min(w, int(height * 1.38))
            left = max(0, min(w - width, int(center - width / 2)))
            im = im.crop((left, 0, left + width, height))
        im.thumbnail((480, 320), Image.Resampling.LANCZOS)
        im.save(dest, "WEBP", quality=78, method=3)
    return asset


if __name__ == "__main__":
    from build_campaign import compile_campaign

    compile_campaign()
