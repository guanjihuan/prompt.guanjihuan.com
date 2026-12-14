# -*- coding: utf-8 -*-
"""分类维护工具：搬条目、改分类名与说明、改条目标题。

设计目标：任何一次修改都**逐字节保留**条目正文、标签、简洁表达与稳定 id，
只改归属与 frontmatter / 标题，避免与并行会话的正文改写互相覆盖。

用法示例（在本文件所在目录的上级，即仓库根目录执行）：

    python _tools/cat_edit.py move 63-project-audit.md "某个标题" 02-code-check.md
    python _tools/cat_edit.py rename 56-responsibility.md --name "责任与判断"
    python _tools/cat_edit.py title 36-loop.md "归档暂用材料并留一份备份" "归档暂用材料指令块"

脚本是幂等不了的（有副作用），改完请跑 `python build.py --check`。
"""
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PROMPT_DIR = os.path.join(ROOT, "src", "prompts")
EN_DIR = os.path.join(ROOT, "src", "i18n", "en")

FENCE_RE = re.compile(r"^\s*(```+|~~~+)")
TITLE_RE = re.compile(r"^##\s+(.*\S)\s*$")


def read_text(path):
    raw = open(path, "rb").read().decode("utf-8")
    crlf = "\r\n" in raw
    return raw.replace("\r\n", "\n"), crlf


def write_text(path, text, crlf):
    if crlf:
        text = text.replace("\n", "\r\n")
    with open(path, "wb") as f:
        f.write(text.encode("utf-8"))


def load(path):
    text, crlf = read_text(path)
    lines = text.split("\n")
    if lines[0].strip() != "---":
        raise SystemExit("缺少 frontmatter：%s" % path)
    for i in range(1, len(lines)):
        if lines[i].strip() == "---":
            meta_lines, end = lines[1:i], i
            break
    else:
        raise SystemExit("frontmatter 未闭合：%s" % path)
    blocks, cur, in_fence, marker = [], None, False, None
    for line in lines[end + 1:]:
        m = FENCE_RE.match(line)
        if m:
            g = m.group(1)
            if not in_fence:
                in_fence, marker = True, g
            elif g == marker:
                in_fence, marker = False, None
            if cur is not None:
                cur.append(line)
            continue
        if not in_fence:
            tm = TITLE_RE.match(line)
            if tm:
                if cur is not None:
                    blocks.append(cur)
                cur = [line]
                continue
        if cur is not None:
            cur.append(line)
    if cur is not None:
        blocks.append(cur)
    entries = []
    for blk in blocks:
        while blk and not blk[-1].strip():
            blk.pop()
        title = TITLE_RE.match(blk[0]).group(1).strip()
        pid = ""
        for line in blk[1:]:
            im = re.match(r"<!--\s*id:\s*(\S+)\s*-->", line)
            if im:
                pid = im.group(1)
                break
        entries.append({"title": title, "id": pid, "lines": blk})
    return {"path": path, "crlf": crlf, "meta_lines": meta_lines, "entries": entries}


def render(cat):
    head = ["---"] + cat["meta_lines"] + ["---"]
    body = "\n\n".join("\n".join(e["lines"]) for e in cat["entries"])
    return "\n".join(head) + "\n" + body + "\n"


def save(cat):
    write_text(cat["path"], render(cat), cat["crlf"])


def find(cat, title):
    for i, e in enumerate(cat["entries"]):
        if e["title"] == title:
            return i
    raise SystemExit("条目「%s」不在 %s" % (title, os.path.basename(cat["path"])))


def _en_path(fn):
    return os.path.join(EN_DIR, os.path.splitext(fn)[0] + ".json")


def _load_en(fn):
    path = _en_path(fn)
    text, crlf = read_text(path)
    expanded = '"tags": [\n' in text
    return json.loads(text), crlf, expanded


