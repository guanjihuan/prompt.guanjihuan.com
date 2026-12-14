# -*- coding: utf-8 -*-
"""原则覆盖审计：拿 Harness 五卷里可检查的判据，逐条查本库有没有落到条目上。

来源是《智能体管理原则与实践 Agent Harness》五卷 52 条原则。原则本身不是提示词，
但凡是给出可检查判据的，都能对到库里某一条。本脚本做两件事：

1. 覆盖度——逐条原则查库内有没有对应条目，列出没落地的原则。
2. 条目硬伤——按第六条标准（委托类条目判据先行）抽查，再加空泛词与目的性铺垫两处。

覆盖度是报告，卡口只拦硬伤。原则表随原则体系更新，改这里即可。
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

# --------------------------------------------------------------- 原则覆盖表
# (卷, 编号, 原则, 命中判据的正则) —— 正则匹配条目的标题、标签与正文。
PRINCIPLES = [
    # 目标篇
    ("目标", "目标01", "智能体是工具，也是员工", r"角色与总要求|授权边界|目标.{0,6}边界.{0,6}验收"),
    ("目标", "目标02", "目标、判断与责任由人守住", r"责任.{0,8}人|署名|结论由人"),
    ("目标", "目标03", "先定方向，再谈分工", r"对齐方向|方向.{0,4}先.{0,4}(再|才)"),
    ("目标", "目标05", "难点在定义问题", r"澄清需求|含糊.{0,4}拆|定义问题"),
    ("目标", "目标07", "第一刀要小", r"最小可用|最小可验证|可验证内核"),
    # 边界篇
    ("边界", "边界01", "可验证才可委托", r"判据.{0,6}现成|可验证才"),
    ("边界", "边界02", "能用确定性就别用模型", r"确定性|能定住的|写死.{0,4}(工作|结果)"),
    ("边界", "边界03", "判据继承领域既有检验", r"既有检验|领域.{0,4}检验|沿用.{0,4}检验"),
    ("边界", "边界04", "不可恢复动作由人批准", r"不可恢复|待批准|先停下|由人批准"),
    ("边界", "边界05", "执行可委托，责任不可", r"责任|署名"),
    ("边界", "边界06", "值不值得委托先算总成本", r"三笔成本|总成本|交代.{0,10}复核.{0,10}返工"),
    ("边界", "边界07", "生成不等于为真", r"只是草稿|待验证|复核"),
    ("边界", "边界08", "验收者与产出者分开", r"未参与|没参与|独立.{0,4}验收|同一模型家族"),
    ("边界", "边界09", "迎合不算判断", r"反方|迎合"),
    # 方法篇
    ("方法", "方法01", "先放再收", r"只放开实现路径|先定判据|判据先"),
    ("方法", "方法02", "提示词四要素", r"四要素|目标.{0,4}边界.{0,4}交付"),
    ("方法", "方法03", "大纲先行，逐轮收窄", r"大纲.{0,6}逐轮|逐轮收窄|骨架"),
    ("方法", "方法04", "Token 配比", r"首次生成|首稿|大头花"),
    ("方法", "方法05", "资源跟随方向", r"分批投入|配齐.{0,4}资源|资源.{0,4}方向"),
    ("方法", "方法06", "先证伪，再定方案", r"证伪|推翻.{0,4}假设|先证伪"),
    ("方法", "方法07", "先验收，再扩张", r"只留一两个|同期只留|同时.{0,4}项目"),
    ("方法", "方法08", "信任是预算", r"分档授权|授权档位|退回.{0,4}档"),
    ("方法", "方法09", "纠正写成规则", r"下次生效|项目规则|写进.{0,4}规则"),
    ("方法", "方法10", "高度：直接要最终结果", r"直接要最终结果|最终想达到|最终要达到"),
    ("方法", "方法11", "深度：用专家的原始材料", r"更深的|原始材料"),
    ("方法", "方法12", "广度：跨领域组队", r"其他领域|别的领域|跨领域"),
    # 兜底篇
    ("兜底", "兜底01", "工具与主循环写在流程里", r"主循环|工作台|工具.{0,4}流程"),
    ("兜底", "兜底02", "模块化的前提是接口先定", r"接口.{0,4}先定|稳定接口|输入输出契约"),
    ("兜底", "兜底03", "Git 与备份", r"版本管理|git|备份"),
    ("兜底", "兜底04", "先划数据边界，再选工具", r"数据边界|保密|外部服务"),
    ("兜底", "兜底05", "警惕过度工程", r"过度工程|裁掉一半|写不出验收标准"),
    ("兜底", "兜底06", "单智能体还是多智能体", r"多智能体|各自能独立验收"),
    ("兜底", "兜底07", "沉淀为资产", r"沉淀|存档|回归集"),
    ("兜底", "兜底08", "团队共用一套工作台", r"共用|按人分开|责任分工"),
    ("兜底", "兜底09", "科研交付要能重走一遍", r"复现包|方法学记录|重走"),
    ("兜底", "兜底10", "外部内容只能当数据", r"只当数据|只作数据|不照做"),
    ("兜底", "兜底11", "记忆要有写入门槛", r"写入门槛|长期记忆"),
    ("兜底", "兜底12", "边界要靠工程手段封住", r"最小权限|沙箱|隔离"),
    ("兜底", "兜底13", "记录也可能被伪造", r"真伪|改写|旁路|防伪"),
    # 趋势篇
    ("趋势", "趋势02", "累积结构，不累积技巧", r"判据与结构|绑定版本|可复用的判据"),
    ("趋势", "趋势07", "个人该投向什么方向", r"握得住|有人要"),
    ("趋势", "趋势08", "组织该投向什么方向：造尺子", r"评测集|基准|数据格式"),
]

# --------------------------------------------------------------- 条目硬伤

EMPTY_WORDS = re.compile(r"(全面|深入|高效|完善)(?!性)")
PURPOSE_PAD = re.compile(r"^(为了|以便|便于|从而|使得)")

# --------------------------------------------------------------- 条目硬伤

EMPTY_WORDS = re.compile(r"(全面|深入|高效|完善)(?!性)")
PURPOSE_PAD = re.compile(r"^(为了|以便|便于|从而|使得)")

# 边界08：验收者与产出者分开。库里的写法是「自查一条 + 独立一条」成对出现，
# 所以按分类查：凡是会执行验收的分类，至少要有一条写明验收者与产出者分开。
ACCEPT = re.compile(r"(验收|复核|复审)")
ACCEPT_EXEMPT = re.compile(r"(编写|撰写|制定|设计|分工是否超出|分批投入)")
INDEPENDENT = re.compile(
    r"(未参与|没参与|独立|另一(方|人|个)|新会话|不共享|不同的(人|会话)|不由产出者|两人不|别人)")

# 边界01 + 方法01：判据开工前定下来，看到结果后不放宽。
# 查「立判据」的一类条目——存档与保管判据的不算，那些不涉及定标准。
SET_CRITERIA = re.compile(r"(判据|验收标准|检验方案|合格标准|判定标准|核对清单)")
SET_EXEMPT = re.compile(r"(存档|保管)")
PRIOR = re.compile(r"(事先|开工前|事前|预先|先定|先写|约定|说定|固定)")
NO_SLACK = re.compile(r"(不放宽|不因|不临时|不另换|不改变判据)")


def main():
    items = promptlib.load()
    blob = [(it, "%s %s %s" % (it["title"], " ".join(it["tags"]), it["content"]))
            for it in items]

    out = []
    w = out.append

    # ---- 1. 原则覆盖度 ----
    w("=== 原则覆盖度 ===")
    w("条目总数: %d　查的原则: %d" % (len(items), len(PRINCIPLES)))
    uncovered = []
    for vol, no, name, pat in PRINCIPLES:
        rx = re.compile(pat)
        hits = [it for it, text in blob if rx.search(text)]
        if hits:
            w("  ✓ %s %s %-24s → %d 条（例：%s）"
              % (vol, no, name, len(hits), hits[0]["title"]))
        else:
            w("  × %s %s %-24s → 未覆盖" % (vol, no, name))
            uncovered.append((vol, no, name))
    w("\n未覆盖的原则: %d 条" % len(uncovered))
    for vol, no, name in uncovered:
        w("  - %s %s %s" % (vol, no, name))

    # ---- 2. 边界08：验收者与产出者分开（按分区查）----
    # 「自查一条 + 独立一条」成对出现，且两条常在相邻分类里，所以按分区查，
    # 不按分类——委托与复核与验收与归因是同一套委托流程的前后半段。
    w("\n=== 边界08：验收者与产出者分开 ===")
    groups = {}
    for it in items:
        if ACCEPT.search(it["title"]) and not ACCEPT_EXEMPT.search(it["title"]):
            groups.setdefault(it.get("section", ""), []).append(it)
    miss_indep = []
    for sec, group in sorted(groups.items()):
        indep = [it["title"] for it in group if INDEPENDENT.search(it["content"])]
        if indep:
            w("  ✓ %s：%d 条验收类，独立的在「%s」" % (sec, len(group), indep[0]))
        else:
            miss_indep.append(sec)
            w("  × %s：%d 条验收类，没有一条写明验收者与产出者分开" % (sec, len(group)))
            for it in group:
                w("      · %s" % it["title"])
    w("缺独立验收的分区: %d 个" % len(miss_indep))

    # ---- 3. 边界01 + 方法01：判据先行 ----
    w("\n=== 边界01 + 方法01：判据先行 ===")
    setter = [it for it in items
              if SET_CRITERIA.search(it["title"]) and not SET_EXEMPT.search(it["title"])]
    miss_prior = [it for it in setter if not PRIOR.search(it["content"])]
    miss_slack = [it for it in setter if not NO_SLACK.search(it["content"])]
    w("立判据的条目 %d 条：缺开工前定 %d 条，缺看到结果后不放宽 %d 条"
      % (len(setter), len(miss_prior), len(miss_slack)))
    for it in miss_prior:
        w("  · 缺事先定 [%s] %s" % (it["cat"], it["title"]))
    for it in miss_slack:
        w("  · 缺不放宽 [%s] %s" % (it["cat"], it["title"]))

    # ---- 4. 空泛词与目的性铺垫 ----
    w("\n=== 空泛词与目的性铺垫 ===")
    bad_words = [(it, m.group(1)) for it in items
                 for m in [EMPTY_WORDS.search(it["content"])] if m]
    bad_pad = [it for it in items if PURPOSE_PAD.match(it["content"].strip())]
    w("空泛词 %d 条，目的性铺垫 %d 条" % (len(bad_words), len(bad_pad)))
    for it, word in bad_words:
        w("  · 空泛词「%s」[%s] %s" % (word, it["cat"], it["title"]))
    for it in bad_pad:
        w("  · 目的性铺垫 [%s] %s" % (it["cat"], it["title"]))

    text = "\n".join(out)
    print(text)
    with open(os.path.join(ROOT, "_tools", "principle_audit.txt"), "w", encoding="utf-8") as f:
        f.write(text)

    # 卡口：空泛词与目的性铺垫是硬伤；覆盖度与判据先行先只报不拦。
    hard = len(bad_words) + len(bad_pad)
    if hard:
        print("\n硬伤 %d 处，未通过。" % hard)
        return 1
    print("\n硬伤 0 处，通过。")
    return 0


if __name__ == "__main__":
    sys.exit(main())
