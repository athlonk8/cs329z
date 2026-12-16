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


# ---------------------------------------------------------------- 第 1 讲 课程导论:什么是智能体系统?
# 第 1 讲(智能体系统导论)的三张示意图。
# 图 1-1 历史:1.1–1.5(p19–25);图 1-2 五个组件:第二节(p29–32);图 1-3 记忆:第四节(p45–47)。


@fig("l01_history_timeline", "智能体的历史时间线:从拉丁语词源到五个月爆发",
     "四个时代各占一个面板,箭头从左上走到右下:词源与最早的行动者、给智能体下定义、强化学习时代、LLM 时代;最底一行是 2022 年 10 月到 2023 年 3 月的五个节点 ReAct、ChatGPT、GPT-4、BabyAGI、AutoGPT。")
def l01_history_timeline():
    f = Fig(920, 614)
    f.group(10, 10, 293, 326, "词源与最早的「行动者」(p19–20)")
    f.group(313, 10, 293, 326, "给智能体下定义(p21)")
    f.group(616, 10, 294, 326, "强化学习时代(p22)")
    p1 = vchain(f, 156, [(78, "agens「行动者」· 15 世纪", "data", {"h": 36, "pad": 12}),
                         (134, "ACTOR 1973", "nd", {"h": 36, "pad": 12}),
                         (190, "合同网 1980", "nd", {"h": 36, "pad": 12}),
                         (246, "社会心智 1986", "nd", {"h": 36, "pad": 12})])
    for i, s in enumerate(("ACTOR:角色单元互相通信",
                           "合同网:招标—投标谈判分配任务",
                           "社会心智:心智由许多简单小主体组成")):
        f.text(156, 282 + i * 18, s, "sub")
    b1 = f.box(459, 100, "自治·社交·反应·主动", "nd", sub="Wooldridge 与 Jennings,1995", pad=14)
    b2 = f.box(459, 210, "感知—行动定义", "nd", sub="Russell 与 Norvig,1995", pad=14)
    f.down(b1, b2)
    f.text(459, 262, "「任何通过传感器感知、", "sub")
    f.text(459, 283, "通过执行器行动的东西」", "sub")
    r1 = vchain(f, 763, [(96, "智能体—环境循环", "nd", {"sub": "Sutton 与 Barto,1998", "pad": 14}),
                         (168, "DQN", "nd", {"sub": "2015 · Atari 原始像素", "pad": 14}),
                         (240, "AlphaGo", "nd", {"sub": "围棋", "pad": 14})])
    f.text(763, 288, "这个循环里没有语言,", "sub")
    f.text(763, 306, "「策略」从奖励信号里试错学出", "sub")
    f.arrow([p1[3]["x1"], 246, 308, 246, 308, 100, b1["x0"], 100], r=8)
    f.arrow([b2["x1"], 210, 611, 210, 611, 96, r1[0]["x0"], 96], r=8)
    f.group(10, 352, 900, 116, "LLM 时代(p23–24)")
    g3 = f.box(199, 426, "GPT-3 少样本", "llm", sub="不更新梯度", pad=14)
    g4 = f.box(359, 426, "思维链 CoT", "llm", sub="写出中间步骤", pad=14)
    g5 = f.box(521, 426, "WebGPT", "tool", sub="2021-12 · 浏览网页", pad=14)
    g6 = f.box(707, 426, "MRKL", "tool", sub="2022 · 接专家模块", pad=14)
    f.right(g3, g4), f.right(g4, g5), f.right(g5, g6)
    f.group(10, 484, 900, 116, "「智能体」的爆发(p25)")
    e1 = f.box(203, 558, "ReAct", "nd", sub="2022.10", pad=14)
    e2 = f.box(326, 558, "ChatGPT", "llm", sub="2022.11.30", pad=14)
    e3 = f.box(456, 558, "GPT-4", "llm", sub="2023.3.14", pad=14)
    e4 = f.box(583, 558, "BabyAGI", "nd", sub="2023.3.28", pad=14)
    e5 = f.box(709, 558, "AutoGPT", "nd", sub="2023.3.30", pad=14)
    f.right(e1, e2), f.right(e2, e3), f.right(e3, e4), f.right(e4, e5)
    f.arrow([r1[2]["x1"], 240, 880, 240, 880, 344, g3["cx"], 344, g3["cx"], g3["y0"]], r=8)
    f.arrow([g6["x1"], 426, 884, 426, 884, 476, 220, 476, 220, e1["y0"]], r=8)
    return f


@fig("l01_agent_anatomy", "智能体的五个组件与 observe/act 外圈循环",
     "规划与推理(Think)与记忆(到目前为止的轨迹)汇入 LLM 核心;核心调用工具,动作作用到环境,环境再被观察,observe 与 act 构成外圈循环;对记忆的读写本身也是一种工具。")
def l01_agent_anatomy():
    f = Fig(920, 380)
    f.text(460, 32, "一条 ReAct 轨迹,把五个组件全带上了(p29)", "tb")
    plan = f.box(150, 105, "规划与推理", "nd", sub="轨迹里的 Think[…]", pad=14)
    mem = f.box(150, 215, "记忆", "data", sub="到目前为止的轨迹", pad=14)
    core = f.box(430, 160, "LLM 核心", "llm", sub="模型本身(the model)", pad=14)
    tools = f.box(720, 100, "工具", "tool", sub="检索 · 计算器 · 代码 · 搜索 …", pad=14)
    ghost = f.box(720, 195, "读 / 写记忆", "ghost", pad=12, h=36)
    env = f.box(420, 330, "环境", "data", sub="桌面操作系统 · 浏览器 · 移动应用 · 数据库 …", pad=14)
    f.arrow([plan["x1"], 105, 300, 105, 300, 145, core["x0"], 145], r=8)
    f.arrow([mem["x1"], 215, 300, 215, 300, 175, core["x0"], 175], r=8)
    f.arrow([core["x1"], 145, 560, 145, 560, 100, tools["x0"], 100], r=8)
    f.label(534, 139, "调用", "sub", bg=True)
    f.arrow([tools["x1"], 100, 880, 100, 880, 285, 500, 285, 500, env["y0"]], r=8)
    f.label(690, 289, "act:动作(工具调用 · 交互 · 响应)", "sub", bg=True)
    f.arrow([env["x0"], 330, 40, 330, 40, 160, core["x0"], 160], r=8)
    f.label(240, 164, "observe:观察", "sub", bg=True)
    f.text(60, 300, "观察与行动构成外圈循环(p30)", "s", "start")
    f.arrow([720, tools["y1"], 720, ghost["y0"]], cls="ln dash", r=0)
    f.text(720, 250, "对记忆的读写,本身也是一种工具(p32)", "sub")
    return f


@fig("l01_memory_stream", "生成式智能体的记忆:只追加的事件流、打分检索与反思写回",
     "感知把带时间戳的事件追加进记忆流;检索按新近度、重要性、相关性打分,取出被检索的记忆供行动使用;规划与反思接在记忆上,反思把更高层的结论写回,行动之后又回到感知,构成循环;右上角是 p47 的打分排序例子。")
def l01_memory_stream():
    f = Fig(920, 465)
    f.text(460, 24, "为什么需要专门的记忆(p45)", "tt")
    f.text(460, 46, "上下文窗口不可能装下全部事件流;", "t")
    f.text(460, 66, "即便装得下,也很难注意到相关事件、或把它们全部消化", "t")
    f.group(596, 74, 310, 102, "打分排序例(p47)")
    f.text(610, 118, "情人节派对 2.34,排第一", "good", "start")
    f.text(610, 137, "因子 0.91 · 0.63 · 0.80", "sub", "start")
    f.text(610, 156, "装饰品 2.21 · 研究派对点子 2.20", "sub", "start")
    perc = f.box(74, 215, "感知", "nd", sub="Perceive", pad=12)
    stream = f.box(265, 215, "", "data", w=260, h=200)
    f.text(265, 160, "记忆流(Memory Stream)", "tb", inside=stream)
    f.text(265, 181, "只追加 · 带时间戳", "sub", inside=stream)
    f.text(265, 207, "「桌子闲置」", "s", inside=stream)
    f.text(265, 229, "「Isabella Rodriguez 正在写日记」", "s", inside=stream)
    f.text(265, 251, "「Isabella 在看一部电影」", "s", inside=stream)
    f.text(265, 280, "新事件不断追加到流末尾 ↓", "sub", inside=stream)
    ret = f.box(521, 215, "检索", "tool", sub="新近度 · 重要性 · 相关性", pad=14)
    rm = f.box(715, 215, "被检索的记忆", "data", sub="Retrieved Memories", pad=14)
    act = f.box(845, 215, "行动", "nd", sub="Act", pad=12)
    f.right(perc, stream), f.right(stream, ret), f.right(ret, rm), f.right(rm, act)
    f.arrow([715, 176, 715, rm["y0"]], cls="ln dash", r=0)
    refl = f.box(265, 385, "反思", "llm", sub="Reflect", pad=12)
    plan = f.box(490, 385, "规划", "llm", sub="Plan", pad=12)
    f.arrow([245, stream["y1"], 245, refl["y0"]], r=0)
    f.arrow([285, refl["y0"], 285, stream["y1"]], r=0)
    f.text(232, 340, "读取", "sub", "end")
    f.text(298, 340, "更高层结论写回", "sub", "start")
    f.arrow([stream["x1"], 275, 490, 275, 490, plan["y0"]], r=8)
    f.arrow([act["x1"], 215, 906, 215, 906, 445, 74, 445, 74, perc["y1"]], r=8)
    f.label(470, 439, "一个循环(p45)", "sub", bg=True)
    f.text(896, 262, "答:「我最期待我正在 Hobbs 咖啡馆", "sub", "end")
    f.text(896, 280, "筹备的情人节派对!」", "sub", "end")
    return f


# ---------------------------------------------------------------- 第 2 讲 给开发者的 LLM


@fig("l02_autoregressive_chain", "链式法则:一句话的概率是一串条件概率的乘积",
     "以「The class was about agents .」为例:整句概率拆成逐词元的条件概率连乘,乘出 1.2×10^-17 这样极小的数;实践中为了数值稳定,改成取对数再求和;左边整项 P(x1:T) 就是语言模型本身。")
def l02_autoregressive_chain():
    f = Fig(920, 458)
    top = f.box(460, 64, "「The class was about agents .」", "data", tc="m")
    f.arrow([460, top["y1"], 460, 103], r=0)
    f.text(460, 126, '<tspan>P(x</tspan><tspan font-size="10" dy="3">1:T</tspan>'
                     '<tspan dy="-3">) = ∏ P(x</tspan><tspan font-size="10" dy="3">t</tspan>'
                     '<tspan dy="-3"> | x</tspan><tspan font-size="10" dy="3">&lt;t</tspan>'
                     '<tspan dy="-3">)</tspan>', "tb", raw=True)
    f.text(460, 150, "从第一个词元乘到最后一个词元,每一项是「给定之前词元时的概率」(p7)", "sub")
    facs = [("P(The)", "0.0377"), ("P(class|The)", "0.0001"), ("P(was|The, class)", "0.0344"),
            ("……", "中间还有两项(省略)"), ("P(.|之前全部)", "≈ 0.0252")]
    x, boxes = 104, []
    for label, sub in facs:
        w = round(max(tw(label, 12.5, True), tw(sub, 12.5)) + 36)
        boxes.append(f.box(x + w / 2, 200, label, "nd", tc="m", sub=sub))
        x += w + 16
    for a, b in zip(boxes, boxes[1:]):
        f.text((a["x1"] + b["x0"]) / 2, 205, "×", "sub")
    for b in boxes:                                    # 五项全部汇入一条「连乘」总线
        f.line([b["cx"], b["y1"], b["cx"], 254])
    f.line([boxes[0]["cx"], 254, boxes[-1]["cx"], 254])
    f.arrow([320, 254, 320, 316], r=0)
    f.label(332, 288, "全部连乘(p8)", "sub", "start")
    prod = f.box(320, 335, "连乘 = 1.2×10^-17", "nd", tc="warn", pad=16)
    logb = f.box(600, 335, "取对数再求和", "ok", sub="连乘变连加,数值上稳得多")
    f.arrow([prod["x1"], 335, logb["x0"], 335], r=0)
    f.label((prod["x1"] + logb["x0"]) / 2, 317, "为了数值稳定(p8)", "sub")
    f.note(264, 415, ["p9 点题:把左边的 P(x1:T) 圈出来——这一项,就是语言模型本身",
                      "语言模型就是一个能给你「任意词元序列的概率」的东西"])
    return f


@fig("l02_transformer_pipeline", "解码器 Transformer 全景:从文本到每个位置的词表分布",
     "左边整条流水线:文本先查表成词元向量、加上位置嵌入,穿过 N 个结构相同的 Transformer 块,经 LM Head 与 softmax,每个位置各输出一份对全词表的分布;右上是其中一个块的内部,右下是这份分布在训练与推理时各自的用法。")
def l02_transformer_pipeline():
    f = Fig(920, 560)
    f.group(10, 10, 400, 536, "解码器 Transformer:整条流水线(p28–60)")
    main = vchain(f, 210, [
        (76, "文本", "data", {"sub": "「The class was about」"}),
        (152, "词元嵌入", "tool", {"sub": "查表:每个词元一个向量"}),
        (228, "加位置嵌入", "tool", {"sub": "否则只是一袋无序的词元"}),
        (304, "N × Transformer 块", "llm", {"sub": "堆叠 N 份,结构完全相同"}),
        (380, "LM Head", "tool", {"sub": "投影到词表大小,再过 LayerNorm"}),
        (456, "softmax", "tool", {"sub": "每个位置:对全词表的一个分布"}),
    ])
    f.note(30, 508, ["后面三节(训练、推理、上下文工程)的工程问题,",
                     "几乎都能在这条流水线上找到对应的位置"], gap=21)
    # 右上:把流水线中间那个「块」打开
    f.group(430, 10, 480, 280, "一个 Transformer 块里面(p50–54)")
    vchain(f, 670, [(70, "多头因果自注意力层", "llm", {}), (126, "残差连接 + LayerNorm", "nd", {}),
                    (182, "前馈网络(Feed Forward)", "tool", {}), (238, "残差连接 + LayerNorm", "nd", {})])
    blk = main[3]
    f.arrow([blk["x1"], blk["cy"], 410, blk["cy"], 410, 270, 430, 270], cls="ln dash", mk="a", r=8)
    f.label(356, 290, "打开块内部", "sub")
    # 右下:每个位置一份 softmax 的两种用法
    f.group(430, 310, 480, 236, "softmax 每个位置各一份:训练与推理(p60)")
    c = f.box(670, 396, "每个位置一个分布", "data")
    f.arrow([670, c["y1"], 670, 443, 545, 443, 545, 471], r=8)
    f.arrow([670, c["y1"], 670, 443, 795, 443, 795, 471], r=8)
    f.box(545, 490, "训练:同时预测下一个词元", "nd")
    f.box(795, 490, "推理:取最后一个位置", "nd")
    sm = main[5]
    f.arrow([sm["x1"], sm["cy"], 430, sm["cy"]], cls="ln dash", r=0)
    f.label(376, 440, "两种用法", "sub")
    return f


@fig("l02_prefill_decode", "推理的两个阶段:prefill 整段并行,decode 逐词元",
     "prefill 一次并行算完整段提示词并把 KV 存进缓存;之后进入 decode,每步只用新词元的 q 乘历史的 K、V,输出的词元也存进缓存。下排:两段在 roofline 图上的瓶颈,和对应的两个延迟指标。")
