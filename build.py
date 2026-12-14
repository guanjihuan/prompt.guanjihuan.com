#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
build.py — 从 src/prompts/*.md 生成静态站点 dist/

数据源：src/prompts/ 下的 Markdown，每个文件一个分类。
条目格式：
    ## 标题
    <!-- id: 全局唯一且不再变更的稳定标识 -->
    <!-- t: 标签1,标签2 -->
    <!-- s: 简洁表达（可选，仅在确有详略差异时保留） -->
    正文（一个自然段）

用法：
    python build.py            # 构建
    python build.py --check    # 只做校验，不产出
    python build.py --serve    # 构建后本地预览
"""

import datetime
import json
import os
import re
import shutil
import sys

from console_utf8 import use_utf8_console as _use_utf8_console  # 供 tests/ 与 _tools/ 复用

ROOT = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(ROOT, "src")
PROMPT_DIR = os.path.join(SRC, "prompts")
ASSET_DIR = os.path.join(SRC, "assets")
I18N_DIR = os.path.join(SRC, "i18n", "en")
DIST = os.path.join(ROOT, "dist")

SITE_URL = "https://prompt.guanjihuan.com"

# 三档语言各一个地址：中文在根目录，中英对照与英文各在子目录里。
# 循环顺序与标签写法与站点另一处（harness.guanjihuan.com）一致。
LANG_TARGETS = (
    # 档位, 子目录, 规范地址后缀, 文档语言, og:locale
    ("zh", "", "/", "zh-Hans", "zh_CN"),
    ("both", "zh-en", "/zh-en/", "zh-Hans", "zh_CN"),
    ("en", "en", "/en/", "en", "en_US"),
)
# 语言钮写的是「点下去是哪一版」，用对方的语言写；窄屏换短称。
LANG_TOGGLE = {
    "zh": ("中文", "中文", "中文: Switch to Chinese", "zh-Hans"),
    "both": ("中文/EN", "中英", "中文/EN: 中英对照 · Bilingual", "zh-Hans"),
    "en": ("EN", "EN", "EN: Switch to English", "en"),
}
LANG_CYCLE = ("zh", "both", "en")
# 页面上写死的中文文案：英文档要换成界面字典里的对应译文（分享卡的抓取方不跑 JS）
META_ZH = (
    "GUAN 提示词库 · 按场景分类的常用提示词",
    "个人整理的提示词库：从工程实现到学术写作，反复验证过的提示词按场景分类，支持多关键词搜索、一键复制、收藏与自定义，无需登录。",
    "从工程实现到学术写作，反复验证过的提示词按场景分类，搜索即取、复制即用，无需登录。",
    "GUAN 提示词库 · 常用智能体提示词分类检索",
)


def next_lang(mode):
    return LANG_CYCLE[(LANG_CYCLE.index(mode) + 1) % len(LANG_CYCLE)]


def load_ui_dict():
    """界面字典（src/assets/i18n.js）里的中英对照，供构建期写 meta 用。"""
    path = os.path.join(ASSET_DIR, "i18n.js")
    try:
        with open(path, "r", encoding="utf-8") as f:
            body = f.read().split("window.PLIB_I18N", 1)[1]
    except (OSError, IndexError):
        return {}
    return {k: v for k, v in re.findall(r"'((?:[^'\\]|\\.)*)'\s*:\s*'((?:[^'\\]|\\.)*)'", body)}


def alternates_html(modes=None):
    """三档共用的 hreflang：告诉搜索引擎这份内容另有哪两种语言。

    modes 是这次实际产出的档位（没有英文译文时只有中文一档）。
    只列出真实存在的地址：hreflang 指向 404 的页面比不写更糟。
    """
    out = []
    have = set(modes) if modes else {"zh", "both", "en"}
    # 三档地址都要出现在 hreflang 里，而且三页列的是同一组：
    # 少了中英对照档，/zh-en/ 就只能从 sitemap 进，搜索引擎关联不上它；
    # 每页都列全（含自己那一档）才算互相印证。
    for code, url, mode in (("zh-CN", SITE_URL + "/", "zh"),
                            ("zh-Hans", SITE_URL + "/zh-en/", "both"),
                            ("en", SITE_URL + "/en/", "en")):
        if mode not in have:
            continue
        out.append('<link rel="alternate" hreflang="%s" href="%s" />' % (code, url))
    if "zh" in have:
        out.append('<link rel="alternate" hreflang="x-default" href="%s" />' % (SITE_URL + "/"))
    return "\n".join(out)


def page_data(data, mode):
    """按档位裁剪要内联的数据：页面只带自己显示的那种语言。

    中文页整块英文数据去掉；英文页每条只留 id、标签与英文译文，中文正文删掉
    （标签要留：工作指令块是按中文标签「指令块」认出来的）；对照页两版都要，全留。

    这样三个地址各自只传自己那份数据，而不是每页都带着两种语言的全部正文。
    """
    if mode == "both":
        return data
    out = {k: v for k, v in data.items() if k != "en" or mode == "en"}
    if mode == "en":
        cats = []
        for c in out.get("categories", []):
            cc = dict(c)
            cc["prompts"] = [dict(p) for p in c.get("prompts", [])]
            for p in cc["prompts"]:
                for field in ("title", "short", "content", "note"):
                    p.pop(field, None)
            cats.append(cc)
        out["categories"] = cats
    return out

FRONT_RE = re.compile(r"^---\s*$")
TITLE_RE = re.compile(r"^##\s+(.*\S)\s*$")
ID_RE = re.compile(r"^<!--\s*id:\s*([A-Za-z0-9][A-Za-z0-9_-]*)\s*-->\s*$", re.I)
TAG_RE = re.compile(r"^<!--\s*t:\s*(.*?)\s*-->\s*$", re.I)
SHORT_RE = re.compile(r"^<!--\s*s:\s*(.*?)\s*-->\s*$", re.I)
NOTE_RE = re.compile(r"^<!--\s*n:\s*(.*?)\s*-->\s*$", re.I)
# 稳定 id 的约定写法：p- 加 16 位十六进制哈希（见 docs/content.md）。
# 只用来提示，不用来拦构建——库里还留着早期编号。
ID_SHAPE_RE = re.compile(r"^p-[0-9a-f]{16}$")
# 早期编号（p001 之类）是历史事实，按约定保持原样，不算写错。
# 历史上只到 p310（三位），所以只认三位：写成 p0311 这样的四位新编号
# 会被当成「写法写错」提示出来，不会悄悄混进历史编号里。
ID_LEGACY_RE = re.compile(r"^p\d{1,3}$")
FENCE_RE = re.compile(r"^\s*(```|~~~)")

KNOWN_KEYS = {"id", "name", "icon", "desc", "order", "section"}

# 分区在侧栏的顺序。分类的 order 只决定全库分类的先后，分区位置在这里单独定；
# 没写进这个表的分区按分类首次出现的顺序接在后面。
SECTION_ORDER = [
    "通用方法",
    "软件工程",
    "界面与产品",
    "文档与表达",
    "学术研究",
    "办公事务",
    "智能体协作",
    "学习与职业",
]

# 侧栏固定图标（全部/收藏/自定义）与用户自建分类图标，分类图标不得占用
RESERVED_ICONS = {"✦", "★", "✚", "▪"}

# 形近字分组：同组内两个图标在小字号下容易被看成同一个，命中只提示不阻断
CONFUSABLE_GROUPS = [
    {"✦", "✧"},
    {"✱", "✳", "✻"},
    {"✎", "✍", "✒"},
    {"◎", "⊙", "◉", "⊚"},
    {"◐", "◑", "◒", "◓"},
    {"◨", "◧", "◩", "◪"},
    {"⬢", "⬦", "⬣"},
    {"▤", "▦", "▧", "▨", "▩"},
    {"≡", "☰"},
    {"⇄", "⇆", "⇅", "↔"},
    {"⟳", "↻", "↺", "⟲"},
    {"⌫", "⌦"},
    {"☼", "☀"},
    {"☑", "☒"},
    {"⧉", "⊠", "⊡"},
]


def use_utf8_console():
    """让中文输出在终端里正常显示（实现见 console_utf8.py）。"""
    return _use_utf8_console()


# --------------------------------------------------------------------------
# 解析
# --------------------------------------------------------------------------
def parse_frontmatter(lines, path, errors):
    meta = {}
    if not lines or not FRONT_RE.match(lines[0]):
        errors.append("%s: 缺少 frontmatter（--- 包裹的元信息）" % path)
        return meta, lines
    i = 1
    while i < len(lines) and not FRONT_RE.match(lines[i]):
        line = lines[i]
        if ":" in line:
            k, v = line.split(":", 1)
            k = k.strip()
            if k not in KNOWN_KEYS:
                errors.append("%s: 未知的前置字段 '%s'" % (path, k))
            meta[k] = v.strip().strip("\"'")
        elif line.strip():
            errors.append("%s: frontmatter 第 %d 行格式无法识别" % (path, i + 1))
        i += 1
    if i >= len(lines):
        errors.append("%s: frontmatter 未闭合" % path)
    return meta, lines[i + 1:]


def parse_category(path, errors):
    """解析一个分类文件。代码块内的 ## 不会被误判为新条目。"""
    with open(path, "r", encoding="utf-8") as f:
        raw = f.read().replace("\r\n", "\n")
    lines = raw.split("\n")
    rel = os.path.basename(path)

    meta, body = parse_frontmatter(lines, rel, errors)

    items = []
    cur = None
    in_fence = False
    fence_marker = None
    # 元信息区的状态：见到过元信息注释（header_seen）、
    # 元信息区已结束（header_done）。
    header_seen = False
    header_done = False

    for line in body:
        m = FENCE_RE.match(line)
        if m:
            marker = m.group(1)
            if not in_fence:
                in_fence, fence_marker = True, marker
            elif marker == fence_marker:
                in_fence, fence_marker = False, None
            if cur:
                cur["body"].append(line.rstrip())
            continue

        tm = None if in_fence else TITLE_RE.match(line)
        if tm:
            if cur:
                items.append(cur)
            cur = {"id": "", "title": tm.group(1), "tags": [], "short": "", "note": "", "body": []}
            header_seen = False
            header_done = False
            continue

        if cur is None:
            continue

        # 元信息只认「条目标题之后、正文开始之前」的那一段。
        # 正文里再出现 <!-- id/t/s/n: --> 形状的注释，那是提示词正文的一部分：
        # 改写条目的稳定 id 或标签会悄悄弄坏收藏与分享链接，把这些行从正文里
        # 删掉则等于吞掉用户的指令。代码块里的注释同样按正文处理。
        #
        # 元信息区的结束点：「元信息后面那一行空行」。正文之前都有一行空行，
        # 空行之后再来 <!-- id/t/s/n: --> 就是正文的一部分了。
        # 只看「正文里有没有非空行」是不够的：正文以空行开头时，
        # 后面那条注释会被当成元信息，把条目的稳定 id 与标签悄悄改掉
        # （收藏与分享链接会指到别的条目上去，构建还不报错）。
        in_header = not in_fence and not header_done
        if in_header:
            id_m = ID_RE.match(line)
            if id_m:
                cur["id"] = id_m.group(1)
                header_seen = True
                continue
            tag_m = TAG_RE.match(line)
            if tag_m:
                # 标签分隔符与前端导入一致：逗号、顿号、中文逗号都算，
                # 只按半角逗号切会把「拆解，问题」整个当成一个标签。
                cur["tags"] = [t.strip()
                               for t in re.split(r"[，,、]", tag_m.group(1)) if t.strip()]
                header_seen = True
                continue
            short_m = SHORT_RE.match(line)
            if short_m:
                cur["short"] = short_m.group(1).strip()
                header_seen = True
                continue
            note_m = NOTE_RE.match(line)
            if note_m:
                cur["note"] = note_m.group(1).strip()
                header_seen = True
                continue
            # 不是元信息注释：已经见过元信息、又碰上空行，元信息区到此结束。
            if header_seen and not line.strip():
                header_done = True

        cur["body"].append(line.rstrip())

    if in_fence:
        # 没闭合的代码块会把后面所有条目标题都吞进这一条正文，
        # 而 id/tags 注释仍会被后面那条覆盖——构建不报错，站点却少了一半内容。
        errors.append("%s: 代码块没有闭合（``` 或 ~~~ 缺少配对的结束行），"
                      "其后的条目会被并进上一条" % rel)

    if cur:
        items.append(cur)

    out = []
    for it in items:
        content = "\n".join(it["body"]).strip("\n")
        content = re.sub(r"\n{3,}", "\n\n", content)
        if not content:
            errors.append("%s: 条目「%s」正文为空" % (rel, it["title"]))
            continue
        if not it["tags"]:
            errors.append("%s: 条目「%s」缺少标签（<!-- t: ... -->）" % (rel, it["title"]))
        if it["short"] == content:
            it["short"] = ""
        if it["short"] and len(it["short"]) >= len(content):
            errors.append("%s: 条目「%s」的简洁表达不短于正文" % (rel, it["title"]))
        out.append({
            "id": it["id"],
            "title": it["title"],
            "tags": it["tags"],
            "short": it["short"],
            "note": it["note"],
            "content": content,
        })
    return meta, out


def collect(errors, warnings=None):
    files = sorted(f for f in os.listdir(PROMPT_DIR) if f.endswith(".md"))
    categories = []
    seen_cat = set()
    seen_titles = {}
    seen_icons = {}
    seen_prompt_ids = {}
    odd_ids = []
    legacy_ids = []

    for fn in files:
        path = os.path.join(PROMPT_DIR, fn)
        meta, items = parse_category(path, errors)
        if not items:
            errors.append("%s: 分类内没有任何条目" % fn)
            continue

        cat_id = meta.get("id")
        if not cat_id:
            errors.append("%s: 缺少 id" % fn)
            cat_id = re.sub(r"^\d+-|\.md$", "", fn)
        if cat_id in seen_cat:
            errors.append("%s: 分类 id 重复 '%s'" % (fn, cat_id))
        seen_cat.add(cat_id)

        if not meta.get("name"):
            errors.append("%s: 缺少 name" % fn)

        icon = meta.get("icon", "")
        if not icon:
            errors.append("%s: 缺少 icon" % fn)
        elif icon in seen_icons:
            errors.append("%s: 图标 '%s' 与 %s 重复" % (fn, icon, seen_icons[icon]))
        elif icon in RESERVED_ICONS:
            errors.append("%s: 图标 '%s' 与侧栏固定图标重复" % (fn, icon))
        else:
            seen_icons[icon] = fn

        section = meta.get("section")
        if not section:
            errors.append("%s: 缺少 section" % fn)
            section = "未分组"

        if not meta.get("desc"):
            errors.append("%s: 缺少 desc" % fn)

        order_raw = meta.get("order", "99")
        try:
            order = int(order_raw)
        except ValueError:
            errors.append("%s: order 不是整数 '%s'" % (fn, order_raw))
            order = 99

        prompts = []
        for it in items:
            item_id = it["id"]
            if not item_id:
                errors.append("%s: 条目「%s」缺少稳定 id（<!-- id: ... -->）" % (fn, it["title"]))
            elif item_id in seen_prompt_ids:
                errors.append("%s: 条目 id 与 %s 重复 —— '%s'"
                              % (fn, seen_prompt_ids[item_id], item_id))
            else:
                seen_prompt_ids[item_id] = fn
            # id 的写法约定是 p- 加 16 位哈希（见 docs/content.md）。
            # 写错一位不会立刻出事，却会让收藏与分享链接永久指错条目，
            # 所以只提示不拦。早期编号（p001 之类）是历史事实，按约定原样保留，
            # 与「写法写错了」分开统计：前者是旧账，后者才是要改的。
            if item_id and not ID_SHAPE_RE.match(item_id):
                if ID_LEGACY_RE.match(item_id):
                    legacy_ids.append((fn, it["title"], item_id))
                else:
                    odd_ids.append((fn, it["title"], item_id))
            key = it["title"].strip().lower()
            if key in seen_titles:
                errors.append("%s: 标题与 %s 重复 —— 「%s」"
                              % (fn, seen_titles[key], it["title"]))
            seen_titles[key] = fn
            # 缺简洁表达不拦构建，但要点名提醒：卡片会少一个版本，
            # 「简洁表达」缺失的条目历史上反复漏过，新增时顺手补上
            if not it["short"] and warnings is not None:
                warnings.append("%s: 条目「%s」没有简洁表达（s 字段），卡片只会有一个版本"
                                % (fn, it["title"]))
            prompts.append({
                "id": item_id,
                "title": it["title"],
                "tags": it["tags"],
                "short": it["short"],
                "note": it["note"],
                "content": it["content"],
            })

        categories.append({
            "id": cat_id,
            "name": meta.get("name", cat_id),
            "icon": icon,
            "desc": meta.get("desc", ""),
            "section": section,
            "order": order,
            "prompts": prompts,
        })

    categories.sort(key=lambda c: (c["order"], c["name"]))

    # 形近图标提示：字符不同但外观接近，侧栏里看上去像重复
    if warnings is not None:
        by_icon = {}
        for c in categories:
            by_icon.setdefault(c["icon"], []).append(c["name"])
        for group in CONFUSABLE_GROUPS:
            hits = [(ic, by_icon[ic]) for ic in sorted(group) if ic in by_icon]
            for i in range(len(hits)):
                for j in range(i + 1, len(hits)):
                    warnings.append("图标 '%s'（%s）与 '%s'（%s）外形相近，视觉上容易被当成重复"
                                    % (hits[i][0], "、".join(hits[i][1]),
                                       hits[j][0], "、".join(hits[j][1])))

    # 分区：按分类首次出现的顺序归并，再按 SECTION_ORDER 调整侧栏里的先后。
    # 分类的 order 只管全库分类的排序（0~63 号与分区顺序一致），
    # 分区在侧栏的位置单独在这里定，免得为了挪一个分区去重排几十个分类的编号。
    sections = []
    seen_sec = set()
    for c in categories:
        if c["section"] in seen_sec:
            continue
        seen_sec.add(c["section"])
        sections.append({
            "name": c["section"],
            "categories": [x["id"] for x in categories if x["section"] == c["section"]],
        })

    def section_rank(sec):
        name = sec["name"]
        return SECTION_ORDER.index(name) if name in SECTION_ORDER else len(SECTION_ORDER)

    sections.sort(key=section_rank)

    # id 写法不合约定的条目汇总成提醒，分两类：
    # 写法写错的（该改）只提示不拦；早期编号是历史事实，原样保留，只报个数。
    if odd_ids and warnings is not None:
        shown = "、".join(i for _, _, i in odd_ids[:5])
        warnings.append("有 %d 条目的稳定 id 写法不合约定（应为 p- 加 16 位十六进制，如 %s）；"
                        "改成合规写法后，收藏与分享链接才会指向同一条"
                        % (len(odd_ids), shown))
    if legacy_ids and warnings is not None:
        warnings.append("另有 %d 条目沿用早期编号（如 %s），按约定保持原样，不影响构建"
                        % (len(legacy_ids), legacy_ids[0][2]))

    return categories, sections


# --------------------------------------------------------------------------
# 英文译文与构建
# --------------------------------------------------------------------------
def load_english(categories, errors):
    """读取英文翻译并逐 id 对账；测试用的临时站点没有翻译目录时保持单语。"""
    root = os.path.join(SRC, "i18n")
    en_dir = os.path.join(root, "en")
    if not os.path.isdir(en_dir):
        return None

    out = {"sections": {}, "categories": {}, "prompts": {}}
    sections_path = os.path.join(root, "sections.json")
    try:
        with open(sections_path, "r", encoding="utf-8") as f:
            sections = json.load(f)
        if not isinstance(sections, dict) or not all(
                isinstance(k, str) and isinstance(v, str) and k and v.strip()
                for k, v in sections.items()):
            raise ValueError("每个分区都需要非空的中英文名称")
        out["sections"] = sections
    except (OSError, ValueError) as exc:
        errors.append("英文分区翻译无法读取：%s" % exc)
        sections = {}

    source_files = sorted(f for f in os.listdir(PROMPT_DIR) if f.endswith(".md"))
    expected_json = {os.path.splitext(f)[0] + ".json" for f in source_files}
    actual_json = {f for f in os.listdir(en_dir) if f.endswith(".json")}
    for name in sorted(expected_json - actual_json):
        errors.append("英文翻译缺少文件：src/i18n/en/%s" % name)
    for name in sorted(actual_json - expected_json):
        errors.append("英文翻译存在无对应分类的文件：src/i18n/en/%s" % name)

    category_by_id = {c["id"]: c for c in categories}
    seen_prompt_ids = set()
    for filename in source_files:
        json_name = os.path.splitext(filename)[0] + ".json"
        if json_name not in actual_json:
            continue
        path = os.path.join(en_dir, json_name)
        try:
            with open(path, "r", encoding="utf-8") as f:
                translated = json.load(f)
            if not isinstance(translated, dict):
                raise ValueError("顶层必须是对象")
        except (OSError, ValueError) as exc:
            errors.append("%s: 英文翻译无法读取（%s）" % (json_name, exc))
            continue

        parse_errors = []
        meta, items = parse_category(os.path.join(PROMPT_DIR, filename), parse_errors)
        cat_id = meta.get("id", "")
        category = translated.get("category")
        if (not isinstance(category, dict) or
                not isinstance(category.get("name"), str) or not category.get("name", "").strip() or
                not isinstance(category.get("desc"), str) or not category.get("desc", "").strip()):
            errors.append("%s: category 需要非空的 name 与 desc" % json_name)
        elif cat_id in category_by_id:
            out["categories"][cat_id] = {"name": category["name"], "desc": category["desc"]}

        prompts = translated.get("prompts")
        if not isinstance(prompts, dict):
            errors.append("%s: prompts 必须是按条目 id 索引的对象" % json_name)
            continue
        expected = {item["id"]: item for item in items}
        for item_id in sorted(set(expected) - set(prompts)):
            errors.append("%s: 条目 %s 缺英文翻译" % (json_name, item_id))
        for item_id in sorted(set(prompts) - set(expected)):
            errors.append("%s: 英文翻译含未知条目 id %s" % (json_name, item_id))
        for item_id, source in expected.items():
            tr = prompts.get(item_id)
            if not isinstance(tr, dict):
                if item_id in prompts:
                    errors.append("%s: 条目 %s 的英文翻译必须是对象" % (json_name, item_id))
                continue
            if set(tr) - {"note"} != {"title", "tags", "short", "content"}:
                errors.append("%s: 条目 %s 的字段必须为 title/tags/short/content"
                              "（note 可有可无）" % (json_name, item_id))
                continue
            valid = all(isinstance(tr.get(k), str) for k in ("title", "short", "content"))
            valid = valid and isinstance(tr.get("tags"), list) and all(
                isinstance(tag, str) and tag.strip() for tag in tr.get("tags", []))
            if not valid or not tr["title"].strip() or not tr["content"].strip():
                errors.append("%s: 条目 %s 的英文标题、正文或标签格式不正确" % (json_name, item_id))
                continue
            if len(tr["tags"]) != len(source["tags"]):
                errors.append("%s: 条目 %s 的英文标签数量与中文不一致" % (json_name, item_id))
            if bool(source["short"]) != bool(tr["short"].strip()):
                errors.append("%s: 条目 %s 的简洁表达有无与中文不一致" % (json_name, item_id))
            # 英文卡片的「简洁表达」也要真的是简版：只比中文那侧的「有无」，
            # 英文里写一段比正文还长的“简版”，按钮点开反而更长。
            if tr["short"].strip() and len(tr["short"].strip()) >= len(tr["content"].strip()):
                errors.append("%s: 条目 %s 的英文简洁表达不短于英文正文"
                              % (json_name, item_id))
            if item_id in seen_prompt_ids:
                errors.append("%s: 英文条目 id 重复 %s" % (json_name, item_id))
            seen_prompt_ids.add(item_id)
            out["prompts"][item_id] = tr

    for c in categories:
        if c["id"] not in out["categories"]:
            errors.append("分类 %s 缺英文名称或说明" % c["id"])
        if c["section"] not in out["sections"]:
            errors.append("分区「%s」缺英文名称" % c["section"])
    return out


def build(write=True):
    errors = []
    warnings = []
    categories, sections = collect(errors, warnings)
    english = load_english(categories, errors)

    # 在清空旧产物前完成所有可预检项目，失败时保留上一份可用构建。
    template_path = os.path.join(SRC, "index.html")
    try:
        with open(template_path, "r", encoding="utf-8") as f:
            html = f.read()
        if "/*__PROMPT_DATA__*/" not in html:
            errors.append("模板中找不到数据占位符 /*__PROMPT_DATA__*/")
    except OSError as exc:
        errors.append("无法读取页面模板：%s" % exc)
        html = ""

    # 这几项缺了都会让产物半残，同样必须在清空 dist/ 之前查出来：
    # 资源目录缺了产物没有样式与脚本；404 页面缺了静态托管下任意路径都没有落点。
    if not os.path.isdir(ASSET_DIR):
        errors.append("资源目录不存在：%s" % ASSET_DIR)
    elif not os.listdir(ASSET_DIR):
        errors.append("资源目录是空的：%s" % ASSET_DIR)
    if not os.path.exists(os.path.join(SRC, "404.html")):
        errors.append("缺少 404 页面模板：src/404.html")

    # 提醒先于失败一起打印：构建失败时只看到错误，
    # 「少了简洁表达」这类需要顺手补上的提示就被整条吞掉了。
    for w in warnings:
        print("  ! %s" % w)

    if errors:
        print("[check] 发现 %d 个问题：" % len(errors))
        for e in errors:
            print("  - " + e)
        return 1

    print("[check] 数据校验通过")
    if not write:
        return 0

    if os.path.isdir(DIST):
        # 产物目录会被整个删掉再重建，所以先确认它确实是产物目录：
        # `python build.py --out .` 要是照删，整个仓库（含 src/ 与 .git）就没了。
        danger = [name for name in ("src", ".git", "tests", "build.py", "prompts")
                   if os.path.exists(os.path.join(DIST, name))]
        dist_abs = os.path.abspath(DIST)
        root_abs = os.path.abspath(ROOT)
        if dist_abs != root_abs and root_abs.startswith(dist_abs + os.sep):
            danger.append("整个仓库")
        if danger:
            print("[build] 拒绝清空 %s：里面看着是源码目录（有 %s），不是产物目录。"
                  % (DIST, "、".join(danger)))
            print("[build] --out 请指向一个专门放产物的空目录。")
            return 1
        # 目录可能被预览服务器占用，退化为「清空内容」而不是删除目录本身。
        shutil.rmtree(DIST, ignore_errors=True)
        if os.path.isdir(DIST):
            for name in os.listdir(DIST):
                path = os.path.join(DIST, name)
                if os.path.isdir(path):
                    shutil.rmtree(path, ignore_errors=True)
                else:
                    try:
                        os.remove(path)
                    except OSError:
                        pass
        # 清不掉的旧文件必须说出来：src/assets 里删掉的文件会跟着留在
        # 产物里，而 dist/ 是入库的，残留会被当成正常产物提交上去。
        leftovers = []
        for dp, _, fs in os.walk(DIST):
            for f in fs:
                leftovers.append(os.path.relpath(os.path.join(dp, f), DIST))
        if leftovers:
            print("[build] 警告：dist/ 中有 %d 个文件清理不掉（可能正被预览服务器占用），"
                  "它们会随产物一起发布：" % len(leftovers))
            for name in sorted(leftovers)[:20]:
                print("  ! %s" % name)
    os.makedirs(DIST, exist_ok=True)

    total = sum(len(c["prompts"]) for c in categories)
    data = {
        "site": {
            "title": "GUAN 提示词库",
            "subtitle": "常用智能体提示词 · 分类检索 · 一键复制",
            "updated": datetime.date.today().isoformat(),
        },
        "sections": sections,
        "categories": categories,
    }
    if english is not None:
        data["en"] = english

    # 资源：复制并计算内容哈希，避免线上命中旧缓存
    import hashlib
    dist_assets = os.path.join(DIST, "assets")
    os.makedirs(dist_assets, exist_ok=True)
    versions = {}
    for name in sorted(os.listdir(ASSET_DIR)):
        with open(os.path.join(ASSET_DIR, name), "rb") as fh:
            blob = fh.read()
        versions[name] = hashlib.sha1(blob).hexdigest()[:8]
        with open(os.path.join(dist_assets, name), "wb") as fh:
            fh.write(blob)

    # 分享预览图：用库里的真实数字重画一遍（缺 Pillow 时沿用 src/assets 里的静态图）
    og_path = os.path.join(dist_assets, "og.png")
    en_og_ver = ""
    if os.path.exists(og_path):
        try:
            from _tools import make_assets
            if not make_assets.HAVE_PILLOW:
                raise RuntimeError("未安装 Pillow")
            # make_og 自己先写临时文件再替换：中途出错时磁盘上的旧图原样保留，
            # 不会出现「提示说沿用静态版、实际留下半张图」的情况。
            make_assets.make_og(og_path, total=total, cats=len(categories),
                                sections=len(sections))
            with open(og_path, "rb") as fh:
                versions["og.png"] = hashlib.sha1(fh.read()).hexdigest()[:8]
            # 英文档有独立地址，分享卡片也要另出一张英文版预览图
            en_og = os.path.join(DIST, "en", "og.png")
            os.makedirs(os.path.dirname(en_og), exist_ok=True)
            make_assets.make_og(en_og, total=total, cats=len(categories),
                                sections=len(sections), lang="en")
            with open(en_og, "rb") as fh:
                en_og_ver = hashlib.sha1(fh.read()).hexdigest()[:8]
        except Exception as exc:  # Pillow 缺失或绘图出错都不该让构建失败
            print("[build] 预览图沿用静态版本（%s）" % exc)
            # 沿用的那张图上印着当初的条数，与现在的库对不上就说明分享卡片
            # 上的数字是错的：读图片里记的统计，比对不上就明说，别悄悄发出去。
            try:
                from _tools import make_assets
                meta = make_assets.read_og_counts(og_path)
            except Exception:
                meta = None
            if meta and (meta.get("total") != str(total) or
                         meta.get("cats") != str(len(categories)) or
                         meta.get("sections") != str(len(sections))):
                print("[build] 警告：沿用的预览图是旧的（图上 %s 条 / %s 类 / %s 分区，"
                      "现在是 %d 条 / %d 类 / %d 分区）；装上 Pillow 后重新构建即可："
                      "pip install pillow"
                      % (meta.get("total"), meta.get("cats"), meta.get("sections"),
                         total, len(categories), len(sections)))
            elif not meta:
                print("[build] 警告：预览图里没有记统计数字，无法确认它是不是当前的")

    # 模板注入：payload 用紧凑格式（dist 是产物，不需要可读性），比缩进版小约 15%。
    # payload 落在 <script type="application/json"> 里，HTML 解析器只认 </script> 收尾，
    # 但见到 `<!--` 会进入 script-data-double-escaped 状态，之后真正的 </script>
    # 就不再闭合脚本块——页面从数据处开始全部变成脚本文本。
    # 因此把 < > & 一律转成 JSON 的 < 形式：
    # 对 JSON.parse 来说完全等价，对 HTML 解析器来说没有任何可触发状态的字符。
    # 三档语言各出一份 HTML：地址、初始档位与 meta 各不相同，
    # 内联的数据也各带各的（每个页面只带自己显示的那种语言）。
    # 资源路径用相对写法并按所在目录上浮一级（子目录里的 ../assets/…），
    # 这样线上是 /assets/…，双击 dist/index.html 离线打开也能用。
    ui = load_ui_dict()
    # 没有英文译文就不出英文档与对照档：出了也是两张空页面
    # （正文被裁掉、译文没有），每一张卡片都是空的，看着像站点坏了。
    targets = LANG_TARGETS
    if english is None:
        targets = tuple(t for t in LANG_TARGETS if t[0] == "zh")
        print("[build] 没有英文译文（src/i18n/en/ 不存在），只出中文档")
    alternates = alternates_html({t[0] for t in targets})
    for mode, subdir, url_suffix, html_lang, og_locale in targets:
        # payload 用紧凑格式（dist 是产物，不需要可读性），比缩进版小约 15%。
        # payload 落在 <script type="application/json"> 里，HTML 解析器只认 </script> 收尾，
        # 但见到 `<!--` 会进入 script-data-double-escaped 状态，之后真正的 </script>
        # 就不再闭合脚本块——页面从数据处开始全部变成脚本文本。
        # 因此把 < > & 一律转成 JSON 的 < 形式：
        # 对 JSON.parse 来说完全等价，对 HTML 解析器来说没有任何可触发状态的字符。
        payload = json.dumps(page_data(data, mode), ensure_ascii=False,
                             separators=(",", ":"))
        payload = payload.replace("<", "\\u003c").replace(">", "\\u003e").replace("&", "\\u0026")
        # 先改模板，最后再把数据塞进去：下面的替换都是整页字符串替换，
        # 要是数据先插进来，提示词正文里出现的占位符（如 __ALTERNATES__）
        # 会被一起替换掉——塞进去的是 HTML，JSON 当场解析失败，整页一条都出不来。
        # 正文里出现 assets/… 也会被当成资源引用改写，三档语言就地对不上了。
        page = html
        for name, ver in versions.items():
            page = page.replace('assets/%s"' % name, 'assets/%s?v=%s"' % (name, ver))

        canonical = SITE_URL + url_suffix
        next_mode = next_lang(mode)
        label, short, title, toggle_lang = LANG_TOGGLE[next_mode]
        # 语言钮指向下一档的地址：按当前页所在目录算（中文页在根目录，
        # 另两档在子目录里，回到中文档要上浮一级）。
        target_dir = {"zh": "", "both": "zh-en/", "en": "en/"}[next_mode]
        toggle_href = ("../" if subdir else "") + target_dir
        page = page.replace("__MODE__", mode)
        page = page.replace("__HTML_LANG__", html_lang)
        page = page.replace("__CANONICAL__", canonical)
        page = page.replace("__OG_LOCALE__", og_locale)
        # 分享图：英文档用英文版，中文档与对照档共用中文版。
        # 带内容哈希版本号，避免换图后旧图被缓存住。
        # 英文版没画出来时（缺 Pillow 或画图出错）退回中文版那张，
        # 别让分享卡指向一个线上不存在的地址。
        if mode == "en" and en_og_ver:
            og_url = SITE_URL + "/en/og.png?v=" + en_og_ver
        else:
            og_url = SITE_URL + "/assets/og.png"
            if versions.get("og.png"):
                og_url += "?v=" + versions["og.png"]
            if mode == "en":
                print("[build] 警告：英文版预览图没生成，英文档的分享图先共用中文版")
        page = page.replace("__OG_IMAGE__", og_url)
        page = page.replace("__ALTERNATES__", alternates)
        page = page.replace("__TOGGLE_HREF__", toggle_href)
        page = page.replace("__TOGGLE_LABEL__", label)
        page = page.replace("__TOGGLE_SHORT__", short)
        page = page.replace("__TOGGLE_TITLE__", title)
        page = page.replace("__TOGGLE_LANG__", toggle_lang)
        # 英文档的标题与描述换成英文：分享卡的抓取方不执行 JS，
        # 页面上写死的中文标题会被原样抓走。译文从界面字典取，不另抄一份。
        if mode == "en":
            for zh_text in META_ZH:
                en_text = ui.get(zh_text)
                if en_text:
                    page = page.replace(zh_text, en_text)
            page = page.replace(
                '<meta name="keywords" content="提示词,prompt,AI,智能体,Claude,分类,复制">',
                '<meta name="keywords" content="prompt,prompt library,AI,agents,Claude,categories,copy">')
        elif mode == "both":
            # 对照档的标题中英并排（描述留中文），与站点另一处一致
            title_zh = META_ZH[0]
            title_en = ui.get(title_zh)
            if title_en:
                page = page.replace(title_zh, title_zh + " " + title_en)
        if subdir:
            # 子目录里的页面要上浮一级找资源；只改属性值里的相对路径，
            # 绝对地址（og:image 指向线上域名）不受影响。
            page = re.sub(r'(["\'])assets/', r'\1../assets/', page)

        # 数据最后塞进去：上面所有替换都只该作用在模板上。
        page = page.replace("/*__PROMPT_DATA__*/", payload)

        out_path = os.path.join(DIST, subdir, "index.html") if subdir else os.path.join(DIST, "index.html")
        os.makedirs(os.path.dirname(out_path), exist_ok=True)
        # 产物一律写 LF：Windows 默认会写成 CRLF，那样本机 build 出来的 dist
        # 与 Linux CI 重建的产物行尾符不同，CI 的产物同步检查会一直误报。
        with open(out_path, "w", encoding="utf-8", newline="\n") as f:
            f.write(page)

    # 404 页面：静态托管下任意路径都有落到的地方。
    # 资源用绝对路径：404 可能是在 /en/ 之类的子路径下触发的，
    # 相对路径会解析成 /en/assets/… 而 404。
    not_found = os.path.join(SRC, "404.html")
    if os.path.exists(not_found):
        with open(not_found, "r", encoding="utf-8") as f:
            nf = f.read()
        for name, ver in versions.items():
            nf = nf.replace('"/assets/%s"' % name, '"/assets/%s?v=%s"' % (name, ver))
        with open(os.path.join(DIST, "404.html"), "w", encoding="utf-8", newline="\n") as f:
            f.write(nf)

    # robots / sitemap
    with open(os.path.join(DIST, "robots.txt"), "w", encoding="utf-8", newline="\n") as f:
        f.write("User-agent: *\nAllow: /\n\nSitemap: %s/sitemap.xml\n" % SITE_URL)

    today = datetime.date.today().isoformat()
    with open(os.path.join(DIST, "sitemap.xml"), "w", encoding="utf-8", newline="\n") as f:
        f.write('<?xml version="1.0" encoding="UTF-8"?>\n')
        f.write('<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n')
        # 三档语言各一个地址：英文版与对照版是独立页面，各自写进 sitemap。
        for mode, _subdir, url_suffix, _html_lang, _og_locale in targets:
            priority = {"zh": "1.0", "en": "0.9", "both": "0.5"}[mode]
            f.write("  <url>\n    <loc>%s%s</loc>\n    <lastmod>%s</lastmod>\n"
                    "    <changefreq>weekly</changefreq>\n    <priority>%s</priority>\n  </url>\n"
                    % (SITE_URL, url_suffix, today, priority))
        f.write("</urlset>\n")

    size = sum(os.path.getsize(os.path.join(dp, f))
               for dp, _, fs in os.walk(DIST) for f in fs)
    print("[build] %d 个分区，%d 个分类，%d 条提示词 -> %s（%.1f KB）"
          % (len(sections), len(categories), total, DIST, size / 1024.0))
    return 0


