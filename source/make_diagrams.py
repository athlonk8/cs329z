#!/usr/bin/env python3
"""生成讲义里的原创示意图(diagrams/*.svg)。

讲义里用「::: diagram <文件名>」引用,build.py 构建时把 SVG 内嵌进页面。文件名用「讲次_名字」,如 l03_rag_pipeline。图里只写 class,颜色全部由
assets/style.css 里的 .diagram 规则给出,深色模式自动换色。坐标用 viewBox 单位(1 单位 ≈ 1 像素,
宽 920 正好是讲义正文宽度),盒子宽度按文字自适应。

节点:nd 通用 / llm 模型调用 / tool 工具或程序 / data 数据 / ok 通过 / ghost 虚线
文字:t 正文 / tb 粗体 / s 小字 / sub 小字(浅色)/ tt 小标题 / m 等宽 / acc 强调色 / good 绿 / warn 橙
连线:ln 普通 / ln-acc 强调 / ln-ok 通过 / ln-warn 警示,再加 dash 是虚线;箭头分别是 a / ar / ag / aw
      (两个盒子贴得很近、放不下箭头头部时,arrow() 自动换成小号的 a2 / ar2 / ag2 / aw2)

每次生成都会做一遍几何检查(lint):箭头的三角头不许伸进盒子;有问题照常写文件,但以非零状态退出。

用法:python3 make_diagrams.py [文件名 ...]        默认重新生成全部
      python3 make_diagrams.py --preview         另外写两份预览页 .diagram_preview_light / _dark.html(用站点样式看效果)
"""
import html
import math
import re
import pathlib
import sys

OUT = pathlib.Path(__file__).parent / "diagrams"
WIDE = set("—…→←↑↓⇒⇔↻↺✓✗×·≈∥⊕Σ①②③④⑤⑥⑦⑧⑨")
SIZE = {"t": 14, "tb": 14.5, "s": 12.5, "sub": 12.5, "tt": 14.5, "m": 12.5, "acc": 14, "good": 14, "warn": 14}
# 箭头头部有大、小两号(小号的 id 多一个 2);HEAD 给出三角头从尖端往回的长度和半宽
DEFS = "".join(
    f'<marker id="{i}{s}" markerUnits="userSpaceOnUse" markerWidth="{n}" markerHeight="{n}" refX="{n - 1}" refY="{n / 2}" orient="auto">'
    f'<path class="{c}" d="M1,1 L{n - 1},{n / 2} L1,{n - 1} z"/></marker>'
    for n, s in ((11, ""), (7, "2")) for i, c in (("a", "mk"), ("ar", "mk-acc"), ("ag", "mk-ok"), ("aw", "mk-warn")))
HEAD = {"": (9, 4.5), "2": (5, 2.5)}


def esc(s):
    return html.escape(s, quote=False)


def tw(s, size=14, mono=False):
    """估算一行文字的宽度:CJK、全角标点和各种符号按 1 个字宽,其余按 0.56 个(等宽 0.6)。"""
    return sum(1.0 if ord(ch) >= 0x2E80 or 0xFF00 <= ord(ch) <= 0xFFEF or ch in WIDE
               else 0.6 if mono else 0.56 for ch in s) * size


_TEXTS = []        # 当前这张图里写过的文字,几何检查用:[x, y, class, 对齐, 纯文本, 所属盒子, 有没有垫底]


def T(x, y, s, cls="t", anchor="middle", raw=False):
    """文字;y 是首行基线,\\n 分行(行距 = 字号 × 1.45)。raw=True 时 s 是已经拼好的 tspan 内容。"""
    body = s if raw else "".join(f'<tspan x="{x}" dy="{0 if i == 0 else round(SIZE.get(cls, 14) * 1.45, 1)}">{esc(l)}</tspan>'
                                 for i, l in enumerate(s.split("\n")))
    _TEXTS.append([x, y, cls, anchor, html.unescape(re.sub(r"<[^>]+>", "", s)), None, False])
    return f'<text x="{x}" y="{y}" class="{cls}" text-anchor="{anchor}">{body}</text>'


def lab(x, y, pre, low, post="", cls="s", anchor="start"):
    """带一个下标的说明文字:lab(x, y, "L", "A", " 不插调用") → L_A 不插调用。"""
    return T(x, y, f'<tspan>{esc(pre)}</tspan><tspan font-size="9.5" dy="3">{esc(low)}</tspan><tspan dy="-3">{esc(post)}</tspan>',
             cls, anchor, raw=True)


def pts(p):
    """折线点:[(x, y), …] 或 [x, y, x, y, …] 都行。"""
    if isinstance(p[0], (int, float)):
        p = list(zip(p[0::2], p[1::2]))
    return [(round(x, 1), round(y, 1)) for x, y in p]


def path(p, r=9):
    """折线路径;拐角抹圆(半径 r,短边自动减小)。"""
    p = pts(p)
    d = f"M{p[0][0]},{p[0][1]}"
    for i in range(1, len(p)):
        x, y = p[i]
        if i == len(p) - 1 or not r:
            d += f" L{x},{y}"
            continue
        (px, py), (nx, ny) = p[i - 1], p[i + 1]
        l1, l2 = max(abs(x - px) + abs(y - py), 1), max(abs(nx - x) + abs(ny - y), 1)
        rr = min(r, l1 / 2, l2 / 2)
        ux, uy = (x - px) / l1, (y - py) / l1
        vx, vy = (nx - x) / l2, (ny - y) / l2
        d += (f" L{round(x - ux * rr, 1)},{round(y - uy * rr, 1)} Q{x},{y} "
              f"{round(x + vx * rr, 1)},{round(y + vy * rr, 1)}")
    return d


