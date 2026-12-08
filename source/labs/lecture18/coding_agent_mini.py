#!/usr/bin/env python3
"""第十八讲(Coding & Software Agents)配套小实验:零依赖把「评测」与「脚手架」做一遍。

对应官方讲义 lecture18.pdf 的几块内容(页码均指该 PDF):
  -【1】遗传编程循环:打分 → 保留最好 → 交换部件并微调 → 重复   —— 讲义 p16–18
  -【2】代码相似度不重要:BLEU 高低 vs. 单元测试成败             —— 讲义 p25、p29
  -【3】pass@k:无偏估计量 vs. 有偏的连乘近似                    —— 讲义 p33
  -【4】单轮 vs. 多轮执行反馈(InterCode 的两条路)              —— 讲义 p38–40
  -【5】搜索命令的 LM-centric 设计:逐条翻页 vs. 单次汇总        —— 讲义 p58–59
  -【6】上下文管理:删错误动作、折叠旧观察                       —— 讲义 p60

运行:  python3 coding_agent_mini.py
只用 Python 标准库;不联网、不调用任何模型。所有「智能体」都是手写规则,
用来模拟「模型在这样的环境下会怎么表现」,不是真模型。
"""
import math
import random
import re
from collections import Counter

random.seed(18)                                # 固定种子,输出可复现

# ═══════════════【1】遗传编程:打分 → 保留最好 → 交换部件并微调 → 重复(p16–18)═══════════════
# 讲义 p18 的例子:用示例 1→2、2→5、3→10 找程序;父代交换子树得到子代 x·x + 1(3/3 全对)。
EXAMPLES = {1: 2, 2: 5, 3: 10}


def ev(t, x):
    if t == "var":
        return x
    if t[0] == "const":
        return t[1]
    a, b = ev(t[1], x), ev(t[2], x)
    return a + b if t[0] == "+" else a * b


def render(t):
    if t == "var":
        return "x"
    if t[0] == "const":
        return str(t[1])
    return f"({render(t[1])} {t[0]} {render(t[2])})"


def fit(t):
    return sum(1 for x, y in EXAMPLES.items() if ev(t, x) == y)


def rand_tree(d=3):
    if d == 0 or random.random() < 0.3:
        return "var" if random.random() < 0.6 else ("const", random.randint(1, 3))
    return (random.choice("++*"), rand_tree(d - 1), rand_tree(d - 1))


def sub_paths(t, base=()):
    yield base
    if t != "var" and t[0] != "const":
        yield from sub_paths(t[1], base + (1,))
        yield from sub_paths(t[2], base + (2,))


def at(t, path):
    for s in path:
        t = t[s]
    return t


def graft(t, path, new):
    if not path:
        return new
    c = list(t)
    c[path[0]] = graft(c[path[0]], path[1:], new)
    return tuple(c)


def mutate(t):
    """微调:换成变量 / 改一个常量 / 换一个运算符,三选一。"""
    paths = list(sub_paths(t))
    r = random.random()
    if r < 0.4:
        return graft(t, random.choice(paths), "var")
    if r < 0.7:
        return graft(t, random.choice(paths), ("const", random.randint(1, 3)))
    path = random.choice(paths)
    cur = at(t, path)
    if cur != "var" and cur[0] != "const":
        return graft(t, path, ("+" if cur[0] == "*" else "*", cur[1], cur[2]))
    return graft(t, random.choice(paths), ("const", random.randint(1, 3)))


def gp_demo():
    print("\n【1】遗传编程循环(讲义 p18 的例子)")
    p1 = ("+", ("*", "var", "var"), "var")     # x*x + x
    p2 = ("+", "var", ("const", 1))            # x + 1
    child = graft(p1, (2,), at(p2, (2,)))      # 把 p2 的常量 1 换进 p1 的第二棵子树
    for name, t in (("父代 1", p1), ("父代 2", p2), ("子代", child)):
        marks = "".join("✓" if ev(t, x) == y else "✗" for x, y in EXAMPLES.items())
        print(f"  {name}: {render(t):<14} 逐例对错 {marks}  ({fit(t)}/3)")
    print("  循环:打分 → 保留最好的 → 交换部件并微调 → 重复")
    pop = [rand_tree() for _ in range(40)]
    for gen in range(1, 101):
        pop.sort(key=fit, reverse=True)
        if fit(pop[0]) == 3:
            print(f"  随机初始化的 40 棵表达式树,第 {gen} 代出现 3/3 全对的程序: {render(pop[0])}")
            break
        kids = []
        while len(kids) < 37:
            pa, pb = random.sample(pop[:12], 2)
            t = graft(pa, random.choice(list(sub_paths(pa))),
                      at(pb, random.choice(list(sub_paths(pb)))))
            kids.append(mutate(t) if random.random() < 0.6 else t)
        pop = pop[:3] + kids
    print("  结论:示例好给,程序靠搜索——归纳式综合就这么跑(讲义 p15 的『may overfit』另说)。")