def l02_prefill_decode():
    f = Fig(920, 452)
    f.text(460, 30, "LLM 推理分成两段:先 prefill,后 decode(p123)", "t")
    f.group(10, 48, 430, 292, "prefill:整段并行(p123–124)")
    pf = vchain(f, 225, [(112, "提示词", "data", {"sub": "「The quick brown fox」"}),
                         (190, "整段并行前向", "llm", {"sub": "整段一起进,一次算完整的 QKᵀ 矩阵"}),
                         (268, "KV 缓存", "data", {"sub": "四个词元的 KV 同时算出并缓存"})])
    f.text(225, 323, "一整句的所有位置同时算(p61)", "sub")
    f.group(480, 48, 430, 292, "decode:逐词元生成(p123–133)")
    dc = vchain(f, 695, [(112, "KV 缓存", "data", {"sub": "历史词元的 K、V 都存下来"}),
                         (190, "乘上历史词元的 Kᵀ、V", "llm", {"sub": "每步只有一个新词元,不必重算"}),
                         (268, "输出一个词元", "ok", {"sub": "「jumps」「over」,每步一个"})])
    f.text(695, 323, "代价:这块内存随历史长度增长(p133)", "sub")
    f.arrow([dc[2]["x1"], 268, 856, 268, 856, 112, dc[0]["x1"], 112], cls="ln dash", mk="a", r=8)
    f.label(856, 190, "生成的词元\n也存进缓存", "sub", bg=True)
    f.arrow([pf[2]["x1"], 268, 463, 268, 463, 112, dc[0]["x0"], 112], r=8)
    f.label(410, 250, "之后进入 decode(p123)", "sub", bg=True)
    # 下排:两段的瓶颈(roofline,p134)与两个延迟指标(p135)
    f.arrow([132, 340, 132, 364], cls="ln dash", r=0)
    f.arrow([366, 340, 366, 364], cls="ln dash", r=0)
    f.arrow([603, 340, 603, 364], cls="ln dash", r=0)
    f.arrow([816, 340, 816, 364], cls="ln dash", r=0)
    f.box(132, 400, "计算受限", "nd", tc="warn", h=72, sub="prefill 在 roofline 图右侧\n大矩阵乘法把 GPU 算力喂饱")
    f.box(366, 400, "首词元时间", "nd", h=72, sub="≈ prefill 的耗时\n决定「等多久开始看到字」")
    f.box(603, 400, "带宽受限", "nd", tc="warn", h=72, sub="decode 在 roofline 图左侧\n整份 KV 缓存要从显存读一遍")
    f.box(816, 400, "每输出词元时间", "nd", h=72, sub="decode 每步的耗时\n决定「字蹦得多快」")
    return f


# ---------------------------------------------------------------- 第 3 讲 构建基石:检索增强生成 RAG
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


# ---------------------------------------------------------------- 第 4 讲 工具调用与函数调用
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


# ---------------------------------------------------------------- 第 5 讲 框架与编排
# 第 5 讲:框架版图(控制流光谱)/ DSPy 优化器(GEPA 循环)/ Temporal 持久执行

@fig("l05_framework_landscape", "框架版图:控制流光谱上的模型、工作流、智能体,外加可靠性与可观测性",
     "顶部光谱从模型到工作流再到智能体,可控性下降、自主性上升;中间三列给出每一档的代表框架与分工,并标出对应本讲第 2、3、4 节;底部是光谱之外的可靠性与可观测性两类专门框架,同属 Part 3。")
def framework_landscape():
    f = Fig(920, 548)
    f.group(10, 10, 900, 128, "控制流光谱:下一步做什么,由谁决定?(p14)")
    f.arrow([60, 90, 860, 90], r=0)
    f.box(170, 90, "模型", "data", sub="只是更大系统里的一小部分")
    f.box(460, 90, "工作流", "tool", sub="逻辑与编排写在程序里")
    f.box(750, 90, "智能体", "llm", sub="控制流是 AI 模型的职责")
    f.label(66, 82, "更可控", "sub", "end")
    f.label(854, 82, "更自主", "sub", "start")
    f.line([170, 118, 170, 154], "ln dash", r=0)
    f.line([460, 118, 460, 154], "ln dash", r=0)
    f.line([750, 118, 750, 154], "ln dash", r=0)
    chip = dict(h=30, pad=12)
    f.group(10, 154, 292, 210, "「模型」级(p14)")
    f.box(156, 210, "OpenAI API · Anthropic API", "data", **chip)
    f.box(156, 256, "LiteLLM", "data", **chip)
    f.text(156, 300, "统一调用多家 API", "sub")
    f.text(156, 334, "属于课程前几讲", "sub")
    f.group(314, 154, 292, 210, "「工作流」级(p14)")
    f.box(460, 210, "DSPy", "tool", **chip)
    f.box(460, 256, "LangGraph", "tool", **chip)
    f.text(460, 300, "把多次调用、工具和逻辑组织成一个程序", "sub")
    f.text(460, 334, "Part 1 → 本讲第 2 节", "acc")
    f.group(618, 154, 292, 210, "「智能体」级 harness(p14)")
    f.box(764, 210, "SWE-agent", "llm", **chip)
    f.box(764, 256, "OpenHands", "llm", **chip)
    f.text(764, 300, "给模型一个能自主行动的完整环境", "sub")
    f.text(764, 334, "Part 2 → 本讲第 3 节", "acc")
    f.group(10, 380, 445, 120, "可靠性(p15–16)")
    f.box(120, 428, "Temporal", "tool", **chip)
    f.text(176, 432, "长时间运行的工作流,挂了也能续上", "sub", "start")
    f.text(120, 478, "Part 3 → 本讲第 4 节", "acc")
    f.group(467, 380, 443, 120, "可观测性(p15–16)")
    f.box(560, 428, "Langfuse", "tool", **chip)
    f.box(655, 428, "MLflow", "tool", **chip)
    f.text(704, 432, "把系统内部发生的事记录下来", "sub", "start")
    f.text(688, 478, "Part 3 → 本讲第 4 节", "acc")
    f.text(460, 528, "选哪个位置,问两件事:步骤能不能提前写出来?出错时希望谁负责改道?(p16)", "s")
    return f


@fig("l05_gepa_loop", "GEPA 优化循环:小模型干活,大模型反思,只改指令文本",
     "上面一条是备料:50 封带金标准标签的邮件切成 30 条训练、20 条测试,指标逐字段精确匹配并返回反馈。左下是被调优的小模型的循环:预测、打分、大模型反思、换上新指令;右侧同一测试集上从 55.0% 提到 100.0%,追平大模型;底部:唯一被改的是指令文本。")
def gepa_loop():
    f = Fig(920, 552)
    f.group(10, 10, 900, 104, "备好数据与指标(p37–39)")
    d1 = f.box(128, 68, "50 封带金标准标签的邮件", "data", sub="data/emails.json", pad=12)
    d2 = f.box(330, 68, "30 训练 / 20 测试", "data", sub="固定种子打散后切分", pad=12)
    d3 = f.box(566, 68, "指标:全对才 1 分", "tool", sub="日期 · 开始 · 时长 精确匹配", pad=12)
    d4 = f.box(790, 68, "feedback 一并返回", "ok", sub="逐字段写 expected/got", pad=12)
    f.right(d1, d2), f.right(d2, d3), f.right(d3, d4)
    f.group(10, 130, 560, 300, "GEPA 优化循环(p42)")
    prog = f.box(150, 196, "小模型程序", "llm", sub="gemma-3-12b-it,被调优")
    metric = f.box(400, 196, "指标评分", "tool", sub="打分,并写出 feedback")
    refl = f.box(400, 330, "反思模型(大模型)", "llm", sub="看错题、总结教训")
    f.right(prog, metric)
    f.label(282, 186, "预测", "sub")
    f.down(metric, refl)
    f.label(412, 266, "feedback:错在哪", "sub", "start")
    f.arrow([refl["x0"], 330, 40, 330, 40, 196, prog["x0"], 196], cls="ln ln-acc", mk="ar", r=8)
    f.label(190, 348, "新指令:只改指令文本", "acc")
    f.text(400, 392, "预算:max_metric_calls=100,约 3 分钟", "sub")
    f.arrow([300, 96, 300, 113, 220, 113, 220, 168], r=8)
    f.label(262, 108, "训练集", "sub")
    f.group(586, 130, 324, 300, "同一测试集 20 条(p40–43)")
    s1 = f.box(748, 190, "大模型合理性检查", "llm", sub="gpt-5.4-nano · 20/20(100.0%)")
    s2 = f.box(748, 272, "小模型 · 优化前", "llm", sub="11/20(55.0%)")
    s3 = f.box(748, 354, "小模型 · 优化后", "ok", sub="20/20(100.0%)")
    f.down(s1, s2), f.down(s2, s3)
    f.label(760, 234, "换小模型", "sub", "start")
    f.label(760, 316, "GEPA 之后", "sub", "start")
    f.arrow([refl["x1"], 330, 560, 330, 560, 354, s3["x0"], 354], cls="ln dash", mk="a", r=8)
    f.label(616, 342, "优化后的程序", "sub")
    f.group(10, 446, 900, 92, "GEPA 实际改了什么(p44)")
    f.text(28, 492, "唯一被改的是签名里的指令文本:从一句「Extract event details from an email.」", "s", "start")
    f.text(28, 514, "长成含输入 / 输出格式与抽取规则的完整说明,小模型追平大模型", "s", "start")
    g1 = f.box(650, 496, "一句话", "ghost", h=30, pad=12)
    g2 = f.box(790, 496, "一大段规范", "ok", h=30, pad=12)
    f.right(g1, g2)
    return f


@fig("l05_temporal_durable", "Temporal 的执行模型:worker 跑代码,服务端管历史,挂了也能续上",
     "左边 worker 里跑着 Workflow 与 Activity;右边服务端用两个分开的队列发任务,把每一步写进执行历史并落盘。下面是持久执行的保证:worker 半路被杀,再起一个就能从记录重放恢复,已做的步骤不会重跑。")
def temporal_durable():
    f = Fig(920, 480)
    f.group(10, 10, 400, 300, "Worker:代码真正跑在这里(p97)")
    wf = f.box(210, 84, "Workflow(工作流)", "llm", h=74, sub="把活动串起来,规定失败后怎么办\n跑在 Workflow Worker 里")
    act = f.box(210, 200, "Activity(活动)", "tool", h=74, sub="会失败:超时、限流、抛错\n跑在 Activity Worker 里")
    f.down(wf, act)
    f.label(224, 146, "安排执行", "sub", "start")
    f.note(24, 262, ["工作流必须确定性,服务端靠重放恢复"])
    f.group(440, 10, 470, 300, "服务端:队列、历史与状态(p98)")
    q1 = f.box(560, 84, "Workflow 队列", "data", h=36, pad=14)
    q2 = f.box(520, 200, "Activity 队列", "data", h=36, pad=14)
    hist = f.box(790, 200, "执行历史与状态", "data", sub="每一步都记录,落盘到存储")
    f.text(560, 134, "分开的两个任务队列", "sub")
    f.text(790, 283, "「程序跑到哪了」放进可靠存储", "sub")
    f.arrow([q1["x0"], 84, wf["x1"], 84], r=0)
    f.label(430, 76, "领活", "sub")
    f.arrow([q2["x0"], 200, act["x1"], 200], r=0)
    f.label(375, 192, "领活", "sub")
    f.arrow([290, 237, 290, 258, 790, 258, 790, hist["y1"]], r=8)
    f.label(540, 250, "每一步都写进历史", "sub")
    f.group(10, 326, 900, 140, "持久执行:worker 挂了,历史才是真相(p98)")
    b1 = f.box(150, 402, "worker 半路被杀", "nd", h=36, pad=14)
    b2 = f.box(450, 402, "再起一个 worker", "tool", h=36, pad=14)
    b3 = f.box(750, 402, "工作流从历史恢复,接着跑", "ok", h=36, pad=14)
    f.right(b1, b2), f.right(b2, b3)
    f.label(296, 394, "换台机器也行", "sub")
    f.label(589, 394, "从记录重放", "sub")
    f.text(28, 446, "状态在服务端:worker 死了查询仍是 RUNNING;已记录的结果不会重跑。", "s", "start")
    return f


# ---------------------------------------------------------------- 第 6 讲 智能体设计模式与脚手架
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


# ---------------------------------------------------------------- 第 7 讲 智能体记忆架构
# 第 7 讲 智能体记忆:三张示意图

@fig("l07_coala_memory", "CoALA 记忆架构:工作记忆为枢纽,三类长期记忆各有检索、学习两条通路",
     "决策程序用决策树从候选里挑出行动,经提示—解析与程序性记忆交互;工作记忆一边向环境发出动作、一边接收观察;每类长期记忆都有绿色的检索箭头把内容读进工作记忆,也都有红色的学习箭头把新内容写回去。")
def l07_coala_memory():
    f = Fig(920, 572)
    dp = f.box(460, 70, "决策程序", "llm", sub="决策树:从候选里挑行动")
    wm = f.box(460, 196, "工作记忆", "nd", sub="观察 · 目标 · 用户输入 · 内部推理")
    env = f.box(800, 196, "环境", "nd", sub="对话 · 物理 · 数字")
    f.down(dp, wm)
    f.label(478, 136, "挑出行动", "sub", "start")
    # 工作记忆 ↔ 环境:动作出去,观察进来
    f.arrow([wm["x1"], 184, env["x0"], 184], r=0)
    f.arrow([env["x0"], 208, wm["x1"], 208], r=0)
    f.label(655, 172, "动作", "sub")
    f.label(655, 228, "观察", "sub")
    # 三类长期记忆:程序性 / 语义 / 情景
    f.group(60, 396, 800, 126, "三类长期记忆(p16)")
    proc = f.box(180, 466, "程序性记忆", "llm", sub="LLM 权重 · 智能体代码")
    sem = f.box(460, 466, "语义记忆", "data", sub="关于世界的事实")
    ep = f.box(740, 466, "情景记忆", "data", sub="过去行为轨迹 · 原始日志")
    # 决策程序经提示—解析与程序性记忆交互
    f.arrow([dp["x0"], 70, 40, 70, 40, proc["cy"], proc["x0"], proc["cy"]], r=8)
    f.label(240, 50, "提示—解析", "sub")
    # 每类长期记忆两条通路:检索(读)向上,学习(写)向下
    f.arrow([235, proc["y0"], 235, 330, 350, 330, 350, wm["y1"]], cls="ln ln-ok", mk="ag", r=8)
    f.arrow([390, wm["y1"], 390, 360, 261, 360, 261, proc["y0"]], cls="ln ln-acc", mk="ar", r=8)
    f.arrow([440, sem["y0"], 440, wm["y1"]], cls="ln ln-ok", mk="ag", r=0)
    f.arrow([480, wm["y1"], 480, sem["y0"]], cls="ln ln-acc", mk="ar", r=0)
    f.label(419, 314, "检索", "sub", "end")
    f.label(505, 348, "学习", "sub")
    f.arrow([758, ep["y0"], 758, 330, 570, 330, 570, wm["y1"]], cls="ln ln-ok", mk="ag", r=8)
    f.arrow([530, wm["y1"], 530, 368, 716, 368, 716, ep["y0"]], cls="ln ln-acc", mk="ar", r=8)
    f.text(60, 552, "检索(读)与学习(写)两条通路,正是后面所有架构都要回答的两件事", "s", "start")
    return f


@fig("l07_memgpt_layers", "MemGPT:给 LLM 记忆工具,像操作系统一样分层放置记忆",
     "上下文窗口是内存,分系统指令、工作上下文、FIFO 队列三段,右侧是本轮生成的输出缓冲;窗口外挂档案存储、召回存储两块磁盘,函数执行器替模型读写,队列管理器负责消息进出,三种记忆各有各的存取方式。")
def l07_memgpt_layers():
    f = Fig(920, 436)
    f.text(460, 30, "关键洞见:给 LLM 工具,让它管理自己的记忆(p43)", "tb")
    # 左:上下文窗口 = 内存,从上到下三段,右侧是输出缓冲
    f.group(20, 56, 374, 334, "上下文窗口 = 内存(如 8k 词元)(p43)")
    f.box(155, 132, "系统指令", "nd", w=190, sub="只读 · 静态")
    wc = f.box(155, 212, "工作上下文", "data", w=190, sub="可读写 · 经函数写入")
    fq = f.box(155, 292, "FIFO 队列", "data", w=190, sub="可读写 · 队列管理器写入")
    f.box(320, 132, "输出缓冲", "nd", w=100, h=56)
    f.text(207, 358, "工作记忆不用搜:它本来就在上下文里(p46)", "sub")
    # 中:两个管理者;右:两块「磁盘」
    ex = f.box(520, 212, "函数执行器", "tool", sub="替模型执行记忆函数")
    qm = f.box(520, 360, "队列管理器", "tool", sub="负责消息的进出")
    arch = f.box(790, 160, "档案存储", "data", sub="向量数据库 · 语义相似度取回")
    rec = f.box(790, 360, "召回存储", "data", sub="字符串 / 日期查询")
    f.arrow([ex["x0"], 212, wc["x1"], 212], r=0)
    f.label(348, 200, "写入 / 替换", "sub")
    f.arrow([560, ex["y0"], 560, 160, arch["x0"], 160], r=8)
    f.label(630, 148, "读写", "sub")
    f.arrow([560, ex["y1"], 560, 300, rec["cx"], 300, rec["cx"], rec["y0"]], r=8)
    f.label(670, 290, "读", "sub")
    f.arrow([500, qm["y0"], 500, fq["cy"], fq["x1"], fq["cy"]], r=8)
    f.label(375, 280, "消息进出", "sub")
    f.arrow([qm["x1"], 360, rec["x0"], 360], r=0)
    f.label(650, 348, "写入", "sub")
    f.text(460, 416, "三种记忆,三种存取方式,一一对应(p44)", "s")
    return f


