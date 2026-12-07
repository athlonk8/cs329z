#!/usr/bin/env python3
"""把一篇第二批论文的译文拼成 content/bilingual/<slug>.md(逐段中英对照)。

输入(翻译步骤产出,都在 extracted/batch2/):
  <slug>.paras.json   按版式切好的英文段落(split_paragraphs.py 生成)
  <slug>.zh.json      { "<idx>": {"zh": "中文"}, ... }
                      可选: "en"   —— 自动提取的英文有问题时,给出从 PDF 重新核对的原文(替换显示用的英文)
                            "skip": true —— 不是正文的片段(表格碎片、图内文字、running head 等),或被页/栏切断、
                                      已并入相邻段的半句
                            "kind": "heading" —— 提取器把小节标题误标成脚注时纠正其类型
                      en 是纯文本 + LaTeX($...$),不能写 Markdown / HTML;需要逐行排列的示例块用 "⏎" 表示换行
  <slug>.meta.json    tags / intro(导读,Markdown)/ note(译注)/ takeaways(要点速览,每条一个字符串)
                      可选 summary(覆盖 new_readings.json 里的简介)

英文一侧一律取自 paras.json(或 zh.json 给出的修正版),不手抄,保证与原文逐字一致。
每一段都必须有着落:缺任何一个 idx、或中文为空,都不会写出文件。

用法:  python3 make_bilingual.py <slug 关键词>            # 校验并写出;首次写出时同步补 manifest 条目
       python3 make_bilingual.py <slug 关键词> --check    # 只校验
       python3 make_bilingual.py <slug 关键词> --force   # 明知 md 被直接改过,仍然覆盖
"""
import hashlib
import json
import re
import sys
from pathlib import Path

import build

ROOT = Path(__file__).parent
B2 = ROOT / "extracted" / "batch2"


def load(path):
    return json.loads(path.read_text(encoding="utf-8"))


def one_line(s):
    return re.sub(r"\s+", " ", s).strip()


def heading_line(en, zh):
    """'3.2 Training' + '训练' -> '### 3.2 训练(Training)';无编号则 '### 摘要(Abstract)'"""
    m = re.match(r"^(\d+(?:\.\d+)*)\.?\s+(.+)$", en)
    num, rest = (m.group(1), m.group(2)) if m else ("", en)
    rest = re.sub(r"[\s.]+$", "", rest)
    return f"### {num + ' ' if num else ''}{zh}({rest})"


def assemble(slug):
    paras, zh, meta = (load(B2 / f"{slug}.{k}.json") for k in ("paras", "zh", "meta"))
    nr = next(it for it in load(ROOT / "new_readings.json") if it["slug"] == slug)
    problems, blocks, stat = [], [], {"译": 0, "跳过": 0, "英文已修正": 0, "脚注": 0}
    for p in paras["paras"]:
        if p["kind"] == "meta":
            continue
        idx = str(p["idx"])
        e = zh.get(idx)
        if e is None:
            problems.append(f"#{idx} 没有译文也没有标注 skip: {p['text'][:70]}")
            continue
        if e.get("skip"):
            stat["跳过"] += 1
            continue
        en, t = one_line(e.get("en") or p["text"]), one_line(e.get("zh") or "")
        if not en or not t:
            problems.append(f"#{idx} 中文或英文为空")
            continue
        en = en.replace("⏎", "\n")            # ⏎ = 英文栏里的强制换行(逐行排列的示例块用;构建时转成 <br>)
        if re.search(r"^:::", en, re.M):
            problems.append(f"#{idx} 英文一侧不能含 ':::' 行")
            continue
        stat["英文已修正"] += bool(e.get("en"))
        stat["译"] += 1
        kind = e.get("kind", p["kind"])          # 提取器把小节标题误标成脚注时,用 "kind": "heading" 纠正
        if kind == "heading":
            blocks.append(heading_line(en, t))
            continue
        label = "**脚注** " if kind == "footnote" else ""
        stat["脚注"] += kind == "footnote"
        blocks.append(f"::: en\n{en}\n:::\n\n{label}{t}")
    for k in ("tags", "intro", "note", "takeaways"):
        if not meta.get(k):
            problems.append(f"meta.json 缺少 {k}")
    return paras, nr, meta, blocks, problems, stat


