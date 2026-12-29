"""算术、百分比、打折、比大小、质数、小应用题。全程用分数，不会算出 0.30000000000000004。"""
import math
import re
from fractions import Fraction

from ..runtime import Reply
from ..text import NUM, show, to_number

LIMIT = 10 ** 60


class Bad(Exception):
    """给用户看的计算错误。"""


def _numbers(text):
    return re.sub(NUM, lambda hit: "(%s)" % to_number(hit.group()) if to_number(hit.group()) is not None
                  else hit.group(), text)


def rewrite(text):
    """把「三加五乘以二」这样的话改写成算式；改不成返回 None。"""
    s = text.replace(" ", "")
    s = re.sub(r"^(?:请问|请|帮我|麻烦|你)*(?:计算一下|计算|算一下|算算|算一算|算)?(?:一下)?[,:]?", "", s)
    s = re.sub(r"[,。?!=]*(?:等于|是|得|结果是|一共是)?(?:几|多少|什么|啥)?(?:钱|块钱|元)?[呢啊呀?=。!]*$", "", s)
    s = re.sub(r"(\d),(?=\d{3}(?!\d))", r"\1", s)
    s = re.sub("(?<=\\d)(?:元|块钱|块)", "", s)
    n = NUM
    s = re.sub("百分之(%s)" % n, r"\1%", s)
    s = re.sub("(%s)分之(%s)" % (n, n), r"(\2/\1)", s)
    s = re.sub("打(%s)折(?:后|以后|之后)?" % n, lambda hit: "*(%s)" % _discount(hit.group(1)), s)
    s = re.sub("根号(%s)|(%s)(?:的平方根|开平方|开根号)" % (n, n), lambda hit: "sqrt(%s)" % (hit.group(1) or hit.group(2)), s)
    s = re.sub("的?平方(?!根)", "**2", s)
    s = re.sub("的?立方(?!根)", "**3", s)
    s = re.sub("的(%s)次方|的(%s)次幂" % (n, n), lambda hit: "**(%s)" % (hit.group(1) or hit.group(2)), s)
    s = s.replace("^", "**").replace("²", "**2").replace("³", "**3")
    s = re.sub(r"(%s)%%" % n, r"(\1/100)", s)
    s = re.sub(r"(?<=[\d)零一二两三四五六七八九十百千万亿])的(?=[(\d])", "*", s)
    for words, sign in (("加上|加|\\+", "+"), ("减去|减|−|–", "-"), ("乘以|乘上|乘|×|x|╳", "*"), ("除以|÷", "/")):
        s = re.sub(words, sign, s)
    s = _numbers(s)
    s = s.replace("(", "(").replace(")", ")")
    if not re.fullmatch(r"(?:sqrt|[\d.+\-*/()])+", s) or not re.search(r"[+\-*/]|sqrt", re.sub(r"^\(?-", "", s)):
        return None
    return s


def _discount(word):
    value = to_number(word)
    if value is None:
        return "0"
    # 八折=0.8，八五折/85折=0.85
    while value >= 10:
        value /= 10
    return str(value / 10)


