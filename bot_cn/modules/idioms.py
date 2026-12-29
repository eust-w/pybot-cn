"""成语：意思、接龙。"""
import random
import re

from ..runtime import Reply
from ..text import data_lines, normalize

IDIOMS = {}
for _line in data_lines("idioms.txt"):
    _word, _, _meaning = _line.partition("|")
    IDIOMS[_word] = _meaning
_BY_FIRST = {}
for _word in IDIOMS:
    _BY_FIRST.setdefault(_word[0], []).append(_word)


def _next(word, used):
    options = [w for w in _BY_FIRST.get(word[-1], []) if w not in used]
    # 先出对方好接的，游戏能玩得久一点
    easy = [w for w in options if any(x not in used and x != w for x in _BY_FIRST.get(w[-1], []))]
    return random.choice(easy or options) if options else None


def _start(score):
    word = random.choice([w for w in IDIOMS if len(_BY_FIRST.get(w[-1], [])) > 1])
    return Reply(score, "好，我先来：%s。请接「%s」字开头的成语（同字就行，说「不玩了」结束）。" % (word, word[-1]),
                 game={"name": "接龙", "last": word, "used": [word]})


def respond(turn):
    text = turn.core
    game = turn.memory.get("game") or {}
    if game.get("name") == "接龙":
        if re.search("不玩|不接|结束|退出|认输|停|算了|不会", turn.t):
            return [Reply(700, "好，这局到这里，我们一共接了 %d 个。" % len(game["used"]))]
        if re.search("提示", turn.t):
            hint = _next(game["last"], game["used"])
            return [Reply(700, "可以接：%s。" % hint if hint else "这个字我也接不上，算平局。", game=game)]
        if re.fullmatch("[\\u4e00-\\u9fff]{4}", text) and not turn.question:
            used = game["used"]
            if text in used:
                return [Reply(700, "「%s」已经用过了，换一个。" % text, game=game)]
            if text[0] != game["last"][-1]:
                return [Reply(700, "要用「%s」字开头，再想想？说「提示」我可以帮一把。" % game["last"][-1], game=game)]
            word = _next(text, used + [text])
            doubt = "" if text in IDIOMS else "（这个不在我的词表里，先算你对）"
            if not word:
                return [Reply(700, "「%s」%s我接不上了，你赢了！一共接了 %d 个。" % (text, doubt, len(used) + 1))]
            return [Reply(700, "%s%s。轮到你接「%s」。" % (doubt, word, word[-1]),
                          game={"name": "接龙", "last": word, "used": used + [text, word]})]
    if turn.has("成语接龙|玩接龙|来接龙"):
        return [_start(650)]
    word = next((w for w in sorted(IDIOMS, key=len, reverse=True) if w in turn.t), None)
    if word:
        if IDIOMS[word] and (turn.has("意思|解释|什么是|含义|怎么用|典故|出自|故事|造句") or text == word):
            return [Reply(475, "%s：%s" % (word, IDIOMS[word]))]
        if turn.has("意思|解释|含义"):
            return [Reply(455, "「%s」我只会拿来接龙，释义不在我的表里，不敢乱说。" % word)]
    if turn.has("(?:说|来|讲|教我?)(?:一|几)?个成语"):
        word = random.choice([w for w in IDIOMS if IDIOMS[w]])
        return [Reply(470, "%s：%s" % (word, IDIOMS[word]))]
    return []
