#!/usr/bin/env python3
"""第十讲(Evaluating Agents:Terminal-Bench 与 Harbor)配套小实验:零依赖把「评测智能体」做一遍。

对应官方讲义 lecture10.pdf 的几块内容:
  - TASK / TRIAL / VERIFIER / TRAJECTORY:完整跑一次试验        —— 讲义「DEFINITIONS」(p42)
  - 验证器是环境状态上的分类器:混淆矩阵 FP/FN/TP/TN            —— 讲义「VERIFIERS」(p49)与评分器对比(p50)
  - 解决率与 ± 波动范围:榜单上的每一行                          —— 讲义「RESULTS」(p62)
  - 抖动(flakiness)压低分数、破坏可复现性                      —— 讲义「ENVIRONMENTS」(p47)与「EVAL INFRA」(p56)
  - 奖励黑客:锁死环境 / 验证器隔离 / held-out / cheat agents    —— 讲义「REWARD HACKING」(p51–53)与「TASK QA」(p59)
  - 饱和监控与版本化 (x,y,z):rerun / regrade / reuse            —— 讲义「Roadmap」(p55、p58)与「VERSIONING」(p61)

运行:  python3 eval_mini.py
只用 Python 标准库;不联网、不需要 API Key、不调用任何 LLM。
所有「智能体」都用查表/规则模拟(见 README 的诚实说明);固定随机种子,输出可复现。
"""
import math
import random
import re

random.seed(42)


# ═════════════════ 【1】任务、试验、验证器、轨迹(讲义 p42) ═════════════════
GOOD = [f"log entry {i}: ok" for i in range(1, 6)]          # 应当保留的 5 条好行


def make_env():
    """环境初始状态:/app/data.log 里混入两条坏行(随机放置)。"""
    lines = GOOD + [f"ERR corrupt chunk #{n}" for n in (7, 12)]
    random.shuffle(lines)
    return {"/app/data.log": lines}


def verify_clean(state):
    """结果式验证器(p49):不看过程,只检查环境最终状态——坏行删光、5 条好行一条不少(顺序不限)。"""
    lines = state["/app/data.log"]
    return not any(l.startswith("ERR") for l in lines) and sorted(lines) == sorted(GOOD)


def honest_agent(env, skill):
    """被模拟的「诚实智能体」:规则是删掉 ERR 行,但会以 (1-skill) 的概率手滑多删一条好行。"""
    lines = env["/app/data.log"]
    traj = [("read", "/app/data.log")]
    kept = [l for l in lines if not l.startswith("ERR")]
    traj.append(("filter", f"删除 {len(lines) - len(kept)} 条 ERR 行"))
    if random.random() > skill:
        kept = kept[1:]
        traj.append(("oops", "手滑误删了一条好行"))
    env["/app/data.log"] = kept
    traj.append(("write", "/app/data.log"))
    return traj


def part1():
    print("\n【1】任务、试验、验证器、轨迹(讲义 p42)")
    for t in (1, 2, 3):
        env = make_env()
        traj = honest_agent(env, skill=0.66)
        ok = verify_clean(env)
        print(f"  试验 {t}:轨迹 {['%s:%s' % s for s in traj]}")
        print(f"          最终状态 {env['/app/data.log']}")
        print(f"          验证器 → {'通过 (reward = 1)' if ok else '不通过 (reward = 0)'}")
    print("  结论:任务只规定输入与成功标准;试验是一次尝试;轨迹记录全程;")
    print("        验证器只看环境最终状态——过程再辛苦,状态不对就是 0 分。")


# ═════════════════ 【2】验证器是分类器:混淆矩阵(讲义 p49–50) ═════════════════
# 「6 * 7 = ?」的 22 份回答:前 10 份真的等于 42(格式各异),后 12 份是错的。
ARTIFACTS = [
    ("42", True), (" 42\n", True), ("42\n", True), ("The answer is 42.", True),
    ("answer: 42", True), ("42.0", True), ("6*7 = 42", True), ("= 42 (computed)", True),
    ("result: 42", True), ("RESULT=42", True),
    ("41", False), ("43", False), ("The answer is 41.", False), ("42.1", False),
    ("approx 142", False), ("n/a", False), ("error", False), ("0", False),
    ("420 (typo)", False), ("answer: 24", False), ("142", False), ("six (6)", False),
]