def box(cx, cy, label, cls="nd", w=None, h=None, sub=None, pad=18, rx=9, tc="t"):
    """以 (cx, cy) 为中心的圆角盒子 + 居中文字(sub 是第二行浅色小字,tc 是文字的 class)。→ (SVG, 盒子);盒子给出四条边的位置。"""
    size = SIZE.get(tc, 14)
    need = max([tw(l, size, tc == "m") for l in label.split("\n")] + [tw(l, 12.5) for l in (sub or "").split("\n")] + [0]) + 2 * pad
    w, h = round(max(w or 0, need)), h or (round(size + 42) if sub else round(size * 1.5 + 17))
    b = {"x0": cx - w / 2, "x1": cx + w / 2, "y0": cy - h / 2, "y1": cy + h / 2, "cx": cx, "cy": cy, "w": w, "h": h,
         "label": label.split("\n")[0]}
    out = [f'<rect x="{b["x0"]}" y="{b["y0"]}" width="{w}" height="{h}" rx="{rx}" class="{cls}"/>']
    if sub:
        out += [T(cx, cy - 5, label, tc), T(cx, cy + 15, sub, "sub")]
    else:
        n = len(label.split("\n"))
        out.append(T(cx, cy + size * 0.36 + (n - 1) * size * 1.45 / 2, label, tc))
    for t in _TEXTS[-2:] if sub else _TEXTS[-1:]:
        t[5] = b
    return "".join(out), b


def diamond(cx, cy, s, w=None, h=62):
    """判断节点(菱形),单行文字;菱形中部能放文字的宽度只有一半多,所以按文字宽度的 1.45 倍留。"""
    w = round(max(w or 0, tw(s) * 1.45 + 20, tw(s) + 76))
    b = {"x0": cx - w / 2, "x1": cx + w / 2, "y0": cy - h / 2, "y1": cy + h / 2, "cx": cx, "cy": cy, "w": w, "h": h,
         "label": s, "diamond": True}
    svg = (f'<polygon points="{cx},{cy - h / 2} {cx + w / 2},{cy} {cx},{cy + h / 2} {cx - w / 2},{cy}" class="nd llm"/>'
           + T(cx, cy + 5, s, "t"))
    _TEXTS[-1][5] = b
    return svg, b


class Fig:
    def __init__(self, w, h, title="", desc=""):
        self.w, self.h, self.o, self.title, self.desc = w, h, [], title, desc
        global _TEXTS
        _TEXTS = []                          # 这张图里写过的文字(由 T 登记)
        self.texts = _TEXTS
        self.boxes, self.arrows, self.paths = [], [], []     # 几何检查用:所有盒子、带箭头的连线、所有连线

    def add(self, *parts):
        self.o.extend(p for p in parts if p)
        return self

    def group(self, x, y, w, h, title=None, cls="grp"):
        """底色分组框;title 写在左上角(基线在 y + 23,内容从 y + 45 往下排)。"""
        self.add(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="12" class="{cls}"/>')
        if title:
            self.add(T(x + 14, y + 23, title, "tt", "start"))
        return self

    def text(self, x, y, s, cls="t", anchor="middle", raw=False, inside=None):
        """写一段文字;inside=某个盒子,表示这段文字是特意写在这个盒子里的(几何检查就不把它当成压在盒子上)。"""
        out = self.add(T(x, y, s, cls, anchor, raw))
        _TEXTS[-1][5] = inside
        return out

    def box(self, *a, **k):
        svg, b = box(*a, **k)
        self.add(svg)
        self.boxes.append(b)
        return b

    def diamond(self, *a, **k):
        svg, b = diamond(*a, **k)
        self.add(svg)
        self.boxes.append(b)
        return b

    def line(self, p, cls="ln", r=9):
        self.paths.append(pts(p))
        return self.add(f'<path class="{cls}" d="{path(p, r)}"/>')

    def arrow(self, p, cls="ln", mk="a", r=9):
        p = pts(p)
        gap = math.hypot(p[-1][0] - p[-2][0], p[-1][1] - p[-2][1])        # 最后一段的长度
        if not mk.endswith("2") and gap < HEAD[""][0] + 2:
            mk += "2"        # 两个盒子贴得很近:换小号箭头,免得三角头伸进两边的盒子
        self.arrows.append((p, mk))
        self.paths.append(p)
        return self.add(f'<path class="{cls}" d="{path(p, r)}" marker-end="url(#{mk})"/>')

    # 常用走向:从盒子 a 的某一边中点连到盒子 b 的某一边中点
    def down(self, a, b, **k):
        return self.arrow([a["cx"], a["y1"], b["cx"], b["y0"]], r=0, **k)

    def up(self, a, b, **k):
        return self.arrow([a["cx"], a["y0"], b["cx"], b["y1"]], r=0, **k)

    def right(self, a, b, **k):
        return self.arrow([a["x1"], a["cy"], b["x0"], b["cy"]], r=0, **k)

    def left(self, a, b, **k):
        return self.arrow([a["x0"], a["cy"], b["x1"], b["cy"]], r=0, **k)

    def note(self, x, y, lines, dot=True, gap=21, cls="s", dot_cls="mk"):
        """一组要点:每行前面一个圆点(可选)。"""
        for i, s in enumerate(lines):
            if dot:
                self.add(f'<circle cx="{x + 6}" cy="{y + i * gap - 4}" r="2.2" class="{dot_cls}"/>')
            self.add(T(x + 16 if dot else x, y + i * gap, s, cls, "start"))

    def label(self, x, y, s, cls="sub", anchor="middle", bg=None):
        """一小段说明;bg=True 时先垫一块与分组框同色的底,盖住从下面穿过的连线。"""
        if bg:
            w = max(tw(l, SIZE.get(cls, 12.5)) for l in s.split("\n")) + 12
            n = len(s.split("\n"))
            self.add(f'<rect x="{round(x - w / 2 if anchor == "middle" else x - 6)}" y="{y - 13}" width="{round(w)}" '
                     f'height="{round(n * 18.1 - 3)}" class="bg"/>')
        out = self.add(T(x, y, s, cls, anchor))
        _TEXTS[-1][6] = bool(bg)
        return out

    def svg(self):
        head = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {self.w} {self.h}" role="img" '
                f'aria-label="{html.escape(self.title, quote=True)}"><title>{esc(self.title)}</title>')
        if self.desc:
            head += f"<desc>{esc(self.desc)}</desc>"
        return head + DEFS + "".join(self.o) + "</svg>"


FIGS = {}


def fig(name, title, desc=""):
    def deco(fn):
        FIGS[name] = (fn, title, desc)
        return fn
    return deco