def write(slug):
    paras, nr, meta, blocks, _, stat = assemble(slug)
    fm = {
        "title": f'"{nr["title"]}"', "title_zh": f'"{nr["title_zh"]}"', "authors": nr["authors"],
        "venue": f'"{nr["venue"]}"', "kind": "paper",
        "tags": ",".join(meta["tags"]) if isinstance(meta["tags"], list) else meta["tags"],
        "summary": meta.get("summary") or nr["summary"],
    }
    body = ("---\n" + "".join(f"{k}: {v}\n" for k, v in fm.items()) + "---\n\n"
            + f"## 导读\n\n{meta['intro'].strip()}\n\n## 全文对照翻译\n\n> **译注**:{meta['note'].strip()}\n\n"
            + "\n\n".join(blocks) + "\n\n## 要点速览\n\n"
            + "\n".join(t if t.startswith("- ") else f"- {t}" for t in meta["takeaways"]) + "\n")
    out = ROOT / "content" / "bilingual" / f"{slug}.md"

    mpath = ROOT / "extracted" / "manifest.json"
    man = load(mpath)
    ent = next((m for m in man if m["slug"] == slug), None)
    digest = hashlib.md5(body.encode("utf-8")).hexdigest()
    # 对照页只从 zh.json / meta.json 生成。上次生成之后有人直接改过 md 的,重新生成会把这些改动冲掉——先停下来
    if ent and ent.get("gen_md5") and out.exists() and "--force" not in sys.argv:
        cur = hashlib.md5(out.read_bytes()).hexdigest()
        if cur != ent["gen_md5"] and cur != digest:
            sys.exit(f"  ✗ {out.relative_to(ROOT)} 在上次生成之后被直接改过,重新生成会冲掉这些改动。\n"
                     f"    要保留它们:先把改动写回 extracted/batch2/{slug}.zh.json / .meta.json;确认可以覆盖就加 --force")
    out.write_text(body, encoding="utf-8")

    # 首次写出:补 manifest 条目(build.py 以 manifest 为页面入口);之后记下这次生成结果的指纹
    if ent is None:
        no, date, topic = build.WEEK_META[nr["week"]]
        man.append({"week": nr["week"], "week_label": f"{no} · {date}", "week_topic": topic,
                    "file": nr["file"], "slug": slug, "kind": "pdf", "pages": paras["pdf_pages"],
                    "chars": paras["words"], "extracted": f"extracted/batch2/{slug}.paras.json"})
        ent = man[-1]
    if ent.get("gen_md5") != digest:
        ent["gen_md5"] = digest
        mpath.write_text(json.dumps(man, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return out, stat


def register_blog(slug):
    """博客/文档的全文中译(非对照版):校验 content/<slug>.md 并补 manifest 条目"""
    nr = next(it for it in load(ROOT / "new_readings.json") if it["slug"] == slug)
    path = ROOT / "content" / f"{slug}.md"
    if not path.exists():
        sys.exit(f"缺少 {path}")
    meta, body = build.parse_front_matter(path.read_text(encoding="utf-8"))
    problems = [f"front matter 缺少 {f}" for f in ("title", "title_zh", "authors", "venue", "kind", "summary") if not meta.get(f)]
    problems += [f"缺少章节 {s}" for s in ("## 导读", "## 全文中译", "## 要点速览") if s not in body]
    if len(body) < 800:
        problems.append(f"正文过短:{len(body)} 字符")
    if problems:
        sys.exit("\n".join(f"  ✗ {p}" for p in problems))
    mpath = ROOT / "extracted" / "manifest.json"
    man = load(mpath)
    if slug in {m["slug"] for m in man}:
        return print(f"{slug}: 已在 manifest 中;校验通过(正文 {len(body)} 字符)")
    no, date, topic = build.WEEK_META[nr["week"]]
    ext = nr["file"].rsplit(".", 1)[-1]
    man.append({"week": nr["week"], "week_label": f"{no} · {date}", "week_topic": topic,
                "file": nr["file"], "slug": slug, "kind": ext, "pages": None, "chars": len(body),
                "extracted": (f"extracted/{slug}.txt" if (ROOT / "extracted" / f"{slug}.txt").exists()
                              else f"originals/{nr['file']}")})
    mpath.write_text(json.dumps(man, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"{slug}: 校验通过,已补 manifest 条目(正文 {len(body)} 字符)")


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    if "--blog" in sys.argv:
        hits = sorted(it["slug"] for it in load(ROOT / "new_readings.json")
                      if args[0] in it["slug"] and it.get("kind") == "blog")
        if len(hits) != 1:
            sys.exit(f"slug 关键词需唯一匹配一个博客条目,当前匹配: {hits}")
        return register_blog(hits[0])
    hits = sorted(p.name[:-len(".paras.json")] for p in B2.glob("*.paras.json") if args[0] in p.name)
    if len(hits) != 1:
        sys.exit(f"slug 关键词需唯一匹配一个文件,当前匹配: {hits}")
    slug = hits[0]
    missing = [k for k in ("zh", "meta") if not (B2 / f"{slug}.{k}.json").exists()]
    if missing:
        sys.exit("缺少 " + "、".join(f"{slug}.{k}.json" for k in missing))
    paras, nr, meta, blocks, problems, stat = assemble(slug)
    n_body = sum(1 for p in paras["paras"] if p["kind"] != "meta")
    print(f"{slug}\n  段落条目 {n_body}:{stat};拼出 {len(blocks)} 个块;导读 {len(meta.get('intro', ''))} 字;"
          f"要点 {len(meta.get('takeaways', []))} 条")
    if problems:
        print("\n".join(f"  ✗ {p}" for p in problems[:40]))
        sys.exit(f"\n共 {len(problems)} 处问题,未写出文件")
    if "--check" in sys.argv:
        return print("  校验通过(未写出)")
    out, _ = write(slug)
    print(f"  已写出 {out.relative_to(ROOT)}({out.stat().st_size // 1024} KB)")


if __name__ == "__main__":
    main()
