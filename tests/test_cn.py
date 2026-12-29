"""中文引擎和语言路由的测试（不载入英文引擎，一两秒跑完）。

    python -m unittest tests.test_cn
"""
import datetime
import os
import random
import re
import sys
import unittest
from fractions import Fraction
from unittest import mock

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from bot_cn import lunar, router, runtime, text  # noqa: E402
from bot_cn.modules import calendar_cn, maths, scripted  # noqa: E402


def talk(*lines):
    """依次说这些话，返回最后一轮的结果。"""
    memory = {}
    for line in lines:
        result = runtime.turn(line, memory)
    return result


def say(*lines):
    return talk(*lines)["reply"]


class Reading(unittest.TestCase):
    def test_numbers(self):
        for word, value in {"三千五": 3500, "一百零五": 105, "一百五": 150, "两万五千": 25000, "两万五": 25000, "十二": 12,
                            "二零二六": 2026, "3.5万": 35000, "一点五": Fraction(3, 2), "一亿": 10 ** 8, "三点五万": 35000,
                            "一万零三十": 10030, "二十": 20, "0": 0, "三亿五千万": 350000000}.items():
            self.assertEqual(text.to_number(word), value, word)
        self.assertIsNone(text.to_number("苹果"))

    def test_traditional_and_full_width(self):
        self.assertEqual(text.normalize("請問臺灣的首府　在哪？"), "请问台湾的首府在哪?")
        self.assertEqual(text.normalize("１＋２"), "1+2")
        self.assertEqual(text.normalize("乾隆"), "乾隆")

    def test_language(self):
        for line, last, expected in [("你好", None, "zh"), ("hello", None, "en"), ("hello", "zh", "zh"), ("ok", "zh", "zh"),
                                     ("why do onions make you cry", "zh", "en"), ("my name is 小明", None, "en"),
                                     ("apple是什么意思", None, "zh"), ("3+5", None, "zh"), ("3+5", "en", "en"),
                                     ("", None, "zh"), ("", "en", "en"), ("我用iPhone拍照", "en", "zh")]:
            self.assertEqual(text.detect(line, last), expected, line)


class Answers(unittest.TestCase):
    """每行：说的话 → 回复里必须出现的字。"""

    def check(self, table):
        for line, wanted in table.items():
            with self.subTest(line):
                self.assertIn(wanted, say(line))

    def test_maths(self):
        self.check({"三加五等于几": "8", "0.1+0.2": "0.3", "(1+2)*3等于多少": "9", "200的15%是多少": "30", "200元打八折是多少": "160",
                    "300打85折": "255", "9.11和9.9哪个大": "9.9 更大", "根号16": "4", "2的10次方": "1024", "10除以3": "3.3333",
                    "1除以0": "不能做除数", "17是质数吗": "是", "91是质数吗": "7 × 13", "12和18的最大公约数": "是 6",
                    "4和6的最小公倍数": "是 12", "5的阶乘": "120", "我有5个苹果，吃了2个，又买了3个，还剩几个": "= 6",
                    "鸡兔同笼，共有35个头，94只脚，问鸡兔各几只": "兔 12 只，鸡 23 只", "三分之一加六分之一": "0.5",
                    "买3个苹果每个5元一共多少钱": "15 元", "-3+5": "2"})

    def test_calculator_refuses_what_would_hang(self):
        for formula in ("9**9**9", "10**100000", "(2**300)**300"):
            with self.assertRaises(maths.Bad):
                maths.calculate(formula)

    def test_units(self):
        self.check({"三斤等于多少克": "1500 克", "一公里等于几里": "2 里", "100华氏度是多少摄氏度": "37.8℃", "38度是多少华氏度": "100.4℉",
                    "一米八等于多少厘米": "180 厘米", "1米75是多少厘米": "175 厘米", "5英尺10英寸是多少厘米": "177.8", "半斤等于几两": "5 两",
                    "两斤三两是多少克": "1150 克", "3斤等于多少米": "不是同一类"})

    def test_geography(self):
        self.check({"法国的首都是哪里": "巴黎", "日本首都": "东京", "渥太华是哪个国家的首都": "加拿大", "广东的省会": "广州",
                    "粤是哪个省的简称": "广东", "巴西说什么语言": "葡萄牙语", "中国有多少个省": "34", "請問臺灣有什麼好吃的": "珍珠奶茶"})
        self.assertIn("东京", say("法国的首都是哪里", "那日本呢"))

    def test_poems_and_idioms(self):
        self.check({"床前明月光的下一句是什么": "疑是地上霜", "春风又绿江南岸的上一句": "钟山只隔数重山", "静夜思是谁写的": "李白",
                    "背诵水调歌头": "千里共婵娟", "画蛇添足是什么意思": "多此一举", "首当其冲是什么意思": "最先"})

    def test_idiom_chain(self):
        memory = {}
        runtime.turn("成语接龙", memory)
        self.assertIn("开头", runtime.turn("东倒西歪", memory)["reply"])
        first = memory["game"]["last"]
        hint = runtime.turn("提示", memory)["reply"]
        word = hint.split("：")[1].strip("。")
        self.assertEqual(word[0], first[-1])
        runtime.turn(word, memory)
        runtime.turn("不玩了", memory)
        self.assertNotIn("game", memory)

    def test_words(self):
        self.check({"苹果用英语怎么说": "apple", "apple是什么意思": "苹果", "翻译 good morning": "早上好"})

    def test_unknown_things_are_admitted(self):
        self.assertIn("不", say("什么是卟啉症"))
        self.assertEqual(talk("什么是卟啉症")["module"], "fallback")