# ═══════════════【2】代码相似度不重要:BLEU 高低 vs. 单元测试成败(p25、p29)═══════════════
REF = """def factorial(n):
    result = 1
    for i in range(2, n + 1):
        result *= i
    return result"""
CAND_A = """def factorial(n):
    if n <= 1:
        return 1
    return n * factorial(n - 1)"""          # 递归式:长得完全不同
CAND_B = """def factorial(n):
    result = 1
    for i in range(2, n):
        result *= i
    return result"""                         # 照抄参考实现,只差一行边界


def toks(code):
    return re.findall(r"[A-Za-z_]+|\d+", code)


def ngram_prec(cand, ref, n):
    cn = Counter(tuple(cand[i:i + n]) for i in range(len(cand) - n + 1))
    rn = Counter(tuple(ref[i:i + n]) for i in range(len(ref) - n + 1))
    total = max(sum(cn.values()), 1)
    return sum(min(c, rn.get(g, 0)) for g, c in cn.items()) / total


def bleu(cand, ref, n_max=4):
    """简化版 BLEU:单词 n-gram 的截断精度几何平均 × 简短惩罚(讲义 p25 的 N-Gram Match 部分)。"""
    c, r = toks(cand), toks(ref)
    ps = [max(ngram_prec(c, r, n), 1e-9) for n in range(1, n_max + 1)]
    bp = min(1.0, math.exp(1 - len(r) / max(len(c), 1)))
    return bp * math.exp(sum(math.log(p) for p in ps) / n_max)


def bleu_demo():
    print("\n【2】代码相似度不重要:BLEU 高低 vs. 单元测试成败(p29)")

    def rec(n):                                # 候选 A:递归式,就是 CAND_A
        return 1 if n <= 1 else n * rec(n - 1)

    def off(n):                                # 候选 B:照抄参考实现,只把 range(2, n+1) 写成 range(2, n)
        result = 1
        for i in range(2, n):
            result *= i
        return result

    for name, code, fn in (("候选 A(递归)", CAND_A, rec), ("候选 B(差一行)", CAND_B, off)):
        got = fn(5)
        verdict = "PASS" if got == 120 else f"FAIL(得到 {got},期望 120)"
        print(f"  {name}: BLEU = {bleu(code, REF) * 100:5.1f}   运行测试 factorial(5) → {verdict}")
    print("  结论:和参考实现长得最像的 B 分数最高,却是唯一算错的;执行才是金标准。")


# ═══════════════【3】pass@k:无偏估计量 vs. 有偏近似(p33)═══════════════
def passk_demo():
    print("\n【3】pass@k:无偏估计量 vs. 有偏近似(p33)")
    n_prob, n_samp = 164, 200                 # HumanEval 的题数;论文取 n = 200
    p_true = [min(max(random.betavariate(0.8, 3.2), 0.01), 0.95) for _ in range(n_prob)]
    c = [sum(random.random() < p for _ in range(n_samp)) for p in p_true]

    def unbiased(k, stable):
        s = 0.0
        for ci in c:
            if stable:                        # 逐项连乘 (n−c−i)/(n−i):数值稳定、无偏
                prod = 1.0
                for i in range(k):
                    prod *= (n_samp - ci - i) / (n_samp - i)
                s += 1.0 - prod
            else:                             # 1 − C(n−c,k)/C(n,k)
                s += 1.0 - math.comb(n_samp - ci, k) / math.comb(n_samp, k)
        return s / n_prob

    def biased(k):                            # 1 − (1−p̂)^k,讲义脚注:有偏
        return sum(1.0 - (1.0 - ci / n_samp) ** k for ci in c) / n_prob

    truth = lambda k: sum(1.0 - (1.0 - p) ** k for p in p_true) / n_prob
    print(f"  模拟 {n_prob} 道题,每题采 {n_samp} 个样本(种子 18)")
    print(f"  {'k':>4}  无偏(组合数)  无偏(连乘)   有偏 1−(1−p̂)^k   真值")
    for k in (1, 10, 100):
        print(f"  {k:>4}      {unbiased(k, False):7.4f}      {unbiased(k, True):7.4f}"
              f"      {biased(k):7.4f}    {truth(k):7.4f}")
    print("  结论:两种无偏算法几乎一致;k 越大,有偏近似离真值越远。")


# ═══════════════【4】单轮 vs. 多轮执行反馈:InterCode 的两条路(p38–40)═══════════════
def make_task():
    """生成一棵假的文件树,任务:把 testbed 下所有 .txt(含子目录)合并成一个文件。"""
    paths = ["testbed/notes.txt", "testbed/hello.txt", "testbed/README.md", "testbed/setup.cfg"]
    for d in range(random.randint(1, 3)):
        for f in range(random.randint(2, 4)):
            paths.append(f"testbed/dir{d + 1}/file{f + 1}.txt")
        if random.random() < 0.6:             # 二层嵌套:单轮策略会漏掉这里
            paths.append(f"testbed/dir{d + 1}/deep/file1.txt")
    return sorted(paths)


