import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def verify(game=ROOT / "game"):
    data = game / "data"
    catalog = json.loads((data / "catalog.json").read_bytes())
    dolls = json.loads((data / "dolls.json").read_bytes())
    coverage = json.loads((data / "coverage.json").read_bytes())
    assert not coverage["unaccounted"]
    assert (game / "logo.png").is_file()
    actor_ids = {d["id"] for d in dolls}
    assert len(actor_ids) == len(dolls)
    media = {
        p.name for p in (game / "media").iterdir() if p.is_file() and p.stat().st_size
    }
    thumbs = {p.name for p in (game / "thumbs").iterdir() if p.is_file()}
    referenced, thumbnails, ids, texts = set(), set(), set(), 0
    scenes, possible_encounters, gallery_origins = {}, set(), set()
    spine = [
        s["id"]
        for ch in catalog["chapters"]
        if ch["group"] == "main"
        for s in ch["scenes"]
        if not s.get("optional")
    ]
    gates = set(spine)
    previous = ""
    referenced.add(catalog["homeMusic"])
    for c in catalog["chapters"]:
        assert c["group"] in catalog["groups"] and c["scenes"]
        assert not re.search(r"未能归类|自动整理|自动归类|^未知[:：]", c["name"])
        if c.get("owner"):
            assert c["owner"] in actor_ids
        side_previous = ""
        for s in c["scenes"]:
            assert s["title"].strip() and ".txt" not in s["title"]
            assert not s.get("gate") or s["gate"] in gates
            if c["group"] == "main":
                assert s["after"] == previous
                if not s.get("optional"):
                    previous = s["id"]
            elif c["flow"] == "chain":
                assert s["after"] == side_previous
                if not s.get("optional"):
                    side_previous = s["id"]
            scenes[s["id"]] = (c, s)
        scripts = json.loads((data / "stories" / (c["id"] + ".json")).read_bytes())
        assert {s["id"] for s in c["scenes"]} == set(scripts), c["name"]
        assert not ids.intersection(scripts), "Non-unique scene ID"
        ids.update(scripts)
        thumbnails.add(c["cover"])
        for scene_id, events in scripts.items():
            assert events
            for event in events:
                referenced.update(
                    [
                        event.get("bg", ""),
                        event.get("music", ""),
                        *event.get("sounds", []),
                    ]
                )
                referenced.update(s[0] for s in event.get("sprites", []))
                assert set(event.get("met", ())) <= actor_ids
                assert all(
                    not s[4] or s[4] in actor_ids for s in event.get("sprites", ())
                )
                if event.get("voiceActor"):
                    assert event["voiceActor"] in actor_ids
                if not c.get("owner"):
                    possible_encounters.update(event.get("met", ()))
                if event.get("bg"):
                    gallery_origins.add((scene_id, event["bg"]))
                texts += bool(event.get("text"))
                if "choices" in event:
                    assert all(label for _, label in event["choices"])
    for g in catalog["gallery"]:
        assert (g["scene"], g["image"]) in gallery_origins, g
        assert scenes[g["scene"]][0]["id"] == g["chapter"]
        thumbnails.add(g["image"])
    assert possible_encounters == actor_ids, actor_ids - possible_encounters
    costumes = set()
    for d in dolls:
        assert set(d["related"]) <= ids
        assert d["image"] and d["bio"].strip() and d["bioSource"].strip(), d["name"]
        thumbnails.add(d["image"])
        for skin in d["skins"]:
            chapter, scene = scenes[skin["scene"]]
            assert chapter["owner"] == d["id"] and skin["name"] and skin["image"]
            if skin["kind"] == "心智升级":
                assert (
                    chapter["group"] == "upgrading" and scene is chapter["scenes"][-1]
                )
            else:
                assert chapter["group"] == "skin" and scene["costume"] == skin["id"]
            assert skin["id"] not in costumes
            costumes.add(skin["id"])
            referenced.add(skin["image"])
    for target in catalog["aliases"].values():
        assert target in ids
    for name, record in coverage["sources"].items():
        if "scene" in record:
            assert scenes[record["scene"]][0]["id"] == record["chapter"], name
        else:
            assert record["reason"]
            if "alias" in record:
                assert "scene" in coverage["sources"][record["alias"]]
    assert len(coverage["sources"]) == coverage["published"] + len(
        coverage["addedFromCN"]
    )
    assert len(costumes) == catalog["counts"]["skins"]
    assert len(dolls) == catalog["counts"]["dolls"]
    assert len(catalog["gallery"]) == catalog["counts"]["cg"]
    referenced.update(thumbnails)
    referenced.discard("")
    thumbnails.discard("")
    assert not referenced - media, referenced - media
    assert not thumbnails - thumbs, thumbnails - thumbs
    assert (
        len(ids) == catalog["counts"]["scenes"] and texts == catalog["counts"]["lines"]
    )
    print(
        f"Validated {len(ids)} scenes, {texts} lines, {len(referenced)} local assets, "
        f"{len(thumbs)} thumbnails, {len(dolls)} dossiers, {len(costumes)} costumes, "
        f"{len(spine)} required scenes and {len(coverage['sources'])} source records."
    )
    return catalog


if __name__ == "__main__":
    verify()
