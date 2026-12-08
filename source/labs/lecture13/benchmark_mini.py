#!/usr/bin/env python3
"""第十三讲(Evaluation Fundamentals & Benchmark Design)配套小实验:
零依赖实现 arena 对局与 Elo、基准区分度、透明报告、古德哈特定律与验证方式。

对应官方讲义 lecture13.pdf 的几块内容:
  - 胜率与 Elo:从两两对局记录重建排名                          —— 讲义「AlpacaEval / ChatbotArena」(p19–20)、CodeClash(p47)
  - 区分度(Discriminative):扎堆的分数 vs. 拉开的分数 + 置信区间 —— 讲义「Discriminative」(p56)、Challenging 有效窗口(p54)
  - 透明报告:误差棒与「挑最好的一次」的虚高                      —— 讲义「Transparent」(p67)、「Honest」(p68)
  - 古德哈特定律:按长度判分会得到什么                           —— 讲义「The Dark Side of Benchmarks」(p28)
  - 验证的 2×2:二元判定 vs. 部分得分、尝试次数如何改变分数        —— 讲义「Task Formulation: Verification」(p36)、「Fair」(p65)

运行:  python3 benchmark_mini.py
只用 Python 标准库;不联网、不需要 API Key、不调用任何 LLM——
所有「模型/智能体」的行为都用手写规则和概率采样模拟(README 里有诚实的说明)。
"""
import math
import random

random.seed(13)   # 固定随机种子,所有数字可复现


# ───────────────────── 【1】arena:胜率与 Elo(p19–20, p47) ─────────────────────
# 三个「智能体」只有隐藏实力;对局 = 实力 + 噪声,分高者胜。
# Elo 只看「谁赢谁」,不看分数大小——这正是 arena 类基准的做法。
AGENTS = [("alpha", 0.80), ("bravo", 0.65), ("charlie", 0.50)]


def play(a, b):
    """一场对局:各掷一次『实力 + 高斯噪声』,高者胜。返回胜者名。"""
    sa = dict(AGENTS)[a] + random.gauss(0, 0.15)
    sb = dict(AGENTS)[b] + random.gauss(0, 0.15)
    return a if sa > sb else b


def part1_arena():
    print("\n【1】arena:从对局记录重建排名(胜率 + Elo)")
    rounds = 300
    wins = {(x, y): [0, 0] for x, _ in AGENTS for y, _ in AGENTS if x < y}
    elo = {a: 1000.0 for a, _ in AGENTS}
    K = 32
    for _ in range(rounds):
        for x, _ in AGENTS:
            for y, _ in AGENTS:
                if x >= y:
                    continue
                w = play(x, y)
                wins[(x, y)][0 if w == x else 1] += 1
                ra, rb = elo[x], elo[y]
                ea = 1.0 / (1.0 + 10 ** ((rb - ra) / 400.0))   # x 的期望胜率
                s = 1.0 if w == x else 0.0
                elo[x] = ra + K * (s - ea)
                elo[y] = rb + K * ((1 - s) - (1 - ea))
    print(f"  每对共 {rounds} 场,对局规则:实力 + 噪声,分高者胜(实力:alpha 0.80、bravo 0.65、charlie 0.50)")
    for (x, y), (wx, wy) in sorted(wins.items()):
        print(f"  {x} vs {y}: {x} 胜 {wx} 场 / {y} 胜 {wy} 场  → {x} 胜率 {wx / (wx + wy):.2f}")
    print(f"  学到的 Elo(初始都是 1000,K={K}):")
    for name, e in sorted(elo.items(), key=lambda kv: -kv[1]):
        print(f"    {name:<8} {e:.0f}")
    print("  结论:只看『谁赢谁』,Elo 就能重建出与真实实力一致的排名——")
    print("        这就是 ChatbotArena / CodeClash 这类对局式基准的全部原料。")


# ───────────────────── 【2】区分度:扎堆 vs. 拉开(p54, p56) ─────────────────────
# 一个基准 = 200 道题;5 个模型各有真实正确率。模拟作答后算观察分与 95% 置信区间。
def simulate_scores(true_ps, n_questions=1000):
    obs = []
    for p in true_ps:
        correct = sum(1 for _ in range(n_questions) if random.random() < p)
        phat = correct / n_questions
        ci = 1.96 * math.sqrt(phat * (1 - phat) / n_questions)   # 正态近似 95% CI
        obs.append((phat, ci))
    return obs


