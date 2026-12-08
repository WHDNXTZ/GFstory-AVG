"""CN launch chronology. Dates are server dates, not the fictional in-world calendar."""

import re
import subprocess
from sync_expansion import DB

# Chapter order follows the published episodes. At launch EP.0 is a flashback after EP.4.
# Later events are dated by their first CN run. Historical asset additions supply dates
# for memoirs and other vignettes that do not carry dates inside the script.
RELEASES = {
    "开局剧情": "2016-05-20",
    "第一战役": "2016-05-20",
    "第二战役": "2016-05-20",
    "第三战役": "2016-05-20",
    "第四战役": "2016-05-20",
    "第零战役": "2016-05-20",
    "第五战役": "2016-05-20",
    "魔方行动": "2016-08-11",
    "失温症": "2017-01-25",
    "盲拆法则": "2017-03-30",
    "深层映射": "2017-07-27",
    "塌缩点": "2018-02-08",
    "有序紊流": "2018-08-16",
    "异构体": "2019-01-24",
    "裂变链接": "2019-08-08",
    "偏振光": "2020-01-16",
    "双联乱数": "2020-08-20",
    "镜像论": "2021-02-04",
    "熵减焓增": "2021-08-26",
    "静风点": "2022-01-20",
    "纵向应变": "2022-08-18",
    "沙罗蚀相": "2022-12-08",
    "慢休克": "2023-04-27",
    "22重困境": "2024-06-13",
    "零电荷": "2024-07-18",
    "银染显影": "2024-08-15",
    "虚粒子对": "2025-07-31",
    "零态潮汐": "2025-10-16",
    "猎兔行动": "2017-06-22",
    "独法师": "2017-11-16",
    "荣耀日": "2018-04-26",
    "瓦尔哈拉": "2019-06-13",
    "诡疫狂潮": "2019-10-31",
    "雪夜杀礼异想曲": "2019-12-19",
    "照相馆谜题": "2020-03-12",
    "碧海秘闻": "2020-06-18",
    "梦间剧": "2020-07-23",
    "茧中蝶影": "2020-10-29",
    "暗金潮": "2020-11-26",
    "小邪神前线": "2021-07-22",
    "一币之遥": "2021-12-16",
    "焙炒爱意": "2022-03-10",
    "迷笼猜想": "2023-01-17",
    "雪浪映花颜": "2023-02-11",
    "思域迷航": "2023-07-20",
    "许可！二次加载": "2023-09-28",
    "蝴蝶星云": "2024-11-07",
    "铁雨礼赞": "2026-02-05",
    "第六战役": "2016-10-28",
    "第七战役": "2017-01-13",
    "第八战役": "2017-05-04",
    "第九战役": "2017-09-20",
    "第十战役": "2017-12-21",
    "第十一战役": "2018-10-25",
    "第十二战役": "2019-12-19",
    "第十三战役": "2020-05-07",
    "捩浪人": "2021-07-01",
    "里坎禁猎区": "2022-07-21",
    "成为耀眼之人吧": "2020-08-13",
    "周末的扑克之夜": "2020-08-13",
    "逐星行动": "2020-09",
    "你的微笑": "2020-12-17",
}

# CN release batches in the IOP research guide. Month-only sources retain month precision.
MOD_BATCHES = {
    "2018-01": (2, 51, 93, 94),
    "2018-02-08": (55, 57),
    "2018-04-12": (5, 75, 39, 91),
    "2018-07-19": (89, 63, 1, 44),
    "2018-08-16": (56, 103),
    "2018-11": (64, 81, 37, 29),
    "2019-05": (60, 32, 61),
    "2019-08-08": (65, 26, 95, 101),
    "2019-12-19": (12, 31, 53, 7),
    "2020-04": (221, 252, 154, 97),
    "2020-08-20": (122, 143, 124, 161),
    "2020-12": (71, 152, 136),
    "2021-02-04": (178, 49, 199, 114),
    "2021-05": (8, 125, 159, 200),
    "2021-10": (104, 201, 220, 171),
    "2022-01-20": (293, 205, 21, 216),
    "2022-05": (88, 230, 10, 115),
}
MOD_DATES = {n: d for d, ids in MOD_BATCHES.items() for n in ids}
NIGHT_DATES = {
    1: "2016-09-22",
    2: "2016-09-22",
    3: "2016-09-22",
    4: "2016-12-08",
    5: "2017-02-23",
    6: "2017-07-06",
    7: "2018-04-04",
    8: "2018-05-24",
}


def addition_dates():
    output = subprocess.check_output(
        [
            "git",
            "-C",
            str(DB),
            "log",
            "--no-renames",
            "--diff-filter=A",
            "--format=@%as",
            "--name-only",
            "--",
            "asset/avgtxt",
        ],
        encoding="utf-8",
    )
    dates = {}
    current = ""
    for line in output.splitlines():
        if line.startswith("@"):
            current = line[1:]
        elif line.startswith("asset/avgtxt/"):
            dates[line.removeprefix("asset/avgtxt/").casefold()] = current
    return dates


def chapter_date(name, keys, dates):
    short = re.sub(r"^(?:EP\.\s*[\d.]+|C\.E\.\s*\d+|未知:)\s*", "", name)
    if short in RELEASES:
        return RELEASES[short]
    historical = [dates[k.casefold()] for k in keys if k.casefold() in dates]
    return min(historical) if historical else ""
