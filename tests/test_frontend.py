# -*- coding: utf-8 -*-
"""前端行为回归测试。

app.js 是一个整体 IIFE，函数没有导出，测试拿不到。
所以分两种测法：

1) 纯函数的 Markdown 解析：从 app.js 里按缩进把函数原样抽出来，
   拼成一段脚本交给 node 跑真实的实现（不重写一遍逻辑，免得测的是副本）。
2) 其余改动只能看源码：断言关键的那几行还在/不在。

只读，不改仓库里的任何文件。
"""

import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
APP_JS = ROOT / "src" / "assets" / "app.js"
STYLE_CSS = ROOT / "src" / "assets" / "style.css"
INDEX_HTML = ROOT / "src" / "index.html"
FOUR_04_JS = ROOT / "src" / "assets" / "404.js"

HAVE_NODE = shutil.which("node") is not None


def extract_js(name):
    """从 app.js 里取出某个顶层函数的源码。

    app.js 里所有顶层函数都缩进两格，函数体结束的标记是行首恰好
    "  }" 那一行；嵌套的函数缩进更深，不会撞上。
    """
    src = APP_JS.read_text(encoding="utf-8")
    start = src.index("\n  function %s(" % name)
    end = src.index("\n  }\n", start)
    return src[start:end + 5]


def extract_var(name):
    """取出 app.js 里某个顶层 var 声明（一行的那种）。"""
    src = APP_JS.read_text(encoding="utf-8")
    m = re.search(r"^  var %s = .*?;$" % re.escape(name), src, re.M)
    if not m:
        raise AssertionError("app.js 里找不到 var %s" % name)
    return m.group(0)


def run_node(script):
    """把一段 JS 交给 node 跑，返回 stdout 的 JSON。"""
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / "harness.js"
        path.write_text(script, encoding="utf-8")
        proc = subprocess.run(
            [shutil.which("node"), str(path)],
            capture_output=True, text=True, encoding="utf-8", timeout=60,
        )
    if proc.returncode != 0:
        raise AssertionError("node 脚本失败：\n%s\n%s" % (proc.stdout, proc.stderr))
    return json.loads(proc.stdout)


class MarkdownParserTests(unittest.TestCase):
    """Markdown 导入解析器的行为（跑的是 app.js 里的真实现）。"""

    @classmethod
    def setUpClass(cls):
        if not HAVE_NODE:
            raise unittest.SkipTest("没有 node，跳过 Markdown 解析测试")
        cls.harness = "\n".join([
            extract_var("META_LINE_RE"),
            extract_js("metadataBlockCloses"),
            extract_js("mdEscapeBody"),
            extract_js("mdUnescapeBody"),
            extract_js("isShortTrailer"),
            extract_js("parseMarkdownPrompts"),
            "const cases = " + json.dumps(cls.cases(), ensure_ascii=False) + ";",
            "const out = cases.map((c) => {",
            "  const entries = parseMarkdownPrompts(c.md);",
            "  return { name: c.name, entries: entries.map((e) => ({",
            "    title: e.title, category: e.category, tags: e.tags, id: e.id,",
            "    note: e.note, short: e.short, content: e.content })) };",
            "});",
            "console.log(JSON.stringify(out));",
        ])

    @staticmethod
    def cases():
        return [
            {
                "name": "正文第一行写成元信息样式，不该被吃掉",
                "md": "## 我的提示词\n- 分类：产品设计\n正文第一行。\n",
            },
            {
                "name": "元信息块以空行收尾，按元信息读",
                "md": "## 我的提示词\n\n- 分类：产品设计\n- 标签：甲、乙\n\n正文第一行。\n",
            },
            {
                "name": "正文带 ## 开头的一行，转义后不再被切成两条",
                "md": "## 我的提示词\n\n正文第一段。\n\\## 小节标题\n第二段。\n",
            },
            {
                "name": "没有元信息也能只按标题加正文导入",
                "md": "## 我的提示词\n\n只有正文。\n",
            },
            {
                "name": "元信息块里带 id 与备注",
                "md": "## 我的提示词\n\n- 分类：产品设计\n- id：cx-1\n- 备注：自用\n\n正文第一行。\n",
            },
        ]

    def test_parser_behaviour(self):
        results = run_node(self.harness)
        self.assertEqual(len(self.cases()), len(results))
        by_name = {r["name"]: r for r in results}

        # 正文第一行写成「- 分类：产品设计」且后面没有空行时，
        # 那一行是用户写的正文，不能当元信息吃掉。
        first = by_name["正文第一行写成元信息样式，不该被吃掉"]["entries"]
        self.assertEqual(1, len(first), "应只导入一条")
        self.assertEqual("- 分类：产品设计\n正文第一行。", first[0]["content"])
        self.assertEqual("", first[0]["category"])

        # 元信息块以空行收尾时照常读出来。
        second = by_name["元信息块以空行收尾，按元信息读"]["entries"]
        self.assertEqual(1, len(second))
        self.assertEqual("产品设计", second[0]["category"])
        self.assertEqual(["甲", "乙"], second[0]["tags"])
        self.assertEqual("正文第一行。", second[0]["content"])

        # 转义过的 ## 不再把一条拆成两条。
        third = by_name["正文带 ## 开头的一行，转义后不再被切成两条"]["entries"]
        self.assertEqual(1, len(third), "转义后仍被切成了多条")
        self.assertIn("## 小节标题", third[0]["content"])

        # 没有元信息的老格式照样能导。
        fourth = by_name["没有元信息也能只按标题加正文导入"]["entries"]
        self.assertEqual(1, len(fourth))
        self.assertEqual("只有正文。", fourth[0]["content"])

        # id 与备注也读得到。
        fifth = by_name["元信息块里带 id 与备注"]["entries"]
        self.assertEqual("cx-1", fifth[0]["id"])
        self.assertEqual("自用", fifth[0]["note"])


