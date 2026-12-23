#!/usr/bin/env python3
"""Build the CS 329Z Chinese study site: content/*.md + originals -> site/ static HTML."""
import datetime
import hashlib
import html
import json
import os
import re
import shutil
import subprocess
from pathlib import Path

import markdown as md_lib

ROOT = Path(__file__).parent
SITE = ROOT / "site"
# 课程 PDF/HTML 原件:默认取项目同级的 originals/ 或 cs329z-materials/,可用环境变量 CS329Z_MATERIALS 覆盖。
# (本文件同时是仓库 source/ 里的源码镜像,两种位置都能直接运行)
_MATERIALS = (ROOT.parent / "originals", ROOT.parent / "cs329z-materials")
SRC_MATERIALS = Path(os.environ.get("CS329Z_MATERIALS") or next((p for p in _MATERIALS if p.is_dir()), _MATERIALS[0]))
CONTENT = ROOT / "content"


def _data_dir(name):
    """slides/ hw/ figures/ 数据目录:项目根目录下没有时,退回到上一级(仓库根目录)。
    从仓库的 source/ 镜像重建时,就能复用已提交的讲义、作业与图表。"""
    for p in (ROOT / name, ROOT.parent / name):
        if p.is_dir():
            return p
    return ROOT / name


SLIDES, HW_DIR, FIGURES = _data_dir("slides"), _data_dir("hw"), _data_dir("figures")
WEEK_ORDER = [
    "week01_introduction", "week02a_llms_for_builders", "week02b_rag",
    "week03a_tool_use_mcp", "week03b_frameworks", "week04a_agent_patterns",
    "week04b_memory", "week05a_multi_agent", "week05b_optimization",
    "week10_terminal_bench",
    "week06b_data", "week07a_data_selection", "week07b_evaluation",
    "week08a_llm_as_judge", "week16_swebench", "week08b_safety", "week09b_coding_agents",
    "week11a_proactive_agents", "week11b_open_problems",
]

# ── 官网数据快照(data/upstream.json,由 sync_official.py --write 生成,随仓库提交)──────────────
# 课表(讲次日期、slides、录像、讲者)、阅读清单(在册/下架、讲次、Readings / Additional readings 的
# 分档与顺序)和截止日期,全部来自官网仓库 cs329z/cs329z.github.io 的 data/schedule.json 与
# data/deadlines.json。本文件不手写这些数据,只保留官网没有的东西:中文标题(TOPICS / LECTURE_ZH /
# VIDEO_ZH / DEADLINE_ZH)和本站镜像文件名(CODE_ZIPS / HOMEWORKS)。
# 每篇材料是否在册、挂在哪一讲、排在第几位都以快照为准:快照里没有的页面 = 官网已不再列出
# (标「官网已下架」,译文保留);快照里没有对应页面的条目 = 官网新增,只列原文链接。
_UP_PATH = ROOT / "data" / "upstream.json"
UP = json.loads(_UP_PATH.read_text(encoding="utf-8")) if _UP_PATH.exists() else {
    "synced": "未核对", "lectures": [], "deadlines": [], "entries": []}

# 小节 id(历史沿用,manifest 与页面锚点都引用它)→ (中文主题名, 对应的官网讲次:slides 文件名或标题关键词)
TOPICS = {
    "week01_introduction": ("课程导论", "lecture01.pdf"),
    "week02a_llms_for_builders": ("给开发者的 LLM", "lecture02.pdf"),
    "week02b_rag": ("检索增强生成 RAG", "lecture03.pdf"),
    "week03a_tool_use_mcp": ("工具调用与 MCP", "lecture04.pdf"),
    "week03b_frameworks": ("框架与编排", "lecture05.pdf"),
    "week04a_agent_patterns": ("Agent 设计模式", "lecture06.pdf"),
    "week04b_memory": ("Agent 记忆", "lecture07.pdf"),
    "week05a_multi_agent": ("多智能体系统", "lecture08.pdf"),
    "week05b_optimization": ("优化:测试时计算与提示优化", "lecture09.pdf"),
    "week10_terminal_bench": ("嘉宾讲座:Terminal-Bench 与 Harbor", "lecture10.pdf"),
    "week06b_data": ("智能体需要什么数据?", "lecture11.pdf"),
    "week07a_data_selection": ("数据选择与质量", "lecture12.pdf"),
    "week07b_evaluation": ("评测基础与基准设计", "lecture13.pdf"),
    "week08a_llm_as_judge": ("LLM-as-Judge 与评测基础设施", "lecture15.pdf"),
    "week16_swebench": ("嘉宾讲座:SWE-bench", "Guest Lecture: SWE-bench"),
    "week08b_safety": ("安全与风险", "lecture17.pdf"),
    "week09b_coding_agents": ("编程智能体", "lecture18.pdf"),
    "week11a_proactive_agents": ("个人智能体:从被动到主动", "lecture19.pdf"),
    "week11b_open_problems": ("开放问题与期末演示", "Final Project Demo Day"),
}
LECTURE_ZH = {        # slides 文件名 → 中文标题
    "lecture01.pdf": "课程导论:什么是智能体系统?",
    "lecture02.pdf": "给开发者的 LLM",
    "lecture03.pdf": "构建基石:检索增强生成 RAG",
    "lecture04.pdf": "工具调用与函数调用",
    "lecture05.pdf": "框架与编排",
    "lecture06.pdf": "智能体设计模式与脚手架",
    "lecture07.pdf": "智能体记忆架构",
    "lecture08.pdf": "多智能体系统",
    "lecture09.pdf": "优化:测试时计算与提示优化",
    "lecture10.pdf": "嘉宾讲座:Terminal-Bench 与 Harbor(智能体评测)",
    "lecture11.pdf": "智能体需要什么数据?",
    "lecture12.pdf": "数据选择与质量",
    "lecture13.pdf": "评测基础与基准设计",
    "lecture15.pdf": "LLM-as-Judge 与评测基础设施",
    "lecture17.pdf": "安全与风险",
    "lecture18.pdf": "编程与软件智能体",
    "lecture19.pdf": "主动式智能体",
}
VIDEO_ZH = {          # 只有录像的讲次:标题关键词 → 中文标题
    "Fireside Chat": "炉边谈话:吴恩达(Andrew Ng)",
    "Guest Lecture: SWE-bench": "嘉宾讲座:SWE-bench",
}
DEADLINE_ZH = {       # 官网截止日期的英文名 → 中文说明
    "HW1 Released": "HW1《Build an Agentic Harness》发布",
    "Project Proposal Due": "Project Proposal 截止",
    "HW1 Due": "HW1 截止",
    "HW2 Released": "HW2《Building an Evaluation Task》发布",
    "Midpoint Demo Video Due": "期中演示视频截止",
    "Midway Report Due": "期中报告截止",
    "Paper Video Due (10–15 min)": "论文视频截止(10–15 分钟)",
    "HW2 Task Submission Due (during Thanksgiving Break)": "HW2 评测任务提交截止(感恩节假期内)",
    "Paper Video Peer Reviews Due (2 videos)": "论文视频互评截止(2 个视频)",
    "HW2 Peer Reviews Due (3 tasks)": "HW2 互评截止(3 个任务)",
    "Final System Demo (Demo Day)": "Final Project Demo Day(期末系统演示)",
    "Final Report Due": "Final Report 最终报告截止",
}
CODE_ZIPS = {"lecture05.pdf": "lecture05-code.zip"}     # 官方跟练代码仓库的本站镜像
THEME_ZH = {          # 官网课程主题(theme)的中文译名
    "Foundations & Landscape": "基础与全景",
    "Building Blocks": "基本构件",
    "Frameworks & Agent Design": "框架与智能体设计",
    "Memory & Multi-Agent Systems": "记忆与多智能体系统",
    "Optimization": "优化",
    "Data for Agentic Systems": "智能体系统的数据",
    "Evaluation for Agentic Systems": "智能体系统的评测",
    "Safety": "安全",
    "Coding Agents & Proactive Agents": "编程智能体与主动式智能体",
    "Open Problems & Final Demos": "开放问题与期末演示",
}
TIER_LABEL = {"additional": "官网补充阅读"}   # 官网 Additional readings 档的标记;本站不另做重要度标注


def _find_lecture(ref):
    """slides 文件名或标题关键词 → 快照里的讲次(找不到返回 None)"""
    if ref.endswith(".pdf"):
        return next((l for l in UP["lectures"] if l["slides"] == ref), None)
    return next((l for l in UP["lectures"] if ref in l["title"]), None)


TOPIC_LECTURE = {k: _find_lecture(ref) for k, (_, ref) in TOPICS.items()}


def _label(l):
    return f"L{l['no']}" if l and l["no"] else (l["date"] if l else "?")


WEEK_META = {k: (_label(TOPIC_LECTURE[k]), TOPIC_LECTURE[k]["date"] if TOPIC_LECTURE[k] else "?", topic)
             for k, (topic, _) in TOPICS.items()}
DATE_TO_WEEK = {v[1]: k for k, v in WEEK_META.items() if v[1] != "?"}
OFFICIAL, OFFICIAL_BY_SLUG = UP, {e["slug"]: e for e in UP["entries"] if e.get("slug")}
OFFICIAL_SYNCED = UP["synced"]

LIST_LABEL = {"current": "官网清单", "retired": "官网已下架"}
NEW_KIND = {"paper": "全译进行中", "blog": "全文中译进行中", "site": "项目网站"}   # 官网新增条目的类型徽章

def _zh_title(l):
    """讲次的中文标题:有讲义的查 LECTURE_ZH;只有录像的查 VIDEO_ZH;
    两者都没有的(如 Demo Day)用首页主题目录里对应小节的中文名"""
    if l["slides"]:
        return LECTURE_ZH.get(l["slides"], l["title"])
    for k, zh in VIDEO_ZH.items():
        if k in l["title"]:
            return zh
    return next((topic for k, (topic, _) in TOPICS.items() if TOPIC_LECTURE.get(k) is l), l["title"])


# 讲义表:官网挂了 slides 的讲次(含嘉宾讲座)。已镜像的给本地 PDF,尚未镜像的先给官网直链
LECTURES = []
for _l in UP["lectures"]:
    if not _l["slides"] or _l["holiday"]:
        continue
    _row = {"no": _l["no"], "date": _l["date"], "title_zh": LECTURE_ZH.get(_l["slides"], _l["title"]),
            "title": _l["title"], "file": _l["slides"], "url": _l["slides_url"], "video": _l["video"],
            "speakers": [s["name"] for s in _l["speakers"]], "guest": _l["guest"],
            "mirrored": (SLIDES / _l["slides"]).exists()}
    if _l["slides"] in CODE_ZIPS and (SLIDES / CODE_ZIPS[_l["slides"]]).exists():
        _row["code_zip"] = CODE_ZIPS[_l["slides"]]
    if _l["code"]:
        _row["code_repo"] = _l["code"]
    LECTURES.append(_row)
LECTURE_NOS = sorted(l["no"] for l in LECTURES if l["no"])
COURSE_START = next((l["date"] for l in UP["lectures"] if l["date"]), "")
MISSING_LECTURE_NOS = [n for n in range(1, LECTURE_NOS[-1] + 1) if n not in LECTURE_NOS] if LECTURE_NOS else []

# 只有录像、没有 slides 的讲次(炉边谈话、嘉宾讲座);date 用于按时间顺序插入讲义表
VIDEO_ONLY = [{"date": l["date"], "title_zh": _zh_title(l), "guest": l["guest"],
               "title": l["title"], "video": l["video"], "speakers": [s["name"] for s in l["speakers"]]}
              for l in UP["lectures"] if l["video"] and not l["slides"] and not l["holiday"]]


def _clock(h, m, ap):
    return "%d:%s" % (int(h) % 12 + (12 if ap.startswith("p") else 0), m)


def _time_zh(t):
    """'11:59 p.m.' -> '23:59';'3:30–6:30 p.m.' -> '15:30–18:30';'—' -> ''"""
    m = re.fullmatch(r"(\d{1,2}):(\d{2})\s*(a\.m\.|p\.m\.)", t)
    if m:
        return _clock(*m.groups())
    m = re.fullmatch(r"(\d{1,2}):(\d{2})\s*[–-]\s*(\d{1,2}):(\d{2})\s*(a\.m\.|p\.m\.)", t)
    if m:
        h1, m1, h2, m2, ap = m.groups()
        return f"{_clock(h1, m1, ap)}–{_clock(h2, m2, ap)}"
    return "" if t in ("", "—") else t


def _md(date):
    return tuple(int(x) for x in date.split("/"))


# 重要日期:官网截止日期 + 有讲者的嘉宾讲座 / 座谈,按日期合并排序
IMPORTANT_DATES = sorted(
    [(d["date"], DEADLINE_ZH.get(d["event"], d["event"]),
      d["weekday"] + (f" {_time_zh(d['time'])}" if _time_zh(d["time"]) else ""), d.get("url"))
     for d in UP["deadlines"]]
    + [(l["date"], _zh_title(l), l["weekday"], None)
       for l in UP["lectures"] if l["guest"] and not l["holiday"]],
    key=lambda r: _md(r[0]))

