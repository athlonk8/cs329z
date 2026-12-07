#!/usr/bin/env python3
"""把 PDF 里的整张插图渲染成 PNG → figures/<slug>/figNN.png + captions.json。

另两个取图工具各有盲区:extract_figures.py 只能抽出 PDF 里嵌入的位图,matplotlib / TikZ 画的矢量图抽不出来;
arxiv_figures.py 依赖 ar5iv 的网页版,版本可能与课程指定的 PDF 不一致(图号、图注、数据都可能不同)。
本脚本直接以 PDF 为准:找到「Figure N」图注,把图注上方属于插图的区域(矢量路径 + 位图 + 图内文字)整块渲染。

定位思路(以双栏论文版面为准):
- 图注上方、与图注垂直相邻的矢量路径和位图 = 图的主体,逐步并入相邻的形状,中间隔着正文行的形状不并;
- 图注只占一栏(贴着左栏或右栏的边)时,图的范围也限定在这一栏,旁边另一栏的表格、正文不会被并进来;
- 紧贴主体的非正文文字 = 坐标轴刻度、图例、分图标题;正文行、段落的末行、章节标题、隔着表格线的文字都不算。

用法: python3 render_figures.py <slug 或 slug 前缀> [--out 目录]     # 重建 figures/<slug>/;--out 用来试跑、先看效果
"""
import json
import os
import re
import shutil
import sys
from pathlib import Path

import pymupdf

ROOT = Path(__file__).parent
# 课程原件目录,查找规则同 build.py(仓库同级 originals/ 或 cs329z-materials/,或环境变量 CS329Z_MATERIALS)
_MATERIALS = (ROOT.parent / "originals", ROOT.parent / "cs329z-materials")
MATERIALS = Path(os.environ.get("CS329Z_MATERIALS") or next((p for p in _MATERIALS if p.is_dir()), _MATERIALS[0]))
FIGURES = ROOT / "figures"
MANIFEST = ROOT / "extracted" / "manifest.json"

ZOOM = 3.0                 # 约 216 dpi
CAP_RE = re.compile(r"^\s*(?:Figure|Fig\.)\s*(\d+)\s*[:.|]\s*(.*)")

# 数学斜体字母(U+1D400 区)→ 普通字母:大写 A–Z 连续;小写 a–g 之后小写 h 在 U+210E,其余从 U+1D456 起
IT2ASCII = {chr(0x1D434 + i): chr(65 + i) for i in range(26)}
IT2ASCII.update({chr(0x1D44E + i): chr(97 + i) for i in range(7)})
IT2ASCII.update({"\u210e": "h", **{chr(0x1D456 + i): chr(105 + i) for i in range(18)}})


def page_lines(page):
    """一页里的所有文字行:文本、外接框、平均字号、所属文本块编号"""
    out = []
    for b in page.get_text("dict")["blocks"]:
        if b.get("type") != 0:
            continue
        for ln in b["lines"]:
            spans = [s for s in ln["spans"] if s["text"].strip()]
            if not spans:
                continue
            out.append({"text": "".join(s["text"] for s in spans).strip(),
                        "rect": pymupdf.Rect(ln["bbox"]),
                        "size": sum(s["size"] * len(s["text"]) for s in spans) / sum(len(s["text"]) for s in spans),
                        "bold": any((s["flags"] & 16) or "bold" in s["font"].lower() for s in spans),
                        "block": b["number"]})
    return out


def union(rects):
    r = pymupdf.Rect(rects[0])
    for x in rects[1:]:
        r |= x
    return r


def caption_text(page, cap):
    """图注文字。按 words 提取再按行重组:粗体标题的词间距很紧,逐 span 拼接会把单词粘在一起。
    顺带收尾:行末断词还原、数学斜体字符转普通字母、去掉同一基线上别处(页眉页脚、另一栏)串进来的词、「Figure N |」统一格式。"""
    rows = {}
    for x0, y0, x1, y1, word, *_ in page.get_text("words"):
        if x0 >= cap.x0 - 2 and x1 <= cap.x1 + 2 and y0 >= cap.y0 - 2 and y1 <= cap.y1 + 2:
            rows.setdefault(round(y0 / 2), []).append((x0, word))
    lines = [" ".join(w for _, w in sorted(row)) for _, row in sorted(rows.items())]
    out = ""
    for line in lines:                                  # 行末连字:下一行以小写字母开头就视作被拆开的单词
        if out.endswith("-") and line[:1].islower():
            out = out[:-1] + line
        else:
            out = out + (" " if out else "") + line
    out = "".join(IT2ASCII.get(ch, ch) for ch in out)
    m = re.search(r"(?:Figure|Fig\.)\s*\d+", out)       # 「Figure N」之前的东西不是图注
    out = out[m.start():] if m else out
    out = re.sub(r"^(?:Figure|Fig\.)\s*(\d+)\s*[:.|]?\s*\|?\s*", lambda m: f"Figure {m.group(1)} | ", out)
    return out[:1].upper() + out[1:]