def vchain(f, x, rows, **kw):
    """竖向一串盒子,自动连箭头。rows:[(y, label, cls, 其他参数), …]"""
    out, prev = [], None
    for y, label, cls, extra in rows:
        b = f.box(x, y, label, cls, **{**kw, **extra})
        if prev:
            f.down(prev, b)
        out.append(b)
        prev = b
    return out


def _inside(b, x, y, pad=0.3):
    """点是否在盒子内部(留出 pad 的边距;菱形按真正的菱形算,不按外接矩形)。"""
    if b.get("diamond"):
        return abs(x - b["cx"]) / (b["w"] / 2 - pad) + abs(y - b["cy"]) / (b["h"] / 2 - pad) < 1
    return b["x0"] + pad < x < b["x1"] - pad and b["y0"] + pad < y < b["y1"] - pad


def _text_box(t):
    """一段文字大致占的地方 → (x0, y0, x1, y1):宽度按 tw() 估,高度从基线上方 0.92 个字号到下方 0.22 个字号。"""
    x, y, cls, anchor, s = t[:5]
    size = SIZE.get(cls, 14)
    lines = s.split("\n")
    w = max(tw(l, size, cls == "m") for l in lines) + (3 if cls in ("tb", "tt") else 0)
    x0 = x - w / 2 if anchor == "middle" else x - w if anchor == "end" else x
    return x0, y - size * 0.92, x0 + w, y + size * 0.22 + (len(lines) - 1) * size * 1.45


def _hits(b, r):
    """文字的占位矩形 r 是否压在盒子 b 上(菱形按真正的菱形算,不按外接矩形)。"""
    box = (b["x0"], b["y0"], b["x1"], b["y1"])
    if not b.get("diamond"):
        return _overlap(r, box)
    if not _overlap(r, box, -2):
        return False
    for i in range(11):
        for j in range(5):
            x, y = r[0] + (r[2] - r[0]) * i / 10, r[1] + (r[3] - r[1]) * j / 4
            if abs(x - b["cx"]) / (b["w"] / 2) + abs(y - b["cy"]) / (b["h"] / 2) < 0.97:
                return True
    return False


def _overlap(a, b, tol=1.5):
    """两个矩形是否明显重叠:两个方向都叠超过 tol 才算,容忍估算误差。"""
    return min(a[2], b[2]) - max(a[0], b[0]) > tol and min(a[3], b[3]) - max(a[1], b[1]) > tol


def lint(name, f):
    """几何检查(文字的占位都是估算,所以只报明显的问题)。→ 问题描述列表
    - 箭头的三角头不许伸进任何盒子(尖端正好落在盒沿上不算)。盒子贴得太近时三角头会戳进上一格的文字里;
      短间隙 arrow() 会自动换小号箭头,连小号都放不下就得把盒子挪开
    - 文字不许超出画布、不许互相叠、不属于任何盒子的文字不许压在盒子上
    - 连线不许穿过没有垫底的文字(label(…, bg=True) 是特意压在连线上的,不算)"""
    bad = []
    for p, mk in f.arrows:
        (qx, qy), (px, py) = p[-2], p[-1]
        m = math.hypot(px - qx, py - qy) or 1
        dx, dy = (px - qx) / m, (py - qy) / m                   # 指向尖端的方向;法向是 (-dy, dx)
        back, half = HEAD["2" if mk.endswith("2") else ""]
        hit = []
        for i in range(1, int(back / 0.5)):
            u = i * 0.5                                          # 从尖端往回的距离
            for j in range(-int(half / 0.4), int(half / 0.4) + 1):
                v = j * 0.4
                if abs(v) > half * u / back:
                    continue
                x, y = px - dx * u - dy * v, py - dy * u + dx * v
                for b in f.boxes:
                    if b["label"] not in hit and _inside(b, x, y):
                        hit.append(b["label"])
        if hit:
            bad.append(f"{name}:箭头 {p[0]} → {p[-1]} 的三角头伸进了「{'」「'.join(hit)}」(间隙太短,把盒子挪开)")
    tb = [_text_box(t) for t in f.texts]
    for i, t in enumerate(f.texts):
        r, what = tb[i], t[4].replace("\n", "")[:12]
        if r[0] < -1 or r[1] < -1 or r[2] > f.w + 1 or r[3] > f.h + 1:
            bad.append(f"{name}:文字「{what}」超出画布")
        for j in range(i + 1, len(f.texts)):
            if t[5] is not None and t[5] is f.texts[j][5]:
                continue                       # 同一个盒子的标题和副标题,本来就该挨着
            if _overlap(r, tb[j]):
                bad.append(f"{name}:文字「{what}」和「{f.texts[j][4][:12]}」叠在一起")
        if t[5] is None:                       # 不属于任何盒子的文字:不许压在盒子上
            for b in f.boxes:
                if _hits(b, r):
                    bad.append(f"{name}:文字「{what}」压在盒子「{b['label']}」上")
    seen = set()
    for p in f.paths:
        for (ax, ay), (bx, by) in zip(p, p[1:]):
            n = max(2, int(math.hypot(bx - ax, by - ay)))
            for k in range(n + 1):
                x, y = ax + (bx - ax) * k / n, ay + (by - ay) * k / n
                for t, r in zip(f.texts, tb):
                    key = (tuple(p[0]), tuple(p[-1]), t[4])
                    if key in seen or t[5] is not None or t[6]:
                        continue
                    if r[0] + 1.5 < x < r[2] - 1.5 and r[1] + 1.5 < y < r[3] - 1.5:
                        seen.add(key)
                        bad.append(f"{name}:连线 {p[0]} → {p[-1]} 穿过文字「{t[4][:12]}」")
    return bad


# ---------------------------------------------------------------- 第 3 讲 RAG
@fig("l03_rag_architectures", "双编码器、交叉编码器与延迟交互(ColBERT)三种给问题和段落打分的架构",
     "双编码器把问题和段落分别编码成一个向量再取点积;交叉编码器把两者拼在一起过模型;ColBERT 保留每个词元的向量,用 MaxSim 打分。")
