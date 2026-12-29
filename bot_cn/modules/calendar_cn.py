"""日期、星期、农历、节日、节气、生肖、星座。"""
import datetime
import re

from .. import lunar
from ..runtime import Reply
from ..text import NUM, to_number

WEEK = "一二三四五六日"
now = datetime.datetime.now  # 测试里会换掉它

_FIXED = {"元旦": (1, 1), "情人节": (2, 14), "妇女节": (3, 8), "植树节": (3, 12), "愚人节": (4, 1), "劳动节": (5, 1),
          "青年节": (5, 4), "儿童节": (6, 1), "建党节": (7, 1), "建军节": (8, 1), "教师节": (9, 10), "国庆节": (10, 1),
          "万圣节": (10, 31), "双十一": (11, 11), "平安夜": (12, 24), "圣诞节": (12, 25), "跨年夜": (12, 31)}
_LUNAR = {"春节": (1, 1), "元宵节": (1, 15), "端午节": (5, 5), "七夕": (7, 7), "中元节": (7, 15), "中秋节": (8, 15),
          "重阳节": (9, 9), "腊八节": (12, 8), "除夕": (12, 0)}
_FLOAT = {"母亲节": (5, 6, 2), "父亲节": (6, 6, 3), "感恩节": (11, 3, 4)}  # (月, 星期几 0=周一, 第几个)
_ALIAS = {"过年": "春节", "大年初一": "春节", "新年": "春节", "年三十": "除夕", "大年三十": "除夕", "元宵": "元宵节",
          "端午": "端午节", "七夕节": "七夕", "中秋": "中秋节", "重阳": "重阳节", "腊八": "腊八节", "圣诞": "圣诞节",
          "五一": "劳动节", "六一": "儿童节", "十一国庆": "国庆节", "国庆": "国庆节", "十一": "国庆节", "双11": "双十一",
          "三八节": "妇女节", "清明节": "清明"}
_NAMES = "|".join(sorted(list(_FIXED) + list(_LUNAR) + list(_FLOAT) + list(_ALIAS) + lunar.TERMS, key=len, reverse=True))
_SIGNS = [(1, 20, "水瓶座"), (2, 19, "双鱼座"), (3, 21, "白羊座"), (4, 20, "金牛座"), (5, 21, "双子座"), (6, 22, "巨蟹座"),
          (7, 23, "狮子座"), (8, 23, "处女座"), (9, 23, "天秤座"), (10, 24, "天蝎座"), (11, 23, "射手座"), (12, 22, "摩羯座")]
_NEAR = {"大前天": -3, "前天": -2, "昨天": -1, "昨日": -1, "今天": 0, "今日": 0, "今儿": 0, "明天": 1, "明日": 1, "明儿": 1,
         "后天": 2, "大后天": 3}
_DAY = r"(?:(%s)年)?(%s)月(%s)[日号]?" % (r"\d{4}|[零〇一二三四五六七八九]{4}", NUM, NUM)


def say(day, year=True):
    return "%s%d月%d日，星期%s" % ("%d年" % day.year if year else "", day.month, day.day, WEEK[day.weekday()])


def festival(name, year):
    """节日或节气在某个公历年的日期（除夕、腊八按其所在的公历日期归年）。"""
    name = _ALIAS.get(name, name)
    if name in _FIXED:
        return datetime.date(year, *_FIXED[name])
    if name in _FLOAT:
        month, weekday, nth = _FLOAT[name]
        first = datetime.date(year, month, 1)
        return first + datetime.timedelta((weekday - first.weekday()) % 7 + 7 * (nth - 1))
    if name in _LUNAR:
        for lunar_year in (year - 1, year):
            day = lunar.to_solar(lunar_year, *_LUNAR[name])
            if day and day.year == year:
                return day
        return None
    return lunar.term_date(year, name)


def names_of(day):
    found = [name for name in list(_FIXED) + list(_LUNAR) + list(_FLOAT) if festival(name, day.year) == day]
    term = lunar.term_on(day)
    return found + ([term] if term else [])


