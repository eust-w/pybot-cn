"""「那日本呢？」：把上一问里的对象换掉，再问一遍。"""
import re

from .. import runtime


def respond(turn):
    slot = turn.memory.get("slot")
    if turn.depth or not slot:
        return []
    hit = re.fullmatch("(?:那么?|换成|如果是|要是)?(.{1,12}?)呢", turn.t)
    if not hit or hit.group(1) in ("你", "我", "然后", "还有", "他", "她", "接着"):
        return []
    _, old, question = slot
    asked = question.replace(old, re.sub("年$", "", hit.group(1)) if old.isdigit() else hit.group(1), 1)
    if asked == question:
        return []
    memory = dict(turn.memory, slot=None)
    found = [reply for reply in runtime.propose(runtime.Turn(asked, memory, depth=1)) if reply.score >= 450 and "slot" in reply.effects]
    return [runtime.Reply(430, found[0].text, slot=found[0].effects["slot"])] if found else []