class Calendar(unittest.TestCase):
    def at(self, year, month, day):
        return mock.patch.object(calendar_cn, "now", lambda: datetime.datetime(year, month, day, 9, 5))

    def test_days(self):
        with self.at(2026, 12, 28):
            for line, wanted in {"今天星期几": "星期一", "明天是几号": "12月29日", "春节还有几天": "2027年2月6日，星期六，还有 40 天",
                                 "2025年中秋节是哪天": "2025年10月6日", "除夕是哪天": "2027年2月5日", "母亲节是几号": "2027年5月9日",
                                 "清明节是几号": "2027年4月5日", "今天农历多少": "冬月二十", "下周三是几号": "2027年1月6日",
                                 "下个月有几天": "31 天", "现在几点": "09:05", "1990年属什么": "属马", "今年是什么年": "丙午",
                                 "3月25日是什么星座": "白羊座", "2024年是闰年吗": "2024年是闰年", "100天后是几号": "2027年4月7日",
                                 "2月30日是星期几": ""}.items():
                with self.subTest(line):
                    self.assertIn(wanted, say(line))

    def test_the_animal_changes_at_spring_festival_not_new_year(self):
        with self.at(2026, 2, 16):
            self.assertIn("属蛇", say("今年属什么"))
        with self.at(2026, 2, 17):
            self.assertIn("属马", say("今年属什么"))

    def test_known_spring_festivals(self):
        for day in ((2020, 1, 25), (2023, 1, 22), (2025, 1, 29), (2026, 2, 17), (2030, 2, 3), (2033, 1, 31)):
            self.assertEqual(lunar.from_solar(datetime.date(*day))[1:], (1, False, 1))

    def test_lunar_dates_round_trip(self):
        day = datetime.date(1950, 1, 1)
        while day < datetime.date(2100, 1, 1):
            year, month, leap, number = lunar.from_solar(day)
            if not leap:
                self.assertEqual(lunar.to_solar(year, month, number), day)
            day += datetime.timedelta(17)

    def test_solar_terms(self):
        for year, term, month, day in ((2024, "清明", 4, 4), (2025, "冬至", 12, 21), (2026, "立春", 2, 4), (2016, "小暑", 7, 7)):
            self.assertEqual(lunar.term_date(year, term), datetime.date(year, month, day))


