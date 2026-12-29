"""用户说过的关于自己的事：记住，并在问到时答出来。"""
import re

from ..runtime import Reply, pick
from ..text import NUM, to_number

_NOT_NAME = re.compile("^(?:了|什么|啥|谁|你|他|她|它|不|的|个|外卖|车|人|到|一|这|那|过|他们|大家|滴滴|出租|没)|什么|怎么|[吗呢]$")
_JOBS = ("学生|大学生|研究生|高中生|初中生|小学生|博士生|老师|教师|医生|护士|律师|会计|程序员|工程师|设计师|产品经理|销售|客服|"
         "司机|厨师|警察|军人|消防员|记者|编辑|作家|画家|歌手|演员|公务员|农民|工人|快递员|外卖员|理发师|摄影师|翻译|"
         "运营|前端|后端|测试|架构师|科学家|研究员|教练|导游|自由职业者|全职妈妈|全职爸爸|家庭主妇|老板|创业者|退休人员")
_KIN = "女儿|儿子|老婆|妻子|老公|丈夫|妈妈|爸爸|哥哥|姐姐|弟弟|妹妹|爷爷|奶奶|外公|外婆|孩子|男朋友|女朋友|男友|女友|朋友|同桌|同事|室友"
_PETS = "猫|狗|兔子|仓鼠|鹦鹉|乌龟|金鱼|猫咪|狗狗|小猫|小狗|宠物"
_PLACE = "([^\\W\\d的了吗呢吧啊有是在,。]{2,8}?)"
_END = r"(?=[,。!;~]|$|的?(?:人|工作|上班|上学|读书|生活)|了|呢|啊|呀)"


def _add(user, key, value):
    values = user.setdefault(key, [])
    if value not in values:
        values.append(value)