def rag_architectures():
    f = Fig(920, 452)
    for x, title in ((10, "(a) 双编码器:检索"), (314, "(b) 交叉编码器:重排"), (618, "(c) 延迟交互:ColBERT")):
        f.group(x, 10, 292, 432, title)
    # (a) 问题、段落各自编码成一个向量,打分只是一次点积
    q, p = f.box(92, 80, "问题", "data", pad=14), f.box(220, 80, "段落", "data", pad=14)
    qe, pe = f.box(92, 154, "问题编码器", "llm", w=116, sub="BERT"), f.box(220, 154, "段落编码器", "llm", w=116, sub="BERT")
    f.down(q, qe), f.down(p, pe)
    qv, pv = f.box(92, 236, "q 向量", "nd", w=62, pad=12), f.box(220, 236, "d 向量", "nd", w=62, pad=12)
    f.down(qe, qv), f.down(pe, pv)
    sc = f.box(156, 308, "一次点积  q · d", "nd", pad=16)
    f.arrow([92, qv["y1"], 92, 280, sc["x0"] + 22, 280, sc["x0"] + 22, sc["y0"]], r=8)
    f.arrow([220, pv["y1"], 220, 280, sc["x1"] - 22, 280, sc["x1"] - 22, sc["y0"]], r=8)
    f.note(26, 362, ["段落向量可以预先算好", "每次查询只需编码问题:快", "适合在全库上做检索"])
    # (b) 问题和段落拼在一起过同一个模型
    b1, b2 = f.box(418, 80, "问题", "data", pad=14), f.box(502, 80, "段落", "data", pad=14)
    f.text(460, 85, "+", "t")
    enc = f.box(460, 172, "同一个 Transformer", "llm", w=236, h=64, sub="问题与段落之间做完整注意力")
    f.down(b1, enc), f.down(b2, enc)
    s2 = f.box(460, 254, "分数", "nd", pad=22)
    f.down(enc, s2)
    f.note(330, 362, ["每一对(问题, 段落)都要过一遍模型", "不能预先算好:慢,但更准", "只对少量候选做重排"])
    # (c) 每个词元一个向量:相似度矩阵,每行取最大值再求和(MaxSim)
    q, p = f.box(678, 80, "问题", "data", pad=14), f.box(840, 80, "段落", "data", pad=14)
    qe, pe = f.box(678, 154, "问题编码器", "llm", w=116), f.box(840, 154, "段落编码器", "llm", w=116)
    f.down(q, qe), f.down(p, pe)
    f.arrow([678, qe["y1"], 678, 251], r=0)
    f.arrow([840, pe["y1"], 840, 186, 762, 186, 762, 199], r=8)
    vals = [[0.2, 0.5, 0.9, 0.3], [0.85, 0.3, 0.4, 0.2], [0.3, 0.7, 0.3, 0.6]]      # 3 个问题词元 × 4 个段落词元
    x0, y0, cw, ch = 708, 250, 26, 32
    for j in range(4):                                   # 段落词元的向量,画在每一列的顶上
        cx = x0 + j * cw + cw / 2
        f.add(f'<rect x="{cx - 9}" y="202" width="18" height="18" rx="3" class="data"/>', T(cx, 236, "d₁d₂d₃d₄"[j * 2:j * 2 + 2], "sub"))
    for i, row in enumerate(vals):                       # 问题词元的向量,画在每一行的左边
        cy = y0 + i * ch + ch / 2
        f.add(f'<rect x="{x0 - 39}" y="{cy - 9}" width="18" height="18" rx="3" class="data"/>',
              T(x0 - 47, cy + 4, "q₁q₂q₃"[i * 2:i * 2 + 2], "sub", "end"))
        for j, v in enumerate(row):
            cx, best = x0 + j * cw + cw / 2, v == max(row)
            f.add(f'<rect x="{x0 + j * cw + 1.5}" y="{y0 + i * ch + 1.5}" width="{cw - 3}" height="{ch - 3}" rx="5" '
                  f'class="{"hl" if best else "ghost"}"/>'
                  f'<circle cx="{cx}" cy="{cy}" r="{round(2.5 + 6.5 * v, 1)}" class="{"mk-acc" if best else "mk"}"/>')
    f.text(769, 372, "每行取最大值(红圈),再把 3 个数相加", "s")
    f.note(634, 396, ["两边各自预先编码,只在打分时交互", "比单个向量更细:更准,索引也更大"], gap=19)
    return f


@fig("l03_rag_pipeline", "RAG 全流程地图:建索引、检索、阅读、放进智能体循环,以及每一侧的失败模式",
     "四个阶段从左到右:离线建索引;在线检索(两路召回、RRF 融合、重排序);LLM 阅读器读出答案;把检索放进智能体循环,做三个决定。下方是检索侧、阅读器侧、循环侧的失败模式。")
