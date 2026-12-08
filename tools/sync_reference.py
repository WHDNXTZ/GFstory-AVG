"""Cache CN Wiki character pages and archived scripts absent from gfStory's chapter menu."""

from concurrent.futures import ThreadPoolExecutor

from sync_expansion import INDEX, labels, table, wiki
from fetch_content import chapter_files, fetch_script, fetch_media, read
from compile_content import write_json


def main():
    directory = INDEX / "wiki-dolls"
    directory.mkdir(exist_ok=True)
    names = labels("gun")
    guns = [g for g in table("stc/gun") if 0 < g["id"] < 2000]
    unresolved = [g for g in guns if not (directory / f"{g['id']}.json").exists()]
    for start in range(0, len(unresolved), 20):
        batch = unresolved[start : start + 20]
        names_for = {
            g["id"]: list(
                dict.fromkeys(
                    "少女前线:" + n
                    for n in (names.get(g["name"], ""), g["en_name"])
                    if n
                )
            )
            for g in batch
        }
        result = wiki(
            {
                "action": "query",
                "titles": "|".join(n for group in names_for.values() for n in group),
                "redirects": 1,
                "prop": "revisions",
                "rvslots": "main",
                "rvprop": "content",
            }
        )["query"]
        redirects = {
            r["from"]: r["to"]
            for k in ("normalized", "redirects")
            for r in result.get(k, [])
        }
        pages = {p["title"]: p for p in result["pages"].values() if "revisions" in p}
        for ident, aliases in names_for.items():
            for name in aliases:
                for _ in range(4):
                    name = redirects.get(name, name)
                if name in pages:
                    page = pages[name]
                    write_json(
                        directory / f"{ident}.json",
                        {
                            "title": name,
                            "text": page["revisions"][0]["slots"]["main"]["*"],
                        },
                    )
                    break
    extra = sorted(
        set(read("stories.json"))
        - set(chapter_files())
        - {"profiles.txt", "avgplaybackprofiles.txt"}
    )
    urls = set()
    with ThreadPoolExecutor(8) as pool:
        for key, assets, status in pool.map(fetch_script, extra):
            if status == "ok":
                urls.update(assets)
        list(pool.map(fetch_media, sorted(urls)))
    print(
        "Wiki profiles:",
        len(list(directory.glob("*.json"))),
        "extra scripts inspected:",
        len(extra),
    )


if __name__ == "__main__":
    main()
