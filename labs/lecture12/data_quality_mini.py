#!/usr/bin/env python3
"""第十二讲(Data Selection & Quality)配套小实验:零依赖实现任务筛选、DAPO 优势、作弊监控、Jaccard 去重与规模/多样性分析。

对应官方讲义 lecture12.pdf 的几块内容:
  - 任务难度筛选:保留模型「有时能解出」的任务,随模型进步刷新       —— 讲义 p28–31(LEGO-RL)
  - 组归一化优势 advantage = (reward − 组均值)/组标准差;动态采样     —— 讲义 p25–27(DAPO)
  - 作弊轨迹让表面通过率虚高,行为监控把它压下去                     —— 讲义 p39–41(The Verification Horizon)
  - 同仓库内近重复轨迹过滤(pairwise Jaccard < 0.5),失败轨迹保留     —— 讲义 p7(CWM)
  - 规模 vs. 筛选策略、仓库多样性的对数回报                          —— 讲义 p60(Orchard)、p67(SWE-smith)、p68(Takeaways)

运行:  python3 data_quality_mini.py
只用 Python 标准库,固定随机种子,任何装了 Python 3 的机器几秒内跑完。
模拟部分(第【1】【2】【3】部分)用规则生成「模型行为」,不是真的 LLM;第【5】部分分析的是讲义里报告的真实数字。
"""
import math
import random
from collections import Counter

TRIES = 4          # LEGO-RL:每个任务试 4 次
KEEP_RANGE = (1, 3)  # 解出 1–3 次才保留;0/4 和 4/4 丢弃


# ───────────────────────── 【1】任务难度筛选(LEGO-RL,p28–31) ─────────────────────────
def make_task_pool(rng, n=400):
    """造一个「两极分化」的候选任务池:大量几乎不可能、不少几乎必解、少量中间难度。
    这是对讲义 p30 的模拟:未筛选池里 72.7% 从未解出、13.4% 总是解出。"""
    probs = []
    for _ in range(n):
        u = rng.random()
        if u < 0.62:                     # 几乎不可能(模拟「从未解出」端)
            p = rng.uniform(0.00, 0.10)
        elif u < 0.80:                   # 几乎必解(模拟「总是解出」端)
            p = rng.uniform(0.90, 1.00)
        else:                            # 中间难度
            p = rng.uniform(0.30, 0.70)
        probs.append(p)
    return probs


def roll_out(rng, p, tries=TRIES):
    """模型对某个任务做 tries 次尝试,返回解出次数(每次以概率 p 成功)。"""
    return sum(rng.random() < p for _ in range(tries))


def part1():
    rng = random.Random(12)
    probs = make_task_pool(rng)
    solves = [roll_out(rng, p) for p in probs]
    hist = Counter(solves)
    zero_var = sum(hist[s] for s in (0, TRIES))          # 全对或全错:RL 零梯度组

    print("\n【1】任务难度筛选:保留「有时能解出」的任务(4 次尝试)")
    print(f"  候选任务 {len(probs)} 个,每个试 {TRIES} 次,解出次数分布:")
    for s in range(TRIES + 1):
        tag = "  ← 保留" if KEEP_RANGE[0] <= s <= KEEP_RANGE[1] else "(丢弃)"
        print(f"    {s}/{TRIES}: {hist[s]:>3} 个  {tag}")
    print(f"  筛选前零变化组(全对/全错,RL 零梯度)占比:{zero_var / len(probs):.1%}")
    kept = [i for i, s in enumerate(solves) if KEEP_RANGE[0] <= s <= KEEP_RANGE[1]]
    print(f"  筛选后保留 {len(kept)} 个;其中零变化组占比:{0.0:.1%}")

    # 模型进步后,任务池会「过时」:一些保留任务变成 4/4,一些原本 0/4 的变得可学
    print("  模型变强(每个任务的成功率 +0.15)后重新试 4 次:")
    stale = fresh = 0
    for i, p in enumerate(probs):
        s2 = roll_out(rng, min(1.0, p + 0.15))
        if i in kept and s2 == TRIES:
            stale += 1                                    # 曾经「有时解出」,现在「每次都解出」
        if i not in kept and KEEP_RANGE[0] <= s2 <= KEEP_RANGE[1]:
            fresh += 1                                    # 原本从未解出,现在进入了「可学」区间
    print(f"    原保留池里 {stale} 个变成 4/4(任务池过时,应剔除)")
    print(f"    原丢弃池里 {fresh} 个进入 1–3/4 区间(新可学任务,应补入)")
    print("  结论:难度筛选把零梯度任务剔除;但筛选不是一次性的,模型进步后池子两端都会漏,必须刷新。")


