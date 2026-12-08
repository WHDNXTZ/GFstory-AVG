"""Organize GF1 sources without using filenames or catch-all categories as player-facing titles."""

import re
from collections import Counter, defaultdict
from pathlib import Path
from fetch_content import chapter_files, digest, read
from sync_expansion import labels, localized, table
from chronology import chapter_date, MOD_DATES, NIGHT_DATES

OPENING = [
    "谢幕之前",
    "撤离通讯",
    "救援小队",
    "出口警报",
    "防御作战",
    "失联的蝎式",
    "脱险",
    "新的来袭者",
    "尚未结束",
    "最后的信号",
    "必须带回的资料",
    "入职之前",
]
LUNASIA = {
    "future": "未来",
    "now": "此刻",
    "past": "往昔",
    "last": "绝境中的声音",
    "lastace": "并肩向前",
    "lastbattle": "家人的羁绊",
    "lastbegin": "把握现在",
    "lastgain": "胜利的终幕",
}
INTERLUDES = {
    "-51-rabbit-tip1.txt": "RPK-16 现身",
    "-75-ext-04.txt": "格琳娜的惊呼",
    **{f"-56-l4s-{i}.txt": f"剧情触发点 · {i}" for i in range(1, 4)},
}
GROUPS = {
    "main": "主线战役",
    "event": "特别活动",
    "colab": "联动故事",
    "bonding": "格里芬往事",
    "upgrading": "心智升级",
    "skin": "装扮故事",
    "anniversary4": "四周年来信",
    "anniversary5": "五周年来信",
    "anniversary6": "六周年来信",
    "anniversary": "七周年来信",
    "help": "求救回信",
    "base": "基地日常",
    "encounter": "基地相遇",
}


def files(story):
    return [k if isinstance(k, str) else k[0] for k in story["files"]]


def campaign(key):
    m = re.match(r"(?:battleavg/)?(-\d+|\d+)-", key)
    return int(m[1]) if m else None


def story_meta():
    texts, missions = labels("story_util"), labels("mission")
    meta = {}
    for r in table("stc/story_util"):
        name = (
            localized(texts.get(r["title"]))
            or localized(
                missions.get("mission-" + str(10000000 + int(r["mission_id"])))
            )
            if str(r["mission_id"]).isdigit()
            else localized(texts.get(r["title"]))
        )
        desc = localized(texts.get(r["description"]))
        for key in re.split(r"[,;]", r["scripts"]):
            if key and name:
                meta.setdefault(
                    key.lower() + ".txt", (name, desc if desc != name else "")
                )
    return meta


def excerpt_title(program):
    for e in program:
        line = re.sub(
            r"^(?:提示|Tip\d*|【警告】|注意)[：:\s]*",
            "",
            e.get("text", "").strip(),
            flags=re.I,
        )
        if len(re.findall(r"[\u3400-\u9fff]", line)) < 4:
            continue
        for part in re.split(r"[。！？：，、…\n]", line):
            part = part.strip('「」『』【】0123456789.、 "“”')
            if len(part) >= 4:
                return part if len(part) <= 18 else part[:17] + "…"
    return "现场记录"