# 官网发布的作业;HW 链接为官方 GitHub harness 仓库;pdf/zip 为本站镜像(hw/ 目录,存在才显示)。
# 发布 / 截止日期不手写:("deadline", 官网截止日期名) 从快照里取。
HOMEWORKS = [
    {"no": "HW1", "title_zh": "构建一个智能体脚手架", "title": "Build an Agentic Harness",
     "released": ("deadline", "HW1 Released"), "due": ("deadline", "HW1 Due"),
     "url": "https://github.com/cs329z/assignment1-harness",
     "pdf": "cs329z_assignment1_harness.pdf", "zip": "assignment1-harness.zip"},
    {"no": "Paper Video", "title_zh": "论文视频(课程项目交付物)", "title": "Paper Video (Project Deliverable)",
     "released": "—", "due": ("deadline", "Paper Video Due (10–15 min)"),
     "url": "https://web.stanford.edu/class/cs329z/assignments/paper_video.pdf",
     "pdf": "paper_video.pdf"},
    {"no": "HW2", "title_zh": "构建一个评测任务", "title": "Building an Evaluation Task",
     "released": ("deadline", "HW2 Released"), "due": ("deadline", "HW2 Task Submission Due (during Thanksgiving Break)"),
     "url": "https://github.com/cs329z/assignment2-evals",
     "pdf": "cs329z_assignment2_evaluation.pdf", "zip": "assignment2-evals.zip"},
    # 学生提交的 104 个评测任务(匿名化,官网可浏览/逐个下载);整仓 3.5GB 不做镜像,仅给官方入口
    {"no": "HW2 提交", "title_zh": "学生自建评测任务集(104 个,匿名)",
     "title": "Student-Built Evaluation Tasks (Peer Review)",
     "released": "11/29", "due": "—",
     "url": "https://cs329z.stanford.edu/hw2-submissions/", "label": "官网浏览页(可逐个下载)",
     "extra_url": "https://github.com/cs329z/hw2-submissions"},
]
_DL = {d["event"]: d for d in UP["deadlines"]}


def _dl_date(v):
    return _DL[v[1]]["date"] if isinstance(v, tuple) and v[1] in _DL else (v if isinstance(v, str) else "—")


for _h in HOMEWORKS:
    _h["released"], _h["due"] = _dl_date(_h["released"]), _dl_date(_h["due"])
HW_DATES = {h["no"]: (h["released"], h["due"]) for h in HOMEWORKS}
FM_RE = re.compile(r"^---[ \t]*\n(.*?)\n---[ \t]*(?:\n|$)(.*)$", re.S)

def parse_front_matter(text: str):
    # 结束符 = 第一处独占一行的 '---'。正文里其后还会出现 '---'(分隔线、提示词模板里的横线),
    # 早期版本按「第二个 ---」切分,导致 OSWorld、PrivacyLens、Claude Code 三页的正文被整段丢弃。
    m = FM_RE.match(text) if text.startswith("---") else None
    if not m:
        return {}, text
    fm_raw, body = m.group(1), m.group(2).lstrip("\n")
    meta = {}
    for line in fm_raw.splitlines():
        if ":" in line:
            k, v = line.split(":", 1)
            v = v.strip()
            # 值两侧成对的引号是 YAML 写法,不是标题的一部分(此前 29 篇论文的标题带着引号显示)
            if len(v) > 1 and v[0] == v[-1] and v[0] in "\"'":
                v = v[1:-1]
            meta[k.strip()] = v
    return meta, body

EN_BLOCK = re.compile(r"^:::[ \t]*en[ \t]*\n(.*?)\n:::[ \t]*$", re.S | re.M)

# 样式 / 脚本带内容版本号:页面结构依赖新样式时,浏览器缓存着旧的 style.css 也不会错位
ASSET_VER = hashlib.md5((ROOT / "assets" / "style.css").read_bytes() + (ROOT / "assets" / "site.js").read_bytes()).hexdigest()[:8]
MATH_DISPLAY = re.compile(r"\$\$(.+?)\$\$", re.S)
MATH_INLINE = re.compile(r"(?<![A-Za-z0-9_$])\$([^$\n]{1,200}?)\$(?![A-Za-z0-9_$])")   # 美元金额的第二个 $ 后面紧跟数字,不会被配成公式

TEXT_ARG = re.compile(r"\\text\s*\{")

def _strip_text(tex: str) -> str:
    """去掉 \\text{…} 里的文字(译文会把它翻成中文),只留公式的骨架。"""
    out, i = [], 0
    while True:
        m = TEXT_ARG.search(tex, i)
        if not m:
            return "".join(out) + tex[i:]
        depth, j = 1, m.end()
        while j < len(tex) and depth:
            depth += (tex[j] == "{") - (tex[j] == "}")
            j += 1
        out.append(tex[i:m.end()] + "}")
        i = j

PARA_END = re.compile(r"\n[ \t]*\n")
BLANK = re.compile(r"\n\s*\n")
# 紧跟在显示公式后面的句读(中文句读,或后面隔空格 / 接汉字的西文句读;".5" 这类小数不动)
LEAD_PUNCT = re.compile(r"^[。，；：]|^[.,;:](?=\s|[\u4e00-\u9fff])")
# 段首是这些就不是普通段落:代码、英文块标记、HTML、表格、标题、引用、有序 / 无序列表
NOT_PARA = re.compile(r"(```|:::|[|#<>]|\d+\.\s|[-*+]\s)")

def _flatten(s: str):
    """把一段文字摊平成 (类型, 内容):显示公式记 'd',其余按空行成段记 't'。空片段丢掉。"""
    out = []
    for k, part in enumerate(MATH_DISPLAY.split(s)):
        pieces = [part] if k % 2 else BLANK.split(part)
        out += [("d" if k % 2 else "t", q) for q in pieces if q.strip()]
    return out

def _zh_units(text: str, start: int):
    """生成英文块后面的中文内容,同样摊平成 (类型, 内容, 单元起点, 单元终点)。
    单元 = 空行隔开的一段。遇到列表、表格、标题、代码、引用、HTML 块或下一个英文块就停。"""
    pos = start
    while True:
        sep = re.match(r"[ \t]*\n\s*\n", text[pos:])
        if not sep:
            return
        ustart = pos + sep.end()
        end_m = PARA_END.search(text, ustart)
        uend = end_m.start() if end_m else len(text)
        unit = text[ustart:uend]
        if unit[:1].isspace() or NOT_PARA.match(unit):
            return
        for item in _flatten(unit):
            yield (*item, ustart, uend)
        pos = uend

def align_display_math(text: str) -> str:
    """显示公式夹在段落中间时($$…$$ 前后紧挨着文字),中文段会被浏览器拆成「文字 / 公式 / 文字」三块,
    公式落到左栏英文块的下面;公式留在英文块里时,又会被半栏截断。这里把「含显示公式的英文块」和它
    后面的中文内容各摊成一条流(文字段 / 显示公式),逐项合并:文字对文字排成「英文 | 中文」一行,
    公式对公式排成居中的整行。两栏的公式逐条相同就共用一条;只有 \\text{…} 里的文字不同(译文)就
    上下排成一条「中英公式对照」(pair_bilingual)。公式后面那段文字开头的句读一并去掉(显示公式后不加标点)。
    公式对不上时退回:英文块保持原样,只把紧跟其后的中文段里的公式抽出来独占一行。"""
    norm = lambda s: re.sub(r"\s+", "", s)
    def after_formula(s, enabled):
        return LEAD_PUNCT.sub("", s.strip()) if enabled else s.strip()
    out, pos = [], 0
    for m in EN_BLOCK.finditer(text):
        if m.start() < pos:
            continue                      # 已被上一轮重写
        en = _flatten(m.group(1))
        zh, src = [], _zh_units(text, m.end())
        def more(unit=None):
            """再取一项;给了 unit 就一直取到该单元结束。返回取没取到东西(主循环靠它判断后面还有没有中文)。"""
            while True:
                try:
                    item = next(src)
                except StopIteration:
                    return False
                zh.append(item)
                if unit is None or item[2:] != unit:
                    return True

        def pull():
            """退回处理:只看紧跟英文块的第一个中文段,段中有公式就抽出来独占一行(公式在段首时排在对照段前面)。
            返回 (新文本, 单元终点);这一段没有公式就返回 None,什么都不改。"""
            if not zh and not more():
                return None
            more(zh[0][2:])
            first = [it for it in zh if it[2:] == zh[0][2:]]
            if not any(it[0] == "d" for it in first):
                return None
            pieces, prev_d = [], False
            for kind, q, _, _ in first:
                pieces.append(f"$${q.strip()}$$" if kind == "d" else after_formula(q, prev_d))
                prev_d = kind == "d"
            order = [pieces[0], m.group(0)] + pieces[1:] if first[0][0] == "d" else [m.group(0)] + pieces
            return "\n\n".join(order), first[-1][3]

        if not any(kind == "d" for kind, _ in en):
            # 英文块里没有显示公式:只在紧跟其后的中文段夹着公式时才需要处理
            done = pull()
            if done:
                out += [text[pos:m.start()], done[0]]
                pos = done[1]
            continue
        new, i, j, shared, abort, after_disp = [], 0, 0, 0, False, False
        while i < len(en):
            if j >= len(zh) and not more():
                break                    # 中文一侧到头了(标题 / 列表 / 下一个英文块)
            kind_e, e = en[i]
            kind_z, z, ustart, uend = zh[j]
            if kind_e == kind_z == "t":
                new += [f"::: en\n{after_formula(e, after_disp)}\n:::", after_formula(z, after_disp)]
            elif kind_e == kind_z == "d":
                a, b = norm(e), norm(z)
                if a == b:
                    new.append(f"$${z.strip()}$$")
                elif _strip_text(a) == _strip_text(b):
                    # 英文块里只放公式,后面紧跟只含公式的中文段 → pair_bilingual 把这一对排成上下对照
                    new.append(f"::: en\n$${e.strip()}$$\n:::\n\n$${z.strip()}$$")
                else:
                    abort = True
                    break
                shared, after_disp = shared + 1, True
            elif kind_e == "t":           # 中文已经到公式,英文还有文字:英文这一段单独成块
                new.append(f"::: en\n{after_formula(e, after_disp)}\n:::")
            else:                         # 英文到了公式,中文还有文字:中文这一段不成对,原位保留
                new.append(after_formula(z, after_disp))
            i, j = i + (kind_e == kind_z or kind_e == "t"), j + (kind_e == kind_z or kind_z == "t")
        if abort or not shared:
            done = pull()
            if done:
                out += [text[pos:m.start()], done[0]]
                pos = done[1]
            continue
        # 刚才那一单元里还没排到的部分(段中公式后面的文字)接在后面
        if j:
            more(zh[j - 1][2:])
            for kind, q, _, ue in zh[j:]:
                if ue != zh[j - 1][3]:
                    break
                new.append(f"$${q.strip()}$$" if kind == "d" else after_formula(q, after_disp))
                after_disp = kind == "d"
            end = zh[j - 1][3]
        else:
            end = m.end()
        if i < len(en):                   # 中文一侧到头了:英文块里剩下的部分整块接在后面
            new.append("::: en\n" + "".join(f"$${q}$$" if kind == "d" else q for kind, q in en[i:]).strip() + "\n:::")
        out += [text[pos:m.start()], "\n\n".join(new)]
        pos = end
    out.append(text[pos:])
    return "".join(out)

# 英文栏里的 Markdown 痕迹:**粗体**(两头不贴空白、中间没有星号)显示成粗体;\* \# \" 这类转义还原成字符本身。
# \n 不算转义——论文原文里常有「```python\n(code)\n```」这种写法,要照原样显示。
EN_BOLD = re.compile(r"\*\*(?=\S)([^*\n]{1,600}?)(?<=\S)\*\*")
EN_ESCAPE = re.compile(r"\\([*_#%&\"'])")

def preprocess_bilingual(text: str) -> str:
    """Turn '::: en ... :::' blocks into styled raw-HTML English-original blocks,
    and shield LaTeX math from markdown mangling with placeholder tokens."""
    text = align_display_math(text)
    def repl(m):
        # 英文栏按纯文本显示:先还原 Markdown 的转义反斜杠(作者名后的 \*、提示词里的 \#、JSON 里的 \"),再配对粗体,
        # 最后才转义、把换行换成 <br>——粗体只会在同一行内配对,不会把上一行落单的 ** 和下一行的配成一对
        raw = EN_ESCAPE.sub(r"\1", m.group(1).strip()).replace("\x01", "").replace("\x02", "")
        esc = html.escape(EN_BOLD.sub("\x01\\1\x02", raw)).replace("\n", "<br>")
        esc = esc.replace("\x01", "<strong>").replace("\x02", "</strong>")   # 抽取时按字体转写的 **粗体** 显示成粗体
        return f'<div class="en-orig"><span class="en-tag">EN</span><p>{esc}</p></div>'
    # 先保护公式,再转义英文栏:否则英文栏里的公式会被转义两次(公式里的 < 变成字面的 &lt;,KaTeX 解析失败)
    # 正文里的美元金额写成 \$109.0:这个 $ 不是公式定界符。否则它后面 200 字符内一出现公式,两个 $ 就会被配成
    # 一条「公式」,把中间的整段文字都排成公式(WebShop 图 1 说明里的「价格 $109.0」就出过这个问题)
    text = text.replace("\\$", "DOLLARPLACEHOLDERENDDOLLAR")
    math_store = []
    def stash(match, display):
        math_store.append((display, match.group(0)))
        return f"MATHPLACEHOLDER{len(math_store)-1}ENDMATH"
    text = MATH_DISPLAY.sub(lambda m: stash(m, True), text)
    text = MATH_INLINE.sub(lambda m: stash(m, False), text)
    text = EN_BLOCK.sub(repl, text)
    return text, math_store