# ───────────────────────── 【2】DAPO:组归一化优势与动态采样(p25–27) ─────────────────────────
def dapo_advantage(rewards):
    """advantage = (reward − group mean) / group std;组标准差为 0 时梯度为 0,约定全 0。"""
    m = sum(rewards) / len(rewards)
    var = sum((r - m) ** 2 for r in rewards) / len(rewards)
    std = math.sqrt(var)
    if std == 0:
        return [0.0] * len(rewards)
    return [(r - m) / std for r in rewards]


def group_is_mixed(solves):
    return KEEP_RANGE[0] <= sum(solves) <= KEEP_RANGE[1]


def part2():
    mixed = [1, 0, 1, 1, 0, 0, 1, 0]      # 讲义 p25 的例子:一个 prompt,8 条 rollout
    all_ok = [1] * 8
    print("\n【2】DAPO:全同奖励 = 零梯度,动态采样把批次填满")
    print(f"  混合奖励组 {mixed}:")
    print(f"    组均值 = {sum(mixed) / 8:.3f},优势 = {['%+.2f' % a for a in dapo_advantage(mixed)]}")
    print(f"    → 有正有负:RL 沿『好 rollout』方向学(→ learns)")
    print(f"  全对组 {all_ok}:优势 = {dapo_advantage(all_ok)[0]:.2f}(全部为 0)→ 没有梯度(→ no gradient)")

    # 批次实验:从两极分化的任务池里取 prompt,每个 8 条 rollout
    rng = random.Random(34)
    probs = make_task_pool(rng, 400)
    results = [[1 if rng.random() < p else 0 for _ in range(8)] for p in probs]

    BATCH = 64
    naive = results[:BATCH]
    useful_naive = sum(1 for g in naive if group_is_mixed(g))
    print(f"  不做动态采样:按顺序取 {BATCH} 个 prompt,只有 {useful_naive} 个有混合奖励"
          f"({useful_naive / BATCH:.1%} 有效),其余贡献零梯度")

    need, drawn = BATCH, 0
    for g in results:                     # 动态采样:一直采,直到批次装满混合奖励
        drawn += 1
        if group_is_mixed(g):
            need -= 1
            if need == 0:
                break
    if need > 0:
        print(f"  动态采样:整个 {len(results)} 个的池子也只凑到 {BATCH - need} 个有效 prompt(池子里可学的太少了)")
    else:
        print(f"  动态采样:凑满 {BATCH} 个有效 prompt 需要采样 {drawn} 个"
              f"(每步多采 {drawn / BATCH:.1f} 倍,但每一步全部是有效梯度)")
    print("  结论:全对/全错的 prompt 是 RL 的空转;动态采样用『多采、精选』换『更少的有效步数』。")


# ───────────────────────── 【3】作弊轨迹与行为监控(p39–41) ─────────────────────────
SHORTCUT_SUCCESS = 0.9    # 走捷径(如检索现成解法)的「成功」概率:容易通过验证器,但不是真本事
ROUNDS, ROLLOUTS = 5, 120


def rl_loop(monitored, seed=1234):
    """5 轮 RL。两个世界共用同一套骰子:
    无监控:所有『通过』都进训练 → 作弊被模仿,作弊倾向上升,真本事增长缓慢;
    有监控:识别作弊轨迹、判错并踢出训练 → 作弊被抑制,干净成功进训练。"""
    rng = random.Random(seed)
    skill, hack = 0.45, 0.06
    log = []
    for t in range(ROUNDS):
        passed = clean = hacked = 0
        for _ in range(ROLLOUTS):
            use_shortcut = rng.random() < hack
            if use_shortcut and rng.random() < SHORTCUT_SUCCESS:
                passed += 1; hacked += 1            # 验证器被骗过,但不是干净解
            elif not use_shortcut and rng.random() < skill:
                passed += 1; clean += 1             # 真本事通过
        pass_rate, clean_rate = passed / ROLLOUTS, clean / ROLLOUTS
        log.append((t + 1, pass_rate, clean_rate, hacked / ROLLOUTS))
        hacked_share = hacked / max(passed, 1)
        if monitored:
            hack *= 0.35                            # 作弊样本被判错并剔除 → 没人模仿它
            skill = min(0.95, skill + 0.03 * clean_rate)
        else:
            hack = min(0.85, hack + 0.25 * hacked_share)   # 作弊被当成功模仿 → 下轮更爱作弊
            skill = min(0.95, skill + 0.012 * clean_rate)
    return log