class MarkdownEscapeTests(unittest.TestCase):
    """导出时的行首 # 转义与导入时的还原。"""

    @classmethod
    def setUpClass(cls):
        if not HAVE_NODE:
            raise unittest.SkipTest("没有 node，跳过转义测试")
        cls.harness = "\n".join([
            extract_js("mdEscapeBody"),
            extract_js("mdUnescapeBody"),
            "const src = '第一段。\\n## 小节标题\\n第二段。';",
            "const esc = mdEscapeBody(src);",
            "console.log(JSON.stringify({ esc: esc, back: mdUnescapeBody(esc),",
            "  startsWithHash: /^##/.test(esc) }));",
        ])

    def test_heading_is_escaped_and_restored(self):
        out = run_node(self.harness)
        self.assertFalse(out["startsWithHash"], "行首的 ## 没被转义，导入时会被切成两条")
        self.assertIn("\\## 小节标题", out["esc"])
        self.assertEqual("第一段。\n## 小节标题\n第二段。", out["back"])


class MarkdownRoundTripTests(unittest.TestCase):
    """导出再导入：正文里的 ## 不能把一条拆成两条。

    导出走 promptsToMarkdown（它依赖几个页面里的小工具函数，这里给替身），
    导入走 parseMarkdownPrompts——两边都是 app.js 里的真实现。
    """

    @classmethod
    def setUpClass(cls):
        if not HAVE_NODE:
            raise unittest.SkipTest("没有 node，跳过往返测试")
        cls.harness = "\n".join([
            extract_var("META_LINE_RE"),
            extract_js("mdEscapeBody"),
            extract_js("mdUnescapeBody"),
            extract_js("metadataBlockCloses"),
            extract_js("isShortTrailer"),
            extract_js("parseMarkdownPrompts"),
            extract_js("promptsToMarkdown"),
            "const state = { lang: 'zh' };",
            "const t = (x) => x;",
            "const pText = (p, k) => p[k] || '';",
            "const pTags = (p) => p.tags || [];",
            "const hasShort = (p) => !!p.short;",
            "const exportCategory = (p) => p.category || '未分类';",
            "const item = { title: '我的条目', category: '产品设计', tags: ['甲'],",
            "  content: '第一段。\\n## 小节标题\\n第二段。', short: '短版' };",
            "const md = promptsToMarkdown([item]);",
            "const back = parseMarkdownPrompts(md);",
            "console.log(JSON.stringify({ md: md, count: back.length,",
            "  back: back.map((e) => ({ title: e.title, category: e.category,",
            "    content: e.content, short: e.short })) }));",
        ])

    def test_round_trip_keeps_one_entry(self):
        out = run_node(self.harness)
        self.assertEqual(1, out["count"], "导出再导入后条目被拆开了")
        self.assertIn("\\## 小节标题", out["md"],
                      "正文里的 ## 没有转义，导入时会被当成新条目")
        entry = out["back"][0]
        self.assertEqual("我的条目", entry["title"])
        self.assertEqual("产品设计", entry["category"])
        self.assertEqual("第一段。\n## 小节标题\n第二段。", entry["content"])
        self.assertEqual("短版", entry["short"])


class SearchBehaviourTests(unittest.TestCase):
    """搜索：关键词个数不设上限；换范围后清空搜索不再回到旧分类。"""

    def setUp(self):
        self.src = APP_JS.read_text(encoding="utf-8")

    def test_query_terms_are_not_truncated(self):
        query = extract_js("queryTerms")
        self.assertNotIn("slice(0, 12)", query,
                         "搜索只取前 12 个关键词，第 13 个词既不匹配也不高亮")

    def test_search_input_bounds_the_query_length(self):
        html = INDEX_HTML.read_text(encoding="utf-8")
        self.assertRegex(html, r'id="search"[^>]*maxlength="\d+"',
                         "搜索框没有长度上限，词数就无从约束")

    def test_choosing_a_category_forgets_the_previous_scope(self):
        choose = extract_js("chooseCategory")
        self.assertIn("state.prevCat = ''", choose,
                      "换分类没有作废搜索前那一档，清空搜索会回到旧分类")


