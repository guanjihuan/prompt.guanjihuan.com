# -*- coding: utf-8 -*-
"""中英文译文的深度比对：找出机器巡检查不出的问题。

比 i18n_audit.py 更严：
  1. 标签：中文标签逐个对应到英文标签，缺译、重复
  2. 标题：长度上限、大小写、结尾标点
  3. 短句：与正文重复、长度比例、结尾标点
  4. 正文：残留中文/中文标点、结尾标点、句数对照
  5. 交付清单：中文以「交付……」收尾的，英文必须把交付物译出来
  6. 复制粘贴：不同条目用了同一句英文
  7. 占位符：英文里留下 XXX / TODO / <...> 之类要人填空的地方
  8. 术语：同一中文词在全库译法不一致

用法：python _tools/i18n_deep.py
退出码非 0 表示有缺漏。
"""

import json
import os
import re
import sys
from collections import defaultdict

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

CJK = re.compile(r"[一-鿿　-〿＀-￯]")
CJK_PUNCT = re.compile(r"[，。、；：？！「」『』（）《》【】…—～·“”‘’]")
SENT_SPLIT = re.compile(r"(?<=[.!?])\s+")
PLACEHOLDER = re.compile(r"XXX|TODO|TBD|\bFIXME\b|<[^>]{1,20}>|\[[^\]]{1,20}\]")
DOUBLE_WORD = re.compile(r"\b(\w+)\s+\1\b", re.I)
LOWER_OK = {"git", "gitignore", "i18n"}   # 技术专名本来就小写


def zh_source():
    """从 src/prompts/*.md 解析中文原文。"""
    src_dir = os.path.join(ROOT, "src", "prompts")
    out = {}
    for fname in sorted(os.listdir(src_dir)):
        if not fname.endswith(".md"):
            continue
        cid = fname[:-3]
        with open(os.path.join(src_dir, fname), "r", encoding="utf-8") as fh:
            text = fh.read()
        items = {}
        for block in re.split(r"^## ", text, flags=re.M)[1:]:
            title = block.split("\n", 1)[0].strip()
            pid = re.search(r"<!-- id: ([A-Za-z0-9][A-Za-z0-9_-]*) -->", block)
            tags = re.search(r"<!-- t: (.*?) -->", block)
            short = re.search(r"<!-- s: (.*?) -->", block)
            body = re.sub(r"<!--.*?-->", "", block.split("\n", 1)[1] if "\n" in block else "")
            if not pid:
                continue
            items[pid.group(1)] = {
                "title": title,
                "tags": [t.strip() for t in tags.group(1).split(",")] if tags else [],
                "short": short.group(1).strip() if short else "",
                "content": body.strip(),
            }
        out[cid] = items
    return out


def en_entries():
    """返回 ({prompt_id: entry}, {category_stem: category_meta}, {prompt_id: file})。"""
    en_dir = os.path.join(ROOT, "src", "i18n", "en")
    prompts, cat_meta, owner = {}, {}, {}
    for fname in sorted(os.listdir(en_dir)):
        if not fname.endswith(".json"):
            continue
        with open(os.path.join(en_dir, fname), "r", encoding="utf-8") as fh:
            data = json.load(fh)
        meta = data.get("category") or {}
        if meta:
            cat_meta[fname[:-5]] = meta
        for pid, item in (data.get("prompts") or {}).items():
            prompts[pid] = item
            owner[pid] = fname
    return prompts, cat_meta, owner


def check_tags(problems, zh, en, owner):
    """标签：数量、重复、顺序对应的中文标签一致。"""
    for pid, z in zh.items():
        e = en.get(pid)
        if not e:
            continue
        ztags, etags = z["tags"], e["tags"]
        where = "%s %s" % (owner.get(pid, "?"), pid)
        if len(ztags) != len(etags):
            problems.append("%s 标签数量不等：中文 %d 英文 %d（%s）" % (where, len(ztags), len(etags), ztags))
        if len(set(t.lower() for t in etags)) != len(etags):
            problems.append("%s 英文标签有重复：%s" % (where, etags))
        for t in etags:
            if not t.strip():
                problems.append("%s 英文标签为空" % where)
            elif t != t.strip():
                problems.append("%s 英文标签首尾有空格：%r" % (where, t))
            # 技术专名本来就小写，不算大小写问题
            elif t[:1].islower() and t not in LOWER_OK:
                problems.append("%s 英文标签首字母未大写：%r" % (where, t))


