"""国家、首都、语言、货币；省份、省会、简称、特产。"""
import re

from ..runtime import Reply
from ..text import data_lines

COUNTRIES, PROVINCES = {}, {}


def _load(name, table):
    for line in data_lines(name):
        parts = line.split("|")
        for alias in [parts[0]] + [word for word in parts[1].split("/") if word]:
            table[alias] = parts


_load("countries.txt", COUNTRIES)
_load("provinces.txt", PROVINCES)
_CAPITALS = {}
for _row in COUNTRIES.values():
    _CAPITALS.setdefault(re.split("（", _row[2])[0], ("country", _row))
for _row in PROVINCES.values():
    if _row[0] != _row[3]:
        _CAPITALS.setdefault(_row[3], ("province", _row))


def _any(table):
    return "|".join(sorted(table, key=len, reverse=True))


# 「中国」会出现在「中国四大名著」里，所以下面都要求问法紧跟着地名。
_C = "(%s)" % _any(COUNTRIES)
_P = "(%s)" % _any(PROVINCES)
_CITY = "(%s)" % _any(_CAPITALS)


def respond(turn):
    text, n = turn.t, turn.n
    hit = re.search(_C + "的?(?:首都|京城|都城)", text)
    if hit:
        row = COUNTRIES[hit.group(1)]
        return [Reply(470, "%s的首都是%s。" % (row[0], row[2]), slot=("place", hit.group(1), n))]
    hit = re.search(_CITY + "是(?:哪个|哪|什么)(?:国家|国|省|地方)?的?(?:首都|省会|首府)", text)
    if hit:
        kind, row = _CAPITALS[hit.group(1)]
        return [Reply(470, "%s是%s的%s。" % (hit.group(1), row[0], "首都" if kind == "country" else "首府" if "自治区" in row[1] else "省会"),
                      slot=("place", hit.group(1), n))]
    hit = re.search(_C + "(?:人|那边|那里)?(?:是)?(?:说|讲|用|使用)?的?(?:官方)?(?:什么|啥|哪种|哪国)?(?:语言|话|语)(?:是什么|是啥)?", text)
    if hit and re.search("什么|啥|哪", text) and not re.search("怎么", text):
        row = COUNTRIES[hit.group(1)]
        return [Reply(465, "%s的官方语言是%s。" % (row[0], row[4]), slot=("place", hit.group(1), n))]
    hit = re.search(_C + "(?:人|那边|那里)?(?:是)?(?:用|花|使用)?的?(?:什么|啥|哪种)?(?:货币|钱)(?:是什么|是啥|叫什么)?", text)
    if hit and re.search("什么|啥|哪", text):
        row = COUNTRIES[hit.group(1)]
        return [Reply(465, "%s用的是%s。" % (row[0], row[5]), slot=("place", hit.group(1), n))]
    hit = re.search(_C + "(?:是)?(?:在|属于|位于)(?:哪个|哪|什么)(?:大?洲|里|儿|大陆|地方)?", text)
    if hit:
        row = COUNTRIES[hit.group(1)]
        return [Reply(465, "%s在%s，首都是%s。" % (row[0], row[3], row[2]), slot=("place", hit.group(1), n))]

    hit = re.search(_P + "的?(?:省会|首府|行政中心)", text)
    if hit:
        row = PROVINCES[hit.group(1)]
        if row[0] == row[3]:
            return [Reply(470, "%s本身就是%s，没有省会。" % (row[0], "特别行政区" if row[0] in ("香港", "澳门") else "直辖市"))]
        return [Reply(470, "%s的%s是%s。" % (row[0], "首府" if "自治区" in row[1] else "省会", row[3]), slot=("place", hit.group(1), n))]
    hit = re.search(_P + "的?(?:简称|车牌)", text)
    if hit:
        row = PROVINCES[hit.group(1)]
        return [Reply(470, "%s的简称是%s。" % (row[0], row[2]), slot=("place", hit.group(1), n))]
    hit = re.search("[「\"“]?([\\u4e00-\\u9fff])[」\"”]?是(?:哪个|哪|什么)(?:省份?|地方|直辖市|自治区)的?简称", n)
    if hit:
        for row in PROVINCES.values():
            if hit.group(1) in re.sub("也称|[（）]", "", row[2]) and len(row[2]) != 3:
                return [Reply(470, "「%s」是%s的简称。" % (hit.group(1), row[0]))]
    hit = re.search("(?:%s|%s)(?:有什么|有啥|有哪些|的)?(?:特产|好吃的|美食|小吃|好玩的|景点|特色|值得去)" % (_P, _CITY), text) or \
        re.search("去(?:%s|%s)(?:玩|旅游|旅行)" % (_P, _CITY), text)
    if hit:
        name = hit.group(1) or hit.group(2)
        row = PROVINCES.get(name) or (_CAPITALS[name][1] if _CAPITALS.get(name, ("",))[0] == "province" else None)
        if row:
            food, places = row[4].split("；")
            shown = row[0] if name in PROVINCES else "%s所在的%s" % (name, row[0])
            return [Reply(460, "%s：吃的可以试试%s；去处有%s。" % (shown, food, places), slot=("place", name, n))]
    if re.search("(?:中国|我国|全国)(?:一共|总共)?有(?:多少|几)个?(?:省|省份|省级行政区)", text):
        return [Reply(480, "中国有 34 个省级行政区：23 个省、5 个自治区、4 个直辖市和 2 个特别行政区。")]
    if re.search("(?:四|哪几|哪些|几)个?(?:大)?直辖市", text):
        return [Reply(480, "4 个直辖市：北京、天津、上海、重庆。")]
    if re.search("(?:五|哪几|哪些|几)个?(?:大)?自治区", text):
        return [Reply(480, "5 个自治区：内蒙古、广西、西藏、宁夏、新疆。")]
    return []
