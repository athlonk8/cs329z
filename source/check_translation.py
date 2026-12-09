#!/usr/bin/env python3
"""发布前把关:对照页(::: en 英文块 + 中文段落)里的数字,中英文两边是不是一致。
译者守则要求数字与原文严格一致;这里专查「抄错一位」这一类——英文里有、中文里没有的数,和中文里某个英文没有的数,
去掉小数点以后数字相同(5.72 ↔ 5.27)、只差一位(59.9 ↔ 59.6;71 ↔ 17)、或只差 10 的整数倍(9M ↔ 900 万这种
写法不同但等价的已经换算过,不会报)。时刻(5 p.m. ↔ 17 点)、万 / 亿换算、百分号、章节号与图表编号都不算。

查不出来的:整段漏译的数、两边差得比较远的错数(71 ↔ 45)——这类只能靠人工对读。
用法:python3 check_translation.py [文件关键词 ...]      默认查 content/bilingual/ 下全部对照页
有疑似的地方逐条列出来,退出码为 1;一条都没有时退出码为 0。"""
import collections
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).parent
PAGES = ROOT / "content" / "bilingual"
# 数字:前面不能紧贴字母、数字、点、斜杠或连字符(排除 GPT-4.1、gpt-3.5-turbo-0613、AIME-2025 这类型号与版本号);
# 后面不能紧贴字母、「-字母」(3-stage、1-to-1)或再接小数(排除 2.20GHz 后半截这类半截数)。紧跟的英文单词当单位看
NUM = re.compile(r"(?<![\w./-])(\d[\d,]*(?:\.\d+)?) ?([A-Za-z]+|余?[万亿千百]|%)?(?![A-Za-z0-9]-?[A-Za-z]|[A-Za-z0-9]|\.\d)")
MULT = {"k": 1e3, "m": 1e6, "b": 1e9, "thousand": 1e3, "million": 1e6, "billion": 1e9, "percent": 1,
        "千": 1e3, "万": 1e4, "亿": 1e8, "余万": 1e4, "余亿": 1e8, "%": 1}             # 110 余万 = 110 万(「余」只是多出零头)
YEAR = re.compile(r"(19|20)\d{2}")
CLOCK = [(re.compile(r"\b(\d{1,2}):(\d{2}) ?([ap])\.?m\.?"),
          lambda m: f"{int(m.group(1)) % 12 + (12 if m.group(3) == 'p' else 0)}:{m.group(2)}"),
         (re.compile(r"\b(\d{1,2}) ?([ap])\.?m\.?\b"),
          lambda m: str(int(m.group(1)) % 12 + (12 if m.group(2) == 'p' else 0))),
         (re.compile(r"(\d+)h (\d+)m\b"), lambda m: f"{m.group(1)}h {m.group(2)}min"),   # 4h 32m:这里的 m 是分钟不是百万
         # 中文「下午 6 点」「晚上 10 点」换成 24 小时制;「中午 12 点」「上午 10 点」不动
         (re.compile(r"(下午|晚上|傍晚|午后|晚间)\s*(\d{1,2})(?=\s*[点时:：])"),
          lambda m: f"{m.group(1)}{int(m.group(2)) % 12 + 12}")]
REF = re.compile(r"\b(?:Tables?|Figures?|Fig\.|Sections?|Appendix|Equations?|Eq\.|Chapters?)\s+S?\d+(?:\.\d+)*"
                 r"(?:\s*(?:and|&)\s*S?\d+(?:\.\d+)*)*"                  # Figures 10 and 11
                 r"|第\s*[\d一二三四五六七八九十]+|[图表式节章附录]\s*\d+(?:\.\d+)*(?:\s*[、与和及–-]\s*\d+(?:\.\d+)*)*")
RANGE = re.compile(r"(?<=[\d%])\s*-\s*(?=\d)")            # 两个数之间的连字符是范围(5.27-5.72),不是型号的一部分


def strip_noise(t):
    """公式、代码、链接、引文编号、章节号与图表编号里的数字不比。"""
    t = re.sub(r"```.*?```", " ", t, flags=re.S)
    t = re.sub(r"`[^`]*`", " ", t)
    t = re.sub(r"\$\$.*?\$\$|\\\$[^$\\]*(?:\\.[^$\\]*)*\$|\$[^$\n]*\$", " MATH ", t)
    t = re.sub(r"https?://\S+|www\.\S+|[\w.+-]+@[\w-]+\.\w+", " ", t)
    t = re.sub(r"\[[\d,\s–\-]+\]", " ", t)
    t = re.sub(r"arXiv:\s*[\d.]+|10\.\d{4,}/\S+", " ", t)
    t = re.sub(r"^#{1,6} .*$", " ", t, flags=re.M)
    t = REF.sub(" ", t)
    t = re.sub(r"\b(19|20)\d{2}[a-z]\b", " ", t)            # 引用里的 2023a、2024b
    for rx, rep in CLOCK:
        t = rx.sub(rep, t)
    return RANGE.sub("–", t)