def sign(month, day):
    current = "摩羯座"
    for start_month, start_day, name in _SIGNS:
        if (month, day) >= (start_month, start_day):
            current = name
    return current


def read_day(text, today):
    """文字里的日期 → (date, 写法)。"""
    hit = re.search(r"(\d{4})[-/.](\d{1,2})[-/.](\d{1,2})", text) or re.search(_DAY, text)
    if hit:
        year, month, day = hit.groups()
        if year:
            year = int(year) if year.isdigit() else int(to_number(year))
        try:
            return datetime.date(year or today.year, int(to_number(month)), int(to_number(day))), bool(year)
        except (ValueError, TypeError):
            return None
    for word in sorted(_NEAR, key=len, reverse=True):
        if word in text:
            return today + datetime.timedelta(_NEAR[word]), True
    hit = re.search("(%s)(天|周|个?星期|个?礼拜)(以?后|之后|以?前|之前)" % NUM, text)
    if hit:
        count = int(to_number(hit.group(1))) * (1 if hit.group(2) == "天" else 7)
        try:
            return today + datetime.timedelta(count if "后" in hit.group(3) else -count), True
        except OverflowError:
            return None
    hit = re.search("(上+|下+|这|本)?个?(?:周|星期|礼拜)([一二三四五六日天])", text)
    if hit:
        weeks = {"上": -1, "下": 1}.get((hit.group(1) or "这")[0], 0) * len(hit.group(1) or "一")
        offset = WEEK.index(hit.group(2).replace("天", "日")) - today.weekday()
        return today + datetime.timedelta(offset + 7 * weeks), True
    return None


