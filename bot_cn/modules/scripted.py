"""写在 data/talk_*.txt 和 data/know_*.txt 里的问答：闲聊、情绪、安全、生活常识。

文件格式（一条问答以 T 行开头）：

    [safety 1000]        下面各条的模块名和基础分
    T 水壶除水垢          标题（也用来做模糊匹配）
    ? 水壶|热水壶 & 水垢   触发：每组都要命中，& 分组，! 后面的不能出现，每组是一个正则；^…$ 匹配整句
                         （!- 后面的只是先从话里剔除：「想死你了」不算想死，但同一句里真的求助仍然算）
    = 回答                可以写多行，随机挑一句
    + 多久 | 半小时。      追问：多久 / 为什么 / 还有 / 怎么 / 注意 / 多少
"""
import glob
import os
import re

from ..runtime import Reply, pick
from ..text import DATA, data_lines, normalize

FOLLOW = {
    "多久": r"(?:(?:大概|大约|一般|那)?(?:要|需要|得)?(?:多久|多长时间|几天|几分钟|几个小时)(?:能好|才行|呢)?)",
    "为什么": r"(?:这?是?(?:为什么|为啥|为何|什么原因|什么原理|咋回事|怎么回事)(?:呢|会这样|这样)?)",
    "还有": r"(?:(?:那)?(?:还有(?:呢|吗|别的吗|其他的?吗|什么|别的办法吗|其他办法吗|没有别的办法)?|有别的办法吗|换一个|再来一个|再说一个|继续|然后呢|接着呢))",
    "怎么": r"(?:(?:那)?(?:具体)?(?:要|该|应该)?(?:怎么做|怎么办|怎么弄|咋办|咋做|如何做)(?:呢)?)",
    "注意": r"(?:(?:那)?(?:要|需要|有什么|有啥)?(?:注意什么|注意啥|注意事项|要注意的吗|需要注意的吗)(?:吗|呢)?)",
    "多少": r"(?:(?:那)?(?:要|需要|放|加|吃|喝)?(?:多少|几个|多少量)(?:呢|合适)?)",
}


class Entry:
    def __init__(self, title, module, base):
        self.title, self.module, self.base = title, module, base
        self.rules, self.replies, self.more = [], [], {}

    def add_rule(self, line):
        line, _, ignored = line.partition(" !- ")
        wanted, _, banned = line.partition(" ! ")
        self.rules.append(([re.compile(group.strip()) for group in wanted.split(" & ")],
                           re.compile(banned.strip()) if banned else None,
                           re.compile(ignored.strip()) if ignored else None))

    def score(self, turn):
        """命中的字越多越具体，得分越高；没命中是 0。"""
        best = self.base if turn.core == normalize(self.title) else 0  # 只说了标题，比如「五行」
        for groups, banned, ignored in self.rules:
            if banned and banned.search(turn.t):
                continue
            core, whole = turn.core, turn.full if self.module == "safety" else turn.t
            if ignored:
                core, whole = ignored.sub("", core), ignored.sub("", whole)
            matched = 0
            for group in groups:
                hit = group.search(core) or group.search(whole)
                if not hit:
                    break
                matched += max(1, len(hit.group()))
            else:
                best = max(best, self.base + 10 * min(matched, 12) + 5 * len(groups))
        return best


def load():
    entries = []
    for path in sorted(glob.glob(os.path.join(DATA, "talk_*.txt")) + glob.glob(os.path.join(DATA, "know_*.txt"))):
        module, base = "talk", 100
        for number, line in enumerate(data_lines(os.path.basename(path)), 1):
            kind, _, body = line.partition(" ")
            if line.startswith("["):
                module, base = line.strip("[]").split()
                base = int(base)
            elif kind == "T":
                entries.append(Entry(body, module, base))
            elif kind == "?":
                entries[-1].add_rule(body)
            elif kind == "=":
                entries[-1].replies.append(body)
            elif kind == "+":
                key, _, answer = body.partition(" | ")
                if key not in FOLLOW:
                    raise ValueError("%s: 未知的追问类型 %r" % (path, key))
                entries[-1].more[key] = answer
            else:
                raise ValueError("%s: 第 %d 条看不懂：%s" % (path, number, line))
    return entries


ENTRIES = load()
_BY_TITLE = {entry.title: entry for entry in ENTRIES}


def _pairs(text):
    """相邻两字的集合；「怎么」「什么」这种哪都有的字先去掉，免得「火锅油怎么洗」像「怎么洗手」。"""
    text = re.sub("为什么|怎么办?|什么|多久|多少|是不是|可以|[的了吗呢是在有]", " ", text)
    return {text[i:i + 2] for i in range(len(text) - 1) if " " not in text[i:i + 2]}


_TITLES = [(entry, _pairs(normalize(entry.title))) for entry in ENTRIES if entry.module == "knowledge"]


def _fill(turn, text):
    name = turn.user.get("name")
    return text.replace("{name}", name + "，" if name else "")


def nearest(text):
    """标题和这句话最像的常识条目：(相似度, 条目)。"""
    pairs = _pairs(text)
    best = (0, None)
    for entry, title in _TITLES:
        shared = len(pairs & title)
        if shared >= 2:
            likeness = shared / len(title)  # 标题里有多少出现在这句话里
            if likeness > best[0]:
                best = (likeness, entry)
    return best


def respond(turn):
    found = []
    for entry in ENTRIES:
        score = entry.score(turn)
        if score:
            reply = Reply(score, _fill(turn, pick(entry.replies, turn.memory)), topic=entry.title)
            reply.module = entry.module
            found.append(reply)
    topic = _BY_TITLE.get(turn.memory.get("topic"))
    if topic:
        for key, pattern in FOLLOW.items():
            if turn.whole(pattern):
                if key in topic.more:
                    reply = Reply(420, topic.more[key], topic=topic.title)
                elif key == "还有" and len(topic.replies) > 1:
                    reply = Reply(410, _fill(turn, pick(topic.replies, turn.memory)), topic=topic.title)
                elif topic.module == "knowledge":
                    reply = Reply(300, "关于「%s」，我知道的就是刚才那些，这一点我没有把握，不想瞎说。" % topic.title,
                                  topic=topic.title)
                else:
                    continue
                reply.module = topic.module
                found.append(reply)
    if not found:
        likeness, entry = nearest(turn.t)
        if entry and likeness >= 0.6:
            reply = Reply(60, "你想问的大概是「%s」：%s" % (entry.title, entry.replies[0]), topic=entry.title)
            reply.module = entry.module
            found.append(reply)
    return found