class _Parser:
    """小的递归下降求值器：+ - * / ** () sqrt。不用 eval。"""

    def __init__(self, text):
        self.tokens = re.findall(r"\d+\.?\d*|\*\*|sqrt|[+\-*/()]", text)
        self.at = 0
        if "".join(self.tokens) != text:
            raise ValueError(text)

    def peek(self):
        return self.tokens[self.at] if self.at < len(self.tokens) else ""

    def take(self):
        self.at += 1
        return self.tokens[self.at - 1]

    def parse(self):
        value = self.sum()
        if self.peek():
            raise ValueError("多余的内容")
        return value

    def sum(self):
        value = self.product()
        while self.peek() in ("+", "-"):
            value = value + self.product() if self.take() == "+" else value - self.product()
        return value

    def product(self):
        value = self.signed()
        while self.peek() in ("*", "/"):
            if self.take() == "*":
                value *= self.signed()
            else:
                below = self.signed()
                if below == 0:
                    raise Bad("0 不能做除数，这个算式没有意义。")
                value /= below
        return value

    def signed(self):
        if self.peek() in ("+", "-"):
            return self.signed() if self.take() == "+" else -self.signed()
        return self.power()

    def power(self):
        base = self.atom()
        if self.peek() != "**":
            return base
        self.take()
        up = self.signed()
        if base == 0 and up < 0:
            raise Bad("0 没有负数次方。")
        if up.denominator != 1:
            if base < 0:
                raise Bad("负数开方得不到实数。")
            return Fraction(float(base) ** float(up))
        if abs(up) * max(1, len(str(abs(base.numerator))), len(str(base.denominator))) > 400:
            raise Bad("这个数太大了，我就不写出来了。")
        return base ** int(up)

    def atom(self):
        if self.peek() == "":
            raise ValueError("算式不完整")
        token = self.take()
        if token == "(":
            value = self.sum()
            if self.peek() != ")":
                raise ValueError("括号不配对")
            self.take()
            return value
        if token == "sqrt":
            value = self.atom()
            if value < 0:
                raise Bad("负数开平方得不到实数。")
            top, below = math.isqrt(value.numerator), math.isqrt(value.denominator)
            if top * top == value.numerator and below * below == value.denominator:
                return Fraction(top, below)
            return Fraction(math.sqrt(value))
        return Fraction(token)


def calculate(text):
    return _Parser(text).parse()


def _is_prime(n):
    return n > 1 and all(n % i for i in range(2, math.isqrt(n) + 1))


def _factors(n):
    out, d = [], 2
    while d * d <= n:
        while n % d == 0:
            out.append(d)
            n //= d
        d += 1
    return out + ([n] if n > 1 else [])


_LESS = "吃掉|吃了|送给|送了|送|给了|给|卖了|卖掉|卖|丢了|丢|用了|用掉|花了|花|借给|坏了|飞走|走了|拿走|扔了|少了|喝了|下车"
_MORE = "又买|买了|买|捡了|捡到|得到|又来|来了|收到|妈妈给我|给我|多了|拿到|摘了|赚了|上车"


def _story(text):
    """「我有5个苹果，吃了2个，还剩几个」"""
    if not re.search("还剩|剩下|还有|现在有|一共有|总共有|剩", text) or not re.search("几|多少", text):
        return None
    start = re.search("(?:有|带了?|买了)(%s)([^\\d,。]{0,4})" % NUM, text)
    if not start:
        return None
    value, unit, steps = to_number(start.group(1)), start.group(2)[:1], [show(to_number(start.group(1)))]
    rest = text[start.end():]
    for hit in re.finditer("(%s|%s)[^,。\\d]{0,4}?(%s)" % (_MORE, _LESS, NUM), rest):
        amount = to_number(hit.group(2))
        more = re.fullmatch(_MORE, hit.group(1))
        value = value + amount if more else value - amount
        steps.append(("+ " if more else "- ") + show(amount))
    if len(steps) < 2:
        return None
    if value < 0:
        return "按这个说法不够减：%s = %s。是不是哪个数写错了？" % (" ".join(steps), show(value))
    return "%s = %s，所以是 %s%s。" % (" ".join(steps), show(value), show(value), unit if re.match("[个只本块元支颗条张人]", unit or " ") else "")


