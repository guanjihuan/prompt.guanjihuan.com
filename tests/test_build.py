# -*- coding: utf-8 -*-
"""构建器回归测试；所有读写均限制在临时目录。"""

import base64
import contextlib
import hashlib
import io
import json
from pathlib import Path
import re
import statistics
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import build as site_build  # noqa: E402

site_build.use_utf8_console()  # 避免中文测试名在部分终端里显示成乱码


class BuildTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        root = Path(self.temp.name)
        self.src = root / "src"
        self.prompts = self.src / "prompts"
        self.assets = self.src / "assets"
        self.dist = root / "dist"
        self.prompts.mkdir(parents=True)
        self.assets.mkdir()
        (self.assets / "app.js").write_text("console.log('ok');\n", encoding="utf-8")
        (self.assets / "style.css").write_text("body{}\n", encoding="utf-8")
        (self.src / "404.html").write_text(
            '<!doctype html><html><head><link rel="stylesheet" href="assets/style.css">'
            '</head><body><a href="/">回到首页</a></body></html>',
            encoding="utf-8")
        self.write_template()
        self.originals = {
            name: getattr(site_build, name)
            for name in ("SRC", "PROMPT_DIR", "ASSET_DIR", "DIST")
        }
        site_build.SRC = str(self.src)
        site_build.PROMPT_DIR = str(self.prompts)
        site_build.ASSET_DIR = str(self.assets)
        site_build.DIST = str(self.dist)

    def tearDown(self):
        for name, value in self.originals.items():
            setattr(site_build, name, value)
        self.temp.cleanup()

    def write_template(self, marker=True):
        payload = "/*__PROMPT_DATA__*/" if marker else ""
        (self.src / "index.html").write_text(
            '<!doctype html><html><head><link rel="stylesheet" href="assets/style.css">'
            '</head><body><script id="prompt-data" type="application/json">'
            + payload
            + '</script><script src="assets/app.js"></script></body></html>',
            encoding="utf-8",
        )

    def write_category(self, filename, cat_id, name, icon, items, order=1, section="测试"):
        lines = [
            "---",
            "id: " + cat_id,
            "name: " + name,
            'icon: "' + icon + '"',
            "desc: 测试分类",
            "section: " + section,
            "order: " + str(order),
            "---",
            "",
        ]
        for item in items:
            lines.extend(["## " + item["title"]])
            if item.get("id"):
                lines.append("<!-- id: %s -->" % item["id"])
            lines.extend(["<!-- t: 测试 -->"])
            if item.get("short") is not None:
                lines.append("<!-- s: %s -->" % item["short"])
            lines.extend([
                item.get("content", "用于测试的完整提示词正文。"),
                "",
            ])
        (self.prompts / filename).write_text("\n".join(lines), encoding="utf-8")

    def collect(self):
        errors = []
        categories, sections = site_build.collect(errors)
        self.assertEqual([], errors)
        return categories, sections

    def test_explicit_ids_survive_rename_move_and_insert(self):
        self.write_category("01-a.md", "a", "甲", "A", [
            {"id": "p001", "title": "原始标题"},
            {"id": "p002", "title": "待移动条目"},
        ])
        first, _ = self.collect()
        self.assertEqual(["p001", "p002"], [p["id"] for p in first[0]["prompts"]])

        self.write_category("01-a.md", "a", "甲", "A", [
            {"id": "new-task", "title": "新增条目"},
            {"id": "p001", "title": "修改后标题"},
        ])
        self.write_category("02-b.md", "b", "乙", "B", [
            {"id": "p002", "title": "移动并改名"},
        ], order=2)
        categories, _ = self.collect()
        by_id = {p["id"]: p for c in categories for p in c["prompts"]}
        self.assertEqual("修改后标题", by_id["p001"]["title"])
        self.assertEqual("移动并改名", by_id["p002"]["title"])
        generated = next(p["id"] for c in categories for p in c["prompts"] if p["title"] == "新增条目")
        self.assertEqual("new-task", generated)

    def test_missing_id_is_rejected(self):
        self.write_category("01-a.md", "a", "甲", "A", [{"title": "没有标识"}])
        errors = []
        site_build.collect(errors)
        self.assertTrue(any("缺少稳定 id" in error for error in errors))

    def test_duplicate_id_does_not_replace_previous_build(self):
        self.write_category("01-a.md", "a", "甲", "A", [{"id": "same", "title": "条目甲"}])
        self.write_category("02-b.md", "b", "乙", "B", [{"id": "same", "title": "条目乙"}], order=2)
        self.dist.mkdir()
        sentinel = self.dist / "index.html"
        sentinel.write_text("上一份可用构建", encoding="utf-8")
        with contextlib.redirect_stdout(io.StringIO()):
            result = site_build.build(write=True)
        self.assertEqual(1, result)
        self.assertEqual("上一份可用构建", sentinel.read_text(encoding="utf-8"))

    def test_invalid_template_does_not_replace_previous_build(self):
        self.write_category("01-a.md", "a", "甲", "A", [{"id": "p001", "title": "条目甲"}])
        self.write_template(marker=False)
        self.dist.mkdir()
        sentinel = self.dist / "index.html"
        sentinel.write_text("保留", encoding="utf-8")
        with contextlib.redirect_stdout(io.StringIO()):
            result = site_build.build(write=True)
        self.assertEqual(1, result)
        self.assertEqual("保留", sentinel.read_text(encoding="utf-8"))

    def test_embedded_script_text_round_trips_safely(self):
        hostile = "保留 </script><script>window.bad=true</script> 这段普通文本"
        self.write_category("01-a.md", "a", "甲", "A", [
            {"id": "p001", "title": "安全注入", "content": hostile},
        ])
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(0, site_build.build(write=True))
        html = (self.dist / "index.html").read_text(encoding="utf-8")
        self.assertNotIn(hostile, html)
        match = re.search(
            r'<script id="prompt-data" type="application/json">(.*?)</script>',
            html,
            re.S,
        )
        self.assertIsNotNone(match)
        data = json.loads(match.group(1))
        self.assertEqual(hostile, data["categories"][0]["prompts"][0]["content"])

    def test_html_comment_in_body_cannot_break_out_of_the_data_block(self):
        """正文里出现 `<!--` 会让 HTML 解析器进入 script-data-double-escaped 状态，
        之后真正的 </script> 不再闭合数据块，整页从数据处起全变成脚本文本。"""
        hostile = "先写 <!-- 再写 <script>window.bad=true</script> 收尾"
        self.write_category("01-a.md", "a", "甲", "A", [
            {"id": "p001", "title": "安全注入", "content": hostile},
        ])
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(0, site_build.build(write=True))
        html = (self.dist / "index.html").read_text(encoding="utf-8")
        match = re.search(
            r'<script id="prompt-data" type="application/json">(.*?)</script>',
            html,
            re.S,
        )
        self.assertIsNotNone(match, "数据块被正文里的 <!-- 撑开了")
        data = json.loads(match.group(1))
        self.assertEqual(hostile, data["categories"][0]["prompts"][0]["content"])

    def test_unclosed_code_fence_is_rejected(self):
        """代码块没闭合时，后面的条目会被并进上一条，构建必须报错而不是照旧通过。"""
        (self.prompts / "01-a.md").write_text(
            "---\nid: a\nname: 甲\nicon: \"A\"\ndesc: 测试分类\nsection: 测试\norder: 1\n---\n\n"
            "## 条目甲\n<!-- id: p001 -->\n<!-- t: 测试 -->\n\n"
            "正文带一个没闭合的代码块：\n\n```python\nprint(1)\n\n"
            "## 条目乙\n<!-- id: p002 -->\n<!-- t: 测试 -->\n\n"
            "第二条的正文。\n",
            encoding="utf-8")
        errors = []
        site_build.collect(errors)
        self.assertTrue(any("代码块没有闭合" in error for error in errors),
                        "未闭合的代码块没有被报出来：%s" % errors)

    def test_metadata_inside_body_cannot_overwrite_the_entry(self):
        """正文里的 <!-- id: / t: --> 是提示词的一部分，不能改写条目的稳定 id 与标签。"""
        (self.prompts / "01-a.md").write_text(
            "---\nid: a\nname: 甲\nicon: \"A\"\ndesc: 测试分类\nsection: 测试\norder: 1\n---\n\n"
            "## 条目甲\n<!-- id: p001 -->\n<!-- t: 决策, 拆解 -->\n\n"
            "先给结论，再补依据。\n\n"
            "<!-- id: p999 -->\n<!-- t: 伪造标签 -->\n\n"
            "补充说明这一段。\n",
            encoding="utf-8")
        categories, _ = self.collect()
        prompt = categories[0]["prompts"][0]
        self.assertEqual("p001", prompt["id"])
        self.assertEqual(["决策", "拆解"], prompt["tags"])
        self.assertIn("<!-- id: p999 -->", prompt["content"])

    def test_metadata_after_a_blank_line_is_body_not_header(self):
        """正文以空行开头时，后面那条 <!-- id: --> 是正文，不能改写条目的稳定 id。

        判据是「元信息后面那一行空行」：正文之前都有一行空行，
        空行之后再来同形注释就按正文算。
        """
        (self.prompts / "01-a.md").write_text(
            "---\nid: a\nname: 甲\nicon: \"A\"\ndesc: 测试分类\nsection: 测试\norder: 1\n---\n\n"
            "## 条目甲\n<!-- id: p001 -->\n<!-- t: 决策, 拆解 -->\n\n"
            "<!-- id: p999 -->\n<!-- t: 伪造标签 -->\n"
            "正文第一行。\n",
            encoding="utf-8")
        categories, _ = self.collect()
        prompt = categories[0]["prompts"][0]
        self.assertEqual("p001", prompt["id"], "正文里的注释改写了条目的稳定 id")
        self.assertEqual(["决策", "拆解"], prompt["tags"], "正文里的注释改写了标签")
        self.assertIn("<!-- id: p999 -->", prompt["content"])
        self.assertIn("正文第一行。", prompt["content"])

    def test_tags_split_on_chinese_punctuation_too(self):
        """标签分隔符要认中文逗号与顿号，否则「拆解，问题」会变成一个标签。"""
        (self.prompts / "01-a.md").write_text(
            "---\nid: a\nname: 甲\nicon: \"A\"\ndesc: 测试分类\nsection: 测试\norder: 1\n---\n\n"
            "## 条目甲\n<!-- id: p001 -->\n<!-- t: 决策，拆解、验收 -->\n\n"
            "先给结论，再补依据。\n",
            encoding="utf-8")
        categories, _ = self.collect()
        self.assertEqual(["决策", "拆解", "验收"], categories[0]["prompts"][0]["tags"])

    def test_payload_is_compact_single_line_json(self):
        self.write_category("01-a.md", "a", "甲", "A", [
            {"id": "p001", "title": "条目甲", "content": "第一行\n第二行"},
        ])
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(0, site_build.build(write=True))
        html = (self.dist / "index.html").read_text(encoding="utf-8")
        match = re.search(
            r'<script id="prompt-data" type="application/json">(.*?)</script>',
            html, re.S,
        )
        payload = match.group(1)
        self.assertNotIn("\n", payload)          # 紧凑格式：整份数据不换行
        self.assertIn('"title":"条目甲"', payload)  # 紧凑分隔符
        self.assertEqual("第一行\n第二行", json.loads(payload)["categories"][0]["prompts"][0]["content"])

    def write_translations(self, filename, payload):
        """在临时目录里放一份英文译文（src/i18n/en/ 下与分类同名的 JSON）。"""
        en_dir = self.src / "i18n" / "en"
        en_dir.mkdir(parents=True, exist_ok=True)
        (en_dir / filename).write_text(json.dumps(payload, ensure_ascii=False), encoding="utf-8")

    def write_section_translations(self, mapping):
        """分区名译文放在 src/i18n/sections.json（与分类译文分开）。"""
        path = self.src / "i18n" / "sections.json"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(mapping, ensure_ascii=False), encoding="utf-8")

    def read_payload(self, page="index.html"):
        html = (self.dist / page).read_text(encoding="utf-8")
        match = re.search(
            r'<script id="prompt-data" type="application/json">(.*?)</script>',
            html, re.S,
        )
        self.assertIsNotNone(match)
        return json.loads(match.group(1))

    def test_english_translations_are_merged_into_payload(self):
        self.write_category("01-a.md", "a", "甲", "A", [
            {"id": "p001", "title": "条目甲", "short": "简短甲"},
        ])
        self.write_translations("01-a.json", {
            "category": {"name": "Category A", "desc": "English desc"},
            "prompts": {"p001": {"title": "Item A", "tags": ["Test"],
                                 "short": "Short A", "content": "English body"}},
        })
        self.write_section_translations({"测试": "Test section"})
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(0, site_build.build(write=True))
        # 中文页不带英文数据：每个地址只带自己那一种语言
        zh = self.read_payload()
        self.assertNotIn("en", zh)
        self.assertEqual("条目甲", zh["categories"][0]["prompts"][0]["title"])
        # 英文页带英文译文，中文正文不带（标签要留：指令块按中文标签认）
        en = self.read_payload("en/index.html")["en"]
        self.assertEqual("Item A", en["prompts"]["p001"]["title"])
        self.assertEqual("English body", en["prompts"]["p001"]["content"])
        self.assertEqual("Category A", en["categories"]["a"]["name"])
        self.assertEqual("Test section", en["sections"]["测试"])
        en_page = self.read_payload("en/index.html")
        self.assertNotIn("content", en_page["categories"][0]["prompts"][0])
        # 对照页两版都带
        both = self.read_payload("zh-en/index.html")
        self.assertEqual("条目甲", both["categories"][0]["prompts"][0]["title"])
        self.assertEqual("Item A", both["en"]["prompts"]["p001"]["title"])

    def test_missing_english_translation_blocks_build(self):
        self.write_category("01-a.md", "a", "甲", "A", [
            {"id": "p001", "title": "条目甲", "short": "简短甲"},
            {"id": "p002", "title": "条目乙", "short": "简短乙"},
        ])
        self.write_translations("01-a.json", {
            "category": {"name": "Category A", "desc": "English desc"},
            "prompts": {"p002": {"title": "Item B", "tags": ["Test"],
                                 "short": "Short B", "content": "English body"}},
        })
        self.write_section_translations({"测试": "Test section"})
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(1, site_build.build(write=True))

    def test_english_translation_for_unknown_id_is_rejected(self):
        self.write_category("01-a.md", "a", "甲", "A", [
            {"id": "p001", "title": "条目甲", "short": "简短甲"},
        ])
        self.write_translations("01-a.json", {
            "category": {"name": "Category A", "desc": "English desc"},
            "prompts": {
                "p001": {"title": "Item A", "tags": ["Test"],
                         "short": "Short A", "content": "English body"},
                "p404": {"title": "Ghost", "tags": ["Test"],
                         "short": "Ghost", "content": "Ghost body"},
            },
        })
        self.write_section_translations({"测试": "Test section"})
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(1, site_build.build(write=True))

    def test_english_translation_file_set_must_match_categories(self):
        """多一份没有对应分类的译文文件要被拦下。"""
        self.write_category("01-a.md", "a", "甲", "A", [
            {"id": "p001", "title": "条目甲", "short": "简短甲"},
        ])
        self.write_translations("01-a.json", {
            "category": {"name": "Category A", "desc": "English desc"},
            "prompts": {"p001": {"title": "Item A", "tags": ["Test"],
                                 "short": "Short A", "content": "English body"}},
        })
        self.write_translations("99-extra.json", {"category": {}, "prompts": {}})
        self.write_section_translations({"测试": "Test section"})
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(1, site_build.build(write=True))

    def test_headings_inside_fences_do_not_split_items(self):
        path = self.prompts / "01-a.md"
        path.write_text(
            "---\nid: a\nname: 甲\nicon: A\ndesc: 测试\nsection: 测试\norder: 1\n---\n"
            "## 代码块\n<!-- id: p001 -->\n<!-- t: 测试 -->\n"
            "```markdown\n## 这不是新条目\n```\n正文。\n",
            encoding="utf-8",
        )
        categories, _ = self.collect()
        self.assertEqual(1, len(categories[0]["prompts"]))
        self.assertIn("## 这不是新条目", categories[0]["prompts"][0]["content"])

    def test_short_variant_must_be_shorter_than_body(self):
        self.write_category("01-a.md", "a", "甲", "A", [
            {"id": "p001", "title": "简洁版反而更长", "short": "这是一段比正文还要长的简洁表达。",
             "content": "短正文。"},
        ])
        errors = []
        site_build.collect(errors)
        self.assertTrue(any("简洁表达不短于正文" in error for error in errors))

    def test_short_equal_to_body_is_dropped_without_error(self):
        self.write_category("01-a.md", "a", "甲", "A", [
            {"id": "p001", "title": "两种说法一致", "short": "完全一样的一段提示词。",
             "content": "完全一样的一段提示词。"},
        ])
        categories, _ = self.collect()
        self.assertEqual("", categories[0]["prompts"][0]["short"])

    def test_unknown_frontmatter_field_is_rejected(self):
        path = self.prompts / "01-a.md"
        path.write_text(
            "---\nid: a\nname: 甲\nicon: A\ndesc: 测试\nsection: 测试\norder: 1\ncolour: 蓝\n---\n"
            "## 条目\n<!-- id: p001 -->\n<!-- t: 测试 -->\n正文。\n",
            encoding="utf-8",
        )
        errors = []
        site_build.collect(errors)
        self.assertTrue(any("未知的前置字段" in error for error in errors))

    def test_duplicate_title_across_categories_is_rejected(self):
        self.write_category("01-a.md", "a", "甲", "A", [{"id": "p001", "title": "同一个标题"}])
        self.write_category("02-b.md", "b", "乙", "B", [{"id": "p002", "title": "同一个标题"}], order=2)
        errors = []
        site_build.collect(errors)
        self.assertTrue(any("标题与" in error and "重复" in error for error in errors))

    def test_duplicate_icon_is_rejected(self):
        self.write_category("01-a.md", "a", "甲", "A", [{"id": "p001", "title": "甲条目"}])
        self.write_category("02-b.md", "b", "乙", "A", [{"id": "p002", "title": "乙条目"}], order=2)
        errors = []
        site_build.collect(errors)
        self.assertTrue(any("图标" in error and "重复" in error for error in errors))

    def test_reserved_sidebar_icon_is_rejected(self):
        self.write_category("01-a.md", "a", "甲", "★", [{"id": "p001", "title": "甲条目"}])
        errors = []
        site_build.collect(errors)
        self.assertTrue(any("侧栏固定图标" in error for error in errors))

    def test_confusable_icons_are_warned(self):
        self.write_category("01-a.md", "a", "甲", "⊙", [{"id": "p001", "title": "甲条目"}])
        self.write_category("02-b.md", "b", "乙", "◎", [{"id": "p002", "title": "乙条目"}], order=2)
        errors, warnings = [], []
        site_build.collect(errors, warnings)
        self.assertFalse(errors)
        self.assertTrue(any("外形相近" in w for w in warnings))

    def test_asset_version_hash_is_injected(self):
        self.write_category("01-a.md", "a", "甲", "A", [{"id": "p001", "title": "条目甲"}])
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(0, site_build.build(write=True))
        html = (self.dist / "index.html").read_text(encoding="utf-8")
        blob = (self.dist / "assets" / "app.js").read_bytes()
        version = hashlib.sha1(blob).hexdigest()[:8]
        self.assertIn('assets/app.js?v=%s"' % version, html)
        self.assertIn('assets/style.css?v=', html)

    def test_robots_and_sitemap_are_generated(self):
        self.write_category("01-a.md", "a", "甲", "A", [{"id": "p001", "title": "条目甲"}])
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(0, site_build.build(write=True))
        robots = (self.dist / "robots.txt").read_text(encoding="utf-8")
        self.assertIn("Sitemap: https://prompt.guanjihuan.com/sitemap.xml", robots)
        sitemap = (self.dist / "sitemap.xml").read_text(encoding="utf-8")
        self.assertIn("<loc>https://prompt.guanjihuan.com/</loc>", sitemap)

    def test_sections_group_categories_in_order(self):
        self.write_category("01-a.md", "a", "甲", "A", [{"id": "p001", "title": "甲条目"}],
                            order=1, section="第一分区")
        self.write_category("02-b.md", "b", "乙", "B", [{"id": "p002", "title": "乙条目"}],
                            order=2, section="第二分区")
        categories, sections = self.collect()
        self.assertEqual(["第一分区", "第二分区"], [s["name"] for s in sections])
        self.assertEqual([["a"], ["b"]], [s["categories"] for s in sections])

    def test_not_found_page_is_copied_to_dist(self):
        self.write_category("01-a.md", "a", "甲", "A", [{"id": "p001", "title": "条目甲"}])
        (self.src / "404.html").write_text(
            '<!doctype html><html><body><h1>404</h1><a href="/">回到首页</a></body></html>',
            encoding="utf-8",
        )
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(0, site_build.build(write=True))
        page = self.dist / "404.html"
        self.assertTrue(page.exists())
        self.assertIn("回到首页", page.read_text(encoding="utf-8"))

    def test_binary_assets_are_copied_and_preview_image_is_refreshed(self):
        self.write_category("01-a.md", "a", "甲", "A", [{"id": "p001", "title": "条目甲"}])
        (self.assets / "og.png").write_bytes(b"\x89PNG\r\n\x1a\n" + b"0" * 32)
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(0, site_build.build(write=True))
        copied = self.dist / "assets" / "og.png"
        self.assertTrue(copied.exists())
        self.assertTrue(copied.read_bytes().startswith(b"\x89PNG"))

    def test_out_option_writes_to_the_given_directory(self):
        target = Path(self.temp.name) / "preview"
        result = subprocess.run(
            [sys.executable, str(ROOT / "build.py"), "--out", str(target)],
            capture_output=True, text=True, encoding="utf-8",
        )
        self.assertEqual(0, result.returncode, result.stdout + result.stderr)
        self.assertTrue((target / "index.html").exists())
        self.assertTrue((target / "assets" / "app.js").exists())