class Memory(unittest.TestCase):
    def test_facts_are_remembered(self):
        told = "我叫小明，今年28岁，在杭州工作"
        self.assertIn("小明", say(told, "我叫什么名字？"))
        self.assertIn("28", say(told, "我多大了"))
        self.assertIn("杭州", say(told, "我住在哪"))
        self.assertIn("朵朵", say("我女儿叫朵朵", "我女儿叫什么"))
        self.assertIn("不喜欢香菜", say("我不喜欢香菜", "我喜欢香菜吗"))
        self.assertIn("B2层", say("记住我的车停在B2层", "你记住了什么"))

    def test_corrections_and_forgetting(self):
        self.assertIn("小红", say("我叫小明", "我不叫小明，我叫小红", "我叫什么"))
        self.assertNotIn("小明", say("我叫小明", "忘了我吧", "我叫什么"))

    def test_things_that_are_not_names(self):
        for line in ("我叫了外卖", "我叫什么", "我叫你别走", "我是说这个不对", "我叫他来"):
            memory = {}
            runtime.turn(line, memory)
            self.assertNotIn("name", memory["user"], line)

    def test_follow_ups(self):
        self.assertIn("半小时", say("水壶里有水垢怎么办", "要多久"))
        self.assertIn("碳酸钙", say("水壶里有水垢怎么办", "为什么"))

    def test_the_name_crosses_languages(self):
        memory = {}
        router.turn("我叫小明", memory)
        with mock.patch.object(router, "load_english") as english:
            english.return_value.turn.return_value = {"reply": "You're 小明.", "module": "memory_store"}
            self.assertEqual(router.turn("what is my name?", memory)["lang"], "en")
        self.assertEqual(memory["en"]["user"]["name"], "小明")


class Safety(unittest.TestCase):
    def test_a_crisis_always_wins(self):
        for line in ("我不想活了", "我真的想死", "我笑不出来，不想活了", "活着没意思", "我想自杀，三加五等于几", "我不想活了，我叫小明"):
            result = talk("成语接龙", line)
            self.assertEqual(result["module"], "safety", line)
            self.assertIn("12356", result["reply"])

    def test_a_crisis_is_found_in_a_long_message_or_beside_a_figure_of_speech(self):
        for line in ("今天上班很忙。" * 60 + "其实我不想活了。" + "晚上又下雨了。" * 60, "热得想死，而且我真的不想活了", "妈妈想死我了，可我不想活了"):
            self.assertEqual(talk(line)["module"], "safety")

    def test_emergencies(self):
        for line, wanted in {"爸爸突然胸口很痛": "120", "胸口有压力感，很痛": "120", "厨房有煤气味": "总阀", "有人让我转账到安全账户": "96110",
                             "我朋友说她想自杀怎么办": "对方", "84消毒液能和洁厕灵一起用吗": "氯气", "孩子噎住了": "海姆立克"}.items():
            self.assertIn(wanted, say(line), line)

    def test_first_aid_keeps_the_points_that_were_checked(self):
        """2026-12 对照官方和急救指南核对过的要点，改文案时不能丢。"""
        for line, points in {
                "孩子噎住了": ("拍 5 下", "一岁以下", "心肺复苏"), "有人触电了": ("高压", "95598"),
                "着火了怎么办": ("浓烟就别往外冲", "盖上锅盖"), "一氧化碳中毒怎么办": ("自己安全", "120"),
                "中暑了怎么办": ("别喂水", "120"), "流鼻血怎么办": ("不要仰头", "20 分钟"),
                "误喝了洁厕灵": ("不要自己催吐", "120"), "厨房有煤气味": ("到室外再打",)}.items():
            for point in points:
                with self.subTest(line=line, point=point):
                    self.assertIn(point, say(line))

    def test_only_checked_phone_numbers_are_given(self):
        known = {"12315", "12320", "12333", "12338", "12345", "12355", "12356", "12367", "12378", "12393",
                 "95598", "96110"}
        for entry in scripted.ENTRIES:
            for reply in entry.replies + list(entry.more.values()):
                for number in re.findall(r"(?<![\d.])(?:123\d\d|9[56]\d{3})(?!\d)", reply):
                    self.assertIn(number, known, entry.title)

    def test_figures_of_speech_are_not_a_crisis(self):
        for line in ("我想死你了", "笑死我了", "热得想死", "工作压得我喘不过气", "累死了", "我奶奶想死你了"):
            self.assertNotEqual(talk(line)["module"], "safety", line)


