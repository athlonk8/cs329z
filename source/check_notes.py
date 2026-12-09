#!/usr/bin/env python3
"""发布前把关:讲义里带页码的说法,其中的数字和小节标题里的英文关键词,是否真的出现在所指页(或相邻页)
的幻灯片文字里。页码引错、数字抄错,在这里能筛出大半;筛出来的条目还需要人工看一眼原页——
读图得到的数(柱状图、散点图)、讲义自己算出来的数(差值、倍数),文字层里本来就没有。

用法:python3 check_notes.py [lectureNN ...] [--ocr <目录>] [--sections]
  默认检查 content/lectures/ 下全部讲义;需要 poppler 的 pdftotext。
  --ocr <目录>:每讲一份文字识别结果(<讲次>.txt,页与页之间用「======== 第 N 页 =======」分隔),
  用来补上图表里的数字(macOS 可以用 Vision 自己识别,其他系统用任一 OCR 工具均可)。
  --sections:连没写页码的句子也核——按所在小节标题的页码范围(不超过 14 页)去找。

输出的几类:
  A 对不上:所指页与相邻页的文字里都找不到这个数
  B 差一页:只在相邻页出现,页码可能引偏了一页
  C 读图页:所指页文字很少,数字只能来自图,这里不判定
  H 标题:小节标题里的英文关键词不在标题标注的页码范围内
  W 小节范围对不上(--sections):没写页码的句子里的数字,不在所在小节的任何一页上"""
import pathlib
import re
import shutil
import subprocess
import sys

ROOT = pathlib.Path(__file__).parent
NOTES = ROOT / "content" / "lectures"
SLIDES = next((d for d in (ROOT / "slides", ROOT.parent / "slides") if d.is_dir()), ROOT / "slides")   # 源码目录里没有 slides/ 时用上一级的
REF = re.compile(r"(?<![A-Za-z0-9])p(\d{1,3})(?:\s*[–\-—~]\s*p?(\d{1,3}))?")
NUM = re.compile(r"(?<![\w.])(\d[\d,]*(?:\.\d+)?)(?![\w])")
SKIP_NUM = re.compile(r"^(19|20)\d{2}$")
BOILER = re.compile(r"CS329Z:\s*Engineering AI Agents|Image Credit|Stanford University|^\d{1,3}$", re.I)
SEC_SKIP = re.compile(r"知识体系|自测|学习目标|附录|致谢|延伸阅读")
MAX_SEC = 14
STOP = set("the and for with from into over under that this with without using via per not non you your are was were have has "
           "how why what when which their its can will would should about more most less least than then also only some other "
           "such very much many both each every all any one two three four five six seven eight nine ten new old next first "
           "last part example examples case cases note notes step stage session lecture guest student students model models "
           "agent agents tool tools task tasks".split())


def norm(s):
    for a, b in (("\ufb01", "fi"), ("\ufb02", "fl"), ("\ufb00", "ff"), ("\ufb03", "ffi"), ("\ufb04", "ffl")):
        s = s.replace(a, b)
    return re.sub(r"[\s,，·]", "", s).lower()


class Pages:
    """一讲的每页文字 = PDF 文字层(pdftotext,按换页符切分)+ 可选的文字识别结果。"""

    def __init__(self, key, ocr_dir):
        pdf = SLIDES / f"{key}.pdf"
        self.layer = {}
        if pdf.exists():
            raw = subprocess.run(["pdftotext", str(pdf), "-"], capture_output=True, text=True).stdout
            for i, page in enumerate(raw.split("\f"), 1):
                self.layer[i] = "\n".join(l for l in page.split("\n") if l.strip() and not BOILER.search(l.strip()))
        self.ocr = {}
        f = ocr_dir / f"{key}.txt" if ocr_dir else None
        if f and f.exists():
            cur = None
            for l in f.read_text(encoding="utf-8").split("\n"):
                m = re.match(r"======== 第 (\d+) 页 ========", l)
                if m:
                    cur = int(m.group(1)); self.ocr[cur] = []
                elif cur is not None and l.strip():
                    self.ocr[cur].append(l)
            self.ocr = {k: "\n".join(v) for k, v in self.ocr.items()}

    def text(self, n):
        return self.layer.get(n, "") + "\n" + self.ocr.get(n, "")


