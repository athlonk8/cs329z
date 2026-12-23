#!/usr/bin/env python3
"""对照课程官网的数据源,检查本站的课表 / 阅读清单 / 截止日期是否同步,并生成构建用的快照。

官网 (cs329z.stanford.edu) 由 GitHub 仓库 cs329z/cs329z.github.io 生成,数据在 data/schedule.json
(讲次日期、标题、简介、slides、录像、代码链接、Readings / Additional readings)和 data/deadlines.json。

  python3 sync_official.py               抓取官网数据,列出与现有快照的差异、以及本站需要补的东西(不写文件)
  python3 sync_official.py --write       确认后重新生成 data/upstream.json(build.py 据此排课表、定在册/下架、列截止日期)
  python3 sync_official.py --local DIR   不联网,读取本地保存的 data/ 目录(含上面两个 json)

报告分两部分:(a) 官网现状 vs 上次同步的快照 —— 官网又改了什么;
              (b) 本站还缺什么 —— 新讲义要不要下载、新讲次/截止日期有没有中文标题、新条目有没有收录。
官网条目靠 URL 认出本站对应的页面:首批 49 篇用 SLUG_KEYS 里的 URL 片段匹配,
开课后新增的用 new_readings.json 里的 url 匹配。对不上的条目会列为「官网新增、本站未收录」。
"""
import datetime
import json
import re
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

import build