class PipelineSafetyTests(unittest.TestCase):
    """产物管线的几处「静默坏掉」要挡住。

    这些都用真实的 build.py 跑一遍：造一份带陷阱的临时站点，
    看产物是不是正如预期。
    """

    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        self.src = self.root / "src"
        (self.src / "prompts").mkdir(parents=True)
        (self.src / "assets").mkdir()
        (self.src / "assets" / "app.js").write_text("console.log(1);\n", encoding="utf-8")
        (self.src / "assets" / "style.css").write_text("body{}\n", encoding="utf-8")
        (self.src / "404.html").write_text("<!doctype html><html></html>", encoding="utf-8")
        (self.src / "index.html").write_text(
            '<!doctype html><html><head><link rel="canonical" href="__CANONICAL__">'
            '<meta property="og:locale" content="__OG_LOCALE__">'
            '<meta property="og:image" content="__OG_IMAGE__">'
            '__ALTERNATES__</head><body>'
            '<script id="prompt-data" type="application/json">/*__PROMPT_DATA__*/</script>'
            '<script src="assets/app.js"></script></body></html>',
            encoding="utf-8")
        self.originals = {
            name: getattr(site_build, name)
            for name in ("SRC", "PROMPT_DIR", "ASSET_DIR", "DIST")
        }
        site_build.SRC = str(self.src)
        site_build.PROMPT_DIR = str(self.src / "prompts")
        site_build.ASSET_DIR = str(self.src / "assets")
        site_build.DIST = str(self.root / "dist")

    def tearDown(self):
        for name, value in self.originals.items():
            setattr(site_build, name, value)
        self.temp.cleanup()

    def write_prompt(self, body, pid="p-0123456789abcdef"):
        (self.src / "prompts" / "00-t.md").write_text(
            "---\nid: t\nname: 甲\nicon: \"A\"\ndesc: 测试分类\nsection: 测试\norder: 1\n---\n\n"
            "## 条目甲\n<!-- id: %s -->\n<!-- t: 标签 -->\n<!-- s: 短版 -->\n\n%s\n" % (pid, body),
            encoding="utf-8")

    def payload_of(self, page):
        html = (self.root / "dist" / page).read_text(encoding="utf-8")
        m = re.search(r'<script id="prompt-data" type="application/json">(.*?)</script>', html, re.S)
        return json.loads(m.group(1))

    def test_prompt_text_is_not_rewritten_by_template_substitutions(self):
        """正文里的占位符与资源路径不能被模板替换改掉。

        数据是整页字符串替换之后才塞进去的：要是先塞数据，
        正文里的 __ALTERNATES__ 会被换成 HTML，JSON 当场解析失败，
        整页一条提示词都出不来；正文里的 assets/… 也会被当成资源引用改写，
        三档语言就地对不上了。
        """
        self.write_prompt("用 __ALTERNATES__ 占位，并引用 assets/style.css 与 __MODE__。")
        self.assertEqual(0, site_build.build(write=True))
        data = self.payload_of("index.html")
        content = data["categories"][0]["prompts"][0]["content"]
        self.assertIn("__ALTERNATES__", content, "正文里的占位符被模板替换吃掉了")
        self.assertIn("assets/style.css", content, "正文里的资源路径被改写了")
        self.assertIn("__MODE__", content, "正文里的占位符被模板替换吃掉了")

    def test_out_refuses_to_wipe_a_source_tree(self):
        """--out 指向源码目录时必须拒绝：产物目录会被整个删掉再重建。"""
        self.write_prompt("正文。")
        site_build.DIST = str(self.src)
        self.assertEqual(1, site_build.build(write=True))
        self.assertTrue((self.src / "prompts" / "00-t.md").exists(), "源码目录被删了")

    def test_missing_english_translations_only_emit_the_chinese_page(self):
        """没有英文译文时只出中文档：出了也是两张正文被裁掉的空页面。"""
        self.write_prompt("正文。")
        self.assertEqual(0, site_build.build(write=True))
        self.assertTrue((self.root / "dist" / "index.html").exists())
        self.assertFalse((self.root / "dist" / "en").exists(),
                         "没有英文译文却生成了英文档")
        self.assertFalse((self.root / "dist" / "zh-en").exists(),
                         "没有英文译文却生成了对照档")

    def test_every_language_variant_lists_all_alternates(self):
        """三档地址都要出现在 hreflang 里，且每页列的是同一组。

        少了中英对照档，/zh-en/ 就只能从 sitemap 进，搜索引擎关联不上它。
        """
        self.write_prompt("正文。")
        en_dir = self.src / "i18n" / "en"
        en_dir.mkdir(parents=True)
        (en_dir / "00-t.json").write_text(json.dumps({
            "category": {"name": "Category A", "desc": "A test category."},
            "prompts": {"p-0123456789abcdef": {
                "title": "Item A", "tags": ["Tag"],
                "short": "Short version.",
                "content": "The full body of this item, long enough to be a real body."}},
        }, ensure_ascii=False), encoding="utf-8")
        (self.src / "i18n" / "sections.json").write_text(
            json.dumps({"测试": "Testing"}, ensure_ascii=False), encoding="utf-8")
        self.assertEqual(0, site_build.build(write=True))
        wanted = {"/", "/en/", "/zh-en/"}
        for page in ("index.html", "en/index.html", "zh-en/index.html"):
            html = (self.root / "dist" / page).read_text(encoding="utf-8")
            hrefs = set(re.findall(r'hreflang="[^"]+" href="https://prompt\.guanjihuan\.com([^"]*)"',
                                   html))
            self.assertEqual(wanted, hrefs, "%s 的 hreflang 没列全三档地址" % page)


