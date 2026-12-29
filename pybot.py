#!/usr/bin/env python3
"""在终端里和 PyBot 聊天，中文英文都行。

    python -m pybot                      交互聊天
    python -m pybot -p "你想说的话"       回答一句就退出
    echo "你好" | python -m pybot        每行输入一句回复

中文由 bot_cn/ 回答，英文由上游的 bot/ 回答（原样取自 huggingface/pybot），bot_cn/router.py
按每一行的语言来选。这个文件只负责命令行，不含聊天逻辑。改自上游的 pybot.py（Apache-2.0）。
"""
import argparse
import os
import random
import sys
import time
import unicodedata

__version__ = "0.1.0"

# bot/ 取自 huggingface/pybot 的 7d63c7f，对应蜂群仓库里的这个提交。
SOURCE_COMMIT = "24cbc0439e07fd015c0747ab3be6e782a42b5c5b"

LOGO = r"""
    ____        ____        __
   / __ \__  __/ __ )____  / /_
  / /_/ / / / / __  / __ \/ __/
 / ____/ /_/ / /_/ / /_/ / /_
/_/    \__, /_____/\____/\__/
      /____/
""".strip("\n")

SCREEN = {
    "zh": {
        "tagline": "纯 Python 写的聊天机器人，中文版。没有权重，没有训练，只有规则。",
        "hint": "输入一句话按回车。/reset 重新开始，/help 看帮助，/exit 退出。",
        "help": "命令：\n  /reset   清屏并重新开始（PyBot 会忘掉说过的话），也可以输入 /重置\n"
                "  /help    显示这段帮助，也可以输入 /帮助\n  /exit    退出，也可以输入 /退出 或按 Ctrl+D\n"
                "不知道聊什么就输入「你会什么」。用英文说话，它会用英文回答（第一次要等几秒载入）。",
        "new": "新的对话开始了。", "user": "你: ", "bot": "pybot: ", "nothing": "我在听，你接着说。",
    },
    "en": {
        "tagline": "A chatbot written in plain Python. No weights, no training, just rules.",
        "hint": "Type a message and press Enter. /reset starts a new conversation, /exit quits.",
        "help": "Commands:\n  /reset   clear the screen and start again (PyBot forgets what was said)\n"
                "  /help    show this help\n  /exit    quit (Ctrl+D works too)",
        "new": "New conversation.", "user": "user: ", "bot": "pybot: ", "nothing": "Hello!",
    },
}

COMMANDS = {"/exit": "exit", "/quit": "exit", "/bye": "exit", "/退出": "exit", "/再见": "exit",
            "/reset": "reset", "/重置": "reset", "/重新开始": "reset", "/help": "help", "/帮助": "help"}


class Runtime:
    """把 --lang 的选择固定下来，对外和上游的 runtime 一样只有 turn(text, memory)。"""

    def __init__(self, lang):
        from bot_cn import router
        self.lang, self.router = lang, router
        if lang == "en":
            router.load_english()

    def turn(self, text, memory):
        return self.router.turn(text, memory, self.lang)


def load_bot(lang="auto"):
    here = os.path.dirname(os.path.abspath(__file__))
    try:
        import bot_cn  # noqa: F401
    except ModuleNotFoundError as error:
        if error.name != "bot_cn":
            raise
        sys.path.insert(0, here)
    return Runtime(lang)


def screen(args):
    return SCREEN["en" if args.lang == "en" else "zh"]


def answer(runtime, text, memory):
    """一轮：(回复, 模块, 秒数)。回复总是非空的一行，一轮不会抛异常。"""
    start = time.perf_counter()
    try:
        result = runtime.turn(text, memory)
        reply, module = " ".join(str(result["reply"]).split()), result.get("module")
    except Exception:  # noqa: BLE001 - 保持约定：总有一句回复
        reply, module = "", None
    nothing = SCREEN["en" if memory.get("lang") == "en" else "zh"]["nothing"]
    return reply or nothing, module, time.perf_counter() - start


