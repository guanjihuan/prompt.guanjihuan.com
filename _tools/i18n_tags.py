# -*- coding: utf-8 -*-
"""英文标签的术语归一：同一个中文标签，全库只留一种英文写法。

站点支持按标签筛选（英文界面点 #标签），所以同一个中文概念如果写成
"Handoff" 和 "Handover" 两种，用户按其中一个筛，另一半就漏掉了。

两种情况要分开看：
  - 同一个中文词的两种**拼写变体**（Judgment/Judgement、Chart/Charts）——统一掉；
  - 同一个中文词的两种**实义**（边界 = 范围边界 Boundary / 边界条件 Edge Cases）
    ——英文本来就该区分，保留在 ALLOW 里，不强制合并。

改的是 src/i18n/en/*.json 里 "tags" 数组中的字符串，保留文件原有排版
（行内数组 / 展开数组都不动）。

用法：
    python _tools/i18n_tags.py            # 归一，写回文件
    python _tools/i18n_tags.py --check    # 只报差异，不写文件
"""

import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# 中文标签 -> 唯一的英文写法
#
# 这张表只收了约一百个标签，库里实际有近九百个：
# 表里没有的标签，--check 是看不见的（报「0 处」不等于全库都查过了）。
# 新增条目用了表里没有的标签时，记得把词补进来，
# 或者至少在 glossary 里定下它该用哪个英文。
CANON = {
    "体积": "Size",
    "修复": "Fixes",
    "修改": "Revision",
    "公式": "Formulas",
    "写入": "Writes",
    "决策": "Decision-making",
    "创新": "Innovation",
    "匹配": "Fit",
    "合并": "Merging",
    "图": "Figure",
    "基准": "Benchmarks",
    "复现": "Reproduction",
    "多端": "Multiple Devices",
    "定位": "Tracing",
    "实验": "Experiment",
    "对标": "Benchmarking",
    "建议": "Recommendations",
    "归档": "Archiving",
    "待办": "Action Items",
    "打印": "Print",
    "报告": "Report",
    "指标": "Metrics",
    "排序": "Sorting",
    "提炼": "Distillation",
    "插件": "Plugins",
    "摘要": "Abstract",
    "收藏": "Favorites",
    "改写": "Rewriting",
    "改进": "Improvement",
    "整理": "Tidying",
    "文案": "Copy",
    "方法": "Method",
    "替换": "Replacement",
    "权限": "Permission",
    "来源": "Sources",
    "查找": "Find",
    "格式": "Format",
    "检索": "Search",
    "检验": "Testing",
    "流程": "Workflow",
    "测试": "Testing",
    "版本": "Versions",
    "研究": "Research",
    "筛选": "Filtering",
    "结果": "Results",
    "署名": "Authorship",
    "节奏": "Pace",
    "补齐": "Completion",
    "表单": "Forms",
    "要点": "Key Points",
    "计算": "Computation",
    "论文": "Paper",
    "设置": "Settings",
    "迁移": "Migration",
    "重试": "Retries",
    "项目": "Project",
    "风险": "Risk",
    "切换": "Switching",
    "体验": "User Experience",
    "依据": "Rationale",
    "交叉": "Cross-Check",
    "自检": "Self-Check",
    "批量": "Batch",
    "报表": "Report",
    "方向": "Direction",
    "精简": "Concision",
    "结论": "Conclusion",
    "脚本": "Scripts",
    "核对": "Checking",
    "论证": "Argument",
    "评估": "Assessment",
    "文献": "Literature",
    "会议": "Meeting",
    "边界": "Boundary",
    "引用": "Citations",
    "审稿": "Peer Review",
    "汇总": "Summary",
    "口径": "Definitions",
    "周报": "Weekly Report",
    "复盘": "Retrospective",
    "统计": "Statistics",
    "记录": "Records",
    "说明": "Explanation",
    "表格": "Tables",
    "图表": "Charts",
    "方案": "Approach",
    # —— 判据/验收这一组：全库只留一种写法，别让按标签筛选的人漏掉一半 ——
    "验收": "Acceptance",
    "复核": "Review",
    "核查": "Audit",
    "检查": "Inspection",
    "验证": "Verification",
    "校验": "Validation",
    "诊断": "Diagnosis",
    "判据": "Acceptance Criteria",
    "规范": "Conventions",
    "标准": "Standards",
    "界面": "UI",
    "角色": "Role",
    "岗位": "Job Description",
    "排版": "Typography",
    "标题": "Title",
    "迁移": "Migration",
    "异常": "Anomalies",
    "配色": "Colors",
    "贡献": "Contribution",
    "假设": "Assumptions",
    "对照": "Comparison",
    "重构": "Refactoring",
    "综述": "Review",
    "通知": "Notice",
    "表格": "Tables",
    "说明": "Explanation",
    "汇报": "Reporting",
    "接口": "API",
    "引用": "Citations",
    "图表": "Charts",
    # —— 2026-12-14 标签消歧：原来这些中文词各被两个条目当成两件事用，
    # 一个中文词两种英文标签，点一种筛不到另一种。中文标签已按对象改精确，
    # 这里把一一对应的关系固定下来。
    "分类": "Categories",
    "甄别": "Triage",
    "记忆卡片": "Flashcards",
    "提示词卡片": "Cards",
    "管理后台": "Admin Panel",
    "后台代理": "Background",
    "代码审查": "Review",
    "配置审查": "Audit",
    "新手引导": "Onboarding",
    "解题引导": "Guidance",
    "模块拆分": "Decomposition",
    "列拆分": "Splitting",
    "回退": "Rollback",
    "撤销": "Undo",
    "目录结构": "Directories",
    "文档目录": "Contents",
    "字符编码": "Encoding",
    "编号编码": "Coding",
    "静态资源": "Static Assets",
    "资源申请": "Resources",
    "结果存档": "Storage",
    "提示词存档": "Archive",
    "定时任务": "Timed Jobs",
    "定时生成": "Schedule",
}