def respond(turn):
    text = turn.n.replace(" ", "")
    cage = re.search("鸡兔同笼", text) and re.search("头.*?(%s)|(%s)个?头" % (NUM, NUM), text)
    if cage:
        heads = re.search("(%s)个?头|头[^\\d零一二两三四五六七八九十百]*(%s)" % (NUM, NUM), text)
        feet = re.search("(%s)[只条个]?[脚腿足]|[脚腿足][^\\d零一二两三四五六七八九十百]*(%s)" % (NUM, NUM), text)
        if heads and feet:
            h, f = (int(to_number(hit.group(1) or hit.group(2))) for hit in (heads, feet))
            rabbits = Fraction(f - 2 * h, 2)
            if rabbits.denominator == 1 and 0 <= rabbits <= h:
                return [Reply(620, "假设全是鸡，有 %d 只脚，还差 %d 只，每换一只兔多 2 只脚：兔 %d 只，鸡 %d 只。"
                              % (2 * h, f - 2 * h, rabbits, h - rabbits))]
            return [Reply(620, "头 %d、脚 %d 凑不出整数只的鸡和兔，题目的数可能有误。" % (h, f))]

    hit = re.search("(-?%s)(?:和|跟|与|还是|,)(-?%s)(?:哪个|哪一个|谁|比)(?:更|比较)?(大|小)" % (NUM, NUM), text)
    if hit:
        a, b = (_signed(hit.group(i)) for i in (1, 2))
        if a is not None and b is not None:
            if a == b:
                return [Reply(620, "一样大，都是 %s。" % show(a))]
            big, small = max(a, b), min(a, b)
            return [Reply(620, "%s 更%s：%s > %s。" % (show(big if hit.group(3) == "大" else small), hit.group(3),
                                                   show(big), show(small)))]

    hit = re.search("(%s)(?:是不是|是)(?:一个)?(质数|素数|偶数|奇数)" % NUM, text)
    if hit:
        value = to_number(hit.group(1))
        if value is not None and value.denominator == 1 and value < 10 ** 12:
            n, kind = int(value), hit.group(2)
            if kind in "偶数奇数":
                return [Reply(620, "%d 是%s。" % (n, "偶数" if n % 2 == 0 else "奇数"))]
            if _is_prime(n):
                return [Reply(620, "是，%d 是%s，只能被 1 和它自己整除。" % (n, kind))]
            return [Reply(620, "不是，%d %s。" % (n, "= " + " × ".join(map(str, _factors(n))) if n > 1 else "按定义不算" + kind))]

    hit = re.search("(%s)(?:和|跟|与|,)(%s)的?最(大公约数|大公因数|小公倍数)" % (NUM, NUM), text)
    if hit:
        a, b = int(to_number(hit.group(1))), int(to_number(hit.group(2)))
        if a and b:
            common = math.gcd(a, b)
            return [Reply(620, "%d 和 %d 的最%s是 %d。" % (a, b, hit.group(3), a * b // common if "倍" in hit.group(3) else common))]

    hit = re.search("(%s)分解质因数|分解质因数:?(%s)" % (NUM, NUM), text)
    if hit:
        n = int(to_number(hit.group(1) or hit.group(2)))
        if 1 < n < 10 ** 12:
            return [Reply(620, "%d = %s。" % (n, " × ".join(map(str, _factors(n)))))]

    hit = re.search("(%s)的阶乘|(%s)!$" % (NUM, NUM), text)
    if hit and (hit.group(1) or hit.group() == text):
        value = to_number(hit.group(1) or hit.group(2))
        if value is not None and value.denominator != 1:
            return [Reply(620, "只有自然数才有阶乘。")]
        if value is not None and value <= 30:
            return [Reply(620, "%d! = %d。" % (value, math.factorial(int(value))))]
        return [Reply(620, "这个数太大了，我就不写出来了。")]
    each = "[个只本斤件张瓶盒支袋杯条块份]"
    hit = re.search("(%s)%s[^\\d,。]{0,6}?,?(?:每|一)%s(%s)(?:元|块)钱?.*(?:多少|几块)" % (NUM, each, each, NUM), text)
    if hit:
        count, price = to_number(hit.group(1)), to_number(hit.group(2))
        return [Reply(610, "%s × %s = %s，一共 %s 元。" % (show(count), show(price), show(count * price), show(count * price)))]

    if re.fullmatch(r"\d{4}-\d{1,2}(-\d{1,2})?|[\d-]{11,}|\d{4}/\d{1,2}/\d{1,2}", text):
        return []
    formula = rewrite(text)
    if formula:
        try:
            value = calculate(formula)
        except Bad as error:
            return [Reply(600, str(error))]
        except (ValueError, OverflowError):
            return []
        if abs(value) > LIMIT:
            return [Reply(600, "这个数太大了，我就不写出来了。")]
        shown = show(value)
        return [Reply(600, "等于 %s。" % shown if not shown.startswith("约") else "%s。" % shown, last_number=str(value))]

    story = _story(text)
    if story:
        return [Reply(590, story)]
    return []


def _signed(word):
    value = to_number(word.lstrip("-"))
    return -value if value is not None and word.startswith("-") else value