def restore_math(html_out: str, math_store) -> str:
    for i, (display, raw) in enumerate(math_store):
        cls = "math-display" if display else "math-inline"
        tag = "div" if display else "span"
        esc = html.escape(raw)
        html_out = html_out.replace(f"MATHPLACEHOLDER{i}ENDMATH", f'<{tag} class="{cls}">{esc}</{tag}>')
    return html_out.replace("DOLLARPLACEHOLDERENDDOLLAR", "&#36;")

_VIDEO_CHAPTERS = None      # data/video_chapters.json(抓来的章节)与 video_chapters_zh.json(手写的中文标题),第一次用到时读入


def _video_chapters_data():
    """(抓来的章节, 手写的中文标题)"""
    global _VIDEO_CHAPTERS
    if _VIDEO_CHAPTERS is None:
        def load(name):
            p = ROOT / "data" / name
            return json.loads(p.read_text(encoding="utf-8")).get("videos", {}) if p.exists() else {}
        _VIDEO_CHAPTERS = load("video_chapters.json"), load("video_chapters_zh.json")
    return _VIDEO_CHAPTERS


def video_embeddable(yt):
    """上传者有没有开放嵌入播放。只有 sync_videos.py 明确记了 false 才算不能嵌入;没记录(或没查出来)时照常嵌入"""
    return ((_video_chapters_data()[0].get(yt) or {}).get("embed")) is not False


def video_chapters_html(yt):
    """录像下面的章节时间轴。章节取自视频简介(data/video_chapters.json,由 sync_videos.py 抓取),
    中文标题手写在 data/video_chapters_zh.json,按位置配对;条数对不上的录像只显示英文原标题。

    每一章都是带时间参数的 YouTube 链接:页面上内嵌的播放器可用时,site.js 拦下点击、让播放器跳到那一刻;
    播放器没加载出来(比如网络不通)时照常在新标签页打开,所以不依赖 JavaScript 也能用。"""
    en, zh = _video_chapters_data()
    chapters = (en.get(yt) or {}).get("chapters") or []
    if not chapters:
        return ""
    titles = zh.get(yt) or []
    has_zh = len(titles) == len(chapters)
    items = []
    for i, c in enumerate(chapters):
        t, h, m, s = c["t"], c["t"] // 3600, c["t"] % 3600 // 60, c["t"] % 60
        clock = f"{h}:{m:02d}:{s:02d}" if h else f"{m}:{s:02d}"                      # 写法与视频简介一致:1:18、1:01:05
        items.append(f'<li><a class="vc-item" href="https://youtu.be/{yt}?t={t}" data-t="{t}" target="_blank" rel="noopener" '
                     f'title="{html.escape(c["title"])}"><span class="vc-time">{clock}</span>'
                     f'<span class="vc-title">{html.escape(titles[i] if has_zh else c["title"])}</span></a></li>')
    note = f'{len(chapters)} 章 · 取自视频简介' + (",标题为本站翻译" if has_zh else "")
    if video_embeddable(yt):                         # 能嵌入:播放器报错时由 site.js 把这行显示出来
        tip = ('<p class="vc-note" hidden>内嵌的播放器播不了这个视频(上传者限制了嵌入,或 YouTube 要求登录)。'
               '点下面的章节,会在 YouTube 的新标签页打开并跳到对应时刻。</p>')
    else:                                            # 不开放嵌入:页面上没有播放器,直接说明
        tip = '<p class="vc-note">这个录像不能在页面内播放。点下面的章节,会在 YouTube 的新标签页打开并跳到对应时刻。</p>'
    # --rows:宽屏分两列、按列排(先排满左列再排右列),行数由条数算出;窄屏单列按行排,用不到它
    return (f'<section class="video-chapters" data-video="{yt}"><h2 class="lecture-h2">录像章节 '
            f'<span class="lecture-count">{note}</span></h2>{tip}'
            f'<ol class="vc-list" style="--rows:{(len(chapters) + 1) // 2}">{"".join(items)}</ol></section>')

# 本站绘制的示意图。图是单独的 SVG 文件,放在 diagrams/,由 make_diagrams.py 生成;讲义和实验说明里这样引用——
#   ::: diagram <文件名>
#   图注(行内 Markdown,可以带公式)
#   :::
# 构建时把 SVG 内嵌进页面,而不是用 <img> 引用:图里的颜色走站点的 CSS 变量,深色模式下照常可读。
DIAGRAM = re.compile(r"^:::[ \t]*diagram[ \t]+(\w+)[ \t]*\n(.*?)\n:::[ \t]*$", re.S | re.M)
DIAGRAMS = _data_dir("diagrams")

def extract_diagrams(text: str):
    """把 ::: diagram 块换成占位符(图里的内容不能被 Markdown 当正文处理)。→ (正文, [(SVG, 图注)])"""
    stash = []
    def repl(m):
        f = DIAGRAMS / f"{m.group(1)}.svg"
        if not f.exists():
            raise SystemExit(f"找不到示意图 {f}")
        svg = re.sub(r"^<\?xml[^>]*>\s*|<!DOCTYPE[^>]*>\s*", "", f.read_text(encoding="utf-8").strip())
        if not svg.startswith("<svg") or re.search(r"<script|<[a-zA-Z][^>]*\son[a-zA-Z]+\s*=", svg, flags=re.I):
            raise SystemExit(f"{f} 不是干净的 SVG(应以 <svg 开头,不能含脚本或事件属性)")
        stash.append((svg, m.group(2).strip()))
        return f"\n\nDIAGRAMPLACEHOLDER{len(stash) - 1}ENDDIAGRAM\n\n"
    return DIAGRAM.sub(repl, text), stash

def restore_diagrams(html_out: str, stash) -> str:
    for i, (svg, cap) in enumerate(stash):
        for x in re.findall(r'id="([^"]+)"', svg):           # 一页里内嵌多张图时,id 不能撞
            svg = (svg.replace(f'id="{x}"', f'id="dg{i}-{x}"').replace(f"url(#{x})", f"url(#dg{i}-{x})")
                       .replace(f'href="#{x}"', f'href="#dg{i}-{x}"'))
        cap_p, cap_math = preprocess_bilingual(cap)
        cap_html = re.sub(r"^<p>(.*)</p>$", r"\1", restore_math(render_markdown(cap_p)[0], cap_math).strip(), flags=re.S)
        fig = (f'<figure class="diagram"><div class="diagram-frame">{svg}</div>'
               f'<figcaption><span class="dg-badge">本站绘制</span>{cap_html}<span class="dg-hint">(点图可放大)</span></figcaption></figure>')
        html_out = html_out.replace(f"<p>DIAGRAMPLACEHOLDER{i}ENDDIAGRAM</p>", fig).replace(f"DIAGRAMPLACEHOLDER{i}ENDDIAGRAM", fig)
    return html_out

# 每个英文块只与紧随其后的一个块(段落 / 列表 / 表格)配对。(?:(?!<div class="en-orig">).) 限制英文块的匹配
# 不能越过下一个英文块:此前当英文块后面跟的是列表而非 <p> 时,正则会回溯,把下一个英文块也吞进同一对照段,
# 造成左栏出现两段英文、右栏配错(Kapoor 一文暴露,旧页面同样可能受影响)。
PAIR_RE = re.compile(
    r'(<div class="en-orig"><span class="en-tag">EN</span><p>(?:(?!<div class="en-orig">).)*</p></div>)\s*'
    r'(<p>.*?</p>|<ol[^>]*>.*?</ol>|<ul>.*?</ul>|<table>.*?</table>)', re.S)

ONLY_DISPLAY = re.compile(r'<p>(<div class="math-display">.*?</div>)</p>', re.S)
EN_ONLY_DISPLAY = re.compile(r'(<div class="en-orig"><span class="en-tag">EN</span>)<p>(<div class="math-display">.*?</div>)</p></div>', re.S)

def pair_bilingual(html_out: str):
    """Wrap each EN block + its Chinese paragraph into a side-by-side pair container."""
    def wrap(m):
        en, zh = m.group(1), m.group(2)
        # 只有一条显示公式的中文段:去掉外层 <p>(浏览器会把它拆开,公式掉到左栏)。英文块里也只有公式时
        # (align_display_math 的 row),两栏的公式只差译文,上下排成「中英公式对照」;否则公式独占整行,
        # 不并排——半栏放不下长公式。
        only = ONLY_DISPLAY.fullmatch(zh)
        if not only:
            return f'<div class="pair">{en}{zh}</div>'
        en_only = EN_ONLY_DISPLAY.fullmatch(en)
        if en_only:
            return (f'<div class="math-dual">{only.group(1)}<div class="math-dual-en">'
                    f'<span class="en-tag">EN</span>{en_only.group(2)}</div></div>')
        return f'{en}\n{only.group(1)}'
    return PAIR_RE.sub(wrap, html_out)

def check_math():
    """发布前把关:全站公式逐条用 KaTeX 试渲染(node katex_check.mjs <site>)。有解析失败的公式就列出来——
    多半是 LaTeX 写错或 `$` 没有成对;没有 Node 时跳过。"""
    node = shutil.which("node")
    if not node or not (ROOT / "katex_check.mjs").exists() or not (SITE / "assets" / "katex" / "katex.min.js").exists():
        return print("NOTE: 未找到 node / katex_check.mjs / assets/katex,公式检查已跳过")
    r = subprocess.run([node, str(ROOT / "katex_check.mjs"), str(SITE)], capture_output=True, text=True)
    out = ((r.stdout or "") + (r.stderr or "")).strip().splitlines()
    print("\n".join(out[-40:]) if out else "公式检查: 无输出")
    if r.returncode:
        print("NOTE: 有公式无法解析(见上),请修正后再发布")

def check_links():
    """发布前把关:产物里的外链如果夹着空格、星号或中文(多半是「[20](https://…,500 实例)」这类紧贴括号的
    引文编号被当成了链接),点开就是坏链接。只看链接本身的形状,不联网。"""
    bad = []
    for f in sorted(SITE.rglob("*.html")):
        if "source" in f.relative_to(SITE).parts:
            continue
        for url in re.findall(r'href="(https?://[^"]*)"', f.read_text(encoding="utf-8", errors="ignore")):
            if re.search(r"[\s*\u4e00-\u9fff]|^\S*\)$", url):
                bad.append((str(f.relative_to(SITE)), url[:70]))
    for name, url in bad[:12]:
        print("  畸形外链:", name, "→", url)
    print(f"链接检查: 畸形外链 {len(bad)} 处")
    return len(bad)

def check_fences():
    """发布前把关:讲义正文(代码块之外)里不该出现三连反引号——Markdown 会把它当成代码围栏或错配的行内代码,
    渲染出来就是一串串错的 <code>。要提到「```python」这种格式本身,用单反引号包起来写。"""
    bad = []
    for f in sorted((ROOT / "content" / "lectures").glob("*.md")):
        for n, line in enumerate(f.read_text(encoding="utf-8").split("\n"), 1):
            if "```" in line and not line.lstrip().startswith("```"):
                i = line.index("```")
                bad.append((f.name, n, line[max(0, i - 20):i + 30]))
    for name, n, ctx in bad[:12]:
        print("  正文里的三连反引号:", name, n, "→", ctx)
    print(f"围栏检查: 正文里的三连反引号 {len(bad)} 处")
    return len(bad)

def build_search_index():
    """全文搜索索引(Pagefind)→ site/pagefind/。只索引带 data-pagefind-body 的正文区。
    需要 Node 与 pagefind 包(在源码目录下 npm ci);缺一样就跳过,线上沿用已提交的旧索引。"""
    out = SITE / "pagefind"
    node = shutil.which("node")
    if not node or not (ROOT / "node_modules" / "pagefind").exists():
        print(f"NOTE: 未找到 node 或 {ROOT.name}/node_modules/pagefind(在该目录执行 npm ci),全文搜索索引未重建")
        return
    shutil.rmtree(out, ignore_errors=True)
    r = subprocess.run([node, str(ROOT / "pagefind_index.mjs"), str(SITE)], capture_output=True, text=True)
    print((r.stdout.strip() or r.stderr.strip()).splitlines()[-1] if (r.stdout or r.stderr) else "pagefind: 无输出")
    if r.returncode:
        print(f"NOTE: pagefind 退出码 {r.returncode},全文搜索索引未重建")