def show_board(title, true_ps, n_questions=1000):
    print(f"\n  {title}(题量 {n_questions})")
    obs = simulate_scores(true_ps, n_questions)
    rank = sorted(range(len(obs)), key=lambda i: -obs[i][0])
    for pos, i in enumerate(rank, 1):
        phat, ci = obs[i]
        print(f"    第{pos}名 模型{chr(ord('A') + i)}  真实 {true_ps[i]:.2f}  →  实测 {phat * 100:.1f}%  ±{ci * 100:.1f}%")
    # 检查相邻名次的区间是否重叠
    sep = all(obs[rank[i]][0] - obs[rank[i + 1]][0] > obs[rank[i]][1] + obs[rank[i + 1]][1] for i in range(len(rank) - 1))
    print("    相邻名次误差棒" + ("完全不重叠 → 排名可信" if sep else "互相重叠 → 名次分不出高低"))


def part2_discriminative():
    print("\n【2】区分度:扎堆的基准 vs. 拉开的基准(1,000 道题)")
    show_board("扎堆:五个模型都在 0.89–0.92", [0.89, 0.90, 0.91, 0.90, 0.92])
    show_board("拉开:五个模型分布在 0.18–0.78", [0.18, 0.34, 0.47, 0.61, 0.78])
    show_board("饱和:模型进步后同一基准被推到 0.94–0.98", [0.94, 0.95, 0.96, 0.97, 0.98])
    print("  结论:只有『拉开』的基准能给出可信名次;扎堆和饱和的基准都测不出差别——")
    print("        『有效窗口』只在中间,今天的『拉开』就是明天的『扎堆』,基准需要不断更换。")


# ───────────────────── 【3】透明报告:误差棒与挑最好的一次(p67–68) ─────────────────────
def part3_transparent():
    print("\n【3】透明报告:pass@1 的误差棒,与『挑最好的一次』的虚高")
    n_tasks, runs = 50, 4
    print(f"  两个『模型』在 {n_tasks} 个任务上各跑 {runs} 次/任务(真实单次通过率 A=0.70、B=0.67):")
    result = {}
    for name, p in (("A", 0.70), ("B", 0.67)):
        per_task = [sum(1 for _ in range(runs) if random.random() < p) / runs for _ in range(n_tasks)]
        mean = sum(per_task) / n_tasks
        # 任务级 bootstrap:重采样任务 1000 次,看均值怎么抖
        boots = []
        for _ in range(1000):
            sample = [per_task[random.randrange(n_tasks)] for _ in range(n_tasks)]
            boots.append(sum(sample) / n_tasks)
        boots.sort()
        lo, hi = boots[24], boots[975]
        result[name] = (mean, lo, hi)
        print(f"    模型{name}: pass@1 = {mean * 100:.1f}%   95% bootstrap CI [{lo * 100:.1f}%, {hi * 100:.1f}%]")
    a, b = result["A"], result["B"]
    print(f"    两个模型的区间{'重叠' if a[2] > b[0] else '分开'}:{(a[0] - b[0]) * 100:.1f}% 的差距落在误差棒之内,名次不能下结论")
    print("  再看『Honest』一戒——不要挑运行结果。模型 C 真实单次通过率只有 0.30,10 次/任务:")
    per_task_best = []
    per_task_mean = []
    for _ in range(n_tasks):
        outcomes = [1 if random.random() < 0.30 else 0 for _ in range(10)]
        per_task_mean.append(sum(outcomes) / 10)
        per_task_best.append(1.0 if any(outcomes) else 0.0)
    print(f"    老实报平均 pass@1: {sum(per_task_mean) / n_tasks * 100:.1f}%")
    print(f"    每任务挑最好的一次再报: {sum(per_task_best) / n_tasks * 100:.1f}%  ← 白涨了这么多,全是抽样运气")
    print("  结论:只报一个数容易被误读;误差棒和运行次数必须一起报,而且不许挑最好的一次。")


# ───────────────────── 【4】古德哈特定律:按长度判分(p28) ─────────────────────
CONTENT = ("检索 基准 误差 脚手架 判分 轨迹 环境 协议 污染 采样 "
           "排序 融合 缓存 状态机 失败 调优 词元 延迟 奖励 预算 "
           "测试 基线 数据 集 模型 指标 提示 任务 工具 记忆").split()
FILLER = ("非常 显著 以及 相关 方面 一些 情况 进行 之内 之上").split()


def write_essay(n_content, n_filler):
    """写一篇作文:前 n_content 个是真实内容词(去重),后面全是填充词。"""
    words = random.sample(CONTENT, min(n_content, len(CONTENT)))
    words += [random.choice(FILLER) for _ in range(n_filler)]
    return words


