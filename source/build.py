#!/usr/bin/env python3
"""Build the CS 329Z Chinese study site: content/*.md + originals -> site/ static HTML."""
import html
import json
import os
import re
import shutil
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
WEEK_META = {
    "week01_introduction": ("L1", "9/23", "课程导论"),
    "week02a_llms_for_builders": ("L2", "9/28", "给开发者的 LLM"),
    "week02b_rag": ("L3", "9/30", "检索增强生成 RAG"),
    "week03a_tool_use_mcp": ("L4", "10/5", "工具调用与 MCP"),
    "week03b_frameworks": ("L5", "10/7", "框架与编排"),
    "week04a_agent_patterns": ("L6", "10/12", "Agent 设计模式"),
    "week04b_memory": ("L7", "10/14", "Agent 记忆"),
    "week05a_multi_agent": ("L8", "10/19", "多智能体系统"),
    "week05b_optimization": ("L9", "10/21", "优化:测试时计算与提示优化"),
    "week10_terminal_bench": ("L10", "10/26", "嘉宾讲座:Terminal-Bench 与 Harbor"),
    "week06b_data": ("L11", "10/28", "智能体需要什么数据?"),
    "week07a_data_selection": ("L12", "11/2", "数据选择与质量"),
    "week07b_evaluation": ("L13", "11/4", "评测基础与基准设计"),
    "week08a_llm_as_judge": ("L15", "11/11", "LLM-as-Judge 与评测基础设施"),
    "week16_swebench": ("11/16", "11/16", "嘉宾讲座:SWE-bench"),
    "week08b_safety": ("L17", "11/18", "安全与风险"),
    "week09b_coding_agents": ("L18", "11/30", "编程智能体"),
    "week11a_proactive_agents": ("L19", "12/2", "个人智能体:从被动到主动"),
    "week11b_open_problems": ("12/9", "12/9", "开放问题与期末演示"),
}
IMPORTANT_DATES = [
    ("10/5", "HW1《Build an Agentic Harness》发布", "周一"),
    ("10/9", "Project Proposal 截止", "周五 23:59"),
    ("10/26", "嘉宾讲座:Terminal-Bench(Ryan Marten、Alex Shaw)", "周一"),
    ("10/30", "HW1 截止", "周五 23:59"),
    ("11/1", "HW2《Building an Evaluation Task》发布", "周日"),
    ("11/6", "期中演示视频 · 期中报告 截止", "周五 23:59"),
    ("11/13", "论文视频截止(10–15 分钟)", "周五 23:59"),
    ("11/23", "HW2 评测任务提交截止(感恩节假期内)", "周一 23:59"),
    ("11/30", "论文视频互评截止(2 个视频)", "周一 23:59"),
    ("12/5", "HW2 互评截止(3 个任务)", "周六 23:59"),
    ("12/9", "Final Project Demo Day(期末系统演示)", "周三 15:30–18:30"),
    ("12/11", "Final Report 最终报告 截止", "周五 23:59"),
]

# 官网阅读清单快照(由 sync_official.py --write 生成,随仓库提交)。
# 每篇材料是否还在官网清单里、挂在哪一讲、排在第几位,都以这份快照为准,不手工维护名单:
#   快照里没有的页面        = 官网已不再列出(页面上标「官网已下架」),译文保留;
#   快照里没有对应页面的条目 = 官网新增,只列原文链接,元数据取自 new_readings.json(按 url 匹配)。
# 每讲内部按官网顺序排列(Readings 在前、Additional readings 在后),已下架的排在最后。
_OFFICIAL_PATH = ROOT / "official_list.json"
OFFICIAL = json.loads(_OFFICIAL_PATH.read_text(encoding="utf-8")) if _OFFICIAL_PATH.exists() else None
OFFICIAL_BY_SLUG = {e["slug"]: e for e in OFFICIAL["entries"] if e.get("slug")} if OFFICIAL else {}
DATE_TO_WEEK = {v[1]: k for k, v in WEEK_META.items()}