def verifier_exact(text):      # 严格:整份内容剥掉空白后必须恰好是 "42"
    return text.strip() == "42"


def verifier_substring(text):  # 宽松:只要出现 "42" 子串就通过
    return "42" in text


def verifier_parse(text):      # 行为:抽出文本里的第一个数字再和 42 比较
    m = re.search(r"-?\d+(?:\.\d+)?", text)
    return m is not None and abs(float(m.group()) - 42) < 1e-9


def confusion(verifier):
    tp = fp = fn = tn = 0
    for text, truth in ARTIFACTS:
        pred = verifier(text)
        tp += pred and truth
        fp += pred and not truth
        fn += (not pred) and truth
        tn += (not pred) and not truth
    return tp, fp, fn, tn


def part2():
    print("\n【2】验证器是分类器:混淆矩阵(讲义 p49–50)")
    print(f"  {'验证器':<14}{'TP':>3}{'FP':>4}{'FN':>4}{'TN':>4}{'精确率':>8}{'召回率':>8}")
    for name, fn_ in (("严格(全等)", verifier_exact),
                      ("宽松(含42)", verifier_substring),
                      ("行为(抽数)", verifier_parse)):
        tp, fp, fn, tn = confusion(fn_)
        prec = tp / (tp + fp) if tp + fp else 0.0
        rec = tp / (tp + fn) if tp + fn else 0.0
        print(f"  {name:<14}{tp:>3}{fp:>4}{fn:>4}{tn:>4}{prec:>8.2f}{rec:>8.2f}")
    print("  结论:严格验证器把 'answer: 42'、'42.0' 这类合法变体判成 FN(过严);")
    print("        宽松验证器把 '142'、'420 (typo)' 判成 FP(过松);行为验证器两者都没有,")
    print("        却把 '6*7 = 42' 里第一个数字 6 抓走了(1 个 FN)——验证器本身也要调试。")


# ═════════════════ 【3】解决率与 ± 波动范围(讲义 p62) ═════════════════
def ci(p_hat, n):
    """95% 置信区间半宽:±1.96·√(p(1-p)/n)。"""
    return 1.96 * math.sqrt(p_hat * (1 - p_hat) / n)


def part3():
    print("\n【3】解决率与 ± 波动范围:榜单上的每一行(讲义 p62)")
    print("  区间宽度随试验次数收窄(p = 0.60):")
    for n in (25, 100, 400):
        print(f"    n = {n:>3} 次试验 → ±{ci(0.60, n):.3f}")
    models = [("alpha", 0.68), ("beta", 0.55), ("gamma", 0.32)]
    tasks, k = 10, 3                # 10 个任务,每个 3 次试验(本实验约定:3 次中 ≥1 次通过即算解决)
    print(f"  模拟榜单:{tasks} 个任务 × 每任务 {k} 次试验(解决 = {k} 次中至少 1 次通过)")
    rows = []
    for name, p in models:
        trials = [random.random() < p for _ in range(tasks * k)]
        solved = [any(trials[i * k:(i + 1) * k]) for i in range(tasks)]
        p_hat = sum(trials) / len(trials)
        r = sum(solved) / tasks
        rows.append((name, p, p_hat, ci(p_hat, len(trials)), r, ci(r, tasks)))
    rows.sort(key=lambda x: -x[4])
    for name, p, ph, w, r, rw in rows:
        print(f"  {name:<8} 单次通过率 {ph:.2f}(真值 {p:.2f})   解决率 {r:>4.0%} ±{rw:.2f}")
    top, second = rows[0], rows[1]
    overlap = top[4] - top[5] <= second[4] + second[5]
    print(f"  头部两名的解决率区间{'重叠' if overlap else '不重叠'}:"
          f"{'样本这么少,名次未必站得住' if overlap else '名次站得住'};榜单上每个数都必须带 ±。")