def rag_pipeline():
    f = Fig(920, 550)
    heads = [f.box(175, 72, "① 建索引(离线)", "tool", h=36, pad=14), f.box(452, 72, "② 检索(在线)", "tool", h=36, pad=14),
             f.box(655, 72, "③ 阅读", "llm", h=36, pad=14), f.box(827, 72, "④ 放进智能体循环", "llm", h=36, pad=14)]
    for a, b in zip(heads, heads[1:]):
        f.right(a, b)
    f.arrow([827, heads[3]["y0"], 827, 34, 452, 34, 452, heads[1]["y0"]], cls="ln ln-acc dash", mk="ar", r=10)
    f.label(640, 28, "检索结果不够好:换个查询再来", "acc", bg=True)
    for x, w, title in ((18, 314, "索引什么:分块、上下文化、嵌入"), (346, 212, "怎么搜:两路召回、融合、重排"),
                        (572, 166, "LLM 阅读器"), (752, 150, "循环里的三个决定")):
        f.group(x, 108, w, 321, title)
    # 带副标题的盒子高 56,盒子之间留 16px 以上,箭头头部(9px)才放得下
    vchain(f, 175, [(162, "文档库", "data", {}), (227, "分块", "tool", {"sub": "固定长度 / 语义分块"}),
                    (299, "上下文化(可选)", "tool", {"sub": "LLM 生成上下文 · Late chunking"}),
                    (371, "嵌入 → 向量索引", "tool", {"sub": "每块一个向量;可用 HNSW 加速"})])
    f.text(175, 417, "BM25 不嵌向量,另建倒排索引", "sub")
    vchain(f, 452, [(162, "查询", "data", {}), (227, "BM25 ∥ 稠密检索", "tool", {"sub": "词面匹配 · 语义匹配"}),
                    (299, "RRF 融合", "tool", {"sub": "只合并名次,k = 60"}),
                    (371, "交叉编码器重排", "tool", {"sub": "只看前 K 个候选"})])
    f.text(452, 417, "输出:前 n 个段落", "sub")
    vchain(f, 655, [(162, "问题 + 前 n 个段落", "data", {}), (259, "阅读器 LLM", "llm", {"sub": "把两者拼进提示词"}),
                    (356, "答案 + 引用", "ok", {})])
    vchain(f, 827, [(162, "要不要检索?", "llm", {"h": 36}), (222, "发什么查询?", "llm", {"h": 36}),
                    (282, "结果够不够好?", "llm", {"h": 36})])
    f.text(827, 334, "Self-RAG · CRAG", "sub"), f.text(827, 354, "Search-R1", "sub")
    # 失败模式(p63):检索侧、阅读器侧、循环侧
    f.text(175, 491, "失败模式分三层(p63)", "s"), f.text(175, 513, "各出在下面三列上", "sub")
    for x, w, title, lines in ((346, 212, "检索侧", ["召回上限 · 索引过期", "权限泄露"]),
                               (572, 166, "阅读器侧", ["迷失在中间", "被无关内容干扰", "证据冲突"]),
                               (752, 150, "循环侧", ["错误累积", "没有停止规则", "提示注入"])):
        cx = x + w / 2
        f.group(x, 453, w, 84, None, "wgrp")
        f.text(cx, 475, title, "warn")
        f.note(cx - (max(tw(l, 12.5) for l in lines) + 16) / 2 + 8, 497, lines, gap=18, cls="sub")
        f.arrow([cx, 429, cx, 453], cls="ln ln-warn dash", mk="aw", r=0)
    return f


@fig("l03_rag_agent_loop", "智能体式 RAG 的循环:要不要检索、发什么查询、结果够不够好",
     "问题进来先决定直接回答还是检索;检索前决定发什么查询;取回结果后判断够不够好,不够就换查询再检索,够好才阅读并回答。")
def rag_agent_loop():
    f = Fig(920, 444)
    q = f.box(52, 132, "问题", "data", pad=14)
    d1 = f.diamond(236, 132, "① 直接回答,还是去检索?")
    f.right(q, d1)
    direct = f.box(236, 46, "直接回答", "ok", pad=16)
    f.up(d1, direct, cls="ln ln-ok", mk="ag")
    f.label(246, 88, "模型自己有把握", "sub", "start")
    c2 = f.box(478, 132, "② 发什么查询", "llm", sub="改写 · 拆成子问题")
    f.right(d1, c2)
    ret = f.box(664, 132, "检索", "tool", sub="BM25 / 稠密 / 混合")
    f.right(c2, ret)
    d3 = f.diamond(664, 292, "③ 结果够不够好?")
    f.down(ret, d3)
    f.label(676, 222, "取回若干段落", "sub", "start")
    ans = f.box(856, 292, "阅读并回答", "ok", sub="带引用")
    f.right(d3, ans, cls="ln ln-ok", mk="ag")
    f.label(783, 282, "够好", "sub")
    f.arrow([d3["x0"], 292, 478, 292, 478, c2["y1"]], cls="ln ln-acc dash", mk="ar")
    f.label(521, 314, "不够好:换个查询再检索", "acc")
    f.text(236, 206, "Self-RAG:让模型学会", "sub"), f.text(236, 225, "什么时候该检索", "sub")
    f.text(664, 356, "CRAG:评判器给检索结果打分,", "sub"), f.text(664, 375, "再决定用、不用还是换查询", "sub")
    f.note(34, 402, ["Search-R1:用强化学习优化多轮搜索的整条轨迹。"])
    f.note(34, 426, ["循环必须有停止规则(最多改写几次?),否则就是「没有停止规则」。"], dot_cls="mk-warn", cls="warn")
    return f


# ---------------------------------------------------------------- 第 4 讲 工具使用
@fig("l04_toolformer_pipeline", "Toolformer 的三步:采样候选调用、执行、按损失过滤,再用过滤后的数据微调",
     "在语料的一句话里采样两个候选 API 调用,分别执行得到结果;比较插入调用前后的语言建模损失,只有让损失下降足够多的调用才保留,写回原句得到增强数据集,用它微调模型。")
