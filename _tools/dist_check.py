# -*- coding: utf-8 -*-
"""产物自检：dist/index.html 引用的静态资源哈希是否与 dist/assets 里的实际文件一致。

dist 是部署产物，必须与 src 同步提交。改完 src 却忘了重建 dist（或重建时
src 还在改动中），就会留下「引用旧哈希」的混版——页面能开，但换了新样式。

还要能查出「提交的那份产物不是这次构建出来的」：把新构建输出到别处，
用 --fresh 指过去，两边逐文件比对。CI 里先比后建，才查得出过期产物。

用法：
    python _tools/dist_check.py                       # 检查 dist/（默认）
    python _tools/dist_check.py --dist <目录>
    python _tools/dist_check.py --fresh <目录>        # 再与该目录的新构建比对

退出码：0 一致；1 有不一致或文件缺失。
"""
import hashlib
import os
import re
import sys

# 让中文输出在 Git Bash / Windows Terminal / VSCode 终端里正常显示
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from console_utf8 import use_utf8_console
use_utf8_console()

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
# 页面里带版本号的资源引用有三种写法：
#   assets/style.css?v=…        子目录里写成 ../assets/style.css?v=…
#   /assets/favicon.ico?v=…      根路径
#   https://prompt.guanjihuan.com/en/og.png?v=…   分享卡片里的绝对地址
# 早先只认第一种，英文档自己的预览图（en/og.png）根本没被查过。
REF_RE = re.compile(
    r"(?:https://prompt\.guanjihuan\.com/)?"
    r"((?:[a-z0-9\-]+/)*[\w.\-]+\.(?:js|css|png|svg|jpg|jpeg|webp|ico|woff2?))\?v=([a-f0-9]+)"
)
# 所有本地链接与资源引用（带不带版本号都查一遍，别漏掉没版本号的写法）
LINK_RE = re.compile(r'(?:src|href)="([^"]+)"')


def resolve(dist, page, rel):
    """把页面里的一条引用落到 dist 里的实际路径。

    page 是引用它的那个页面在 dist 里的相对路径（子目录页是 en/index.html），
    相对引用（../assets/…）要相对这个页面算，不是相对 dist 根。
    """
    rel = rel.split("?")[0].split("#")[0]
    if not rel:
        return None
    if rel.startswith("/"):
        return os.path.join(dist, rel.lstrip("/"))
    base = os.path.dirname(os.path.join(dist, page))
    return os.path.normpath(os.path.join(base, rel))
# 构建日期写进页面与站点地图里，比新旧产物时要抹掉，否则换一天就判为不一致。
DATE_RE = re.compile(r'"updated":"\d{4}-\d{2}-\d{2}"')
LASTMOD_RE = re.compile(r"<lastmod>\d{4}-\d{2}-\d{2}</lastmod>")
# 图片按本机环境生成（og.png 按本机字体重画，图标按本机 Pillow 缩放），
# 跨机器逐字节必然不同，比对时只看在不在，不比内容。
IMAGE_EXT = (".png", ".ico")


def _read_text(path):
    """取文件内容并抹掉构建日期，返回可比对的文本。"""
    with open(path, encoding="utf-8", newline="") as fh:
        text = fh.read()
    text = DATE_RE.sub('"updated":"<date>"', text)
    return LASTMOD_RE.sub("<lastmod><date></lastmod>", text)


def _tree(root):
    """目录下所有文件的相对路径（统一用 / 分隔）。"""
    out = set()
    for dirpath, _dirs, files in os.walk(root):
        for name in files:
            rel = os.path.relpath(os.path.join(dirpath, name), root)
            out.add(rel.replace("\\", "/"))
    return out


def compare_fresh(dist, fresh):
    """提交版产物与新构建逐文件比对：提交的这份是不是这次构建出来的。

    只比对文本产物，图片按本机环境生成，跨机器必然不同，只看在不在。
    """
    have, want = _tree(dist), _tree(fresh)
    problems = []
    for rel in sorted(have - want):
        problems.append((rel, "提交版里有，新构建里没有（该删）"))
    for rel in sorted(want - have):
        problems.append((rel, "新构建里有，提交版里没有（忘了提交）"))
    images = 0
    for rel in sorted(have & want):
        if rel.lower().endswith(IMAGE_EXT):
            images += 1
            continue
        try:
            same = _read_text(os.path.join(dist, rel)) == _read_text(os.path.join(fresh, rel))
        except UnicodeDecodeError:
            problems.append((rel, "不是文本产物，无法比对"))
            continue
        if not same:
            problems.append((rel, "内容与新构建不一致（产物是旧的？）"))
    print("[dist-check] 与新构建比对：%d 个文本文件，%s（图片 %d 个只比对有无）"
          % (len(have & want) - images, "完全一致" if not problems else "有 %d 处不一致" % len(problems),
             images))
    for name, why in problems:
        print("  ✗ %-22s %s" % (name, why))
    if problems:
        print("[dist-check] 跑一次 python build.py 把产物更新后再提交")
    return problems