def render_markdown(body: str):
    md = md_lib.Markdown(extensions=["tables", "fenced_code", "sane_lists", "toc"],
                         extension_configs={"toc": {"toc_depth": "2-3"}})
    html_out = md.convert(body)
    return html_out, md.toc_tokens

def flatten_toc(tokens):
    out = []
    for t in tokens:
        out.append((t["level"], t["name"], t["id"]))
        out.extend(flatten_toc(t.get("children", [])))
    return out

def toc_html(tokens):
    def render(items):
        h = "<ul>"
        for t in items:
            kids = t.get("children", [])
            cls = ' class="has-sub"' if kids else ""
            # toc 扩展给的 name 已经是转义过的 HTML 文本(标题里的 & 是 &amp;),不能再转一次
            h += f'<li{cls}><a href="#{t["id"]}">{t["name"]}</a>'
            if kids:
                h += render(kids)
            h += "</li>"
        return h + "</ul>"
    return render(tokens) if tokens else ""

def page(title: str, body: str, extra_head: str = "", prefix: str = "../") -> str:
    """HTML 骨架。prefix 是到仓库根的相对路径:阅读页 / 讲次页在一层目录下用默认的 "../",
    实验页在两层目录下传 "../../",首页与材料总目录传 """
    return f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{html.escape(title)}</title>
<script>(function(){{try{{var t=localStorage.getItem("cs329z-theme")||(window.matchMedia&&matchMedia("(prefers-color-scheme: dark)").matches?"dark":"light");document.documentElement.setAttribute("data-theme",t);}}catch(e){{}}}})();</script>
<link rel="stylesheet" href="{prefix}assets/style.css?v={ASSET_VER}">
{extra_head}
</head>
<body>
{body}
</body>
</html>"""

CATEGORIES = [
    ("导论与背景", ["week01_introduction"], "课程定位、复合 AI 系统、自主智能体全景与智能体评测"),
    ("LLM 与上下文工程", ["week02a_llms_for_builders"], "Transformer 架构、线性注意力与上下文工程"),
    ("检索增强生成", ["week02b_rag"], "RAG 范式、稠密段落检索与 ColBERT"),
    ("工具与框架", ["week03a_tool_use_mcp", "week03b_frameworks"], "工具调用、MCP 规范、DSPy 与 LangGraph"),
    ("智能体模式与记忆", ["week04a_agent_patterns", "week04b_memory"], "ReAct、Reflexion、CodeAct 与认知架构、记忆"),
    ("多智能体系统", ["week05a_multi_agent"], "多智能体框架、失败分析与协作缩放"),
    ("优化", ["week05b_optimization"], "提示优化、指令优化与强化学习"),
    ("数据工程", ["week06b_data", "week07a_data_selection"], "数据标注合成与数据选择"),
    ("评测", ["week07b_evaluation", "week08a_llm_as_judge", "week10_terminal_bench", "week16_swebench"], "基准设计原则、LLM-as-Judge 与终端/软件工程任务基准"),
    ("安全与护栏", ["week08b_safety"], "隐私、提示注入与攻防搜索"),
    ("编程智能体", ["week09b_coding_agents"], "SWE-agent、OpenHands 与智能体工程实践"),
    ("前沿与开放问题", ["week11a_proactive_agents", "week11b_open_problems"], "个人智能体与开放问题"),
]

def github_stars():
    """GitHub 星标数。取不到(限流、国内直连不通)时退回上次成功缓存的 data/github_stars.json,再不行就不显示。"""
    cache = ROOT / "data" / "github_stars.json"
    try:
        import urllib.request
        with urllib.request.urlopen("https://api.github.com/repos/athlonk8/cs329z", timeout=6) as r:
            n = json.load(r).get("stargazers_count")
        if n is not None:
            cache.write_text(json.dumps({"stars": n, "fetched": datetime.date.today().isoformat()}), encoding="utf-8")
            return n
    except Exception:
        pass
    try:
        return json.loads(cache.read_text(encoding="utf-8")).get("stars")
    except Exception:
        return None

def topbar(prefix: str = "../") -> str:
    return f"""<header class="topbar">
  <div class="topbar-inner">
    <a class="brand" href="{prefix}index.html"><span class="brand-mark">CS</span>329Z<span class="brand-sub">中文学习站</span></a>
    <nav class="topnav">
      <a href="{prefix}materials.html">材料总目录</a>
      <a href="{prefix}index.html#syllabus">阅读清单</a>
      <a href="{prefix}index.html#lectures">课程讲次</a>
      <a href="{prefix}index.html#dates">重要日期</a>
      <a href="{prefix}index.html#about">关于本站</a>
    </nav>
    <div class="searchbox"><input id="search-input" type="search" placeholder="搜索材料、主题或全文…" autocomplete="off"><div id="search-results" class="search-results" hidden></div></div>
    <button class="theme-toggle" id="theme-toggle" type="button" aria-label="切换深色 / 浅色模式">🌙</button>
  </div>
</header>"""

def main():
    manifest = json.loads((ROOT / "extracted" / "manifest.json").read_text(encoding="utf-8"))
    by_slug = {m["slug"]: m for m in manifest}

    # ---- load content ----
    entries = []
    missing, broken = [], []
    for m in manifest:
        bm = CONTENT / "bilingual" / f"{m['slug']}.md"
        cm = CONTENT / f"{m['slug']}.md"
        is_bilingual = bm.exists()
        src = bm if is_bilingual else cm
        if not src.exists():
            missing.append(m["slug"])
            continue
        meta, body = parse_front_matter(src.read_text(encoding="utf-8"))
        for field in ("title", "title_zh", "authors", "venue", "kind", "summary"):
            if not meta.get(field):
                broken.append((m["slug"], field))
        if len(body) < 800:
            broken.append((m["slug"], f"body_too_short:{len(body)}"))
        body, math_store = preprocess_bilingual(body)
        body_html, toc_tokens = render_markdown(body)
        body_html = restore_math(body_html, math_store)
        body_html = pair_bilingual(body_html)
        # 官网清单里有的,讲次按官网当前课表;已下架的沿用开课前清单里的讲次
        off = OFFICIAL_BY_SLUG.get(m["slug"])
        week = DATE_TO_WEEK.get(off["date"], m["week"]) if off else m["week"]
        week_no, date, topic = WEEK_META[week]
        entries.append({
            **m, "week": week, "meta": meta, "body_html": body_html, "bilingual": is_bilingual,
            "toc": toc_html(toc_tokens), "week_no": week_no, "date": date, "topic": topic,
            # 没有快照时不判断在册/下架(一律按在册),免得把整份清单误标成已下架
            "official": "current" if off else "retired",
            "order": off["n"] if off else 10_000,        # 官网清单里的位次;已下架的排最后
            "tier": off["tier"] if off else None,        # 官网分档:readings / additional
        })
    if missing or broken:
        print("MISSING:", missing)
        print("BROKEN:", broken)

    # ---- extras: 背景阅读等特设页面 ----
    extras_dir = CONTENT / "extras"
    if extras_dir.exists():
        for cm in sorted(extras_dir.glob("*.md")):
            meta, body = parse_front_matter(cm.read_text(encoding="utf-8"))
            for field in ("title", "title_zh", "authors", "venue", "kind", "summary"):
                if not meta.get(field):
                    broken.append((cm.stem, field))
            body_html, toc_tokens = render_markdown(body)
            entries.append({
                "week": "extras", "week_label": "背景阅读", "week_topic": "课程背景",
                "file": "", "slug": cm.stem, "kind": meta.get("kind", "blog"),
                "meta": meta, "body_html": body_html, "toc": toc_html(toc_tokens),
                "week_no": "背景阅读", "date": "✦", "topic": "为什么值得学这门课",
                "official": "extra", "order": 10_000,
            })

    # 官网清单里还没有本站页面的条目:只列原文链接。标题/简介取自 new_readings.json(按 url 匹配),
    # 没有元数据的也不漏,先用官网上的条目文字占位。译完一篇、页面建好后,它会自动变成普通条目。
    have = {e["slug"] for e in entries}
    new_meta_path = ROOT / "new_readings.json"
    new_meta = json.loads(new_meta_path.read_text(encoding="utf-8")) if new_meta_path.exists() else []
    strip = lambda u: re.sub(r"^https?://(www\.)?", "", u).rstrip("/")
    meta_by_url = {strip(it["url"]): it for it in new_meta}
    link_only = []
    for oe in OFFICIAL["entries"]:
        if oe.get("slug") in have:
            continue
        it = meta_by_url.get(strip(oe["url"])) or {}
        link_only.append({
            **it, "slug": it.get("slug", f"new-{oe['n']}"), "kind": it.get("kind") or "blog",
            "url": oe["url"], "week": DATE_TO_WEEK.get(oe["date"]), "n": oe["n"], "tier": oe["tier"],
            "title": it.get("title") or oe["text"], "title_zh": it.get("title_zh") or oe["text"],
            "summary": it.get("summary") or "官网新增的阅读材料,本站尚未收录。",
        })

    order = {w: i for i, w in enumerate(WEEK_ORDER)}
    entries.sort(key=lambda e: (order.get(e["week"], 99), e["order"], e["file"]))

    # ---- fresh output (preserve repo meta + project docs + source mirror) ----
    PRESERVE = {".git", "README.md", ".github", "CNAME", "LICENSE", ".nojekyll",
                "CONTRIBUTING.md", "docs", "source", "hw", ".gitignore",
                "requirements.txt"}
    if SITE.exists():
        for child in SITE.iterdir():
            if child.name in PRESERVE:
                continue
            if child.is_dir():
                shutil.rmtree(child)
            else:
                child.unlink()
    else:
        SITE.mkdir(parents=True)
    (SITE / "reading").mkdir(parents=True)
    (SITE / "assets").mkdir(parents=True)
    shutil.copy(ROOT / "assets" / "style.css", SITE / "assets" / "style.css")
    shutil.copy(ROOT / "assets" / "site.js", SITE / "assets" / "site.js")
    if (SITE / "assets" / "katex").exists():
        shutil.rmtree(SITE / "assets" / "katex")
    shutil.copytree(ROOT / "assets" / "katex", SITE / "assets" / "katex")
    shutil.copytree(SRC_MATERIALS, SITE / "originals",
                    ignore=shutil.ignore_patterns("README.md", ".DS_Store"))
    lectures = [l for l in LECTURES if l["mirrored"]]      # 官网已挂出且本站已镜像的讲义
    if lectures:
        (SITE / "slides").mkdir(exist_ok=True)
        for l in lectures:
            shutil.copy2(SLIDES / l["file"], SITE / "slides" / l["file"])
            if l.get("code_zip"):
                shutil.copy2(SLIDES / l["code_zip"], SITE / "slides" / l["code_zip"])
    hw_dir = HW_DIR
    if hw_dir.exists():
        (SITE / "hw").mkdir(exist_ok=True)
        for f in hw_dir.iterdir():
            if f.is_file():
                shutil.copy2(f, SITE / "hw" / f.name)
    if (FIGURES).exists():
        for d in (FIGURES).iterdir():
            if d.is_dir() and any(d.iterdir()):
                shutil.copytree(d, SITE / "figures" / d.name, dirs_exist_ok=True)

    # ---- reading pages ----
    stars = github_stars()
    star_text = f'(<b>{stars}</b> stars)' if stars else ''
    banner_stars = f' · {stars}' if stars else ''
    search_index = []
    for i, e in enumerate(entries):
        prev_e = entries[i - 1] if i > 0 else None
        next_e = entries[i + 1] if i < len(entries) - 1 else None
        kind_label = "全译对照" if e.get("bilingual") else ("全文中译" if e["meta"].get("kind") == "blog" else "论文精读")
        orig_rel = f"../originals/{e['file']}" if e["file"] else ""
        orig_html = html.escape(orig_rel) if orig_rel else ""
        official = e.get("official", "current")
        badge = (f'<span class="badge badge-retired">官网已下架</span>' if official == "retired"
                 else f'<span class="badge badge-official">官网清单</span>')
        retired_note = ('<div class="retired-note">⚠️ 本文<b>不在课程官网当前的阅读清单中</b>。它属于开课前(2026-09-14)的清单,官网后来调整时移除了;译文保留在本站供参考,是否仍值得读请自行判断。'
                        '<a href="https://cs329z.stanford.edu/" target="_blank" rel="noopener">查看官网当前清单 ↗</a></div>' if official == "retired" else "")
        kbadge = f'<span class="badge badge-kind">{kind_label}</span>'
        nav = '<nav class="pager">'
        nav += (f'<a class="pager-prev" href="{prev_e["slug"]}.html"><span>上一篇</span>{html.escape(prev_e["meta"]["title_zh"])}</a>'
                if prev_e else "<span></span>")
        nav += (f'<a class="pager-next" href="{next_e["slug"]}.html"><span>下一篇</span>{html.escape(next_e["meta"]["title_zh"])}</a>'
                if next_e else "<span></span>")
        nav += "</nav>"
        meta_line = " · ".join(x for x in [e["meta"].get("authors"), e["meta"].get("venue")] if x)
        orig_anchor = (f'<a class="orig-link" href="{orig_html}" target="_blank" rel="noopener">查看原文({e["kind"].upper()}) ↗</a>' if orig_html else "")
        star_line = f'觉得有帮助?欢迎在 GitHub 给本项目一个 ⭐ <a href="https://github.com/athlonk8/cs329z" target="_blank" rel="noopener">athlonk8/cs329z</a>{star_text}'
        fig_dir = FIGURES / e["slug"]
        figs = sorted(f for f in fig_dir.iterdir()
                      if f.suffix.lower() in (".png", ".jpg", ".jpeg", ".gif", ".webp", ".svg")
                      ) if fig_dir.exists() else []
        cap_map = {}
        if figs and (fig_dir / "captions.json").exists():
            try:
                cap_map = json.loads((fig_dir / "captions.json").read_text(encoding="utf-8"))
            except Exception:
                cap_map = {}
        if figs:
            parts = []
            for n, f in enumerate(figs, 1):
                cap = cap_map.get(f.name) or f"原文图 {n} / {len(figs)}"
                cap = cap.replace("$|$", "|")              # arXiv 图注把标题里的竖线排成了行内公式
                if len(cap) > 120:
                    cap = cap[:117] + "…"
                parts.append(f'<figure><img loading="lazy" src="../figures/{e["slug"]}/{f.name}" alt="原文插图 {n}"><figcaption>{html.escape(cap)}</figcaption></figure>')
            fig_items = "".join(parts)
            gallery = (f'<details class="fig-gallery"><summary>🖼 原文图表({len(figs)} 张)—— 提取自原始文献,点击展开</summary>'
                       f'<div class="fig-grid">{fig_items}</div>'
                       f'<p class="fig-note">以上图片提取自原始 PDF/网页或 arXiv 官方 HTML 版(含矢量图与原始图注),已镜像至本站;与正文的对应关系请以原文为准。</p></details>')
        else:
            gallery = ""
        body = f"""{topbar()}