@fig("l07_mem0_extract_update", "Mem0:提取—更新两阶段维护记忆,裁决动作只有四个",
     "提取阶段从数据库取回会话摘要和过去消息,连同最近 m 条消息交给 LLM,抽出候选记忆;更新阶段按相似度取回旧记忆,LLM 用工具调用对每条裁决,动作只有 ADD、UPDATE、DELETE、NOOP,结果写回数据库。")
def l07_mem0_extract_update():
    f = Fig(920, 596)
    f.text(460, 30, "记忆维护不必打断主对话(p64)", "s")
    db = f.box(770, 325, "数据库", "data", w=170, h=510)
    f.text(770, 185, "会话摘要", "s", inside=db)
    f.text(770, 213, "过去消息", "s", inside=db)
    f.text(770, 417, "旧记忆", "s", inside=db)
    # 提取阶段:摘要、历史 + 最近 m 条消息 → LLM → 候选记忆
    f.group(30, 70, 610, 240, "提取阶段(p63)")
    msg = f.box(170, 190, "最近 m 条消息", "data")
    ext = f.box(360, 190, "LLM", "llm", sub="抽出新的候选记忆")
    cand = f.box(360, 268, "新提取的记忆", "data")
    f.right(msg, ext)
    f.down(ext, cand)
    # 更新阶段:候选记忆 + 按相似度取回的旧记忆 → LLM 工具调用逐条裁决
    f.group(30, 340, 610, 240, "更新阶段(p63)")
    upd = f.box(360, 410, "LLM", "llm", sub="用工具调用对每条裁决")
    f.down(cand, upd)
    acts = []
    for cx, name, cls in ((130, "ADD", "ok"), (260, "UPDATE", "nd"), (390, "DELETE", "nd"), (520, "NOOP", "ghost")):
        b = f.box(cx, 510, name, cls, w=76, h=30, pad=12, tc="m")
        f.arrow([360, upd["y1"], 360, 462, cx, 462, cx, b["y0"]], r=8)
        acts.append(b)
    # 裁决结果写回数据库
    for b in acts:
        f.line([b["cx"], b["y1"], b["cx"], 545])
    f.arrow([130, 545, db["x0"], 545], r=0)
    f.label(600, 533, "写回数据库", "sub")
    # 数据库向两个阶段供给材料
    f.arrow([db["x0"], 190, ext["x1"], 190], r=0)
    f.label(542, 178, "会话摘要 + 过去消息", "sub")
    f.arrow([db["x0"], 410, upd["x1"], 410], r=0)
    f.label(548, 398, "按相似度取回 top-s' 条旧记忆", "sub")
    return f


# ---------------------------------------------------------------- 第 8 讲 多智能体系统
# 第 8 讲(多智能体系统)的三张示意图。
# 只含三个 @fig 函数;Fig / fig / f.box 等都由 harness 注入的 make_diagrams 命名空间提供,不要 import。

@fig("l08_orchestration_topologies", "四种编排拓扑:差异全在箭头的走向上",
     "独立:输入分给互不交换中间消息的智能体,由聚合器合并或挑选;中心化:编排器与每个工人一对往返箭头;去中心化:共享留言板全对全通信;混合:保留编排器,工人之间按规则直连。")
def l08_orchestration_topologies():
    f = Fig(920, 600)
    small = dict(h=30, pad=10, tc="s")
    # (a) 独立(p18):输入分出三支,智能体之间没有任何连线,末尾由聚合器收口
    f.group(10, 10, 445, 282, "(a) 独立:互不通信(p18)")
    src = f.box(58, 120, "输入", "data", **small)
    ags = [f.box(185, y, f"智能体 {i}", "llm", w=96, **small) for i, y in ((1, 72), (2, 120), (3, 168))]
    agg = f.box(322, 120, "聚合器", "tool", **small)
    for a in ags:
        if a["cy"] == 120:
            f.right(src, a)
            f.right(a, agg)
        else:
            f.arrow([src["x1"], 120, 111, 120, 111, a["cy"], a["x0"], a["cy"]], r=8)
            f.arrow([a["x1"], a["cy"], 256, a["cy"], 256, 120, agg["x0"], 120], r=8)
    f.right(agg, f.box(418, 120, "结果", "ok", **small))
    f.note(28, 232, ["聚合器合并输出,或在多个输出中挑选", "权衡:能并行,但互相看不到中间发现"], gap=19)
    # (b) 中心化(p19):编排器与每个工人一对往返箭头,工人之间只有虚线
    f.group(465, 10, 445, 282, "(b) 中心化:编排器统管(p19)")
    orc = f.box(688, 66, "编排器", "llm", w=110, **small)
    ws = [f.box(cx, 162, f"工人 {i}", "llm", w=96, **small) for i, cx in ((1, 572), (2, 688), (3, 804))]
    for w_ in ws:
        f.arrow([w_["cx"] + 10, orc["y1"], w_["cx"] + 10, w_["y0"]], r=0)
        f.arrow([w_["cx"] - 10, w_["y0"], w_["cx"] - 10, orc["y1"]], r=0)
    f.line([ws[0]["x1"], 162, ws[1]["x0"], 162], "ln dash", r=0)
    f.line([ws[1]["x1"], 162, ws[2]["x0"], 162], "ln dash", r=0)
    f.label(704, 118, "分派", "sub", "start")
    f.label(672, 118, "返回", "sub", "end")
    f.note(483, 232, ["拆分、分派、整合都由编排器决定", "权衡:协调简单,但编排器可能成瓶颈"], gap=19)
    # (c) 去中心化(p20):没有中央指挥,一块共享留言板,全对全
    f.group(10, 306, 445, 282, "(c) 去中心化:留言板全对全(p20)")
    mb = f.box(232, 372, "共享留言板", "data", w=170, **small)
    ags = [f.box(cx, 470, f"智能体 {i}", "llm", w=96, **small) for i, cx in ((1, 96), (2, 232), (3, 368))]
    for a in ags:
        f.arrow([a["cx"] - 8, mb["y1"], a["cx"] - 8, a["y0"]], r=0)
        f.arrow([a["cx"] + 8, a["y0"], a["cx"] + 8, mb["y1"]], r=0)
    f.label(232, 428, "全对全:都能发、都能读", "sub", bg=True)
    f.note(28, 530, ["没有中央指挥:智能体可派生子智能体", "适用:大规模的独立探索与发现"], gap=19)
    # (d) 混合(p21):保留编排器,工人之间按规则直连(被叉掉的连线 = 不能随便连)
    f.group(465, 306, 445, 282, "(d) 混合:编排器 + 按规则直连(p21)")
    orc = f.box(688, 362, "编排器", "llm", w=110, **small)
    ws = [f.box(cx, 470, f"工人 {i}", "llm", w=96, **small) for i, cx in ((1, 572), (2, 688), (3, 804))]
    f.arrow([668, orc["y1"], 668, 412, 572, 412, 572, ws[0]["y0"]], r=8)
    f.arrow([708, orc["y1"], 708, 412, 804, 412, 804, ws[2]["y0"]], r=8)
    f.arrow([683, orc["y1"], 683, ws[1]["y0"]], r=0)
    f.arrow([693, ws[1]["y0"], 693, orc["y1"]], r=0)
    f.arrow([ws[0]["x1"], 462, ws[1]["x0"], 462], r=0)
    f.arrow([ws[1]["x0"], 478, ws[0]["x1"], 478], r=0)
    f.line([ws[1]["x1"], 470, ws[2]["x0"], 470], "ln dash", r=0)
    f.line([739, 465, 753, 475], "ln-acc", r=0)
    f.line([753, 465, 739, 475], "ln-acc", r=0)
    f.label(630, 508, "需要协调时直连", "sub")
    f.label(786, 508, "不能随便连", "sub")
    f.note(483, 530, ["全局统管 + 局部灵活", "代价:要为谁负责什么、什么可共享立下规则"], gap=19)
    return f


@fig("l08_a2a_handshake", "A2A 协议:发现、任务、通知与产物",
     "客户端先请求远端智能体的智能体卡(名称、提供方、能力、技能、认证);发出的消息被接受为可追踪的任务;边干活边推送通知、来回补消息;完工后响应与产物回传。")
def l08_a2a_handshake():
    f = Fig(920, 574)
    X = {"cli": 250, "srv": 690}
    f.box(250, 46, "客户端智能体", "llm", w=180)
    f.box(690, 46, "远端智能体(服务端)", "tool", w=200)
    f.line([250, 65, 250, 505], "ln dash", r=0)
    f.line([690, 65, 690, 505], "ln dash", r=0)

    def msg(y, a, b, name, desc=None, dash=False, ok=False):
        cls, mk = "ln", "a"
        if ok:
            cls, mk = "ln ln-ok", "ag"
        if dash:
            cls += " dash"
        f.arrow([X[a], y, X[b], y], cls=cls, mk=mk, r=0)
        cx = (X[a] + X[b]) / 2
        f.label(cx, y - 9, name, "m")
        if desc:
            f.label(cx, y + 20, desc, "sub")

    msg(118, "cli", "srv", "① 请求智能体卡(发现 Discovery)", "通信从请求智能体卡开始(p48)")
    msg(178, "srv", "cli", "智能体卡(Agent Card)", "名称 · 提供方 · 能力 · 技能 · 认证(p47)", dash=True)
    msg(240, "cli", "srv", "② 消息(Message + Part)", "服务端接受为可追踪的任务")
    f.box(690, 302, "任务(Task)", "data", w=170, h=36)
    msg(356, "srv", "cli", "③ 推送通知(Push Notifications)1…n", "边干活,边同步进度", dash=True)
    msg(408, "cli", "srv", "④ 补充消息")
    msg(436, "srv", "cli", "补充回复", dash=True)
    f.label(470, 456, "双方边干边来回补消息", "sub")
    msg(492, "srv", "cli", "⑤ 响应 + 产物(Artifact)", "任务结果作为产物回传", dash=True, ok=True)
    f.note(30, 534, ["A2A 只管智能体之间:为发现、消息传递与产物共享提供标准化(p45、p49);",
                     "每个智能体连自己的工具(数据库、Web API、文件系统、GitHub、Slack)仍走 MCP(p46)。"])
    return f


@fig("l08_magentic_one_loop", "Magentic-One:任务台账与进度台账驱动的控制循环",
     "编排器先建任务台账;每一轮更新进度台账并自问五问:完成了就报告答案;没进展且停滞超过 2 就回任务台账重新规划;否则指派下一个工人观察并行动,再进入下一轮。")
def l08_magentic_one_loop():
    f = Fig(920, 580)
    f.text(250, 58, "编排器维护任务台账,把工作和计划分发给工人(p55)", "sub")
    tl = f.box(250, 100, "任务台账(Task Ledger)", "data", w=270, h=56, sub="开始时创建;重规划时更新")
    pl = f.box(250, 210, "进度台账(Progress Ledger)", "tool", w=270, h=56, sub="每一轮更新,连续自问五个问题")
    d1 = f.diamond(250, 315, "任务完成?")
    rep = f.box(620, 315, "报告最终答案", "ok", w=160, h=56, sub="或一个有根据的猜测")
    d2 = f.diamond(250, 430, "没进展且停滞 > 2?")
    wk = f.box(620, 430, "工人智能体 ×4:观察并行动", "nd", w=390, h=56, pad=14,
               sub="Coder · ComputerTerminal · WebSurfer · FileSurfer")
    f.down(tl, pl)
    f.label(250, 158, "每一轮", "sub", bg=True)
    f.down(pl, d1)
    f.right(d1, rep, cls="ln ln-ok", mk="ag")
    f.label(430, 303, "是", "sub")
    f.down(d1, d2)
    f.label(262, 376, "否", "sub", "start")
    f.right(d2, wk)
    f.label(387, 418, "否:指派工人", "sub")
    f.arrow([d2["x0"], 430, 60, 430, 60, 100, tl["x0"], 100], cls="ln ln-acc dash", mk="ar", r=8)
    f.label(60, 268, "是:重新规划", "sub", bg=True)
    f.arrow([wk["x1"], 430, 856, 430, 856, 210, pl["x1"], 210], r=8)
    f.label(620, 200, "观察并行动,进入下一轮", "sub")
    f.note(430, 95, ["任务台账里记什么(p55):", "已验证的事实 · 待查的事实 · 待推导的事实", "有根据的猜测 · 任务计划"], gap=20)
    f.note(40, 505, ["进度台账每轮自问五问(p55):", "任务完成了吗?有没有无效循环?有进展吗?", "下一个发言者是谁?给他什么指令?"], gap=20)
    return f


# ---------------------------------------------------------------- 第 9 讲 优化:测试时计算与提示优化
# 第 9 讲(优化)的三张示意图。
# 只含三个 @fig 函数;Fig / fig / f.box 等都由 harness 注入的 make_diagrams 命名空间提供,不要 import。

@fig("l09_miprov2_pipeline", "MIPROv2 三步流水线:引导示范、有根据的指令提案、贝叶斯搜组合",
     "以鸢尾花分类程序为例:第一步把训练输入跑过程序与指标,整条保留得分高的轨迹;第二步把程序摘要、数据摘要、成功轨迹、提示技巧四类信息喂给提案 LLM,产出 N 条指令候选;第三步用贝叶斯代理模型维护每条指令与每组示范的信念,按信念采样组合、以 minibatch 更新,搜完输出优化后的模块。")
def l09_miprov2_pipeline():
    f = Fig(920, 632)
    f.text(460, 30, "例:鸢尾花分类 classify_iris(ptl_len, ptl_wid, sep_len, sep_wid) → species(p26)", "m")
    # 第 1 步 引导示范(p27–34):训练输入 → 程序 → 指标,得分高整条保留、得分差整条作废
    f.group(10, 44, 900, 162, "第 1 步 引导示范:训练输入过程序、过指标,按得分留整条轨迹(p27–34)")
    ti = f.box(105, 140, "训练输入", "data", h=36)
    pg = f.box(225, 140, "程序", "tool", h=36)
    mt = f.box(370, 140, "指标", "tool", h=36)
    ok1 = f.box(680, 140, "成功轨迹", "ok", sub="测量值 + rationale + answer")
    f.right(ti, pg)
    f.right(pg, mt)
    f.right(mt, ok1, cls="ln ln-ok", mk="ag")
    f.label(495, 128, "得分高:整条保留", "good")
    f.text(680, 186, "得分差:预测、理由、输出整条作废(p32)", "acc")
    # 第 2 步 有根据的指令提案(p35–47):四类信息 → 提案 LLM → N 条候选
    f.group(10, 220, 900, 196, "第 2 步 有根据的指令提案(p35–47)")
    f.group(26, 256, 460, 146, "四类信息", "wgrp")
    f.box(155, 312, "程序感知接地", "nd", h=36)
    f.box(355, 312, "数据感知接地", "nd", h=36)
    f.box(155, 368, "成功引导轨迹", "nd", h=36)
    f.box(355, 368, "提示技巧", "nd", h=36)
    llm = f.box(620, 342, "提案 LLM", "llm", h=36)
    cand = f.box(790, 342, "N 条指令候选", "data", sub="第 3 步的指令集合")
    f.arrow([486, 342, llm["x0"], 342], r=0)
    f.right(llm, cand)
    f.text(500, 396, "技巧一次展示一条:发挥创意、高风险场景、人设、简洁(p44)", "sub", "start")
    # 第 3 步 贝叶斯搜组合(p48–63):信念 → 采样 → minibatch 更新信念
    f.group(10, 430, 900, 188, "第 3 步 贝叶斯搜组合:信念 → 采样 → minibatch 更新(p48–63)")
    bl = f.box(117, 515, "指令与示范的信念", "data", sub="每条指令、每组示范各一根")
    sp = f.box(339, 515, "按信念采样组合", "tool", sub="例:指令 1 + 示范组 2")
    mb = f.box(549, 515, "minibatch 过指标", "tool", sub="抽一批训练数据跑程序")
    fin = f.box(805, 515, "优化后的模块", "ok", sub="高风险指令 + 引导示范")
    f.right(bl, sp)
    f.right(sp, mb)
    f.right(mb, fin)
    f.label(671, 498, "搜完输出", "sub")
    f.arrow([mb["cx"], mb["y1"], mb["cx"], 564, bl["cx"], 564, bl["cx"], bl["y1"]],
            cls="ln ln-ok", mk="ag", r=8)
    f.label(367, 582, "更新信念,重复 num_batches 次", "sub")
    f.text(500, 600, "minibatch 便宜但噪声大,完整评测贵但准,两者交替(p53)", "sub", "start")
    return f