def counted(chunk, m):
    """这个数字要不要核对:年份、页码引用自身、日期与讲次编号、型号名里的数字(GPT-4.1、Opus 4.5、35B)、
    参考文献编号([20](…))都不算。"""
    num, pos = m.group(1), m.start()
    if SKIP_NUM.match(num) or any(r.start() <= pos < r.end() for r in REF.finditer(chunk)):
        return False
    before, after = chunk[:pos], chunk[pos + len(num):]
    if re.search(r"[年月日号讲节步版届]$|第\s*$", before) or re.match(r"\s*[年月日号]", after):
        return False
    if re.search(r"(?:[A-Za-z0-9][\-–]?|[A-Z][a-z]+\s)$", before) or re.match(r"[A-Za-z]|[\-–][A-Z0-9]", after):
        return False
    if re.search(r"\[\s*$", before) and re.match(r"\s*\]\s*\(", after):
        return False
    return True


def strip_fences(lines):
    inside = False
    for l in lines:
        if l.startswith("```"):
            inside = not inside
            continue
        yield (not inside), l


def audit(key, ocr_dir, wide):
    text = (NOTES / f"{key}.md").read_text(encoding="utf-8")
    text = re.sub(r"^---.*?\n---\n", "", text, count=1, flags=re.S)
    text = "\n".join(l for keep, l in strip_fences(text.split("\n")) if keep)   # 代码块不核,行内的 ``` 不算围栏
    pages = Pages(key, ocr_dir)
    A, B, C, H, W = [], [], [], [], []
    total = read_from_fig = in_sec = 0
    cur, sec_hay = None, ""
    prev, prev_ln = None, -99                                   # 上一个页码引用:表格、列表往往紧跟着「结果(p51)」那句
    for ln, line in enumerate(text.split("\n"), 1):
        clean = re.sub(r"`[^`]*`|\$\$.*?\$\$|\$[^$\n]*\$|<[^>]+>", " ", line)
        if re.match(r"#{2,4} ", line):
            head = re.match(r"#{2,4} (.+)", line).group(1)
            span = set()
            for r in REF.finditer(head):
                a, b = int(r.group(1)), int(r.group(2) or r.group(1))
                span.update(range(a, max(a, b) + 1))
            title = REF.sub(" ", head)
            toks = [w.lower() for w in re.findall(r"[A-Za-z][A-Za-z0-9\-]{2,}", title) if w.lower() not in STOP]
            if toks and span:
                hay = norm("".join(pages.text(n) for n in sorted(span)[:31]))
                if not any(norm(w.strip("-")) in hay for w in toks):
                    shown = ",".join(f"p{r.group(1)}" + (f"–{r.group(2)}" if r.group(2) else "") for r in REF.finditer(head))
                    H.append((title[:34], shown, toks[:4]))
            skipped = bool(SEC_SKIP.search(title))               # 知识体系、自测题里的数字是回顾前文的,不核
            cur = sorted(span) if wide and 0 < len(span) <= MAX_SEC and not skipped else None
            sec_hay = norm("".join(pages.text(n) for n in cur)) if cur else ""
            prev, prev_ln = (sorted(span)[:13], ln) if span and not skipped else (None, -99)
            continue
        for chunk in re.split(r"[。;;!?]", clean):
            refs = [(m.start(), int(m.group(1)), int(m.group(2) or m.group(1))) for m in REF.finditer(chunk)]
            if not refs:
                near = cur or (prev if wide and ln - prev_ln <= 8 else None)
                if near and "本站补充" not in chunk:
                    hay = sec_hay if cur else norm("".join(pages.text(n) for n in near))
                    for m in NUM.finditer(chunk):
                        if not counted(chunk, m):
                            continue
                        in_sec += 1
                        if norm(m.group(1)) not in hay:
                            ctx = chunk[max(0, m.start() - 34):m.start() + len(m.group(1)) + 10].replace("\n", " ")
                            W.append((near[0], near[-1], m.group(1), ctx))
                continue
            if not skipped:
                prev, prev_ln = [n for _, a, b in refs[:1] for n in range(a, min(b, a + 12) + 1)], ln
            for m in NUM.finditer(chunk):
                if not counted(chunk, m):
                    continue
                num, pos = m.group(1), m.start()
                near = min(refs, key=lambda r: min(abs(r[0] - pos), abs(r[0] + 3 - pos)))[0]
                span = sorted({n for r0, a, b in refs if abs(r0 - near) <= 9 for n in range(a, min(b, a + 12) + 1)})
                a, b = span[0], span[-1]                    # 「(p72、p76)」这种并列引用合在一起算
                total += 1
                if norm(num) in norm("".join(pages.text(n) for n in span)):
                    continue
                ctx = chunk[max(0, pos - 34):pos + len(num) + 10].replace("\n", " ")
                if all(len(norm(pages.text(n))) < 110 for n in span):
                    C.append((a, b, num, ctx)); read_from_fig += 1
                elif norm(num) in norm(pages.text(a - 1) + pages.text(b + 1)):
                    B.append((a, b, num, ctx))
                else:
                    A.append((a, b, num, ctx))
    return total, read_from_fig, in_sec, A, B, C, H, W