<div class="read-layout">
  <aside class="read-toc"><div class="read-toc-title">本页目录</div>{e['toc']}</aside>
  <main class="read-main">
      <link rel="stylesheet" href="../assets/katex/katex.min.css">
      <script defer src="../assets/katex/katex.min.js" onload="renderMarkedMath()"></script>
    <div class="crumb"><a href="../index.html">首页</a> / <a href="../index.html#week-{e['week']}">{e['week_no']} · {html.escape(e['topic'])}</a></div>
    <article class="read-article" data-pagefind-body>
      <h1 class="read-title">{html.escape(e['meta']['title_zh'])}</h1>
      <p class="read-title-en">{html.escape(e['meta']['title'])}</p>
      <p class="read-meta">{html.escape(meta_line)}</p>
      {retired_note}
      <p class="read-badges">{badge}{kbadge}<button class="lang-toggle" id="lang-toggle" type="button">仅看中文</button>{orig_anchor}</p>
      <div class="markdown-body">
{e['body_html']}
      </div>
{gallery}
    </article>
    {nav}
    <div class="read-star">📖 {star_line}</div>
  </main>
</div>
<script src="../assets/site.js?v={ASSET_VER}"></script>"""
        (SITE / "reading" / f"{e['slug']}.html").write_text(
            page(f"{e['meta']['title_zh']} · CS 329Z 中文学习站", body),
            encoding="utf-8")
        search_index.append({
            "slug": e["slug"], "title_zh": e["meta"]["title_zh"], "title": e["meta"]["title"],
            "summary": e["meta"].get("summary", ""), "tags": e["meta"].get("tags", ""),
            "week": f'{e["week_no"]}·{e["topic"]}', "official": official, "kind": kind_label,
        })

    # 官网新增、尚无译文的条目也进搜索索引(点击跳原文)
    for it in link_only:
        w = WEEK_META.get(it.get("week"))
        search_index.append({
            "slug": it["slug"], "url": it["url"], "title_zh": it["title_zh"], "title": it["title"],
            "summary": it.get("summary", ""), "tags": "", "week": f"{w[0]}·{w[2]}" if w else "",
            "official": "new", "kind": "官网新增",
        })
    # ---- 讲次(官网课表,每讲一页 lectures/<key>.html):信息先算好,供搜索索引与页面共用 ----
    intro_path = ROOT / "data" / "lecture_intro_zh.json"      # 官网英文简介的中文译文
    intro_zh = json.loads(intro_path.read_text(encoding="utf-8")) if intro_path.exists() else {}

    def lec_key(l):
        return l["slides"][:-4] if l["slides"] else "guest-" + l["date"].replace("/", "-")

    lectures_info = []
    for l in UP["lectures"]:
        if l["holiday"]:
            continue
        key, title_zh = lec_key(l), _zh_title(l)
        short = title_zh if len(title_zh) <= 14 else re.split(r"[::(]", title_zh)[0]
        lectures_info.append({
            "l": l, "key": key, "href": f"lectures/{key}.html", "title_zh": title_zh, "title": l["title"],
            "desc_zh": intro_zh.get(key, ""), "desc_en": l["description"] or "",
            "theme_zh": THEME_ZH.get(l["theme"] or "", l["theme"] or ""),
            "label": f"L{l['no']}" if l["no"] else f"{l['date']} {short}",
            "topics": [k for k, tl in TOPIC_LECTURE.items() if tl is l],   # 首页主题目录里对应的小节
            "has_notes": (CONTENT / "lectures" / f"{key}.md").exists(),     # 本站整理的中文讲义
            "has_lab": (ROOT / "labs" / key / "README.md").exists(),        # 配套代码实验
        })
    lec_href = {info["key"]: info["href"] for info in lectures_info}
    lec_extra = {info["key"]: (info["has_notes"], info["has_lab"]) for info in lectures_info}
    lec_counts = {info["key"]: (sum(1 for r in info["l"]["readings"] if r["tier"] == "readings"),
                                sum(1 for r in info["l"]["readings"] if r["tier"] == "additional"))
                  for info in lectures_info}
    for info in lectures_info:
        search_index.append({
            "slug": info["key"], "url": info["href"], "title_zh": info["title_zh"], "title": info["title"],
            "summary": info["desc_zh"][:90], "tags": info["theme_zh"], "week": info["label"],
            "official": "lecture", "kind": "讲次",
        })
    (SITE / "assets" / "search.json").write_text(json.dumps(search_index, ensure_ascii=False), encoding="utf-8")

    # ---- index page(按主题大类归类) ----
    grouped = {}
    for e in entries:
        grouped.setdefault(e["week"], []).append(e)

    # 每讲内部按官网顺序排列(Readings 在前、Additional readings 在后);官网已不再列出的排在末尾
    def _sort_key(e):
        return (e["order"], e["file"])
    for w in grouped:
        grouped[w].sort(key=_sort_key)
    new_by_week = {}
    for it in link_only:
        new_by_week.setdefault(it["week"], []).append(it)

    # 一讲之内的条目:已有页面的与只列链接的合在一起,按官网位次排列
    def _merged(w):
        ws = grouped.get(w, [])
        return sorted([(e["order"], e["file"], e, None) for e in ws]
                      + [(it["n"], "", None, it) for it in new_by_week.get(w, [])],
                      key=lambda t: (t[0], t[1]))

    # 官网新增条目的原件若已镜像到 originals/,附一个本站链接
    def _mirror(it, up=""):
        f = it.get("file")
        if f and (SITE / "originals" / f).exists():
            return f' · <a href="{up}originals/{html.escape(f)}" target="_blank" rel="noopener">本站镜像 ↗</a>'
        return ""

    def tier_badge(t):
        # 官网 Additional readings 档的条目标出来;这是官网的分档,不是本站的重要度评价
        return f'<span class="badge badge-tier">{TIER_LABEL[t]}</span>' if t in TIER_LABEL else ""

    def status_badge(e):
        if e.get("official") == "retired":
            return '<span class="badge badge-retired">官网已下架</span>'
        if e.get("official") == "extra":
            return ""
        return '<span class="badge badge-official">官网清单</span>'

    def topic_section(w, ws):
        week_no, date, topic = WEEK_META.get(w, ("背景阅读", "✦", "为什么值得学这门课"))
        rows = []
        for _, _, e, it in _merged(w):
            if it is not None:
                # 官网新增、本站尚无译文的材料:只给原文链接和一句简介
                note = (f'<span class="badge badge-new">官网新增</span>'
                        f'<span class="badge badge-kind">{NEW_KIND.get(it.get("kind"), "全文中译进行中")}</span>')
                rows.append(f"""        <li class="mat-row mat-new">
          <a class="mat-link" href="{html.escape(it['url'])}" target="_blank" rel="noopener">
            {note}{tier_badge(it.get("tier"))}
            <span class="mat-title">{html.escape(it['title_zh'])}</span>
          </a>
          <div class="mat-sub">{html.escape(it['title'])} · 原文 ↗{_mirror(it)}</div>
          <div class="mat-summary">{html.escape(it['summary'])}</div>
        </li>""")
                continue
            kind_label = "全译对照" if e.get("bilingual") else ("全文中译" if e["meta"].get("kind") == "blog" else "论文精读")
            rows.append(f"""        <li class="mat-row{' retired' if e.get('official') == 'retired' else ''}">
          <a class="mat-link" href="reading/{e['slug']}.html">
            {status_badge(e)}{tier_badge(e.get("tier"))}
            <span class="badge badge-kind">{kind_label}</span>
            <span class="mat-title">{html.escape(e['meta']['title_zh'])}</span>
          </a>
          <div class="mat-sub">{html.escape(e['meta']['title'])}</div>
          <div class="mat-summary">{html.escape(e['meta'].get('summary', ''))}</div>
        </li>""")
        total = len(ws) + len(new_by_week.get(w, []))
        return f"""    <section class="topic" id="week-{w}">
      <div class="topic-head">
        <div class="topic-date">{date}</div>
        <h2>{html.escape(topic)} <span class="topic-week">{week_no}</span></h2>
        <div class="topic-count">{total} 篇材料</div>
      </div>
      <ul class="mat-list">
{chr(10).join(rows)}
      </ul>
    </section>"""

    weeks_html, chips = [], []
    for ci, (cat_name, cat_weeks, cat_desc) in enumerate(CATEGORIES, 1):
        ws_all = [e for w in cat_weeks for e in grouped.get(w, [])]
        n_new = sum(len(new_by_week.get(w, [])) for w in cat_weeks)
        if not ws_all and not n_new:
            continue
        chips.append(f'<a href="#cat-{ci}">{cat_name}</a>')
        inner = chr(10).join(topic_section(w, grouped.get(w, [])) for w in cat_weeks
                             if grouped.get(w) or new_by_week.get(w))
        weeks_html.append(f"""  <section class="cat-section" id="cat-{ci}">
    <div class="cat-head">
      <div class="cat-no">{ci:02d}</div>
      <div><h2 class="cat-title">{cat_name}</h2><p class="cat-desc">{cat_desc} · 共 {len(ws_all) + n_new} 篇</p></div>
    </div>
{inner}
  </section>""")
    if grouped.get("extras"):
        weeks_html.append(topic_section("extras", grouped["extras"]))
    chips_html = chr(10).join(f'      {c}' for c in chips)

    # 统计口径:entries 含 1 篇"背景阅读"特设页,不属于课程材料,统计时排除
    course = [e for e in entries if e.get("official") in ("current", "retired")]
    n_retired = sum(1 for e in course if e.get("official") == "retired")
    n_current = len(course) - n_retired
    n_new = len(link_only)
    n_new_paper = sum(1 for it in link_only if it.get("kind") == "paper")
    n_new_site = sum(1 for it in link_only if it.get("kind") == "site")
    n_new_blog = n_new - n_new_paper - n_new_site
    new_breakdown = (f"{n_new_paper} 篇论文 + {n_new_blog} 篇博客/文档"
                     + (f" + {n_new_site} 个项目网站(只列链接)" if n_new_site else ""))
    n_official = n_current + n_new                       # 官网当前清单条目数
    site_note = f",{n_new_site} 个项目网站只列链接" if n_new_site else ""
    n_translating = n_new_paper + n_new_blog                 # 翻译进行中的条目数(项目网站不需要翻译)
    n_translatable = n_official - n_new_site                # 可翻译材料数
    done_rate = n_current / n_translatable * 100 if n_translatable else 0
    n_blogs = sum(1 for e in course if e["meta"].get("kind") == "blog")
    n_papers = len(course) - n_blogs
    n_bi = sum(1 for e in course if e.get("bilingual"))
    cur = [e for e in course if e.get("official") == "current"]
    n_cur_paper = sum(1 for e in cur if e.get("bilingual"))    # 在册且有中文版的论文 / 博客
    n_cur_blog = len(cur) - n_cur_paper
    def _date_row(date, item, when, url):
        link = f' <a href="{url}" target="_blank" rel="noopener">↗</a>' if url else ""
        return f'        <tr><td class="d-week">{date}</td><td>{html.escape(item)}{link}</td><td class="d-date">{when}</td></tr>'
    dates_rows = "\n".join(_date_row(*r) for r in IMPORTANT_DATES)
    # 讲义表按上课日期排序;同一天既有谈话类活动又有正课时,正课排后(官网顺序)
    def _date_key(item):
        mth, day = item["date"].split("/")
        return (int(mth), int(day), 1 if item.get("file") else 0)

    table_rows = sorted(LECTURES + VIDEO_ONLY, key=_date_key)

    def _lecture_row(l):
        def speakers():
            return f'<div class="mt-sub">嘉宾:{html.escape("、".join(l["speakers"]))}</div>' if l.get("speakers") else ""
        key = l["file"][:-4] if l.get("file") else "guest-" + l["date"].replace("/", "-")
        href, (n_read, n_add) = lec_href[key], lec_counts[key]
        extra = (" · 📝 中文讲义" if lec_extra[key][0] else "") + (" · 🧪 实验" if lec_extra[key][1] else "")
        page_line = (f'<div class="mt-sub"><a href="{href}">' + (f"读本 {n_read} 篇" + (f" · 补充 {n_add} 篇" if n_add else "") + " · " if n_read + n_add else "")
                     + f"讲次页面 →{extra}</a></div>")
        title_cell = (f'<td><a class="lecture-link" href="{href}">{html.escape(l["title_zh"])}</a>{speakers()}'
                      f'<div class="mt-sub">{html.escape(l["title"])}</div>{page_line}</td>')
        if not l.get("file"):
            kind = "座谈" if "Fireside" in l["title"] else "嘉宾讲座"
            return f"""        <tr>
            <td class="d-week">📺 {kind}</td>
            {title_cell}
            <td class="d-date">{l['date']}</td>
            <td><span class="mt-sub">本场无讲义,仅录像</span></td>
            <td class="lecture-links"><a class="video-link" href="{l['video']}" target="_blank" rel="noopener">▶ 观看视频 ↗</a><div class="mt-sub">YouTube</div></td>
          </tr>"""
        if l["mirrored"]:
            code_links = f' · <a href="slides/{l["code_zip"]}" target="_blank" rel="noopener">官方跟练代码 zip 镜像</a>' if l.get("code_zip") else ""
            code_links += f' · <a href="{l["code_repo"]}" target="_blank" rel="noopener">官方代码仓库</a>' if l.get("code_repo") else ""
            slide_cell = (f'<a class="slide-dl" href="slides/{l["file"]}" target="_blank" rel="noopener">在线阅读 / 下载 PDF ↗</a>'
                          f'<div class="mt-sub"><a href="{l["url"]}" target="_blank" rel="noopener">官网原始链接</a>{code_links}</div>')
        else:
            slide_cell = (f'<a class="slide-dl" href="{l["url"]}" target="_blank" rel="noopener">官网 PDF ↗</a>'
                          '<div class="mt-sub">本站尚未镜像</div>')
        video_cell = ('<a class="video-link" href="' + l["video"] + '" target="_blank" rel="noopener">▶ 观看视频 ↗</a><div class="mt-sub">YouTube</div>'
                      if l.get("video") else '<span class="mt-sub">待放出</span>')
        guest_tag = '<div class="mt-sub">嘉宾讲座</div>' if l.get("guest") else ""
        return f"""        <tr>
            <td class="d-week">Lecture {l['no']}{guest_tag}</td>
            {title_cell}
            <td class="d-date">{l['date']}</td>
            <td class="lecture-links">{slide_cell}</td>
            <td class="lecture-links">{video_cell}</td>
          </tr>"""

    lectures_rows = "\n".join(_lecture_row(l) for l in table_rows)
    homework_rows = "\n".join(
        f"""        <tr>
          <td class="d-week">{h['no']}</td>
          <td>{html.escape(h['title_zh'])}<div class="mt-sub">{html.escape(h['title'])}</div></td>
          <td class="d-date">{h['released']}</td>
          <td class="d-date">{h['due']}</td>
          <td class="lecture-links">{'<a class="slide-dl" href="hw/' + h["pdf"] + '" target="_blank" rel="noopener">作业讲义 PDF ↗</a>' if h.get("pdf") and (HW_DIR / h["pdf"]).exists() else ''}<div class="mt-sub">{'<a href="hw/' + h["zip"] + '" target="_blank" rel="noopener">完整仓库 zip 镜像下载</a> · ' if h.get("zip") and (HW_DIR / h["zip"]).exists() else ''}<a href="{h['url']}" target="_blank" rel="noopener">{h.get('label') or '官方 GitHub 仓库'}</a>{f' · <a href="{h["extra_url"]}" target="_blank" rel="noopener">GitHub 仓库</a>' if h.get('extra_url') else ''}</div></td>
        </tr>"""
        for h in HOMEWORKS)

    nvideos = sum(1 for l in table_rows if l.get("video"))
    n_notes = sum(1 for info in lectures_info if info["has_notes"])        # 配了中文讲义的讲次
    n_labs = sum(1 for info in lectures_info if info["has_lab"])           # 配了配套实验的讲次
    n_l2 = sum(1 for info in lectures_info if info["has_lab"]
               and "## Level 2" in (ROOT / "labs" / info["key"] / "README.md").read_text(encoding="utf-8"))   # 实验里带选做 Level 2 的讲次
    if n_notes == n_labs == len(lectures):
        notes_lab_text = f"这 {n_notes} 讲每讲都配了一份据官方讲义逐页整理的<b>中文讲义</b>和一个零依赖的 <b>Python 配套实验</b>"
    else:
        notes_lab_text = f"其中 {n_notes} 讲配了据官方讲义逐页整理的<b>中文讲义</b>,{n_labs} 讲配了零依赖的 <b>Python 配套实验</b>"
    l2_text = (f",其中 {n_l2} 讲另有选做的 Level 2,配置自己的模型接口后可以让真实模型来做同一件事" if n_l2 else "")
    n_diag = [len(re.findall(r"(?m)^::: diagram ", (ROOT / "content/lectures" / f"{info['key']}.md").read_text(encoding="utf-8")))
              for info in lectures_info if info["has_notes"]]      # 每份中文讲义里本站绘制的示意图张数
    k_diag = n_diag[0] if n_diag and len(set(n_diag)) == 1 else 0   # 每讲张数一致才写张数
    diag_text = (f";中文讲义每讲配 {k_diag} 张本站绘制的示意图" if k_diag else
                 f";其中 {sum(1 for k in n_diag if k)} 讲的中文讲义配有本站绘制的示意图" if any(n_diag) else "")
    diag_about = (f"每讲另配 {k_diag} 张本站绘制的示意图" if k_diag else
                  "部分小节配有本站绘制的示意图" if any(n_diag) else "")
    vc_about = ("(内嵌播放,下面列出取自视频简介的章节时间轴,点一章跳到对应时刻,标题为本站翻译)"
                if any((v or {}).get("chapters") for v in _video_chapters_data()[0].values()) else "")   # 「关于本站」里对录像的一句话
    lecture_chips = ('<nav class="lecture-chips" aria-label="按讲次浏览"><span class="lc-label">按讲次浏览</span>'
                     + "".join(f'<a href="{info["href"]}">{html.escape(info["label"])}</a>' for info in lectures_info)
                     + "</nav>")
    n_lec_pending = len(LECTURES) - len(lectures)
    missing_nos = "、".join(f"{n} 号" for n in MISSING_LECTURE_NOS)
    lecture_note = (f"课程 {COURSE_START} 开课后,官网随进度放出各讲幻灯片,本站同步收录 PDF 原件——官网已挂出 <b>{len(LECTURES)} 讲</b>,"
                    f"本站已镜像 <b>{len(lectures)} 讲</b>" + (f",其余 {n_lec_pending} 讲待镜像" if n_lec_pending else "")
                    + (f"(官网 slides 编号不连续,现缺 {missing_nos};嘉宾讲座沿用官网编号)" if missing_nos else "")
                    + "。<b>官方录像持续放出中</b>(视频列,YouTube 渠道,国内访问需自备网络)。")

    def _passed(date):
        return date != "—" and _md(date) < (datetime.date.today().month, datetime.date.today().day)
    hw1_due, hw2_due = HW_DATES["HW1"][1], HW_DATES["HW2"][1]
    hw2_review_due = _DL["HW2 Peer Reviews Due (3 tasks)"]["date"]
    def _when(date):
        return f"{'已于' if _passed(date) else '将于'} {date} 截止"
    hw_note = f"HW1 {_when(hw1_due)},HW2 的任务提交{_when(hw2_due)}(同伴互评{_when(hw2_review_due)});"
    index_body = f"""{topbar("")}