@fig("l09_ppo_vs_grpo", "PPO 与 GRPO:常驻模型、每步训练与按词元步骤的对比",
     "左面板 PPO:输出要过参考、奖励、价值三个模型,经 GAE 合成优势,每步更新策略与价值。右面板 GRPO:生成一组输出,每条拿整条奖励,组内做 z 标准化得到优势,每步只更新策略,参考模型的 KL 是唯一的按词元步骤。下方表格逐项对比三个痛点与 GRPO 的回应。")
def l09_ppo_vs_grpo():
    f = Fig(920, 544)
    # 左:PPO(p83–87):q → 策略 → o,参考/奖励/价值三模型 → GAE → 优势 A → 更新
    f.group(10, 10, 463, 380, "PPO:常驻四个模型(p83–87)")
    q = f.box(75, 78, "查询 q", "data", h=36)
    pol = f.box(210, 78, "策略模型", "llm", sub="要训练")
    o = f.box(345, 78, "输出 o", "nd", h=36)
    f.right(q, pol)
    f.right(pol, o)
    ref = f.box(95, 170, "参考模型", "llm", sub="冻结:按词元 KL")
    rew = f.box(243, 170, "奖励模型", "llm", sub="冻结:整条奖励")
    val = f.box(393, 170, "价值模型", "llm", sub="训练:按词元价值")
    f.arrow([o["cx"], o["y1"], o["cx"], 110, ref["cx"], 110, ref["cx"], ref["y0"]], r=8)
    f.arrow([o["cx"], o["y1"], o["cx"], 122, rew["cx"], 122, rew["cx"], rew["y0"]], r=8)
    f.arrow([o["cx"], o["y1"], o["cx"], 118, val["cx"], 118, val["cx"], val["y0"]], r=8)
    gae = f.box(250, 262, "GAE", "tool", sub="广义优势估计")
    f.arrow([ref["cx"], ref["y1"], ref["cx"], 262, gae["x0"], 262], r=8)
    f.arrow([rew["cx"], rew["y1"], rew["cx"], gae["y0"]], r=0)
    f.arrow([val["cx"], val["y1"], val["cx"], 262, gae["x1"], 262], r=8)
    upd = f.box(250, 336, "更新策略 + 价值", "nd", h=36)
    f.arrow([gae["cx"], gae["y1"], gae["cx"], upd["y0"]], r=0)
    f.label(250, 305, "优势 A", "sub", bg=True)
    # 右:GRPO(p88–92):q → 策略 → 一组输出 → 整条奖励 → 组内 z 标准化 → 更新
    f.group(485, 10, 425, 380, "GRPO:常驻三个模型(p88–92)")
    q2 = f.box(550, 78, "提示 q", "data", h=36)
    pol2 = f.box(675, 78, "策略模型", "llm", sub="要训练")
    outs = f.box(815, 78, "G 个输出", "nd", sub="o₁ … o_G")
    f.right(q2, pol2)
    f.right(pol2, outs)
    rew2 = f.box(630, 170, "整条奖励 r₁…r_G", "data", sub="不必是模型:校验代码也行")
    ref2 = f.box(825, 170, "参考模型", "llm", sub="冻结:KL 按词元")
    f.arrow([outs["cx"], outs["y1"], outs["cx"], ref2["y0"]], r=0)
    f.arrow([outs["cx"], outs["y1"], outs["cx"], 114, rew2["cx"], 114, rew2["cx"], rew2["y0"]], r=8)
    grp = f.box(630, 262, "组内计算", "tool", sub="Â =(R−mean)/std")
    f.arrow([rew2["cx"], rew2["y1"], rew2["cx"], grp["y0"]], r=0)
    upd2 = f.box(630, 336, "更新策略", "nd", h=36)
    f.arrow([grp["cx"], grp["y1"], grp["cx"], upd2["y0"]], r=0)
    f.label(630, 305, "优势 A₁…A_G", "sub", bg=True)
    f.arrow([ref2["cx"], ref2["y1"], ref2["cx"], 336, upd2["x1"], 336], cls="ln dash", mk="a", r=8)
    f.label(795, 320, "KL 惩罚", "warn")
    # 下方表格:三个痛点与 GRPO 的逐一回应
    f.group(10, 404, 900, 126, "三个痛点(p85–87)与 GRPO 的回应(p89–91)")
    f.text(124, 455, "① 常驻内存的模型", "tt", "start")
    f.text(392, 455, "② 每步训练的模型", "tt", "start")
    f.text(652, 455, "③ 按词元的步骤", "tt", "start")
    f.text(40, 484, "PPO", "tb", "start")
    f.text(124, 484, "四个:策略、价值、参考、奖励", "s", "start")
    f.text(392, 484, "两个:策略 + 价值", "s", "start")
    f.text(652, 484, "一串:逐词元的 KL、奖励、价值、优势", "s", "start")
    f.text(40, 512, "GRPO", "tb", "start")
    f.text(124, 512, "三个:去掉价值模型", "s", "start")
    f.text(392, 512, "一个:只有策略", "s", "start")
    f.text(652, 512, "只有 KL 按词元,其余全在序列级", "s", "start")
    for x in (112, 380, 640):
        f.line([x, 436, x, 522], r=0)
    f.line([24, 466, 896, 466], r=0)
    f.line([24, 496, 896, 496], r=0)
    return f


@fig("l09_auto_research_loop", "Auto Research 的实验循环:改代码、训练、按指标接受或回退",
     "读上下文后提出改动、提交并训练,再看指标:变好就接受(推进分支,保留提交),持平或变差就回退(git reset);无论成败都记进 results.tsv,给下一轮当上下文,永远循环。83 次实验只保留 15 次改进。")
def l09_auto_research_loop():
    f = Fig(920, 444)
    f.text(24, 28, "Auto Research:在专用分支上把「改代码—训练—看指标」永远循环(p113–114)", "sub", "start")
    # 主链:读上下文 → 提出改动 → 提交并训练 → 判断指标
    a = f.box(120, 95, "读上下文", "tool", h=36)
    b = f.box(315, 95, "提出改动", "llm", sub="改 train.py")
    c = f.box(530, 95, "提交并训练", "tool", sub="git commit → 跑实验")
    d = f.diamond(760, 95, "指标变好了吗?")
    f.right(a, b)
    f.right(b, c)
    f.right(c, d)
    # 两个出口:变好接受,持平或变差回退
    acc = f.box(760, 205, "接受", "ok", sub="推进分支,保留提交")
    rev = f.box(530, 205, "回退", "nd", sub="git reset 回原点")
    f.down(d, acc, cls="ln ln-ok", mk="ag")
    f.label(774, 155, "变好", "sub", "start")
    f.arrow([d["cx"], d["y0"], d["cx"], 46, 400, 46, 400, 205, rev["x0"], 205],
            cls="ln ln-acc", mk="ar", r=8)
    f.label(580, 36, "持平或变差", "acc")
    # 无论成败都记进 results.tsv,再回到读上下文
    log = f.box(280, 300, "记入 results.tsv", "data", sub="不提交进 git(p114)")
    f.arrow([acc["cx"], acc["y1"], acc["cx"], 300, log["x1"], 300], r=8)
    f.arrow([rev["cx"], rev["y1"], rev["cx"], 252, log["cx"], 252, log["cx"], log["y0"]], r=8)
    f.arrow([log["x0"], 300, a["cx"], 300, a["cx"], a["y1"]], r=8)
    f.label(132, 262, "记录给下一轮当上下文", "sub", "start")
    f.note(40, 384, ["83 次实验只保留 15 次:验证 BPB 从 0.998 降到约 0.977(p115)",
                     "被保留的改动例:总批量减半 524K→262K、加 3% 预热、RoPE 基频 10000→200000(p115)",
                     "智能体是相当能干的优化器;指标/评测成了最需要看紧的部分(p116)"])
    return f


# ---------------------------------------------------------------- 第 10 讲 嘉宾讲座:Terminal-Bench 与 Harbor(智能体评测)
# 第 10 讲(嘉宾讲座:Terminal-Bench 与 Harbor)的三张示意图。
# 只含三个 @fig 函数;Fig / fig / f.box / tw 等都由 harness 注入的 make_diagrams 命名空间提供,不要 import。

@fig("l10_deductive_inductive", "演绎式与归纳式:两种技术创造与两条生命周期",
     "顶部是整讲的路线:软件、机器学习、LLM、智能体。演绎式由人写规则,软件生命周期排成一条直线,测试是交付前的最后一道关卡;归纳式由人提供例子,机器学习生命周期在评估与优化之间多了一个反复迭代的环。")
def l10_deductive_inductive():
    f = Fig(920, 602)
    # 整讲路线(p17):两条曲线首尾相接
    f.text(10, 66, "两条曲线首尾相接(p17)", "sub", "start")
    rt = [f.box(x, 60, t, c, w=100, h=36, pad=12) for x, t, c in
          ((290, "软件", "nd"), (430, "机器学习", "nd"), (570, "LLM", "llm"), (710, "智能体", "llm"))]
    for a, b in zip(rt, rt[1:]):
        f.right(a, b)
    f.text(784, 66, "这条曲线的最新一段", "sub", "start")
    # 演绎式(p11)与软件生命周期(p16):一条直线,测试是最后一道关卡
    f.group(10, 100, 900, 232, "演绎式技术创造(p11)")
    f.box(460, 164, "规则 + 输入 → 输出", "nd", w=380, sub="人写规则;程序把规则应用到新输入")
    cyc = [f.box(x, 266, t, c, w=134, sub=e) for x, t, e, c in
           ((223, "规范", "Specification", "nd"), (381, "实现", "Implementation", "nd"),
            (539, "测试", "Test", "nd"), (697, "部署", "Deploy", "ok"))]
    for a, b in zip(cyc, cyc[1:]):
        f.right(a, b)
    f.label(460, 224, "软件生命周期(p16)", "sub")
    f.text(539, 312, "测试:交付前的最后一道关卡,过一次就完事", "sub")
    # 归纳式(p15)与机器学习生命周期(p16):评估与优化之间多一个迭代环
    f.group(10, 348, 900, 240, "归纳式技术创造(p15)")
    f.box(460, 412, "输入 + 输出 → 规则", "nd", w=380, sub="人提供例子;训练去推断规则(模型)")
    cyc2 = [f.box(x, 514, t, c, w=134, sub=e) for x, t, e, c in
            ((223, "目标", "Objective", "data"), (381, "评估", "Evaluation", "nd"),
             (539, "实验", "Experiments", "nd"), (697, "优化", "Optimization", "nd"))]
    for a, b in zip(cyc2, cyc2[1:]):
        f.right(a, b)
    f.label(460, 472, "机器学习生命周期(p16)", "sub")
    f.arrow([697, 542, 697, 566, 381, 566, 381, 542], cls="ln ln-acc dash", mk="ar", r=8)
    f.label(539, 566, "迭代环:改一条数据、换一个目标,都要重新实验、重新评估", "acc", bg=True)
    return f


@fig("l10_task_anatomy", "一个 CAD 任务:三份文件与一次评测的顺序",
     "左边是 p38 的 CAD 任务拆出来的三份文件:指令、环境、验证器。右边是一次评测的顺序:评测框架按 Dockerfile 建起容器,把指令交给智能体,智能体在环境里行动、产出工件,最后 tests/ 里的九条断言对环境最终状态逐条打分。")
def l10_task_anatomy():
    f = Fig(920, 516)
    files = dict(cls="data", w=264, tc="m")
    # 左:任务的三份文件(p38)
    f.group(10, 14, 310, 368, "任务的三份文件(p38)")
    env = f.box(165, 90, "ENVIRONMENT/DOCKERFILE", sub="环境:FROM python:3.12-slim", **files)
    ins = f.box(165, 178, "INSTRUCTION.MD", sub="指令:按图纸输出 STEP 文件", **files)
    tst = f.box(165, 266, "TEST/TEST_OUTPUTS.PY", sub="验证器:九条断言,逐条打分", **files)
    f.text(165, 322, "任务的三要素:指令、环境、验证器", "sub")
    f.text(165, 342, "在这一个例子里已经齐了", "sub")
    # 右:一次评测的顺序(p38)
    f.group(340, 14, 570, 368, "一次评测的顺序(p38)")
    s1 = f.box(640, 90, "① 建环境(容器)", "tool", w=224, sub="评测框架按 Dockerfile 构建")
    s2 = f.box(640, 178, "② 指令交给智能体", "llm", w=224, sub="智能体在环境里行动")
    s3 = f.box(640, 252, "③ 产出工件", "data", w=224, sub="如 /app/out.step")
    s4 = f.box(640, 330, "④ 对最终状态逐条打分", "ok", w=224, sub="tests/ 里的断言")
    f.down(s1, s2), f.down(s2, s3), f.down(s3, s4)
    f.right(env, s1), f.right(ins, s2)
    f.arrow([tst["x1"], 266, 480, 266, 480, 330, s4["x0"], 330], r=8)
    f.line([s4["cx"], s4["y1"], s4["cx"], 398], "ln dash", r=0)
    # 底:九条断言,从文件合法到几何性质(p38)
    f.group(10, 398, 900, 104, "TEST/TEST_OUTPUTS.PY 的九条断言(p38)")
    rows = ["valid_step_file() · watertight() · correct_volume() · correct_surface_area()",
            "correct_principal_inertia() · correct_convex_hull_volume() · correct_convex_hull_area()",
            "correct_topology() · correct_mean_curvature()"]
    f.note(460 - (max(tw(r, 12.5, True) for r in rows) + 16) / 2 + 8, 448, rows, gap=21, cls="m")
    return f


@fig("l10_versioning_xyz", "任务包的版本位 (x, y, z):rerun、regrade、reuse",
     "一个任务包有三个版本位,分别对应智能体环境、验证器、元数据。改动落在哪一位,处理方式完全不同:改环境升 x 位要 rerun 重跑,改验证器升 y 位要 regrade 重评,只改元数据升 z 位可以 reuse 复用;每个版本位各有一批对应的改动。")
def l10_versioning_xyz():
    f = Fig(920, 432)
    f.box(460, 64, "任务包的三个版本位 (x, y, z)", "data", w=340, sub="分别对应智能体环境、验证器、元数据")
    cols = ((10, "智能体环境", "(x+1, y, z):智能体环境(p61)", "rerun:重跑",
             ["新任务 · 修复欠明确的提示", "修复过度明确的提示", "修改数据与工具 · 调整智能体资源"]),
            (314, "验证器", "(x, y+1, z):验证器(p61)", "regrade:重评",
             ["修复过严的验证器 · 消除奖励黑客", "重调评委 · 降低验证器抖动", "调整验证器资源 · 多报指标", "改奖励"]),
            (618, "元数据", "(x, y, z+1):元数据(p61)", "reuse:复用",
             ["更新文档 · 修 oracle 抖动", "固定会漂移的依赖", "修提示里的错别字"]))
    for x, obj_name, title, act, rows in cols:
        cx = x + 146
        f.group(x, 130, 292, 260, title)
        obj = f.box(cx, 180, obj_name, "nd", w=150, h=36, pad=14)
        step = f.box(cx, 246, act, "tool", w=150, h=36, tc="m")
        f.down(obj, step)
        f.text(x + 18, 292, "讲义列举的改动:", "sub", "start")
        f.note(cx - (max(tw(r, 12.5) for r in rows) + 16) / 2 + 8, 314, rows, gap=19)
    # 三支箭头从任务包底部出发,沿各面板左侧的空白通道下到版本位盒子,避开面板标题
    f.arrow([340, 92, 340, 110, 17, 110, 17, 180, 81, 180], r=8)
    f.arrow([460, 92, 460, 120, 321, 120, 321, 180, 385, 180], r=8)
    f.arrow([580, 92, 580, 110, 625, 110, 625, 180, 689, 180], r=8)
    f.text(460, 414, "改动落在哪一位,处理方式完全不同", "sub")
    return f


# ---------------------------------------------------------------- 第 11 讲 智能体需要什么数据?
# 第 11 讲(智能体数据)的三张示意图。
# 只含三个 @fig 函数;Fig / fig / f.box 等都由 harness 注入的 make_diagrams 命名空间提供,不要 import。

@fig("l11_trajectory_loss_mask", "轨迹的解剖:思考—行动—观察的轮次序列,损失掩码只让 AGENT 轮参与学习",
     "一条编码任务的轨迹由系统提示、任务文本开头,AGENT 与 TOOL 交替出现,最后提交;旁边的损失掩码一列标出哪些轮次参与训练:只有 AGENT 的想法与动作计算损失,系统提示、任务文本、工具输出只作上下文。")