def arrange(dates):
    chapters, by_name, prefix, audit, aliases = [], {}, defaultdict(Counter), {}, {}
    tree = read("chapters.json")
    # Narrative order puts Eclipses & Saros between Longitudinal Strain and Slow Shock.
    tree["main"][29:31] = sorted(
        tree["main"][29:31], key=lambda c: "慢休克" in c["name"]
    )

    def create(group, old_name, name, release, description="", flow=None):
        ch = {
            "id": digest(group + "/" + old_name),
            "group": group,
            "name": name,
            "description": description,
            "release": release,
            "flow": flow
            or (
                "chain"
                if group in ("main", "event", "colab", "upgrading", "bonding")
                else "collection"
            ),
            "entries": [],
        }
        chapters.append(ch)
        by_name[name.split(" ")[-1]] = ch
        return ch

    def add(ch, key, title="", summary="", optional=False):
        ch["entries"].append(
            {"key": key, "title": title, "summary": summary, "optional": optional}
        )
        audit[key] = {"chapter": ch["id"]}

    unfiled = []
    for group, old_chapters in tree.items():
        for old in old_chapters:
            name = old["name"]
            if name == "未能归类":
                unfiled = [k for s in old["stories"] for k in files(s)]
                continue
            keys = [k for s in old["stories"] for k in files(s)]
            date = chapter_date(name, keys, dates)
            if group == "upgrading":
                date = MOD_DATES.get(int(Path(keys[0]).stem.split("_")[0]), date)
            if group.startswith("anniversary"):
                date = f"{2016 + int(group[-1]) if group[-1].isdigit() else 2023}-05-20"
            display = re.sub(r"^(?:C\.E\.\s*\d+\s+|未知:\s*)", "", name)
            if display == "EP. 13.8 静风点":
                display = "EP. 13.875 静风点"
            ch = create(
                group,
                name,
                "序章" if name == "开局剧情" else display,
                date,
                old["description"] if group == "main" and name != "开局剧情" else "",
            )
            for story in old["stories"]:
                for i, item in enumerate(story["files"]):
                    k, part = (item, "") if isinstance(item, str) else item
                    raw = story["name"] == k or story["name"].endswith(".txt")
                    name2 = "" if raw else story["name"]
                    if not raw and len(story["files"]) > 1:
                        name2 += " · " + (
                            part
                            or (
                                "开场"
                                if i == 0
                                else "尾声"
                                if i == len(story["files"]) - 1
                                else f"第 {i + 1} 幕"
                            )
                        )
                    if name == "开局剧情":
                        name2 = OPENING[int(Path(k).stem[5:])]
                    if group in ("main", "event", "colab") and campaign(k) is not None:
                        prefix[campaign(k)][ch["id"]] += 1
                    extra = (
                        raw
                        or "愚人节" in name2
                        or "夜战" in name2
                        or k.startswith("battleavg/")
                    )
                    night = re.fullmatch(r"(\d+)-\d+-\d+n(?:first|end)?\.txt", k)
                    if group == "main" and night:
                        extra = True
                        name2 = "夜战 · " + name2
                    add(ch, k, name2, story["description"] if not raw else "", extra)
                    if night and int(night[1]) in NIGHT_DATES:
                        ch["entries"][-1]["release"] = NIGHT_DATES[int(night[1])]
                    elif (
                        group == "main"
                        and extra
                        and dates.get(k, "") > max(date, "2022-06-11")
                    ):
                        ch["entries"][-1]["release"] = dates[k]
    aux = {}
    for name, date in [
        ("回归委托", "2023-04-20"),
        ("基地勤务", "2023-02-17"),
        ("新任指挥官", "2016-05-20"),
        ("战区与载具", "2019-07"),
    ]:
        aux[name] = create(
            "base",
            name,
            name,
            date,
            flow="chain" if name in ("回归委托", "新任指挥官") else "collection",
        )

    def home_for(k):
        if k.startswith("returnplayer/"):
            return aux["回归委托"], "归队 · " + (
                "重返基地",
                "雪地会合",
                "补给交接",
                "再访指挥室",
                "重新出发",
            )[int(Path(k).stem) - 1]
        if k.startswith("tutorials/"):
            return aux["新任指挥官"], "入职演习"
        if "lunasia-" in k:
            return by_name["零态潮汐"], "露尼西亚 · " + LUNASIA.get(
                Path(k).stem.split("-")[-1], "战场通讯"
            )
        if "-scar-" in k:
            return by_name["纵向应变"], "SCAR 姐妹 · 电子战"
        if "suke-" in k:
            return by_name["慢休克"], "虚识图景" if "rogue" in k else "应援妖精"
        if "yurine-" in k:
            return by_name["小邪神前线"], "百合铃的挑战"
        if "px4boss" in k:
            return by_name["一币之遥"], "争夺幸运币"
        if "depguide" in k:
            return by_name["迷笼猜想"], "探索指引"
        if any(x in k for x in ("vehicle_", "theater/", "-slg-", "zlsr_")):
            return aux["战区与载具"], ""
        return aux["基地勤务"], ""

    for k in unfiled:
        if re.fullmatch(r"(?:13|66)_[1-4]\.txt", k):
            twin = "memoir/" + k
            aliases[digest(k)] = digest(twin)
            audit[k] = {"alias": twin, "reason": "同一心智升级剧情的英文副本"}
        else:
            ch, title = home_for(k)
            add(ch, k, title, optional=ch["group"] != "base")
            if dates.get(k, "") > "2022-06-11":
                ch["entries"][-1]["release"] = dates[k]
    # Publish genuine out-of-menu content as optional supplements. Duplicate translations,
    # alternate replays, format definitions and placeholders have explicit audit entries.
    chapters_by_id = {ch["id"]: ch for ch in chapters}
    overrides = {
        -39: "深层映射",
        -45: "有序紊流",
        -55: "裂变链接",
        -60: "偏振光",
        -63: "双联乱数",
        -65: "镜像论",
        -404: "零态潮汐",
        -78: "零态潮汐",
    }
    for k in sorted(set(read("stories.json")) - set(chapter_files())):
        prefix_no = campaign(k)
        reason = ""
        if k in {"profiles.txt", "avgplaybackprofiles.txt"}:
            reason = "演出配置表"
        elif k in {"0-0-0.txt", "0-0-1.txt", "-50-ext-0.txt"}:
            reason = "占位文本"
        elif prefix_no == -6 or k in {"-33-59-4-point80174.txt", "-38-2-4first.txt"}:
            reason = "已收录同内容的正篇版本"
        elif prefix_no == -7:
            reason = "已有中文版本的英文副本"
        if reason:
            audit[k] = {"reason": reason}
            continue
        target = by_name.get(overrides.get(prefix_no)) or (
            chapters_by_id[prefix[prefix_no].most_common(1)[0][0]]
            if prefix[prefix_no]
            else None
        )
        if target is None:
            raise ValueError(f"Unassigned source {k}")
        add(target, k, optional=True)
    new = create("event", "铁雨礼赞", "铁雨礼赞·序", "2026-02-05")
    for k, title, optional in [
        ("-79-1-1.txt", "黄区烟火晚会", False),
        ("-79-1-0.txt", "烟花装置", True),
        ("-79-ext-01.txt", "积分战役说明", True),
    ]:
        add(new, k, title, optional=optional)
    return chapters, audit, aliases