<div class="hero">
  <div class="hero-inner">
    <p class="hero-kicker">Stanford CS 329Z · Fall 2026 · https://cs329z.stanford.edu/</p>
    <h1>Engineering AI Agents<br><span class="hero-cn">AI 智能体工程 · 中文学习站</span></h1>
    <p class="hero-desc">课程官网当前阅读清单共 <b>{n_official}</b> 条({n_translatable} 条可翻译材料 + {n_new_site} 个项目网站),其中 <b>{n_current}</b> 条已有中文版,<b>可翻译材料完成率 {done_rate:.0f}%</b>;开课后新增的 {n_new} 条里 {n_translating} 条翻译进行中、{n_new_site} 个项目网站只列链接。论文提供<b>逐段中英对照全译</b>,博客与规范提供<b>全文中译</b>,全部可在线阅读并跳转原文。另有 {n_retired} 篇官网已不再列出的材料,译文保留备查。</p>
    <div class="hero-stats"><div class="stat"><b>{n_official}</b><span>官网清单条目</span></div><div class="stat"><b>{n_current}</b><span>条已有中文</span></div><div class="stat"><b>{n_bi}</b><span>篇全译对照</span></div><div class="stat"><b>{n_translating}</b><span>条翻译中</span></div><div class="stat"><b>{done_rate:.0f}%</b><span>可翻译材料完成率</span></div></div>
  </div>
</div>
<div class="star-banner">
  <div class="star-banner-text">
    <b>关于本站</b>:Stanford CS 329Z《Engineering AI Agents》(2026 秋)阅读材料的中文学习库。官网当前清单 {n_official} 条中已有 {n_current} 条中文版——<b>{n_cur_paper} 篇论文为逐段中英对照全译</b>(宽屏下英文左栏/中文右栏),{n_cur_blog} 篇博客与规范为全文中译;另有 {n_retired} 篇官网已下架材料的译文保留备查。另收录 {len(lectures)} 讲讲义与 {nvideos} 场官方录像;{notes_lab_text}{diag_text}。完全免费、无广告、开源。
  </div>
  <a class="star-btn" href="https://github.com/athlonk8/cs329z" target="_blank" rel="noopener">⭐ 在 GitHub 点个 Star{banner_stars}</a>
</div>
<section class="index-main lecture-overview" id="lectures" data-pagefind-body>
  <h2 class="sec-title">课程讲次 · Lectures <a class="all-mats" href="#syllabus">阅读材料按主题 ↓</a></h2>
  <div class="lecture-note">{lecture_note}点击讲次名进入<b>讲次页面</b>(该讲的讲义、录像、中文讲义、配套实验与阅读清单)。</div>
{lecture_chips}
    <table class="dates-table lecture-table">
      <tr><th>讲次</th><th>主题</th><th>日期</th><th>讲义</th><th>视频</th></tr>
{lectures_rows}
    </table>
</section>
<nav class="cat-nav">
  <div class="cat-nav-inner">
{chips_html}
  </div>
</nav>
<main class="index-main" data-pagefind-body>
  <h2 class="sec-title" id="syllabus">课程表与阅读材料 <a class="all-mats" href="materials.html">材料总目录 →</a></h2>
  <div class="bi-progress">📖 <b>论文逐段全译对照</b>:{n_bi} 篇已完成(正文每段英文原文 + 中文全译,页内可切换仅看中文),博客与规范为全文中译。<b>官网开课后新增的 {n_translating} 条</b>({n_new_paper} 篇论文 + {n_new_blog} 篇博客/文档)正在补译,译完一篇上线一篇{site_note}。<b>清单说明</b>:课程开课后官网调整了阅读清单,每讲分「Readings」与「Additional readings」两档;本站按讲次全部列出、按官网顺序排列,官网 Additional readings 档的条目标「官网补充阅读」,本站不另做重要度标注。带「官网清单」徽章的是当前清单内的材料,带「官网已下架」的是开课前清单中、官网后来移除的 {n_retired} 篇,译文保留备查。清单核对日期:{OFFICIAL_SYNCED}。</div>