LIST_LABEL = {"current": "官网清单", "retired": "官网已下架"}
NEW_KIND = {"paper": "全译进行中", "blog": "全文中译进行中", "site": "项目网站"}   # 官网新增条目的类型徽章
OFFICIAL_SYNCED = OFFICIAL["synced"] if OFFICIAL else "未核对"

# 官网(cs329z.stanford.edu)开课后放出的讲义;PDF 放在 slides/ 目录,存在即收录
# video 字段 = 官网放出的课程录像(YouTube)
LECTURES = [
    {"no": 1, "date": "9/23", "title_zh": "课程导论:什么是智能体系统?",
     "title": "Introduction — What Are Agentic Systems?", "file": "lecture01.pdf",
     "url": "https://web.stanford.edu/class/cs329z/slides/lecture01.pdf",
     "video": "https://youtu.be/DGI4vucR71w"},
    {"no": 2, "date": "9/28", "title_zh": "给开发者的 LLM",
     "title": "LLMs for Builders", "file": "lecture02.pdf",
     "url": "https://web.stanford.edu/class/cs329z/slides/lecture02.pdf",
     "video": "https://youtu.be/Vr1NzH8bT44"},
    {"no": 3, "date": "9/30", "title_zh": "构建基石:检索增强生成 RAG",
     "title": "Building Blocks: Retrieval-Augmented Generation (RAG)", "file": "lecture03.pdf",
     "url": "https://web.stanford.edu/class/cs329z/slides/lecture03.pdf",
     "video": "https://youtu.be/psLc-46GqY0"},
    {"no": 4, "date": "10/5", "title_zh": "工具调用与函数调用",
     "title": "Tool Use & Function Calling", "file": "lecture04.pdf",
     "url": "https://web.stanford.edu/class/cs329z/slides/lecture04.pdf",
     "video": "https://youtu.be/s0S38lz6O7M"},
    {"no": 5, "date": "10/7", "title_zh": "框架与编排",
     "title": "Frameworks & Orchestration", "file": "lecture05.pdf",
     "url": "https://web.stanford.edu/class/cs329z/slides/lecture05.pdf",
     "video": "https://youtu.be/q0Q-Hy8TTps",
     "code_zip": "lecture05-code.zip",
     "code_repo": "https://github.com/cs329z/lecture5-frameworks"},
    {"no": 6, "date": "10/12", "title_zh": "智能体设计模式与脚手架",
     "title": "Agent Design Patterns & Scaffolds", "file": "lecture06.pdf",
     "url": "https://web.stanford.edu/class/cs329z/slides/lecture06.pdf",
     "video": "https://youtu.be/JC_pLC5EX_w"},
    {"no": 7, "date": "10/14", "title_zh": "智能体记忆架构",
     "title": "Agent Memory Architectures", "file": "lecture07.pdf",
     "url": "https://web.stanford.edu/class/cs329z/slides/lecture07.pdf",
     "video": "https://youtu.be/qh5tP6PBZ6U"},
    {"no": 8, "date": "10/19", "title_zh": "多智能体系统",
     "title": "Multi-Agent Systems", "file": "lecture08.pdf",
     "url": "https://web.stanford.edu/class/cs329z/slides/lecture08.pdf",
     "video": "https://youtu.be/TlX_ft_PQIM"},
    {"no": 9, "date": "10/21", "title_zh": "优化:测试时计算与提示优化",
     "title": "Optimization: Test-Time Compute, Prompt Optimization & Finetuning", "file": "lecture09.pdf",
     "url": "https://web.stanford.edu/class/cs329z/slides/lecture09.pdf",
     "video": "https://youtu.be/e_m99aR7_3Q"},
    {"no": 10, "date": "10/26", "title_zh": "嘉宾讲座:Terminal-Bench 与 Harbor(智能体评测)",
     "title": "Guest Lecture: Evaluating Agents — Terminal-Bench & Harbor (Laude Institute)", "file": "lecture10.pdf",
     "url": "https://web.stanford.edu/class/cs329z/slides/lecture10.pdf",
     "video": "https://youtu.be/7GW-9ug2nvw"},
    {"no": 11, "date": "10/28", "title_zh": "智能体需要什么数据?",
     "title": "What Data Do Agents Need?", "file": "lecture11.pdf",
     "url": "https://web.stanford.edu/class/cs329z/slides/lecture11.pdf",
     "video": "https://youtu.be/HbgZFwWj4vY"},
    {"no": 12, "date": "11/2", "title_zh": "数据选择与质量",
     "title": "Data Selection & Quality", "file": "lecture12.pdf",
     "url": "https://web.stanford.edu/class/cs329z/slides/lecture12.pdf",
     "video": "https://youtu.be/y2cwbmOy12U"},
    {"no": 13, "date": "11/4", "title_zh": "评测基础与基准设计",
     "title": "Evaluation Fundamentals & Benchmark Design", "file": "lecture13.pdf",
     "url": "https://web.stanford.edu/class/cs329z/slides/lecture13.pdf",
     "video": "https://youtu.be/_iVIugwpiUI"},
    {"no": 15, "date": "11/11", "title_zh": "LLM-as-Judge 与评测基础设施",
     "title": "LLM-as-Judge & Evaluation Infrastructure", "file": "lecture15.pdf",
     "url": "https://web.stanford.edu/class/cs329z/slides/lecture15.pdf",
     "video": "https://youtu.be/J61-q-mk9y0"},
    {"no": 17, "date": "11/18", "title_zh": "安全与风险",
     "title": "Safety and Risks", "file": "lecture17.pdf",
     "url": "https://web.stanford.edu/class/cs329z/slides/lecture17.pdf",
     "video": "https://youtu.be/svGRZtwuUs4"},
    {"no": 18, "date": "11/30", "title_zh": "编程与软件智能体",
     "title": "Coding & Software Agents", "file": "lecture18.pdf",
     "url": "https://web.stanford.edu/class/cs329z/slides/lecture18.pdf"},
    {"no": 19, "date": "12/2", "title_zh": "主动式智能体",
     "title": "Proactive Agents", "file": "lecture19.pdf",
     "url": "https://web.stanford.edu/class/cs329z/slides/lecture19.pdf"},
]