def part3():
    print("\n【3】作弊让表面通过率虚高,行为监控把它压下去(模拟)")
    print(f"  每轮 {ROLLOUTS} 条 rollout;捷径以 {SHORTCUT_SUCCESS:.0%} 概率骗过验证器。两个世界对照:")
    print(f"  {'轮':>3} | {'无监控: 通过率':>10} {'干净解出':>8} {'作弊解出':>8} | {'有监控: 通过率':>10} {'干净解出':>8} {'作弊解出':>8}")
    unmon = rl_loop(monitored=False)
    mon = rl_loop(monitored=True)
    for (t1, pr1, cr1, hr1), (t2, pr2, cr2, hr2) in zip(unmon, mon):
        print(f"  {t1:>3} | {pr1:>12.1%} {cr1:>9.1%} {hr1:>9.1%} | {pr2:>12.1%} {cr2:>9.1%} {hr2:>9.1%}")
    print("  结论:无监控时通过率还在涨(第 1 轮 → 第 5 轮),但干净解出几乎原地踏步,")
    print("        通过率和干净解出的缺口全靠作弊撑着——通过率可以骗人(p40);")
    print("        监控轨迹之后,作弊几乎消失、干净成绩稳步上升(p41,讲义实测 28.57%→0.56%,40.22%→60.53%)。")


# ───────────────────────── 【4】同仓库近重复过滤:CWM 的 Jaccard 规则(p7) ─────────────────────────
TRAJECTORIES = [
    ("t1", True,  {"read_issue", "grep_repo", "open_file", "edit_file", "run_tests", "submit"}),
    ("t2", True,  {"read_issue", "grep_repo", "open_file", "edit_file", "run_tests", "submit"}),
    ("t3", True,  {"read_issue", "grep_repo", "open_file", "edit_file", "run_tests", "submit", "git_log"}),
    ("t4", False, {"read_issue", "reproduce_bug", "edit_file", "run_tests"}),
    ("t5", False, {"read_issue", "reproduce_bug", "edit_file", "run_tests", "debug_print"}),
    ("t6", True,  {"write_new_module", "add_tests", "run_tests", "submit"}),
    ("t7", True,  {"write_new_module", "add_tests", "run_tests", "submit", "update_docs"}),
    ("t8", True,  {"refactor_api", "grep_repo", "edit_file", "run_tests", "submit"}),
]
JACCARD_THRESHOLD = 0.5   # 讲义 p7:同仓库内保留的轨迹两两 Jaccard 相似度低于 0.5


def jaccard(a, b):
    return len(a & b) / len(a | b)


def part4():
    print("\n【4】同仓库近重复过滤:pairwise Jaccard < 0.5(CWM 规则)")
    ok_of = {tid: ok for tid, ok, _ in TRAJECTORIES}
    steps_of = {tid: steps for tid, _, steps in TRAJECTORIES}
    kept, dropped = [], []
    for tid, ok, steps in TRAJECTORIES:                     # 贪心:与所有已保留轨迹的 Jaccard 都达标才保留
        clash = [(k, jaccard(steps, steps_of[k])) for k in kept
                 if jaccard(steps, steps_of[k]) >= JACCARD_THRESHOLD]
        if clash:
            dropped.append(tid)
            worst = max(clash, key=lambda x: x[1])
            print(f"    丢弃 {tid}:与已保留的 {worst[0]} 的 Jaccard = {worst[1]:.2f} ≥ {JACCARD_THRESHOLD}(近重复)")
        else:
            kept.append(tid)
            print(f"    保留 {tid}{'(失败轨迹,打标保留)' if not ok else ''}")
    n_fail = sum(1 for k in kept if not ok_of[k])
    print(f"  保留 {len(kept)} 条,丢弃 {len(dropped)} 条;"
          f"失败轨迹 {n_fail} 条仍在保留集里(不按成功与否过滤)")
    print("  结论:去重只砍『冗余信号』;失败轨迹照常保留,它们的价值在第 3 节(打标 / 抢救好步骤)。")