def content_bbox(pix):
    """位图里非白色像素的外接框(像素坐标);整张都是白的返回 None"""
    xs0, ys = [], []
    w, h = pix.width, pix.height
    blank = bytes(0 if v >= 248 else 1 for v in range(256))
    for y in range(h):
        row = pix.samples[y * pix.stride: y * pix.stride + w * pix.n]
        if row.translate(blank).strip(b"\0"):           # 把 ≥ 248 的分量映射成 0 再判断这一行是否全 0,比逐像素调用 pixel() 快
            ys.append(y)
    if not ys:
        return None
    for x in range(w):
        if any(min(pix.pixel(x, y)[:3]) < 248 for y in range(ys[0], ys[-1] + 1)):
            xs0.append(x)
    return xs0[0], ys[0], xs0[-1] + 1, ys[-1] + 1


def figures_on_page(page, lines, body, text_area, text_top):
    """返回 [(编号, 图注, PNG 字节, 宽, 高)]"""
    L, R = text_area
    textw, mid = R - L, (L + R) / 2
    all_draws = [pymupdf.Rect(d["rect"]) & page.rect for d in page.get_drawings()]
    all_draws = [r for r in all_draws if not r.is_empty and not r.is_infinite]
    # 横线:页眉页脚线横贯版心;表格的线只有一栏宽
    hlines = [r for r in all_draws if r.height < 2.5 and r.width >= 0.4 * textw]
    rules = [r for r in all_draws if r.height < 2.5 and r.width >= 0.8 * textw]
    footer_top = min([r.y0 for r in rules if r.y0 > page.rect.height * 0.6], default=page.rect.height) - 3
    imgs = []
    for info in page.get_images(full=True):
        placed = [r & page.rect for r in page.get_image_rects(info[0]) if r.width >= 8 and r.height >= 8]   # 小图标(期刊 logo、ORCID 标识等)不算
        inside = [r for r in placed if r.x0 >= L - 8 and r.x1 <= R + 8]
        imgs += inside or placed                         # 同一张图被放置多次时只认版心内的;全都伸出版心(通栏图)就照单全收
    shapes = [r for r in all_draws if r.height >= 1.5 and r.width >= 1.5 and r.x1 > L and r.x0 < R
              and r.width <= textw + 20 and r.height <= 0.6 * page.rect.height] + imgs      # 整组的裁剪框不是可见内容

    def running(ln):                                    # 正文行:字号不比正文小多少(首页摘要常比正文小 1pt 左右)、且是一长串文字
        return ln["size"] >= body - 1.3 and len(ln["text"]) >= 60

    def para(ln):                                       # 段落文字:本身是正文行,或者紧跟在某条正文行后面(段落的最后一行往往很短)
        if running(ln):
            return True
        r = ln["rect"]
        return any(running(l2) and abs(l2["size"] - ln["size"]) < 1.0 and -2 <= r.y0 - l2["rect"].y1 <= 1.7 * ln["size"]
                   and min(r.x1, l2["rect"].x1) - max(r.x0, l2["rect"].x0) > 0.5 * min(r.width, l2["rect"].width)
                   for l2 in lines)

    def heading(ln):                                    # 章节标题:带编号(「4.2 Setup」「A.2 ReAct …」),或者几乎全大写
        t, letters = ln["text"], [c for c in ln["text"] if c.isalpha()]
        caps = len(letters) >= 6 and sum(c.isupper() for c in letters) / len(letters) > 0.85
        numbered = bool(re.match(r"^(?:\d+(?:\.\d+)*|[A-Z])(?:\.\d+)+\.?\s+\S", t)
                        or re.fullmatch(r"(?:\d+(?:\.\d+)*|[A-Z])(?:\.\d+)+\.?", t))      # 编号和标题文字有时被拆成两行
        base = (caps and len(letters) >= 10) or ((caps or numbered) and (ln["bold"] or ln["size"] >= body - 1.3))
        # 粗体不限字号:小型大写字母排的标题,字号会被报得很小;和编号同一基线的文字也是标题
        return base or any(base_heading(l2) and abs(l2["rect"].y0 - ln["rect"].y0) < 2 for l2 in lines if l2 is not ln)

    def base_heading(ln):
        t, letters = ln["text"], [c for c in ln["text"] if c.isalpha()]
        caps = len(letters) >= 6 and sum(c.isupper() for c in letters) / len(letters) > 0.85
        numbered = bool(re.match(r"^(?:\d+(?:\.\d+)*|[A-Z])(?:\.\d+)+\.?\s+\S", t)
                        or re.fullmatch(r"(?:\d+(?:\.\d+)*|[A-Z])(?:\.\d+)+\.?", t))
        return (caps and len(letters) >= 10) or ((caps or numbered) and (ln["bold"] or ln["size"] >= body - 1.3))

    out, seen = [], set()
    for ln in lines:
        m = CAP_RE.match(ln["text"])
        if not m or int(m.group(1)) in seen:
            continue
        seen.add(int(m.group(1)))
        # 图注 = 同一文本块里从「Figure N」这一行起到块末
        cap_lines = [l for l in lines if l["block"] == ln["block"] and l["rect"].y0 >= ln["rect"].y0 - 1]
        cap = union([l["rect"] for l in cap_lines])
        # 图注第一行只占一栏(贴着版心的左缘或右缘)时,图的范围也限定在这一栏;长图注的续行常横贯版心,不作数
        first = ln["rect"]
        if first.width < 0.55 * textw and first.x0 - L < 12:
            span = pymupdf.Rect(L - 6, 0, mid + 4, 0)
        elif first.width < 0.55 * textw and R - first.x1 < 12:
            span = pymupdf.Rect(mid - 4, 0, R + 6, 0)
        else:
            span = pymupdf.Rect(L - 6, 0, R + 6, 0)
        # 图注上方横贯版心的横线(页眉线、表格底线)是硬边界
        ceiling = max([text_top] + [r.y1 for r in rules if r.y1 <= cap.y0 + 3 and r.y0 >= text_top - 1])
        # 表格与插图并排、共用一行图注的版式:与图注首行并排的「Table N」表注,它旁边上方的区域属于表格
        table_zones = []
        for tl in lines:
            if (re.match(r"^\s*Table\s*\d+\s*[:.|]", tl["text"]) and abs(tl["rect"].y0 - first.y0) < 32
                    and (tl["rect"].x1 <= first.x0 + 4 or tl["rect"].x0 >= first.x1 - 4)):
                tz = union([l["rect"] for l in lines if l["block"] == tl["block"] and l["rect"].y0 >= tl["rect"].y0 - 1])
                table_zones.append(pymupdf.Rect(tz.x0 - 4, text_top, tz.x1 + 4, tz.y1 + 3))
        in_table = lambda r: any(r.x0 >= z.x0 and r.x1 <= z.x1 and r.y1 <= z.y1 for z in table_zones)

        # 1) 主体:从紧挨图注上方的形状出发,逐步并入相邻的形状;中间隔着正文行的形状不并
        rest = [r for r in shapes if ceiling <= r.y0 and r.y1 <= cap.y0 + 3 and r.y0 >= cap.y0 - 520
                and r.x0 >= span.x0 and r.x1 <= span.x1 and not in_table(r)]
        seed = [r for r in rest if r.y1 >= cap.y0 - 70]
        if not seed:
            print(f"    图 {m.group(1)}:图注上方找不到图形,跳过(p{page.number + 1})")
            continue
        core = union(seed)
        used = set(map(id, seed))
        grown = True
        while grown:
            grown = False
            for r in rest:
                if id(r) in used:
                    continue
                if not (r.y1 >= core.y0 - 30 and r.y0 <= core.y1 + 30):     # 与主体上下相邻(间隔不超过 30pt)
                    continue
                if r.x1 <= core.x0 - 40 or r.x0 >= core.x1 + 40:           # 左右搭得上
                    continue
                gap_text = [l for l in lines if running(l) and l["rect"].y0 >= r.y1 - 1 and l["rect"].y1 <= core.y0 + 1
                            and l["rect"].x1 > r.x0 and l["rect"].x0 < core.x1]
                if gap_text:
                    continue
                core |= r
                used.add(id(r))
                grown = True
        # 2) 图内文字:图例、坐标轴刻度、分图标题——紧贴主体、不是正文
        labels = []
        for l in lines:
            r = l["rect"]
            if l["block"] == ln["block"] or r.y1 <= ceiling or r.y1 > cap.y0 + 0.5:
                continue
            if r.x1 <= core.x0 - 30 or r.x0 >= core.x1 + 30 or r.x0 < span.x0 or r.x1 > span.x1:   # 版心、本栏之外的(页边竖排的 arXiv 编号等)不算
                continue
            if in_table(r):
                continue
            beside = r.y0 < core.y1 and r.y1 > core.y0                   # 与主体同一高度
            above = core.y0 - 45 <= r.y1 <= core.y0 + 2                   # 主体上方:坐标轴标题、分图标题
            below = core.y1 - 2 <= r.y0                                  # 主体与图注之间:图例
            if below and not running(l):
                labels.append(r)
            elif (beside or above) and len(l["text"]) < 60 and not para(l) and not heading(l):
                if above and any(h.y0 >= r.y1 - 1 and h.y1 <= core.y0 + 1 and h.x1 > r.x0 and h.x0 < core.x1 for h in hlines):
                    continue                                             # 主体和这行字之间隔着一条表格线:这行字属于上方的表格
                labels.append(r)
        rect = union([core] + labels) & pymupdf.Rect(span.x0, text_top, span.x1, footer_top)
        if rect.width < 60 or rect.height < 25:
            print(f"    图 {m.group(1)}:定位到的区域过小({rect.width:.0f}×{rect.height:.0f}),跳过(p{page.number + 1})")
            continue
        # 3) 先低分辨率渲染量一下实际内容的范围,去掉四周的空白,再高清渲染
        probe = page.get_pixmap(clip=rect, matrix=pymupdf.Matrix(0.5, 0.5), alpha=False)
        box = content_bbox(probe)
        if box:
            x0, y0, x1, y1 = box
            rect = pymupdf.Rect(rect.x0 + x0 / 0.5 - 5, rect.y0 + y0 / 0.5 - 5, rect.x0 + x1 / 0.5 + 5, rect.y0 + y1 / 0.5 + 5)
            rect &= pymupdf.Rect(span.x0, text_top, span.x1, footer_top)
        pix = page.get_pixmap(clip=rect, matrix=pymupdf.Matrix(ZOOM, ZOOM), alpha=False)
        out.append((int(m.group(1)), caption_text(page, cap), pix.tobytes("png"), pix.width, pix.height))
    return out