# 只有录像、没有 slides 的讲次(如炉边谈话);date 用于按时间顺序插入讲义表
VIDEO_ONLY = [
    {"date": "11/9", "title_zh": "炉边谈话:吴恩达(Andrew Ng)",
     "title": "Fireside Chat with Andrew Ng", "video": "https://youtu.be/aDHf1r6ZZRA"},
    {"date": "11/16", "title_zh": "嘉宾讲座:SWE-bench(Carlos Jimenez、Alexander Wettig,Anthropic)",
     "title": "Guest Lecture: SWE-bench", "video": "https://youtu.be/heiGKFgvJvk"},
]

# 官网发布的作业;HW 链接为官方 GitHub harness 仓库;pdf/zip 为本站镜像(hw/ 目录,存在才显示)
HOMEWORKS = [
    {"no": "HW1", "title_zh": "构建一个智能体脚手架", "title": "Build an Agentic Harness",
     "released": "10/5", "due": "10/30",
     "url": "https://github.com/cs329z/assignment1-harness",
     "pdf": "cs329z_assignment1_harness.pdf", "zip": "assignment1-harness.zip"},
    {"no": "Paper Video", "title_zh": "论文视频(课程项目交付物)", "title": "Paper Video (Project Deliverable)",
     "released": "—", "due": "11/13",
     "url": "https://web.stanford.edu/class/cs329z/assignments/paper_video.pdf",
     "pdf": "paper_video.pdf"},
    {"no": "HW2", "title_zh": "构建一个评测任务", "title": "Building an Evaluation Task",
     "released": "11/1", "due": "11/23",
     "url": "https://github.com/cs329z/assignment2-evals",
     "pdf": "cs329z_assignment2_evaluation.pdf", "zip": "assignment2-evals.zip"},
    # 学生提交的 104 个评测任务(匿名化,官网可浏览/逐个下载);整仓 3.5GB 不做镜像,仅给官方入口
    {"no": "HW2 提交", "title_zh": "学生自建评测任务集(104 个,匿名)",
     "title": "Student-Built Evaluation Tasks (Peer Review)",
     "released": "11/29", "due": "—",
     "url": "https://cs329z.stanford.edu/hw2-submissions/", "label": "官网浏览页(可逐个下载)",
     "extra_url": "https://github.com/cs329z/hw2-submissions"},
]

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
            meta[k.strip()] = v.strip()
    return meta, body