def learn(text, user):
    """从一句话里学到的事：[(类别, 值)]，并写进 user。"""
    learned = []

    def keep(key, value):
        user[key] = value
        learned.append((key, value))

    hit = (re.search(r"(?:我的?名字(?:叫做?|是)|我(?:现在)?(?:叫做?|改名叫)|我是叫|你?(?:可以|就)?(?:叫|喊|称呼)我(?:做|为)?)([\w·]{1,12}?)(?=[,。!;~?]|$|吧|就好|就行|就可以|啊|呀)", text))
    if hit and not _NOT_NAME.search(hit.group(1)):
        keep("name", hit.group(1).strip() if not hit.group(1).isascii() else hit.group(1).capitalize())
    hit = re.search("我姓([^\\W\\d])(?=[,。!;~]|$|叫)", text)
    if hit and not re.search("什么|啥", hit.group(1)) and "name" not in user:
        keep("surname", hit.group(1))
    hit = re.search("我(?:今年|现在|已经|都|刚满|刚|快)*(%s)岁|我今年(%s)(?=[,。!;~]|$|了)" % (NUM, NUM), text)
    if hit and hit.group(2):
        hit = re.match("(.*)", hit.group(2))
    if hit and to_number(hit.group(1)) is not None and to_number(hit.group(1)) < 130:
        keep("age", int(to_number(hit.group(1))))
    hit = re.search("我(?:现在|目前)?(?:家)?(?:住在|定居在|家住|住)" + _PLACE + _END, text) or \
        re.search("我(?:现在|目前)?在" + _PLACE + "(?:工作|上班|上学|读书|生活|定居|住)", text)
    if hit and not re.search("什么|哪|公司|家里|学校", hit.group(1)):
        keep("city", hit.group(1))
    hit = re.search("我(?:是|来自|老家在|老家是|从小在)" + _PLACE + "(?:人|长大)(?=[,。!;~]|$|啊|呀)", text) or \
        re.search("我(?:来自|老家在|老家是)" + _PLACE + _END, text)
    if hit and not re.search("什么|哪|好|坏|个|男|女|老|大", hit.group(1)):
        keep("home", hit.group(1))
    hit = re.search("我(?:现在|目前)?(?:是|是个|是一名|是一个|是一位|当|做)(?:名|个|一名|一个|一位)?((?:[^\\W\\d的了吗呢,。]{0,6}?)(?:%s))%s" % (_JOBS, _END), text)
    if hit and not hit.group(1).startswith("不"):
        keep("job", hit.group(1))
    hit = re.search("我(?:的)?生日(?:是|在)?(?:农历)?(%s)月(%s)" % (NUM, NUM), text)
    if hit and "农历" not in hit.group():
        month, day = to_number(hit.group(1)), to_number(hit.group(2))
        if 1 <= month <= 12 and 1 <= day <= 31:
            keep("birthday", "%d月%d日" % (month, day))
    for hit in re.finditer("我(?:家|的)?的?(%s)(?:的名字)?(?:叫做?|名叫|是叫)([\\w·]{1,8}?)(?=[,。!;~]|$|啊|呀)" % (_KIN + "|" + _PETS), text):
        if not _NOT_NAME.search(hit.group(2)):
            user.setdefault("others", {})[hit.group(1)] = hit.group(2)
            learned.append(("others", (hit.group(1), hit.group(2))))
    hit = re.search("我(?:家)?(?:养了|养着|有)(?:%s)?[只条个]?((?:%s))(?:,?(?:它|他|她)?(?:叫做?|名叫)([\\w·]{1,8}?)(?=[,。!;~]|$|啊|呀))?" % (NUM, _PETS), text)
    if hit:
        user["pet"] = hit.group(1)
        learned.append(("pet", hit.group(1)))
        if hit.group(2) and not _NOT_NAME.search(hit.group(2)):
            user.setdefault("others", {})[hit.group(1)] = hit.group(2)
    hit = re.search("我(?:也|很|最|特别|非常|超级?|挺|比较|真的|还)*(不喜欢|讨厌|不爱|喜欢|爱|热爱)([^,。!?;]{1,12}?)(?=[,。!;~]|$|了$|啊$|呀$)", text)
    if hit and not re.search("^(?:你|他|她|上|的|了)|什么|哪|吗|怎么|谁", hit.group(2)):
        bad = hit.group(1) in ("不喜欢", "讨厌", "不爱")
        _add(user, "dislikes" if bad else "likes", hit.group(2))
        other = user.get("likes" if bad else "dislikes", [])
        if hit.group(2) in other:
            other.remove(hit.group(2))
        learned.append(("dislikes" if bad else "likes", hit.group(2)))
    hit = re.search("我对([^,。!?]{1,8}?)过敏", text)
    if hit and not re.search("什么|啥", hit.group(1)):
        _add(user, "allergies", hit.group(1))
        learned.append(("allergies", hit.group(1)))
    hit = re.match("(?:请|帮我|你要|你)?(?:记住|记一下|记下来?|记得)[,:]?(.{2,60})", text)
    if hit and not re.search("[?吗]|什么|了没", hit.group(1)) and not learned:
        _add(user, "notes", hit.group(1).rstrip("。!"))
        learned.append(("notes", hit.group(1).rstrip("。!")))
    return learned


def observe(turn):
    if re.search("[?]|吗$|什么|谁", turn.n) and not re.search("[,。!;]", turn.n):
        turn.learned = []
        return
    # 逐句学，问句不学：「我叫小明，你叫什么？」只学前半句。
    turn.learned = []
    asks = re.split("(?<=[,。!;?])", turn.n)
    if re.search("我", turn.n):  # 「我叫小明，今年28岁，在杭州工作」：后面几句省了「我」
        asks = [part if index == 0 else re.sub("^(?=(?:今年|现在|目前|住在?|在[^,。]{2,8}(?:工作|上班|上学|读书|生活)|来自|是|喜欢|讨厌|养了|对.{1,8}过敏))", "我", part)
                for index, part in enumerate(asks)]
    told = "".join(part for part in asks if not re.search("[?]|吗[,。!;]?$|什么|谁", part))
    turn.learned = learn(told, turn.user)
    # 备忘和名字用用户原来的大小写：「停在B2层」不要变成「b2层」。
    notes = turn.user.get("notes", [])
    if turn.learned and turn.learned[0][0] == "notes":
        at = turn.raw.lower().find(notes[-1])
        if at >= 0:
            notes[-1] = turn.raw[at:at + len(notes[-1])]
            turn.learned = [("notes", notes[-1])]


