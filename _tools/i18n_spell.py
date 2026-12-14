# -*- coding: utf-8 -*-
"""英文译文的拼写统一：全库统一用美式拼写。

同一个概念在库里出现两种拼写（judgement / judgment、colour / color），
读者会当成两个词；站点支持按标签与关键词筛选，写法混着也不利于检索。
这个脚本只改 src/i18n/en/*.json 里的英文字符串，不动中文、不动结构、
不动文件排版；替换保留原有大小写（句首的 Judgement 仍是大写）。

用法：
    python _tools/i18n_spell.py            # 统一写回
    python _tools/i18n_spell.py --check    # 只报差异，不写文件
"""

import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# 英式 -> 美式。只收「两种拼写都存在、语义相同」的词。
BRITISH = {
    "judgement": "judgment",
    "judgements": "judgments",
    "colour": "color",
    "colours": "colors",
    "coloured": "colored",
    "defence": "defense",
    "offence": "offense",
    "pretence": "pretense",
    "licence": "license",
    "licences": "licenses",
    "analyse": "analyze",
    "analysed": "analyzed",
    "analysing": "analyzing",
    "labour": "labor",
    "labours": "labors",
    "behaviour": "behavior",
    "behaviours": "behaviors",
    "grey": "gray",
    "rigour": "rigor",
    "organise": "organize",
    "organised": "organized",
    "organises": "organizes",
    "organisation": "organization",
    "organisations": "organizations",
    "summarise": "summarize",
    "summarised": "summarized",
    "artefact": "artifact",
    "artefacts": "artifacts",
    "centre": "center",
    "centres": "centers",
    "favourite": "favorite",
    "favourites": "favorites",
    "favour": "favor",
    "recognise": "recognize",
    "recognised": "recognized",
    "realise": "realize",
    "realised": "realized",
    "apologise": "apologize",
    "specialise": "specialize",
    "prioritise": "prioritize",
    "utilise": "utilize",
    "minimise": "minimize",
    "maximise": "maximize",
    "emphasise": "emphasize",
    "standardise": "standardize",
    "standardised": "standardized",
    "categorise": "categorize",
    "visualise": "visualize",
    "synchronise": "synchronize",
    "normalise": "normalize",
    "optimise": "optimize",
    "optimised": "optimized",
    "customise": "customize",
    "customised": "customized",
    "authorise": "authorize",
    "authorised": "authorized",
    "practise": "practice",
    "programme": "program",
    "metre": "meter",
    "litre": "liter",
    "fibre": "fiber",
    "modelling": "modeling",
    "modelled": "modeled",
    "cancelled": "canceled",
    "labelled": "labeled",
    "travelling": "traveling",
    "traveller": "traveler",
    "enquiry": "inquiry",
    "jewellery": "jewelry",
    "manoeuvre": "maneuver",
    "aeroplane": "airplane",
    "tyre": "tire",
    "kerb": "curb",
    "plough": "plow",
    "catalogue": "catalog",
    "storey": "story",
    "sceptical": "skeptical",
    "sceptic": "skeptic",
    "mould": "mold",
    "sulphur": "sulfur",
    "aluminium": "aluminum",
    "cheque": "check",
    "counsellor": "counselor",
    "marvellous": "marvelous",
    "signalled": "signaled",
    "fuelled": "fueled",
    "totalled": "totaled",
    "enrol": "enroll",
    "instalment": "installment",
    "skilful": "skillful",
    "wilful": "willful",
}


def swap(match, amer):
    """保留原有的大小写形态。"""
    word = match.group(0)
    if word.isupper():
        return amer.upper()
    if word[:1].isupper():
        return amer[:1].upper() + amer[1:]
    return amer


def main():
    check_only = "--check" in sys.argv
    en_dir = os.path.join(ROOT, "src", "i18n", "en")
    total = 0
    for fname in sorted(os.listdir(en_dir)):
        if not fname.endswith(".json"):
            continue
        path = os.path.join(en_dir, fname)
        with open(path, "r", encoding="utf-8", newline="") as fh:
            raw = fh.read()
        new_raw = raw
        hits = []
        for brit, amer in sorted(BRITISH.items()):
            pattern = re.compile(r"\b%s\b" % re.escape(brit), re.I)
            n = len(pattern.findall(new_raw))
            if not n:
                continue
            hits.append((brit, amer, n))
            new_raw = pattern.sub(lambda m: swap(m, amer), new_raw)
        if new_raw == raw:
            continue
        total += sum(n for _, _, n in hits)
        summary = ", ".join("%s->%s x%d" % h for h in hits)
        if check_only:
            print("%s: %s" % (fname, summary))
        else:
            with open(path, "w", encoding="utf-8", newline="") as fh:
                fh.write(new_raw)
            print("%s: 已统一 %s" % (fname, summary))
    print("合计替换 %d 处" % total)
    return 0


if __name__ == "__main__":
    sys.exit(main())