EN_BLOCK = re.compile(r"^:::[ \t]*en[ \t]*\n(.*?)\n:::[ \t]*$", re.S | re.M)
MATH_DISPLAY = re.compile(r"\$\$(.+?)\$\$", re.S)
MATH_INLINE = re.compile(r"(?<![\w$])\$([^$\n]{1,200}?)\$(?![\w$])")

def preprocess_bilingual(text: str) -> str:
    """Turn '::: en ... :::' blocks into styled raw-HTML English-original blocks,
    and shield LaTeX math from markdown mangling with placeholder tokens."""
    def repl(m):
        esc = html.escape(m.group(1).strip()).replace("\n", "<br>")
        return f'<div class="en-orig"><span class="en-tag">EN</span><p>{esc}</p></div>'
    text = EN_BLOCK.sub(repl, text)

    math_store = []
    def stash(match, display):
        math_store.append((display, match.group(0)))
        return f"MATHPLACEHOLDER{len(math_store)-1}ENDMATH"
    text = MATH_DISPLAY.sub(lambda m: stash(m, True), text)
    text = MATH_INLINE.sub(lambda m: stash(m, False), text)
    return text, math_store

def restore_math(html_out: str, math_store) -> str:
    for i, (display, raw) in enumerate(math_store):
        cls = "math-display" if display else "math-inline"
        tag = "div" if display else "span"
        esc = html.escape(raw)
        html_out = html_out.replace(f"MATHPLACEHOLDER{i}ENDMATH", f'<{tag} class="{cls}">{esc}</{tag}>')
    return html_out

PAIR_RE = re.compile(
    r'(<div class="en-orig"><span class="en-tag">EN</span><p>.*?</p></div>)\s*(<p>.*?</p>)', re.S)

def pair_bilingual(html_out: str) -> str:
    """Wrap each EN block + its Chinese paragraph into a side-by-side pair container."""
    return PAIR_RE.sub(lambda m: f'<div class="pair">{m.group(1)}{m.group(2)}</div>', html_out)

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
            h += f'<li{cls}><a href="#{t["id"]}">{html.escape(t["name"])}</a>'
            if kids:
                h += render(kids)
            h += "</li>"
        return h + "</ul>"
    return render(tokens) if tokens else ""

def page(title: str, body: str, extra_head: str = "") -> str:
    return f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{html.escape(title)}</title>
<link rel="stylesheet" href="../assets/style.css">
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
    try:
        import urllib.request
        with urllib.request.urlopen("https://api.github.com/repos/athlonk8/cs329z", timeout=6) as r:
            return json.load(r).get("stargazers_count")
    except Exception:
        return None

