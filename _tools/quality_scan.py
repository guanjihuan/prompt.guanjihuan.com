# -*- coding: utf-8 -*-
"""质量扫描：找「表述抽象、回指上文、前置条件当需求、简洁表达不是指令」这几类问题。

与 style_audit.py 的分工：style_audit 管硬指标（长度、句长、交付动词），
本脚本管读起来是否像一段可以直接粘贴的需求——这层只能靠模式匹配初筛，再人工定夺。
"""
import re
import glob
import sys
from pathlib import Path

# 第 1 句是「前提/条件」而不是「需求」的信号
PRECOND = re.compile(r"^(只有|如果|当|在.{0,12}(前提|情况下|之后)前|对于)")

# 回指上文 / 要用户自己补的词（只收真占位符，「待补测试」「自行判断」这类是动作，不算）
BACKREF = re.compile(
    r"(相关文件|相关(代码|文档|部分|内容|资料)|上述|前述|上文|本(文件|文档|项目|仓库|代码库)"
    r"|该(文件|模块|系统|目录)|这些(文件|内容|结果)|这个(文件|模块)|待填|填空|酌情|视情况"
    r"|XXX|xxx|〈|〈|(?<!进度)占位(?!符|图|区|值))"
)

# 简洁表达写成「对提示词的描述」而不是「可粘贴的指令」
DESC_META = re.compile(r"(这条提示词|本提示词|这个提示词|上述提示词|该提示词)")

# 抽象/行业黑话，出现即提示人工确认（「对齐字段」「对齐协议」是实义，不算）
ABSTRACT = re.compile(
    r"(底层逻辑|方法论|范式|抓手|闭环|颗粒度|赋能|心智|生态位|势能|复利|拉通"
    r"|体系化|抽象层|顶层设计|端到端|全链路|势能|沉淀为|打法|组合拳)"
)

# 口语/含糊动词，换成具体动作更好
VAGUE_VERB = re.compile(r"(处理一下|做一下|弄一下|搞一下|优化一下|完善一下|调整一下|看看|检查一下|改改)")

# 同一句里重复的实词
DUP = re.compile(r"([一-鿿]{2,4})\1")


def parse(path):
    text = Path(path).read_text(encoding="utf-8")
    blocks = re.split(r"\n## ", text)
    out = []
    for b in blocks[1:]:
        lines = b.split("\n")
        title = lines[0].strip()
        pid = short = tags = None
        body = ""
        for ln in lines[1:]:
            if ln.startswith("<!-- id:"):
                pid = ln.split(":", 1)[1].replace("-->", "").strip()
            elif ln.startswith("<!-- t:"):
                tags = ln.split(":", 1)[1].replace("-->", "").strip()
            elif ln.startswith("<!-- s:"):
                short = ln.split(":", 1)[1].replace("-->", "").strip()
            elif ln.strip() and not ln.startswith("<!--"):
                body = ln.strip()
        out.append((title, pid, tags, short, body))
    return out


def sentences(body):
    return [s for s in re.split(r"[。！？]", body) if s.strip()]


def scan(files):
    findings = []
    for f in files:
        for title, pid, tags, short, body in parse(f):
            ss = sentences(body)
            if not ss:
                continue
            first = ss[0]
            if PRECOND.match(first):
                findings.append((f, pid, title, "首句是前提而非需求", first))
            m = BACKREF.search(body)
            if m:
                findings.append((f, pid, title, "回指上文或要用户填空", m.group(0)))
            m = ABSTRACT.search(body)
            if m:
                findings.append((f, pid, title, "抽象或黑话", m.group(0)))
            m = VAGUE_VERB.search(body)
            if m:
                findings.append((f, pid, title, "含糊动词", m.group(0)))
            if short and DESC_META.search(short):
                findings.append((f, pid, title, "简洁表达在描述提示词", m.group(0) if m else short))
            for s in ss:
                d = DUP.search(s)
                if d:
                    findings.append((f, pid, title, "句内重复词", d.group(0)))
    return findings


def main(argv):
    pats = argv[1:] or ["src/prompts/*.md"]
    files = []
    for p in pats:
        files.extend(sorted(glob.glob(p)))
    findings = scan(files)
    buckets = {}
    for f, pid, title, kind, detail in findings:
        buckets.setdefault(kind, []).append((f, pid, title, detail))
    total = 0
    for kind, items in sorted(buckets.items(), key=lambda kv: -len(kv[1])):
        print("\n=== %s （%d 条）===" % (kind, len(items)))
        for f, pid, title, detail in items:
            print("  %-28s %-24s %s → %s" % (f, pid, title, detail))
        total += len(items)
    print("\n合计 %d 处（覆盖 %d 个文件）" % (total, len(set(x[0] for x in findings))))
    # 与其余审计脚本一致：查出了问题就返回非 0，
    # 否则这个脚本只能给人看，挡不住任何东西。
    return 1 if total else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
