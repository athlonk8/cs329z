#!/usr/bin/env python3
"""把批次 2 的论文 PDF 按真实版式还原为段落,供逐段中英对照翻译使用。

输入:  课程原件目录下 BATCH2 所列的论文 PDF(已按讲次归入各讲子目录;目录查找规则同 build.py)
输出:  extracted/batch2/<slug>.paras.json
       {"paras": [{"idx", "kind": "heading|para|footnote", "text", "page", "sec"}], ...}

段落边界的判据(按版式,而非空行):
  - 首行缩进(x 起点比栏内其他行靠右)
  - 与上一行的行距明显大于栏内正常行距
  - 换栏 / 换页
  - 字体变粗且较短 → 小标题
脚注(字号明显小于正文)单独归类,不混入正文段落。

用法:  python3 split_paragraphs.py [slug 关键词]
"""
import json
import os
import re
import sys
from pathlib import Path

import pymupdf

ROOT = Path(__file__).parent
_SRC = (ROOT.parent / "originals", ROOT.parent / "cs329z-materials")
SRC = Path(os.environ.get("CS329Z_MATERIALS") or next((p for p in _SRC if p.is_dir()), _SRC[0]))
DST = ROOT / "extracted" / "batch2"

# 第二批论文(2026-12 对账时官网新增、尚无译文的 12 篇),按文件名主干
BATCH2 = [
    "Kapoor2024_AI_Agents_That_Matter_TMLR2025",
    "Vaswani2017_Attention_Is_All_You_Need_NeurIPS2017",
    "Katharopoulos2020_Transformers_are_RNNs_ICML2020",
    "Karpukhin2020_Dense_Passage_Retrieval_EMNLP2020",
    "Schick2023_Toolformer_NeurIPS2023",
    "Patil2023_Gorilla_NeurIPS2023",
    "Shinn2023_Reflexion_NeurIPS2023",
    "Wang2024_CodeAct_ICML2024",
    "Sumers2024_CoALA_TMLR2024",
    "Kim2025_Towards_a_Science_of_Scaling_Agent_Systems",
    "Shao2024_DeepSeekMath_ICLR2024",
    "Merrill2026_Terminal-Bench",
]

# 正文起止页(0 基;终点不含)。None 表示自动检测参考文献位置
BODY_RANGE = {
    "Vaswani2017": (1, None),      # 首页为 Google 版权声明
}

CTRL = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]")
REF_LINE = re.compile(r"^\s*(References|REFERENCES|Bibliography|BIBLIOGRAPHY)\s*$")
HEAD_NUM = re.compile(r"^(\d+(?:\.\d+)*)\.?\s+(\S.*)$")          # 1 Introduction / 3.2 Inference
HEAD_BARE = re.compile(r"^[A-Z][A-Za-z &'\-:]{3,70}$")           # Abstract / Introduction
DROP = re.compile(
    r"^(arXiv:|Proceedings of|Published as|In Proceedings|Conference on|Journal of|Preprint|Under review|"
    r"Downloaded from|Authorized licensed|Provided proper attribution|Published in Transactions|"
    r"Submitted|Camera[- ]ready|Review of Machine Learning Research)", re.I)


def clean(s: str) -> str:
    s = CTRL.sub("", s)
    for a, b in (("\ufb01", "fi"), ("\ufb02", "fl"), ("\ufb00", "ff"), ("\ufb03", "ffi"), ("\ufb04", "ffl"),
                 ("˘g", "ğ"), ("˘G", "Ğ"), ("¸s", "ş"), ("¸S", "Ş"), ("´e", "é"), ("´a", "á"), ("´o", "ó"),
                 ("ˇc", "č"), ("¨o", "ö"), ("¨u", "ü"), ("`a", "à"), ("¨a", "ä")):
        s = s.replace(a, b)
    return s