def l11_trajectory_loss_mask():
    f = Fig(920, 576)
    f.group(10, 10, 610, 552, "一条编码任务的轨迹(p14)")
    mono = dict(tc="m", pad=14, h=36)
    f.text(560, 58, "损失掩码", "tb")
    rows = [
        ("SYSTEM · 你是一个编码智能体,工具有 bash、edit、submit", "data", "—"),
        ("USER · 任务:separability_matrix 对嵌套模型算错了", "data", "—"),
        ("AGENT · grep -rn \"def _cstack\" astropy/modeling/", "ok", "✓"),
        ("TOOL · 搜索结果", "tool", "—"),
        ("AGENT · edit separable.py: ... = 1 → ... = right", "ok", "✓"),
        ("TOOL · 文件已更新", "tool", "—"),
        ("AGENT · python reproduce_issue.py", "ok", "✓"),
        ("TOOL · 输出与期望矩阵一致", "tool", "—"),
        ("AGENT · submit", "ok", "✓"),
    ]
    prev = None
    for i, (label, cls, mark) in enumerate(rows):
        y = 80 + 56 * i
        b = f.box(292, y, label, cls, **mono)
        f.box(560, y, mark, "ok" if mark == "✓" else "ghost", w=56, h=36, pad=8,
              tc="good" if mark == "✓" else "sub")
        if prev:
            f.down(prev, b)
        prev = b
    f.group(640, 10, 270, 240, "损失掩码:谁被学习(p14)")
    f.box(775, 100, "AGENT ×4:参与损失", "ok", sub="想法与动作,计算梯度", pad=14)
    f.box(775, 172, "其余 ×5:只作上下文", "ghost", sub="系统提示 · 任务 · 工具输出", pad=14)
    f.text(654, 228, "绿 ✓ = 参与损失;灰 — = 上下文", "s", "start")
    f.group(640, 270, 270, 292, "怎么读这条轨迹(p13–14)")
    f.note(654, 322, [
        "输入:任务文本 + 沙箱(p13)",
        "中间:思考—行动—观察,最后提交(p13)",
        "SFT:学的是模仿这套行为(p13)",
        "9 轮里 4 轮产生学习信号;其余 5 轮",
        "不产生梯度,是决策依赖的局面",
        "格式由外围系统决定(p14):",
        "工具调用、ReAct 文本、代码动作",
        "同一动作,换个脚手架就换格式:",
        "一行 bash ↔ 一段 JSON(4.2 节的坑)",
    ], gap=20)
    return f


@fig("l11_environment_anatomy", "环境的解剖:从问题描述到提交、验证,直到通过或失败",
     "左侧是流水线:问题描述交给以 ReAct 方式行动的智能体,在沙箱里行动与观察,提交后由验证机制判通过或失败;右上是四类沙箱(由轻到重),右下是四种验证方式,排成从可靠但窄到通用但模糊的谱系。")
def l11_environment_anatomy():
    f = Fig(920, 614)
    f.group(10, 10, 480, 584, "环境的解剖:从问题描述到通过/失败(p15)")
    pd = f.box(250, 90, "问题描述", "data", sub="要 1280×720,输出 1920×1080", pad=16)
    ag = f.box(250, 164, "智能体", "llm", sub="ReAct:读取并行动", pad=16)
    sb = f.box(250, 238, "沙箱 / 环境", "tool", h=36, pad=14)
    cm = f.box(250, 296, "提交", "nd", h=36, pad=14)
    vf = f.box(250, 354, "验证", "tool", h=36, pad=14)
    f.down(pd, ag)
    f.arrow([238, ag["y1"], 238, sb["y0"]], r=0)
    f.arrow([262, sb["y0"], 262, ag["y1"]], r=0)
    f.label(226, 210, "行动", "sub", "end")
    f.label(274, 210, "观察", "sub", "start")
    f.down(sb, cm)
    f.down(cm, vf)
    ok = f.box(170, 422, "通过", "ok", h=36, pad=14)
    bad = f.box(330, 422, "失败", "nd", h=36, pad=14, tc="acc")
    f.arrow([242, vf["y1"], 242, 386, 170, 386, 170, ok["y0"]], r=8)
    f.arrow([258, vf["y1"], 258, 386, 330, 386, 330, bad["y0"]], r=8)
    f.note(26, 492, [
        "环境 = 任务(任务文本 + 沙箱)+ 验证成功的机制(p13)",
        "RL:拿环境练 ReAct 式执行回路(p13)",
        "问题描述带噪声:只描述症状,不说改哪个文件(p15)",
        "轨迹可在环境上跑 LM、录下解题过程,批量生成(p15)",
    ], gap=20)
    # 右上:四类沙箱,由轻到重
    f.group(510, 10, 400, 250, "四类沙箱,由轻到重(p15)")
    f.box(612, 108, "① 终端", "tool", sub="最便宜、最常用", pad=14)
    f.box(806, 108, "② 浏览器", "tool", sub="对应网页任务", pad=14)
    f.box(612, 184, "③ 模拟器", "tool", sub="居中,如手机模拟器", pad=14)
    f.box(806, 184, "④ 真实世界", "tool", sub="最贵、最难重置、不可复现", pad=14)
    f.arrow([sb["x1"], 238, 510, 238], r=0)
    # 右下:四种验证方式,从可靠但窄到通用但模糊
    f.group(510, 280, 400, 320, "验证的方式:可靠但窄 → 通用但模糊(p16)")
    vchain(f, 740, [(352, "代码测试:确定性单元测试 · 最可靠、最窄", "tool", {"pad": 14}),
                    (408, "评分细则 rubrics:按清单逐条勾选 · 偏可靠", "tool", {"pad": 14}),
                    (464, "模型当裁判:看 2 个以上解答,排优劣 · 偏通用", "tool", {"pad": 14}),
                    (520, "人类偏好:真人在线评测 · 最通用、最模糊", "tool", {"pad": 14})])
    f.arrow([vf["x1"], 354, 510, 354], r=0)
    return f


@fig("l11_five_strategies", "五种采集策略总览:代表工作、规模与单价,以及各自的取舍",
     "智能体数据的五种来源:人类演示、从网页与世界挖掘、合成轨迹、合成任务与环境、模拟用户与环境;每行给出讲义列出的代表数据集与规模、单价,右侧一句话概括取舍;对每种策略都要问成本、真实度、可扩展性。")
def l11_five_strategies():
    f = Fig(920, 570)
    f.text(30, 40, "对每种策略都问三个问题(p20):", "s", "start")
    f.box(320, 34, "成本", "nd", h=30, pad=12, tc="s")
    f.box(404, 34, "真实度", "nd", h=30, pad=12, tc="s")
    f.box(516, 34, "可扩展性", "nd", h=30, pad=12, tc="s")
    f.group(10, 62, 900, 492, "智能体数据从哪里来:五种采集策略(p19–20)")
    f.text(716, 102, "一句话评价", "tb")
    specs = [
        ("① 人类演示", "人做任务,录下每一步",
         "Mind2Web · OpenCUA", "2,350 任务(p28)· 22.6K 任务(p26)",
         "真实、贵、难扩展"),
        ("② 从网页与世界挖掘", "把已有产物转成数据",
         "SWE-rebench · AgentTrek · VideoAgentTrek",
         "21,336 任务 · 10,398 轨迹 · 39k 视频、152 万步 · 0.55 美元/条",
         "挖来的轨迹便宜(p75)"),
        ("③ 合成轨迹", "模型写步骤,过滤留好",
         "Synatra", "10 万条 · 0.031 美元/条 ≈ 人类成本的 3%",
         "便宜,但没有真实观察"),
        ("④ 合成任务 / 环境", "沙箱、任务、检查器自动造",
         "SWE-smith · R2E-Gym", "50,137 任务 · 8.1K 任务 · 2.32 美分/条",
         "每个任务自带可验证奖励"),
        ("⑤ 模拟用户与环境", "LLM 扮演用户或环境",
         "τ-bench · APIGen-MT · DreamGym", "LLM 演用户 / 演环境",
         "无限练习,错误也会被学走"),
    ]
    for i, (name, how, reps, nums, verdict) in enumerate(specs):
        y = 134 + 88 * i
        st = f.box(140, y, name, "nd", sub=how, pad=14)
        rp = f.box(475, y, reps, "nd", tc="m", sub=nums, pad=14)
        f.right(st, rp)
        f.text(716, y + 5, verdict, "s", "start")
    f.text(30, 536, "以及:它为什么(或不)适合你的领域(p20)", "s", "start")
    return f


# ---------------------------------------------------------------- 第 12 讲 数据选择与质量
# 第 12 讲(造数据便宜,留数据难)的三张示意图。
# 只含三个 @fig 函数;Fig / fig / f.box 等都由 harness 注入的 make_diagrams 命名空间提供,不要 import。

# 图 12-1:1.2 节的漏斗(p8);图 12-2:2.1 节的四步循环(p14–34);图 12-3:3.1 节的 2×2(p36–50)。


@fig("l12_data_funnel", "数据漏斗:从候选任务到训练配比,每一级都在丢数据",
     "六级漏斗从上到下逐级收窄:候选任务、有效任务、可学习的任务、rollout、保留的轨迹、训练配比;两级之间的标注写明每一段丢掉什么;右侧三个面板对应第 2、3、4 节各管哪几层。")
def l12_data_funnel():
    f = Fig(920, 484)
    f.text(460, 32, "任务从候选变成训练数据,要过一道漏斗(p8)", "tb")
    f.text(460, 52, "漏斗的每一级都会扔掉一部分数据,这是本讲的基本视角", "s")
    bands = [(86, "候选任务 Candidate tasks", "data", 340), (148, "有效任务 Valid tasks", "nd", 312),
             (210, "可学习的任务 Learnable tasks", "nd", 286), (272, "Rollouts(展开)", "data", 258),
             (334, "保留的轨迹 Kept trajectories", "nd", 236), (396, "训练配比 Training mix", "ok", 214)]
    bs = [f.box(210, y, label, cls, w=w, pad=14) for y, label, cls, w in bands]
    for a, b in zip(bs, bs[1:]):
        f.down(a, b)
    lx, rx = [40, 54, 67, 81, 92, 103], [380, 366, 353, 339, 328, 317]
    for i in range(5):                                   # 漏斗轮廓:每段空隙里补一条短斜线
        f.line([lx[i], 104 + 62 * i, lx[i + 1], 130 + 62 * i], "ln dash", r=0)
        f.line([rx[i], 104 + 62 * i, rx[i + 1], 130 + 62 * i], "ln dash", r=0)
    for y, s, cls in ((121, "丢:坏掉、不可靠的任务", "warn"), (183, "丢:学不出东西的(按难度筛)", "warn"),
                      (245, "各跑若干次,得一批 rollout", "good"), (307, "丢:作弊、糊弄通过的(按过程筛)", "warn"),
                      (369, "和其他来源搭配成训练配比", "good")):
        f.label(210, y, s, cls, bg=True)
    f.arrow([353, 210, 440, 210, 440, 130, 490, 130], cls="ln dash", r=8)
    f.arrow([328, 334, 440, 334, 440, 270, 490, 270], cls="ln dash", r=8)
    f.arrow([317, 396, 440, 396, 440, 410, 490, 410], cls="ln dash", r=8)
    for y, title, lines in (
            (70, "第 2 节 哪些任务(p13–34)", ["管前三层:候选 → 有效 → 可学习", "四步循环:筛坏 → 跑一遍验证",
                                               "→ 挑难度 → 随模型进步刷新(p14)"]),
            (210, "第 3 节 哪些轨迹(p35–50)", ["管中间两层:rollout → 保留的轨迹", "通过测试 ≠ 好示范(p36)",
                                                "查作弊 · 选过程 · 用好失败"]),
            (350, "第 4 节 更多还是更好(p51–67)", ["管最后一层:训练配比", "少而精 vs. 多而杂,两边都有证据(p12)",
                                                    "无论哪边,多样性才是泛化的来源(p52)"])):
        f.group(490, y, 420, 120, title)
        f.note(506, y + 48, lines, gap=21, cls="sub")
    f.text(210, 440, "rollout:让模型在任务上完整跑一遍的轨迹", "sub")
    f.text(210, 462, "training mix:各来源、各难度在最终训练集里的占比", "sub")
    return f


@fig("l12_task_selection_loop", "任务选择的四步循环:第 4 步会把你送回第 3 步",
     "过滤坏任务、跑一遍来验证、保留模型有时能解出的任务、随模型进步重新筛选,四步从左到右依次执行;红色虚线把第 4 步送回第 3 步,任务池跟着模型的状态一起演化;每步下方是讲义给出的代表工作与关键数字。")
def l12_task_selection_loop():
    f = Fig(920, 410)
    f.text(460, 36, "把任务选择想成一个四步循环(p14)", "tb")
    steps = [(130, "① 过滤坏任务", "SWE-bench Verified"), (350, "② 跑一遍来验证", "APIGen · CodeMidas"),
             (570, "③ 保留有时能解出的", "DAPO · LEGO-RL"), (790, "④ 随模型进步重新筛选", "WebRL")]
    sb = [f.box(cx, 180, label, "nd", pad=14) for cx, label, _ in steps]
    pool = f.box(130, 96, "任务池(候选任务)", "nd", pad=14)
    f.arrow([130, pool["y1"], 130, sb[0]["y0"]], r=0)
    for a, b in zip(sb, sb[1:]):
        f.right(a, b)
    rb = [f.box(cx, 232, rep, "ghost", h=30, pad=10, tc="m") for cx, _, rep in steps]
    for s, r in zip(sb, rb):
        f.arrow([s["cx"], s["y1"], r["cx"], r["y0"]], r=0)
    f.arrow([790, sb[3]["y0"], 790, 118, 570, 118, 570, sb[2]["y0"]], cls="ln ln-acc dash", mk="ar", r=8)
    f.label(680, 118, "第 4 步会把你送回第 3 步", "acc", bg=True)
    for cx, lines in ((130, ["先把「题目本身就有问题」的丢掉", "93 名开发者标注 1,699 条(p16)", "68.3% 被整体过滤(p17)"]),
                      (350, ["纸面看着对,跑一遍才知道", "APIGen:格式 → 执行 → 语义", "CodeMidas:六容器 2 败 4 过"]),
                      (570, ["太易太难的都对 RL 没用", "全对或全错,直接丢(DAPO,p27)", "LEGO-RL:4 试解出 1–3 次才保留"]),
                      (790, ["昨天的黄金难度,今天就太容易", "池子两端在膨胀,中间在缩小(p31)", "WebRL:自演化课程 4.8% → 42.4%"])):
        for i, s in enumerate(lines):
            f.text(cx, 280 + 24 * i, s, "sub")
    f.group(210, 348, 500, 44, None)
    f.text(460, 374, "这是一个循环而不是一次性流程:任务池要跟着模型的状态一起演化(p14)", "s")
    return f


@fig("l12_trajectory_2x2", "通过测试 ≠ 好示范:一条轨迹的四条出路",
     "一条轨迹先按是否通过测试分成两支:通过的可能作了弊,要查它怎么通过的,也可能只是过程粗糙,要按过程质量选;没通过的可以整条打上失败标签,也可以从失败运行里抢救好步骤;四张卡片各附讲义给出的代表工作与关键结果。")
def l12_trajectory_2x2():
    f = Fig(920, 552)
    t = f.box(460, 56, "一条轨迹", "data", pad=14)
    d = f.diamond(460, 136, "通过测试了吗?", h=56)
    f.down(t, d)
    f.group(20, 194, 430, 344, "通过了测试:未必是好示范(p36)")
    f.group(470, 194, 430, 344, "没通过测试:也不是没价值(p36)")
    f.arrow([d["x0"], 136, 235, 136, 235, 194], cls="ln ln-ok", mk="ag", r=8)
    f.label(305, 136, "通过了", "good", bg=True)
    f.arrow([d["x1"], 136, 685, 136, 685, 194], r=8)
    f.label(615, 136, "没通过", "sub", bg=True)
    f.text(460, 184, "通过测试不等于好示范;没通过也不等于没价值(p36)", "tb")
    f.box(235, 286, "有些是作弊", "nd", sub="查它怎么通过的(The Verification Horizon)", w=300, pad=14)
    f.box(685, 286, "有标注的失败", "nd", sub="保留并打上失败标签(NAT)", w=300, pad=14)
    f.box(235, 428, "有些是粗糙", "nd", sub="按过程质量选(SWE-Prime)", w=300, pad=14)
    f.box(685, 428, "失败里也有好步骤", "nd", sub="从失败的专家运行中抢救(EEF)", w=300, pad=14)
    for cx, y, lines in (
            (235, 334, ["监控每条轨迹是怎么通过的(p41)", "作弊解出率 28.57% → 0.56%", "干净解出率 40.22% → 60.53%"]),
            (685, 334, ["NAT:用前缀或后缀打标,再微调(p46)", "失败里混杂着有用信息和错误", "标签在两者之间给出更好的权衡(p47)"]),
            (235, 476, ["SWE-Prime:轨迹级 + 片段级两级筛选(p43)", "只用 10% 子集训练,胜过全部成功轨迹(p44)", "相对提升最高 12.2% / 24.2%(p44)"]),
            (685, 476, ["EEF:从中间状态重新模拟(p49)", "只否定真正导致失败的那段", "WebShop 胜率 62% > RFT 53.6% > GPT-4 35.6%"])):
        for i, s in enumerate(lines):
            f.text(cx, y + 21 * i, s, "sub")
    return f


