"""Stable actor identities and spoiler-light dossier entries from GF1 Chinese game data."""

import json
import re
import unicodedata
from collections import defaultdict
from functools import lru_cache
from urllib.parse import quote

from compile_content import NOTES, TEAMS, TYPES, plain, thumb
from sync_expansion import DB, INDEX, base_portrait, labels, localized, read, table

BRIEFS = {
    1: "总惦记可乐的格里芬人形。她喜欢牛仔打扮，个头虽小，却比许多新队员更有行动经验。",
    2: "M1911 是指挥官最先结识的格里芬人形之一。她习惯在后方协调队友，对于 M9 把自己当成竞争对手这件事颇为无奈。",
    3: "M9 很在意自己在格里芬的人气，尤其喜欢留意投票排名。碰上 M1911，她总忍不住要和对方较量一番。",
    26: "平日谨慎温顺的 MP5 对自己的身高颇不满意。她偏爱黑色，遇到队友真正需要帮助的时候也会主动站出来。",
    62: "G41 长着一对醒目的兽耳，很容易亲近照顾她的人。指挥官的一句夸奖就能让她高兴好久。",
    65: "404 小队成员。HK416 很在意能力是否得到承认，对自己和同伴要求都很高，也常常负责叫醒贪睡的 G11。",
    101: "UMP9 是 404 小队中善于打开话题的那一个。她把 UMP45 当作姐姐，珍惜和队员们一同生活的日子。",
    103: "404 小队的队长，习惯以微笑应对委托人。她很少把自己的想法说透，UMP9 则一直亲昵地叫她姐姐。",
    106: "FAL 与她饲养的雪貂常常一起出现。她爱漂亮，对衣着、配饰以及日常生活的品位都有自己的坚持。",
    109: "MG5 习惯以简短直接的方式向指挥官报到，做事也讲求效率。她不喜欢把时间浪费在多余的寒暄上。",
    122: "G11 在宿舍里最关心的是能多睡多久。作为 404 小队的一员，她在平时懒洋洋的样子和任务中的专注之间切换自如。",
    205: "忤逆小队的人形。AN-94 的话不多，对 AK-12 的关注尤其明显，常在队友开口之前就已经作出回应。",
    206: "AK-12 隶属安洁莉娅指挥的忤逆小队。她观察他人的方式细致而从容，与 AN-94 有着长期形成的默契。",
    350: "FO-12 擅长搜索与护卫。她与热爱电子游戏的 MAG-7 同期报到，两人的专长和对待工作的方式各不相同。",
    353: "MAG-7 是一位热衷第一人称射击游戏的人形。在与 FO-12 同期加入基地以前，她就已经是游戏里的高手。",
    1017: "吉尔是 VA-11 Hall-A 的调酒师。她在吧台后为客人调制饮品，也听他们讲述自己的生活。",
    1018: "赛伊曾在白骑士任职，待人坦诚热心。与她一起出现在格里芬的史黛拉，是她格外珍视的朋友。",
    1020: "史黛拉出身星井家族，与赛伊是多年好友。她们性格和成长经历迥异，却愿意把最要紧的事托付给彼此。",
    1022: "达娜经营 VA-11 Hall-A，也是吉尔的上司。她照顾酒吧里的伙伴，常以出人意料的方式处理店里的麻烦。",
    424: "M887 把彼此尊重看得很重。她习惯先听清来意，再决定要不要出面，机械尾巴上还带着一个 M870 玩偶。",
    425: "53式把通信当作自己的本职。她说起线路和信号时格外认真，总想替指挥官挡掉打扰通话的杂音。",
}


def normalize(name):
    return re.sub(
        r"[\s.\-·_‐－/’']", "", unicodedata.normalize("NFKC", name).casefold()
    )