class StaticSiteTests(unittest.TestCase):
    """静态资源的自洽性检查：改页面时最容易悄悄坏掉的几处。"""

    def read(self, *parts):
        return (ROOT.joinpath(*parts)).read_text(encoding="utf-8")

    def inline_scripts(self, html):
        return [m.group(1) for m in re.finditer(
            r"<script(?![^>]*\bsrc=)[^>]*>(.*?)</script>", html, re.S)]

    def theme_script_hash(self, html):
        """主题引导脚本的 sha256（base64），与 Nginx 里的 CSP 哈希是同一个值。"""
        scripts = [s for s in self.inline_scripts(html) if "plib.theme.v1" in s]
        self.assertEqual(1, len(scripts), "每个页面都应有且只有一段主题引导脚本")
        return base64.b64encode(hashlib.sha256(scripts[0].encode()).digest()).decode()

    def test_theme_script_hash_matches_nginx_csp(self):
        """改了主题引导脚本就要同步 nginx.conf 里的 CSP 哈希，否则主题会被拦掉。

        首页与 404 页的主题脚本可以不同（404 页还要按本机语言偏好定档位），
        但两页各自的哈希都必须在 nginx 的放行名单里。
        """
        csp = self.read("deploy", "nginx.conf")
        for page in ("src/index.html", "src/404.html"):
            digest = self.theme_script_hash(self.read(*page.split("/")))
            self.assertIn(digest, csp, "%s 的主题脚本哈希没写进 nginx.conf 的 CSP" % page)

    def test_not_found_page_links_and_assets_exist(self):
        page = self.read("src", "404.html")
        self.assertIn('href="/"', page)
        self.assertIn('name="robots" content="noindex"', page)
        for ref in re.findall(r'(?:src|href)="(?:/)?(assets/[^"]+)"', page):
            self.assertTrue(ROOT.joinpath("src", ref).exists(), "404 页引用了不存在的资源：%s" % ref)

    def test_copied_assets_use_lf_line_endings(self):
        """静态资源是逐字节拷进 dist 的：工作区里混进 CRLF，Windows 构建出的
        资源哈希就和 Linux 检出后重建的产物对不上，CI 的产物同步检查会红。
        仓库有 .gitattributes（eol=lf）兜住入库，但编辑器另存成 CRLF 时
        工作区还是会脏——这里直接守住源文件本身。"""
        for name in ("app.js", "style.css"):
            blob = ROOT.joinpath("src", "assets", name).read_bytes()
            self.assertNotIn(b"\r\n", blob, "src/assets/%s 里混进了 CRLF，请另存为 LF" % name)