<div data-pagefind-ignore>{chr(10).join(weeks_html)}</div>

  <section class="dates homeworks" id="homeworks">
    <h2 class="sec-title">课程作业 · Homework</h2>
    <div class="lecture-note">作业由课程官方发布(含 starter code),跟做作业请使用官方仓库;截止时间均为 23:59 PT。{hw_note}两份作业的讲义与完整 starter 仓库本站均已镜像。</div>
    <table class="dates-table lecture-table">
      <tr><th>作业</th><th>主题</th><th>发布</th><th>截止</th><th>链接</th></tr>
{homework_rows}
    </table>
    <details class="hw-brief">
      <summary>📖 HW1 作业概览(讲义 26 页 · 17 题 · 100 分,点击展开)</summary>
      <div class="markdown-body">
        <p><b>背景</b>:为虚构公司 Cardinal Energy(内部文档 26 篇)和一份真实企业邮件档案(58MB)构建智能体系统——先做<b>控制流写在代码里的 LLM 流水线</b>,再做<b>由模型决定下一步的智能体脚手架(harness)</b>。</p>
        <ul>
          <li><b>Part 1 · LLM 流水线</b>:单次调用的邮件优先级排序、每日摘要生成、<b>从零手写 BM25 检索器</b>(2ms 性能要求)、多跳 RAG 问答</li>
          <li><b>Part 2 · Cardinal Agent</b>:自研工具调用循环——工具注册表与文本格式协议、把 Part 1 流水线包装成工具、文档检索工具、<b>给智能体一个终端(沙箱)</b>、长会话上下文压缩(compaction)、跨会话记忆、用户批准/拒绝/重定向、防提示注入护栏</li>
          <li><b>评测三层</b>:确定性测试(不调 LLM)→ 真实模型阈值评测 → <b>模拟用户(LLM 人格)多轮对话</b>任务成功率</li>
          <li><b>压轴题</b>:Design Memo 设计备忘录(20 分)——阐述你的 harness 设计决策</li>
          <li><b>环境</b>:uv + Python ≥3.11,OpenRouter API Key;两套测试:`uv run pytest`</li>
        </ul>
        <p>对应本站阅读材料:MCP 规范与工具调用(L4)、Effective Harnesses / Claude Code 最佳实践、RAG 与 ColBERT(L3)、ReAct 与设计模式(L6)。</p>
      </div>
    </details>
    <details class="hw-brief">
      <summary>📖 HW2 作业概览(讲义 17 页,点击展开)</summary>
      <div class="markdown-body">
        <p><b>背景</b>:基于 <b>Harbor</b>(Terminal-Bench 的评测框架,正是 10/26 嘉宾讲座的内容)亲手<b>构建评测任务</b>——不是调智能体,而是设计衡量智能体的尺子。</p>
        <ul>
          <li>示例任务 <code>humaneval-0</code>:完整 Harbor 任务结构(environment/Dockerfile + instruction + solution + tests)</li>
          <li><code>pinned_agent.py</code>:固定 <b>mini-SWE-agent</b> 作为被测智能体,保证结果可复现</li>
          <li><b>writeup 分节</b>:基础问答 → 跑示例任务 → 自建任务(LaTeX 报告模板)→ 同伴互评({hw2_review_due} 截止)</li>
          <li><code>check_submission.py</code>:提交前自检完整性</li>
          <li><b>环境</b>:uv + Docker(任务跑在容器里)</li>
        </ul>
        <p>对应本站阅读材料:评测基础与基准设计(L13)、How to Build Good LM Benchmarks、Terminal-Bench 嘉宾讲座 slides(L10)。</p>
      </div>
    </details>
  </section>

  <section class="dates" id="dates">
    <h2 class="sec-title">课程重要日期</h2>
    <table class="dates-table">
      <tr><th>日期</th><th>事项</th><th>截止时间</th></tr>
{dates_rows}
    </table>
  </section>

  <section class="about" id="about">
    <h2 class="sec-title">关于本站</h2>
    <div class="markdown-body">
      <p><b>这是什么</b>:一个围绕斯坦福 CS 329Z《Engineering AI Agents》的免费中文学习网站:课程阅读材料的中译,加上据官方讲义逐页整理的中文讲义和可直接运行的配套代码实验。课程是 AI 智能体工程方向最系统的研究生课之一——从 ReAct、RAG、MCP、记忆系统、多智能体,到数据工程、评测、安全与编程智能体,恰好是当前工业界最抢手的能力栈。</p>
      <p><b>怎么用</b>:按首页 12 个主题大类或「材料总目录」浏览;「课程讲义」表里点击讲次名进入<strong>讲次页面</strong>,一页看完该讲的官方讲义、录像{vc_about}、<strong>中文讲义</strong>(逐节标注讲义页码,带知识体系与自测题,{diag_about})与阅读清单;每讲配一个只用标准库的 <strong>Python 实验</strong>,不联网、不需要 API Key,几秒跑完{l2_text};论文页宽屏下自动<strong>英文原文/中文全译左右对照</strong>,点页面顶部按钮可只看中文;每页可跳转 PDF 原文核对;顶部搜索框先按标题 / 简介匹配,再搜索全部译文正文(全文索引按需加载)。</p>
      <p><b>怎么读论文</b>:先看「导读」了解文章在课程中的位置 → 中英对照精读正文 → 「要点速览」巩固。公式均已排版。</p>
      <p><b>关于译文质量</b>:译文由 AI 辅助完成,经抽查校对(每篇抽若干段与原文比对,并核对数字、专名与公式),<b>未逐段人工对读</b>,个别漏译或错译在所难免。遇到可疑之处,请以原文 PDF 为准,并欢迎提 Issue 指正。</p>
      <p><b>支持本项目</b>:全部译文与网站代码开源于 <a href="https://github.com/athlonk8/cs329z" target="_blank" rel="noopener">GitHub · athlonk8/cs329z</a>{star_text}。如果这个站帮你省下了啃英文论文的时间,<b>欢迎去点一个 ⭐ Star</b>——这是对几十万字翻译工作最好的肯定,也会让更多需要的人看到它。欢迎 Issue 提错译与建议。</p>
      <ul>
        <li><b>翻译策略</b>:论文正文(摘要至结论,多数含实质附录)逐段英文原文+中文全译;参考文献列表不译;博客服从原文结构全文中译。</li>
        <li><b>清单来源</b>:阅读清单以 <a href="https://cs329z.stanford.edu/" target="_blank" rel="noopener">课程官网</a> 为准。「官网清单」= 官网当前列出的材料;「官网已下架」= 开课前(2026-09-14)清单中、官网后来移除的材料,译文保留备查。官网每讲分「Readings」与「Additional readings」两档;本站按讲次全部列出、按官网顺序排列,Additional readings 档的条目标「官网补充阅读」,本站不另做重要度标注。</li>
        <li><b>时效说明</b>:首批材料下载于 2026-09-14(开课前);开课后官网新增的阅读材料、讲义(slides)、作业(HW1、HW2)与课程录像陆续同步收录(见「课程讲义」「课程作业」)。阅读清单最近一次与官网核对:{OFFICIAL_SYNCED}。</li>
        <li><b>非官方</b>:本站是非官方的中文学习项目,与斯坦福大学、课程团队及各位作者没有隶属关系,也不代表他们的观点。</li>
        <li><b>版权</b>:论文原文、课程讲义、作业与录像的版权归原作者、课程方及各自机构所有;本站的 AI 辅助译文与中文讲义仅供个人学习研究使用,请勿商用。</li>
      </ul>
    </div>
  </section>
</main>
<footer class="footer">CS 329Z · Engineering AI Agents 中文学习站 · 译文仅供个人学习使用 · 原文版权归原作者所有</footer>
<script src="assets/site.js?v={ASSET_VER}"></script>"""
    (SITE / "index.html").write_text(page("CS 329Z · Engineering AI Agents 中文学习站", index_body, prefix=""), encoding="utf-8")

    # ---- materials page(材料总目录) ----
    cat_blocks = []
    for ci, (cat_name, cat_weeks, cat_desc) in enumerate(CATEGORIES, 1):
        rows = []
        for w in cat_weeks:
            for _, _, e, it in _merged(w):
                if it is not None:
                    fkind = "项目网站" if it.get("kind") == "site" else "翻译进行中"
                    rows.append(f"""      <tr data-row data-kind="{fkind}" data-status="官网清单">
        <td><a href="{html.escape(it['url'])}" target="_blank" rel="noopener">{html.escape(it['title_zh'])}</a>{tier_badge(it.get("tier"))}<div class="mt-sub">{html.escape(it['title'])} · 原文 ↗{_mirror(it)}</div></td>
        <td><span class="badge badge-kind">{NEW_KIND.get(it.get("kind"), "全文中译进行中")}</span></td>
        <td><span class="badge badge-new">官网新增</span></td>
        <td class="mt-week">{WEEK_META[w][0]} · {html.escape(WEEK_META[w][2])}</td>
      </tr>""")
                    continue
                kind_label = "全译对照" if e.get("bilingual") else ("全文中译" if e["meta"].get("kind") == "blog" else "论文精读")
                st = "官网已下架" if e.get("official") == "retired" else "官网清单"
                rows.append(f"""      <tr data-row data-kind="{kind_label}" data-status="{st}">
        <td><a href="reading/{e['slug']}.html">{html.escape(e['meta']['title_zh'])}</a>{tier_badge(e.get("tier"))}<div class="mt-sub">{html.escape(e['meta']['title'])}</div></td>
        <td><span class="badge badge-kind">{kind_label}</span></td>
        <td>{status_badge(e)}</td>
        <td class="mt-week">{e['week_no']} · {html.escape(e['topic'])}</td>
      </tr>""")
        if not rows:
            continue
        cat_blocks.append(f"""  <section class="mat-cat" data-group data-kind="" >
    <h2 class="mat-cat-title"><span class="cat-no">{ci:02d}</span>{cat_name} <span class="mat-cat-count">{len(rows)} 篇</span></h2>
    <table class="mat-table">
      <thead><tr><th>材料</th><th>类型</th><th>清单状态</th><th>讲次</th></tr></thead>
      <tbody>
{chr(10).join(rows)}
      </tbody>
    </table>
  </section>""")

    materials_body = f"""{topbar("")}
<div class="hero hero-compact">
  <div class="hero-inner">
    <p class="hero-kicker">CS 329Z 中文学习站</p>
    <h1>材料总目录 <span class="hero-cn">按主题大类归类 · 官网清单 {n_official} 条 + 已下架 {n_retired} 篇</span></h1>
    <p class="hero-desc">按 12 个主题大类浏览全部阅读材料,或用下方「按讲次浏览」进入每讲的讲义、录像与读本;可用下方按钮按<b>翻译类型</b>与<b>清单状态</b>筛选。「官网清单」为课程官网当前列出的材料(其中「官网新增」是开课后加入、本站尚无译文、只列原文链接的);「官网已下架」为开课前清单中、官网后来移除的材料,译文保留备查。<a href="index.html">← 返回课程主页</a></p>
  </div>
</div>
<div class="filter-bar" id="filter-bar">
  <div class="fb-group"><b>类型</b>
    <button data-f="kind" data-v="all" class="on">全部</button>
    <button data-f="kind" data-v="全译对照">全译对照</button>
    <button data-f="kind" data-v="翻译进行中">翻译进行中</button>
    <button data-f="kind" data-v="全文中译">全文中译</button>
    <button data-f="kind" data-v="项目网站">项目网站</button>
  </div>
  <div class="fb-group"><b>清单状态</b>
    <button data-f="status" data-v="all" class="on">全部</button>
    <button data-f="status" data-v="官网清单">官网清单</button>
    <button data-f="status" data-v="官网已下架">官网已下架</button>
  </div>
</div>
<main class="materials-main">
{lecture_chips}
{chr(10).join(cat_blocks)}
  <section class="mat-cat">
    <h2 class="mat-cat-title"><span class="cat-no">✦</span>背景阅读</h2>
    <table class="mat-table">
      <thead><tr><th>材料</th><th>类型</th><th>清单状态</th><th>讲次</th></tr></thead>
      <tbody>
        <tr data-row data-kind="全文中译" data-status="背景阅读"><td><a href="reading/extra_cs329a_article.html">年薪 85 万美元的绝活,斯坦福免费公开了——为什么值得学这门课</a></td><td><span class="badge badge-kind">全文中译</span></td><td><span class="mt-sub">本站补充</span></td><td class="mt-week">背景阅读</td></tr>
      </tbody>
    </table>
  </section>