def details(module, seconds):
    return "[module: %s | %.0f ms]" % (module or "none", seconds * 1000)


def one_shot(runtime, args):
    """只有 -p：回答一句就退出。"""
    reply, module, seconds = answer(runtime, args.prompt, {})
    print(reply, flush=True)
    if args.verbose:
        print(details(module, seconds), file=sys.stderr)


def pipe(runtime, args):
    """输入不是终端：每行一句回复。"""
    memory = {}
    for line in sys.stdin:
        reply, module, seconds = answer(runtime, line.rstrip("\r\n"), memory)
        print(reply, flush=True)
        if args.verbose:
            print(details(module, seconds), file=sys.stderr, flush=True)


def opening(words):
    print(LOGO + "\n")
    print(words["tagline"])
    print(words["hint"] + "\n")


def clear_screen():
    """清屏，包括已经滚上去的内容。"""
    if os.name == "nt":
        os.system("cls")
    else:
        sys.stdout.write("\033[H\033[2J\033[3J")
        sys.stdout.flush()


def chat(runtime, args):
    """终端里的交互聊天。"""
    try:
        import readline  # noqa: F401 - 让 input() 支持行编辑和历史
    except ImportError:
        pass
    words = screen(args)
    opening(words)
    memory = {}
    first = args.prompt
    while True:
        if first is not None:
            text, first = first, None
            print(words["user"] + text)
        else:
            try:
                text = input(words["user"])
            except (EOFError, KeyboardInterrupt):
                print()
                break
        # NFKC：输入法打出的全角「／ｅｘｉｔ」也认
        typed = unicodedata.normalize("NFKC", text).strip().lower()
        command = COMMANDS.get(typed)
        if command == "exit":
            break
        if command == "reset":
            memory = {}
            if args.seed is not None:
                random.seed(args.seed)
            if sys.stdout.isatty():
                clear_screen()
                opening(words)
            else:
                print(words["new"] + "\n")
            continue
        if command == "help":
            print(words["help"] + "\n")
            continue
        if not typed:
            continue
        reply, module, seconds = answer(runtime, text, memory)
        print(words["bot"] + reply)
        if args.verbose:
            print(details(module, seconds))
        print()


def main(argv=None):
    parser = argparse.ArgumentParser(
        prog="pybot", description="和 PyBot 聊天：纯 Python 规则写成的聊天机器人，支持中文和英文。",
        epilog="不带参数就进入交互聊天；用管道输入时，每行回答一句。")
    parser.add_argument("-p", "--prompt", metavar="TEXT", help="只回答这一句，然后退出")
    parser.add_argument("-i", "--interactive", action="store_true", help="和 -p 一起用：答完第一句后继续聊")
    parser.add_argument("-l", "--lang", choices=("auto", "zh", "en"), default="auto",
                        help="auto 按每句话的语言自动选择（默认），zh 只用中文引擎，en 只用英文引擎")
    parser.add_argument("-s", "--seed", type=int, metavar="N", help="固定随机种子，让措辞可以重现")
    parser.add_argument("-v", "--verbose", action="store_true", help="每句回复后显示是哪个模块答的、用了多久")
    parser.add_argument("--version", action="version",
                        version="pybot-cn %s (bot at commit %s)" % (__version__, SOURCE_COMMIT[:12]))
    args = parser.parse_args(argv)

    for stream in (sys.stdin, sys.stdout):
        # 管道一律按 UTF-8 读写，不受系统默认编码（例如 Windows 的 GBK）影响。
        if hasattr(stream, "reconfigure") and not stream.isatty():
            stream.reconfigure(encoding="utf-8", errors="replace")
    if args.seed is not None:
        random.seed(args.seed)
    runtime = load_bot(args.lang)
    if args.prompt is None and sys.stdin.isatty() or args.prompt is not None and args.interactive:
        chat(runtime, args)
    elif args.prompt is not None:
        one_shot(runtime, args)
    else:
        pipe(runtime, args)
    return 0


if __name__ == "__main__":
    sys.exit(main())