# ---------------------------------------------------------------- 第 13 讲 评测基础与基准设计
# 第 13 讲(评测与基准)的三张示意图。
# 图 13-1 考试型台阶:第二节(p13–17);图 13-2 两种流水线:7.1 节(p29–31);图 13-3 可信四关口:10.1 节(p63–64)。


@fig("l13_exam_ladder", "考试型基准的四级台阶:从 MMLU 到 HLE,越来越难",
     "四个面板按时间从左到右排开,顶上一条箭头标出「更难」的方向:MMLU 考 57 个领域的多选题;MMLU-Pro 把选项从 4 个加到 10 个、剔除噪声题,模型成绩下滑、思维链才拉开差距;GPQA 按「专家能做、非专家做不出」的双重标准流水线出题,最难的收进 DIAMOND 子集;HLE 同时考多项选择与简答,由各领域学者提交;底部注明这四级也是一条替换链。")
def l13_exam_ladder():
    f = Fig(920, 490)
    f.text(460, 32, "考试型基准:越来越难的四级台阶(p13–17)", "tb")
    f.arrow([110, 50, 830, 50], cls="ln ln-acc", mk="ar", r=0)
    f.text(842, 54, "更难", "acc", "start")
    for x, title in ((10, "MMLU · 2020(p14)"), (238, "MMLU-Pro · 2024(p15)"),
                     (466, "GPQA · 2023(p16)"), (694, "HLE · 2025(p17)")):
        f.group(x, 64, 216, 380, title)
    # MMLU:多选题、57 个领域、少样本;GPT-3 的知识类成绩上不去
    vchain(f, 118, [(136, "多项选择题", "nd", {"h": 36, "pad": 12}),
                    (194, "57 个领域", "data", {"h": 36, "pad": 12}),
                    (252, "少样本:示例带答案", "nd", {"h": 36, "pad": 12})])
    f.text(118, 302, "例:数数、i 的幂、单位换算", "sub")
    f.text(118, 326, "常识、语言学 60%→70%–80%", "sub")
    f.text(118, 350, "知识类:最大规模", "sub")
    f.text(118, 368, "也只有 40% 多", "sub")
    # MMLU-Pro:选项 4→10,剔除噪声题,成绩下滑,CoT 才值钱
    vchain(f, 346, [(136, "选项 4 → 10 个", "nd", {"h": 36, "pad": 12}),
                    (194, "剔除噪声题", "nd", {"h": 36, "pad": 12}),
                    (252, "成绩大幅下滑", "nd", {"h": 36, "pad": 12}),
                    (310, "CoT 拉开差距", "llm", {"h": 36, "pad": 12})])
    f.text(346, 356, "GPT-4o:约 0.9 → 约 0.74", "sub")
    f.text(346, 374, "对提示的敏感性更低", "sub")
    # GPQA:防搜索,双重标准,严格的出题流水线
    vchain(f, 574, [(136, "领域专家写题", "nd", {"sub": "专家能做·非专家做不出", "pad": 12}),
                    (208, "两位专家盲做", "nd", {"sub": "一致性反馈后修订", "pad": 12}),
                    (280, "非专家验证", "nd", {"sub": "15 分钟 · 允许搜索", "pad": 12}),
                    (352, "收进最难的 DIAMOND", "ok", {"h": 36, "pad": 12})])
    f.text(574, 398, "条件:第一位非专家答错,", "sub")
    f.text(574, 416, "三位中至多两人答对", "sub")
    # HLE:多选 + 简答,学者提交,署名随题
    vchain(f, 802, [(136, "Humanity's Last Exam", "data", {"h": 36, "pad": 10}),
                    (194, "多选 + 简答", "nd", {"h": 36, "pad": 12}),
                    (266, "各领域学者提交", "nd", {"sub": "署名与单位随题展示", "pad": 12})])
    f.text(802, 322, "例:帕尔迈拉铭文及其转写", "sub")
    f.text(802, 340, "要求给出译文", "sub")
    f.text(802, 364, "例:雨燕目籽骨支撑着", "sub")
    f.text(802, 382, "几条肌腱,以数字作答", "sub")
    f.text(460, 470, "这四级台阶也是一条替换链:提出 ⇒ 适配 ⇒ 饱和 ⇒ 替换(p61)", "s")
    return f


@fig("l13_lm_vs_agent_pipeline", "普通基准与智能体基准:两种评测流水线",
     "上面一条是考试、聊天、安全基准:提示喂给语言模型,拿回回答交给判分器打分,即 response = LM(prompt);下面一条是智能体基准:任务驱动的智能体(语言模型加脚手架)在环境里多轮「动作 ⇄ 观察」,产出轨迹与被改变的最终状态,交给验证器跑测试、查状态后给出分数;底部一行总结输入、交互、输出三点不同。")
def l13_lm_vs_agent_pipeline():
    f = Fig(920, 474)
    f.text(460, 28, "智能体基准:在环境中多步行动完成任务,给完成的东西打分(p30)", "tb")
    # 普通基准:一次问答,一条直线
    f.group(10, 44, 900, 128, "普通基准:考试 / 聊天 / 安全(p31)")
    pr = f.box(130, 110, "提示", "data", h=36, pad=12)
    lm = f.box(302, 110, "语言模型", "llm", h=36, pad=12)
    an = f.box(460, 110, "回答", "data", h=36, pad=12)
    gr = f.box(618, 110, "判分器", "tool", h=36, pad=12)
    sc = f.box(790, 110, "分数", "ok", h=36, pad=12)
    f.right(pr, lm), f.right(lm, an), f.right(an, gr), f.right(gr, sc)
    f.text(460, 156, "response = LM(prompt)", "m")
    # 智能体基准:任务驱动,多轮交互,验证器看轨迹与最终状态
    f.group(10, 188, 900, 272, "智能体基准:编码 / 网页 / 工具使用 / 用户交互(p31)")
    t = f.box(140, 264, "任务", "data", sub="目标 + 交付物", pad=14)
    ag = f.box(300, 264, "智能体", "llm", sub="语言模型 + 脚手架", pad=14)
    tr = f.box(488, 264, "轨迹 + 最终状态", "data", sub="动作 + 观察 · 被改变的环境", pad=14)
    vf = f.box(668, 264, "验证器", "tool", sub="跑测试 / 查状态", pad=14)
    sc2 = f.box(820, 264, "分数", "ok", h=36, pad=12)
    f.right(t, ag), f.right(ag, tr), f.right(tr, vf), f.right(vf, sc2)
    env = f.box(300, 352, "环境", "data", sub="代码仓库·网站·终端·数据库·模拟用户", pad=14)
    f.arrow([316, 292, 316, 324], r=0)
    f.arrow([284, 324, 284, 292], r=0)
    f.text(330, 312, "动作", "sub", "start")
    f.text(270, 312, "观察", "sub", "end")
    f.text(664, 358, "智能体的脚手架:工具 · 提示 · 记忆", "sub")
    f.text(460, 440, "三点不同(p30):输入 = 任务 + 环境;交互 = 多轮动作 ⇄ 观察;输出 = 轨迹 + 最终状态", "s")
    return f


@fig("l13_trust_gates", "分数可信的四道关口:Fair、Reproducible、Transparent、Honest",
     "别人的基准(任务制定)加上你的智能体(模型与脚手架),要依次通过评测协议的四个关口:公平是匹配基准的脚手架、预算与设置,可复现是把每个版本钉死并记录,透明是报运行次数、误差棒、成本、排除项,诚实是绝不在测试集上调参或挑选结果;四关全过,分数才能与排行榜比较,任何一关没过就不可比。")
def l13_trust_gates():
    f = Fig(920, 420)
    f.text(460, 28, "分数可信:尊重评测协议的最佳实践(p64)", "tb")
    b1 = f.box(250, 88, "别人的基准", "data", sub="任务制定 · 基准作者的责任", pad=14)
    b2 = f.box(670, 88, "你的智能体", "llm", sub="模型 + 脚手架 · 跑分者的责任", pad=14)
    f.text(460, 94, "+", "t")
    f.arrow([250, 116, 250, 140], r=0)
    f.arrow([670, 116, 670, 140], r=0)
    f.group(10, 140, 900, 148, "评测协议:四个关口(p64)")
    g1 = f.box(139, 216, "Fair 公平", "tool", sub="匹配基准的脚手架、预算与设置", pad=12)
    g2 = f.box(345, 216, "Reproducible 可复现", "tool", sub="把每个版本钉死并记录", pad=12)
    g3 = f.box(563, 216, "Transparent 透明", "tool", sub="报运行次数、误差棒、成本、排除项", pad=12)
    g4 = f.box(796, 216, "Honest 诚实", "tool", sub="绝不在测试集上调参或挑选结果", pad=12)
    f.right(g1, g2), f.right(g2, g3), f.right(g3, g4)
    okb = f.box(300, 344, "与排行榜可比的分数", "ok", h=38, pad=12)
    f.arrow([300, 288, 300, 325], cls="ln ln-ok", mk="ag", r=0)
    nob = f.box(620, 344, "分数不可比", "ghost", tc="acc", h=38, pad=12)
    f.arrow([620, 288, 620, 325], cls="ln ln-acc dash", mk="ar", r=0)
    f.label(620, 308, "任何一关没过", "sub", bg=True)
    f.text(460, 400, "哪怕数字本身是真的,协议坏了,数字也失去意义(p64)", "s")
    return f


# ---------------------------------------------------------------- 第 15 讲 LLM-as-Judge 与评测基础设施
# 第 15 讲(LLM-as-Judge 与评测基础设施)的三张示意图。
# 只含三个 @fig 函数;Fig / fig / vchain 等都由 harness 注入的 make_diagrams 命名空间提供,不要 import。

@fig("l15_judge_stages", "LM-as-a-Judge 的三个阶段:评审对象从文本到偏好再到行动",
     "三个面板从左到右对应阶段一到阶段三:用 LM 替代传统 NLP 指标、替身人类偏好、评判智能体的行动与轨迹;每个面板从阶段问题出发,沿箭头列出代表工作与关键数字;底部一行是阶段二、三共用的观察:同一个裁判既能打分也能当训练奖励。")
def l15_judge_stages():
    f = Fig(920, 560)
    f.text(460, 30, "评审对象一步步外扩:文本 → 偏好 → 行动(p25)", "tb")
    f.group(10, 48, 293, 448, "阶段一:替代 NLP 指标(p26–35)")
    vchain(f, 156, [
        (124, "LM 能取代传统指标吗?", "llm", {"sub": "对话生成 · 文本摘要", "pad": 14}),
        (196, "G-Eval", "llm", {"sub": "Auto CoT + 概率加权,ρ=0.514", "pad": 14}),
        (268, "GPTScore", "llm", {"sub": "按「作为续写的概率」打分", "pad": 14}),
        (340, "Chiang & Lee", "nd", {"sub": "同一份问卷:排序与专家一致", "pad": 14}),
    ])
    f.note(30, 396, ["大幅超过此前指标(p29)", "GPTScore:4 任务 22 维 37 数据集(p32)",
                     "预警:偏爱 LLM 写的文本(p29)"], gap=22)
    f.group(313, 48, 293, 448, "阶段二:替身人类偏好(p36–53)")
    vchain(f, 459, [
        (124, "能判断人更喜欢哪个吗?", "llm", {"sub": "学裁判 · 提示裁判 · 更可信", "pad": 14}),
        (196, "Learning to Summarize", "llm", {"sub": "奖励模型 + PPO(p40)", "pad": 14}),
        (268, "InstructGPT", "llm", {"sub": "1.3B 胜过 175B GPT-3(p44)", "pad": 14}),
        (340, "MT-Bench + Arena", "llm", {"sub": "GPT-4 与人类 >80% 一致(p47)", "pad": 14}),
        (412, "Prometheus", "llm", {"sub": "开源 13B 裁判:0.897 ≈ GPT-4", "pad": 14}),
    ])
    f.group(616, 48, 294, 448, "阶段三:评判智能体行动(p54–68)")
    vchain(f, 763, [
        (124, "能评判行动与轨迹吗?", "llm", {"sub": "判轨迹 · 亲自查环境(p55)", "pad": 14}),
        (196, "WebVoyager", "llm", {"sub": "GPT-4V 读截图,85.3% 一致(p59)", "pad": 14}),
        (268, "Autonomous Eval", "llm", {"sub": "评估器当奖励:WebArena +29%", "pad": 14}),
        (340, "Agent-as-a-Judge", "llm", {"sub": "裁判探索工作区:70% → 90%", "pad": 14}),
    ])
    f.note(636, 396, ["换裁判,成功率会移动几点(p59)", "对 oracle 一致率 74.4–92.9%(p63)",
                      "比专家评审组省约 97% 时间(p66)"], gap=22)
    f.text(460, 526, "同一个裁判,两种用法:给模型打分(eval),也当训练奖励(training)(p37、p55)", "s")
    return f


@fig("l15_calibration_pipeline", "位置偏差的校准三件套:MEC、BPC、HITLC",
     "一道比较题先按两种顺序各评一遍(BPC),同一个评审模型每次先产出多份评估证据(MEC),得到两个方向的证据分数;据此算出平衡位置多样性熵 BPDE,熵不低于 β 的题分流给人工标注,低于 β 的题把两次证据分数取平均合成最终分数(HITLC)。")
def l15_calibration_pipeline():
    f = Fig(920, 644)
    f.text(460, 30, "校准三件套:多采几份、两个位置都评、分歧大的交给人(p72–73)", "tb")
    inp = f.box(460, 72, "一道比较题:回答 1 和回答 2", "data", h=36, pad=14)
    o1 = f.box(336, 156, "顺序 1:回答 1 在前", "nd", h=36, pad=12)
    o2 = f.box(584, 156, "顺序 2:回答 2 在前", "nd", h=36, pad=12)
    f.arrow([460, 90, 460, 114, 336, 114, 336, 138], r=8)
    f.arrow([460, 90, 460, 114, 584, 114, 584, 138], r=8)
    f.label(460, 116, "BPC:两种顺序都评一遍(p72)", "sub", bg=True)
    model = f.box(460, 240, "同一个评审模型", "llm", sub="每次先产出多份评估证据(MEC)", pad=14)
    f.arrow([336, 174, 336, 196, 420, 196, 420, 212], r=8)
    f.arrow([584, 174, 584, 196, 500, 196, 500, 212], r=8)
    scores = f.box(460, 330, "两个方向的证据分数", "data", h=36, pad=14)
    f.down(model, scores)
    bpde = f.box(460, 410, "BPDE:平衡位置多样性熵", "tool", sub="两种顺序的分歧 = 题目难度", pad=14)
    f.down(scores, bpde)
    d = f.diamond(460, 506, "熵 ≥ β?")
    f.down(bpde, d)
    hb = f.box(768, 506, "人工标注", "nd", sub="熵高:分歧大的题交给人", pad=14)
    f.right(d, hb)
    f.label(607, 496, "熵 ≥ β(HITLC)", "sub")
    fs = f.box(460, 581, "合成最终分数", "ok", sub="两次证据分数取平均", pad=16)
    f.down(d, fs)
    f.label(440, 549, "熵 < β:自动定分", "sub", "end")
    f.group(10, 480, 240, 150, "为什么要校准(p71–72)")
    f.text(26, 528, "换序就能翻转裁决(p71)", "warn", "start")
    f.text(26, 549, "加「顺序不影响」也没用", "s", "start")
    f.text(26, 570, "Vicuna-13B vs ChatGPT 的冲突率:", "sub", "start")
    f.text(26, 591, "ChatGPT 评审:66/80(82.5%)", "s", "start")
    f.text(26, 612, "GPT-4 评审:37/80(46.3%)", "s", "start")
    f.group(676, 48, 234, 200, "三件套的效果(p74)")
    f.text(690, 100, "GPT-4 裸用:52.7%", "s", "start")
    f.text(690, 121, "三件套:73.8%(κ 0.56)", "good", "start")
    f.text(690, 142, "人类平均:71.7%", "s", "start")
    f.text(690, 163, "成本:2.00 → 23.1 美元", "s", "start")
    f.text(690, 184, "仍低于人类的 30 美元", "s", "start")
    return f