def toolformer_pipeline():
    f = Fig(920, 504)
    f.text(460, 26, "原始语料里的一句话(位置 i 处待定):", "sub")
    f.add(T(278, 64, "Pittsburgh is also known as", "m", "start"), '<rect x="486" y="47" width="54" height="24" rx="5" class="ghost"/>',
          T(548, 64, "the Steel City", "m", "start"), T(513, 90, "位置 i", "sub"))
    f.group(10, 110, 346, 300, "第 1 步:采样候选调用")
    f.text(183, 156, "只在模型想调用 API 的位置采样(概率超过阈值)", "sub")
    c1 = f.box(196, 212, 'QA("What other name is\nPittsburgh known by?")', "nd", tc="m", pad=14)
    c2 = f.box(196, 314, 'QA("Which country is\nPittsburgh in?")', "nd", tc="m", pad=14)
    f.text(60, 209, "候选 1", "t"), f.text(60, 311, "候选 2", "t")
    f.group(368, 110, 232, 300, "第 2 步:执行,拿到结果")
    r1 = f.box(484, 212, '"Steel City"', "nd", tc="m", pad=14)
    r2 = f.box(484, 314, '"United States"', "nd", tc="m", pad=14)
    f.right(c1, r1), f.right(c2, r2)
    f.group(612, 110, 298, 300, "第 3 步:按损失过滤")
    f.text(626, 158, "候选 1:预测「the Steel City」的损失", "s", "start")
    for y, (pre, low, post), v, keep in ((184, ("L", "A", " 不插调用"), 2.5, False), (208, ("L", "B", " 插调用、不给结果"), 2.1, False),
                                         (232, ("L", "C", " 插调用并给出结果"), 0.8, True)):
        f.add(lab(626, y, pre, low, post))
        f.add(f'<rect x="770" y="{y - 10}" width="{round(v * 34)}" height="13" rx="3" class="{"ok" if keep else "tool"}"/>',
              T(776 + round(v * 34), y, f"{v:.1f}", "s", "start"))
    f.text(626, 256, "min(2.5, 2.1) − 0.8 = 1.3 ≥ 阈值", "good", "start"), f.text(626, 278, "→ 保留", "good", "start")
    f.arrow([r1["x1"], 212, 612, 212], r=0)
    f.text(626, 304, "候选 2:同样算一遍,损失降得不够多", "s", "start")
    f.text(626, 328, '<tspan>min(L</tspan><tspan font-size="9.5" dy="3">A</tspan><tspan dy="-3">, L</tspan>'
                     '<tspan font-size="9.5" dy="3">B</tspan><tspan dy="-3">) − L</tspan><tspan font-size="9.5" dy="3">C</tspan>'
                     '<tspan dy="-3"> 低于阈值 → 丢掉</tspan>', "acc", "start", raw=True)
    f.text(626, 350, "「United States」帮不上预测", "sub", "start"), f.text(626, 370, "「the Steel City」", "sub", "start")
    f.arrow([r2["x1"], 314, 612, 314], r=0)
    f.group(10, 424, 900, 70, None)
    f.text(28, 452, "保留下来的调用写回原句,得到增强数据集 x*;没有任何人工标注:", "s", "start")
    f.add(T(28, 475, 'Pittsburgh is also known as [QA("What other name …") → Steel City] the Steel City', "m", "start"))
    ft = f.box(826, 459, "微调 GPT-J(6B)", "llm", pad=16)
    f.arrow([700, 459, ft["x0"], 459], r=0)
    return f


@fig("l04_mcp_roundtrip", "一次完整的工具调用:MCP 的 tools/list 与 tools/call",
     "时序图:宿主先向 MCP 服务器请求工具列表,把工具 schema 和用户请求交给模型;模型选出工具并填好参数;宿主用 tools/call 执行,把结果端回模型。")
def mcp_roundtrip():
    f = Fig(920, 562)
    X = {"llm": 150, "host": 470, "srv": 790}
    for k, label, cls, w in (("llm", "模型(LLM)", "llm", 150), ("host", "宿主(内含 MCP 客户端)", "tool", 250), ("srv", "MCP 服务器", "tool", 160)):
        f.box(X[k], 52, label, cls, w=w)
        f.line([X[k], 71, X[k], 492], "ln dash", r=0)

    def msg(y, a, b, name, desc):
        f.arrow([X[a], y, X[b], y], cls="ln dash" if y in (176, 296, 414) else "ln", r=0)      # 返回的消息用虚线
        cx = (X[a] + X[b]) / 2
        f.label(cx, y - 9, name, "m"), f.label(cx, y + 20, desc, "sub")

    msg(118, "host", "srv", "tools/list", "① 问服务器:你有哪些工具?")
    msg(176, "srv", "host", "工具列表 + inputSchema", "② 菜单:名字、描述、参数 schema(缓存 5 分钟)")
    msg(236, "host", "llm", "工具 schema + 用户请求", "③ 把菜单和请求交给模型")
    msg(296, "llm", "host", "name + arguments", "④ 模型点菜:选一个工具,按 schema 填参数")
    msg(356, "host", "srv", "tools/call(name, arguments)", "⑤ 照单执行")
    msg(414, "srv", "host", "result:内容数组", "⑥ 工具返回的文本")
    msg(476, "host", "llm", "工具返回的结果", "⑦ 结果端回模型,由它写下最终回答")
    f.note(30, 530, ["模型全程只见到 schema 和返回的文本,不直接接触网络、数据库或文件系统;入站、出站两道认证都架在宿主与服务器之间。"])
    return f


@fig("l04_mcp_architecture", "MCP 架构:从 N × M 的两两适配,到 N + M 的各接一次协议",
     "左边:每个应用都要和每个工具单独对接,3 个应用乘 3 个工具是 9 条适配。右边:应用作为宿主,通过 MCP 客户端接协议,工具做成 MCP 服务器接协议,共 6 个接口。")
def mcp_architecture():
    f = Fig(920, 452)
    f.group(10, 10, 320, 430, "两两适配:每个应用对每个工具单独对接")
    apps = [box(78, y, t, "llm", w=96, h=36, pad=12) for y, t in ((150, "聊天应用"), (250, "IDE 插件"), (350, "自建智能体"))]
    tools = [box(262, y, t, "tool", w=96, h=36, pad=12) for y, t in ((150, "文件系统"), (250, "数据库"), (350, "远端服务"))]
    for _, a in apps:
        for _, b in tools:                               # 先画 9 条连线,再把盒子盖在上面
            f.line([a["x1"], a["cy"], b["x0"], b["cy"]], "ln ln-thin", r=0)
    for svg, _ in apps + tools:
        f.add(svg)
    f.text(170, 404, "3 × 3 = 9 条适配:新接一个工具,", "s"), f.text(170, 424, "所有应用都得再改一遍", "s")
    f.group(350, 10, 560, 430, "MCP:应用和工具各接一次协议")
    hosts = [f.box(446, y, "宿主", "llm", w=130, sub=t) for y, t in ((150, "聊天应用"), (250, "IDE 插件"), (350, "自建智能体"))]
    hub = f.box(650, 250, "MCP 协议", "tool", w=170, h=250, sub="宿主里的 MCP 客户端\n每个客户端连一个服务器")
    f.text(650, 330, "tools/list", "m", inside=hub), f.text(650, 348, "tools/call", "m", inside=hub)
    servers = [f.box(830, y, "服务器", "tool", w=150, sub=t) for y, t in ((150, "本地文件系统"), (250, "本地数据库"), (350, "远端服务(Sentry 等)"))]
    for a, b in zip(hosts, servers):
        f.arrow([a["x1"], a["cy"], hub["x0"], a["cy"]], r=0)
        f.arrow([hub["x1"], b["cy"], b["x0"], b["cy"]], r=0)
    f.text(630, 404, "3 + 3 = 6 个接口:新工具只要实现协议,", "s"), f.text(630, 424, "所有应用都能直接用", "s")
    return f


