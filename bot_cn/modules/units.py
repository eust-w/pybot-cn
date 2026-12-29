"""单位换算，包括斤、两、亩、里、尺这些市制单位。"""
import re
from fractions import Fraction as F

from ..runtime import Reply
from ..text import NUM, show, to_number

_KINDS = {
    "长度": {"千米|公里|km": 1000, "米|m": 1, "分米|dm": F(1, 10), "厘米|公分|cm": F(1, 100), "毫米|mm": F(1, 1000),
           "微米|um": F(1, 10 ** 6), "纳米|nm": F(1, 10 ** 9), "华里|里": 500, "丈": F(10, 3), "尺": F(1, 3), "寸": F(1, 30),
           "英里": F("1609.344"), "英尺": F("0.3048"), "英寸": F("0.0254"), "码": F("0.9144"), "海里": 1852,
           "光年": 9460730472580800},
    "重量": {"吨|t": 1000000, "千克|公斤|kg": 1000, "斤|市斤": 500, "两": 50, "钱": 5, "克|g": 1, "毫克|mg": F(1, 1000),
           "担": 50000, "磅": F("453.59237"), "盎司": F("28.349523125"), "克拉": F(1, 5)},
    "面积": {"平方千米|平方公里": 10 ** 6, "公顷": 10000, "亩": F(2000, 3), "平方米|平米|平方": 1, "平方分米": F(1, 100),
           "平方厘米": F(1, 10000), "英亩": F("4046.8564224"), "平方英尺": F("0.09290304"), "坪": F(400, 121)},
    "体积": {"立方米|方": 1000, "升|l": 1, "毫升|ml": F(1, 1000), "立方分米": 1, "立方厘米": F(1, 1000)},
    "时间": {"世纪": 3155760000, "天|日": 86400, "星期|周|礼拜": 604800, "小时|钟头": 3600, "分钟|分": 60, "秒钟|秒": 1,
           "毫秒": F(1, 1000), "刻钟": 900},
    "数据": {"tb": 1024 ** 4, "gb|g": 1024 ** 3, "mb|兆": 1024 ** 2, "kb": 1024, "字节|b": 1},
}
_UNITS = {}
for _kind, _table in _KINDS.items():
    for _names, _size in _table.items():
        for _name in _names.split("|"):
            _UNITS.setdefault(_name, []).append((_kind, F(_size)))
_ANY = "|".join(sorted(map(re.escape, _UNITS), key=len, reverse=True))
_ASK = re.compile(r"(半|%s)个?(半)?(%s)地?(?:等于|相当于|换算成|换成|转换成|转成|合|是|有|=)*(?:多少|几)个?(%s)" % (NUM, _ANY, _ANY))
_INTO = re.compile(r"(半|%s)个?()(%s)(?:换算成|换成|转换成|转成|转|化成)(%s)" % (NUM, _ANY, _ANY))
_PAIR = re.compile(r"(%s)个?(%s)(%s)个?(%s)(?:等于|相当于|换算成|换成|合|是|有|=)*(?:多少|几)个?(%s)" % (NUM, _ANY, NUM, _ANY, _ANY))
# 「一米八」「1米75」= 1.8 米、1.75 米
_HEIGHT = re.compile(r"([一二两三四五六七八九\d]+)米([一二三四五六七八九]{1,2}|\d{1,2})(?![\d十百]|%s)" % _ANY)
_HEAT = re.compile(r"(-?%s)(?:度)?(华氏度|华氏|摄氏度|摄氏|°?f|°?c|度)(?:等于|是|换算成|转换成|转成|转|相当于|=)*(?:多少|几)?(华氏度|华氏|摄氏度|摄氏|°?f|°?c)" % NUM)


def respond(turn):
    text = turn.n.replace(" ", "")
    hit = _HEAT.search(text) or _HEAT.search(re.sub("(华氏|摄氏)(-?%s)度?" % NUM, r"\2\1", text))
    if hit:
        value = to_number(hit.group(1).lstrip("-"))
        value = -value if hit.group(1).startswith("-") else value
        source = "f" if re.search("华|f", hit.group(2)) else "c"
        target = "f" if re.search("华|f", hit.group(3)) else "c"
        if hit.group(2) == "度":
            source = "c" if target == "f" else "f"
        if source != target:
            result = value * 9 / 5 + 32 if source == "c" else (value - 32) * 5 / 9
            names = {"c": "℃", "f": "℉"}
            return [Reply(640, "%s%s = %s%s。" % (show(value), names[source], show(round(result, 1)), names[target]))]
    double = _PAIR.search(text)
    if double:
        first, big, second, small, wanted = double.groups()
        sizes = [dict(_UNITS[name]) for name in (big, small, wanted)]
        kind = next((kind for kind in sizes[0] if kind in sizes[1] and kind in sizes[2]), None)
        if kind:
            first, second = to_number(first), to_number(second)
            total = (first * sizes[0][kind] + second * sizes[1][kind]) / sizes[2][kind]
            return [Reply(645, "%s%s%s%s = %s %s。" % (show(first), big, show(second), small, show(total), wanted))]
    text = _HEIGHT.sub(lambda hit: "%s.%s米" % (show(to_number(hit.group(1))), "".join(
        show(to_number(digit)) for digit in hit.group(2))), text)
    hit = _ASK.search(text) or _INTO.search(text)
    if not hit:
        return []
    amount = to_number(hit.group(1))
    if amount is None:
        return []
    if hit.group(2):
        amount += F(1, 2)
    for kind, size in _UNITS[hit.group(3)]:
        for other, small in _UNITS[hit.group(4)]:
            if kind == other and hit.group(3) != hit.group(4):
                result = amount * size / small
                note = "（按 1 GB = 1024 MB 算）" if kind == "数据" else ""
                return [Reply(640, "%s%s = %s %s%s。" % (show(amount), hit.group(3), show(result), hit.group(4), note))]
    if hit.group(3) != hit.group(4) and hit.group(4) not in ("天", "日", "分", "两", "里", "方"):
        return [Reply(605, "%s和%s不是同一类单位，换算不了。" % (hit.group(3), hit.group(4)))]
    return []