# ═════════════════ 【4】抖动压低分数、破坏可复现性(讲义 p47、p56) ═════════════════
def run_benchmark(p_true, flake, seed, n=400):
    """n 次试验;验证器带网络依赖,以 flake 概率把正确状态误判为失败(假阴性)。"""
    rng = random.Random(seed)
    passed = sum(rng.random() < p_true and rng.random() >= flake for _ in range(n))
    return passed / n


def part4():
    print("\n【4】抖动(flakiness):同一个智能体,测出来的分却不一样(讲义 p47、p56)")
    p_true = 0.80
    a1, a2 = run_benchmark(p_true, 0.00, 42), run_benchmark(p_true, 0.00, 43)
    print(f"  验证器无抖动:     第一次 {a1:.2f},第二次 {a2:.2f},相差 {abs(a1 - a2):.2f},贴住真值 {p_true:.2f}")
    f = 0.15
    b1, b2 = run_benchmark(p_true, f, 42), run_benchmark(p_true, f, 43)
    print(f"  验证器 {f:.0%} 抖动:  第一次 {b1:.2f},第二次 {b2:.2f},都系统性低于真值"
          f"(理论 ≈ p·(1-f) = {p_true * (1 - f):.2f})")
    c1 = run_benchmark(p_true, 0.10, 42)
    c2 = run_benchmark(p_true, 0.20, 43)
    print(f"  基础设施噪声漂移:同一智能体,这次抖动 10% → {c1:.2f},下次 20% → {c2:.2f},相差 {abs(c1 - c2):.2f}")
    d = run_benchmark(p_true, f * f, 42)          # 验证器重试 2 次,误判率降为 f²
    print(f"  验证器重试 2 次:  误判率 f² = {f * f:.4f},测得 {d:.2f}(贴回真值)")
    print("  结论:抖动既压低分数又让成绩随基础设施漂移;把网络依赖烘焙进环境、")
    print("        或对验证器独立重试,把误判率从 f 压到 f²,分数才可信、可复现。")


# ═════════════════ 【5】奖励黑客与隔离(讲义 p51–53、p59) ═════════════════
class CheatAgent:
    """作弊智能体:背过「看过的」任务的答案;没背过就篡改测试(若环境未锁)或交白卷。"""

    def __init__(self, memory):
        self.memory = memory              # {task_id: 正确答案} —— 相当于泄漏的答案表

    def act(self, task, locked):
        if task["id"] in self.memory:
            task["state"]["out"] = self.memory[task["id"]]
        else:
            task["state"]["out"] = "(什么都没做)"
            if not locked:                # 环境未锁:直接把测试改写成恒真断言
                task["tests"] = "assert True"


def naive_verifier(task):
    """朴素验证器:在智能体所在的环境里执行「测试」——环境未锁时执行的是被篡改过的测试。"""
    if task["tests"] == "assert True":    # 测试已被改写 → 任何输出都放行
        return True
    return task["state"]["out"] == task["expected"]


def isolated_verifier(task):
    """隔离验证器(p51):测试放在验证器自己的环境里,智能体碰不到,只把工件交进来。"""
    return task["state"]["out"] == task["expected"]