def topbar(prefix: str = "../") -> str:
    return f"""<header class="topbar">
  <div class="topbar-inner">
    <a class="brand" href="{prefix}index.html"><span class="brand-mark">CS</span>329Z<span class="brand-sub">中文学习站</span></a>
    <nav class="topnav">
      <a href="{prefix}materials.html">材料总目录</a>
      <a href="{prefix}index.html#syllabus">课程表</a>
      <a href="{prefix}index.html#lectures">课程讲义</a>
      <a href="{prefix}index.html#dates">重要日期</a>
      <a href="{prefix}index.html#about">关于本站</a>
    </nav>
    <div class="searchbox"><input id="search-input" type="search" placeholder="搜索材料 / 主题…" autocomplete="off"><div id="search-results" class="search-results" hidden></div></div>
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
            "official": "current" if (off or OFFICIAL is None) else "retired",
            "order": off["n"] if off else 10_000,        # 官网清单里的位次;已下架的排最后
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
    for oe in (OFFICIAL["entries"] if OFFICIAL else []):
        if oe.get("slug") in have:
            continue
        it = meta_by_url.get(strip(oe["url"])) or {}
        link_only.append({
            **it, "slug": it.get("slug", f"new-{oe['n']}"), "kind": it.get("kind") or "blog",
            "url": oe["url"], "week": DATE_TO_WEEK.get(oe["date"]), "n": oe["n"],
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
    lectures = [l for l in LECTURES if (SLIDES / l["file"]).exists()]
    if lectures:
        (SITE / "slides").mkdir(exist_ok=True)
        for l in lectures:
            shutil.copy2(SLIDES / l["file"], SITE / "slides" / l["file"])
            if l.get("code_zip") and (SLIDES / l["code_zip"]).exists():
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
      <script defer src="../assets/katex/katex.min.js"></script>
      <script defer src="../assets/katex/contrib/auto-render.min.js" onload="renderMathInElement(document.querySelector('.markdown-body'),{{delimiters:[{{left:'$$',right:'$$',display:true}},{{left:'$',right:'$',display:false}}],ignoredTags:['script','noscript','style','textarea','pre','code']}});"></script>
    <div class="crumb"><a href="../index.html">首页</a> / <a href="../index.html#week-{e['week']}">{e['week_no']} · {html.escape(e['topic'])}</a></div>
    <article class="read-article">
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
<script src="../assets/site.js"></script>"""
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
    def _mirror(it):
        f = it.get("file")
        if f and (SITE / "originals" / f).exists():
            return f' · <a href="originals/{html.escape(f)}" target="_blank" rel="noopener">本站镜像 ↗</a>'
        return ""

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
            {note}
            <span class="mat-title">{html.escape(it['title_zh'])}</span>
          </a>
          <div class="mat-sub">{html.escape(it['title'])} · 原文 ↗{_mirror(it)}</div>
          <div class="mat-summary">{html.escape(it['summary'])}</div>
        </li>""")
                continue
            kind_label = "全译对照" if e.get("bilingual") else ("全文中译" if e["meta"].get("kind") == "blog" else "论文精读")
            rows.append(f"""        <li class="mat-row{' retired' if e.get('official') == 'retired' else ''}">
          <a class="mat-link" href="reading/{e['slug']}.html">
            {status_badge(e)}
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
    n_blogs = sum(1 for e in course if e["meta"].get("kind") == "blog")
    n_papers = len(course) - n_blogs
    n_bi = sum(1 for e in course if e.get("bilingual"))
    cur = [e for e in course if e.get("official") == "current"]
    n_cur_paper = sum(1 for e in cur if e.get("bilingual"))    # 在册且有中文版的论文 / 博客
    n_cur_blog = len(cur) - n_cur_paper
    dates_rows = "\n".join(
        f"""        <tr><td class="d-week">{date}</td><td>{html.escape(item)}</td><td class="d-date">{when}</td></tr>"""
        for date, item, when in IMPORTANT_DATES)
    # 讲义表按上课日期排序;同一天既有谈话类活动又有正课时,正课排后(官网顺序)
    def _date_key(item):
        mth, day = item["date"].split("/")
        return (int(mth), int(day), 1 if item.get("file") else 0)

    table_rows = sorted(
        lectures + [v for v in VIDEO_ONLY],
        key=_date_key)

    def _lecture_row(l):
        if not l.get("file"):
            return f"""        <tr>
          <td class="d-week">📺 座谈</td>
          <td>{html.escape(l['title_zh'])}<div class="mt-sub">{html.escape(l['title'])}</div></td>
          <td class="d-date">{l['date']}</td>
          <td><span class="mt-sub">本场无讲义,仅录像</span></td>
          <td class="lecture-links"><a class="video-link" href="{l['video']}" target="_blank" rel="noopener">▶ 观看视频 ↗</a><div class="mt-sub">YouTube</div></td>
        </tr>"""
        code_links = (f' · <a href="slides/{l["code_zip"]}" target="_blank" rel="noopener">官方跟练代码 zip 镜像</a> · <a href="{l["code_repo"]}" target="_blank" rel="noopener">GitHub</a>'
                      if l.get("code_zip") and (SLIDES / l["code_zip"]).exists() else "")
        video_cell = ('<a class="video-link" href="' + l["video"] + '" target="_blank" rel="noopener">▶ 观看视频 ↗</a><div class="mt-sub">YouTube</div>'
                      if l.get("video") else '<span class="mt-sub">待放出</span>')
        return f"""        <tr>
          <td class="d-week">Lecture {l['no']}</td>
          <td>{html.escape(l['title_zh'])}<div class="mt-sub">{html.escape(l['title'])}</div></td>
          <td class="d-date">{l['date']}</td>
          <td class="lecture-links"><a class="slide-dl" href="slides/{l['file']}" target="_blank" rel="noopener">在线阅读 / 下载 PDF ↗</a><div class="mt-sub"><a href="{l['url']}" target="_blank" rel="noopener">官网原始链接</a>{code_links}</div></td>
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
    index_body = f"""{topbar("")}
