"""Read regular PC texture bundles listed by gfStory's public resource index."""

import hashlib
import sys
from concurrent.futures import ThreadPoolExecutor

from PIL import Image
from sync_expansion import (
    ART,
    CACHE,
    DB,
    INDEX,
    MEDIA,
    REV,
    digest,
    fetch,
    read,
    store_art,
    table,
    write_json,
)
from fetch_content import media_name


def main():
    sys.path.insert(0, str(CACHE / "tools/unity-reader"))
    import UnityPy

    if not (INDEX / "cn-resources.json").is_file():
        (INDEX / "cn-resources.json").write_bytes(
            fetch(
                f"https://raw.githubusercontent.com/gf-data-tools/gf-data-ch/{REV}/resdata_no_hash.json"
            )
        )
    resources = read("cn-resources.json")
    bundles = {
        b["assetBundleName"]: b
        for key in ("BaseAssetBundles", "AddAssetBundles", "passivityAssetBundles")
        for b in resources[key]
    }
    guns = {g["id"]: g for g in table("stc/gun")}
    index = read("costume-art.json")

    def supply(job):
        gun, skin, code, mod = job
        key = f"{gun}/{skin}"
        if index.get(key) and (MEDIA / index[key]["image"]).is_file():
            return key, index[key]
        if mod:
            url = ART + str(gun) + "/mod/full.webp"
            image = store_art(url)
            if image:
                return key, {"url": url, "image": image}
        bundle = bundles["character_" + code.casefold()]
        url = resources["resUrl"].replace("http:", "https:") + bundle["resname"] + ".ab"
        cache = CACHE / "art-bundles" / (bundle["assetBundleName"] + ".ab")
        cache.parent.mkdir(exist_ok=True)
        if not cache.exists():
            cache.write_bytes(fetch(url))
        data = cache.read_bytes()
        if (
            len(data) != bundle["sizeOriginal"]
            or hashlib.sha1(data).hexdigest()
            != bundle["fileHash"].replace("-", "").lower()
        ):
            raise ValueError("Resource mismatch: " + code)
        env = UnityPy.load(data)
        pics = {}
        for obj in env.objects:
            if obj.type.name == "Texture2D":
                tex = obj.read()
                pics[tex.m_Name.casefold()] = tex
        stem = "pic_" + code.casefold()
        tex = pics.get(stem)
        if tex is None:
            raise RuntimeError((code, list(pics)))
        im = tex.image.convert("RGBA")
        alpha = pics.get(stem + "_alpha") or pics.get(stem + "_a")
        if alpha:
            im.putalpha(alpha.image.convert("L").resize(im.size))
        bounds = im.getchannel("A").getbbox()
        if bounds:
            im = im.crop(bounds)
        im.thumbnail((1000, 1150), Image.Resampling.LANCZOS)
        name = digest(url) + ".webp"
        im.save(MEDIA / name, "WEBP", quality=83, method=3)
        return key, {"url": url, "image": name}

    jobs = []
    for r in table("stc/skin"):
        owner, skin = r["fit_gun"], r["id"]
        if 20000 < owner < 22000:
            jobs.append((owner - 20000, skin, guns[owner]["code"], True))
        elif 0 < owner < 2000 and f"{owner}/{skin}" not in index:
            jobs.append((owner, skin, guns[owner]["code"] + "_" + str(skin), False))
    jobs.extend((n, 0, guns[n]["code"], False) for n in (424, 425))
    with ThreadPoolExecutor(5) as pool:
        for key, data in pool.map(supply, jobs):
            index[key] = data
    write_json(INDEX / "costume-art.json", index)
    # -79 is newer than gfStory's background index. Use the client profile's exact key.
    stem = (
        (DB / "asset/avgtxt/profiles.txt")
        .read_text("utf-8-sig")
        .splitlines()[905]
        .strip()
    )
    logical = "background/" + stem + ".png"
    dest = MEDIA / media_name("/images/" + logical)
    if not dest.exists():
        b = next(
            b
            for b in bundles.values()
            if any(
                a["resName"].casefold() == stem.casefold() + ".png"
                for a in b["assetAllRes"]
            )
        )
        url = resources["resUrl"].replace("http:", "https:") + b["resname"] + ".ab"
        blob = fetch(url)
        if hashlib.sha1(blob).hexdigest() != b["fileHash"].replace("-", "").lower():
            raise ValueError("Scene image bundle mismatch")
        env = UnityPy.load(blob)
        obj = next(
            o.read()
            for o in env.objects
            if o.type.name in ("Texture2D", "Sprite")
            and o.peek_name().casefold() == stem.casefold()
        )
        im = obj.image.convert("RGB")
        im.thumbnail((1920, 1080), Image.Resampling.LANCZOS)
        im.save(dest, "WEBP", quality=86, method=3)
    write_json(INDEX / "cn-extra-backgrounds.json", {"905": logical})
    print("Resolved art:", len(index))


if __name__ == "__main__":
    main()
