"""中文引擎的一轮对话。

和上游英文引擎同样的结构：每一轮，bot_cn/modules/ 里的每个模块先 observe（记住用户说的事），再
respond（提出候选回复），最后得分最高的候选成为回复。候选的 effects 只有被选中才写进记忆，
没被选中的回复不留痕迹。一个模块出错只会被跳过，一轮对话不会失败。
"""
import importlib
import pkgutil
import random
import re

from . import modules, text as reading

FALLBACK = "我在听，你接着说。"
EDGE = 150


class Reply:
    """一条候选回复。"""

    def __init__(self, score, text, **effects):
        self.score, self.text, self.effects, self.module = score, text, effects, None


class Turn:
    """模块看到的一轮：raw 原文，n 归一化（带标点），t 去标点，core 再去客套和语气词。"""

    def __init__(self, raw, memory, depth=0):
        self.raw, self.memory, self.depth = raw, memory, depth
        # 很长的话只细读开头和结尾；full 是全文，安全规则用它，夹在中间的求助也不会漏掉。
        self.full = reading.bare(reading.normalize(raw))
        self.n = reading.normalize(raw if len(raw) <= 2 * EDGE else raw[:EDGE] + "。" + raw[-EDGE:])
        self.t = reading.bare(self.n)
        self.core = reading.core(self.n)
        self.user = memory.setdefault("user", {})
        self.question = reading.is_question(self.n)

    def has(self, pattern):
        return re.search(pattern, self.t)

    def whole(self, pattern):
        return re.fullmatch(pattern, self.core) or re.fullmatch(pattern, self.t)


def pick(options, memory):
    """随机挑一句，尽量不和最近说过的重复。"""
    recent = [turn["bot"] for turn in memory.get("turns", [])[-6:]]
    fresh = [option for option in options if option not in recent]
    return random.choice(fresh or list(options))


def _load():
    names = sorted(entry.name for entry in pkgutil.iter_modules(modules.__path__))
    return [(name, importlib.import_module("%s.%s" % (modules.__name__, name))) for name in names]


_MODULES = _load()


def propose(turn):
    """所有模块的候选，得分高的在前。"""
    found = []
    for name, module in _MODULES:
        try:
            for reply in module.respond(turn) or ():
                reply.module = reply.module or name
                found.append(reply)
        except Exception:  # noqa: BLE001, S112 - 一个模块出错不影响这一轮
            continue
    found.sort(key=lambda reply: -reply.score)
    return found


def turn(text, memory):
    """一轮对话：{"reply", "module"}，原地更新 memory。"""
    now = Turn(text, memory)
    for _, module in _MODULES:
        observe = getattr(module, "observe", None)
        if observe:
            try:
                observe(now)
            except Exception:  # noqa: BLE001, S112
                continue
    found = propose(now)
    best = found[0] if found else Reply(0, FALLBACK)
    # 上一轮的话题只保留到被新话题取代；game 需要每轮续上。
    if "game" not in best.effects:
        memory.pop("game", None)
    memory.update(best.effects)
    memory.setdefault("turns", []).append({"user": text, "bot": best.text, "module": best.module})
    return {"reply": best.text, "module": best.module}
