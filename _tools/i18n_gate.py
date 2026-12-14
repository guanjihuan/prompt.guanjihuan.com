# -*- coding: utf-8 -*-
"""中英文对照的硬卡口：机器能判、但 i18n_deep.py 原来漏掉的那几类。

补的口子：
  1. 英文正文里的分号——术语表第八节要求中文分号拆成独立句，英文不许留 `;`
  2. 英文短句漏掉中文短句的限定词——`short` 是要直接粘贴的字段，漏一个限定词这条提示词就残废
  3. 英文短句凭空多出数字——中文没有的量化（"for years"、"three rounds"）
  4. 英文短句用「交付」以外的写法交差——Give me / Produce / hand over
  5. 分类说明里的跨类引用——中文写「见「X」」，英文要写 see X，不能写成同位语
  6. 英文正文里的 please / you need to / 中文正文有「交付」而英文没有 deliver

分两级：
  · 硬伤（problem）：判定明确、不会误伤，有硬伤退出码非 0，可进 CI
  · 建议（suggest）：靠词表匹配，可能误伤，只报不拦

用法：
    python _tools/i18n_gate.py           # 硬伤 + 建议都报
    python _tools/i18n_gate.py --hard    # 只报硬伤
    python _tools/i18n_gate.py --quiet   # 只报汇总
退出码非 0 表示有硬伤。
"""

import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

ID_RE = re.compile(r"<!-- id: ([A-Za-z0-9][A-Za-z0-9_-]*) -->")
SHORT_RE = re.compile(r"<!-- s: (.*?) -->")
CJK = re.compile(r"[一-鿿]")

# 硬伤：英文里明确不该出现的写法。
BAD_EN_HARD = [
    (r"\bplease\b", "不用 please"),
    (r"\byou need to\b", "不用 you need to"),
]

# 交付句专用：中文短句写了「交付」，英文短句却用别的方式交差。
DELIVER_ALTERNATIVES = [
    (r"\bGive me\b", "Give me"),
    (r"\bProduce\b", "Produce"),
    (r"\bhand over\b", "hand over"),
    (r"\bSubmit\b", "Submit"),
]

# 中文短句里的限定词 -> 英文短句里必须出现的说法（建议级，可能误伤）。
SHORT_MARKERS = [
    (r"交付", r"\bdeliver|deliverable"),
    (r"失败", r"\bfail|go wrong|\bbreak\b|\bsink\b"),
    (r"重试|再试", r"\bretry|retries"),
    (r"保存|存下|存档", r"\bsave|unsav|store|stored|\bkeep"),
    (r"撤销", r"\bundo"),
    (r"上限", r"\blimit|ceiling|\bcap\b|budget"),
    (r"跳过", r"\bskip"),
    (r"自动", r"\bauto|itself|themselves|schedul|\bon every\b|\btool\b"),
    (r"核对|对照", r"\bcheck|compar|cross-check|reconcil|match|map|verify|go through|side by side|consisten|\brole|is for|\bcontrol gr"),
    (r"判据|验收标准|验收点", r"\bcriteri|acceptance|\bbar\b|\bscript"),
    (r"不放宽|不放松|不因结果放宽", r"\brelax|soften|loosen|never move|stay fixed"),
    (r"回滚", r"\broll ?back|rollback|revert"),
    (r"脱敏|去掉敏感", r"\bmask|anonym|redact|sensitive|de-identif"),
    (r"可复现|重跑|复现", r"\breproduc|rerun|re-?run|restart|repeat|recompute|again and again|every time|same answer"),
    (r"双栏", r"\bsplit"),
    (r"不可逆", r"\birrevers|not be undone|cannot be undone"),
]

# 英文短句里凭空多出的量化（中文没有的硬指标）。
SPURIOUS_NUM = [
    (r"\bfor years\b", "for years"),
    (r"\bmonths later\b", "months later"),
    (r"\bthree rounds\b", "three rounds"),
    (r"\bthree times\b", "three times"),
    (r"\btwo years\b", "two years"),
]


def zh_source():
    """{prompt_id: {title, short, content}}。"""
    out = {}
    pdir = os.path.join(ROOT, "src", "prompts")
    for fname in sorted(os.listdir(pdir)):
        if not fname.endswith(".md"):
            continue
        with open(os.path.join(pdir, fname), "r", encoding="utf-8") as fh:
            text = fh.read()
        for block in re.split(r"^## ", text, flags=re.M)[1:]:
            pid = ID_RE.search(block)
            if not pid:
                continue
            body = re.sub(r"<!--.*?-->", "", block.split("\n", 1)[1] if "\n" in block else "")
            sh = SHORT_RE.search(block)
            out[pid.group(1)] = {
                "title": block.split("\n", 1)[0].strip(),
                "short": sh.group(1).strip() if sh else "",
                "content": body.strip(),
            }
    return out


def en_source():
    """({prompt_id: entry}, {stem: category_meta}, {prompt_id: file})。"""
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