def respond(turn):
    text, moment = turn.t, now()
    today = moment.date()
    if turn.whole("(?:现在|北京时间|当前)?(?:是)?(?:几点|几点钟|什么时间|时间)(?:了|啦)?|现在(?:的)?时间(?:是多少)?"):
        return [Reply(560, "现在是 %02d:%02d（按这台电脑的时钟）。" % (moment.hour, moment.minute))]

    # ---- 生肖、星座、干支
    hit = re.search("(\\d{4}|[零〇一二三四五六七八九]{4})年?(?:出生|生)?(?:的人?)?(?:是|属)?(?:什么|啥|哪个)?(?:属相|生肖|属什么|属啥|年$)", text)
    if hit or re.search("(今年|明年|去年|后年)(?:是|属)?(?:什么|啥|哪个)(?:属相|生肖|年)|(今年|明年|去年|后年)(?:生肖|属什么)", text):
        if hit:
            year = int(to_number(hit.group(1)))
        else:
            # 「今年」按农历年算：春节前还是上一个生肖
            base = (lunar.from_solar(today) or (today.year,))[0]
            year = base + {"今": 0, "明": 1, "去": -1, "后": 2}[re.search("[今明去后](?=年)", text).group()]
        note = ""
        if year in lunar.YEARS:
            start = lunar.YEARS[year][0]
            note = "从%d年%d月%d日春节算起。" % (start.year, start.month, start.day)
        return [Reply(560, "%d年是%s年，属%s，%s" % (year, lunar.ganzhi(year), lunar.animal(year), note or "以春节为界。"),
                      slot=("year", hit.group(1), turn.n) if hit else None)]
    if re.search("星座", text):
        found = read_day(turn.n, today)
        if found:
            day = found[0]
            return [Reply(560, "%d月%d日是%s。" % (day.month, day.day, sign(day.month, day.day)))]
    if re.search("闰年", text) and re.search(r"\d{4}|今年|明年", text):
        year = re.search(r"\d{4}", text)
        year = int(year.group()) if year else today.year + ("明年" in text)
        leap = year % 4 == 0 and (year % 100 != 0 or year % 400 == 0)
        return [Reply(560, "%d年%s闰年，2月有%d天。" % (year, "是" if leap else "不是", 29 if leap else 28))]
    hit = re.search("(?:(\\d{4})年)?(%s)月(?:份)?(?:有|一共)?(?:多少|几)天" % NUM, text)
    if hit:
        month, year = int(to_number(hit.group(2))), int(hit.group(1) or today.year)
        if 1 <= month <= 12:
            size = (datetime.date(year + month // 12, month % 12 + 1, 1) - datetime.date(year, month, 1)).days
            return [Reply(560, "%d年%d月有 %d 天。" % (year, month, size))]

    hit = re.search("(这|本|上|下)个?月(?:一共|总共)?有?(?:多少|几)天", text)
    if hit:
        index = today.year * 12 + today.month - 1 + {"上": -1, "下": 1}.get(hit.group(1), 0)
        year, month = divmod(index, 12)
        following = datetime.date((index + 1) // 12, (index + 1) % 12 + 1, 1)
        return [Reply(560, "%d年%d月有 %d 天。" % (year, month + 1, (following - datetime.date(year, month + 1, 1)).days))]

    # ---- 节日和节气
    hit = re.search("(?:(\\d{4})年|(今年|明年|去年|后年))?的?(%s)" % _NAMES, text)
    asks_when = re.search("几天|多久|多少天|几号|哪天|哪一天|什么时候|啥时候|几月|星期几|周几|礼拜几|日期", text)
    if hit and asks_when and not re.search("放|休|假", text):
        shown = hit.group(3)
        if hit.group(1) or hit.group(2):
            year = int(hit.group(1)) if hit.group(1) else today.year + {"今": 0, "明": 1, "去": -1, "后": 2}[hit.group(2)[0]]
            day = festival(shown, year) if 1901 <= year <= 2099 else None
            if not day:
                return [Reply(560, "%d年超出我的历法表了，我只查得到 1901 到 2099 年。" % year)]
        else:
            day = festival(shown, today.year)
            if not day or day < today:
                day = festival(shown, today.year + 1)
        away = (day - today).days
        when = "就是今天" if away == 0 else "还有 %d 天" % away if away > 0 else "已经过去 %d 天了" % -away
        return [Reply(565, "%s是%s，%s。" % (shown, say(day), when), slot=("festival", shown, turn.n))]

    # ---- 某一天
    found = read_day(turn.n, today)
    if re.search("农历|阴历|老黄历", text) and (found or re.search("今|现在|什么|多少|几", text)):
        day = found[0] if found else today
        name = lunar.name(day)
        if name:
            year = lunar.from_solar(day)[0]
            return [Reply(560, "%d年%d月%d日是农历%s年%s。" % (day.year, day.month, day.day, lunar.ganzhi(year), name))]
        return [Reply(560, "这一天超出我的农历表了，我只有 1900 到 2100 年。")]
    if found:
        day, exact = found
        if re.search("(?:距离?|离|到).*(?:多少天|几天|多久)|(?:还有|还剩|过去了?|过了)(?:多少天|几天|多久)|倒计时", text):
            if not exact and day < today:
                day = datetime.date(day.year + 1, day.month, min(day.day, 28) if day.month == 2 else day.day)
            away = (day - today).days
            return [Reply(560, "%s，%s。" % (say(day), "就是今天" if away == 0 else "还有 %d 天" % away if away > 0 else "已经过去 %d 天了" % -away))]
        if re.search("星期几|周几|礼拜几|几号|多少号|几月几|什么日子|哪天|哪一天|日期|什么节|过节", text):
            extra = names_of(day)
            tail = "，%s" % "、".join(extra) if extra else "，不是什么节日" if "节" in text else ""
            return [Reply(560, "%s是%s，农历%s%s。" % (_word(text, "那天"), say(day), lunar.name(day) or "超出表的范围", tail))]
    if turn.whole("(?:现在|今天)?(?:是)?(?:星期几|周几|几号|几月几号|几月几日|什么日子|日期|礼拜几)(?:了)?|今年(?:是)?(?:哪一年|几几年|哪年|多少年)|现在(?:是)?(?:哪一年|几几年|哪年)"):
        return [Reply(560, "今天是%s，农历%s。" % (say(today), lunar.name(today)))]
    return []


def _word(text, otherwise):
    return next((word for word in sorted(_NEAR, key=len, reverse=True) if word in text), otherwise)