class Personnel:
    def __init__(self):
        self.guns = {g["id"]: g for g in table("stc/gun") if 0 < g["id"] < 2000}
        self.names = labels("gun")
        self.by_code = {normalize(g["code"]): n for n, g in self.guns.items()}
        self.by_name = defaultdict(set)
        self.exact_code = {g["code"].casefold(): n for n, g in self.guns.items()}
        self.exact_name = defaultdict(set)
        self.voices = defaultdict(dict)
        for filename in ("charactervoice", "newcharactervoice"):
            for line in (
                (DB / f"asset/profilesconfig/{filename}.txt")
                .read_text("utf-8-sig")
                .splitlines()
            ):
                fields = line.split("|", 2)
                if len(fields) == 3:
                    code, cue, line = fields
                    self.voices[normalize(code)][cue.upper()] = localized(line).replace(
                        r"\n", "\n"
                    )
        for n, gun in self.guns.items():
            for s in (gun["code"], gun["en_name"], self.names.get(gun["name"], "")):
                if s:
                    self.by_name[normalize(s)].add(n)
                    self.exact_name[s.strip().casefold()].add(n)
        for n, aliases in {
            54: ["M16"],
            55: ["M4"],
            56: ["SOPII", "SOP2", "M4 SOPMOD II", "SOP II"],
            57: ["AR15", "ST AR-15"],
            65: ["416"],
            27: ["VZ61"],
            106: ["FNFAL"],
            64: ["G36女仆长"],
            205: ["安-94"],
            206: ["阿卡-12"],
        }.items():
            for alias in aliases:
                self.by_name[normalize(alias)].add(n)
        self.art = read("costume-art.json")
        self.skin_labels = labels("skin")
        self.skin_rows = [r for r in table("stc/skin") if r["fit_gun"] in self.guns]
        self.roster = {}

    @lru_cache(maxsize=None)
    def actor(self, name):
        literal = name.strip().casefold()
        if literal in self.exact_code:
            return self.exact_code[literal]
        if len(exact := self.exact_name.get(literal, ())) == 1:
            return next(iter(exact))
        base = normalize(name)
        # Some collaborations reuse the English name of a Griffin doll. The
        # script's character code distinguishes HK416 from HK416Agent, for example.
        candidates = [base]
        m = re.fullmatch(
            r"(.+?)(?:mod[123]?)?(?:he|tarot|noarmor|damage|young|little|story|boss|pilot|cafe|bar|magic|nyto|npct|halloween|christmas|summer|wedding|(?:skin)?\d{3,5})(?:he)?",
            base,
        )
        if m:
            candidates.append(m[1])
        if m := re.fullmatch(r"(.+?)mod[123]?", base):
            candidates.append(m[1])
        if name.casefold().endswith("_t"):
            candidates.append(normalize(name[:-2]))
        for key in candidates:
            if key in self.by_code:
                return self.by_code[key]
            hits = self.by_name.get(key, ())
            if len(hits) == 1:
                return next(iter(hits))
        return 0

    def build(self, portraits):
        orgs = {r["id"]: r for r in table("stc/organization")}
        org_names = labels("organization")
        supplement = (
            read("supplemental-portraits.json")
            if (INDEX / "supplemental-portraits.json").is_file()
            else {}
        )
        for n, gun in self.guns.items():
            name = self.names.get(gun["name"]) or gun["en_name"]
            code = normalize(gun["code"])
            voices = self.voices.get(code) or self.voices.get(str(n), {})
            gain = voices.get("GAIN") or localized(gun.get("dialogue"))
            team = TEAMS.get(gun.get("gun_detail_bg"), "")
            org = orgs.get(gun.get("org_id"), {})
            section = " / ".join(
                org_names[r["name"]]
                for r in (orgs.get(org.get("parent_id")), org)
                if r and org_names.get(r["name"])
            )
            credits = self.names.get(gun["extra"], "").split("//c")
            image = base_portrait(gun, portraits)
            other_art = self.art.get(f"{n}/0") or supplement.get(str(n), {})
            image = image or other_art.get("image", "")
            if image:
                thumb(image, portrait=True)
            bio, source = short_bio(n, name, section, voices, team, gun)
            self.roster[n] = {
                "id": n,
                "name": name,
                "en": gun["en_name"],
                "type": TYPES.get(gun["type"], "EX"),
                "rank": gun["rank"],
                "team": team,
                "affiliation": section,
                "artist": credits[0],
                "voice": credits[1] if len(credits) > 1 else "",
                "image": image,
                "bio": bio,
                "bioSource": source,
                "quote": gain,
                "related": [],
                "skins": [],
                "release": gun["launch_time"][:10],
            }
        return self.roster