# ---------------------------------------------------------------- 第 6 讲 设计模式
@fig("l06_control_flow", "工作流与智能体:控制流在哪里",
     "谱系从模型到工作流再到智能体,可控性下降、自主性上升。工作流里程序含着模型,输入永远走同一条路;智能体里模型含着程序,下一步由模型根据观察决定。")
def control_flow():
    f = Fig(920, 486)
    f.group(10, 10, 900, 112, "谱系:从模型到智能体(p9–10)")
    f.arrow([60, 66, 860, 66], r=0)
    for x, label, sub, cls in ((180, "模型", "只处理给它的输入", "data"), (460, "工作流", "控制流在代码里", "tool"), (740, "智能体", "控制流在 LLM 里", "llm")):
        f.box(x, 66, label, cls, pad=16)
        f.text(x, 104, sub, "sub")
    f.label(60, 58, "更可控", "sub", "end", bg=True), f.label(860, 58, "更自主", "sub", "start", bg=True)
    f.group(10, 136, 445, 340, "工作流:程序含着模型(p11)")
    mono = dict(tc="m", pad=12)
    st, ex, pe = f.box(58, 222, "__start__", "nd", **mono), f.box(150, 222, "extract", "llm", **mono), f.box(258, 222, "pick_emoji", "llm", **mono)
    f.right(st, ex), f.right(ex, pe)
    cal, en = f.box(258, 316, "add_to_calendar", "tool", **mono), f.box(92, 316, "__end__", "nd", **mono)
    f.down(pe, cal), f.left(cal, en)
    f.text(204, 262, "LLM 调用", "sub"), f.text(204, 366, "普通代码", "sub")
    f.note(30, 412, ["任何输入都走同一条路:好复现、好调试;", "没预料到的情况就处理不了。"])
    f.group(467, 136, 443, 340, "智能体:模型含着程序(p11)")
    st, m = f.box(524, 222, "__start__", "nd", **mono), f.box(666, 222, "model", "llm", **mono)
    f.right(st, m)
    tl = f.box(666, 316, "tools", "tool", tc="m", pad=16)
    f.arrow([m["cx"] + 14, m["y1"], tl["cx"] + 14, tl["y0"]], r=0)              # 向下:调用工具
    f.arrow([tl["cx"] - 14, tl["y0"], m["cx"] - 14, m["y1"]], r=0)               # 向上:返回观察
    f.label(700, 262, "调用工具", "sub", "start"), f.label(632, 278, "返回观察", "sub", "end")
    f.right(m, f.box(838, 222, "__end__", "nd", **mono))
    f.label(780, 198, "决定何时结束", "sub")
    f.note(487, 412, ["下一步做什么,由模型根据观察当场决定:", "能应对没预料到的情况,但更难复现。"])
    return f


@fig("l06_workflow_patterns", "五种工作流模式:提示链、路由、并行化、编排者—工作者、评估者—优化者",
     "五个小面板:提示链串行调用并设检查门;路由先分类再分流;并行化分头做再聚合;编排者动态拆出子任务派给工作者;评估者给反馈让生成器重做。")
def workflow_patterns():
    f = Fig(920, 540)
    small = dict(h=30, pad=10, tc="s")
    for x, title in ((10, "(1) 提示链"), (314, "(2) 路由"), (618, "(3) 并行化")):
        f.group(x, 10, 292, 256, title)
    # (1) 提示链:串行调用,中间设门,不过就提前退出
    a, b, g, x1 = f.box(44, 80, "In", "data", **small), f.box(112, 80, "LLM 1", "llm", **small), f.diamond(190, 80, "门", w=84, h=44), f.box(270, 80, "Exit", "nd", **small)
    f.right(a, b), f.right(b, g), f.right(g, x1)
    c, d, o = f.box(190, 170, "LLM 2", "llm", **small), f.box(112, 170, "LLM 3", "llm", **small), f.box(44, 170, "Out", "ok", **small)
    f.down(g, c), f.left(c, d), f.left(d, o)
    f.label(198, 132, "通过", "sub", "start"), f.label(238, 60, "不通过", "sub")
    f.note(30, 222, ["拆成一串小步,用延迟换准确率", "中间产物不合格就提前退出"], gap=20)
    # (2) 路由:先分类,再送到合适的模型
    a, r = f.box(348, 146, "In", "data", **small), f.box(420, 146, "分类", "tool", **small)
    f.right(a, r)
    for y, label in ((84, "LLM(简单)"), (146, "LLM(中等)"), (208, "LLM(复杂)")):
        b = f.box(540, y, label, "llm", **small)
        f.arrow([r["x1"], 146, 486, 146, 486, y, b["x0"], y], r=8)
    f.note(330, 244, ["简单输入走弱模型:省钱省时间"], gap=20)
    # (3) 并行化:分头做,再聚合
    a = f.box(764, 66, "In", "data", **small)
    ps = [f.box(x, 146, "LLM", "llm", **small) for x in (686, 764, 842)]
    agg = f.box(764, 212, "聚合器", "tool", **small)
    for p in ps:
        f.arrow([764, a["y1"], 764, 108, p["cx"], 108, p["cx"], p["y0"]], r=8)
        f.arrow([p["cx"], p["y1"], p["cx"], 186, 764, 186, 764, agg["y0"]], r=8)
    f.note(634, 244, ["分节:各做一部分 · 投票:同一输入做多次"], gap=20)
    # (4) 编排者—工作者:子任务由编排者当场拆出来
    f.group(10, 278, 410, 252, "(4) 编排者—工作者")
    a, orc = f.box(52, 372, "In", "data", **small), f.box(136, 372, "编排者", "llm", **small)
    f.right(a, orc)
    ws = [f.box(236, y, f"工作者 {i}", "llm", **small) for i, y in ((1, 322), (2, 372), (3, 422))]
    syn = f.box(340, 372, "综合器", "tool", **small)
    for w in ws:
        f.arrow([orc["x1"], 372, 196, 372, 196, w["cy"], w["x0"], w["cy"]], r=8)
        f.arrow([w["x1"], w["cy"], 300, w["cy"], 300, 372, syn["x0"], 372], r=8)
    f.right(syn, f.box(396, 372, "Out", "ok", **small))
    f.note(30, 500, ["子任务由编排者当场拆出来,数量和内容事先不知道"])
    # (5) 评估者—优化者:不通过就带着反馈重做
    f.group(432, 278, 478, 252, "(5) 评估者—优化者")
    a, gen, ev = f.box(478, 372, "In", "data", **small), f.box(572, 372, "生成器", "llm", **small), f.box(686, 372, "评估器", "llm", **small)
    f.right(a, gen), f.right(gen, ev)
    d = f.diamond(800, 372, "通过?", w=96, h=48)
    f.right(ev, d)
    f.right(d, f.box(882, 372, "Out", "ok", **small), cls="ln ln-ok", mk="ag")
    f.arrow([800, d["y1"], 800, 446, 572, 446, 572, gen["y1"]], cls="ln ln-acc", mk="ar")
    f.label(686, 466, "不通过:带着具体的反馈重做", "acc")
    f.note(452, 500, ["反馈要能清楚表达,生成器也要改得动"])
    return f


