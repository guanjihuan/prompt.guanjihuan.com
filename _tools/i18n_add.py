# -*- coding: utf-8 -*-
"""按库内既有格式读写 src/i18n/en/*.json。

标准库 json.dump 会把 "tags" 数组摊成多行，库里既有文件是把标签写在同一行，
所以这里自己排版：缩进两格，标签数组行内，写完保留文件末尾换行。
"""
import io
import json
import os
import re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
EN_DIR = os.path.join(ROOT, "src", "i18n", "en")


def _esc(s):
    return json.dumps(s, ensure_ascii=False)


def dumps(obj):
    """按库内格式输出整个 i18n 文件内容。"""
    out = io.StringIO()
    out.write("{\n")
    out.write('  "category": {\n')
    out.write('    "name": %s,\n' % _esc(obj["category"]["name"]))
    out.write('    "desc": %s\n' % _esc(obj["category"]["desc"]))
    out.write("  },\n")
    out.write('  "prompts": {\n')
    items = list(obj["prompts"].items())
    for n, (pid, p) in enumerate(items):
        out.write('    %s: {\n' % _esc(pid))
        out.write('      "title": %s,\n' % _esc(p["title"]))
        tags = ", ".join(_esc(t) for t in p["tags"])
        out.write('      "tags": [%s],\n' % tags)
        out.write('      "short": %s,\n' % _esc(p["short"]))
        out.write('      "content": %s\n' % _esc(p["content"]))
        out.write("    }%s\n" % ("," if n < len(items) - 1 else ""))
    out.write("  }\n")
    out.write("}\n")
    return out.getvalue()


def load(name):
    path = os.path.join(EN_DIR, name if name.endswith(".json") else name + ".json")
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def save(name, obj):
    path = os.path.join(EN_DIR, name if name.endswith(".json") else name + ".json")
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write(dumps(obj))


def merge(name, entries):
    """把 entries（id -> 四字段）并进既有文件并写回；返回新增条数。"""
    obj = load(name)
    added = 0
    for pid, p in entries.items():
        if pid in obj["prompts"]:
            continue
        obj["prompts"][pid] = {
            "title": p["title"], "tags": list(p["tags"]),
            "short": p["short"], "content": p["content"],
        }
        added += 1
    save(name, obj)
    return added
