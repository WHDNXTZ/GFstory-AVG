"""Build the offline AVG catalog, dialog programs, acquisition links and coverage report."""

import re
from collections import Counter, defaultdict
from pathlib import Path

from arrange_stories import GROUPS, INTERLUDES, arrange, excerpt_title, story_meta
from chronology import addition_dates
from compile_content import (
    CURATED,
    DATA,
    THUMBS,
    compile_script,
    plain,
    resolve,
    thumb,
    write_json,
)
from fetch_content import ROOT, digest, read, script_path
from gallery import ILLUSTRATIONS, INTERFACE_FRAMES
from personnel import Personnel, normalize, write_dossier_sources
from sync_expansion import DB, localized, table

CN_REVISIONS = {
    "-31-3b1-1.txt": {"那怕能接到": "哪怕能接到"},
    "-31-3b6-1.txt": {"也象是鸡蛋": "也像是鸡蛋", "就象是断线": "就像是断线"},
    "-77-a-26.txt": {"总有种一种": "总有一种"},
    "-54-b-4.txt": {},
    "-54-b-5.txt": {},
}


def raw_dialog(path, chars, people, portraits, bgs, audio):
    """CN -79 scripts use named speakers, textures, music and + separated dialog."""
    program, urls = [], []
    for source in path.read_text("utf-8-sig").splitlines():
        cast, marker, text = source.partition("||")
        if not marker:
            continue
        effects, _, line = text.partition(":")
        event = {}
        sprites = []
        for code, variant in re.findall(r"([\w-]+)\((\d+)\)", cast):
            variants = chars.get(code.casefold(), {})
            sprite = variants.get(variant, {}).get("path")
            actor = people.actor(code)
            asset = (resolve("/images/" + sprite) if sprite else "") or portraits.get(
                code.casefold(), ""
            )
            if asset:
                sprites.append([asset, False, "<通讯框>" in cast, False, actor])
        if sprites:
            event["sprites"] = sprites
        speaker = re.search(r"<Speaker>(.*?)</Speaker>", cast)
        if speaker:
            event["speaker"] = plain(speaker[1])
            if speaker_id := people.actor(event["speaker"]):
                event["voiceActor"] = speaker_id
        met = {s[4] for s in sprites} | {people.actor(event.get("speaker", ""))}
        if met - {0}:
            event["met"] = sorted(met - {0})
        if m := re.search(r"<BIN>(\d+)</BIN>", effects):
            if path_name := bgs.get(m[1]):
                url = "/images/" + path_name
                urls.append(url)
                event["bg"] = resolve(url)
            else:
                event["bg"] = ""
        if m := re.search(r"<BGM>([^<]+)</BGM>", effects):
            cue = audio.get(m[1].casefold())
            event["music"] = resolve("/audio/" + cue) if cue else ""
        sounds = [
            resolve("/audio/" + audio[c.lower()])
            for c in re.findall(r"<SE\d>([^<]+)</SE\d>", effects)
            if c.lower() in audio
        ]
        if any(sounds):
            event["sounds"] = [s for s in sounds if s]
        for index, part in enumerate(line.split("+")):
            current = (
                event
                if index == 0
                else {
                    k: v
                    for k, v in event.items()
                    if k in ("speaker", "sprites", "met", "voiceActor")
                }
            )
            program.append(dict(current, text=plain(part)))
    return program, urls