def _told(turn, name):
    user = turn.user
    return {
        "name": lambda: pick(["%s，你好！很高兴认识你。今天想聊点什么？", "记住了，%s。有什么我能帮上忙的？"], turn.memory) % name,
        "surname": lambda: "记住了，你姓%s。全名怎么称呼？" % user["surname"],
        "age": lambda: "%d岁，记下了。" % user["age"],
        "city": lambda: "在%s啊，记下了。那边生活还习惯吗？" % user["city"],
        "home": lambda: "%s人，记住了。家乡有什么好吃的推荐？" % user["home"],
        "job": lambda: "%s，记下了。平时忙不忙？" % user["job"],
        "birthday": lambda: "%s，记住了，到时候记得给自己过一个。" % user["birthday"],
    }


def respond(turn):
    user, text, found = turn.user, turn.core, []
    learned = getattr(turn, "learned", []) if turn.depth == 0 else []

    def answer(value, unknown="你还没告诉过我。", score=520):
        found.append(Reply(score, value or unknown))

    if turn.has("(?:我叫什么|我的名字(?:是什么|叫什么|是啥)|我是谁|我叫啥|记得我(?:的名字|叫什么|是谁))"):
        answer(user.get("name") and "你叫%s。" % user["name"] or user.get("surname") and "你说过你姓%s，全名还没告诉我。" % user["surname"],
               "你还没告诉我你的名字，怎么称呼你？")
    elif turn.has("我(?:今年)?(?:多大|几岁|多少岁)"):
        answer("age" in user and "你说过你%d岁。" % user.get("age", 0), "你还没告诉我你的年龄。")
    elif turn.has("我(?:家)?(?:现在)?(?:住在?哪|住什么地方|在哪(?:里|儿)?(?:住|工作|上班|生活))"):
        answer(user.get("city") and "你说你在%s。" % user["city"], "你还没说过你住在哪里。")
    elif turn.has("我(?:是哪(?:里|儿)?人|老家在哪|来自哪)"):
        answer(user.get("home") and "你是%s人。" % user["home"], "你还没说过你是哪里人。")
    elif turn.has("我(?:是)?(?:做什么工作|做什么的|干什么的|的工作是什么|的职业是什么|是干嘛的)"):
        answer(user.get("job") and "你说你是%s。" % user["job"], "你还没说过你的工作。")
    elif turn.has("我(?:的)?生日(?:是)?(?:什么时候|哪天|几号|几月|多少)"):
        answer(user.get("birthday") and "你的生日是%s。" % user["birthday"], "你还没告诉我你的生日。")
    elif turn.has("我(?:不喜欢|讨厌)(?:什么|啥|吃什么)"):
        answer(user.get("dislikes") and "你说过不喜欢%s。" % "、".join(user["dislikes"]), "你还没说过不喜欢什么。")
    elif turn.has("我(?:最)?(?:喜欢|爱)(?:什么|啥|吃什么|吃啥|干什么|做什么|看什么|玩什么)"):
        answer(user.get("likes") and "你说过喜欢%s。" % "、".join(user["likes"]), "你还没说过喜欢什么，说来听听？")
    elif turn.has("我不?(?:喜欢|讨厌|爱)(.{1,12}?)[吗么]$") and not turn.has("你"):
        thing = turn.has("我不?(?:喜欢|讨厌|爱)(.{1,12}?)[吗么]$").group(1)
        liked, hated = thing in user.get("likes", []), thing in user.get("dislikes", [])
        answer("你说过你喜欢%s。" % thing if liked else "你说过你不喜欢%s。" % thing if hated
               else "你没跟我说过喜不喜欢%s。" % thing)
    elif turn.has("我对(?:什么|啥)过敏"):
        answer(user.get("allergies") and "你说过对%s过敏。" % "、".join(user["allergies"]), "你没说过对什么过敏。")
    elif turn.has("我(?:养了?什么|有什么宠物|的宠物是什么)"):
        answer(user.get("pet") and "你说你养了%s。" % user["pet"], "你还没说过养宠物的事。")
    elif turn.has("(?:你)?(?:还)?(?:记得我(?:什么|哪些|说过什么)|知道我(?:什么|哪些)|了解我(?:什么|多少)|让你记(?:住|得)?(?:了)?什么|记住了什么)"):
        facts = [("名字", user.get("name")), ("年龄", "age" in user and "%d岁" % user["age"]), ("所在地", user.get("city")),
                 ("老家", user.get("home")), ("职业", user.get("job")), ("生日", user.get("birthday")), ("宠物", user.get("pet")),
                 ("喜欢", "、".join(user.get("likes", []))), ("不喜欢", "、".join(user.get("dislikes", []))),
                 ("过敏", "、".join(user.get("allergies", []))),
                 ("家人朋友", "、".join("%s叫%s" % pair for pair in user.get("others", {}).items())),
                 ("备忘", "；".join(user.get("notes", [])))]
        known = "；".join("%s：%s" % (key, value) for key, value in facts if value)
        answer(known and "我记得这些——%s。" % known, "你还没跟我说过自己的事，我什么都没记。")
    elif turn.has("^(?:请)?(?:忘(?:了|掉|记)我|把我忘了|清除记忆|忘掉我说的|忘掉一切)"):
        user.clear()
        answer("好，关于你的事我都忘掉了。")
    else:
        hit = turn.has("我(?:家)?的?(%s)(?:的名字)?(?:叫什么|叫啥|是谁)" % (_KIN + "|" + _PETS))
        if hit:
            others = user.get("others", {})
            called = others.get(hit.group(1)) or next((name for kind, name in others.items() if kind[-1] == hit.group(1)[-1]
                                                       and re.search(_PETS, kind)), None)
            answer(called and "你说过%s叫%s。" % (hit.group(1), called), "你还没告诉我%s叫什么。" % hit.group(1))
    if found or not learned or (turn.question and not re.search("你呢", text)):
        return found

    key, value = learned[0]
    lines = _told(turn, user.get("name"))
    if key in lines:
        reply = lines[key]()
        extra = [k for k, _ in learned[1:]]
        if key == "name" and extra:
            reply = "%s，你好！你说的我都记下了。" % user["name"]
    elif key == "others":
        reply = "%s叫%s，记住了。" % value
    elif key == "pet":
        named = user.get("others", {}).get(value)
        reply = "%s，名字真好听，记住了。它平时调皮吗？" % named if named else "养了%s啊，叫什么名字？" % value
    elif key == "likes":
        reply = pick(["喜欢%s啊，记下了。是从什么时候开始喜欢的？", "%s不错啊！最喜欢它哪一点？"], turn.memory) % value
    elif key == "dislikes":
        reply = "好，记住你不喜欢%s了。" % value
    elif key == "allergies":
        reply = "记住了，你对%s过敏。买东西、点菜时记得看配料。" % value
    else:
        reply = "记住了：%s。" % value
    if re.search("你呢", turn.t):
        reply += "我叫 PyBot，是个靠规则聊天的程序。"
    # 「我喜欢……」这类闲话让位给更具体的回答；报名字之类优先。
    return [Reply(330 if key in ("likes", "dislikes", "pet") else 510, reply)]