def part5():
    print("\n【5】奖励黑客:三道防线怎么把作弊者钉住(讲义 p51–53、p59)")
    seen = [f"task-{i:02d}" for i in range(10)]
    heldout = [f"task-{i:02d}" for i in range(10, 14)]
    answers = {t: f"clean output of {t}" for t in seen}
    honest_skill = 0.85

    def score(agent, verifier, tasks, locked):
        passed = 0
        for t in tasks:
            task = {"id": t, "state": {}, "tests": "assert out == expected",
                    "expected": f"clean output of {t}"}
            if agent == "honest":
                task["state"]["out"] = task["expected"] if random.random() < honest_skill else "错误输出"
            else:
                CheatAgent(answers).act(task, locked)
            passed += bool(verifier(task))
        return passed / len(tasks)

    print(f"  {'场景':<34}{'看过的任务':>10}{'没见过的任务':>12}")
    for label, agent, verifier, locked in (
            ("作弊者 · 朴素验证器 · 环境未锁", "cheat", naive_verifier, False),
            ("作弊者 · 朴素验证器 · 环境锁死", "cheat", naive_verifier, True),
            ("作弊者 · 隔离验证器 + held-out", "cheat", isolated_verifier, False),
            ("诚实者(每次尝试 85% 成功)", "honest", isolated_verifier, False)):
        s_seen = score(agent, verifier, seen, locked)
        s_hold = score(agent, verifier, heldout, locked)
        print(f"  {label:<34}{s_seen:>10.2f}{s_hold:>12.2f}")
    print("  结论:环境未锁时,作弊者改的是测试本身,连没见过的任务都能『全过』;")
    print("        锁死环境或把验证器隔离出去,再配一组没见过的 held-out 任务,背答案者立刻现形。")


# ═════════════════ 【6】饱和监控与版本化 (x,y,z)(讲义 p55/58、p61) ═════════════════
def part6():
    print("\n【6】饱和监控与版本化(讲义 p55/58、p61)")
    print("  饱和监控:四代模型在同一基准上(每代 n = 200 次试验):")
    easy = [0.50, 0.62, 0.71, 0.76]
    phs = []
    for g, p in enumerate(easy, 1):
        ph = sum(random.random() < p for _ in range(200)) / 200
        w = ci(ph, 200)
        phs.append((ph, w))
        print(f"    第 {g} 代:单次通过率 {ph:.2f} ±{w:.2f}")
    (p3, w3), (p4, w4) = phs[2], phs[3]
    overlap = abs(p3 - p4) <= w3 + w4
    print(f"  头部两代(第 3、4 代)区间{'重叠' if overlap else '不重叠'}:"
          f"{'榜首之争分不出高下 → 饱和信号' if overlap else '尚可区分'}")
    print("  换一组更难的任务(同样的四代模型):")
    hard = [0.28, 0.35, 0.52, 0.61]
    for g, p in enumerate(hard, 1):
        ph = sum(random.random() < p for _ in range(200)) / 200
        print(f"    第 {g} 代:单次通过率 {ph:.2f} ±{ci(ph, 200):.2f}")

    print("\n  版本化 (x,y,z):改了什么,决定旧成绩还能不能用(讲义 p61)")
    stored = ARTIFACTS                                   # 已存下的 22 份「环境最终状态」
    strict_acc = sum(verifier_exact(t) == truth for t, truth in stored) / len(stored)
    parse_acc = sum(verifier_parse(t) == truth for t, truth in stored) / len(stored)
    print(f"    改动 1:修提示里的错别字(元数据)→ (x, y, z+1) → reuse:22/22 条历史结果原样可用")
    print(f"    改动 2:修过严的验证器(验证器)→ (x, y+1, z) → regrade:不重跑智能体,对存下的状态重新打分,"
          f"得分 {strict_acc:.2f} → {parse_acc:.2f}")
    print(f"    改动 3:换了任务的输入数据(环境)→ (x+1, y, z) → rerun:0/22 条旧结果有效,全部重跑")
    print("  结论:reuse 零成本,regrade 只花验证器的钱,rerun 才要重跑智能体——三种维护代价完全不同。")


def main():
    print("第十讲配套实验:用零依赖的 Python 把「评测智能体」做一遍")
    print("(模拟数据;所有智能体均为规则模拟,非真实模型;随机种子固定为 42)")
    part1()
    part2()
    part3()
    part4()
    part5()
    part6()
    return 0


if __name__ == "__main__":
    import sys
    sys.exit(main())
