# -*- coding: utf-8 -*-
"""生成站点用到的图片资源（分享预览图与桌面图标）。

产物写进 src/assets/，构建时由 build.py 一并拷贝到 dist/assets/：
- src/assets/og.png        1200×630，社交平台分享预览图（程序绘制）
- src/assets/icon-180.png  180×180，apple-touch-icon（从根目录 icon.jpg 缩放）
- src/assets/favicon.ico   16/32/48 三档，浏览器标签页图标（同上）

用法：python _tools/make_assets.py
依赖：Pillow（缺失时提示安装后重试）；根目录需有 icon.jpg
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from console_utf8 import use_utf8_console

use_utf8_console()

try:
    from PIL import Image, ImageDraw, ImageFont
    HAVE_PILLOW = True
except ImportError:
    # 这里不能直接退出：build.py 会 import 本模块来画预览图，
    # 缺 Pillow 时应当让它回退到静态图，而不是把整个构建带崩。
    HAVE_PILLOW = False

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ASSETS = os.path.join(ROOT, "src", "assets")

BG = (17, 17, 17)
CARD = (26, 26, 30)
ACCENT = (124, 108, 242)
TEXT = (245, 246, 248)
MUTED = (166, 170, 180)
# Windows 自带微软雅黑；非 Windows 环境改用 Pillow 默认字体
FONT_REG = r"C:\Windows\Fonts\msyh.ttc"
FONT_BOLD = r"C:\Windows\Fonts\msyhbd.ttc"

# 字体候选：按顺序取第一个存在的。中文要靠 msyh 才能正常显示，
# 别的平台若没有中文字体，就退回 Pillow 自带字体（字形会不同，但不至于画不出来）。
FONT_CANDIDATES_REG = [FONT_REG, "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
                       "/System/Library/Fonts/Helvetica.ttc"]
FONT_CANDIDATES_BOLD = [FONT_BOLD, "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
                        "/System/Library/Fonts/Helvetica.ttc"]


def font(path, size):
    """按候选列表找字体；都找不到就用 Pillow 默认字体。"""
    for cand in (path if isinstance(path, (list, tuple)) else [path]):
        if cand and os.path.exists(cand):
            try:
                return ImageFont.truetype(cand, size)
            except OSError:
                continue
    return ImageFont.load_default()


def rounded(draw, box, radius, fill):
    draw.rounded_rectangle(box, radius=radius, fill=fill)


def spark(draw, cx, cy, r, color):
    """画一个四角星，与页面里的品牌标记同形。"""
    import math
    pts = []
    for i in range(8):
        ang = math.pi / 2 * (i / 2) - math.pi / 2
        rad = r if i % 2 == 0 else r * 0.42
        pts.append((cx + rad * math.cos(ang), cy + rad * math.sin(ang)))
    draw.polygon(pts, fill=color)


# 分享预览图上的文字：中文版与英文版各一套。
# 英文页有独立的地址（/en/），分享出去的卡片不能还顶着中文标题与中文统计标签。
OG_TEXT = {
    "zh": {
        "title": "GUAN 提示词库",
        "subtitle": "PROMPT LIBRARY",
        "line1": "常用智能体提示词 · 分类检索 · 一键复制",
        "line2": "从工程实现到学术写作，按场景归类整理；搜索即取、复制即用。",
        "stats": ("条提示词", "个分类", "个场景"),
    },
    "en": {
        # 品牌块与中文版一致（英文页顶栏也是「GUAN 提示词库 / PROMPT LIBRARY」，
        # 品牌名是专名不翻译），换的是主张与统计标签
        "title": "GUAN 提示词库",
        "subtitle": "PROMPT LIBRARY",
        "line1": "Agent prompts by scenario · Search · Copy",
        "line2": "Field-tested prompts from software engineering to academic writing.",
        "stats": ("Prompts", "Categories", "Sections"),
    },
}


def og_counts_meta(total, cats, sections, lang="zh"):
    """预览图里记的统计数字（写进 PNG 的 tEXt 块）。

    缺 Pillow 时构建会沿用旧图，那张图上的条数可能早就过期了，
    而分享卡片看不出异样。把数字记进图片里，就能查出它是不是当前的。
    """
    return "total=%d;cats=%d;sections=%d;lang=%s" % (total, cats, sections, lang)


def read_og_counts(path):
    """从 PNG 里读回统计数字；读不到返回 None。

    自己解 PNG 的 tEXt 块，不用 Pillow：缺 Pillow 的机器上正需要它来判断
    手上那张图是不是过期的。
    """
    try:
        with open(path, "rb") as fh:
            blob = fh.read()
    except OSError:
        return None
    if not blob.startswith(b"\x89PNG\r\n\x1a\n"):
        return None
    pos = 8
    while pos + 8 <= len(blob):
        length = int.from_bytes(blob[pos:pos + 4], "big")
        ctype = blob[pos + 4:pos + 8]
        data = blob[pos + 8:pos + 8 + length]
        if ctype == b"tEXt":
            key, _, val = data.partition(b"\x00")
            if key == b"promptlib_counts":
                out = {}
                for part in val.decode("latin-1").split(";"):
                    if "=" in part:
                        k, v = part.split("=", 1)
                        out[k] = v
                return out
        if ctype == b"IEND":
            break
        pos += 12 + length
    return None


def make_og(path, total=324, cats=33, sections=5, lang="zh"):
    text = OG_TEXT.get(lang, OG_TEXT["zh"])
    W, H = 1200, 630
    img = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(img)

    # 背景上两层柔和光晕
    glow = Image.new("RGB", (W, H), BG)
    gd = ImageDraw.Draw(glow)
    gd.ellipse((700, -260, 1360, 400), fill=(38, 33, 78))
    gd.ellipse((-260, 380, 380, 900), fill=(26, 30, 60))
    img = Image.blend(img, glow, 0.55)
    d = ImageDraw.Draw(img)

    # 品牌标记
    rounded(d, (80, 78, 176, 174), 28, ACCENT)
    spark(d, 128, 126, 34, (255, 255, 255))

    d.text((204, 96), text["title"], font=font(FONT_CANDIDATES_BOLD, 62), fill=TEXT)
    d.text((206, 176), text["subtitle"], font=font(FONT_CANDIDATES_REG, 24), fill=MUTED)

    d.text((80, 268), text["line1"],
           font=font(FONT_CANDIDATES_REG, 38), fill=TEXT)
    d.text((80, 330), text["line2"],
           font=font(FONT_CANDIDATES_REG, 28), fill=MUTED)

    # 统计卡片
    stats = [(text["stats"][0], str(total)), (text["stats"][1], str(cats)),
             (text["stats"][2], str(sections))]
    x = 80
    for label, value in stats:
        w = 250
        rounded(d, (x, 420, x + w, 520), 20, CARD)
        d.text((x + 26, 432), value, font=font(FONT_CANDIDATES_BOLD, 44), fill=TEXT)
        d.text((x + 26, 488), label, font=font(FONT_CANDIDATES_REG, 22), fill=MUTED)
        x += w + 24

    d.text((80, 556), "prompt.guanjihuan.com", font=font(FONT_CANDIDATES_REG, 24), fill=(140, 144, 156))
    # 先写临时文件再替换：直接写目标路径时，中途出错会在磁盘上留下半张图，
    # 而调用方还以为「沿用静态版本」——两者都不是。写坏了就原样保留旧图。
    tmp = path + ".tmp"
    try:
        meta = og_counts_meta(total, cats, sections, lang)
        try:
            from PIL import PngImagePlugin
            info = PngImagePlugin.PngInfo()
            info.add_text("promptlib_counts", meta)
            img.save(tmp, "PNG", optimize=True, pnginfo=info)
        except Exception:
            # 记不下统计数字也要把图画出来，只是以后查不出新旧
            img.save(tmp, "PNG", optimize=True)
        os.replace(tmp, path)
    finally:
        if os.path.exists(tmp):
            try:
                os.remove(tmp)
            except OSError:
                pass
    print("[assets] 生成 %s" % os.path.relpath(path, ROOT))


def make_icon(path_ico, path_180, source):
    """站点图标统一取自根目录 icon.jpg（西瓜图），整幅缩放不裁剪：ico 三档 + 180 触屏图标。"""
    src = Image.open(source).convert("RGB")
    src.resize((180, 180), Image.LANCZOS).save(path_180, format="PNG", optimize=True)
    src.resize((48, 48), Image.LANCZOS).save(
        path_ico, format="ICO", sizes=[(16, 16), (32, 32), (48, 48)])
    print("[assets] 生成 %s" % os.path.relpath(path_180, ROOT))
    print("[assets] 生成 %s" % os.path.relpath(path_ico, ROOT))


def library_counts():
    """读取当前库的真实统计（条数 / 分类数 / 分区数），用于预览图上的数字。"""
    import build as site_build
    errors = []
    categories, sections = site_build.collect(errors)
    total = sum(len(c["prompts"]) for c in categories)
    return total, len(categories), len(sections)


if __name__ == "__main__":
    if not HAVE_PILLOW:
        print("[assets] 需要 Pillow：pip install pillow")
        sys.exit(1)
    total, cats, secs = library_counts()
    make_og(os.path.join(ASSETS, "og.png"), total=total, cats=cats, sections=secs)
    icon_src = os.path.join(ROOT, "icon.jpg")
    if not os.path.exists(icon_src):
        print("[assets] 缺少根目录 icon.jpg，跳过图标生成")
        sys.exit(1)
    make_icon(os.path.join(ASSETS, "favicon.ico"),
              os.path.join(ASSETS, "icon-180.png"), icon_src)
