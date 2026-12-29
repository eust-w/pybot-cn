"""古诗词：背诵、作者、上一句、下一句。"""
import random
import re

from ..runtime import Reply
from ..text import bare, data_lines, normalize

POEMS = []
_LINES = {}  # 归一化的一小句 → [(诗, 第几句)]
for _line in data_lines("poems.txt"):
    _title, _author, _era, _text = _line.split("|")
    _parts = [part for part in re.split("[,。]", _text) if part]
    _poem = {"title": _title, "author": _author, "era": _era, "text": _text.replace(",", "，"), "lines": _parts}
    POEMS.append(_poem)
    for _index, _part in enumerate(_parts):
        _LINES.setdefault(normalize(_part), []).append((_poem, _index))
_AUTHORS = {poem["author"] for poem in POEMS}


def _sign(poem):
    if poem["author"].endswith("民歌"):
        return "《%s》，%s" % (poem["title"], poem["author"])
    return "《%s》，%s·%s" % (poem["title"], poem["era"], poem["author"])


def _find_line(text):
    """文字里出现的诗句，取最长的：(诗, 句序) 或 None。"""
    best = max((line for line in _LINES if len(line) >= 3 and line in text), key=len, default=None)
    return _LINES[best][0] + (best,) if best else None


def respond(turn):
    text = turn.t
    found = _find_line(text)
    if found:
        poem, index, line = found
        last = max((i for part, places in _LINES.items() if part in text for p, i in places if p is poem), default=index)
        lines = poem["lines"]
        if re.search("上一句|上句|前一句|前面一句|前句", text):
            if index == 0:
                return [Reply(480, "这已经是第一句了，出自%s。" % _sign(poem), poem=poem["title"])]
            return [Reply(480, "上一句是「%s」，出自%s。" % (lines[index - 1], _sign(poem)), poem=poem["title"])]
        if re.search("谁写|作者|出自|哪首|谁的诗|什么诗|是谁", text):
            return [Reply(480, "出自%s。" % _sign(poem), poem=poem["title"])]
        rest = text.replace(line, "")
        if re.search("下一句|下句|后一句|后面|接", rest) or len(bare(rest)) <= len(line) + 2 and len(line) >= 5:
            if last + 1 >= len(lines):
                return [Reply(480, "这就是最后一句了，出自%s。" % _sign(poem), poem=poem["title"])]
            return [Reply(480, "%s。——%s" % (lines[last + 1], _sign(poem)), poem=poem["title"])]

    if turn.has("上一句|下一句") and not found and turn.has("的(?:上|下)一句"):
        return [Reply(455, "这句不在我背过的 %d 首诗词里，我不敢乱接。" % len(POEMS))]
    wants = re.search("背|念|朗诵|全文|来一?首|写的是什么|怎么背|原文|内容", text)
    for poem in sorted(POEMS, key=lambda item: -len(item["title"])):
        title = bare(normalize(poem["title"]))
        if title not in text:
            continue
        quoted = "《%s" % normalize(poem["title"]) in turn.n
        if re.search("谁写|作者|是谁的|谁的诗|哪个诗人", text) and (quoted or len(title) > 2 or re.search("诗|写", text)):
            return [Reply(480, "《%s》是%s%s的作品。" % (poem["title"], poem["era"] + ("代" if poem["era"] in "唐宋元明清" else ""), poem["author"]),
                          poem=poem["title"])]
        if wants or quoted or turn.core == title and len(title) > 2:
            return [Reply(475, "%s：%s" % (_sign(poem), poem["text"]), poem=poem["title"])]
    author = next((name for name in _AUTHORS if name in text), None)
    if author and re.search("诗|词|作品", text) and re.search("背|来|念|有哪些|推荐|一首|什么|写过", text):
        mine = [poem for poem in POEMS if poem["author"] == author]
        if re.search("哪些|什么|写过", text):
            return [Reply(470, "我会背%s的这几首：%s。想听哪首？" % (author, "、".join("《%s》" % poem["title"] for poem in mine)))]
        poem = random.choice(mine)
        return [Reply(470, "%s：%s" % (_sign(poem), poem["text"]), poem=poem["title"])]
    if re.search("(?:背|念|来|说|吟|朗诵)(?:一|两|几)?首?(?:古|唐|宋)?(?:诗|词)", text):
        era = "唐" if "唐" in text else "宋" if "宋" in text else None
        poem = random.choice([poem for poem in POEMS if not era or poem["era"] == era])
        return [Reply(470, "%s：%s" % (_sign(poem), poem["text"]), poem=poem["title"])]
    last = next((poem for poem in POEMS if poem["title"] == turn.memory.get("poem")), None)
    if last and turn.whole("(?:这首诗?|这)?(?:是)?(?:谁写的|作者是谁|谁的诗|作者)"):
        return [Reply(475, "是%s写的，%s。" % (last["author"], _sign(last)))]
    if last and turn.whole("(?:全诗|全文|整首|完整的?|背全|整首背一下|全诗是什么)"):
        return [Reply(475, "%s：%s" % (_sign(last), last["text"]))]
    return []