def check_title(problems, zh, en, owner):
    """标题：长度、句式、结尾标点。"""
    for pid, z in zh.items():
        e = en.get(pid)
        if not e:
            continue
        t = e["title"]
        where = "%s %s" % (owner.get(pid, "?"), pid)
        if len(t) > 72:
            problems.append("%s 英文标题过长(%d)：%r" % (where, len(t), t))
        if t and t[-1] in ".。!！?？":
            problems.append("%s 英文标题带句末标点：%r" % (where, t))
        if t and t[0].islower():
            problems.append("%s 英文标题首字母未大写：%r" % (where, t))
        if CJK.search(t):
            problems.append("%s 英文标题残留中文：%r" % (where, t))


def check_short(problems, zh, en, owner):
    """短句：与正文重复、长度比例、结尾标点。"""
    for pid, z in zh.items():
        e = en.get(pid)
        if not e:
            continue
        s, c = e.get("short", ""), e.get("content", "")
        where = "%s %s" % (owner.get(pid, "?"), pid)
        if s and s.strip() == c.strip():
            problems.append("%s 英文短句与正文完全相同" % where)
        if s and c and len(s) >= len(c):
            problems.append("%s 英文短句不比正文短(%d >= %d)" % (where, len(s), len(c)))
        if s and s[-1] not in ".!?":
            problems.append("%s 英文短句缺句末标点：%r" % (where, s))
        if s and len(s.split()) < 4:
            problems.append("%s 英文短句过短：%r" % (where, s))
        if s and len(s.split()) > 20:
            problems.append("%s 英文短句过长(%d 词)：%r" % (where, len(s.split()), s))


def check_content(problems, zh, en, owner):
    """正文：残留中文/标点、结尾标点、句数、占位符、重复词。"""
    for pid, z in zh.items():
        e = en.get(pid)
        if not e:
            continue
        c = e.get("content", "")
        where = "%s %s" % (owner.get(pid, "?"), pid)
        if CJK.search(c):
            problems.append("%s 英文正文残留中文：%r" % (where, c[:60]))
        if CJK_PUNCT.search(c):
            problems.append("%s 英文正文含中文标点：%r" % (where, c[:60]))
        if c and c[-1] not in ".!?":
            problems.append("%s 英文正文缺句末标点：%r" % (where, c[-40:]))
        if "  " in c:
            problems.append("%s 英文正文含连续空格" % where)
        if PLACEHOLDER.search(c) or PLACEHOLDER.search(e.get("short", "")):
            problems.append("%s 英文译文里留了占位符" % where)
        for m in DOUBLE_WORD.finditer(c):
            problems.append("%s 英文正文有重复词：%r" % (where, m.group(0)))
        zn = len([s for s in re.split(r"[。？！]", z["content"]) if s.strip()])
        en_n = len([s for s in SENT_SPLIT.split(c.strip()) if s.strip()])
        if zn and en_n < zn - 1:
            problems.append("%s 英文正文句数少于中文：中文 %d 英文 %d" % (where, zn, en_n))


DELIVER_VERBS = r"Deliver|Give me|Produce|Provide|Return|Hand over|Submit|Output"


def check_deliverables(problems, zh, en, owner):
    """中文以「交付……」收尾的，英文必须把交付物译出来。"""
    for pid, z in zh.items():
        e = en.get(pid)
        if not e:
            continue
        where = "%s %s" % (owner.get(pid, "?"), pid)
        if "交付" not in z["content"]:
            continue
        c = e.get("content", "")
        verbs = re.findall(r"(?:(?<=[.!?])\s+|^)(%s)\b" % DELIVER_VERBS, c)
        if not verbs:
            problems.append("%s 中文结尾有「交付…」，英文正文里找不到交付清单" % where)
        else:
            tail = c.split(verbs[-1], 1)[1]
            if len(tail.split()) < 5:
                problems.append("%s 英文交付清单过短，可能漏译：%r" % (where, c[-60:]))