def page_lines(page):
    """把一页拆成带版式属性的行,按 (栏, y) 排序"""
    W = page.rect.width
    lines = []
    for b in page.get_text("dict")["blocks"]:
        if b["type"] != 0:
            continue
        for ln in b["lines"]:
            spans = [s for s in ln["spans"] if s["text"]]
            if not spans or not "".join(s["text"] for s in spans).strip():
                continue
            text = clean("".join(s["text"] for s in spans))
            if not text.strip():
                continue
            # 以字符数最多的 span 的字号/字体作为该行属性
            main = max(spans, key=lambda s: len(s["text"]))
            x0, y0, x1, y1 = ln["bbox"]
            # 边缘杂项:arXiv 竖排水印(贴左/右边缘)、页码、running head
            if (x0 < W * 0.035 or x1 > W * 0.965) and re.search(r"arXiv:|\b\d{1,3}\b$", text):
                continue
            if re.match(r"^(arXiv:\d{4}\.\d{4,5}v\d+\s+\[|Downloaded from|https?://(www\.)?arxiv\.org)", text):
                continue
            lines.append({
                "text": text, "x0": x0, "x1": x1, "y0": y0, "y1": y1,
                "size": round(main["size"], 1),
                "bold": bool(re.search(r"bold|medi|black|semi", main["font"], re.I)),
                "col": 0,
                "italic": bool(re.search(r"ital|obli", main["font"], re.I)),
                "h": page.rect.height,
            })
    # 版式按页判断:多数正文行是否"全宽"。逐行按 x 位置猜栏会把图内标签、断词行误判成另一栏。
    body = [l for l in lines if l["x1"] - l["x0"] > W * 0.30]
    if body:
        wide = sum(1 for l in body if (l["x1"] - l["x0"]) > W * 0.55)
        two_col = wide < len(body) * 0.5
    else:
        two_col = False
    if two_col:
        # 栏间分界:取正文行 x1 分布的谷(左栏右缘),找不到就用页宽中线
        mids = sorted(l["x1"] for l in body if l["x1"] < W * 0.62)
        gutter = mids[len(mids) // 2] + W * 0.04 if mids else W * 0.52
        for l in lines:
            l["col"] = 0 if l["x1"] <= gutter and l["x0"] < W * 0.45 else 1
    else:
        for l in lines:
            l["col"] = 0
    lines.sort(key=lambda l: (l["col"], round(l["y0"] / 2.0), l["x0"]))
    # 同一视觉行上相邻的片段(如 "facto method." + "In this work, we show that")拼回一行
    merged = []
    for ln in lines:
        prev = merged[-1] if merged else None
        if (prev is not None and prev["col"] == ln["col"] and abs(prev["y0"] - ln["y0"]) < 2.5
                and 0 <= ln["x0"] - prev["x1"] < 14 and prev["size"] == ln["size"]):
            prev["text"] += (" " if not prev["text"].endswith(" ") and not ln["text"].startswith(" ") else "") + ln["text"]
            prev["x1"] = ln["x1"]
            continue
        merged.append(ln)
    return merged


def body_font_size(all_pages):
    """全篇正文字号:行数最多的字号(跨页统计,表格页不会带偏)"""
    cnt = {}
    for lines in all_pages:
        for l in lines:
            cnt[l["size"]] = cnt.get(l["size"], 0) + 1
    return max(cnt, key=cnt.get) if cnt else 0


def assemble(lines, body_size=None):
    """按栏内行距与缩进把行拼成段落"""
    if not lines:
        return [], body_size or 0
    if body_size is None:
        body_size = max({l["size"] for l in lines}, key=lambda s: sum(1 for l in lines if l["size"] == s))
    out, cur = [], None
    prev = None
    for ln in lines:
        # 脚注:字号偏小 且 位于页面下部(上下标虽小,但出现在正文行之间,不算)
        small = ln["size"] < body_size - 1.0 and ln["y0"] > ln["h"] * 0.55
        new_para = False
        if cur is None:
            new_para = True
        elif ln["col"] != prev["col"]:
            new_para = True                          # 换栏
        elif small != cur["small"]:
            new_para = True                          # 正文 ↔ 脚注 切换
        elif abs(ln["size"] - cur.get("size", ln["size"])) > 0.7:
            new_para = True                          # 字号变化(正文 ↔ 大号节标题)
        else:
            gap = ln["y0"] - prev["y1"]
            indent = ln["x0"] - cur["x0"]
            if gap > ln["size"] * 0.55:              # 行距明显变大(标题后、段间)
                new_para = True
            elif indent > 6 and abs(ln["x0"] - cur["x0"]) > 6 and not cur["started_indented"]:
                new_para = True                      # 首行缩进
            elif ln["bold"] != cur["bold"] and ln["bold"] and len(ln["text"].split()) <= 12:
                new_para = True                      # 粗体小标题
        if new_para:
            if cur and cur["text"]:
                out.append(cur)
            cur = {"text": ln["text"], "x0": ln["x0"], "small": small, "bold": ln["bold"], "size": ln["size"],
                   "started_indented": prev is not None and prev["col"] == ln["col"] and (ln["x0"] - prev["x0"]) > 6,
                   "y0": ln["y0"], "col": ln["col"], "n": 1}
        else:
            t, u = cur["text"], ln["text"]
            if t.endswith("-") and re.search(r"[a-z]-$", t) and u[:1].islower():
                cur["text"] = t[:-1] + u             # 行尾连字符断词
            else:
                cur["text"] = t + " " + u
            cur["n"] += 1
        prev = ln
    if cur and cur["text"]:
        out.append(cur)
    return out, body_size


def merge_section_numbers(blocks):
    """把紧邻的 '节号' 行与 '标题' 行合并,如 '3.2' + 'Training' -> '3.2 Training'"""
    out = []
    for blk in blocks:
        prev = out[-1] if out else None
        this_num = re.fullmatch(r"(\d+(?:\.\d+)*)\.?", blk["text"].strip())
        prev_num = re.fullmatch(r"(\d+(?:\.\d+)*)\.?", prev["text"].strip()) if prev and prev["n"] == 1 else None
        same_line = (prev is not None and prev["n"] == 1 and prev["col"] == blk["col"]
                     and abs(prev["y0"] - blk["y0"]) < blk["size"] * 0.6)
        if same_line and this_num and not prev.get("merged_num") and not prev_num:
            # 顺序为 [标题, 节号]
            prev["text"] = blk["text"].strip() + " " + prev["text"]
            prev["merged_num"] = True
            prev["x0"] = min(prev["x0"], blk["x0"])
            continue
        if same_line and prev_num and not this_num:
            # 顺序为 [节号, 标题]
            prev["text"] = prev["text"].strip() + " " + blk["text"]
            prev["merged_num"] = True
            continue
        blk.pop("merged_num", None)
        out.append(blk)
    return out


def classify(block, body_size):
    block["size_ok"] = block.get("size", body_size) >= body_size - 0.5
    t = re.sub(r"\s+", " ", block["text"]).strip()
    w = len(t.split())
    if block["small"]:
        return "footnote", t
    # 标题:数字编号 or (粗体/单独成行 且短)
    big = block.get("size", body_size) >= body_size + 0.8
    if big and w <= 14 and block["n"] <= 2 and not t.endswith((",", ";")):
        return "heading", t                      # 大字号短行:节标题
    if HEAD_NUM.match(t) and w <= 16 and not t.endswith((".", ",", ";", ":")) and block["n"] <= 3:
        return "heading", t
    if block["bold"] and w <= 9 and block["n"] <= 2 and not t.endswith((".", ",", ";", ":")):
        return "heading", t                      # 无编号粗体短行
    if HEAD_BARE.match(t) and w <= 3 and block["n"] == 1 and block["bold"] and block["size_ok"]:
        return "heading", t
    return "para", t


def keep(kind, t):
    if DROP.match(t):
        return False
    if re.search(r"(?i)\b(licensed under|all rights reserved|copyright ©|hereby grants permission)\b", t) and len(t) < 500:
        return False
    if kind == "footnote":
        return len(t.split()) >= 4 and re.match(r"^\d", t) is not None or t.startswith("∗") or t.startswith("*")
    if kind == "heading":
        return len(t) >= 2 and not re.fullmatch(r"[\d\s.]+", t)
    if kind == "para":
        if len(t.split()) < 6:
            return False
        letters = sum(c.isalpha() for c in t)
        if letters / max(len(t), 1) < 0.60:
            return False
    return True


def split_paper(pdf: Path):
    slug = pdf.stem
    doc = pymupdf.open(pdf)
    key = next((k for k in BODY_RANGE if slug.startswith(k)), None)
    start = BODY_RANGE[key][0] if key else 0
    fixed_end = BODY_RANGE[key][1] if key else None
    pages = [page_lines(p) for p in doc]
    end = fixed_end or len(pages)
    if fixed_end is None:
        for i in range(start, len(pages)):
            if any(REF_LINE.match(l["text"]) for l in pages[i]):
                end = i + 1
                break
    out, seen = [], set()
    sec = ""
    body_size = body_font_size([pg for i, pg in enumerate(pages) if start <= i < end])
    for pno in range(start, end):
        lines = pages[pno]
        cut = next((k for k, l in enumerate(lines) if REF_LINE.match(l["text"])), len(lines))
        # 截断参考文献:本页位于参考文献标题之后(同栏且 y 更大)的行去掉
        if cut < len(lines):
            ref = lines[cut]
            lines = [l for l in lines[:cut] if not (l["col"] == ref["col"] and l["y0"] >= ref["y0"])]
        blocks, _ = assemble(lines, body_size)
        if not blocks:
            continue
        blocks = merge_section_numbers(blocks)
        pending_inline = ""          # 等待并入下一段的段首粗体小标题
        for blk in blocks:
            kind, t = classify(blk, body_size)
            if not keep(kind, t):
                continue
            if kind == "heading":
                if HEAD_NUM.match(t):
                    sec = t
                    out.append({"idx": len(out) + 1, "kind": "heading", "text": t, "page": pno + 1, "sec": sec})
                else:
                    pending_inline = t          # 无编号粗体短行:作为下一段的小标题
                continue
            if kind == "para" and pending_inline:
                t = pending_inline + ". " + t
                pending_inline = ""
            if kind == "footnote" and pending_inline:
                continue                        # 小标题后紧跟脚注(页底):留待下一页的段落
            norm = re.sub(r"\W+", "", t.lower())[:120]
            if norm in seen:
                continue
            seen.add(norm)
            out.append({"idx": len(out) + 1, "kind": kind, "text": t, "page": pno + 1, "sec": sec})
    return out, len(pages), start + 1, end


SENT_END = re.compile(r"[.!?][\"”’')\]]*\s*$")


def continues(prev_text, next_text):
    """下一段是否为上一段的续写(被栏/页边界切开)。
    主要判据:上一段没有以句末标点收尾 —— 完整的自然段几乎总以 . ! ? 结束。"""
    if not prev_text or not next_text:
        return False
    if SENT_END.search(prev_text):
        return False
    if HEAD_NUM.match(next_text):                 # 下一段是编号标题
        return False
    return True


def postprocess(paras, first_page):
    out = []
    for p in paras:
        prev = out[-1] if out else None
        if (prev and prev["kind"] == "para" and p["kind"] == "para" and continues(prev["text"], p["text"])
                and p["page"] - prev["page"] <= 1):
            a, b = prev["text"], p["text"]
            if a.endswith("-") and b[:1].islower():
                prev["text"] = a[:-1] + b
            else:
                prev["text"] = a + " " + b
            prev["page"] = p["page"]
            continue
        out.append(p)
    # 标题/作者块:第一页上、位于首个节标题之前的长"段落"(含作者单位或邮箱)挪到最前
    title_like = [q for q in out if q["page"] == first_page and q["kind"] == "para"
                  and ("@" in q["text"] or re.search(r"\b(University|Institute|Research|Laborator|Lab)\b", q["text"]))
                  and not re.search(r"[.!?] [A-Z][a-z]+ [a-z]+ [a-z]+ [a-z]+ [a-z]+ [a-z]+ [a-z]+ [a-z]+ [a-z]+", q["text"])]
    for q in title_like:
        out.remove(q)
        q["kind"] = "meta"
        out.insert(0, q)
    for i, q in enumerate(out):
        q["idx"] = i + 1
    return out


def main():
    only = sys.argv[1] if len(sys.argv) > 1 else None
    DST.mkdir(parents=True, exist_ok=True)
    tot = 0
    for stem in BATCH2:
        pdf = next(SRC.rglob(stem + ".pdf"), None)
        if pdf is None:
            print(f"找不到 {stem}.pdf")
            continue
        if only and only not in pdf.stem:
            continue
        paras, npages, p0, p1 = split_paper(pdf)
        paras = postprocess(paras, p0)
        body = [p for p in paras if p["kind"] == "para"]
        heads = [p for p in paras if p["kind"] == "heading"]
        notes = [p for p in paras if p["kind"] == "footnote"]
        words = sum(len(p["text"].split()) for p in body)
        avg = words // max(len(body), 1)
        tot += words
        (DST / f"{pdf.stem}.paras.json").write_text(
            json.dumps({"slug": pdf.stem, "pdf_pages": npages, "body_pages": [p0, p1], "words": words,
                        "paras": paras}, ensure_ascii=False, indent=0), encoding="utf-8")
        print(f"{pdf.stem[:46]:<48} 正文{p0:>2}-{p1:<3}页 段落{len(body):>3} 标题{len(heads):>2} 脚注{len(notes):>2} {words:>6}词 均{avg:>3}词/段")
    print(f"\n正文合计 {tot} 词")


if __name__ == "__main__":
    main()