class ScopeResetTests(unittest.TestCase):
    """「清空搜索与筛选」要真的把范围清掉。"""

    def test_empty_state_reset_clears_scope(self):
        src = APP_JS.read_text(encoding="utf-8")
        m = re.search(r"\$\('#empty-reset'\)\.addEventListener\('click', function \(\) \{(.*?)\n    \}\);",
                      src, re.S)
        self.assertIsNotNone(m, "找不到空状态重置按钮的处理代码")
        body = m.group(1)
        self.assertIn("state.prevCat = ''", body,
                      "重置按钮没有作废搜索前那一档，范围清不掉")


class CustomEntryTests(unittest.TestCase):
    """本机存的自定义条目坏掉时，不能让「新建」按钮抛错。"""

    def test_custom_entries_are_sanitized_on_load(self):
        src = APP_JS.read_text(encoding="utf-8")
        self.assertIn("function sanitizeCustom(", src, "没有清洗自定义条目的函数")
        self.assertRegex(src, r"custom:\s*sanitizeCustom\(savedCustom\)",
                         "自定义条目读进来时没有过一遍清洗")
        sanitize = extract_js("sanitizeCustom")
        for field in ("id", "title", "content"):
            self.assertIn(field, sanitize)

    def test_custom_category_names_survive_bad_entries(self):
        src = APP_JS.read_text(encoding="utf-8")
        names = extract_js("customCategoryNames")
        self.assertIn("if (!c || typeof c !== 'object') return;", names,
                      "取自建分类名时没防住非对象条目")


class NotFoundPageTests(unittest.TestCase):
    """404 页的回首页按钮要跟着当前语言档走。"""

    def test_home_button_follows_the_language_mode(self):
        js = FOUR_04_JS.read_text(encoding="utf-8")
        self.assertRegex(js, r"home\.setAttribute\('href',\s*URLS\[",
                         "404 页的「回到提示词库」没有跟着语言档走")


class LayoutTests(unittest.TestCase):
    """中英并列档的分类目录不能挤成一团。"""

    def test_category_chip_allows_wrapping(self):
        css = STYLE_CSS.read_text(encoding="utf-8")
        m = re.search(r"\.map-chip\s*\{(.*?)\}", css, re.S)
        self.assertIsNotNone(m)
        self.assertIn("white-space: normal", m.group(1),
                      "分类目录 chip 不允许换行：中英并列档文字会溢出来压到相邻 chip")


class RepositoryHygieneTests(unittest.TestCase):
    """仓库层面的几处约定。"""

    def test_archived_scripts_need_an_explicit_opt_in(self):
        archive = ROOT / "_tools" / "archive"
        scripts = sorted(archive.glob("*.py"))
        self.assertTrue(scripts, "找不到归档脚本")
        for path in scripts:
            text = path.read_text(encoding="utf-8")
            self.assertIn("PROMPT_LIB_ALLOW_ARCHIVE", text,
                          "归档脚本没有护栏：%s 跑一次就会改写 src/prompts/" % path.name)

    def test_deploy_checks_every_language_page(self):
        sh = (ROOT / "deploy" / "deploy.sh").read_text(encoding="utf-8")
        for rel in ("index.html", "404.html", "en/index.html", "zh-en/index.html"):
            self.assertIn(rel, sh, "远端校验没查 %s，缺一档就是半拉子站点" % rel)

    def test_dist_check_covers_the_404_page_and_the_english_preview(self):
        py = (ROOT / "_tools" / "dist_check.py").read_text(encoding="utf-8")
        self.assertIn('"404.html"', py, "产物自检没查 404 页的引用")
        self.assertIn('"en", "og.png"', py, "产物自检没查英文档自己的预览图")

    def test_preview_image_records_its_counts(self):
        py = (ROOT / "_tools" / "make_assets.py").read_text(encoding="utf-8")
        self.assertIn("def og_counts_meta(", py)
        self.assertIn("def read_og_counts(", py,
                      "读不回预览图上的统计数字，就查不出它是不是过期的")

    def test_assets_have_no_control_characters(self):
        """资源文件里混进 NUL 之类的控制字符，grep 会当成二进制文件跳过检查。"""
        for path in sorted((ROOT / "src" / "assets").glob("*")):
            if path.suffix not in (".js", ".css", ".html"):
                continue
            blob = path.read_bytes()
            bad = [i for i, b in enumerate(blob) if b < 9 or (13 < b < 32)]
            self.assertEqual([], bad, "%s 里混进了控制字符（位置 %s）" % (path.name, bad[:5]))


if __name__ == "__main__":
    unittest.main()
