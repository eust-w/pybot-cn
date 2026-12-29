"""没有别的模块能答时：老实说不知道，或者顺着用户的话往下聊。"""
import re

from ..runtime import Reply, pick

_SWAP = {"我们": "你们", "你们": "我们", "我": "你", "你": "我", "咱们": "咱们"}


def mirror(text):
    """「我觉得你很好」→「你觉得我很好」。"""
    return re.sub("我们|你们|咱们|我|你", lambda hit: _SWAP[hit.group()], text)


def respond(turn):
    text = turn.core
    if not re.search(r"\w", turn.t):
        if turn.raw.strip() and re.search(r"[^\s\w.,!?。，！？…~]", turn.raw):
            return [Reply(20, pick(["收到你的表情了。想聊点什么？", "这个表情我看到了，今天心情怎么样？"], turn.memory))]
        return [Reply(20, pick(["我在呢，想聊什么？", "嗯？你说，我听着。", "不着急，想到什么说什么。"], turn.memory))]
    if re.fullmatch(r"[\d.\-+*/()=:,零一二三四五六七八九十百千万亿]+", turn.n):
        return [Reply(20, "看到了一串数字或符号。想算什么的话，写成「3+5」或者「三斤等于多少克」这样，我来算。")]
    short = text if len(text) <= 16 else ""
    found = []

    asked = re.fullmatch(r"(?:什么是|啥是|什么叫)(.{1,12})|(.{1,12}?)(?:是什么意思|是啥意思|是什么东西|是什么|是啥|是谁)", text)
    if asked:
        thing = mirror(asked.group(1) or asked.group(2))
        found.append(Reply(40, pick([
            "「%s」不在我的知识表里，我不想瞎编。你可以跟我说说它，或者问我生活常识、地理、诗词、日期和计算。" % thing,
            "我不知道「%s」。我是靠规则答话的，表里没有的就只能说不知道。" % thing], turn.memory)))
    elif re.search("为什么|为啥|为何", text):
        found.append(Reply(35, pick(["这个「为什么」我答不上来，规则里没有写到。你自己是怎么想的？",
                                     "好问题，可惜我不知道原因，不想随便编一个给你。"], turn.memory)))
    elif re.search("怎么|如何|咋|怎样", text):
        found.append(Reply(35, pick([
            "这件事的做法我没有把握。说具体一点，比如东西的名字和现在的情况，我再找找看有没有能用的。",
            "这个我还不会。做饭、清洁、收纳、睡眠、理财这些日常问题我知道一些，可以换个说法试试。"], turn.memory)))
    elif re.search("推荐|哪个好|选哪|要不要|该不该|好不好", text):
        found.append(Reply(35, pick(["这得看你最在意什么：价格、时间，还是省心？先说一条，我陪你理一理。",
                                     "先把两边最大的好处和最坏的结果各写一条，往往就看出来倾向了。你现在更偏哪边？"], turn.memory)))
    elif turn.question:
        found.append(Reply(30, pick(["这个我不知道。我只会规则里写过的东西，不想糊弄你。",
                                     "没查到，我的规则里没有这条。换个问法也许我能认出来。",
                                     "这个问题超出我的表了。你可以输入「你会什么」看看我能答哪些。"], turn.memory)))

    if turn.whole("(?:你)?(?:刚才|刚刚|上一句)?(?:说(?:的)?(?:是)?(?:什么|啥))(?:来着)?") and turn.memory.get("turns"):
        return [Reply(120, "我上一句说的是：%s" % turn.memory["turns"][-1]["bot"])]

    feel = re.fullmatch(r"我(?:觉得|感觉|认为)(.{2,14})", short)
    want = re.fullmatch(r"我(?:想要|想|打算|准备|计划)(.{2,14})", short)
    did = re.fullmatch(r"我(?:今天|昨天|刚才|刚刚|刚|最近|上周|早上|晚上)(.{2,14})", short)
    if not turn.question:
        if feel:
            found.append(Reply(30, "是什么让你觉得%s？" % mirror(feel.group(1))))
        elif want:
            found.append(Reply(30, pick(["%s，听起来不错。第一步打算怎么开始？" % mirror(want.group(1)),
                                         "怎么想到要%s的？" % mirror(want.group(1))], turn.memory)))
        elif did:
            found.append(Reply(28, pick(["后来呢？感觉怎么样？", "说说看，过程顺利吗？", "原来如此，你自己满意吗？"], turn.memory)))
        found.append(Reply(10, pick(["嗯，我听着呢，再多说一点？", "明白。这件事里你最在意的是哪一点？",
                                     "原来是这样。后来怎么样了？", "听到了。你希望我帮你想办法，还是就听你说说？",
                                     "有意思，展开讲讲？"], turn.memory)))
    return found
