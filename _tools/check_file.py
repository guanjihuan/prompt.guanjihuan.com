# -*- coding: utf-8 -*-
"""逐条体检一个（或多个）分类文件：把 style_check 的体例检查跑在每一条上。

用法：python _tools/check_file.py src/prompts/50-writing.md [更多文件...]
退出码非 0 表示有 error 级问题。
"""
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import style_check


def parse(path):
    """把一个分类文件拆成 [(标题, id, 标签, 简洁表达, 正文)]。"""
    text = open(path, encoding="utf-8").read()
    out = []
    for block in re.split(r"\n## ", text)[1:]:
        lines = block.split("\n")
        title = lines[0].strip()
        pid = tags = short = None
        body = ""
        for ln in lines[1:]:
            s = ln.strip()
            if s.startswith("<!-- id:"):
                pid = s.split(":", 1)[1].replace("-->", "").strip()
            elif s.startswith("<!-- t:"):
                tags = [t.strip() for t in s.split(":", 1)[1].replace("-->", "").split(",") if t.strip()]
            elif s.startswith("<!-- s:"):
                short = s.split(":", 1)[1].replace("-->", "").strip()
            elif s and not s.startswith("<!--"):
                body = s
        out.append((title, pid, tags, short, body))
    return out


def main(argv):
    if len(argv) < 2:
        print(__doc__)
        return 2
    errors = warns = 0
    for path in argv[1:]:
        print("== %s" % path)
        for title, pid, tags, short, body in parse(path):
            issues = style_check.check(title, body, short or "", tags or [])
            if not issues:
                print("  OK   %s（正文 %d 字 / 简洁 %d 字）" % (title, len(body), len(short or "")))
                continue
            for level, msg in issues:
                print("  %-5s %s | %s" % (level.upper(), title, msg))
            if any(lv == "error" for lv, _ in issues):
                errors += 1
            else:
                warns += 1
    print("\nerror 条目 %d，warn 条目 %d" % (errors, warns))
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