<div class="hero">
  <div class="hero-inner">
    <p class="hero-kicker">Stanford CS 329Z · Fall 2026 · https://cs329z.stanford.edu/</p>
    <h1>Engineering AI Agents<br><span class="hero-cn">AI 智能体工程 · 中文学习站</span></h1>
    <p class="hero-desc">课程官网当前阅读清单共 <b>{n_official}</b> 条,其中 <b>{n_current}</b> 条已有中文版({n_current / n_official * 100:.0f}%),<b>{n_new}</b> 条为官网开课后新增({n_new_paper + n_new_blog} 条翻译进行中{site_note})。论文提供<b>逐段中英对照全译</b>,博客与规范提供<b>全文中译</b>,全部可在线阅读并跳转原文。另有 {n_retired} 篇官网已不再列出的材料,译文保留备查。</p>
    <div class="hero-stats"><div class="stat"><b>{n_official}</b><span>官网清单条目</span></div><div class="stat"><b>{n_current}</b><span>条已有中文</span></div><div class="stat"><b>{n_bi}</b><span>篇全译对照</span></div><div class="stat"><b>{n_new}</b><span>条翻译中</span></div></div>
  </div>
</div>
<div class="star-banner">
  <div class="star-banner-text">
    <b>关于本站</b>:Stanford CS 329Z《Engineering AI Agents》(2026 秋)阅读材料的中文学习库。官网当前清单 {n_official} 条中已有 {n_current} 条中文版——<b>{n_cur_paper} 篇论文为逐段中英对照全译</b>(宽屏下英文左栏/中文右栏),{n_cur_blog} 篇博客与规范为全文中译;另有 {n_retired} 篇官网已下架材料的译文保留备查。另收录 {len(lectures)} 讲讲义与 {nvideos} 场官方录像。完全免费、无广告、开源。
  </div>
  <a class="star-btn" href="https://github.com/athlonk8/cs329z" target="_blank" rel="noopener">⭐ 在 GitHub 点个 Star{banner_stars}</a>
</div>
<nav class="cat-nav">
  <div class="cat-nav-inner">
{chips_html}
  </div>