def zh_cat_desc():
    """{stem: 中文分类说明}。"""
    out = {}
    pdir = os.path.join(ROOT, "src", "prompts")
    for fname in sorted(os.listdir(pdir)):
        if not fname.endswith(".md"):
            continue
        with open(os.path.join(pdir, fname), "r", encoding="utf-8") as fh:
            text = fh.read()
        m = re.search(r"^desc: (.+)$", text, re.M)
        if m:
            out[fname[:-3]] = m.group(1).strip()
    return out


# ---------------- 硬伤 ----------------

def h_semicolon(problems, en, owner):
    for pid, item in en.items():
        c = item.get("content", "")
        if ";" in c:
            problems.append("%s %s 英文正文留了分号，拆成独立句：%r"
                            % (owner.get(pid, "?"), pid, c[:70]))


def h_bad_en(problems, en, owner):
    for pid, item in en.items():
        for k in ("short", "content"):
            v = item.get(k, "")
            for pat, why in BAD_EN_HARD:
                if re.search(pat, v, re.I):
                    problems.append("%s %s 英文%s %s：%r"
                                    % (owner.get(pid, "?"), pid, k, why, v[:70]))


def h_deliver_alt(problems, zh, en, owner):
    """中文短句写了「交付」，英文短句却用 Give me / Produce / hand over 交差。"""
    for pid, item in en.items():
        z = zh.get(pid)
        if not z or "交付" not in z["short"]:
            continue
        s = item.get("short", "")
        for pat, why in DELIVER_ALTERNATIVES:
            if re.search(pat, s):
                problems.append("%s %s 英文短句的交付句用了 %r，统一用 deliver：%r"
                                % (owner.get(pid, "?"), pid, why, s))


def h_extra_numbers(problems, zh, en, owner):
    """英文短句里有中文短句没有的量化。"""
    for pid, item in en.items():
        z = zh.get(pid)
        if not z:
            continue
        # 中文用「三成/一半/百分之几」这类汉字量词时，英文写成数字是等价的。
        if re.findall(r"\d", z["short"]) or re.search(r"[一两二三四五六七八九十]成|一半|百分之", z["short"]):
            continue
        s = item.get("short", "")
        nums = re.findall(r"\b\d+\b", s)
        spurious = [w for pat, w in SPURIOUS_NUM if re.search(pat, s, re.I)]
        if nums or spurious:
            problems.append("%s %s 英文短句多出中文没有的量化 %r：%r"
                            % (owner.get(pid, "?"), pid, nums or spurious, s))


def h_deliver_in_content(problems, zh, en, owner):
    """中文正文以「交付……」收尾，英文正文必须有 deliver。"""
    for pid, item in en.items():
        z = zh.get(pid)
        if not z or "交付" not in z["content"]:
            continue
        c = item.get("content", "")
        if not re.search(r"\bdeliver", c, re.I):
            problems.append("%s %s 中文正文以「交付」收尾，英文正文里找不到 deliver：%r"
                            % (owner.get(pid, "?"), pid, c[-70:]))


def h_category_refs(problems, cat_meta, zh_desc):
    """中文分类说明写「见「X」」，英文要说 see X，不能写成同位语或干脆丢掉。"""
    for stem, meta in cat_meta.items():
        refs = re.findall(r"见「([^」]+)」", zh_desc.get(stem, ""))
        if not refs:
            continue
        en_desc = meta.get("desc", "")
        if not re.search(r"\bsee\b", en_desc, re.I):
            problems.append("分类 %s 的中文说明有跨类引用 %s，英文说明里没有 see：%r"
                            % (stem, "、".join("「%s」" % r for r in refs), en_desc[:70]))


# ---------------- 建议 ----------------

def s_short_markers(problems, zh, en, owner):
    """中文短句有某个限定词，英文短句应当体现出对应的那个动作。"""
    for pid, z in zh.items():
        e = en.get(pid)
        if not e:
            continue
        s = e.get("short", "")
        for zh_pat, en_pat in SHORT_MARKERS:
            if re.search(zh_pat, z["short"]) and not re.search(en_pat, s, re.I):
                problems.append("%s %s 英文短句可能漏了中文短句的限定词 %r：%r"
                                % (owner.get(pid, "?"), pid, zh_pat, s))


def main():
    hard, suggest = [], []
    zh = zh_source()
    en, cat_meta, owner = en_source()
    zh_desc = zh_cat_desc()

    h_semicolon(hard, en, owner)
    h_bad_en(hard, en, owner)
    h_deliver_alt(hard, zh, en, owner)
    h_extra_numbers(hard, zh, en, owner)
    h_deliver_in_content(hard, zh, en, owner)
    h_category_refs(hard, cat_meta, zh_desc)

    s_short_markers(suggest, zh, en, owner)

    quiet = "--quiet" in sys.argv
    only_hard = "--hard" in sys.argv
    if not quiet:
        for p in hard:
            print("  [硬伤] " + p)
        if not only_hard:
            for p in suggest:
                print("  [建议] " + p)
    print("=== 硬伤 %d 处，建议 %d 处 ===" % (len(hard), len(suggest)))
    return 1 if hard else 0


if __name__ == "__main__":
    sys.exit(main())
