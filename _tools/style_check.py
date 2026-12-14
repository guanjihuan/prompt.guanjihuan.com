# -*- coding: utf-8 -*-
"""体例校验器：按 docs/philosophy.md 的五条标准 + 委托类第六条，逐条检查条目。

给「写新条目」用：把候选条目的标题、正文、简洁表达填进来，逐条过一遍。
与 style_audit.py 的分工：style_audit 面向全库找硬伤，本脚本面向单条新稿，
在提交前就把长度、句长、句法、空泛词、判据先行这几处挑出来。
"""
import re
import sys

# ---------------------------------------------------------------- 体例常量

TITLE_MIN, TITLE_MAX = 6, 12
BODY_MIN, BODY_MAX = 65, 100          # docs/philosophy.md：正文总长 65~100 字
SENT_MAX = 54                          # 单句不超过 55 字
SHORT_MIN, SHORT_MAX = 15, 40          # 简洁表达实测 17~38 字，留一点余量
DUNHAO_MAX = 4                         # 顿号连排不超过 4 项

# 交付动词：第 3 句要说清交付什么
DELIVER = re.compile(
    r"(交付|保存|输出|生成|给出|写|产出|导出|提交|返回|列|整理|提供|打印|编译|存档|归档|建|做|画|检查|修复|优化|审查|核对|对比|统计|分析|解释|讲解|设计|实现|重构|部署|配置)")

# 空泛词：philosophy.md 点名禁止的几类；带「性」的复合词不算
EMPTY_WORDS = re.compile(r"(全面|深入|高效|完善|优化)(?!性)")

# 目的性铺垫：把目的写在做法前面
PURPOSE_PAD = re.compile(r"^(为了|以便|便于|从而|使得)")

# 判据先行的两个信号：时间锚 + 不放宽
PRIOR = re.compile(r"(事先|开工前|事前|预先|之前定|先定)")
NO_SLACK = re.compile(r"(不放宽|不临时换|不因|不因结果|不改变判据|不另换|不放宽判据)")

# 委托类条目：标题命中这些词就要过判据先行这一条
DELEGATE = re.compile(r"(验收|复核|复审|评估|批准|授权|复现|判定|核验|核查|抽查|验收)")


def clen(s):
    """句子长度不计标点，与 style_audit.py 的口径一致。"""
    return len(re.sub(r"[，、；：,;:]", "", s))


def sents(b):
    return [s for s in re.split(r"[。！？\n]", b) if s.strip()]


def check(title, body, short, tags, delegated=None):
    """检查一条候选条目，返回 [(级别, 说明)]，级别有 error 与 warn。"""
    out = []
    if not (TITLE_MIN <= len(title) <= TITLE_MAX):
        out.append(("error", "标题 %d 字，应在 %d~%d 字" % (len(title), TITLE_MIN, TITLE_MAX)))
    if not body.strip():
        out.append(("error", "正文为空"))
        return out
    if "\n" in body.strip():
        out.append(("error", "正文不是一个自然段"))
    n = len(body.strip())
    if n < BODY_MIN:
        out.append(("warn", "正文 %d 字，短于 %d 字，信息可能不足" % (n, BODY_MIN)))
    elif n > BODY_MAX:
        out.append(("error", "正文 %d 字，超过 %d 字" % (n, BODY_MAX)))

    ss = sents(body)
    for s in ss:
        if clen(s) > SENT_MAX:
            out.append(("error", "单句 %d 字（%s…），超过 %d 字" % (clen(s), s[:14], SENT_MAX)))
    if not (2 <= len(ss) <= 4):
        out.append(("warn", "正文 %d 句，体例是 2~4 句（通常 3 句）" % len(ss)))

    runs = re.findall(r"(?:[一-龥]{2,4}、){4,}[一-龥]{2,4}", body)
    if runs:
        out.append(("error", "顿号连排超过 4 项：%s" % runs[0]))

    if not DELIVER.search(body):
        out.append(("error", "没说清要交付什么"))
    m = EMPTY_WORDS.search(body)
    if m:
        out.append(("warn", "空泛词「%s」" % m.group(1)))
    if PURPOSE_PAD.match(body.strip()):
        out.append(("warn", "第 1 句是目的性铺垫"))

    tcore = re.sub(r"[^一-鿿]", "", title)
    fcore = re.sub(r"[^一-鿿]", "", ss[0])
    if tcore and fcore and all(c in fcore for c in tcore) and len(fcore) - len(tcore) <= 3:
        out.append(("error", "第 1 句只是标题复述"))

    if not short or not short.strip():
        out.append(("error", "缺简洁表达"))
    else:
        sl = len(short)
        if sl > SHORT_MAX:
            out.append(("error", "简洁表达 %d 字，超过 %d 字" % (sl, SHORT_MAX)))
        elif sl < SHORT_MIN:
            out.append(("warn", "简洁表达 %d 字，短于 %d 字" % (sl, SHORT_MIN)))
        if sl >= n:
            out.append(("error", "简洁表达不短于正文"))

    if not (2 <= len(tags) <= 3):
        out.append(("error", "标签 %d 个，应为 2~3 个" % len(tags)))

    if delegated is None:
        delegated = bool(DELEGATE.search(title))
    if delegated:
        if not PRIOR.search(body):
            out.append(("warn", "委托类条目：缺判据先行的开工前时间锚（事先/开工前）"))
        if not NO_SLACK.search(body):
            out.append(("warn", "委托类条目：缺看到结果后不放宽判据的措辞"))
    return out


def main(argv):
    """命令行用法：python style_check.py <title> <body> <short> <tags>"""
    if len(argv) < 5:
        print(__doc__)
        print("用法：python style_check.py <标题> <正文> <简洁表达> <标签1,标签2>")
        return 2
    title, body, short = argv[1], argv[2], argv[3]
    tags = [t for t in argv[4].split(",") if t.strip()]
    issues = check(title, body, short, tags)
    if not issues:
        print("OK  %s（正文 %d 字 / 简洁 %d 字）" % (title, len(body), len(short)))
        return 0
    for level, msg in issues:
        print("%-5s %s" % (level, msg))
    return 1 if any(lv == "error" for lv, _ in issues) else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