</nav>
<main class="index-main">
  <h2 class="sec-title" id="syllabus">课程表与阅读材料 <a class="all-mats" href="materials.html">材料总目录 →</a></h2>
  <div class="bi-progress">📖 <b>论文逐段全译对照</b>:{n_bi} 篇已完成(正文每段英文原文 + 中文全译,页内可切换仅看中文),博客与规范为全文中译。<b>官网开课后新增的 {n_new} 条</b>({new_breakdown})正在补译,译完一篇上线一篇。<b>清单说明</b>:课程开课后官网调整了阅读清单,每讲分「Readings」与「Additional readings」两档;本站按讲次全部列出、按官网顺序排列,不另标重要度。带「官网清单」徽章的是当前清单内的材料,带「官网已下架」的是开课前清单中、官网后来移除的 {n_retired} 篇,译文保留备查。清单核对日期:{OFFICIAL_SYNCED}。</div>
{chr(10).join(weeks_html)}

  <section class="dates lectures" id="lectures">
    <h2 class="sec-title">课程讲义 · Lecture Slides</h2>
    <div class="lecture-note">课程 9/23 开课后,官网随进度放出各讲幻灯片,本站同步收录 PDF 原件——已收录 <b>{len(lectures)} 讲</b>,后续讲次待官网发布后跟进(L10 为 10/26 Terminal-Bench 嘉宾讲座;官网 slides 编号不连续,现缺 14、16 号)。<b>官方录像持续放出中</b>(视频列,YouTube 渠道,国内访问需自备网络)。</div>
    <table class="dates-table lecture-table">
      <tr><th>讲次</th><th>主题</th><th>日期</th><th>讲义</th><th>视频</th></tr>
{lectures_rows}
    </table>
  </section>

  <section class="dates homeworks" id="homeworks">
    <h2 class="sec-title">课程作业 · Homework</h2>
    <div class="lecture-note">作业由课程官方发布(含 starter code),跟做作业请使用官方仓库;截止时间均为 23:59 PT。HW1 已于 10/30 截止,HW2 的任务提交已于 11/23 截止(同伴互评 12/5 截止);两份作业的讲义与完整 starter 仓库本站均已镜像。</div>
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
          <li><b>writeup 分节</b>:基础问答 → 跑示例任务 → 自建任务(LaTeX 报告模板)→ 同伴互评(12/5 截止)</li>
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
      <p><b>这是什么</b>:一个把斯坦福 CS 329Z《Engineering AI Agents》课程阅读材料翻译成中文的免费学习网站。课程是 AI 智能体工程方向最系统的研究生课之一——从 ReAct、RAG、MCP、记忆系统、多智能体,到数据工程、评测、安全与编程智能体,恰好是当前工业界最抢手的能力栈。</p>
      <p><b>怎么用</b>:按首页 12 个主题大类或「材料总目录」浏览;论文页宽屏下自动<strong>英文原文/中文全译左右对照</strong>,点页面顶部按钮可只看中文;每页可跳转 PDF 原文核对;顶部搜索框支持全文检索。</p>
      <p><b>怎么读论文</b>:先看「导读」了解文章在课程中的位置 → 中英对照精读正文 → 「要点速览」巩固。公式均已排版。</p>
      <p><b>关于译文质量</b>:译文由 AI 辅助完成,经抽查校对(每篇抽若干段与原文比对,并核对数字、专名与公式),<b>未逐段人工对读</b>,个别漏译或错译在所难免。遇到可疑之处,请以原文 PDF 为准,并欢迎提 Issue 指正。</p>
      <p><b>支持本项目</b>:全部译文与网站代码开源于 <a href="https://github.com/athlonk8/cs329z" target="_blank" rel="noopener">GitHub · athlonk8/cs329z</a>{star_text}。如果这个站帮你省下了啃英文论文的时间,<b>欢迎去点一个 ⭐ Star</b>——这是对几十万字翻译工作最好的肯定,也会让更多需要的人看到它。欢迎 Issue 提错译与建议。</p>
      <ul>
        <li><b>翻译策略</b>:论文正文(摘要至结论,多数含实质附录)逐段英文原文+中文全译;参考文献列表不译;博客服从原文结构全文中译。</li>
        <li><b>清单来源</b>:阅读清单以 <a href="https://cs329z.stanford.edu/" target="_blank" rel="noopener">课程官网</a> 为准。「官网清单」= 官网当前列出的材料;「官网已下架」= 开课前(2026-09-14)清单中、官网后来移除的材料,译文保留备查。官网每讲分「Readings」与「Additional readings」两档;本站按讲次全部列出、按官网顺序排列,不做重要度标注。</li>
        <li><b>时效说明</b>:首批材料下载于 2026-09-14(开课前);开课后官网新增的阅读材料、讲义(slides)、作业(HW1、HW2)与课程录像陆续同步收录(见「课程讲义」「课程作业」)。阅读清单最近一次与官网核对:{OFFICIAL_SYNCED}。</li>
        <li><b>版权</b>:原文版权归原作者及机构所有,AI 辅助译文仅供个人学习研究使用,请勿商用。</li>
      </ul>
    </div>
  </section>