# (中文标签, 英文写法) 保留不动：这些英文说法与 CANON 是两种不同的实义
ALLOW = {
    ("假设", "Hypothetical"),
    ("合并", "Pooling"),
    ("对照", "Controls"),
    ("建议", "Suggestions"),
    ("接口", "Interfaces"),
    ("方案", "Options"),
    ("标题", "Headings"),
    ("说明", "Reading Note"),
    ("贡献", "Contributing"),
    ("通知", "Notice"),
    ("配色", "Color Palette"),
    ("重构", "Restructuring"),
    ("图表", "Figures"),           # 论文里的图表叫 figure
    ("表格", "Spreadsheet"),       # Excel 里的表格是 spreadsheet
    ("引用", "References"),        # 站内链接、单元格引用是 reference，不是 citation
    ("统计", "Analytics"),         # 网站访客统计叫 analytics
    ("记录", "Logging"),           # 运行日志是 logging
    ("会议", "Conference"),        # 学术会议是 conference
    ("边界", "Edge Cases"),        # 边界条件是 edge case，范围边界才叫 boundary
    ("说明", "Instructions"),      # 交接说明是 instructions
    ("综述", "Systematic Review"),  # 系统综述是 systematic review
    ("接口", "Interface"),         # 命令行接口是 interface，不是 API
    ("汇报", "Presentation"),      # 演示汇报是 presentation
    ("筛选", "Screening"),         # 学术筛文献是 screening，不是界面筛选
    ("通知", "Notifications"),     # 站内通知是 in-app notifications
}

ID_RE = re.compile(r"<!-- id: ([A-Za-z0-9][A-Za-z0-9_-]*) -->")
TAGS_BLOCK = re.compile(r'"tags"\s*:\s*\[(.*?)\]', re.S)
QUOTED = re.compile(r'"((?:[^"\\]|\\.)*)"')


def zh_tags():
    """{prompt_id: [中文标签]}。"""
    out = {}
    pdir = os.path.join(ROOT, "src", "prompts")
    for fname in sorted(os.listdir(pdir)):
        if not fname.endswith(".md"):
            continue
        with open(os.path.join(pdir, fname), "r", encoding="utf-8") as fh:
            text = fh.read()
        for block in re.split(r"^## ", text, flags=re.M)[1:]:
            pid = ID_RE.search(block)
            tg = re.search(r"<!-- t: (.*?) -->", block)
            if not pid:
                continue
            out[pid.group(1)] = [t.strip() for t in tg.group(1).split(",")] if tg else []
    return out


def canonical(zh, en):
    """该中文词在这个条目上该用的英文写法。"""
    if (zh, en) in ALLOW:
        return en
    return CANON.get(zh, en)


def retag(text, mapping):
    """把一个 "tags": [...] 块里的第 i 个字符串换成 mapping[i]（没有的保持原样）。

    只按顺序替换数组里的字符串（不含 "tags" 这个键名），块里其余空白与换行原样保留。
    """
    lb = text.index("[")
    head, body = text[:lb + 1], text[lb + 1:]
    out = []
    pos = 0
    idx = 0
    for m in QUOTED.finditer(body):
        new = mapping.get(idx)
        out.append(body[pos:m.start()])
        out.append('"%s"' % new if new is not None else m.group(0))
        pos = m.end()
        idx += 1
    out.append(body[pos:])
    return head + "".join(out)


def main():
    check_only = "--check" in sys.argv
    zt = zh_tags()
    en_dir = os.path.join(ROOT, "src", "i18n", "en")
    changed_files = 0
    total = 0
    for fname in sorted(os.listdir(en_dir)):
        if not fname.endswith(".json"):
            continue
        path = os.path.join(en_dir, fname)
        with open(path, "r", encoding="utf-8", newline="") as fh:
            raw = fh.read()
        with open(path, "r", encoding="utf-8") as fh:
            data = json.load(fh)
        prompts = data.get("prompts") or {}
        edits = []
        for pid, item in prompts.items():
            zh = zt.get(pid)
            if not zh or len(zh) != len(item.get("tags") or []):
                continue
            want = [canonical(z, e) for z, e in zip(zh, item["tags"])]
            if want == item["tags"]:
                continue
            pid_at = raw.find('"%s"' % pid)
            if pid_at < 0:
                continue
            m = TAGS_BLOCK.search(raw, pid_at)
            if not m:
                continue
            diff = {i: w for i, w in enumerate(want) if w != item["tags"][i]}
            edits.append((m.start(), m.end(), retag(m.group(0), diff), pid, item["tags"], want))
        if not edits:
            continue
        new_raw = raw
        for start, end, new_text, _pid, _old, _new in reversed(edits):
            new_raw = new_raw[:start] + new_text + new_raw[end:]
        changed_files += 1
        total += len(edits)
        if check_only:
            print("%s: %d 条标签需归一" % (fname, len(edits)))
            for _s, _e, _t, pid, old, new in edits:
                for o, n in zip(old, new):
                    if o != n:
                        print("    %s: %r -> %r" % (pid, o, n))
        else:
            with open(path, "w", encoding="utf-8", newline="") as fh:
                fh.write(new_raw)
            print("%s: 已归一 %d 条" % (fname, len(edits)))
    print("合计：%d 个文件、%d 条" % (changed_files, total))
    return 0


if __name__ == "__main__":
    sys.exit(main())