def check_deliver_verb(problems, zh, en, owner):
    """交付句统一用 Deliver；Give me / Produce 等写法只在少数条目里出现，属跑偏。"""
    others = []
    for pid, z in zh.items():
        e = en.get(pid)
        if not e:
            continue
        c = e.get("content", "")
        verbs = re.findall(r"(?:(?<=[.!?])\s+|^)(%s)\b" % DELIVER_VERBS, c)
        if verbs and verbs[-1] != "Deliver":
            others.append((owner.get(pid, "?"), pid, verbs[-1]))
    for fname, pid, verb in others:
        problems.append("%s %s 交付句用了 %r，全库统一用 Deliver" % (fname, pid, verb))


def check_copies(problems, en, owner):
    """不同条目不该共用同一句英文（复制粘贴没改）。"""
    by_content = defaultdict(list)
    by_short = defaultdict(list)
    for pid, item in en.items():
        by_content[item.get("content", "").strip()].append(pid)
        if item.get("short", "").strip():
            by_short[item["short"].strip()].append(pid)
    for text, pids in by_content.items():
        if len(pids) > 1 and text:
            problems.append("这 %d 条英文正文完全相同：%s" % (len(pids), " ".join(sorted(pids))))
    for text, pids in by_short.items():
        if len(pids) > 1:
            problems.append("这 %d 条英文短句完全相同：%s" % (len(pids), " ".join(sorted(pids))))


def check_terms(problems, zh, en):
    """术语一致性：同一中文标签在不同条目译法不统一。

    `_tools/i18n_tags.py` 的 ALLOW 列了「同一个中文词的两种实义」
    （边界 = 范围边界 / 边界条件），这些不算是译法不统一。
    """
    try:
        sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
        from i18n_tags import ALLOW
    except ImportError:
        ALLOW = set()
    zh2en = defaultdict(lambda: defaultdict(int))
    for pid, z in zh.items():
        e = en.get(pid)
        if not e:
            continue
        ztags, etags = z["tags"], e["tags"]
        if len(ztags) != len(etags):
            continue
        for zt, et in zip(ztags, etags):
            zh2en[zt][et] += 1
    for zt, m in sorted(zh2en.items()):
        if len(m) > 1:
            best = max(m.items(), key=lambda kv: kv[1])[0]
            others = sorted(k for k, v in m.items()
                            if k != best and v >= 2 and (zt, k) not in ALLOW)
            if others:
                problems.append("术语 '%s' 译法不统一：主用 %r，另有 %s" % (zt, best, others))


def check_category_meta(problems, cat_meta):
    """分类名/描述：英文存在、长度合理、无残留中文。"""
    for cid, meta in cat_meta.items():
        for k in ("name", "desc"):
            if not meta.get(k, "").strip():
                problems.append("分类 %s 缺英文 %s" % (cid, k))
            elif CJK.search(meta[k]):
                problems.append("分类 %s 的 %s 残留中文：%r" % (cid, k, meta[k][:40]))


def main():
    problems = []
    zh_all = zh_source()
    zh_flat = {}
    for cid, items in zh_all.items():
        for pid, item in items.items():
            zh_flat[pid] = item
    en, cat_meta, owner = en_entries()

    for cid, items in zh_all.items():
        for pid in items:
            if pid not in en:
                problems.append("条目 %s（%s）没有英文译文" % (pid, items[pid]["title"]))

    check_tags(problems, zh_flat, en, owner)
    check_title(problems, zh_flat, en, owner)
    check_short(problems, zh_flat, en, owner)
    check_content(problems, zh_flat, en, owner)
    check_deliverables(problems, zh_flat, en, owner)
    check_deliver_verb(problems, zh_flat, en, owner)
    check_copies(problems, en, owner)
    check_terms(problems, zh_flat, en)
    check_category_meta(problems, cat_meta)

    if problems:
        print("发现 %d 个问题：" % len(problems))
        for p in problems:
            print("  - " + p)
        return 1
    print("中英文深度比对通过")
    return 0


if __name__ == "__main__":
    sys.exit(main())
