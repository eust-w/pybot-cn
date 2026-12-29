"""骰子、硬币、随机数、替你选、猜数字、猜谜语。"""
import random
import re

from ..runtime import Reply
from ..text import NUM, data_lines, to_number

RIDDLES = [line.split("|") for line in data_lines("riddles.txt")]


def _riddle(memory):
    seen = memory.get("riddles_seen", [])
    left = [i for i in range(len(RIDDLES)) if i not in seen] or list(range(len(RIDDLES)))
    index = random.choice(left)
    return Reply(640, "%s（猜不出来就说「答案」）" % RIDDLES[index][0], game={"name": "谜语", "index": index},
                 riddles_seen=(seen if len(left) < len(RIDDLES) or not seen else [])[-len(RIDDLES):] + [index])


def respond(turn):
    text = turn.t
    game = turn.memory.get("game") or {}
    if game.get("name") == "谜语":
        question, answers, why = RIDDLES[game["index"]]
        names = answers.split("/")
        if any(name in text for name in names):
            return [Reply(700, "答对了，就是%s！%s再来一个就说「再来一个」。" % (names[0], why))]
        if re.search("答案|不知道|猜不出|猜不到|放弃|揭晓|不会|是什么$|告诉我", text):
            return [Reply(700, "答案是%s。%s" % (names[0], why))]
        if re.search("提示", text):
            return [Reply(700, "答案有 %d 个字。" % len(names[0]), game=game)]
        if len(text) <= 6 and not re.search("不玩|算了|换|你好|再来", text):
            return [Reply(700, "不是%s，再猜猜？说「提示」或「答案」都行。" % re.sub("^(?:是不是|是)|吗$|吧$", "", text), game=game)]
    if game.get("name") == "猜数字":
        if re.search("不玩|算了|放弃|答案|结束", text):
            return [Reply(700, "答案是 %d，下次再来。" % game["number"])]
        hit = re.search(NUM, text)
        if hit and to_number(hit.group()) is not None and len(text) <= 8:
            guess, tries = to_number(hit.group()), game["tries"] + 1
            if guess == game["number"]:
                return [Reply(700, "猜中了，就是 %d！你用了 %d 次。" % (game["number"], tries))]
            return [Reply(700, "%s了，再猜。" % ("大" if guess > game["number"] else "小"), game=dict(game, tries=tries))]
    if re.search("猜数字", text):
        return [Reply(640, "我想好了一个 1 到 100 的整数，你猜是几？", game={"name": "猜数字", "number": random.randint(1, 100), "tries": 0})]
    last = turn.memory.get("turns", [{}])[-1:]
    again = last and last[0].get("module") == "games" and "答" in last[0].get("bot", "") and turn.whole("再来一个|再来|换一个|下一个|继续")
    if re.search("(?:猜|出|来|说|讲)(?:一|几|个|道|条|点)*(?:谜语|字谜|灯谜|脑筋急转弯)|猜谜|^谜语$|^脑筋急转弯$", text) or again:
        return [_riddle(turn.memory)]
    if re.search("(?:掷|扔|投|摇|丢)(?:一|个|次|下)*(?:骰子|色子)", text):
        return [Reply(640, "掷出了 %d 点。" % random.randint(1, 6))]
    if re.search("(?:抛|扔|投|丢|掷)(?:一|个|枚|次|下)*硬币", text):
        return [Reply(640, random.choice(["正面。", "反面。"]))]
    hit = re.search("(%s)(?:到|-|~|至)(%s).*(?:随机|随便)|(?:随机|随便).*?(%s)(?:到|-|~|至)(%s)" % ((NUM,) * 4), turn.n)
    if hit and re.search("数|选|抽|挑", text):
        low, high = sorted(int(to_number(x)) for x in (hit.group(1) or hit.group(3), hit.group(2) or hit.group(4)))
        return [Reply(640, "%d。" % random.randint(low, high))]
    if re.search("随机数|随机(?:给|来|说|生成)(?:我)?(?:一)?个数", text):
        return [Reply(640, "%d（1 到 100 之间随机）。" % random.randint(1, 100))]
    hit = re.search("(?:帮我|替我|你)(?:随机|随便)?(?:选|挑|决定)(?:一个|一下|个)?[:,]?(.+)", turn.n)
    if hit:
        options = [part.strip("。!? 吧呢") for part in re.split("还是|或者|或|、|,|和", hit.group(1)) if part.strip("。!? 吧呢")]
        if len(options) >= 2:
            return [Reply(640, "那就%s。如果你听到这个结果有点失望，说明你心里其实更想要另一个。" % random.choice(options))]
    return []
