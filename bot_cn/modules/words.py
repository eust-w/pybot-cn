"""常用词的中英互译（查表，不会翻整句）。"""
import re

from ..runtime import Reply
from ..text import data_lines

TO_ENGLISH, TO_CHINESE = {}, {}
for _line in data_lines("words.txt"):
    for _pair in _line.split():
        _zh, _, _en = _pair.partition("=")
        _options = _en.replace("%20", " ").split("/")
        TO_ENGLISH[_zh] = _options
        for _option in _options:
            TO_CHINESE.setdefault(re.sub("^the ", "", _option.lower()), []).append(_zh)


def respond(turn):
    text = re.sub("[\"'「」『』“”‘’《》](?!re|s )", "", turn.n).rstrip("?。!")
    say = "(?:怎么说|怎么讲|怎么写|是什么|叫什么|是啥|咋说|怎么拼|单词是什么|怎么翻译)"
    hit = re.search("^(?:请问)?(.{1,12}?)的?(?:用|的)?(?:英文|英语)(?:单词)?" + say + "?$", text) or \
        re.search("^(?:英文|英语)(?:里|中)?的?(.{1,12}?)" + say + "$", text) or \
        re.search("^(?:把|帮我把|请把)?(.{1,12}?)翻译[成为]?(?:英文|英语)$", text) or \
        re.search("^how (?:do you|to|do i) say (.+?) in english$", text)
    if hit and re.search("[\\u4e00-\\u9fff]", hit.group(1)) and re.search(say + "$|的(?:英文|英语)|翻译|^how", text):
        word = re.sub("^(?:翻译|请问|那)|用$", "", hit.group(1))
        if word in TO_ENGLISH:
            options = TO_ENGLISH[word]
            also = "，也可以说 %s" % "、".join(options[1:]) if len(options) > 1 else ""
            return [Reply(490, "「%s」的英文是 %s%s。" % (word, options[0], also), slot=("word", word, turn.n))]
        return [Reply(455, "「%s」不在我的小词典里（只有 %d 个常用词），整句我也翻不了，建议查词典。" % (word, len(TO_ENGLISH)))]
    hit = re.search("^([a-z][a-z' -]*?)(?:这个单词|这个词)?(?:的)?(?:用)?(?:的)?(?:中文)?(?:是)?(?:什么意思|啥意思|怎么说|怎么翻译|是什么|的意思|翻译成中文)", text) or \
        re.search("(?:翻译|解释)(?:一下)?:? ?([a-z][a-z' -]*)$", text)
    if hit:
        word = re.sub("^the ", "", hit.group(1).strip())
        options = TO_CHINESE.get(word) or TO_CHINESE.get(re.sub("(?:e?s)$", "", word))
        if options:
            return [Reply(490, "%s 的中文是「%s」。" % (word, "」或「".join(dict.fromkeys(options))))]
        return [Reply(90, "%s 不在我的小词典里，我不想乱翻，建议查词典。" % word)]
    return []
