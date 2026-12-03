#!/usr/bin/env python3
"""对照课程官网课表,检查本站的阅读清单 / 讲义 / 录像 / 截止日期是否同步。

  python3 sync_official.py               抓取官网,列出差异(不写任何文件)
  python3 sync_official.py --write       另外把官网清单快照写入 official_list.json
                                         (build.py 据此判定每篇是在册还是已下架、属于哪一讲、排在第几位)
  python3 sync_official.py --html FILE   不联网,解析本地保存的官网 HTML

报告分两部分:(a) 官网现状 vs 上次同步的快照 —— 官网又改了什么;
              (b) 快照 vs 本站数据 —— 需要补什么。
官网条目靠 URL 认出本站对应的页面:首批 49 篇用 SLUG_KEYS 里的 URL 片段匹配,
开课后新增的用 new_readings.json 里的 url 匹配。对不上的条目会列为「官网新增、本站未收录」。
"""
import datetime
import html
import json
import re
import sys
import urllib.request
from pathlib import Path

import build

ROOT = Path(__file__).parent
OFFICIAL_URL = "https://cs329z.stanford.edu/"
MONTHS = {m: i for i, m in enumerate("Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split(), 1)}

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


def text_of(s):
    return html.unescape(re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", s))).strip()


def short_date(s):
    """'Wed Sep 23' -> '9/23'(与 build.WEEK_META 的写法一致)"""
    m = re.search(r"([A-Z][a-z]{2}) (\d{1,2})", s)
    return f"{MONTHS[m.group(1)]}/{int(m.group(2))}" if m else s


def norm(url):
    return re.sub(r"^https?://(www\.)?", "", url.strip()).rstrip("/")


def load_json(path):
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else None


def fetch():
    req = urllib.request.Request(OFFICIAL_URL, headers={"User-Agent": "Mozilla/5.0", "Cache-Control": "no-cache"})
    with urllib.request.urlopen(req, timeout=40) as r:
        return r.read().decode("utf-8")


def parse(page):
    """官网课表 -> (各讲的讲义/录像/阅读清单, 截止日期)"""
    lectures, deadlines = [], []
    for row in re.findall(r"<tr[^>]*>(.*?)</tr>", page, flags=re.S):
        cells = re.findall(r"<t[dh][^>]*>(.*?)</t[dh]>", row, flags=re.S)
        if '<td class="material">' in row and len(cells) == 4:
            title = re.search(r'<span class="lec-title">(.*?)</span>', cells[2], flags=re.S)
            desc = re.search(r'<span class="lec-desc">(.*?)</span>', cells[2], flags=re.S)
            lec = {"week": text_of(cells[0]), "date": short_date(text_of(cells[1])),
                   "title": text_of(title.group(1)) if title else text_of(cells[2])[:60],
                   "desc": text_of(desc.group(1)) if desc else "",
                   "assets": [(text_of(b), html.unescape(u)) for u, b in
                              re.findall(r'<a[^>]*href="([^"]+)"[^>]*>(.*?)</a>', cells[2], flags=re.S)
                              if text_of(b) in ("Slides", "Video", "Code")],
                   "readings": []}
            cell = cells[3]
            main = re.search(r"<b>Readings</b>(.*?)(?:<details|$)", cell, flags=re.S)
            more = re.search(r"<details[^>]*>(.*?)</details>", cell, flags=re.S)
            for tier, block in (("readings", main), ("additional", more)):
                for li in re.findall(r"<li[^>]*>(.*?)</li>", block.group(1) if block else "", flags=re.S):
                    u = re.search(r'href="([^"]+)"', li)
                    lec["readings"].append({"date": lec["date"], "lecture": lec["title"], "tier": tier,
                                            "text": text_of(li), "url": html.unescape(u.group(1)) if u else ""})
            lectures.append(lec)
        elif '<td class="material">' not in row and re.match(r"\s*(\d+|Finals)\s*$", cells[0] if cells else ""):
            deadlines.append({"week": text_of(cells[0]), "event": text_of(cells[1]),
                              "date": short_date(text_of(cells[2]))})
    return lectures, deadlines


def resolve(readings, new_meta):
    """给每条官网条目标出本站的 slug(没有对应页面则为 None)"""
    by_url = {norm(it["url"]): it["slug"] for it in new_meta}
    for r in readings:
        r["slug"] = (next((s for s, k in SLUG_KEYS if k in r["url"]), None)
                     or by_url.get(norm(r["url"])))


def report(readings, deadlines, lectures):
    page_slugs = {m["slug"] for m in load_json(ROOT / "extracted" / "manifest.json")}
    new_meta = load_json(ROOT / "new_readings.json") or []
    snap_path = ROOT / "official_list.json"
    snap = load_json(snap_path)
    resolve(readings, new_meta)
    date_to_week = {v[1]: k for k, v in build.WEEK_META.items()}
    listed = {r["slug"] for r in readings if r["slug"]}
    out = []

    n_main = sum(1 for r in readings if r["tier"] == "readings")
    with_page = sum(1 for r in readings if r["slug"] in page_slugs)
    link_only = sum(1 for r in readings if r["slug"] and r["slug"] not in page_slugs)
    print(f"官网清单 {len(readings)} 条(Readings {n_main} + Additional readings {len(readings) - n_main});"
          f"本站已有中文页 {with_page} 条,仅列链接 {link_only} 条,已下架 {len(page_slugs - listed)} 条")

    # (a) 官网现状 vs 上次同步的快照
    print("\n── 官网 vs 快照 ──")
    if snap is None:
        out.append("[快照] 没有 official_list.json,用 --write 生成")
    else:
        old = {e["url"]: e for e in snap["entries"]}
        for r in readings:
            e = old.get(r["url"])
            if e is None:
                out.append(f"[官网新增] {r['date']} {r['text']}  {r['url']}")
                continue
            if e["date"] != r["date"]:
                out.append(f"[官网改期] {r['text'][:70]}: {e['date']} → {r['date']}")
            if e["tier"] != r["tier"]:
                out.append(f"[官网改档] {r['text'][:70]}: {e['tier']} → {r['tier']}")
        for e in snap["entries"]:
            if e["url"] not in {r["url"] for r in readings}:
                out.append(f"[官网移除] {e['date']} {e['text']}")
        print(f"(快照同步于 {snap['synced']})")

    # (b) 快照 vs 本站数据
    print("\n── 本站 ──")
    meta_slugs = {it["slug"] for it in new_meta}
    for r in readings:
        if not r["slug"]:
            out.append(f"[清单] 官网有、本站未收录(在 new_readings.json 补一条): {r['date']} {r['text']}")
        if r["date"] not in date_to_week:
            out.append(f"[讲次] 官网出现新的上课日期 {r['date']}(「{r['lecture']}」),需在 build.WEEK_META 增加讲次")
    for s in sorted(listed - page_slugs - meta_slugs):
        out.append(f"[清单] 匹配到 {s},但既没有页面也不在 new_readings.json 里")
    for s, k in SLUG_KEYS:
        if s not in page_slugs:
            out.append(f"[配置] SLUG_KEYS 指向不存在的页面: {s}({k})")
    official_urls = {norm(r["url"]) for r in readings}
    for it in new_meta:
        if it["slug"] not in page_slugs and norm(it["url"]) not in official_urls:
            out.append(f"[清单] new_readings.json 里的条目官网已不再列出: {it['slug']}")
    retired = sorted(page_slugs - listed)
    if retired:
        print(f"[信息] 官网已不再列出、本站保留译文的页面 {len(retired)} 篇:"
              + "、".join(s.split("_")[0] for s in retired))

    # 讲义 / 录像
    slides = {u.rsplit("/", 1)[-1]: lec["date"] for lec in lectures for kind, u in lec["assets"] if kind == "Slides"}
    site_slides = {l["file"]: l["date"] for l in build.LECTURES}
    for f, d in slides.items():
        if f not in site_slides:
            out.append(f"[讲义] 官网新增讲义: {d} {f}")
        elif site_slides[f] != d:
            out.append(f"[讲义] 日期不一致: {f} 官网 {d},本站 {site_slides[f]}")
    for f in sorted(set(site_slides) - set(slides)):
        out.append(f"[讲义] 官网已不再提供: {f}")
    for f in site_slides:
        if not (ROOT / "slides" / f).exists():
            out.append(f"[讲义] 本地缺少文件: slides/{f}")
    site_videos = {l["date"]: l.get("video") for l in build.LECTURES + build.VIDEO_ONLY}
    off_videos = {lec["date"]: u for lec in lectures for kind, u in lec["assets"] if kind == "Video"}
    for d, u in off_videos.items():
        if not site_videos.get(d):
            out.append(f"[录像] 官网新增录像: {d} {u}")
        elif site_videos[d] != u:
            out.append(f"[录像] 链接不一致: {d} 官网 {u},本站 {site_videos[d]}")
    for d, u in site_videos.items():
        if u and d not in off_videos:
            out.append(f"[录像] 官网未列出录像: {d} {u}")

    # 截止日期
    site_dates = {d for d, _, _ in build.IMPORTANT_DATES}
    for dl in deadlines:
        if dl["date"] not in site_dates:
            out.append(f"[日期] 官网截止日期本站未列: {dl['date']} {dl['event']}")
    off_dates = {dl["date"] for dl in deadlines}
    lecture_dates = {v[1] for v in build.WEEK_META.values()}
    for d, item, _ in build.IMPORTANT_DATES:
        if d not in off_dates and d not in lecture_dates:    # 课表上的讲次(如嘉宾讲座)本站也列在重要日期里
            out.append(f"[日期] 本站列了官网没有的日期: {d} {item}")
    hw = {h["no"]: (h["released"], h["due"]) for h in build.HOMEWORKS}
    for dl in deadlines:
        m = re.match(r"(HW\d) (Released|Task Submission Due|Due)\b", dl["event"])
        if m and m.group(1) in hw:
            got = hw[m.group(1)][0 if m.group(2) == "Released" else 1]
            if got != dl["date"]:
                what = "发布" if m.group(2) == "Released" else "截止"
                out.append(f"[日期] {m.group(1)} {what}日期不一致: 官网 {dl['date']},本站 {got}")

    print("\n".join(out) if out else "全部一致,没有差异。")
    return len(out)


def main():
    args = sys.argv[1:]
    if "--html" in args:
        page = Path(args[args.index("--html") + 1]).read_text(encoding="utf-8")
    else:
        page = fetch()
    lectures, deadlines = parse(page)
    readings = [dict(r, n=i) for i, r in enumerate(
        (r for lec in lectures for r in lec["readings"]), 1)]
    n = report(readings, deadlines, lectures)
    if "--write" in args:
        snap = {"synced": datetime.date.today().isoformat(), "source": OFFICIAL_URL,
                "counts": {"readings": sum(1 for r in readings if r["tier"] == "readings"),
                           "additional": sum(1 for r in readings if r["tier"] == "additional")},
                "entries": [{k: r[k] for k in ("n", "date", "tier", "lecture", "text", "url", "slug")}
                            for r in readings]}
        snap_path = ROOT / "official_list.json"
        snap_path.write_text(json.dumps(snap, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
        print(f"\n已写入 official_list.json({len(readings)} 条,同步于 {snap['synced']})")
    sys.exit(1 if n else 0)


if __name__ == "__main__":
    main()