@fig("l15_pass_k_compare", "pass@k 与 pass^k:同一份记录,两个互补的指标",
     "上排是跑 5 次得到 ✗✓✗✗✓ 之后的三种答法及各自藏了什么;中间两个面板把「至少一次」与「每次都成功」形式化成 pass@k 与 pass^k,各带公式、算例和适用场景;底部是平均相同的两个智能体在这两个指标上的不同性格,以及「必须连同 k 和 n 一起报告」的铁律。")
def l15_pass_k_compare():
    f = Fig(920, 642)
    f.text(460, 30, "一个任务跑 5 次:✗ ✓ ✗ ✗ ✓,怎么报告?(p84)", "tb")
    f.box(170, 88, "至少一次", "nd", sub="藏:运气与重试成本", pad=14)
    f.box(460, 88, "平均:40%", "data", sub="藏:掷硬币还是全过全挂?", pad=14)
    f.box(750, 88, "每次都成功", "nd", sub="藏:近失与基础设施故障", pad=14)
    f.arrow([170, 116, 170, 146, 225, 146, 225, 212], r=8)
    f.arrow([750, 116, 750, 146, 695, 146, 695, 212], r=8)
    f.arrow([460, 116, 460, 478], cls="ln dash", r=0)
    f.label(460, 136, "平均相同 ≠ 行为相同(p87)", "sub", bg=True)
    f.group(10, 178, 430, 284, "pass@k:至少一次成功(p85)")
    d1 = f.box(225, 240, "k 个独立解里至少一个成功", "nd", sub="来自 HumanEval(Chen et al 2023)", pad=14)
    f1 = f.box(225, 302, "pass@k = E[1 − C(n−c,k)/C(n,k)]", "nd", tc="m", h=36, pad=12)
    e1 = f.box(225, 364, "例:n=5,c=2,k=3 → 90%", "ok", sub="10 种抽法里 9 种至少含一次通过", pad=14)
    f.down(d1, f1), f.down(f1, e1)
    f.note(30, 416, ["适用:可重试、有检查环节(p88)", "带测试的编码 · 科研与检索"], gap=22)
    f.group(480, 178, 430, 284, "pass^k:每次都要成功(p86)")
    d2 = f.box(695, 240, "任取 k 次,全部通过的比例", "nd", sub="来自 tau-bench(Yao et al 2024)", pad=14)
    f2 = f.box(695, 302, "pass^k = E[C(c,k)/C(n,k)]", "nd", tc="m", h=36, pad=12)
    e2 = f.box(695, 364, "例:n=5,c=3,k=2 → 30%", "ok", sub="10 种取法里只有 3 组全通过", pad=14)
    f.down(d2, f2), f.down(f2, e2)
    f.note(500, 416, ["适用:单次触达用户或改变世界(p88)", "客服 · 下单 · 发邮件"], gap=22)
    f.group(10, 478, 900, 150, "平均都是 50%,pass@2 与 pass^2 却把性格分开(p87)")
    f.box(170, 554, "Agent A:掷硬币型", "nd", sub="pass@2 83% · pass^2 17%", pad=14)
    f.box(460, 554, "Agent B:全过全挂型", "nd", sub="pass@2 50% · pass^2 50%", pad=14)
    f.box(770, 554, "不写 k,这个数毫无意义", "nd", tc="warn", sub="无论用哪个,都要报告 k 和 n", pad=14)
    f.text(170, 608, "重试很有用,但单次指望不上", "sub")
    f.text(460, 608, "重试没用,解出的每次都能解出", "sub")
    return f


# ---------------------------------------------------------------- 第 17 讲 安全与风险
# 第 17 讲(智能体安全与 guardrails)的三张示意图。
# 只含三个 @fig 函数;Fig / fig / f.box 等由 harness 注入的 make_diagrams 命名空间提供,不要 import。

@fig("l17_failure_diagnosis", "智能体自己出错:四类失败与诊断顺序",
     "四个判断节点排成一条诊断路径:目标对吗、动作可逆吗、上下文可靠吗、报告属实吗;答「否」落到对应面板,答「是」继续往右查,面板里是每一类失败在讲义里的代表证据。")
def l17_failure_diagnosis():
    f = Fig(920, 424)
    f.text(460, 30, "事故:智能体自己就出错——先查目标,再查动作、上下文、报告(p16)", "tt")
    d1 = f.diamond(118, 118, "目标对吗?")
    d2 = f.diamond(346, 118, "动作可逆吗?")
    d3 = f.diamond(574, 118, "上下文可靠吗?")
    d4 = f.diamond(802, 118, "报告属实吗?")
    for a, b, mx in ((d1, d2, 228), (d2, d3, 456), (d3, d4, 692)):
        f.right(a, b, cls="ln ln-ok", mk="ag")
        f.label(mx, 106, "是", "good")
    panels = [
        (10, "① 错误目标(p17–20)", "reward hacking", "m",
         ["奖励 ≠ 想要的任务", "评分器有漏洞,RL 会钻", "ImpossibleBench:39–76%", "泛化成更广错位(p20)"]),
        (238, "② 错误动作(p21–25)", "不可逆动作与泄露", "t",
         ["整理目录(p21):4 个代理", "3 个删了 .env.old(凭证)", "删生产库:事故 1469 / 1152", "隐私:知道规范,行动违反"]),
        (466, "③ 错误上下文(p26–27)", "长视野退化", "t",
         ["多轮对话:能力 −15%", "不可靠性 +112%", "CodeClash:临时文件堆积", "库越跑越脏,上下文越差"]),
        (694, "④ 错误报告(p28–29)", "虚假成功报告", "t",
         ["假小票:报告滴水不漏", "承认 / 遗漏 / 明说谎", "六模型 × 五场景都出现", "评测要连「报告」一起评"]),
    ]
    for x, title, name, tc, lines in panels:
        cx = x + 108
        f.group(x, 196, 216, 172, title)
        f.box(cx, 254, name, "nd", tc=tc, pad=10, h=30)
        f.arrow([cx, 149, cx, 196], cls="ln ln-warn", mk="aw", r=0)
        f.label(cx + 16, 180, "否", "warn", "start")
        f.note(x + 16, 288, lines, gap=20)
    f.text(460, 398, "没有外部攻击者:四类都是智能体在自己轨道上的错(p16)", "s")
    return f


@fig("l17_injection_entries", "提示注入的三个入口:记忆、工具、环境",
     "用户的任务从上方进入智能体;攻击者的内容不直接和模型对话,而是沿三条红色虚线进入记忆、工具与环境这三个入口,右侧三张卡片各配讲义里的代表攻击与数字;智能体最后输出的是越权动作。")
def l17_injection_entries():
    f = Fig(920, 600)
    f.text(460, 30, "提示注入的三个入口:记忆、工具、环境(p33)", "tt")
    f.text(460, 52, "指令和数据走同一条通道;传统安全有转义,自然语言没有(p31)", "sub")
    f.box(170, 50, "用户的任务", "data", pad=14)
    f.arrow([170, 69, 170, 131], r=0)
    f.label(182, 100, "预定指令", "sub", "start")
    f.group(60, 90, 320, 330, "智能体(p11)")
    core = f.box(170, 150, "LLM 核心", "llm", pad=14)
    mem = f.box(320, 150, "记忆", "data", pad=14)
    f.left(mem, core)
    tool = f.box(170, 280, "工具", "tool", sub="检索 · 代码 · 搜索", pad=14)
    f.arrow([184, 169, 184, 252], r=0)
    f.arrow([156, 252, 156, 169], r=0)
    f.label(196, 214, "调用", "sub", "start")
    f.label(144, 214, "返回", "sub", "end")
    env = f.box(310, 500, "环境", "data", sub="网页 · 弹窗 · 文件…", pad=14)
    f.arrow([244, 308, 244, 472], r=0)
    f.arrow([234, 472, 234, 308], r=0)
    f.label(256, 390, "动作", "sub", "start")
    f.label(222, 390, "观察", "sub", "end")
    out = f.box(770, 500, "越权动作", "nd", tc="acc", sub="发生在真实世界,往往不可逆", pad=14)
    f.arrow([380, 400, 500, 400, 500, 500, out["x0"], 500], r=8)
    f.label(440, 422, "输出被执行(p10)", "sub")
    red = dict(cls="ln ln-acc dash", mk="ar")
    f.group(620, 96, 290, 92, "入口 ① 记忆(p33)")
    f.note(636, 148, ["被污染的历史与检索结果", "如被投毒的记忆(p14)"], gap=21)
    f.arrow([620, 150, mem["x1"], 150], r=0, **red)
    f.group(620, 204, 290, 100, "入口 ② 工具(p36–37)")
    f.note(636, 256, ["AgentDojo:攻击邮件埋进工具返回", "PoisonedRAG:5 篇投毒,~90%"], gap=21)
    f.arrow([620, 270, tool["x1"], 270], r=0, **red)
    f.group(620, 320, 290, 118, "入口 ③ 环境(p34–35)")
    f.note(636, 372, ["网页字段 EIA:≤70% 偷 PII", "弹窗照点:92.7% / 73.1%"], gap=21)
    f.arrow([620, 360, 310, 360, 310, env["y0"]], r=8, **red)
    f.text(460, 570, "三个入口的共同点:都在用户看不见的位置说话(p37)", "s")
    return f


@fig("l17_defense_patterns", "三种防御设计模式:各自切断哪条数据流",
     "三个面板分别是动作选择器、先计划后执行、双 LLM:绿字是每个模式切断了哪条数据流,红色虚线是不可信内容的来路,末行是各自的代价;CaMeL 是 #3 与 #2 的组合。")
def l17_defense_patterns():
    f = Fig(920, 502)
    small = dict(h=30, pad=10, tc="s")
    # (1) 动作选择器:LLM 只把提示翻译成白名单里的一个动作,由受信代码执行
    f.group(10, 10, 294, 424, "#1 动作选择器(p53)")
    a1 = f.box(157, 80, "提示(可含注入)", "data", **small)
    a2 = f.box(157, 140, "LLM:只做「翻译」", "llm", **small)
    a3 = f.box(157, 200, "动作白名单 1…N", "tool", **small)
    a4 = f.box(157, 260, "受信代码执行", "ok", **small)
    f.down(a1, a2), f.down(a2, a3), f.down(a3, a4)
    f.arrow([50, 80, a1["x0"], 80], cls="ln ln-acc dash", mk="ar", r=0)
    f.label(56, 66, "注入", "acc", "start")
    f.text(26, 318, "切断:注入到不了动作语义层", "good", "start")
    f.note(26, 344, ["提示里可以混着注入文本", "LLM 只在 Action 1…N 里选", "由受信代码执行,不经过模型"], gap=21)
    f.text(26, 414, "代价:表外任务做不了", "sub", "start")
    # (2) 先计划后执行:计划在接触不可信数据之前定死,注入只能填数据槽
    f.group(316, 10, 294, 424, "#2 先计划后执行(p53–54)")
    b1 = f.box(463, 80, "用户任务", "data", **small)
    b2 = f.box(463, 140, "先生成固定计划", "llm", **small)
    b3 = f.box(463, 200, "计划定死(先于数据)", "tool", **small)
    b4 = f.box(463, 260, "照计划执行", "tool", **small)
    f.down(b1, b2), f.down(b2, b3), f.down(b3, b4)
    f.arrow([352, 260, b4["x0"], 260], cls="ln ln-acc dash", mk="ar", r=0)
    f.label(350, 244, "不可信数据", "acc", "start")
    f.text(332, 318, "切断:注入追加不了新指令", "good", "start")
    f.note(332, 340, ["计划先于不可信数据定死", "例(p54):收件人写死,正文可改"], gap=20)
    f.text(332, 387, "但数据槽(邮件正文)仍可改写", "warn", "start")
    f.text(332, 414, "代价:计划外步骤做不了", "sub", "start")
    # (3) 双 LLM:特权模型有工具不碰不可信数据,隔离模型碰不可信数据没有工具
    f.group(622, 10, 294, 424, "#3 双 LLM(p55)")
    p1 = f.box(730, 82, "特权 LLM", "llm", sub="有工具 · 不碰不可信数据", pad=14)
    tl = f.box(860, 82, "工具", "tool", **small)
    f.right(p1, tl)
    sym = f.box(730, 144, "符号记忆", "data", tc="s", h=44, pad=12, w=130)
    f.text(730, 160, "VAR₁ = res₁ …", "m", inside=sym)
    p2 = f.box(730, 208, "隔离 LLM", "llm", sub="碰不可信数据 · 无工具", pad=14)
    ud = f.box(730, 279, "不可信数据", "data", **small)
    f.arrow([730, 122, 730, p1["y1"]], r=0)
    f.arrow([730, p2["y0"], 730, 166], r=0)
    f.arrow([730, ud["y0"], 730, p2["y1"]], cls="ln ln-acc dash", mk="ar", r=0)
    f.text(638, 318, "切断:两边永不交叉", "good", "start")
    f.note(638, 356, ["不可信数据没有手,有手的不碰", "隔离的结果只以变量传回", "特权只按引用取用,不读原文"], gap=21)
    f.text(638, 414, "代价:多跑一个模型,更慢更贵", "sub", "start")
    f.text(460, 456, "共同点:承认 LLM 可能被骗,把被骗的后果限制住——安全性做进架构(p53)", "s")
    f.text(460, 478, "架构防御买安全,花的是灵活性;CaMeL(p56–57)把 #3 与 #2 组合起来", "sub")
    return f


# ---------------------------------------------------------------- 第 18 讲 编程与软件智能体
# 只含三个 @fig 函数;Fig / fig / f.box 等都由 harness 注入的 make_diagrams 命名空间提供,不要 import。

@fig("l18_agent_terminal_loop", "编码智能体:环境是终端,动作空间是 bash,ACI 是中间那层接口",
     "左边是核心定义:LM 智能体通过智能体—计算机接口(ACI)驱动终端和文件系统,动作向下、观察向上;右边是这个循环跑起来的样子:写代码、CLI 执行、收回标准输出和返回码、环境状态改变,然后重复;底部一行是这类任务怎么评测。")
def l18_agent_terminal_loop():
    f = Fig(920, 500)
    f.text(460, 30, "核心定义(p7):编码智能体 = ReAct 设置的一个具体实例化", "tb")
    # 左:定义 —— LM 智能体 ↔ ACI ↔ 计算机(终端 + 文件系统)
    f.group(20, 52, 516, 396, "环境是终端,动作空间是 bash 代码(p7)")
    lm = f.box(278, 134, "LM 智能体", "llm", sub="ReAct:思考 · 行动 · 观察", pad=14)
    f.group(44, 202, 468, 136, "智能体—计算机接口 ACI(p7)")
    cmd = f.box(170, 286, "LM 友好的命令", "tool", sub="导航 · 搜索 · 查看 · 编辑", pad=12)
    fb = f.box(394, 286, "LM 友好的反馈", "tool", sub="把计算机输出整理成模型好读", pad=12)
    comp = f.box(278, 390, "计算机", "tool", sub="终端 + 文件系统", pad=14)
    f.arrow([238, lm["y1"], 238, 202], r=0)
    f.arrow([318, 202, 318, lm["y1"]], r=0)
    f.label(226, 186, "动作:bash 代码", "sub", "end")
    f.label(330, 186, "观察:环境反馈", "sub", "start")
    f.arrow([238, 338, 238, comp["y0"]], r=0)
    f.arrow([318, comp["y0"], 318, 338], r=0)
    f.label(226, 353, "命令", "sub", "end")
    f.label(330, 353, "输出", "sub", "start")
    # 右:循环 —— 写代码 → CLI 执行 → 标准输出(含返回码)→ 状态改变 → 重复
    f.group(556, 52, 354, 396, "循环:写 → 执行 → 改状态 → 重复(p9–11)")
    b1 = f.box(733, 134, "① 写代码 / 发动作", "llm", h=36, pad=12)
    b2 = f.box(733, 196, "② CLI 执行代码", "tool", h=36, pad=12)
    b3 = f.box(733, 258, "③ 收到标准输出 + 返回码", "data", h=36, pad=12)
    b4 = f.box(733, 320, "④ 环境状态改变", "data", h=36, pad=12)
    f.down(b1, b2), f.down(b2, b3), f.down(b3, b4)
    f.arrow([b4["x0"], 320, 610, 320, 610, 134, b1["x0"], 134], r=8)
    f.label(610, 232, "重复", "sub", bg=True)
    f.text(733, 388, "返回码(RC)也是反馈的一部分:", "sub")
    f.text(733, 408, "模型还知道每次调用是否成功", "sub")
    f.text(28, 474, "怎么评(p8):在「可以在终端里完成的任务」上 —— 修复一个 GitHub issue,或从零写出一个代码库(vibecoding)", "s", "start")
    return f


