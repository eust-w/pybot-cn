"""农历和节气。

农历用 data/lunar.txt 的 1900–2100 年月份表（由 lunar_python 生成，并用 lunardate 核对过）。
节气按太阳视黄经计算（低精度公式，误差约 0.01°，折合一刻钟左右）。
"""
import datetime
import math

from .text import data_lines

STEMS, BRANCHES, ANIMALS = "甲乙丙丁戊己庚辛壬癸", "子丑寅卯辰巳午未申酉戌亥", "鼠牛虎兔龙蛇马羊猴鸡狗猪"
MONTHS = ["正", "二", "三", "四", "五", "六", "七", "八", "九", "十", "冬", "腊"]
TERMS = ["春分", "清明", "谷雨", "立夏", "小满", "芒种", "夏至", "小暑", "大暑", "立秋", "处暑", "白露",
         "秋分", "寒露", "霜降", "立冬", "小雪", "大雪", "冬至", "小寒", "大寒", "立春", "雨水", "惊蛰"]


def _load():
    years = {}
    for line in data_lines("lunar.txt"):
        year, start, leap, sizes = line.split()
        months, number = [], 0
        for index, bit in enumerate(sizes):
            is_leap = int(leap) != 0 and index == int(leap)
            number += 0 if is_leap else 1
            months.append((number, is_leap, 29 + int(bit)))
        years[int(year)] = (datetime.date(int(year), int(start[:2]), int(start[2:])), months)
    return years


YEARS = _load()


def from_solar(day):
    """公历 → (农历年, 月, 是否闰月, 日)；超出 1900–2100 返回 None。"""
    for year in (day.year, day.year - 1):
        if year in YEARS and day >= YEARS[year][0]:
            left = (day - YEARS[year][0]).days
            for number, leap, size in YEARS[year][1]:
                if left < size:
                    return year, number, leap, left + 1
                left -= size
    return None


def to_solar(year, month, day):
    """农历（非闰月）→ 公历；没有这一天返回 None。month=12, day=0 表示除夕。"""
    if year not in YEARS:
        return None
    start, months = YEARS[year]
    if (month, day) == (12, 0):
        return start + datetime.timedelta(sum(size for _, _, size in months) - 1)
    passed = 0
    for number, leap, size in months:
        if number == month and not leap:
            return start + datetime.timedelta(passed + day - 1) if 1 <= day <= size else None
        passed += size
    return None


def day_name(day):
    if day <= 10:
        return "初" + "一二三四五六七八九十"[day - 1]
    if day in (20, 30):
        return "二十" if day == 20 else "三十"
    return "十廿"[day // 10 - 1] + "一二三四五六七八九"[day % 10 - 1]


def name(day):
    found = from_solar(day)
    if not found:
        return None
    _, month, leap, number = found
    return "%s%s月%s" % ("闰" if leap else "", MONTHS[month - 1], day_name(number))


def ganzhi(year):
    return STEMS[(year - 4) % 10] + BRANCHES[(year - 4) % 12]


def animal(year):
    return ANIMALS[(year - 4) % 12]


def _sun_longitude(moment):
    """太阳视黄经（度）。moment 是 UTC。Meeus《天文算法》第 25 章低精度公式。"""
    days = (moment - datetime.datetime(2000, 1, 1, 12)).total_seconds() / 86400 + 69 / 86400
    t = days / 36525
    mean = 280.46646 + 36000.76983 * t + 0.0003032 * t * t
    m = math.radians(357.52911 + 35999.05029 * t - 0.0001537 * t * t)
    centre = ((1.914602 - 0.004817 * t - 0.000014 * t * t) * math.sin(m)
              + (0.019993 - 0.000101 * t) * math.sin(2 * m) + 0.000289 * math.sin(3 * m))
    omega = math.radians(125.04 - 1934.136 * t)
    return (mean + centre - 0.00569 - 0.00478 * math.sin(omega)) % 360


# 交节时刻离午夜只有几分钟、低精度公式会差一天的年份（与 lunar_python 逐年核对，1950–2100）
_NEAR_MIDNIGHT = {(1950, "谷雨"): (4, 20), (1978, "小雪"): (11, 23), (2008, "小满"): (5, 21), (2014, "惊蛰"): (3, 6),
                  (2016, "小暑"): (7, 7), (2045, "小暑"): (7, 7), (2047, "惊蛰"): (3, 6), (2051, "春分"): (3, 20),
                  (2082, "大寒"): (1, 20), (2084, "芒种"): (6, 5), (2097, "立夏"): (5, 5)}


def term_date(year, term):
    """某年某个节气的北京时间日期。"""
    if (year, term) in _NEAR_MIDNIGHT:
        return datetime.date(year, *_NEAR_MIDNIGHT[year, term])
    target = TERMS.index(term) * 15
    low = datetime.datetime(year, 3, 20) + datetime.timedelta(target / 360 * 365.2422)
    if TERMS.index(term) >= 19:  # 小寒到惊蛰在公历年初
        low -= datetime.timedelta(365.2422)
    low, high = low - datetime.timedelta(6), low + datetime.timedelta(6)
    for _ in range(40):
        middle = low + (high - low) / 2
        if (_sun_longitude(middle) - target + 180) % 360 - 180 < 0:
            low = middle
        else:
            high = middle
    return (high + datetime.timedelta(hours=8)).date()


def term_on(day):
    return next((term for term in TERMS if term_date(day.year, term) == day), None)