@fig("l06_react_reflexion", "ReAct 的思考—行动—观察循环,与 Reflexion 的评估—反思—记忆回路",
     "左边 ReAct:思考、行动、观察交替,直到给出答案。右边 Reflexion:执行者产生轨迹,评估器打分;未通过就由自我反思模型写出反思,追加进记忆,开始下一轮。")
def react_reflexion():
    f = Fig(920, 472)
    f.group(10, 10, 430, 452, "ReAct:思考、行动、观察交替(p33–36)")
    th = f.box(225, 96, "思考", "llm", sub="Thought")
    ac = f.box(330, 262, "行动", "tool", sub="Action:调用工具")
    ob = f.box(118, 262, "观察", "data", sub="Observation:工具返回")
    f.arrow([258, th["y1"], 300, 180, 316, ac["y0"]], r=12)
    f.arrow([ac["x0"], 250, ob["x1"], 250], r=0)
    f.arrow([140, ob["y0"], 150, 180, 192, th["y1"]], r=12)
    f.right(th, f.box(372, 96, "给出答案", "ok", pad=16), cls="ln ln-ok", mk="ag")
    f.label(300, 84, "想清楚了", "sub")
    f.note(30, 352, ["例(HotpotQA,p34):", "思考 1「需要搜 Apple Remote」→ Search[Apple Remote]", "观察「最初为控制 Front Row 而设计」",
                     "→ 思考 2「那要搜 Front Row」→ … → 给出答案"])
    f.group(452, 10, 458, 452, "Reflexion:失败之后反思,写进记忆(p38–40)")
    actor, ev = f.box(572, 96, "执行者", "llm", sub="LM + 记忆(权重不变)"), f.box(792, 96, "评估器", "tool", sub="给这一条轨迹打分")
    f.right(actor, ev)
    f.label(682, 84, "一条轨迹", "sub")
    d = f.diamond(792, 222, "通过?", w=110, h=52)
    f.down(ev, d)
    f.down(d, f.box(792, 320, "完成", "ok", pad=16), cls="ln ln-ok", mk="ag")
    f.label(804, 286, "通过", "sub", "start")
    sr = f.box(572, 222, "自我反思", "llm", sub="把反馈写成一段话")
    f.left(d, sr)
    f.label(700, 212, "未通过", "sub")
    f.up(sr, actor, cls="ln ln-acc", mk="ar")
    f.label(584, 172, "反思追加进记忆,开始下一轮", "sub", "start")
    f.note(472, 352, ["更新的不是模型权重,是上下文(记忆);", "起作用的是反思,不是把失败轨迹原样存起来(p40);", "让模型空评自己反而降分,评估要靠外部信号(p41)。"])
    return f


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    todo = [n for n in FIGS if not args or any(n.startswith(a) or a in n for a in args)]
    OUT.mkdir(exist_ok=True)
    problems = []
    for n in todo:
        fn, title, desc = FIGS[n]
        f = fn()
        f.title, f.desc = title, desc
        problems += lint(n, f)
        (OUT / f"{n}.svg").write_text(f.svg(), encoding="utf-8")
        print("写出", OUT / f"{n}.svg", f"{f.w}×{f.h}")
    if problems:
        print("\n几何检查发现问题:")
        for p in problems:
            print("  ", p)
        sys.exit(1)
    print("几何检查通过:箭头头部、文字重叠、文字压盒子、连线穿字、超出画布,都没有问题")
    if "--preview" in sys.argv:
        write_preview()


def write_preview():
    """用站点样式看效果:浅色、深色各一份,要经 http 访问(例如 python3 -m http.server)。"""
    parts = []
    for n, (fn, title, desc) in FIGS.items():
        p = OUT / f"{n}.svg"
        if p.exists():
            parts.append('<figure class="diagram"><div class="diagram-frame">' + p.read_text(encoding="utf-8")
                         + f'</div><figcaption><span class="dg-badge">本站绘制</span>{esc(title)}</figcaption></figure>')
    body = ('<main class="lecture-main" style="max-width:1010px"><article class="lecture-article" style="padding:28px">'
            '<div class="markdown-body lecture-notes">' + "".join(parts) + "</div></article></main>")
    for theme in ("light", "dark"):
        attr = ' data-theme="dark"' if theme == "dark" else ""
        pathlib.Path(f".diagram_preview_{theme}.html").write_text(
            f'<!doctype html><html{attr}><head><meta charset="utf-8"><link rel="stylesheet" href="assets/style.css">'
            f'</head><body style="margin:0;padding:16px">{body}</body></html>', encoding="utf-8")
    print("预览页:.diagram_preview_light.html / .diagram_preview_dark.html")


if __name__ == "__main__":
    main()