def serve():
    import http.server
    import socket

    class Handler(http.server.SimpleHTTPRequestHandler):
        """未知路径回站点自带的 404 页面。

        线上由 nginx 把 404 落到 /404.html；预览服务器用默认处理器的话
        返回的是 Python 的英文报错页，与线上不一致，预览看不出真实效果。
        """

        def send_error(self, code, message=None, explain=None):
            if code == 404:
                page = os.path.join(DIST, "404.html")
                if os.path.exists(page):
                    with open(page, "rb") as f:
                        body = f.read()
                    self.send_response(404)
                    self.send_header("Content-Type", "text/html; charset=utf-8")
                    self.send_header("Content-Length", str(len(body)))
                    self.end_headers()
                    self.wfile.write(body)
                    return
            super().send_error(code, message, explain)

    port = 8777
    # 端口已经被别的预览服务器占着就别再起一个：Windows 上开了
    # allow_reuse_address 的话两个服务器会同时监听，访问时随机落到哪一个，
    # 表现为「改了 dist 有时刷新还是旧页面」。先探一下再决定。
    probe = socket.socket()
    probe.settimeout(0.5)
    try:
        probe.connect(("127.0.0.1", port))
    except OSError:
        pass
    else:
        probe.close()
        print("[serve] 端口 %d 已被占用（可能还有一个预览服务器在跑）。"
              "先停掉它，或换个端口再试。" % port)
        return 1
    finally:
        try:
            probe.close()
        except OSError:
            pass

    os.chdir(DIST)

    # 用多线程的服务器：页面一次要取样式、脚本、图标等好几个资源，
    # 单线程服务器一次只处理一个连接，浏览器并行开的那几个会被直接拒掉，
    # 表现为预览页面样式全丢。
    class Server(http.server.ThreadingHTTPServer):
        allow_reuse_address = True
        daemon_threads = True

    with Server(("127.0.0.1", port), Handler) as httpd:
        print("[serve] http://127.0.0.1:%d  (Ctrl+C 结束)" % port)
        try:
            httpd.serve_forever()
        except KeyboardInterrupt:
            print("\n[serve] 已停止")
    return 0


if __name__ == "__main__":
    use_utf8_console()
    args = sys.argv[1:]
    if "--out" in args:
        i = args.index("--out")
        # --out 后面必须是个目录名：写成 `--out --check` 时不能把下一个开关
        # 当成目录，否则会往一个叫「--check」的目录里产物。
        if i + 1 >= len(args) or args[i + 1].startswith("--"):
            print("[build] --out 需要一个目录参数")
            sys.exit(2)
        DIST = os.path.abspath(args[i + 1])
    if "--check" in args:
        sys.exit(build(write=False))
    rc = build(write=True)
    if "--serve" in args:
        if rc == 0:
            serve()
        else:
            # 构建没过就别起预览：否则打开的是上一份产物，
            # 看着「改了没生效」，其实是被校验挡在了前面。
            print("[serve] 构建未通过，跳过本地预览")
    sys.exit(rc)