ROOT = Path(__file__).parent
RAW = "https://raw.githubusercontent.com/cs329z/cs329z.github.io/main/data/"
PAGE = "https://github.com/cs329z/cs329z.github.io/blob/main/data/"
SNAPSHOT = ROOT / "data" / "upstream.json"
MONTHS = {m: i for i, m in enumerate("Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split(), 1)}
WEEKDAYS = dict(zip("Mon Tue Wed Thu Fri Sat Sun".split(), "周一 周二 周三 周四 周五 周六 周日".split()))

# 首批 49 篇材料 -> 官网链接里独有的片段(arXiv 用编号)
SLUG_KEYS = [
    ("Zaharia2024_Compound_AI_Systems_BAIR_blog", "compound-ai-systems"),
    ("Rajasekaran2025_Effective_Context_Engineering_Anthropic", "effective-context-engineering-for-ai-agents"),
    ("Lewis2020_RAG_NeurIPS2020", "2005.11401"),
    ("Khattab2020_ColBERT_SIGIR2020", "2004.12832"),
    ("MCP_Specification_2025-06-18", "specification/2025-06-18"),
    ("Khattab2024_DSPy_ICLR2024", "2310.03714"),
    ("Yao2023_ReAct_ICLR2023", "2210.03629"),
    ("Schluntz2024_Building_Effective_Agents_Anthropic", "building-effective-agents"),
    ("Packer2023_MemGPT", "2310.08560"),
    ("Park2023_Generative_Agents_UIST2023", "2304.03442"),
    ("Wu2024_AutoGen_COLM2024", "2308.08155"),
    ("Cemri2025_Why_Multi_Agent_LLM_Systems_Fail", "2503.13657"),
    ("Agrawal2026_GEPA", "2507.19457"),
    ("Opsahl-Ong2024_MIPROv2", "2406.11695"),
    ("Shankar2024_Data_Flywheels_blog", "ai-engineering-flywheel"),
    ("Tan2024_LLMs_for_Data_Annotation_Survey_EMNLP2024", "2024.emnlp-main.54"),
    ("Yang2025_SWE-smith_NeurIPSD&B2025", "2504.21798"),
    ("Shankar2024_Who_Validates_the_Validators_UIST2024", "2404.12272"),
    ("Zhou2023_LIMA_NeurIPS2023", "2305.11206"),
    ("Zhu2025_Rigorous_Agentic_Benchmarks", "2507.02825"),
    ("Press2024_How_to_Build_Good_LM_Benchmarks", "How-to-Build-Good-Language-Modeling-Benchmarks"),
    ("Polo2024_tinyBenchmarks_ICML2024", "2402.14992"),
    ("Grace2026_Demystifying_Evals_Anthropic", "demystifying-evals-for-ai-agents"),
    ("Zheng2023_LLM_as_a_Judge_MT-Bench_NeurIPS2023", "2306.05685"),
    ("Ryan2026_AutoMetrics_ICLR2026", "2512.17267"),
    ("Zhu2026_AutoLibra_ICLR2026_arXiv2505.02820", "4BjGVZ7Bxn"),
    ("Jimenez2024_SWE-bench_ICLR2024", "2310.06770"),
    ("Shao2024_PrivacyLens_NeurIPSD&B2024", "2409.00138"),
    ("Zhang2025_Searching_Privacy_Risks_LLM_Agents", "2508.10880"),
    ("Li2026_Agentic_LLMs_Deanonymizers", "2601.05918"),
    ("Wen2026_Contextualized_Privacy_Defense", "2603.02983"),
    ("OpenAI2025_Prompt_Injections", "prompt-injections"),
    ("Anthropic2023_Responsible_Scaling_Policy", "anthropics-responsible-scaling-policy"),
    ("Yang2024_SWE-agent_NeurIPS2024", "2405.15793"),
    ("Wang2025_OpenHands_ICLR2025", "2407.16741"),
    ("Anthropic2025_Claude_Code_Best_Practices", "claude-code-best-practices"),
    ("Young2025_Effective_Harnesses_Long_Running_Agents", "effective-harnesses-for-long-running-agents"),
    ("Shaikh2025_General_User_Models_UIST2025", "2505.10831"),
    ("Shaikh2026_Next_Action_Predictors", "2603.05923"),
]


def short_date(s):
    """'Wed Sep 23' -> ('9/23', '周三')(日期写法与 build.WEEK_META 一致)"""
    m = re.search(r"([A-Z][a-z]{2}) ([A-Z][a-z]{2}) (\d{1,2})", s)
    if not m:
        return s, ""
    return f"{MONTHS[m.group(2)]}/{int(m.group(3))}", WEEKDAYS.get(m.group(1), "")


def norm(url):
    return re.sub(r"^https?://(www\.)?", "", url.strip()).rstrip("/")


def fetch(name, tries=4):
    """抓一个 json。raw.githubusercontent.com 时通时断(连接被重置、读到一半断开),失败了隔几秒再试。"""
    req = urllib.request.Request(RAW + name, headers={"User-Agent": "Mozilla/5.0", "Cache-Control": "no-cache"})
    for attempt in range(tries):
        try:
            with urllib.request.urlopen(req, timeout=40) as r:
                return json.load(r)
        except (urllib.error.URLError, OSError, ValueError) as e:      # 连不上、被重置、内容不完整
            if attempt == tries - 1:
                raise SystemExit(f"抓不到 {RAW}{name}(已试 {tries} 次):{e}")
            print(f"  抓 {name} 失败({e}),{3 * (attempt + 1)} 秒后重试…", file=sys.stderr)
            time.sleep(3 * (attempt + 1))


def normalize(schedule, deadlines):
    """官网两个 json -> 快照(讲次、截止日期、摊平的阅读清单)"""
    lectures = []
    for wk in schedule:
        for lec in wk.get("lectures", []):
            m = re.search(r"lecture(\d+)\.pdf", lec.get("slides_url") or "")
            guest = "📺" in lec["title"]
            lectures.append({
                "no": int(m.group(1)) if m else None, "date": short_date(lec["date"])[0],
                "weekday": short_date(lec["date"])[1], "week": wk.get("week"),
                "title": lec["title"].replace("📺", "").strip(), "guest": guest,
                "theme": lec.get("theme"), "description": lec.get("description", ""),
                "slides": m.group(0) if m else None, "slides_url": lec.get("slides_url") or None,
                "video": lec.get("video_url") or None, "code": lec.get("code_url"),
                "speakers": lec.get("speakers") or [], "holiday": bool(lec.get("holiday")),
                "readings": [{"tier": tier, "text": r["text"], "url": r["url"], "slug": None}
                             for tier, key in (("readings", "readings"), ("additional", "additional"))
                             for r in lec.get(key) or []],
            })
    entries, n = [], 0
    for lec in lectures:
        for r in lec["readings"]:
            n += 1
            r["n"] = n
            entries.append({"n": n, "date": lec["date"], "tier": r["tier"], "lecture": lec["title"],
                            "text": r["text"], "url": r["url"], "slug": None})
    dls = [{"week": d.get("week"), "event": d["deadline"], "date": short_date(d["date"])[0],
            "weekday": short_date(d["date"])[1], "time": d.get("time") or "—", "url": d.get("url")}
           for d in deadlines]
    return {"synced": datetime.date.today().isoformat(),
            "source": {"schedule": PAGE + "schedule.json", "deadlines": PAGE + "deadlines.json"},
            "lectures": lectures, "deadlines": dls, "entries": entries}


def resolve(snap, new_meta):
    """给每条官网条目标出本站的 slug(没有对应页面则为 None);各讲 readings 里的同一条也同步填上"""
    by_url = {norm(it["url"]): it["slug"] for it in new_meta}
    for e in snap["entries"]:
        e["slug"] = (next((s for s, k in SLUG_KEYS if k in e["url"]), None)
                     or by_url.get(norm(e["url"])))
    by_n = {e["n"]: e["slug"] for e in snap["entries"]}
    for lec in snap["lectures"]:
        for r in lec["readings"]:
            r["slug"] = by_n.get(r["n"])


def lec_key(l):
    return l["slides"] or f'{l["date"]} {l["title"]}'


def report(snap):
    old = json.loads(SNAPSHOT.read_text(encoding="utf-8")) if SNAPSHOT.exists() else None
    new_meta_p = ROOT / "new_readings.json"
    new_meta = json.loads(new_meta_p.read_text(encoding="utf-8")) if new_meta_p.exists() else []
    intro_p = ROOT / "data" / "lecture_intro_zh.json"      # 各讲官网简介的中文译文
    intro_zh = json.loads(intro_p.read_text(encoding="utf-8")) if intro_p.exists() else {}
    resolve(snap, new_meta)
    page_slugs = {m["slug"] for m in json.loads((ROOT / "extracted" / "manifest.json").read_text(encoding="utf-8"))}
    out = []
    n_main = sum(1 for e in snap["entries"] if e["tier"] == "readings")
    with_page = sum(1 for e in snap["entries"] if e["slug"] in page_slugs)
    link_only = sum(1 for e in snap["entries"] if e["slug"] and e["slug"] not in page_slugs)
    listed = {e["slug"] for e in snap["entries"] if e["slug"]}
    print(f"官网:{len(snap['lectures'])} 个课表条目、阅读清单 {len(snap['entries'])} 条(Readings {n_main} + "
          f"Additional readings {len(snap['entries']) - n_main})、截止日期 {len(snap['deadlines'])} 条;"
          f"本站已有中文页 {with_page} 条,仅列链接 {link_only} 条,已下架 {len(page_slugs - listed)} 条")

    # (a) 官网现状 vs 上次同步的快照
    print("\n── 官网 vs 快照 ──")
    if old is None:
        out.append("[快照] 没有 data/upstream.json,用 --write 生成")
    else:
        o_lec, n_lec = {lec_key(l): l for l in old["lectures"]}, {lec_key(l): l for l in snap["lectures"]}
        for k, l in n_lec.items():
            o = o_lec.get(k)
            if o is None:
                out.append(f"[官网新增讲次] {l['date']} {l['title']}  slides={l['slides'] or '—'} video={l['video'] or '—'}")
                continue
            for f, name in (("date", "日期"), ("title", "标题"), ("slides", "讲义"), ("video", "录像"), ("code", "代码")):
                if o.get(f) != l.get(f):
                    out.append(f"[官网变更] {l['title'][:40]} 的{name}: {o.get(f) or '无'} → {l.get(f) or '无'}")
        for k, l in o_lec.items():
            if k not in n_lec:
                out.append(f"[官网移除讲次] {l['date']} {l['title']}")
        o_ent, n_ent = {e["url"]: e for e in old["entries"]}, {e["url"]: e for e in snap["entries"]}
        for u, e in n_ent.items():
            o = o_ent.get(u)
            if o is None:
                out.append(f"[官网新增] {e['date']} {e['text']}  {u}")
            else:
                if o["date"] != e["date"]:
                    out.append(f"[官网改期] {e['text'][:60]}: {o['date']} → {e['date']}")
                if o["tier"] != e["tier"]:
                    out.append(f"[官网改档] {e['text'][:60]}: {o['tier']} → {e['tier']}")
        for u, e in o_ent.items():
            if u not in n_ent:
                out.append(f"[官网移除] {e['date']} {e['text']}")
        o_dl, n_dl = {d["event"]: d for d in old["deadlines"]}, {d["event"]: d for d in snap["deadlines"]}
        for ev, d in n_dl.items():
            if ev not in o_dl:
                out.append(f"[官网新增截止日期] {d['date']} {ev}")
            elif (o_dl[ev]["date"], o_dl[ev]["time"]) != (d["date"], d["time"]):
                out.append(f"[截止日期变更] {ev}: {o_dl[ev]['date']} {o_dl[ev]['time']} → {d['date']} {d['time']}")
        for ev, d in o_dl.items():
            if ev not in n_dl:
                out.append(f"[官网移除截止日期] {d['date']} {ev}")
        print(f"(快照同步于 {old['synced']})")

    # (b) 本站还缺什么
    print("\n── 本站 ──")
    for e in snap["entries"]:
        if not e["slug"]:
            out.append(f"[清单] 官网有、本站未收录(在 new_readings.json 补一条): {e['date']} {e['text']}")
        if e["date"] not in build.DATE_TO_WEEK:
            out.append(f"[讲次] 官网出现新的上课日期 {e['date']}(「{e['lecture']}」),需在 build.TOPICS 增加小节")
    meta_slugs = {it["slug"] for it in new_meta}
    for s in sorted(listed - page_slugs - meta_slugs):
        out.append(f"[清单] 匹配到 {s},但既没有页面也不在 new_readings.json 里")
    for s, k in SLUG_KEYS:
        if s not in page_slugs:
            out.append(f"[配置] SLUG_KEYS 指向不存在的页面: {s}({k})")
    retired = sorted(page_slugs - listed)
    if retired:
        print(f"[信息] 官网已不再列出、本站保留译文的页面 {len(retired)} 篇:"
              + "、".join(s.split("_")[0] for s in retired))
    official_urls = {norm(e["url"]) for e in snap["entries"]}
    for it in new_meta:
        if it["slug"] not in page_slugs and norm(it["url"]) not in official_urls:
            out.append(f"[清单] new_readings.json 里的条目官网已不再列出: {it['slug']}")
    for l in snap["lectures"]:
        key = l["slides"][:-4] if l["slides"] else "guest-" + l["date"].replace("/", "-")
        if not l["holiday"] and key not in intro_zh:
            out.append(f"[讲次] {l['date']} {l['title']} 没有中文简介(在 data/lecture_intro_zh.json 补一条)")
        if l["slides"]:
            if not (build.SLIDES / l["slides"]).exists():
                out.append(f"[讲义] 需要下载 {l['slides']}({l['date']} {l['title'][:40]}): {l['slides_url']}")
            if l["slides"] not in build.LECTURE_ZH:
                out.append(f"[讲义] {l['slides']} 在 build.LECTURE_ZH 里没有中文标题")
        if l["code"] and l["slides"] not in build.CODE_ZIPS:
            out.append(f"[讲义] {l['date']} 官网给出了代码仓库 {l['code']},本站未收录")
        if l["video"] and not l["slides"] and not l["holiday"] and not any(k in l["title"] for k in build.VIDEO_ZH):
            out.append(f"[录像] 只有录像的讲次 {l['date']} {l['title']} 在 build.VIDEO_ZH 里没有中文标题")
    for key, (topic, ref) in build.TOPICS.items():
        if build.TOPIC_LECTURE.get(key) is None:
            out.append(f"[配置] 小节 {key}({topic})在官网课表里找不到对应讲次: {ref}")
    for d in snap["deadlines"]:
        if d["event"] not in build.DEADLINE_ZH:
            out.append(f"[日期] 官网截止日期没有中文说明: {d['date']} {d['event']}")

    print("\n".join(out) if out else "全部一致,没有差异。")
    return len(out)


def main():
    args = sys.argv[1:]
    if "--local" in args:
        d = Path(args[args.index("--local") + 1])
        schedule = json.loads((d / "schedule.json").read_text(encoding="utf-8"))
        deadlines = json.loads((d / "deadlines.json").read_text(encoding="utf-8"))
    else:
        schedule, deadlines = fetch("schedule.json"), fetch("deadlines.json")
    snap = normalize(schedule, deadlines)
    n = report(snap)
    if "--write" in args:
        SNAPSHOT.parent.mkdir(exist_ok=True)
        SNAPSHOT.write_text(json.dumps(snap, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
        print(f"\n已写入 {SNAPSHOT.relative_to(ROOT)}(同步于 {snap['synced']})")
    sys.exit(1 if n else 0)


if __name__ == "__main__":
    main()