def check_og_counts(dist):
    """预览图（og.png）上印的条数要与库里的真实条数一致。"""
    import build as site_build
    from _tools import make_assets
    errors = []
    categories, sections = site_build.collect(errors)
    want = {"total": str(sum(len(c["prompts"]) for c in categories)),
            "cats": str(len(categories)), "sections": str(len(sections))}
    problems = []
    for rel in ("assets/og.png", os.path.join("en", "og.png")):
        path = os.path.join(dist, rel)
        if not os.path.exists(path):
            problems.append((rel, "文件缺失"))
            continue
        meta = make_assets.read_og_counts(path)
        if not meta:
            problems.append((rel, "图里没有记统计数字，查不出是不是当前的"))
            continue
        for key, value in want.items():
            if meta.get(key) != value:
                problems.append((rel, "图上是 %s，当前库里是 %s（预览图是旧的？）"
                                 % (meta.get(key), value)))
    print("[dist-check] 预览图统计：%s"
          % ("与库一致" if not problems else "有 %d 处对不上" % len(problems)))
    for rel, why in problems:
        print("  ✗ %-22s %s" % (rel, why))
    if problems:
        print("[dist-check] 装上 Pillow（pip install pillow）重新构建即可")
    return problems


def main():
    dist = os.path.join(ROOT, "dist")
    if "--dist" in sys.argv:
        i = sys.argv.index("--dist")
        if i + 1 >= len(sys.argv):
            print("[dist-check] --dist 需要一个目录参数")
            return 1
        dist = os.path.abspath(sys.argv[i + 1])

    fresh = None
    if "--fresh" in sys.argv:
        i = sys.argv.index("--fresh")
        if i + 1 >= len(sys.argv):
            print("[dist-check] --fresh 需要一个目录参数")
            return 1
        fresh = os.path.abspath(sys.argv[i + 1])
        if not os.path.isdir(fresh):
            print("[dist-check] --fresh 指向的目录不存在：%s" % fresh)
            return 1

    # 三档语言各一份页面，引用的资源是同一套：逐页核对，
    # 免得子目录那两份页面留着旧哈希而根目录那页是新的。
    pages = ("index.html", os.path.join("en", "index.html"), os.path.join("zh-en", "index.html"),
             "404.html")
    bad = []
    total_refs = 0
    for page in pages:
        index = os.path.join(dist, page)
        if not os.path.exists(index):
            print("[dist-check] 找不到 %s，先跑 python build.py" % index)
            return 1
        html = open(index, encoding="utf-8").read()
        refs = sorted(set(REF_RE.findall(html)))
        if not refs and page == "index.html":
            print("[dist-check] %s 里没有静态资源引用，检查是否解析失败" % page)
            return 1
        total_refs += len(refs)
        for name, ver in refs:
            # REF_RE 抓到的路径已经相对 dist 根（assets/…、en/og.png）
            path = os.path.join(dist, name.replace("/", os.sep))
            if not os.path.exists(path):
                bad.append((name, ver, "文件缺失（%s）" % page))
                continue
            actual = hashlib.sha1(open(path, "rb").read()).hexdigest()[:8]
            if actual != ver:
                bad.append((name, ver, "实际 %s（%s）" % (actual, page)))

        # 所有本地引用（带不带版本号都查）都要在产物里真的存在：
        # 版本号那轮只覆盖带 ?v= 的写法，没版本号的写法没人管。
        for ref in sorted(set(LINK_RE.findall(html))):
            if ref.startswith(("http://", "https://", "data:", "mailto:", "javascript:", "#")):
                continue
            target = resolve(dist, page, ref)
            if not target:
                continue
            if ref.split("?")[0].split("#")[0].endswith("/"):
                target = os.path.join(target, "index.html")
            if not os.path.exists(target):
                bad.append((ref, "-", "引用指向的文件不在产物里（%s）" % page))

    print("[dist-check] 引用 %d 个资源，%s"
          % (total_refs, "全部一致" if not bad else "有 %d 处不一致" % len(bad)))
    for name, ver, why in bad:
        print("  ✗ %-14s 引用 %s / %s" % (name, ver, why))
    if bad:
        print("[dist-check] 重建 dist 时要确保用的是将要提交的那份 src")

    # dist/assets 里的脚本与样式必须是 src/assets 的逐字节副本：
    # 「改了 src 却忘了重建 dist」留下的旧文件，只看引用哈希是查不出来的
    # （index.html 会连着旧哈希一起引用旧文件，自洽但过期）。
    # 只比对 js 与 css：og.png 是构建时按本机字体重画的，跨机器必然不同，
    # index.html 与 404.html 里注入了资源哈希与构建日期，本来就不逐字节相同。
    src_assets = os.path.join(ROOT, "src", "assets")
    stale = []
    for name in sorted(os.listdir(src_assets)):
        if not name.endswith((".js", ".css")):
            continue
        src_path = os.path.join(src_assets, name)
        dist_path = os.path.join(dist, "assets", name)
        if not os.path.exists(dist_path):
            stale.append((name, "产物里没有这个文件"))
            continue
        if open(src_path, "rb").read() != open(dist_path, "rb").read():
            stale.append((name, "内容与 src 不一致（忘了重建？）"))
    print("[dist-check] 静态资源 %d 个，%s"
          % (len([n for n in os.listdir(src_assets) if n.endswith((".js", ".css"))]),
             "与 src 一致" if not stale else "有 %d 个没同步" % len(stale)))
    for name, why in stale:
        print("  ✗ %-14s %s" % (name, why))
    if stale:
        print("[dist-check] 跑一次 python build.py 再提交 dist/")

    # 预览图上印的条数要跟库里一致：缺 Pillow 时构建会沿用旧图，
    # 那张图上的数字就是错的，而分享卡片上看不出异样。
    og_problems = check_og_counts(dist)

    # 与新构建比对：提交的那份产物是不是这次构建出来的。
    # 这一步要放在构建之前跑，否则构建会把过期产物覆盖掉，查不出来。
    fresh_problems = []
    if fresh:
        fresh_problems = compare_fresh(dist, fresh)

    return 1 if (bad or stale or fresh_problems or og_problems) else 0


if __name__ == "__main__":
    sys.exit(main())
