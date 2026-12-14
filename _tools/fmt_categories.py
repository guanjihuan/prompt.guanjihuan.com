# -*- coding: utf-8 -*-
"""把 src/prompts/*.md 的排版归一。

三个会话各自改过一轮，分类文件的空行写法开始不一致：条目正文与下一个
`## ` 标题之间有的空一行有的不空，个别文件末尾少了换行，还有一个文件多了一
处连续空行。解析器会把正文两端的空行吃掉，所以这些差异不影响构建结果，
但会让 diff 出现无谓的行尾变化，也会给后来改文件的人添乱。

本脚本按库内既有约定归一：
- frontmatter 结束后紧跟第一个 `## `（不留空行），其余 `## ` 之前留一个空行
- 连续空行压成一个
- 文件以恰好一个换行结尾

只动空行与行尾，正文一个字不改。跑之前会先比对解析结果是否一致。
"""
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from console_utf8 import use_utf8_console
use_utf8_console()

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import promptlib

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PROMPT_DIR = os.path.join(ROOT, "src", "prompts")

TITLE_RE = re.compile(r"^##\s")


def normalize(text):
    """按库内约定重排空行，返回新文本。"""
    lines = text.replace("\r\n", "\n").split("\n")

    # frontmatter：开头 --- 到下一个 --- 之间
    fm_end = 0
    if lines and lines[0].strip() == "---":
        for i in range(1, len(lines)):
            if lines[i].strip() == "---":
                fm_end = i
                break

    out = []
    seen_title = False
    for i, line in enumerate(lines):
        is_title = bool(TITLE_RE.match(line)) and i > fm_end
        if is_title:
            if not seen_title:
                # 第一个标题：紧跟 frontmatter，不留空行
                while out and out[-1].strip() == "":
                    out.pop()
                seen_title = True
            else:
                # 其余标题：前面恰好一个空行
                while out and out[-1].strip() == "":
                    out.pop()
                if out:
                    out.append("")
        out.append(line)

    # 连续空行压成一个
    squeezed = []
    for line in out:
        if line.strip() == "" and squeezed and squeezed[-1].strip() == "":
            continue
        squeezed.append(line)

    text = "\n".join(squeezed).rstrip("\n") + "\n"
    return text


def main():
    apply = "--apply" in sys.argv
    changed = []
    for fn in sorted(os.listdir(PROMPT_DIR)):
        if not fn.endswith(".md"):
            continue
        path = os.path.join(PROMPT_DIR, fn)
        with open(path, "r", encoding="utf-8") as f:
            raw = f.read()
        new = normalize(raw)
        if new == raw:
            continue
        # 排版变了，解析结果必须一样
        before = promptlib.load()
        with open(path, "w", encoding="utf-8", newline="\n") as f:
            f.write(new)
        after = promptlib.load()
        if before != after:
            with open(path, "w", encoding="utf-8", newline="\n") as f:
                f.write(raw)
            print("!! %s 归一后解析结果变了，已还原" % fn)
            continue
        changed.append(fn)
        if not apply:
            with open(path, "w", encoding="utf-8", newline="\n") as f:
                f.write(raw)

    if changed:
        print("需要归一的文件 %d 个：" % len(changed))
        for fn in changed:
            print("  %s" % fn)
        if not apply:
            print("\n（这是预览，加 --apply 才真正写入）")
        else:
            print("\n已写入。")
    else:
        print("全部已符合约定，无需改动。")


if __name__ == "__main__":
    main()