def modal(values):
    counts = {}
    for v in values:
        counts[v] = counts.get(v, 0) + 1
    return max(counts, key=counts.get)


def render(src: Path, out: Path):
    doc = pymupdf.open(src)
    pages = [page_lines(p) for p in doc]
    all_lines = [l for ls in pages for l in ls]
    body = modal(round(l["size"] * 2) / 2 for l in all_lines for _ in range(len(l["text"])))      # 正文字号:按字符数加权的众数
    L = min(l["rect"].x0 for l in all_lines if abs(l["size"] - body) <= 1.3 and len(l["text"]) >= 40)
    R = max(l["rect"].x1 for l in all_lines if abs(l["size"] - body) <= 1.3 and len(l["text"]) >= 40)
    figs = []
    for i, page in enumerate(doc):
        # 页眉横线以下才算版面(否则页眉里的小字会被当成图内文字)
        header_bottoms = [pymupdf.Rect(d["rect"]).y1 for d in page.get_drawings()
                          if pymupdf.Rect(d["rect"]).height < 2.5 and pymupdf.Rect(d["rect"]).width >= 0.8 * (R - L)
                          and pymupdf.Rect(d["rect"]).y1 < page.rect.height * 0.3]
        figs += figures_on_page(page, pages[i], body, (L, R), (max(header_bottoms) + 3) if header_bottoms else 0.0)
    if out.exists():
        shutil.rmtree(out)
    out.mkdir(parents=True)
    captions = {}
    for n, cap, png, w, h in sorted(figs):
        name = f"fig{n:02d}.png"
        (out / name).write_bytes(png)
        captions[name] = cap
        print(f"    {name}  {w}×{h}  {cap[:70]}…")
    (out / "captions.json").write_text(json.dumps(captions, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    return len(figs)


def main():
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    out_root = FIGURES
    if "--out" in sys.argv:                              # 试跑:输出到别的目录,不动现有的配图
        out_root = Path(sys.argv[sys.argv.index("--out") + 1])
    prefix = next(a for a in sys.argv[1:] if not a.startswith("--"))
    man = json.loads(MANIFEST.read_text(encoding="utf-8"))
    for e in man:
        if e.get("kind") != "pdf" or not e["slug"].startswith(prefix):
            continue
        src = MATERIALS / e["file"]
        if not src.exists():
            print(f"{e['slug']}:找不到 {src}")
            continue
        print(f"{e['slug']}")
        print(f"  渲染 {render(src, out_root / e['slug'])} 张 → {out_root / e['slug']}")


if __name__ == "__main__":
    main()