def numbers(t):
    """→ [(起始位置, 结束位置, 换算后的数值, 原文写法)],年份不算。"""
    out = []
    for m in NUM.finditer(t):
        num, unit = m.group(1), (m.group(2) or "").lower()
        if unit == "" and "," not in num and YEAR.fullmatch(num):     # 光秃秃的 1900–2099 当年份;带千分位的(1,969)不是
            continue
        # 换算后取 9 位有效数字:4.06 × 1e8 和 406 × 1e6 在浮点里差一个舍入误差,不能当成两个数
        out.append((m.start(), m.end(), float(f"{float(num.replace(',', '')) * MULT.get(unit, 1):.9g}"), num + (m.group(2) or "")))
    return out


def digits(v):
    """数值的有效数字(去掉小数点和前导零):0.002 和 2 都记作 '2'。"""
    s = repr(round(v, 6))
    if "." in s:
        s = s.rstrip("0").rstrip(".")
    return s.replace(".", "").lstrip("0") or "0"


def near(a, b):
    """两个数像不像「抄错了一位」:返回说明文字,不像返回空串。"""
    da, db = digits(a), digits(b)
    if len(da) < 2 or len(db) < 2 or a == b:           # 只有一位有效数字的不值得比:时刻、编号的换算太多,一比一个误报
        return ""
    ratio = a / b if a > 0 and b > 0 else 0
    if not 0.05 <= ratio <= 20:
        return ""                                         # 数量级都不同的两个数(0.16 与 14)不是「抄错一位」
    if sorted(da) == sorted(db):
        return "数字相同、位置不同"
    if len(da) == len(db) and sum(x != y for x, y in zip(da, db)) == 1:
        return "有一位不同"
    if abs(len(da) - len(db)) == 1:
        s, l = (da, db) if len(da) < len(db) else (db, da)
        if any(l[:i] + l[i + 1:] == s for i in range(len(l))):
            return "多一位 / 少一位"
    if a > 0 and b > 0:
        r = a / b
        while r >= 10:
            r /= 10
        while r < 0.1:
            r *= 10
        if abs(r - 1) < 1e-9:
            return "差 10 的整数倍"
    return ""


def audit(f):
    """→ (疑似列表, [对照块数, 两边对上的数, 英文独有的数, 中文独有的数])"""
    parts = re.split(r"^::: en\n(.*?)\n:::\s*$", f.read_text(encoding="utf-8"), flags=re.S | re.M)
    flags = []
    stat = [0, 0, 0, 0]
    for i in range(1, len(parts) - 1, 2):
        en, zh = strip_noise(parts[i]), strip_noise(parts[i + 1])
        E, Z = numbers(en), numbers(zh)
        zv, ev = collections.Counter(t[2] for t in Z), collections.Counter(t[2] for t in E)
        e_more, z_more = ev - zv, zv - ev                 # 按出现次数比:英文出现两次、中文只有一次,少的那次算「英文独有」
        e_uniq, z_uniq = {}, {}
        for t in E:
            if e_more[t[2]]:
                e_uniq.setdefault(t[2], t)
        for t in Z:
            if z_more[t[2]]:
                z_uniq.setdefault(t[2], t)
        stat[0] += 1
        stat[1] += sum((ev & zv).values())
        stat[2] += len(e_uniq)
        stat[3] += len(z_uniq)
        span = min(len(en), len(zh))                      # 译文与原文的段落顺序一致:一个数在段落里的相对位置,两边应该差不多
        slack = max(0.35, 80 / max(span, 1))              # 短段落里一个词的出入就是很大的相对位置差,放宽到约 80 个字符
        for a in e_uniq.values():
            for b in z_uniq.values():
                if abs(a[0] / max(len(en), 1) - b[0] / max(span, 1)) > slack:
                    continue                               # 相对位置差得远的两个数不配成一对(中文段落后面常接着译者补的图表)
                why = near(a[2], b[2])
                if why:
                    flags.append((why, f"{a[3]} = {a[2]:g}", en[max(0, a[0] - 30):a[1] + 14],
                                  f"{b[3]} = {b[2]:g}", zh[max(0, b[0] - 30):b[1] + 14]))
    return flags, stat


def main():
    keys = sys.argv[1:]
    files = [f for f in sorted(PAGES.glob("*.md")) if not keys or any(k in f.name for k in keys)]
    if not files:
        sys.exit(f"没有找到对照页({PAGES if not keys else '文件名里没有 ' + ' / '.join(keys)})")
    total, stat = 0, [0, 0, 0, 0]
    for f in files:
        flags, st = audit(f)
        total += len(flags)
        stat = [a + b for a, b in zip(stat, st)]
        for why, av, e, bv, z in flags:
            print(f"  {f.name}:【{why}】\n      英文 {av}  …{e.replace(chr(10), ' ')}…\n      中文 {bv}  …{z.replace(chr(10), ' ')}…")
    print(f"译文数字检查:{len(files)} 篇对照页,{stat[0]} 个对照块,两边对上的数 {stat[1]} 个"
          f"(英文独有 {stat[2]} 个、中文独有 {stat[3]} 个,多为时刻与单位换算、译者补充的数据),疑似抄错一位的 {total} 处")
    if total:
        sys.exit(1)


if __name__ == "__main__":
    main()
