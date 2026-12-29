"""读懂一行中文：全半角、繁简、语言判断、中文数字。"""
import os
import re
import unicodedata
from fractions import Fraction

DATA = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data")
CJK = r"\u3400-\u4dbf\u4e00-\u9fff"
_CJK_RE = re.compile("[%s]" % CJK)


def data_lines(name):
    """data/ 下一个文本文件的有效行（去掉空行和 # 注释）。"""
    with open(os.path.join(DATA, name), encoding="utf-8") as handle:
        for line in handle:
            line = line.strip()
            if line and not line.startswith("#"):
                yield line


def _load_t2s():
    table = {ord(pair[0]): pair[1] for line in data_lines("t2s.txt") for pair in line.split()}
    table[ord("妳")] = "你"
    table[ord("乾")] = "干"
    table[ord("著")] = "著"  # 著名/著作；「看著」这类在 simplify 里处理
    return table


_T2S = _load_t2s()
_ZHE = re.compile("(?<=[看听走跑坐站躺睡等拿带抱跟想笑哭忙活开穿戴住吃喝活对接沿顺随朝向])著(?![名作])")


def simplify(text):
    """繁体转简体（逐字）。乾隆、乾坤里的「乾」保留。"""
    kept = re.sub("乾(?=[隆坤])", "\ue000", text)
    return _ZHE.sub("着", kept.translate(_T2S)).replace("\ue000", "乾")


def normalize(text):
    """统一全半角、大小写、繁简；去掉汉字旁边的空格，保留标点。"""
    text = "".join(ch for ch in unicodedata.normalize("NFKC", text)
                   if ch in "\n\t" or unicodedata.category(ch)[0] != "C")
    text = simplify(text).lower()
    text = re.sub(r"\s+", " ", text).strip()
    return re.sub(r"(?<=[%s,。?!、;:]) | (?=[%s,。?!、;:])" % (CJK, CJK), "", text)


_PUNCT = re.compile(r"[^\w+%.#-]|_")
_LEAD = re.compile(
    r"^(?:请问一下|请问|问一下|问下|我想问一下|我想问问|我想问|想问一下|想问|我想知道|你知道|你知不知道|知道|"
    r"能不能告诉我|可以告诉我|能告诉我|告诉我|麻烦你?|不好意思|对了|话说|诶|哎|欸|嗯+|呃+|额+|那个|pybot)+(?=.)")
_TAIL = re.compile(r"(?<=.)[啊呀呢吧嘛哦哈啦哇喔噢耶呗哟哒~]+$")


def bare(text):
    """去掉标点和空格，只留字词。"""
    return _PUNCT.sub("", text)


def core(text):
    """再去掉开头的客套话和句尾语气词，便于整句匹配。"""
    stripped = _TAIL.sub("", _LEAD.sub("", bare(text)))
    return stripped or bare(text)


# ---------------------------------------------------------------- 语言

# 中英文聊天里都会冒出来的短词：跟着当前对话的语言走。
_SHARED = {"ok", "okay", "hi", "hello", "hey", "bye", "byebye", "haha", "hahaha", "lol", "yes", "no",
           "wow", "emo", "thx", "thanks", "sorry", "cool", "nice", "good", "xswl", "yyds", "pybot", "omg"}


def detect(text, last=None):
    """这一行该由哪个引擎回答："zh" 或 "en"。last 是上一轮的语言。"""
    cjk = len(_CJK_RE.findall(text))
    words = re.findall(r"[A-Za-z][A-Za-z']*", text)
    if cjk:
        # 英文句子里夹着一两个汉字（例如 my name is 小明）仍算英文。
        return "en" if len(words) >= 3 and len(words) > cjk else "zh"
    if not words or (last and all(word.lower() in _SHARED for word in words)):
        return last or "zh"
    if re.fullmatch(r"[\d\s.+\-*/x()=?%^]+", text):
        return last or "zh"
    return "en"


# ---------------------------------------------------------------- 数字

_DIGIT = {c: i for i, c in enumerate("零一二三四五六七八九")}
_DIGIT.update({"〇": 0, "两": 2, "俩": 2})
_UNIT = {"十": 10, "百": 100, "千": 1000, "万": 10 ** 4, "亿": 10 ** 8}
NUM = r"(?:\d[\d.]*[十百千万亿]*|[零〇一二两三四五六七八九十百千万亿]+(?:点[零〇一二三四五六七八九]+[万亿]?)?)"


def to_number(text):
    """「三千五」「两万五千」「3.5万」「二零二六」→ Fraction；不是数字则 None。"""
    text = text.strip()
    if text == "半":
        return Fraction(1, 2)
    if not re.fullmatch(NUM, text):
        return None
    point = re.fullmatch(r"([零〇一二两三四五六七八九十百千万亿]+)点([零〇一二三四五六七八九]+)([万亿]?)", text)
    if point:
        whole = to_number(point.group(1))
        digits = "".join(str(_DIGIT[ch]) for ch in point.group(2))
        return (whole + Fraction(int(digits), 10 ** len(digits))) * _UNIT.get(point.group(3), 1)
    total = section = Fraction(0)
    number = unit = None
    for token in re.findall(r"\d+(?:\.\d+)?|[^\d.]", text):
        if token in _UNIT:
            unit = _UNIT[token]
            if unit >= 10 ** 4:
                # 「三亿五千万」的万只乘五千；「三万亿」的亿要乘前面全部
                high = total if unit == 10 ** 4 and total >= 10 ** 8 else 0
                total = high + (total - high + section + (number or 0) or 1) * unit
                section = Fraction(0)
            else:
                section += (1 if number is None else number) * unit
            number = None
        elif token in _DIGIT:
            digit = _DIGIT[token]
            if digit == 0 and unit:
                unit = 0  # 一百零五：后面的数字不是「一百五」
            number = digit if number is None else number * 10 + digit
        else:
            number, unit = Fraction(token), 0
    if number is not None and unit and unit >= 100 and 0 < number < 10:
        number = number * unit // 10  # 一百五 = 150，两万五 = 25000
    return Fraction(total + section + (number or 0))


def show(number):
    """给人看的数字：整数照写，有限小数写全，其余保留四位并标「约」。"""
    number = Fraction(number)
    if number.denominator == 1:
        return str(number.numerator)
    rounded = round(number, 6)
    if rounded == number:
        return ("%.6f" % float(number)).rstrip("0").rstrip(".") if abs(number) < 10 ** 9 else str(float(number))
    value = float(number)
    if abs(value) < 0.001:
        return "约 %.3g" % value
    return "约 " + ("%.4f" % value).rstrip("0").rstrip(".")


def is_question(text):
    return bool(re.search(r"[?]|吗|什么|啥|怎么|怎样|如何|为何|哪|谁|几[个号点岁天年月]|多少|多久|多大|多高|多远|"
                          r"是不是|能不能|可不可以|要不要|会不会|有没有|好不好|行不行|咋|呢$", text))