</main>
<footer class="footer">CS 329Z · Engineering AI Agents 中文学习站 · 译文仅供个人学习使用 · 原文版权归原作者所有</footer>
<script src="assets/site.js"></script>"""
    (SITE / "index.html").write_text(page("CS 329Z · Engineering AI Agents 中文学习站", index_body), encoding="utf-8")

    # ---- materials page(材料总目录) ----
    cat_blocks = []
    for ci, (cat_name, cat_weeks, cat_desc) in enumerate(CATEGORIES, 1):
        rows = []
        for w in cat_weeks:
            for _, _, e, it in _merged(w):
                if it is not None:
                    fkind = "项目网站" if it.get("kind") == "site" else "翻译进行中"
                    rows.append(f"""      <tr data-row data-kind="{fkind}" data-status="官网清单">
        <td><a href="{html.escape(it['url'])}" target="_blank" rel="noopener">{html.escape(it['title_zh'])}</a><div class="mt-sub">{html.escape(it['title'])} · 原文 ↗{_mirror(it)}</div></td>
        <td><span class="badge badge-kind">{NEW_KIND.get(it.get("kind"), "全文中译进行中")}</span></td>
        <td><span class="badge badge-new">官网新增</span></td>
        <td class="mt-week">{WEEK_META[w][0]} · {html.escape(WEEK_META[w][2])}</td>
      </tr>""")
                    continue
                kind_label = "全译对照" if e.get("bilingual") else ("全文中译" if e["meta"].get("kind") == "blog" else "论文精读")
                st = "官网已下架" if e.get("official") == "retired" else "官网清单"
                rows.append(f"""      <tr data-row data-kind="{kind_label}" data-status="{st}">
        <td><a href="reading/{e['slug']}.html">{html.escape(e['meta']['title_zh'])}</a><div class="mt-sub">{html.escape(e['meta']['title'])}</div></td>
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
    <p class="hero-desc">按 12 个主题大类浏览全部阅读材料;可用下方按钮按<b>翻译类型</b>与<b>清单状态</b>筛选。「官网清单」为课程官网当前列出的材料(其中「官网新增」是开课后加入、本站尚无译文、只列原文链接的);「官网已下架」为开课前清单中、官网后来移除的材料,译文保留备查。<a href="index.html">← 返回课程主页</a></p>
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
<script src="assets/site.js"></script>"""
    (SITE / "materials.html").write_text(page("材料总目录 · CS 329Z 中文学习站", materials_body), encoding="utf-8")

    print(f"Built {len(entries)} reading pages -> {SITE}")
    print(f"missing={len(missing)} broken={len(broken)}")

if __name__ == "__main__":
    main()
