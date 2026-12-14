# -*- coding: utf-8 -*-
"""把英文译文里的判据口径统一成 acceptance criteria。

「判据 / 验收标准」在英文里两种写法并存（acceptance criteria 与裸 criteria），
读者看到的是两个词，指的却是同一件事；标签筛选又是精确匹配，两种写法会让
同一个中文标签分成两栏。这里按中文原文逐条判定，把该统一的统一掉：

  中文「判据 / 验收标准」        -> acceptance criteria
  中文「判定标准」（制度里判定合不合规那条） -> decision criteria
  中文「纳入标准 / 排除标准」（筛文献）      -> 不动（inclusion/exclusion criteria）

只改判据这个词，别的措辞不动；改的是文件里的原字符串，
不重新序列化 JSON（各文件的缩进风格不一样，重新写会把 diff 撑爆）。
行尾原样保留（有的文件是 CRLF，有的是 LF）。

用法：
    python _tools/i18n_criteria.py            # 改
    python _tools/i18n_criteria.py --check    # 只报差异
"""

import glob
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ID_RE = re.compile(r"<!-- id: ([A-Za-z0-9][A-Za-z0-9_-]*) -->")
TAG_RE = re.compile(r"<!-- t: (.*?) -->")
SHORT_RE = re.compile(r"<!-- s: (.*?) -->")

# 一个中文词对应两个英文说法时，哪些前缀已经在、不要再动
KEEP_PREFIX = ("acceptance", "Acceptance", "inclusion", "Inclusion",
               "exclusion", "Exclusion", "decision", "Decision")
BARE = re.compile(r"(\b(?:%s) )?\b(criteria|Criteria)\b" % "|".join(KEEP_PREFIX))

ID_LINE = re.compile(r'^    "([^"]+)": \{(\r?)$')
FIELD_LINE = re.compile(r'^(      "(?:title|short|content)": ")(.*)("(?:,)?)(\r?)$')
TAGS_INLINE = re.compile(r'^(      "tags": \[)(.*)(\](?:,)?)(\r?)$')
TAGS_OPEN = re.compile(r'^(      "tags": \[)(\r?)$')
TAGS_ITEM = re.compile(r'^(        ")(.*)("(?:,)?)(\r?)$')
TAGS_CLOSE = re.compile(r'^(      \])(?:,)?(\r?)$')


def chinese_by_id():
    """条目 id -> {title, content, short, tags}（中文原文）"""
    out = {}
    for path in sorted(glob.glob(os.path.join(ROOT, "src", "prompts", "*.md"))):
        text = open(path, encoding="utf-8").read()
        for block in re.split(r"^## ", text, flags=re.M)[1:]:
            pid = ID_RE.search(block)
            if not pid:
                continue
            body = "\n".join(l for l in block.split("\n")[1:]
                             if not l.startswith("<!--") and not l.startswith("###"))
            short = SHORT_RE.search(block)
            tag = TAG_RE.search(block)
            out[pid.group(1)] = {
                "title": block.split("\n")[0].strip(),
                "content": body.strip(),
                "short": short.group(1) if short else "",
                "tags": [t.strip() for t in tag.group(1).split(",")] if tag else [],
            }
    return out


def policy_for(chinese):
    """按中文原文判定这条里的裸 criteria 该换成哪个词。

    返回的是「词」的替换文本（不是整句）：
      「判据 / 验收标准」→ acceptance criteria（定下来好验收的那把尺子）
      「判定标准」        → decision criteria（制度里判定合不合规的那条）
      「核对口径 / 检查口径」→ rules（照着什么去核；原句多半是 the criteria for the check）
    一条里可能同时有两种，混着的时候不能整条归到一种上，
    前缀已经在的（acceptance criteria / decision criteria）原样保留。
    """
    if not chinese:
        return None
    if "纳入标准" in chinese or "排除标准" in chinese:
        return None                      # 筛文献的纳入/排除标准，不是判据
    has_criteria = ("判据" in chinese) or ("验收标准" in chinese)
    has_decision = "判定标准" in chinese
    has_rules = ("核对口径" in chinese) or ("检查口径" in chinese)
    if has_decision and not has_criteria:
        return "decision criteria"       # 整条讲的都是判定标准
    if has_criteria and not has_decision:
        if has_rules:
            # 同时有「核对口径」和「判据」：裸的那个是核对用的口径，
            # 换成 rules（the criteria for the check → the rules for the check）。
            return "rules"
        return "acceptance criteria"
    if has_criteria and has_decision:
        return "acceptance criteria"     # 两种并存：裸的按「判据」算，前缀已有的不动
    return None