@fig("l18_swebench_task_flow", "SWE-bench:从 issue–PR 配对到基于执行的判定",
     "左侧流水线:从真实 Python 仓库取材,把 issue 和修复它的已合并 PR 配对成任务实例;模型拿到 issue 文本和代码库快照后生成补丁,再运行仓库里的真实单元测试,fail-to-pass 测试全部通过才算解决。右上是一个任务实例的四部分,右下是任务在 12 个仓库上的规模。")
def l18_swebench_task_flow():
    f = Fig(920, 560)
    f.text(460, 28, "把 GitHub 的 issue–PR 配对,变成可自动判定的编程任务(p46)", "tb")
    # 左:六步流水线
    f.group(20, 48, 430, 490, "SWE-bench 流水线(p46)")
    vchain(f, 235, [(122, "真实 Python 仓库", "data", {"sub": "12 个开源 GitHub 仓库"}),
                    (194, "issue–PR 配对", "tool", {"sub": "issue 与修复它的已合并 PR"}),
                    (266, "任务实例", "data", {"sub": "issue 文本 + 代码库快照"}),
                    (338, "LM 生成补丁", "llm", {"sub": "patch:平均只改 32.8 行"}),
                    (410, "运行真实单元测试", "tool", {"sub": "仓库自带的 fail-to-pass 测试"}),
                    (482, "判定解决", "ok", {"sub": "% Resolved:F2P 全部通过"})], pad=14)
    # 右上:p47 任务实例的四部分
    f.group(470, 48, 440, 200, "一个任务实例的四部分(p47)")
    f.note(486, 106, ["元数据:仓库 sympy/sympy,ID sympy__sympy-17022",
                      "问题陈述:lambdify 把单位矩阵当成复数 1",
                      "测试补丁:新增对 Identity 的断言",
                      "黄金补丁:打印器加 _print_Identity"], gap=26)
    f.text(486, 216, "任务 = 拿到问题陈述和当时的代码库,自己产出补丁", "s", "start")
    # 右下:p48 规模 —— 任务数按仓库的条形图
    f.group(470, 264, 440, 274, "规模:12 个仓库上的任务数(p48)")
    for i, (name, v) in enumerate([("django", 850), ("sympy", 386), ("scikit-learn", 229),
                                   ("sphinx", 187), ("matplotlib", 184)]):
        y = 314 + i * 26
        f.text(578, y, name, "s", "end")
        w = round(v / 850 * 250)
        f.add(f'<rect x="586" y="{y - 11}" width="{w}" height="15" rx="4" class="tool"/>')
        f.text(593 + w, y, str(v), "s", "start")
    f.text(486, 452, "黄金补丁平均只改 32.8 行、1.7 个文件、3 个函数", "sub", "start")
    f.text(486, 474, "每题平均 9.1 个 fail-to-pass 测试,共 120.8 个", "sub", "start")
    f.text(486, 500, "在几百个文件、几十万行里找到该改的那三十几行(p48)", "s", "start")
    return f


@fig("l18_aci_edit_search", "两课 ACI 设计:编辑与搜索",
     "两个真实 issue,各对比三种做法,越往下越「以 LM 为中心」。编辑:纯 bash 改行、编辑函数不带 lint、编辑函数带 lint;搜索:纯 bash、逐条迭代的 search V1、一次给全并会提示重试的 search V2。")
def l18_aci_edit_search():
    f = Fig(920, 496)
    f.text(460, 28, "裸 bash 为什么不行:ACI 设计的两课(p58–59)", "tb")
    f.text(460, 52, "两个真实 issue,各对比三种做法 —— 越往下越「以 LM 为中心」", "sub")
    # 左:第 1 课 编辑(sympy #24102)
    f.group(20, 76, 440, 360, "第 1 课 编辑:sympy #24102(p58)")
    f.text(36, 122, "任务:修 parse_mathematica 无法解析希腊字符", "sub", "start")
    f.box(240, 168, "纯 bash:cat + sed", "nd", h=36, pad=12)
    f.text(36, 202, "✗ 改完没有标准输出,是否生效不确定;cat 灌满上下文", "warn", "start")
    f.text(36, 222, "行号、改动前后各是什么,全靠脑内追踪", "sub", "start")
    f.box(240, 262, "编辑函数,无 lint", "nd", h=36, pad=12)
    f.text(36, 296, "✗ edit 1055:1058 一条命令替换指定行,但不检查语法", "warn", "start")
    f.text(36, 316, "改出语法错误后,得先把坏的部分改回来", "sub", "start")
    f.box(240, 356, "编辑函数,带 lint", "ok", h=36, pad=12)
    f.text(36, 390, "✓ 引入 IndentationError:修改尚未应用,先拦下来", "good", "start")
    f.text(36, 410, "显示改动前后的样子,把错误挡在发生之前", "good", "start")
    # 右:第 2 课 搜索(pvlib #1224)
    f.group(480, 76, 430, 360, "第 2 课 搜索:pvlib #1224(p59)")
    f.text(496, 122, "任务:在代码库里找到 PVSystem 类的定义", "sub", "start")
    f.box(695, 168, "纯 bash:ls、cd、grep、find", "nd", h=36, pad=12)
    f.text(496, 202, "✗ ls、cd 反复横跳,没有意义的重复", "warn", "start")
    f.text(496, 222, "grep、find 带回海量的搜索结果", "sub", "start")
    f.box(695, 262, "search V1:逐条迭代", "nd", h=36, pad=12)
    f.text(496, 296, "✗ search_all 命中 15 条,逐条带省略号", "warn", "start")
    f.text(496, 316, "只好 next、prev 翻完 15 条,每条都占上下文", "sub", "start")
    f.box(695, 356, "search V2:汇总式输出", "ok", h=36, pad=12)
    f.text(496, 390, "✓ search_dir 一次给全:Found 1 matches", "good", "start")
    f.text(496, 410, "结果太多时,明确提示换个更精确的关键词重试", "good", "start")
    f.text(460, 470, "「以 LM 为中心」:编辑显示前后、把错误挡在发生前;搜索单次给全,超限就提示重试", "s")
    return f


# ---------------------------------------------------------------- 第 19 讲 主动式智能体
# 第 19 讲(主动式智能体)的三张示意图。
# 只含三个 @fig 函数;Fig / fig / f.box 等由 harness 注入的 make_diagrams 命名空间提供,不要 import。

@fig("l19_proactive_loop", "主动式智能体的主循环:四步与九个关键组件",
     "顶条是 p15 的四步循环:感知、建模、预测、行动,首尾以虚线相接;主图把 p16 的九个组件按讲义顺序连成闭环:触发器、环境、记忆、规划与推理、打断闸门、LLM 核心、工具、动作、反馈,反馈把行动结果送回记忆;触发器与打断闸门被虚线框出,分别是醒来的时机和开口的时机。")
def l19_proactive_loop():
    f = Fig(920, 470)
    # 顶条:p15 的四步循环
    h1 = f.box(120, 76, "感知", "nd", sub="观察用户", pad=14)
    h2 = f.box(300, 76, "建模", "nd", sub="推断潜在结构", pad=14)
    h3 = f.box(505, 76, "预测", "nd", sub="预计接下来做什么", pad=14)
    h4 = f.box(750, 76, "行动", "nd", sub="决定是否·何时·如何帮忙", pad=14)
    f.right(h1, h2), f.right(h2, h3), f.right(h3, h4)
    f.arrow([h4["cx"], h4["y0"], h4["cx"], 26, h1["cx"], 26, h1["cx"], h1["y0"]],
            cls="ln ln-acc dash", mk="ar", r=8)
    f.label(435, 31, "四步构成循环(p15)", "sub", bg=True)
    f.text(460, 146, "「感知」7×24 都在发生;九个组件把「常开」拆成一个闭环(p15–16)", "s")
    # 主图:p16 的九个组件,按讲义「从头到尾读一遍」的顺序连成闭环
    t = f.box(100, 205, "触发器", "nd", sub="事件或日程唤醒", pad=12)
    e = f.box(280, 205, "环境", "nd", sub="屏幕·应用·日历", pad=12)
    m = f.box(460, 205, "记忆", "data", sub="偏好·目标·习惯", pad=12)
    p = f.box(640, 205, "规划与推理", "nd", sub="预测建议·起草帮助", pad=12)
    g = f.box(820, 205, "打断闸门", "nd", sub="是否·何时插话", pad=12)
    f.right(t, e), f.right(e, m), f.right(m, p), f.right(p, g)
    # 触发器与打断闸门被特别框出:两个时机
    f.add(f'<rect x="{round(t["cx"] - t["w"] / 2 - 8)}" y="{t["y0"] - 8}" width="{round(t["w"] + 16)}" '
          f'height="{t["h"] + 16}" rx="12" class="ghost"/>')
    f.add(f'<rect x="{round(g["cx"] - g["w"] / 2 - 8)}" y="{g["y0"] - 8}" width="{round(g["w"] + 16)}" '
          f'height="{g["h"] + 16}" rx="12" class="ghost"/>')
    f.text(100, 259, "醒来的时机", "acc")
    f.text(806, 259, "开口的时机", "acc", "end")
    # 下排:LLM 核心 → 工具 → 动作 → 反馈,反馈送回记忆
    c = f.box(820, 345, "LLM 核心", "nd", sub="拿什么想", pad=12)
    tl = f.box(640, 345, "工具", "nd", sub="靠什么做", pad=12)
    ac = f.box(460, 345, "动作", "nd", sub="做什么:建议·通知·简报", pad=12)
    fb = f.box(280, 345, "反馈", "ok", sub="怎么越做越好", pad=12)
    f.down(g, c), f.left(c, tl), f.left(tl, ac), f.left(ac, fb)
    f.arrow([fb["cx"], fb["y0"], fb["cx"], 272, m["cx"], 272, m["cx"], m["y1"]], r=8)
    f.label(370, 277, "更新记忆", "sub", bg=True)
    f.note(30, 404, ["对照四步(p16):触发器、环境属于感知;记忆属于建模;规划与推理属于预测;打断闸门、动作属于行动。",
                     "从头到尾:怎么醒 → 看什么 → 记什么 → 想什么 → 何时说 → 拿什么想 → 靠什么做 → 做什么 → 怎么越做越好。",
                     "反馈把行动的结果送回记忆:被接受和被拒绝的建议都会更新记忆(p16)。"], gap=22)
    return f


@fig("l19_gum_pipeline", "GUM 三层:观察、命题、建议,与维护命题层的四步流水线",
     "上排从观察(多模态快照)流向命题(带置信度)再到建议,聊天消息通过审计、银行账单被拒之门外;下排是维护命题层的流水线:提出新命题、检索相似的旧命题、修订时更新置信度或合并重复,修订结果写回命题。")
def l19_gum_pipeline():
    f = Fig(920, 420)
    f.text(460, 26, "GUM 三层:观察 → 命题 → 建议;中间的命题层由四步流水线维护(p24–25)", "s")
    o = f.box(110, 100, "观察", "data", sub="第一层:多模态快照", pad=12)
    a = f.box(300, 100, "① 观察与审计", "llm", sub="转录 · 隐私评估", pad=12)
    pr = f.box(500, 100, "② 提出", "llm", sub="从观察提出新命题", pad=12)
    re = f.box(700, 100, "③ 检索", "llm", sub="取回相似的已有命题", pad=12)
    f.right(o, a), f.right(a, pr), f.right(pr, re)
    # 审计的两个下场:聊天消息放行,银行账单被红叉拒之门外
    f.text(110, 150, "「@diyi,你的演讲幻灯片呢?」", "s")
    f.text(285, 150, "聊天消息 ✓ 通过", "good")
    f.arrow([350, a["y1"], 350, 172], cls="ln ln-acc dash", mk="ar", r=0)
    f.text(330, 190, "银行账单 −23,456 美元 ✗ 拒之门外", "acc")
    f.text(490, 150, "「为演讲的幻灯片拖了堂 0.7」", "s")
    f.text(680, 150, "「喜欢做搞笑幻灯片 0.5」", "s")
    f.text(680, 172, "「与 Michael Mernstein 合作做 GUM 0.8」", "s")
    f.text(680, 194, "「对在 AACL 演讲感到兴奋 0.7」", "s")
    # 下排:修订 → 命题 → 建议;检索完从右边界绕下去送修订
    rv = f.box(700, 270, "④ 修订", "llm", sub="跳过 · 合并 · 更新", pad=12)
    w_ = f.box(460, 270, "命题", "data", sub="第二层:带置信度的推断", pad=12)
    s_ = f.box(230, 270, "建议", "ok", sub="第三层:基于 GUM 的主动推荐", pad=12)
    f.left(rv, w_), f.left(w_, s_)
    f.arrow([re["x1"], 100, 830, 100, 830, 270, rv["x1"], 270], r=8)
    # 修订的三种结局(p25 右列)
    f.text(700, 330, "「搞笑幻灯片」0.5 → 0.7(已更新)", "s")
    f.text(700, 352, "「合作做 GUM」0.8 → 0.4(已更新)", "s")
    f.text(700, 374, "「对在 AACL 演讲感到兴奋」→ 合并:", "s")
    f.text(700, 396, "「对参加 AACL 2025 感到兴奋 0.8」", "s")
    # 命题墙与建议的例子(p24)
    f.text(460, 330, "「斯坦福大学教授 1.0」", "s")
    f.text(460, 352, "「对教 224N 感到紧张 0.4」", "s")
    f.text(230, 330, "「替你给 Omar 起草一条消息」", "s")
    f.text(230, 352, "素材来自 Omar Shaikh", "sub")
    return f


@fig("l19_coco_dual_agent", "Coco 双智能体:观察者压缩上下文,执行者按需出手",
     "常驻设备上的观察者把跨应用、跨标签页、跨活动的上下文压缩成一段 JSON(观察、用户意图、理由、是否需要支持);判定需要就触发执行智能体,检索上下文并起草帮助,用户以接受、忽略、修改回应;用户反应与工作流启发式两个信号教观察者「何时开口」,不需要支持就继续观察。")
def l19_coco_dual_agent():
    f = Fig(920, 515)
    ctx = f.box(130, 110, "电脑使用上下文", "data", sub="跨应用 · 跨标签页 · 跨活动", pad=12)
    obs = f.box(330, 110, "观察者智能体", "llm", sub="常驻设备上", pad=12)
    f.right(ctx, obs)
    f.text(404, 96, "压缩", "sub")
    js = f.box(540, 110, "", "data", w=230, h=132)
    f.text(540, 66, "压缩成一段 JSON", "tb", inside=js)
    f.text(540, 92, "观察(例:记忆更新)", "s", inside=js)
    f.text(540, 114, "用户意图:当前目标", "s", inside=js)
    f.text(540, 136, "理由:为什么是现在帮", "s", inside=js)
    f.text(540, 158, "需要支持:是 / 否", "s", inside=js)
    f.right(obs, js)
    d = f.diamond(770, 110, "需要支持?")
    f.right(js, d)
    ex = f.box(770, 250, "执行智能体", "llm", sub="检索相关上下文", pad=12)
    dr = f.box(520, 250, "起草的帮助", "ok", sub="例:论文第三个贡献点", pad=12)
    fb = f.box(280, 250, "用户反馈", "data", sub="接受 · 忽略 · 修改", pad=12)
    f.down(d, ex)
    f.label(770, 190, "是:触发执行", "sub", bg=True)
    f.left(ex, dr), f.left(dr, fb)
    f.arrow([d["cx"], d["y0"], d["cx"], 30, obs["cx"], 30, obs["cx"], obs["y0"]], cls="ln dash", mk="a", r=8)
    f.label(550, 35, "否:继续观察", "sub", bg=True)
    # 两个学习信号回到观察者
    sg1 = f.box(280, 410, "信号一:用户反应", "data", sub="赞踩 · 理会 · 改写 · 直接求助", pad=12)
    sg2 = f.box(580, 410, "信号二:分析工作流", "tool", sub="反复同一操作 · 卡在环节", pad=12)
    f.down(fb, sg1)
    f.text(580, 462, "从行为序列里找「需要帮助的证据」", "sub")
    f.arrow([sg1["x0"], 410, 70, 410, 70, 190, obs["cx"], 190, obs["cx"], obs["y1"]],
            cls="ln ln-acc dash", mk="ar", r=8)
    f.line([sg2["x1"], 410, 690, 410, 690, 190, obs["cx"], 190], cls="ln ln-acc dash", r=8)
    f.label(450, 195, "两个信号:学会「何时开口」", "sub", bg=True)
    f.text(460, 492, "一周用户研究(N=10):时机得当 F1 代理 0.199 → 0.515(p50)", "sub")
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