def part4_goodhart():
    print("\n【4】古德哈特定律:判分器只看长度,会发生什么(p28)")
    writers = [("诚实作者", 10, 0), ("掺水作者", 6, 54), ("刷分者", 2, 198)]
    print("  三个『写作者』各交一篇作文;判分器 = 词数,真实质量 = 去重后的内容词数:")
    for name, nc, nf in writers:
        essay = write_essay(nc, nf)
        true_quality = len(set(w for w in essay if w in CONTENT))
        print(f"    {name:<6} 词数(判分分)={len(essay):>3}   内容词数(真实质量)={true_quality:>2}")
    print("  判分排序:刷分者 > 掺水作者 > 诚实作者;真实排序恰好相反。")
    print("  再看『训练迭代』:刷分者每轮多塞 40 个填充词,分数一路涨,质量纹丝不动:")
    for t in range(1, 6):
        essay = write_essay(2, t * 40)
        print(f"    第 {t} 轮:词数 {len(essay):>3}(判分分)   真实质量仍是 2")
    print("  结论:『按长度给作文打分,你会得到长的作文,而不一定是好的作文』——")
    print("        度量一旦变成目标,它就不再是好的度量(p28)。")


# ───────────────────── 【5】验证的 2×2:二元 vs. 部分得分、尝试次数(p36, p65) ─────────────────────
CATALOG = [
    # (商品, 类目, 颜色, 价格)
    ("机械键盘 K1", "键盘", "黑色", 39),
    ("机械键盘 K2", "键盘", "银色", 35),
    ("薄膜键盘 K3", "键盘", "黑色", 29),
    ("无线鼠标 M1", "鼠标", "黑色", 25),
    ("无线鼠标 M2", "鼠标", "白色", 39),
    ("显示器 D1", "显示器", "黑色", 99),
    ("显示器 D2", "显示器", "白色", 89),
    ("办公椅 C1", "椅子", "黑色", 199),
    ("书架 S1", "书架", "白色", 59),
    ("台灯 L1", "台灯", "黑色", 15),
    ("键盘 K4", "键盘", "粉色", 45),
    ("USB 集线器 H1", "配件", "黑色", 9),
]
INSTRUCTION = ("买一个键盘:颜色黑色、价格低于 40")


def satisfies(item):
    _, cat, color, price = item
    return cat == "键盘" and color == "黑色" and price < 40


def grade_binary(item):
    """静态·二元:三条约束全满足才 1 分,否则 0 分。"""
    return 1.0 if satisfies(item) else 0.0


def grade_partial(item):
    """静态·连续:满足几条约束给几分(每条 1/3)。"""
    _, cat, color, price = item
    return sum([cat == "键盘", color == "黑色", price < 40]) / 3.0


def part5_verification():
    print("\n【5】验证的 2×2:同一个『购买轨迹』,两种判分(p36)")
    print(f"  指令:{INSTRUCTION}(目录共 {len(CATALOG)} 件商品)")
    buyers = [
        ("智能体 1(全中)", ("机械键盘 K1", "键盘", "黑色", 39)),
        ("智能体 2(差一点)", ("机械键盘 K2", "键盘", "银色", 35)),
        ("智能体 3(离谱)", ("办公椅 C1", "椅子", "黑色", 199)),
    ]
    for name, item in buyers:
        print(f"    {name:<12} 买了 {item[0]:<10}  二元={grade_binary(item):.0f}   部分得分={grade_partial(item):.2f}")
    print("  结论:二元判分把『差一点』和『离谱』都记 0;部分得分能区分它们——")
    print("        这正是讲义验证 2×2 里『静态连续』存在的理由(p36)。")
    # Fair(p65):尝试次数也是协议的一部分。带随机性的尝试:从 3 个键盘候选里按噪声选。
    print("\n  同一个『智能体』,协议只改『每任务尝试几次』(p65):")
    cands = [it for it in CATALOG if it[1] == "键盘"]
    trials = 4000
    single = 0
    best_of_5 = 0
    for _ in range(trials):
        def attempt():
            choice = random.choice(cands)
            return satisfies(choice)
        if attempt():
            single += 1
        if any(attempt() for _ in range(5)):
            best_of_5 += 1
    p = single / trials
    print(f"    1 次尝试的通过率: {p * 100:.1f}%")
    print(f"    5 次取最佳:       {best_of_5 / trials * 100:.1f}%   (理论值 1-(1-p)^5 = {(1 - (1 - p) ** 5) * 100:.1f}%)")
    print("  结论:模型没变,只把『尝试次数』从 1 放宽到 5,分数就大幅上涨——")
    print("        所以评测协议必须固定每任务的尝试次数,偏离必须声明(p65)。")


def main():
    print("=" * 72)
    print("第十三讲配套实验:评测基础与基准设计(全程模拟,无 LLM)")
    print("=" * 72)
    part1_arena()
    part2_discriminative()
    part3_transparent()
    part4_goodhart()
    part5_verification()
    print("\n(以上数字均由固定种子 random.seed(13) 生成,可复现)")


if __name__ == "__main__":
    main()