def rewrite(value, policy, titlecase=False):
    if not policy or "criteria" not in value.lower():
        return value
    if policy == "decision criteria":
        # 制度里判定合不合规的那条标准原来被写成了 acceptance criteria，
        # 它跟验收不是一回事：先把已写成 acceptance 的换掉，再处理裸的。
        # 只在整条都讲判定标准时才这么做（policy_for 已把混着的分开）。
        value = value.replace("Acceptance Criteria", "Decision Criteria")
        value = value.replace("acceptance criteria", "decision criteria")
    # 标题与标签是 Title Case，正文与简洁表达是句首小写：
    # 同一个词在两种位置各用各的写法，别一处一种。
    replacement = policy.title() if titlecase else policy
    def sub(m):
        if m.group(1):
            return m.group(0)          # 前缀已经在（inclusion criteria 等），不动
        return replacement
    return BARE.sub(sub, value)


def main():
    check_only = "--check" in sys.argv
    zh = chinese_by_id()
    changed_files = 0
    total = 0
    for path in sorted(glob.glob(os.path.join(ROOT, "src", "i18n", "en", "*.json"))):
        raw = open(path, encoding="utf-8", newline="").read()
        data = json.loads(raw)
        prompts = data.get("prompts") or {}
        pol = {}
        for pid, item in prompts.items():
            z = zh.get(pid) or {}
            for field in ("title", "content", "short"):
                pol[(pid, field)] = policy_for(z.get(field, ""))
            ztags = z.get("tags") or []
            for i, tag in enumerate(item.get("tags") or []):
                if "criteria" not in (tag or "").lower():
                    continue
                zt = ztags[i] if i < len(ztags) else ""
                pol[(pid, "tag%d" % i)] = policy_for(zt)

        out = []
        cur_id = None
        in_tags = False
        tag_index = 0
        for line in raw.split("\n"):
            m = ID_LINE.match(line)
            if m:
                cur_id, in_tags, tag_index = m.group(1), False, 0
                out.append(line)
                continue
            if in_tags:
                m = TAGS_ITEM.match(line)
                if m:
                    p = pol.get((cur_id, "tag%d" % tag_index))
                    new = rewrite(m.group(2), p, True) if p else m.group(2)
                    if new != m.group(2):
                        total += 1
                    out.append(m.group(1) + new + m.group(3) + m.group(4))
                    tag_index += 1
                    continue
                m = TAGS_CLOSE.match(line)
                if m:
                    in_tags = False
                    out.append(line)
                    continue
                out.append(line)
                continue
            m = TAGS_OPEN.match(line)
            if m:
                in_tags, tag_index = True, 0
                out.append(line)
                continue
            m = TAGS_INLINE.match(line)
            if m and cur_id:
                tags = json.loads("[" + m.group(2) + "]")
                newtags = []
                for i, tag in enumerate(tags):
                    p = pol.get((cur_id, "tag%d" % i))
                    new = rewrite(tag, p, True) if p else tag
                    if new != tag:
                        total += 1
                    newtags.append(new)
                if newtags != tags:
                    out.append(m.group(1) + ", ".join(
                        json.dumps(t, ensure_ascii=False) for t in newtags) + m.group(3) + m.group(4))
                    continue
                out.append(line)
                continue
            m = FIELD_LINE.match(line)
            if m and cur_id:
                key = re.search(r'"(title|short|content)"', m.group(0)).group(1)
                p = pol.get((cur_id, key))
                new = rewrite(m.group(2), p, key == "title") if p else m.group(2)
                if new != m.group(2):
                    total += 1
                out.append(m.group(1) + new + m.group(3) + m.group(4))
                continue
            out.append(line)
        newraw = "\n".join(out)
        if newraw != raw:
            changed_files += 1
            if check_only:
                print("[crit] %s 有改动" % os.path.basename(path))
            else:
                with open(path, "w", encoding="utf-8", newline="") as fh:
                    fh.write(newraw)
    print("[crit] 改动 %d 处，涉及 %d 个文件%s" % (total, changed_files, "（--check）" if check_only else ""))
    return 1 if (check_only and total) else 0


if __name__ == "__main__":
    sys.exit(main())