class DocumentationNumberTests(unittest.TestCase):
    """README 与体例文档里的统计数字要和库里的实际内容一致。

    规模数字是手写的，条目一增一删就容易对不上——这里直接按
    src/prompts/ 的实际内容核对，省得每次都靠人记着改。
    """

    def setUp(self):
        self.readme = ROOT.joinpath("README.md").read_text(encoding="utf-8")
        errors = []
        categories, sections = site_build.collect(errors)
        self.assertEqual([], errors)
        self.total = sum(len(c["prompts"]) for c in categories)
        self.cats = len(categories)
        self.by_section = {}
        self.classes_by_section = {}
        self.orders = sorted(c["order"] for c in categories)
        for c in categories:
            self.by_section.setdefault(c["section"], 0)
            self.by_section[c["section"]] += len(c["prompts"])
            self.classes_by_section.setdefault(c["section"], 0)
            self.classes_by_section[c["section"]] += 1

    def test_headline_total_matches_library(self):
        m = re.search(r"这里收录了 (\d+) 条", self.readme)
        self.assertIsNotNone(m, "README 里找不到条目总数")
        self.assertEqual(self.total, int(m.group(1)),
                         "README 写的条目数（%s）与库里的实际条数（%d）对不上"
                         % (m.group(1), self.total))

    def test_category_count_matches_library(self):
        m = re.search(r"(\d+) 个分类覆盖", self.readme)
        self.assertIsNotNone(m, "README 里找不到分类数")
        self.assertEqual(self.cats, int(m.group(1)),
                         "README 写的分类数（%s）与实际（%d）对不上" % (m.group(1), self.cats))

    def test_site_document_counts_match_library(self):
        """docs/site.md 里的「N 个分区 / M 个分类」也要跟着库里走。

        这份文档原先不在任何守卫的范围内：上面两条只读 README.md 与
        docs/philosophy.md，site.md 的数字只能靠人记得回来改，
        加分类时它最容易悄悄漂掉。

        逐处核对而不是只取第一处：以后有人在 site.md 里第二次提到这组
        数字（给某个功能单独标注一遍），search 只会盯住第一处，
        后头那处漂了没人知道——这里改成 findall，每处都要对得上。
        """
        text = ROOT.joinpath("docs", "site.md").read_text(encoding="utf-8")
        matches = re.findall(r"(\d+) 个分区 / (\d+) 个分类", text)
        self.assertTrue(matches, "site.md 里找不到分区数与分类数")
        for sections, cats in matches:
            self.assertEqual(len(self.by_section), int(sections),
                             "site.md 写的分区数（%s）与实际（%d）对不上"
                             % (sections, len(self.by_section)))
            self.assertEqual(self.cats, int(cats),
                             "site.md 写的分类数（%s）与实际（%d）对不上"
                             % (cats, self.cats))

    def test_short_variant_stats_match_philosophy_document(self):
        """体例文档里的简洁表达统计也要随内容一起更新。"""
        text = ROOT.joinpath("docs", "philosophy.md").read_text(encoding="utf-8")
        match = re.search(r"当前全库 (\d+) 条都带简洁表达，实测 (\d+)~(\d+) 字、中位数 (\d+) 字", text)
        self.assertIsNotNone(match, "体例文档里找不到简洁表达统计")
        lengths = sorted(len(p["short"]) for c in site_build.collect([])[0]
                         for p in c["prompts"] if p["short"])
        actual = (len(lengths), lengths[0], lengths[-1], statistics.median(lengths))
        self.assertEqual(actual, tuple(int(value) for value in match.groups()))

    def test_section_table_counts_match_library(self):
        """分区表里的「条数」列逐行核对。"""
        rows = re.findall(r"^\| (\S+) \| (\d+) \| .+ \|$", self.readme, re.M)
        self.assertTrue(rows, "README 里找不到分区表")
        self.assertEqual(len(self.by_section), len(rows),
                         "分区表有 %d 行，实际有 %d 个分区" % (len(rows), len(self.by_section)))
        for name, n in rows:
            self.assertIn(name, self.by_section, "分区表里的「%s」已不是库里的分区" % name)
            self.assertEqual(self.by_section[name], int(n),
                             "分区「%s」在 README 里写 %s 条，实际 %d 条"
                             % (name, n, self.by_section[name]))

    def test_taxonomy_section_table_matches_library(self):
        """taxonomy.md 的分区表逐行核对分类数与条数。"""
        text = ROOT.joinpath("docs", "taxonomy.md").read_text(encoding="utf-8")
        table = text.split("## 分区：一级按场景域", 1)[-1].split("## 分类：二级按任务簇", 1)[0]
        rows = re.findall(r"^\| (\S+) \| ([A-Za-z ]+) \| (\d+) \| (\d+) \| .+ \|$", table, re.M)
        self.assertTrue(rows, "taxonomy.md 里找不到分区表")
        self.assertEqual(len(self.by_section), len(rows),
                         "taxonomy.md 分区表有 %d 行，实际有 %d 个分区"
                         % (len(rows), len(self.by_section)))
        for name, _en, n_cats, n_items in rows:
            self.assertIn(name, self.by_section, "taxonomy.md 分区表里的「%s」已不是库里的分区" % name)
            self.assertEqual(self.classes_by_section[name], int(n_cats),
                             "分区「%s」在 taxonomy.md 里写 %s 个分类，实际 %d 个"
                             % (name, n_cats, self.classes_by_section[name]))
            self.assertEqual(self.by_section[name], int(n_items),
                             "分区「%s」在 taxonomy.md 里写 %s 条，实际 %d 条"
                             % (name, n_items, self.by_section[name]))

    def test_taxonomy_order_range_matches_library(self):
        """taxonomy.md 写的 order 区间要盖住库里实际的 order。"""
        text = ROOT.joinpath("docs", "taxonomy.md").read_text(encoding="utf-8")
        match = re.search(r"现在 (\d+)~(\d+) 连续", text)
        self.assertIsNotNone(match, "taxonomy.md 里找不到 order 区间")
        self.assertEqual((self.orders[0], self.orders[-1]),
                         tuple(int(v) for v in match.groups()),
                         "taxonomy.md 写的 order 区间与库里实际的 %d~%d 对不上"
                         % (self.orders[0], self.orders[-1]))
        self.assertEqual(list(range(self.orders[0], self.orders[-1] + 1)), self.orders,
                         "库里各分类的 order 不连续")

    def test_site_doc_counts_match_library(self):
        """site.md 写的分区数与分类数要跟库里一致。"""
        text = ROOT.joinpath("docs", "site.md").read_text(encoding="utf-8")
        match = re.search(r"(\d+) 个分区 / (\d+) 个分类", text)
        self.assertIsNotNone(match, "site.md 里找不到分区数与分类数")
        self.assertEqual(len(self.by_section), int(match.group(1)),
                         "site.md 写的分区数（%s）与实际（%d）对不上"
                         % (match.group(1), len(self.by_section)))
        self.assertEqual(self.cats, int(match.group(2)),
                         "site.md 写的分类数（%s）与实际（%d）对不上"
                         % (match.group(2), self.cats))


if __name__ == "__main__":
    unittest.main()
