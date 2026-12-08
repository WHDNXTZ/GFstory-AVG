"""Fill base-doll art absent from the gfStory sprite index, matching the game database ID."""

import io
import json
from concurrent.futures import ThreadPoolExecutor

import requests
from PIL import Image

from fetch_content import INDEX, MEDIA, ROOT, digest, fetch, read
from compile_content import thumb, write_json


def main():
    people = json.loads((ROOT / "game/data/dolls.json").read_bytes())
    revision_file = INDEX / "griffin-revision.txt"
    if not revision_file.exists():
        response = requests.get(
            "https://api.github.com/repos/steve1316/gfl-archive-assets/git/ref/heads/main",
            timeout=30,
        )
        response.raise_for_status()
        revision_file.write_text(response.json()["object"]["sha"], "ascii")
    revision = revision_file.read_text("ascii").strip()

    def supply(doll):
        url = f"https://raw.githubusercontent.com/steve1316/gfl-archive-assets/{revision}/tdolls/{doll['id']}/full.webp"
        name = digest(url) + ".webp"
        path = MEDIA / name
        if not path.exists():
            data = fetch(url)
            if not data:
                return doll["id"], None
            with Image.open(io.BytesIO(data)) as source:
                im = source.convert("RGBA")
                bounds = im.getchannel("A").getbbox()
                if bounds:
                    im = im.crop(bounds)
                im.thumbnail((1200, 1350), Image.Resampling.LANCZOS)
                im.save(path, "WEBP", quality=86, method=3)
        thumb(name, portrait=True)
        return doll["id"], {"image": name, "source": url}

    missing = [d for d in people if not d["image"]]
    supplements = (
        read("supplemental-portraits.json")
        if (INDEX / "supplemental-portraits.json").exists()
        else {}
    )
    with ThreadPoolExecutor(5) as pool:
        for ident, item in pool.map(supply, missing):
            if item:
                supplements[str(ident)] = item
    write_json(INDEX / "supplemental-portraits.json", supplements)
    print(f"{len(supplements)} supplemental portraits from {revision}")


if __name__ == "__main__":
    main()
