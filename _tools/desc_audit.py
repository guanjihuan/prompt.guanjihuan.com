# -*- coding: utf-8 -*-
"""分类说明对账：desc 里承诺了、库里却没有的东西。

每个分类的 desc 是给侧栏看的一句话，说明这个分类覆盖什么。分类之间拆合、
条目搬家之后，desc 常常没跟着改，于是侧栏承诺了库里已经没有的能力——
比如「验收者与产出者分开」那条从委托与复核拆去了验收与归因，desc 却还留着。

匹配靠字的交集粗判，对缩写与行话无能为力，所以配了一张对照表。只查
「孤题」这一向：desc 提到、库里没有。desc 没提到某个条目不算问题——有的
分类逐条列举，有的只给概括，不强求统一。

这个脚本只出报告，不拦构建。
"""
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from console_utf8 import use_utf8_console
use_utf8_console()

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import promptlib

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PROMPT_DIR = os.path.join(ROOT, "src", "prompts")

# 描述里的虚词与泛用词，参与匹配没有意义
STOP = set("的了与和并再给把在从到等中上下个一次对要新旧简繁方式清单方案规则设计整理成")

# desc 里的缩写与行话，按字对不上，另给一张对照表：说法 → 库内的条目标题
ALIAS = {
    "FAQ": "编写常见问题与帮助内容",
    "PR 描述": "起草合并请求",
    "RTL": "支持从右到左的语言排布",
    "造尺子": "为所在领域建一套判据",
    "逐步留痕": "记录每步运行信息",
    "删繁就简": "简化实现并清理死代码",
    "轻量快查": "只查代码不跑测试",
    "多版本": "汇报版与留档版",
    "语言自然化": "学术化改写一段文字",
    "引用格式": "统一参考文献格式",
    "验收者与产出者分开": "用独立会话验收交付物",
    "失败与阴性结果单独归档": "把否掉的路径单独归档",
    "贡献与责任声明": "写清谁做、谁审、谁签字",
    "账号与批准留痕": "账号与凭据按人分开",
    "随机波动与失败归因": "按五层归因一次失败",
    "掂量取舍": "这件事值不值得做",
    "用数据判断冷热": "基于数据提出研究建议",
    "中译英": "中文转学术英文",
    "失修": "找出长期没人维护的部分",
    "采用业界常规方案": "按标准方案实现",
    "目录职责": "接手陌生代码库",
}


def core(s):
    return set(c for c in s if c not in STOP)


def split_topics(desc):
    """desc 拆主题：按顿号与逗号拆；含冒号的取冒号后半截。"""
    out = []
    for t in re.split(r"[、，]", desc):
        t = t.strip()
        if not t:
            continue
        # 「……见「某分类」」是边界指引，不是本类的覆盖承诺
        if "见「" in t:
            continue
        if "：" in t:
            t = t.split("：", 1)[1].strip()
        if t:
            out.append(t)
    return out


def fragments(topic):
    """复合主题拆成片段，整条也算一个片段。"""
    parts = [p.strip() for p in re.split(r"[与和]", topic) if len(p.strip()) >= 2]
    return parts if parts else [topic]


def related(a, b):
    """a 与 b 是否讲的是同一件事（按字的交集粗判）。"""
    ac, bc = core(a), core(b)
    if not ac or not bc:
        return False
    if ac <= bc or bc <= ac:
        return True
    inter = len(ac & bc)
    return inter >= max(2, int(min(len(ac), len(bc)) * 0.5))


def covered(topic, entries):
    """这个主题在条目里找得到吗：任一片段能被某条目盖住就算数。"""
    for frag in fragments(topic):
        if frag in ALIAS:
            return True
        if any(related(frag, e) for e in entries):
            return True
    return False


def main():
    items = promptlib.load()
    cats = {}
    for it in items:
        cats.setdefault(it["cat"], []).append(it["title"])

    out = []
    w = out.append
    w("=== 分类说明对账（只看 desc 承诺了、库里没有的） ===")
    w("条目总数 %d，分类 %d\n" % (len(items), len(cats)))

    n = 0
    for fn in sorted(os.listdir(PROMPT_DIR)):
        if not fn.endswith(".md"):
            continue
        raw = open(os.path.join(PROMPT_DIR, fn), encoding="utf-8").read()
        name = re.search(r"^name:\s*(.+)$", raw, re.M).group(1).strip()
        desc = re.search(r"^desc:\s*(.+)$", raw, re.M).group(1).strip()
        entries = cats.get(name, [])
        orphan = [t for t in split_topics(desc) if not covered(t, entries)]
        if orphan:
            n += len(orphan)
            w("【%s】desc 提到但库内没有对应条目：%s" % (name, "、".join(orphan)))

    w("\n孤题 %d 处" % n)
    if not n:
        w("全部对得上。")

    text = "\n".join(out)
    print(text)
    with open(os.path.join(ROOT, "_tools", "desc_audit.txt"), "w", encoding="utf-8") as f:
        f.write(text)
    return 0


if __name__ == "__main__":
    sys.exit(main())