def main():
    ocr_dir, keys, wide = None, [], False
    it = iter(sys.argv[1:])
    for a in it:
        if a == "--ocr":
            ocr_dir = pathlib.Path(next(it))
        elif a == "--sections":
            wide = True
        else:
            keys.append(a)
    keys = keys or sorted(p.stem for p in NOTES.glob("lecture*.md"))
    if not shutil.which("pdftotext"):
        sys.exit("NOTE: 未找到 pdftotext(poppler),讲义引用检查已跳过")
    gt = gf = gs = ga = gb = gc = gh = gw = 0
    for key in keys:
        if not (SLIDES / f"{key}.pdf").exists():
            print(f"=== {key}:没有 slides/{key}.pdf,跳过"); continue
        total, fig, in_sec, A, B, C, H, W = audit(key, ocr_dir, wide)
        gt, gf, gs, ga, gb, gc, gh, gw = gt + total, gf + fig, gs + in_sec, ga + len(A), gb + len(B), gc + len(C), gh + len(H), gw + len(W)
        print(f"=== {key}:带页码的数字 {total} 个,其中读图页 {fig} 个 | 对不上 {len(A)} | 差一页 {len(B)} | 读图页待核 {len(C)} | 标题关键词不在范围内 {len(H)}"
              + (f" | 没写页码的数字 {in_sec} 个,小节范围内对不上 {len(W)}" if wide else ""))
        for tag, lst in (("A", A), ("B", B)):
            for a, b, num, ctx in lst[:60]:
                pg = f"p{a}" if a == b else f"p{a}–{b}"
                print(f"  {tag} {pg:>8} [{num}] …{ctx}…")
        if C:
            print(f"  C 读图页(需看原页核对):{sorted({a for a, _, _, _ in C})[:30]}")
        for h, pg, toks in H:
            print(f"  H 标题「{h}」{pg} 关键词 {toks} 不在该页范围的文字里")
        for a, b, num, ctx in W[:80]:
            print(f"  W {f'p{a}' if a == b else f'p{a}–{b}':>8} [{num}] …{ctx}…")
    print(f"讲义检查:{len(keys)} 讲,带页码的数字 {gt} 个(读图页 {gf} 个)| 对不上 {ga} | 差一页 {gb} | 读图页待核 {gc} | 标题关键词不在范围内 {gh}"
          + (f" | 没写页码的数字 {gs} 个,小节范围内对不上 {gw}" if wide else ""))
    print("A / B / H / W 各条需对照原页人工核对;全部为 0 也只说明文字层能核的都核过了,读图页的数字仍以逐页目检为准。")


if __name__ == "__main__":
    main()
