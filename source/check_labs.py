#!/usr/bin/env python3
"""发布前把关:配套实验是不是真的「零依赖、固定种子、README 里贴的输出就是实际输出」。
对 labs/ 下每个实验:把脚本拷到一个空的临时目录跑两遍(不读原目录,免得 __pycache__ 之类的残留帮忙),
看三件事——两遍输出是否逐字相同、README「运行输出」里的每一行是否真的出现在输出里、
脚本顶部 import 是否全都来自标准库(缩进在函数或 try 里的算可选依赖,不算)。顺带核一下 README 里「一个 N 行的脚本」的行数。
一个实验目录里可以有多个脚本(如 Level 2 的 *_llm.py):README 里每个「…输出…」小节的代码块,算在它前面最近的一条
`python3 某脚本.py` 命令名下的那个脚本头上。运行时清掉 CS329Z_ 开头的环境变量,Level 2 脚本始终连它自带的本地假接口。

用法:python3 check_labs.py [lectureNN ...]
  默认检查 labs/ 下全部实验;全部通过时退出码为 0,否则为 1(可以放在发布之前当闸门)。
README 里用「...」「……」表示的省略行不算输出,不核对。"""
import os
import pathlib
import re
import shutil
import subprocess
import sys
import tempfile

ROOT = pathlib.Path(__file__).parent
LABS = ROOT / "labs"
ELISION = re.compile(r"^\s*(?:\.{3,}|…+)")                 # README 里手写的省略标记
STD = set(getattr(sys, "stdlib_module_names", ())) or None


def norm(line):
    return re.sub(r"\s+", " ", line).strip()


def run(scripts):
    """在空的临时目录里把脚本各跑一遍,返回 {脚本: (退出码, 标准输出+标准错误)}。"""
    out = {}
    with tempfile.TemporaryDirectory() as tmp:
        for s in scripts:
            shutil.copy(s, pathlib.Path(tmp) / s.name)
        for s in scripts:
            env = {k: v for k, v in os.environ.items() if not k.startswith("CS329Z_")}   # 不让本机的真实接口设置混进来
            r = subprocess.run([sys.executable, "-I", s.name], cwd=tmp, capture_output=True, text=True, timeout=600, env=env)
            out[s.name] = (r.returncode, r.stdout, r.stderr)
    return out


HEAD_OUT = re.compile(r"^#{2,3} ([^\n]*输出[^\n]*)\n+```[^\n]*\n(.*?)^```", re.S | re.M)

def readme_blocks(md):
    """README 里每个「…输出…」小节的代码块,按它前面最近的一条 `python3 某脚本.py` 归到那个脚本名下。
    → {脚本名: 代码块};一个输出块都找不到时,退而取最长的非命令代码块(不指定脚本名)。"""
    out = {}
    for m in HEAD_OUT.finditer(md):
        cmd = re.findall(r"python3\s+([\w.]+\.py)", md[:m.start()])
        if cmd:
            out.setdefault(cmd[-1], m.group(2))
    if out:
        return out
    blocks = [b for b in re.findall(r"^```[^\n]*\n(.*?)^```", md, flags=re.S | re.M) if not b.startswith("python3 ")]
    return {None: max(blocks, key=len)} if blocks else {}


def audit(key):
    d = LABS / key
    md = (d / "README.md").read_text(encoding="utf-8")
    problems = []
    scripts = sorted(d.glob("*.py"))
    if not scripts:
        return problems
    first, second = run(scripts), run(scripts)
    blocks = readme_blocks(md)
    for s in scripts:
        block = blocks.get(s.name, blocks.get(None) if len(scripts) == 1 else None)
        rc, out, err = first[s.name]
        if rc or err.strip():
            problems.append(f"{s.name}: 退出码 {rc},标准错误 {len(err)} 字")
        if (out, err) != second[s.name][1:]:
            problems.append(f"{s.name}: 两遍输出不一致(种子没固定,或依赖了时间/路径/字典顺序)")
        lines = out.splitlines()
        shown = [l for l in (block or "").splitlines() if l.strip() and not ELISION.match(l)]
        pos, missing = 0, []
        for l in shown:                                      # README 的行要按顺序出现在实际输出里
            hit = next((i for i in range(pos, len(lines)) if norm(lines[i]) == norm(l)), None)
            if hit is None:
                missing.append(l)
            else:
                pos = hit + 1
        for l in missing[:6]:
            problems.append(f"README 里有、实际输出里没有或顺序不同:{l.strip()[:60]}")
        if not shown:
            problems.append(f"README 里没找到 {s.name} 对应的「输出」代码块")
        src = s.read_text(encoding="utf-8").splitlines()
        for n, name in re.findall(r"一个\s*(\d+)\s*行的脚本\s*`([\w.]+\.py)`", md):
            if name == s.name and int(n) != len(src):
                problems.append(f"README 说 {name} 有 {n} 行,实际 {len(src)} 行")
        if STD:                                               # 只看顶格的 import;缩进在函数或 try 里的算可选依赖
            for m in re.finditer(r"^(?:import|from)\s+([A-Za-z_]\w*)", "\n".join(src), flags=re.M):
                if m.group(1) not in STD and m.group(1) != s.stem:
                    problems.append(f"{s.name}: 顶部 import 了非标准库的 {m.group(1)}")
    return problems


def main():
    keys = sys.argv[1:] or sorted(p.name for p in LABS.iterdir() if p.is_dir() and (p / "README.md").exists())
    bad = 0
    for key in keys:
        if not (LABS / key).is_dir():
            print(f"=== {key}:没有 labs/{key},跳过"); continue
        problems = audit(key)
        bad += len(problems)
        print(f"=== {key}:{'通过' if not problems else f'{len(problems)} 处问题'}")
        for p in problems:
            print("  ", p)
    print(f"实验检查:{len(keys)} 个实验,问题 {bad} 处")
    if bad:
        sys.exit(1)


if __name__ == "__main__":
    main()