</main>
<script src="assets/site.js?v={ASSET_VER}"></script>"""
    (SITE / "materials.html").write_text(page("材料总目录 · CS 329Z 中文学习站", materials_body, prefix=""), encoding="utf-8")

    # ---- 讲次页面:每讲一页,汇总讲义 / 录像 / 阅读清单 ----
    by_slug = {e["slug"]: e for e in entries}
    new_by_slug = {it["slug"]: it for it in link_only}
    (SITE / "lectures").mkdir(exist_ok=True)

    def _reading_item(r):
        """官网清单条目 → 讲次页面里的一行:已有译文给本站页面,尚无译文给原文链接"""
        tier = tier_badge(r["tier"])
        e, it = by_slug.get(r["slug"]), new_by_slug.get(r["slug"])
        if e is not None:
            kind_label = "全译对照" if e.get("bilingual") else ("全文中译" if e["meta"].get("kind") == "blog" else "论文精读")
            return (f'<li class="lr-item"><a class="lr-title" href="../reading/{e["slug"]}.html">{html.escape(e["meta"]["title_zh"])}</a>'
                    f'{tier}<span class="badge badge-kind">{kind_label}</span>'
                    f'<div class="lr-sub">{html.escape(e["meta"]["title"])}</div>'
                    f'<div class="mat-summary">{html.escape(e["meta"].get("summary", ""))}</div></li>')
        if it is not None:
            return (f'<li class="lr-item lr-new"><a class="lr-title" href="{html.escape(it["url"])}" target="_blank" rel="noopener">{html.escape(it["title_zh"])}</a>'
                    f'{tier}<span class="badge badge-new">官网新增</span>'
                    f'<span class="badge badge-kind">{NEW_KIND.get(it.get("kind"), "全文中译进行中")}</span>'
                    f'<div class="lr-sub">{html.escape(it["title"])} · 原文 ↗{_mirror(it, "../")}</div>'
                    f'<div class="mat-summary">{html.escape(it.get("summary", ""))}</div></li>')
        return (f'<li class="lr-item lr-new"><a class="lr-title" href="{html.escape(r["url"])}" target="_blank" rel="noopener">{html.escape(r["text"])}</a>'
                f'{tier}<div class="lr-sub">官网条目 · 原文 ↗</div></li>')

    def _ol(items):
        return f'<ol class="lecture-readings">{"".join(items)}</ol>' if items else '<p class="lr-empty">官网本讲未列出条目。</p>'

    for i, info in enumerate(lectures_info):
        l = info["l"]
        row = next((x for x in LECTURES if x["file"] == l["slides"]), None) if l["slides"] else None
        links = []
        if row is not None:
            if row["mirrored"]:
                links.append(f'<a class="res-link slide-dl" href="../slides/{l["slides"]}" target="_blank" rel="noopener">📖 讲义 PDF(本站镜像)</a>')
                links.append(f'<a class="res-link" href="{l["slides_url"]}" target="_blank" rel="noopener">官网原始链接 ↗</a>')
            else:
                links.append(f'<a class="res-link slide-dl" href="{l["slides_url"]}" target="_blank" rel="noopener">📖 官网讲义 PDF ↗</a>')
            if row.get("code_zip"):
                links.append(f'<a class="res-link" href="../slides/{row["code_zip"]}" target="_blank" rel="noopener">官方跟练代码 zip 镜像</a>')
            if row.get("code_repo"):
                links.append(f'<a class="res-link" href="{row["code_repo"]}" target="_blank" rel="noopener">官方代码仓库 ↗</a>')
        if l["video"]:
            links.append(f'<a class="res-link video-link" href="{l["video"]}" target="_blank" rel="noopener">▶ 观看视频(YouTube)↗</a>')
        yt = re.search(r"(?:youtu\.be/|youtube\.com/watch\?v=)([\w-]{11})", l["video"] or "")
        chapters_html = video_chapters_html(yt.group(1)) if yt else ""     # 录像章节时间轴(紧跟在录像下面)
        embed = ""
        if yt and video_embeddable(yt.group(1)):
            embed = (f'<div class="video-embed"><iframe src="https://www.youtube-nocookie.com/embed/{yt.group(1)}?enablejsapi=1" '
                     f'title="{html.escape(info["title_zh"])} · 官方录像" loading="lazy" '
                     'allow="accelerometer; autoplay; clipboard-write; encrypted-media; gyroscope; picture-in-picture" '
                     'allowfullscreen></iframe><div class="mt-sub">官方录像(YouTube,国内访问需自备网络)</div></div>')
        elif yt:          # 上传者关闭了嵌入播放(如第 1、2 讲):不放播不了的播放器,放一张说明卡片;下面的章节照常可点
            embed = (f'<div class="video-embed video-off"><div class="video-off-card"><b>这个视频没有开放嵌入播放</b>'
                     '<span>上传者关闭了在其他网站上的播放,本站页面里放不了播放器,请到 YouTube 观看。</span>'
                     f'<a class="res-link video-link" href="{l["video"]}" target="_blank" rel="noopener">▶ 在 YouTube 观看 ↗</a>'
                     '</div><div class="mt-sub">官方录像(YouTube,国内访问需自备网络)</div></div>')
        # 中文讲义(本站据官方讲义整理):source/content/lectures/<key>.md,有则渲染进讲次页面
        notes_path = CONTENT / "lectures" / f'{info["key"]}.md'
        notes_html = ""
        if notes_path.exists():
            nt = notes_path.read_text(encoding="utf-8")
            nt_body = nt.split("\n---\n", 1)[1] if nt.startswith("---") else nt
            nt_body, notes_diag = extract_diagrams(nt_body)                    # 本站绘制的示意图:先摘出来,渲染完再内嵌
            nt_protected, notes_math = preprocess_bilingual(nt_body)          # 公式占位保护,免得被 Markdown 吃掉转义
            notes_md = restore_diagrams(restore_math(render_markdown(nt_protected)[0], notes_math), notes_diag)
            notes_html = ('<h2 class="lecture-h2" id="notes">中文讲义 <span class="lecture-count">本站据官方讲义整理 · 以原讲义为准</span></h2>'
                          '<div class="markdown-body lecture-notes">' + notes_md + "</div>")
        # 配套代码实验:labs/<key>/,README.md 渲染成实验页面
        lab_dir = ROOT / "labs" / info["key"]
        lab_card = ""
        if (lab_dir / "README.md").exists():
            lab_readme = (lab_dir / "README.md").read_text(encoding="utf-8")
            lab_title = next((ln.lstrip("# ").strip() for ln in lab_readme.splitlines() if ln.startswith("# ")), "配套代码实验")
            lab_para = next((p.strip() for p in lab_readme.split("\n\n") if p.strip() and not p.startswith("#")), "")
            # 卡片摘要按行内 Markdown 渲染(行内代码、粗体、公式)。此前是原样转义的纯文本:
            # 首段里的反引号和 $…$ 会原样露在卡片上
            lp_protected, _lp_math = preprocess_bilingual(re.sub(r"\s*\n\s*", " ", lab_para))
            lab_summary = re.sub(r"^<p>(.*)</p>$", r"\1", restore_math(render_markdown(lp_protected)[0], _lp_math).strip(), flags=re.S)
            lab_card = (f'<h2 class="lecture-h2">配套代码实验</h2><div class="lab-card"><a class="lr-title" href="../labs/{info["key"]}/">🧪 {html.escape(lab_title)}</a>'
                        f'<div class="mat-summary">{lab_summary}</div>'
                        f'<div class="lr-sub">可直接运行的 Python 脚本,无需 API Key{";含选做的 Level 2,可接你自己的模型" if "## Level 2" in lab_readme else ""}</div></div>')
        links_html = "".join(links)
        speakers = "、".join(f'<a href="{sp["url"]}" target="_blank" rel="noopener">{html.escape(sp["name"])}</a>'
                            if sp.get("url") else html.escape(sp["name"]) for sp in l["speakers"])
        speakers_line = f'<p class="lecture-speakers">嘉宾:{speakers}</p>' if speakers else ""
        desc = f'<p class="lecture-desc">{info["desc_zh"]}</p>' if info["desc_zh"] else ""
        orig_desc = (f'<details class="orig-desc"><summary>官网英文简介</summary><p>{html.escape(info["desc_en"])}</p></details>'
                     if info["desc_en"] else "")
        read_items = [_reading_item(r) for r in l["readings"] if r["tier"] == "readings"]
        add_items = [_reading_item(r) for r in l["readings"] if r["tier"] == "additional"]
        readings_html = f"<h3>Readings(读本)</h3>{_ol(read_items)}"
        if add_items:
            readings_html += f"<h3>Additional readings(官网补充阅读)</h3>{_ol(add_items)}"
        retired = [e for e in entries if e.get("official") == "retired" and e["week"] in info["topics"]]
        retired_html = ""
        if retired:
            retired_html = ('<h2 class="lecture-h2">官网已不再列出、译文保留</h2>'
                            '<p class="lecture-note">以下材料属于开课前(2026-09-14)的清单,官网后来调整时移除;译文保留在本站供参考。</p>'
                            + _ol([f'<li class="lr-item retired"><a class="lr-title" href="../reading/{e["slug"]}.html">{html.escape(e["meta"]["title_zh"])}</a>'
                                   f'<span class="badge badge-retired">官网已下架</span>'
                                   f'<div class="lr-sub">{html.escape(e["meta"]["title"])}</div></li>' for e in retired]))
        topic_links = "、".join(f'<a href="../index.html#week-{k}">{html.escape(WEEK_META[k][2])}</a>' for k in info["topics"])
        prev_info = lectures_info[i - 1] if i > 0 else None
        next_info = lectures_info[i + 1] if i + 1 < len(lectures_info) else None
        nav = '<nav class="pager">'
        nav += (f'<a class="pager-prev" href="{prev_info["href"]}"><span>上一讲</span>{html.escape(prev_info["label"])} · {html.escape(prev_info["title_zh"])}</a>'
                if prev_info else "<span></span>")
        nav += (f'<a class="pager-next" href="{next_info["href"]}"><span>下一讲</span>{html.escape(next_info["label"])} · {html.escape(next_info["title_zh"])}</a>'
                if next_info else "<span></span>")
        nav += "</nav>"
        kind = ("座谈" if "Fireside" in l["title"] else "嘉宾讲座") if l["guest"] else "正课"
        kicker = f'{info["label"]} · {l["date"]} {l["weekday"]} · {kind}' + (f' · {info["theme_zh"]}' if l["theme"] else "")
        katex = ('<link rel="stylesheet" href="../assets/katex/katex.min.css">'
                 '<script defer src="../assets/katex/katex.min.js" onload="renderMarkedMath()"></script>'
                 ) if notes_html or lab_card else ""      # 实验卡片的摘要里也可能有公式
        body = f"""{topbar("../")}
<main class="lecture-main">{katex}
  <div class="crumb"><a href="../index.html">首页</a> / <a href="../index.html#lectures">课程讲义</a> / {info['label']}</div>
  <article class="lecture-article" data-pagefind-body>
    <p class="lecture-kicker">{kicker}</p>
    <h1 class="lecture-title">{html.escape(info["title_zh"])}</h1>
    <p class="lecture-title-en">{html.escape(info["title"])}</p>
    {speakers_line}
    <div class="lecture-res">{links_html}</div>
    {embed}
    {chapters_html}
    <h2 class="lecture-h2">本讲简介</h2>
    {desc}
    {orig_desc}
    {notes_html}
    {lab_card}
    <h2 class="lecture-h2">本讲阅读清单 <span class="lecture-count">Readings {len(read_items)} · Additional readings {len(add_items)}</span></h2>
    <p class="lecture-note">按官网顺序排列;带「官网补充阅读」标记的是官网 Additional readings 档的条目,本站不另做重要度标注。</p>
    {readings_html}
    {retired_html}
    <p class="lecture-topics">本讲材料在首页主题目录中的位置:{topic_links}</p>
  </article>
  {nav}
</main>
<script src="../assets/site.js?v={ASSET_VER}"></script>"""
        (SITE / info["href"]).write_text(page(f'{info["label"]} {info["title_zh"]} · CS 329Z 中文学习站', body), encoding="utf-8")

    # ---- 配套实验页面(labs/<key>/index.html):README 渲染成说明页,附文件列表 ----
    labs_src = ROOT / "labs"
    if labs_src.exists():
        for lab in sorted(p for p in labs_src.iterdir() if p.is_dir()):
            readme = lab / "README.md"
            if not readme.exists():
                continue
            out_dir = SITE / "labs" / lab.name
            out_dir.mkdir(parents=True, exist_ok=True)
            files = []
            for f in sorted(lab.iterdir()):
                if f.is_file() and f.name != "README.md":
                    shutil.copy2(f, out_dir / f.name)
                    files.append(f.name)
            rt = readme.read_text(encoding="utf-8")
            rt, rt_diag = extract_diagrams(rt)
            rt_protected, rt_math = preprocess_bilingual(rt)
            body_html = restore_diagrams(restore_math(render_markdown(rt_protected)[0], rt_math), rt_diag)
            files_html = "".join(f'<li><a href="{html.escape(f)}" target="_blank" rel="noopener"><code>{html.escape(f)}</code></a></li>' for f in files)
            lec_link = lec_href.get(lab.name, "")
            crumb = (f'<a href="../../{lec_link}">{html.escape(next((i["label"] for i in lectures_info if i["key"] == lab.name), lab.name))}</a> / ' if lec_link else "")
            lab_body = f"""{topbar("../../")}
<main class="lecture-main">
  <div class="crumb"><a href="../../index.html">首页</a> / <a href="../../index.html#lectures">课程讲次</a> / {crumb}配套实验</div>
  <article class="lecture-article" data-pagefind-body>
    <div class="markdown-body lecture-notes">{body_html}</div>
    <h2 class="lecture-h2">文件</h2>
    <ul class="lab-files">{files_html}</ul>
  </article>
</main>
<script src="../../assets/site.js?v={ASSET_VER}"></script>"""
            (out_dir / "index.html").write_text(page("配套实验 · CS 329Z 中文学习站", lab_body, prefix="../../"), encoding="utf-8")

    build_search_index()
    check_math()
    n_bad_links = check_links()
    n_bad_fences = check_fences()

    print(f"Built {len(entries)} reading pages + {len(lectures_info)} lecture pages -> {SITE}")
    print(f"missing={len(missing)} broken={len(broken)} bad_links={n_bad_links} bad_fences={n_bad_fences}")

if __name__ == "__main__":
    main()