def _dump_en(obj, expanded):
    text = json.dumps(obj, indent=2, ensure_ascii=False)
    if not expanded:
        lines, res, k = text.split("\n"), [], 0
        while k < len(lines):
            m = re.match(r'^(\s*)"tags": \[$', lines[k])
            if m:
                ind = m.group(1)
                items = []
                j = k + 1
                while j < len(lines) and not lines[j].strip().startswith("]"):
                    items.append(lines[j].strip().rstrip(","))
                    j += 1
                comma = "," if lines[j].strip().endswith(",") else ""
                res.append('%s"tags": [%s]%s' % (ind, ", ".join(items), comma))
                k = j + 1
                continue
            res.append(lines[k])
            k += 1
        text = "\n".join(res)
    return text + "\n"


def _save_en(fn, obj, crlf, expanded):
    write_text(_en_path(fn), _dump_en(obj, expanded), crlf)


def move(src_fn, title, dst_fn, after=None):
    """把条目从 src_fn 搬到 dst_fn；after 指定插到目标里的哪条之后。"""
    src = load(os.path.join(PROMPT_DIR, src_fn))
    dst = load(os.path.join(PROMPT_DIR, dst_fn))
    entry = src["entries"].pop(find(src, title))
    if after:
        dst["entries"].insert(find(dst, after) + 1, entry)
    else:
        dst["entries"].append(entry)
    save(src)
    save(dst)
    if os.path.exists(_en_path(src_fn)) and os.path.exists(_en_path(dst_fn)):
        s_obj, s_crlf, s_exp = _load_en(src_fn)
        d_obj, d_crlf, d_exp = _load_en(dst_fn)
        pid = entry["id"]
        if pid in s_obj.get("prompts", {}):
            d_obj["prompts"][pid] = s_obj["prompts"].pop(pid)
            _save_en(src_fn, s_obj, s_crlf, s_exp)
            _save_en(dst_fn, d_obj, d_crlf, d_exp)
    print("move: %s「%s」→ %s" % (src_fn, title, dst_fn))


def rename_category(fn, name=None, desc=None, en_name=None, en_desc=None):
    """改分类名与说明（中文 frontmatter + 英文译文同步）。"""
    cat = load(os.path.join(PROMPT_DIR, fn))
    out = []
    for line in cat["meta_lines"]:
        key = line.split(":", 1)[0].strip() if ":" in line else ""
        if key == "name" and name:
            out.append("name: %s" % name)
        elif key == "desc" and desc:
            out.append("desc: %s" % desc)
        else:
            out.append(line)
    cat["meta_lines"] = out
    save(cat)
    if os.path.exists(_en_path(fn)):
        obj, crlf, exp = _load_en(fn)
        if en_name:
            obj["category"]["name"] = en_name
        if en_desc:
            obj["category"]["desc"] = en_desc
        _save_en(fn, obj, crlf, exp)
    print("rename: %s → %s" % (fn, name or desc or ""))


def rename_entry(fn, old_title, new_title):
    """改条目标题（中文），英文标题不动。"""
    cat = load(os.path.join(PROMPT_DIR, fn))
    idx = find(cat, old_title)
    cat["entries"][idx]["lines"][0] = "## " + new_title
    save(cat)
    print("title: %s「%s」→「%s」" % (fn, old_title, new_title))


def main():
    if len(sys.argv) < 2:
        print(__doc__)
        return
    cmd = sys.argv[1]
    if cmd == "move":
        src, title, dst = sys.argv[2], sys.argv[3], sys.argv[4]
        after = sys.argv[5] if len(sys.argv) > 5 else None
        move(src, title, dst, after)
    elif cmd == "rename":
        fn = sys.argv[2]
        kw = {}
        args = sys.argv[3:]
        for i in range(0, len(args) - 1, 2):
            kw[args[i].lstrip("-")] = args[i + 1]
        rename_category(fn, kw.get("name"), kw.get("desc"),
                        kw.get("en-name"), kw.get("en-desc"))
    elif cmd == "title":
        rename_entry(sys.argv[2], sys.argv[3], sys.argv[4])
    else:
        raise SystemExit("未知命令：%s" % cmd)


if __name__ == "__main__":
    main()
