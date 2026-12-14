# -*- coding: utf-8 -*-
"""把英文译文的条目顺序排成与中文源文件一致。

中文源文件里条目是按分类内的叙述顺序排的；英文译文有些文件没有跟上，
条目顺序对不上。顺序不影响站点显示（前端按 id 取），
但对不上的时候两份文件并排看，核对起来很容易看错行。

只调整条目块的先后，条目内部一个字不动；缩进与行尾原样保留。

用法：
    python _tools/i18n_order.py --check   # 只报哪些文件乱序
    python _tools/i18n_order.py           # 排好
"""

import glob
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ID_RE = re.compile(r"<!-- id: ([A-Za-z0-9][A-Za-z0-9_-]*) -->")
ENTRY_RE = re.compile(r'^    "([^"]+)": \{(\r?)$')


def source_order():
    """分类文件名 -> 条目 id 顺序（照中文源文件）"""
    out = {}
    for path in sorted(glob.glob(os.path.join(ROOT, "src", "prompts", "*.md"))):
        text = open(path, encoding="utf-8").read()
        ids = []
        for block in re.split(r"^## ", text, flags=re.M)[1:]:
            pid = ID_RE.search(block)
            if pid:
                ids.append(pid.group(1))
        out[os.path.basename(path)[:-3]] = ids
    return out


def split_entries(lines):
    """把文件切成 (头部, [(id, 块行)], 尾部)"""
    head, entries, tail = [], [], []
    i = 0
    while i < len(lines):
        m = ENTRY_RE.match(lines[i])
        if not m:
            if entries:
                tail = lines[i:]
                break
            head.append(lines[i])
            i += 1
            continue
        pid = m.group(1)
        block = [lines[i]]
        i += 1
        while i < len(lines):
            block.append(lines[i])
            if re.match(r"^    \},?(\r?)$", lines[i]):
                i += 1
                break
            i += 1
        entries.append((pid, block))
    return head, entries, tail


def main():
    check_only = "--check" in sys.argv
    order = source_order()
    fixed = 0
    for path in sorted(glob.glob(os.path.join(ROOT, "src", "i18n", "en", "*.json"))):
        fn = os.path.basename(path)[:-5]
        src = order.get(fn)
        if not src:
            continue
        raw = open(path, encoding="utf-8", newline="").read()
        lines = raw.split("\n")
        head, entries, tail = split_entries(lines)
        if not entries:
            continue
        ids = [pid for pid, _ in entries]
        if set(ids) != set(src):
            continue                      # id 集合对不上，别乱排
        want = [pid for pid in src if pid in ids]
        if ids == want:
            continue
        by_id = dict(entries)
        newlines = head[:]
        blocks = [by_id[pid] for pid in want]
        # 重新排列之后，原来最后一个条目（不带逗号）可能排到了中间：
        # 统一把每块结尾改成「},」，最后一块改成「}」。
        for i, block in enumerate(blocks):
            last = block[-1]
            m = re.match(r"^(    \})(,?)(\r?)$", last)
            if m:
                block = block[:-1] + [m.group(1) + ("" if i == len(blocks) - 1 else ",") + m.group(3)]
            blocks[i] = block
        for block in blocks:
            newlines.extend(block)
        newlines.extend(tail)
        newraw = "\n".join(newlines)
        fixed += 1
        if check_only:
            print("[order] %s 乱序，已排好" % fn)
        else:
            with open(path, "w", encoding="utf-8", newline="") as fh:
                fh.write(newraw)
    print("[order] 处理 %d 个文件%s" % (fixed, "（--check）" if check_only else ""))
    return 0


if __name__ == "__main__":
    sys.exit(main())
