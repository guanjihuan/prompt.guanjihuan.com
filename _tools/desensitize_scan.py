# -*- coding: utf-8 -*-
"""脱敏与通用性扫描：找出仍然绑定具体课题、工具、期刊、路径、身份的表述。"""
import os, re, sys, json, collections

# 让中文输出在 Git Bash / Windows Terminal / VSCode 终端里正常显示
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from console_utf8 import use_utf8_console
use_utf8_console()

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import promptlib

# 需要泛化的类别词：领域专名 / 工具专名 / 机构 / 身份 / 路径
PATTERNS = {
 "期刊/会议专名": r"PRL|PRB|PR[A-Z]|Phys\.? Rev|Nature|Science|Advanced Materials|Nature Communications|PRX|Nature Physics",
 "arXiv/预印本": r"arXiv",
 "学科专名": r"物理图像|物理概念|物理图像和图像|物理量|热力学|量子|拓扑|非平衡格林函数|NEGF|TCAD|紧束缚|半经典|介观|凝聚态|磁性|能带(?:结构|隙|边|图|计算|态)|拓扑相|斯格明子|石墨烯|特斯拉阀",
 "工具/平台专名": r"CLAUDE\.md|Claude|Anthropic|ChatGPT|GPT-\d|Gemini|Copilot|Memory|Write|Edit|Read|Grep|Glob|WebFetch|WebSearch|NotebookEdit|CronCreate|ScheduleWakeup|Bash|Playwright|Chrome DevTools",
 "路径与本机": r"(?<![A-Za-z])[A-Za-z]:[\\/](?!/)|/tmp/|/Users/|/home/|\\\\data\\\\|\.claude|AppData|anaconda|node_modules",
 "身份与机构": r"关济寰|Ji-Huan|Guan|Micius|郑州|实验室|课题组",
 "内部代号": r"tcad-|negf|prl-|semidv|web-statistics|claude-\d+",
 # 产品与平台专名：通用做法是写「文献管理软件」「协同平台」，不点名具体产品
 "文献与引文工具专名": r"(?i:EndNote|Zotero|Mendeley|BibTeX)",
 "协同与办公平台专名": r"钉钉|飞书|企业微信|(?i:Notion|Obsidian|Confluence|Teambition)",
 # 自有站点：库里任何一条都不该把本人的站点名带出来
 "自有站点": r"(?i:guanjihuan)",
}

# 英文版（src/i18n/en/*.json）单独一套规则：正文是英文散文，
# Write/Edit/Memory 这类词在英文里是常用词，不能按中文源那样整词扫。
PATTERNS_EN = {
 "期刊/会议专名": r"PRL|PRB|PR[A-Z]|Phys\.? Rev|Nature|Science|Advanced Materials|Nature Communications|PRX|Nature Physics",
 "arXiv/预印本": r"arXiv",
 "文献与引文工具专名": r"(?i:EndNote|Zotero|Mendeley|BibTeX)",
 "协同与办公平台专名": r"钉钉|飞书|企业微信|(?i:Notion|Obsidian|Confluence|Teambition)",
 "工具/平台专名": r"(?i:\b(CLAUDE\.md|Claude|Anthropic|ChatGPT|GPT-\d|Gemini|Copilot|Playwright)\b)",
 "路径与本机": r"(?<![A-Za-z])[A-Za-z]:[\\/](?!/)|/tmp/|/Users/|/home/|\\\\data\\\\|\.claude|AppData|anaconda|node_modules",
 "身份与机构": r"关济寰|Ji-Huan|Guan|Micius|郑州|实验室|课题组",
 "自有站点": r"(?i:guanjihuan)",
}

items = promptlib.load()

print("条目总数:", len(items))
print()
total_hits = 0
for label, pat in PATTERNS.items():
    hits = []
    for it in items:
        # 标题、正文、标签、简洁表达一起扫——专名可能藏在标签或简洁表达里
        blob = promptlib.scan_blob(it)
        # 方括号占位符和「（如 …）」示例允许出现专名，扫描时排除。
        scanned = re.sub(r"\[[^\]\n]*\]|（(?:如|例如)[^）\n]*）", "", blob)
        if label in ("期刊/会议专名", "文献与引文工具专名", "协同与办公平台专名", "自有站点"):
            # 这几类零容忍：占位符与示例里也不允许出现真实专名。
            scanned = blob
        found = sorted(set(m.group(0) for m in re.finditer(pat, scanned)))
        if found:
            hits.append((it["cat"], it["title"], found, blob))
    total_hits += len(hits)
    print("=== %s ：%d 条" % (label, len(hits)))
    for cat, title, found, blob in hits:
        print("   [%-14s] %-22s  %s" % (cat, title, "、".join(found)))
    print()

# ---- 英文版（src/i18n/en/*.json）同样扫一遍 ----
# 译文由中文源生成，但专名有可能只出现在译文里（中文用通用说法，
# 译者顺手补上了产品名），所以英文版要单独过一遍。
i18n_dir = os.path.join(promptlib.ROOT, "src", "i18n", "en")
if os.path.isdir(i18n_dir):
    print("=== 英文译文 ===")
    en_hits = 0
    for fn in sorted(os.listdir(i18n_dir)):
        if not fn.endswith(".json"):
            continue
        with open(os.path.join(i18n_dir, fn), encoding="utf-8") as f:
            data = json.load(f)
        for pid, p in data.get("prompts", {}).items():
            blob = "\n".join([p.get("title", ""), p.get("short", ""), p.get("content", "")])
            for label, pat in PATTERNS_EN.items():
                found = sorted(set(m.group(0) for m in re.finditer(pat, blob)))
                if found:
                    en_hits += 1
                    print("   [%s] %-14s %s" % (fn, pid, "、".join(found)))
    print("英文命中 %d 处" % en_hits)
    print()
    total_hits += en_hits

sys.exit(1 if total_hits else 0)