def short_bio(n, name, section, voices, team, gun):
    file = INDEX / f"wiki-dolls/{n}.json"
    if n in BRIEFS:
        iop_page = {424: "M887", 425: "Type_53"}.get(n)
        if iop_page:
            return BRIEFS[n], "国服角色语音 / IOP Wiki · " + iop_page
        if file.is_file():
            return BRIEFS[n], "国服角色资料 / 少前 Wiki · " + json.loads(file.read_bytes())["title"]
        return BRIEFS[n], "国服角色资料"
    if n in NOTES:
        return NOTES[n][0], "IOP Wiki · " + NOTES[n][1]
    if file.exists():
        page = json.loads(file.read_bytes())
        m = re.search(
            r"^={2,4}\s*(?:官方设定|角色设定|人物设定)\s*={2,4}\s*\n(.*?)(?=\n==|\Z)",
            page["text"],
            re.M | re.S,
        )
        if m:
            section_text = m[1].strip()
            quote = re.search(
                r"\{\{(?:Cquote|cquote|CQuote|cQuote)\s*\|\s*(?:1=)?(.*?)(?=\n?\s*\||\}\})",
                section_text,
                re.S,
            )
            candidate = quote[1] if quote and quote.start() < 160 else ""
            if not candidate and section_text and section_text[0] not in "[{<|":
                candidate = section_text.split("\n")[0]
            candidate = (
                plain(
                    re.sub(
                        r"<ref\b[^>]*>.*?</ref>|<ref[^>]*/>", "", candidate, flags=re.S
                    )
                )
                .replace("'''", "")
                .replace("''", "")
                .strip("“” 「」\n：:")
            )
            if 9 < len(candidate) and not re.search(
                r"\{\{|\[\[|\|\||[=]|玩家|掉落|详见|小姐姐|出货|狗粮|原型枪|<|老婆|给我|绘制|卡面|设计说明|亲爱的指挥官们|今天为您带来|一同向您报到|萌LOLI|中破绘",
                candidate,
            ):
                parts = re.findall(r"[^。！？\n]+[。！？]?", candidate)
                if parts and len(parts[0]) < 150:
                    text = parts[0].strip()
                    if len(text) < 35 and len(parts) > 1 and len(text + parts[1]) < 106:
                        text += parts[1]
                    return text, "少前 Wiki · " + page["title"]
    # The voice line is specific to the character; labels distinguish it from editorial prose.
    role = {
        1: "手枪",
        2: "冲锋枪",
        3: "步枪",
        4: "突击步枪",
        5: "机枪",
        6: "霰弹枪",
    }.get(gun["type"], "特典")
    description = f"{name}是{role}人形" + (
        f"，在{team or section.replace(' / ', '的')}任职。" if team or section else "。"
    )
    if n >= 1000:
        description = (
            f"{name}以特典角色的身份加入格里芬，档案编号为 EXTRA {n - 1000:02d}。"
        )
    line = voices.get("DIALOGUE2") or voices.get("DIALOGUE1") or voices.get("GAIN")
    return description + (
        "她在基地说过：“" + line.strip() + "”"
        if line
        else f"国服首次登记于{gun['launch_time'][:10]}。"
    ), "国服人形名录与基地语音"


def write_dossier_sources(path, dolls):
    sites = {"IOP Wiki": "https://iopwiki.com/wiki/", "少前 Wiki": "https://gf-ogas.wiki/index.php/"}
    lines = [
        "# 人形简介来源表",
        "",
        "下表按档案编号列出引用 Wiki 的简介。署名归所列页面的贡献者，编辑历史可在原页查看。"
        "游戏中的「资料来源」同时列有国服资料时，游戏对白和官方设定的权利归原权利人。"
        "仅采用国服人形名录和基地语音的条目省略。",
        "",
        "社区文字的节选、中文改写和各自的共享条件见[许可与第三方署名](../THIRD_PARTY_NOTICES.md)。",
        "",
        "| 编号 | 人形 | 资料来源 | 原始页面 |",
        "| --- | --- | --- | --- |",
    ]
    for doll in sorted(dolls, key=lambda d: d["id"]):
        source, _, page = doll["bioSource"].partition(" · ")
        site = sites.get(source.split(" / ")[-1])
        if not site or not page:
            continue
        link = site + quote(page.replace(" ", "_"), safe="/:")
        lines.append(f"| {doll['id']} | {doll['name']} | {source} | [{page}]({link}) |")
    path.write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")