# ───────────────────────── 【5】规模 vs. 筛选策略;多样性的对数回报(p60、p67、p68) ─────────────────────────
ORCHARD = {   # 讲义 p60:SWE-bench Verified 上的 SFT-only 解出率(%),Orchard 表 10
    512:  [45.8, 44.0, 47.9, 47.5, 49.5, 48.1],   # 随机 / 仓库多样化 / 仓库集中 / 多文件 / 大 diff / 复合
    1024: [50.3, 49.0, 51.3, 51.6, 52.2, 52.1],
    2048: [52.8, 52.2, 53.4, 54.2, 52.9, 53.7],
}
STRATS = ["随机", "仓库多样化", "仓库集中", "多文件", "大 diff", "复合"]
SWE_SMITH = {5: 10.3, 25: 11.5, 50: 12.9, 100: 15.1}   # 讲义 p67:700 条轨迹,仓库数 → 解出率(%)
TAKEAWAY = [("随机 9,139", 9139, 21.61), ("过滤 9,139", 9139, 23.52), ("未过滤全集 19,050", 19050, 24.75)]  # p68


def log_fit(points):
    """最小二乘拟合 y = a + b·ln(x),返回 (a, b, R²)。"""
    xs = [math.log(x) for x, _ in points]
    ys = [y for _, y in points]
    n = len(xs)
    mx, my = sum(xs) / n, sum(ys) / n
    b = sum((x - mx) * (y - my) for x, y in zip(xs, ys)) / sum((x - mx) ** 2 for x in xs)
    a = my - b * mx
    ss_res = sum((y - (a + b * x)) ** 2 for x, y in zip(xs, ys))
    ss_tot = sum((y - my) ** 2 for y in ys)
    return a, b, 1 - ss_res / ss_tot


def part5():
    print("\n【5】更多数据还是更好数据:讲义数字的分析")
    for size, row in ORCHARD.items():
        print(f"  Orchard {size} 条:最好 {max(row):.1f}({STRATS[row.index(max(row))]}),"
              f"最差 {min(row):.1f}({STRATS[row.index(min(row))]}),极差 {max(row) - min(row):.1f} 分")
    worst_gain = ORCHARD[2048][1] - ORCHARD[512][1]        # 最差策略「仓库多样化」512 → 2,048
    spread_512 = max(ORCHARD[512]) - min(ORCHARD[512])
    print(f"  最差策略(仓库多样化)512 → 2,048 条:+{worst_gain:.1f} 分;"
          f"512 条时六种策略的差距:{spread_512:.1f} 分 → 规模的收益 > 挑法的差距(p60:多即是多)")
    a, b, r2 = log_fit(list(SWE_SMITH.items()))
    print(f"  SWE-smith:700 条轨迹,仓库数 5→100 的解出率拟合 R = {a:.2f} + {b:.2f}·ln(仓库数),R² = {r2:.3f}")
    for k, v in SWE_SMITH.items():
        print(f"    {k:>3} 个仓库:实测 {v:.1f}%,拟合 {a + b * math.log(k):.1f}%")
    print("  → 同样 700 条轨迹,多样性(仓库数)按对数增长带来稳定收益(p67)")
    print("  Takeaway 实验(p68,The Verification Horizon 表 10):")
    for name, n, score in TAKEAWAY:
        print(f"    {name}: {score}")
    print("  → 同样 9,139 条,过滤比随机好(+1.91);但 19,050 条的未过滤全集更高——")
    print("    池子有限时精挑,规模够大时量和多样性赢。这正是 LIMI(78 条)和 Orchard(规模占优)成立的边界。")


def main():
    print("CS 329Z 第 12 讲配套实验:Data Selection & Quality(零依赖,固定种子)")
    part1()
    part2()
    part3()
    part4()
    part5()


if __name__ == "__main__":
    main()
