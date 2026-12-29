"""按语言把每一行交给中文引擎（bot_cn）或上游英文引擎（bot）。

英文引擎有 64 万行，要几秒才能载入，所以只有真正收到英文时才导入它。
"""
from . import runtime as chinese
from .text import detect


def load_english():
    from bot import runtime
    return runtime


def _share_name(source, target):
    """在一种语言里说过的名字，换一种语言也记得。"""
    name = source.get("user", {}).get("name") if isinstance(source.get("user"), dict) else None
    if name and isinstance(target.setdefault("user", {}), dict):
        target["user"].setdefault("name", name)


def turn(text, memory, lang="auto"):
    """一轮对话：{"reply", "module", "lang"}。memory["turns"] 是两种语言合在一起的记录。"""
    chosen = detect(text, memory.get("lang")) if lang == "auto" else lang
    ours, theirs = memory.setdefault("zh", {}), memory.setdefault("en", {})
    if chosen == "zh":
        _share_name(theirs, ours)
        result = chinese.turn(text, ours)
    else:
        _share_name(ours, theirs)
        result = load_english().turn(text, theirs)
    memory["lang"] = chosen
    memory.setdefault("turns", []).append({"user": text, "bot": result["reply"], "module": result["module"]})
    return {"reply": result["reply"], "module": result["module"], "lang": chosen}