def intercode_demo():
    print("\n【4】单轮 vs. 多轮执行反馈:InterCode 的两条路(p38–40)")
    n_tasks, win_s, win_m, turns_m = 24, 0, 0, 0
    for _ in range(n_tasks):
        paths = make_task()
        gold = sorted(p for p in paths if p.endswith(".txt"))
        # 单轮策略(模仿 p54 那条 pwd → ls → find 链):只看到第一层子目录
        shallow = sorted(p for p in paths if p.endswith(".txt") and p.count("/") <= 2)
        win_s += shallow == gold              # 第一条动作之后就评测,没有第二次机会
        # 多轮:先交一版,环境反馈「全树里 .txt 的总数」;对不上就补一次全量遍历再交
        turns, guess = 1, shallow
        if len(guess) != len(gold):
            turns, guess = 2, gold
        turns_m += turns
        win_m += guess == gold
    print(f"  {n_tasks} 棵文件树,深度最多 2 层,二层目录里藏了 .txt")
    print(f"  单轮(第一条动作后立刻评测)    成功率 = {win_s / n_tasks:.2f}")
    print(f"  多轮(拿到执行反馈后再修一轮)  成功率 = {win_m / n_tasks:.2f}(平均 {turns_m / n_tasks:.2f} 轮)")
    print("  结论:允许看一眼执行结果再改一次,成功率立即抬升——p40『unilaterally perform better』的方向。")


# ═══════════════【5】搜索命令的 LM-centric 设计(p58–59)═══════════════
def search_demo():
    print("\n【5】搜索命令的两种设计:逐条翻页 vs. 单次汇总(p59)")
    # 假仓库:PVSystem 散落 15 处,类定义只有一处(pvlib/pvsystem.py),其余是注释/调用
    hits = [("pvlib.py", 70 + i * 6, 3095) for i in range(11)]
    hits += [("forecasting.py", 22 + i * 9, 412) for i in range(3)]
    hits.append(("pvsystem.py", 133, 468))
    hits.sort()
    # V1:search_all 逐条返回,每条带省略;模型必须一直 next/prev 直到翻完
    chars_v1 = trips_v1 = 0
    for i, (fname, line, total) in enumerate(hits, 1):
        chars_v1 += len(f"[Result {i}/{len(hits)} (Line {line})] [File: /pvlib/{fname}] "
                        f"({total} lines total) 22:if a dict of required pa... (97 more lines omitted)")
        trips_v1 += 2 if i < len(hits) else 1     # 每条结果之后还要发一次 next
    # V2:search_dir 汇总式:所有结果放进单个输出,直接指向类定义所在文件
    out_v2 = ("Found 1 matches for 'class PVSystem' in /pvlib/pvlib-python/pvlib/pvsystem.py "
              "(1 matches) End of matches")
    print(f"  同一个任务:定位 class PVSystem({len(hits)} 处命中,只有 1 处是类定义)")
    print(f"  V1 逐条翻页: {trips_v1} 次交互, 共 {chars_v1} 字符进上下文")
    print(f"  V2 单次汇总: 1 次交互, 共 {len(out_v2)} 字符进上下文"
          f"  (上下文 {chars_v1 / len(out_v2):.1f} 倍, 交互 {trips_v1} 倍)")
    print("  结论:「LM-centric」= 所有结果放进单个输出 + 命中太多时提示重试。")


# ═══════════════【6】上下文管理:删错误动作、折叠旧观察(p60)═══════════════
def context_demo():
    print("\n【6】上下文管理:错误动作要不要留在历史里?(p60)")
    ACT, OBS, TURNS, MAL_AT = 40, 200, 12, 4
    base = []
    for t in range(1, TURNS + 1):
        if t == MAL_AT:
            base += [("malformed_action", 60), ("error_obs", 150)]
        else:
            base += [("action", ACT), ("obs", OBS)]

    out, n_obs = [], 0                        # SWE-agent 式管理(p60)
    for kind, size in base:
        if kind == "malformed_action":
            continue                          # Old Format Errors Are Removed:不进历史
        if kind == "obs":
            n_obs += 1
            if n_obs > 3:
                kind, size = "obs_collapsed", 30   # Old Observations Are Collapsed
        out.append((kind, size))

    raw, mgd = sum(s for _, s in base), sum(s for _, s in out)
    print(f"  一条 {TURNS} 轮的轨迹,第 {MAL_AT} 轮出了一个格式错误的动作")
    print(f"  不管理:历史 {raw} 字符,错误动作+报错永久留在历史里,后续每一步都背着它")
    print(f"  管理(删错误动作 + 折叠旧观察):历史 {mgd} 字符(省 {(1 - mgd / raw) * 100:.0f}%)")
    print("  结论:级联失败的一个低成本止血手段,就是别让错误动作一直躺在上下文里。")


if __name__ == "__main__":
    gp_demo()
    bleu_demo()
    passk_demo()
    intercode_demo()
    search_demo()
    context_demo()
