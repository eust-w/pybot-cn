"""每行输入一句回复，只用中文引擎：echo 你好 | python -m bot_cn"""
import sys

from .runtime import turn


def main():
    memory = {}
    for line in sys.stdin:
        print(" ".join(turn(line.rstrip("\r\n"), memory)["reply"].split()), flush=True)


if __name__ == "__main__":
    main()