def compile_campaign():
    THUMBS.mkdir(parents=True, exist_ok=True)
    people = Personnel()
    chars = {k.casefold(): v for k, v in read("characters.json").items()}
    portraits = {
        k: resolve("/images/" + r["0"]["path"])
        for k, r in chars.items()
        if r.get("0", {}).get("path")
    }
    dolls = people.build(portraits)
    for n, g in people.guns.items():
        if dolls[n]["image"]:
            # Unresolved cues use the doll's default. Explicit script variants
            # still resolve through the character bank, including story costumes.
            portraits[g["code"].casefold()] = dolls[n]["image"]
    bgs = {**read("backgrounds.json"), **read("cn-extra-backgrounds.json")}
    background_numbers = {"/images/" + url: int(num) for num, url in bgs.items()}
    audio = {k.casefold(): v for k, v in read("audio.json").items()}
    dates = addition_dates()
    chapters, audit, aliases = arrange(dates)
    meta = story_meta()
    gallery, natural_met, count = {}, set(), Counter()
    roster_scenes = defaultdict(list)
    all_programs = {}
    by_id = {c["id"]: c for c in chapters}
    owners = {r["id"]: r["fit_gun"] for r in people.skin_rows}
    skin_chapters = {}

    def add_scene(ch, key, title, program, summary="", optional=False, **extra):
        ident = digest(key)
        if ident in all_programs:
            raise ValueError("Duplicate script " + key)
        scene = {"id": ident, "title": title, "summary": summary, **extra}
        if optional:
            scene["optional"] = True
        ch["scenes"].append(scene)
        all_programs[ident] = program
        for actor in {n for e in program for n in e.get("met", [])}:
            roster_scenes[actor].append(ident)
            if ch["group"] not in ("skin", "upgrading"):
                natural_met.add(actor)
        count["choices"] += sum("choices" in e for e in program)
        count["lines"] += sum(bool(e.get("text")) for e in program)
        return ident

    for ch in chapters:
        ch["scenes"] = []
        ch["cover"] = ""
        for rec in ch.pop("entries"):
            key = rec["key"]
            file = script_path(key)
            if file.exists():
                program, urls, _ = compile_script(
                    file.read_text("utf-8-sig"), portraits, people.actor
                )
            else:
                program, urls = raw_dialog(
                    DB / "asset/avgtxt" / key, chars, people, portraits, bgs, audio
                )
            # A letter filename is not an encounter. Anonymous correspondence only
            # identifies a doll if the actor is actually present or named as speaker.
            for old, new in CN_REVISIONS.get(key, {}).items():
                for event in program:
                    if old in event.get("text", ""):
                        event["text"] = event["text"].replace(old, new)
            if key in ("-54-b-4.txt", "-54-b-5.txt"):
                # The newer scripts repair doubled separators around the effect tags.
                term, bg_id, cue = (
                    ("白衣女人的带领", "412", "avg_footsteps_cave")
                    if "-4." in key
                    else ("格雷坐在办公桌", "470", "avg_20winter_drink_tea")
                )
                target = next(e for e in program if term in e.get("text", ""))
                target["bg"] = resolve("/images/" + bgs[bg_id])
                target["sounds"] = [resolve("/audio/" + audio[cue])]
            title, desc = meta.get(key, ("", ""))
            title = (
                rec["title"] or title or INTERLUDES.get(key) or excerpt_title(program)
            )
            if key.startswith("-56-l4s-"):
                for event in program:
                    if re.fullmatch(r"Plot Point [1-3]\.", event.get("text", "")):
                        event["text"] = title
                        event["speaker"] = "提示"
            desc = rec["summary"] or desc
            if (
                "自动" in desc
                and ("归类" in desc or "整理" in desc)
                or desc.startswith("未能")
            ):
                desc = ""
            if desc in (title, ch["name"]):
                desc = ""
            extra = {"release": rec["release"]} if "release" in rec else {}
            if ch["group"] == "skin":
                skin = int(Path(key).stem)
                owner = owners[skin]
                ch["owner"] = owner
                skin_chapters[owner] = ch
                extra["costume"] = skin
                desc = ""
            elif ch["group"] == "upgrading":
                ch["owner"] = int(Path(key).stem.split("_")[0])
            ident = add_scene(ch, key, title, program, desc, rec["optional"], **extra)
            audit[key]["scene"] = ident
            for url in dict.fromkeys(urls):
                asset = resolve(url)
                stem = Path(url).stem.casefold()
                number = background_numbers.get(url)
                if (
                    not asset
                    or number in INTERFACE_FRAMES
                    or re.search(
                        r"mask|蒙版|showtip|^black|^white$|guide\d|_guide$|square_a",
                        stem,
                    )
                ):
                    continue
                featured = number in ILLUSTRATIONS
                gallery.setdefault(
                    asset,
                    {
                        "image": asset,
                        "title": CURATED.get(stem, title),
                        "featured": featured,
                        "chapter": ch["id"],
                        "scene": ident,
                    },
                )
                if not ch["cover"]:
                    ch["cover"] = asset
                thumb(asset)
        # Label coinciding point events without exposing internal script numbers.
        counts = Counter(s["title"] for s in ch["scenes"])
        repeat = Counter()
        for sc in ch["scenes"]:
            if counts[sc["title"]] > 1:
                repeat[sc["title"]] += 1
                sc["title"] += f" · {repeat[sc['title']]:02d}"

    def new_chapter(group, name, owner=0):
        ch = {
            "id": digest(group + "/" + name),
            "name": name,
            "group": group,
            "release": "",
            "flow": "collection",
            "description": "",
            "cover": "",
            "scenes": [],
        }
        if owner:
            ch["owner"] = owner
        chapters.append(ch)
        by_id[ch["id"]] = ch
        return ch

    original_skin = {
        s["costume"]: s["id"] for ch in skin_chapters.values() for s in ch["scenes"]
    }
    upgrades = {ch.get("owner"): ch for ch in chapters if ch["group"] == "upgrading"}
    for row in table("stc/skin"):
        n, skin = row["fit_gun"], row["id"]
        is_mod = n >= 20000
        if is_mod:
            n -= 20000
        if n not in dolls:
            continue
        doll = dolls[n]
        art = people.art.get(f"{n}/{skin}", {}).get("image", "")
        if not art:
            raise ValueError(f"Missing costume {n}/{skin}")
        label = people.skin_labels[row["name"]]
        # CN labels concatenate the localized doll name, a hyphen and the costume title.
        name = next(
            (
                label[i + 1 :]
                for i, c in enumerate(label)
                if c == "-" and normalize(label[:i]) == normalize(doll["name"])
            ),
            label,
        )
        if is_mod:
            if n not in upgrades:
                raise ValueError(f"Missing neural upgrade {n}")
            name = "心智升级"
            scene = upgrades[n]["scenes"][-1]["id"]
            kind = "心智升级"
        elif skin in original_skin:
            scene = original_skin[skin]
            kind = "装扮故事"
        else:
            ch = skin_chapters.get(n)
            if not ch:
                ch = new_chapter("skin", doll["name"], n)
                skin_chapters[n] = ch
            lines = list(
                dict.fromkeys(
                    localized(people.skin_labels.get(row[k]))
                    for k in ("dialog", "note")
                )
            )
            program = [
                {
                    "speaker": doll["name"],
                    "sprites": [[doll["image"], False, False, False, n]],
                    "met": [n],
                    "text": line,
                }
                for line in lines
                if line and line not in ("无", "暂无")
            ]
            if not program:
                raise ValueError(f"Missing costume text {skin}")
            scene = add_scene(ch, f"wardrobe/{skin}", name, program, costume=skin)
            kind = "装扮寄语"
        doll["skins"].append(
            {"id": skin, "name": name, "kind": kind, "scene": scene, "image": art}
        )
    # Only dolls with no independently readable encounter get a base conversation.
    # Each uses their actual recruitment/dorm lines at their CN release milestone.
    reception = None
    for n, doll in dolls.items():
        if n not in natural_met:
            if not reception:
                reception = new_chapter("encounter", "报到室")
            voice = people.voices.get(normalize(people.guns[n]["code"]), {})
            lines = list(
                dict.fromkeys(
                    [doll["quote"], voice.get("HELLO"), voice.get("DIALOGUE1")]
                )
            )
            if not any(lines):
                raise ValueError(f"Missing first encounter {n}")
            add_scene(
                reception,
                f"reception/{n}",
                doll["name"],
                [
                    {
                        "speaker": doll["name"],
                        "text": line,
                        "met": [n],
                        "sprites": [[doll["image"], False, False, False, n]],
                    }
                    for line in lines
                    if line
                ],
                release=doll["release"],
            )
        doll["related"] = roster_scenes[n]
    chapters = [ch for ch in chapters if ch["scenes"]]
    # Allocate a linear spine and date-gated side chapters. Optional vignettes and
    # alternate routes never become prerequisites for unrelated chapters.
    milestones = []
    previous = ""
    for ch in chapters:
        if ch["group"] != "main":
            continue
        for s in ch["scenes"]:
            s["after"] = previous
            if not s.get("optional"):
                previous = s["id"]
        milestones.append((ch["release"], previous))

    def gate(date):
        if len(date) == 7:
            date += "-31"
        if date <= milestones[0][0]:
            return milestones[0][1]
        return next(
            (last for when, last in reversed(milestones) if when and when <= date),
            milestones[0][1],
        )

    era_by_end = {last: i for i, (_date, last) in enumerate(milestones)}
    for ch in chapters:
        if ch["group"] == "main":
            ch["era"] = 2 * next(
                i
                for i, (_d, last) in enumerate(milestones)
                if any(s["id"] == last for s in ch["scenes"])
            )
            for s in ch["scenes"]:
                if s.get("optional") and s.get("release"):
                    s["gate"] = gate(s["release"])
        else:
            ch["era"] = 2 * era_by_end[gate(ch["release"] or "2016-05-20")] + 1
            previous = ""
            for s in ch["scenes"]:
                s["gate"] = (
                    gate(s.get("release") or ch["release"] or "2016-05-20")
                    if ch["group"] != "skin"
                    else ""
                )
                if ch["flow"] == "chain":
                    s["after"] = previous
                    if not s.get("optional"):
                        previous = s["id"]
        write_json(
            DATA / "stories" / (ch["id"] + ".json"),
            {s["id"]: all_programs[s["id"]] for s in ch["scenes"]},
        )
    category_order = list(GROUPS)
    chapters.sort(
        key=lambda ch: (
            category_order.index(ch["group"]),
            ch["release"] if ch["group"] in ("event", "colab", "bonding") else "",
            ch.get("owner", 0) if ch["group"] in ("upgrading", "skin") else 0,
        )
    )
    # Keep source snapshots outside the installed content; obsolete v1 bundles aren't packaged.
    count.update(
        scenes=len(all_programs),
        chapters=len(chapters),
        cg=len(gallery),
        featured=sum(g["featured"] for g in gallery.values()),
        dolls=len(dolls),
        portraits=sum(bool(d["image"]) for d in dolls.values()),
        skins=sum(len(d["skins"]) for d in dolls.values()),
    )
    write_json(
        DATA / "catalog.json",
        {
            "version": 2,
            "groups": GROUPS,
            "chapters": chapters,
            "gallery": list(gallery.values()),
            "heroes": [],
            "aliases": aliases,
            "counts": count,
            "homeMusic": resolve("/audio/" + audio["bgm_home"]),
        },
    )
    write_json(DATA / "dolls.json", list(dolls.values()))
    write_dossier_sources(ROOT / "docs/dossier-sources.md", dolls.values())
    raw = {
        p.relative_to(DB / "asset/avgtxt").as_posix().casefold()
        for p in (DB / "asset/avgtxt").rglob("*.txt")
    }
    published = set(read("stories.json"))
    report = {
        "revision": "c6c763ca71e6f8450232fbd30e26900c51d2c09b",
        "snapshotDate": "2026-11-19",
        "published": len(published),
        "rawCN": len(raw),
        "addedFromCN": sorted(raw - published),
        "updatedCN": list(CN_REVISIONS),
        "unaccounted": sorted((published | raw) - audit.keys()),
        "sources": audit,
    }
    if report["unaccounted"]:
        raise ValueError(report["unaccounted"])
    write_json(DATA / "coverage.json", report)
    print(
        dict(count),
        "natural encounters",
        len(natural_met),
        "audit exceptions",
        sum("reason" in v for v in audit.values()),
        flush=True,
    )


if __name__ == "__main__":
    compile_campaign()