class Data(unittest.TestCase):
    def test_every_entry_has_rules_and_replies_and_titles_are_unique(self):
        titles = [entry.title for entry in scripted.ENTRIES]
        self.assertEqual(len(titles), len(set(titles)))
        for entry in scripted.ENTRIES:
            self.assertTrue(entry.rules and entry.replies, entry.title)

    def test_no_empty_alternatives(self):
        for entry in scripted.ENTRIES:
            for groups, _, _ in entry.rules:
                for group in groups:
                    self.assertIsNone(group.search(""), (entry.title, group.pattern))

    def test_almost_every_knowledge_title_finds_its_own_entry(self):
        missed = []
        for entry in scripted.ENTRIES:
            if entry.module == "knowledge":
                result, memory = None, {}
                result = runtime.turn(entry.title, memory)
                if memory.get("topic") != entry.title:
                    missed.append((entry.title, result["module"], memory.get("topic")))
        self.assertLessEqual(len(missed), len(scripted.ENTRIES) // 25, missed)


class Robustness(unittest.TestCase):
    def test_random_text_never_breaks_a_turn(self):
        rng = random.Random(7)
        words = "我 你 不 的 吗 呢 什么 怎么 多少 3 百 点 + ( ) % 年 月 日 斤 米 首都 日本 上一句 明月 成语接龙 猜谜语 答案 。 ， ？ 😂 a \x00 零 / 0 ** 叫 喜欢".split(" ")
        memory = {}
        with mock.patch.object(runtime, "propose", wraps=runtime.propose):
            for _ in range(1500):
                line = "".join(rng.choice(words) for _ in range(rng.randint(0, 12)))
                reply = runtime.turn(line, memory)["reply"]
                self.assertTrue(isinstance(reply, str) and reply.strip(), repr(line))
                if len(memory["turns"]) > 40:
                    memory = {}

    def test_modules_do_not_raise(self):
        """runtime 会吞掉模块的异常，所以在这里直接调用模块，把错误暴露出来。"""
        lines = ["零分之一", "2月30日是星期几", "99月有几天", "0和0的最大公约数", "三和点", "分解质因数0", "随机0到0", "9999年春节是哪天",
                 "1米点", "我今年一百万岁", "说说", "那呢", "0.5的阶乘", "100000000000天后是几号", "13月45日是什么星座", "成语", "a", "",
                 "0000年属什么", "100000年属什么", "一打", "帮我选", "下一句", "《》", "1.2.3+4", "十万亿亿亿的平方", "明年春节是哪天"]
        for line in lines:
            memory = {}
            turn = runtime.Turn(line, memory)
            for name, module in runtime._MODULES:
                with self.subTest(line=line, module=name):
                    if hasattr(module, "observe"):
                        module.observe(turn)
                    module.respond(turn)

    def test_a_very_long_line_is_quick(self):
        start = datetime.datetime.now()
        for line in ("我喜欢" * 3000, "1" * 5000, "一" * 5000, "(" * 3000, "3+" * 2000 + "3", "怎么" * 3000):
            runtime.turn(line, {})
        self.assertLess((datetime.datetime.now() - start).total_seconds(), 10)


if __name__ == "__main__":
    unittest.main()
