#!/usr/bin/env python3
"""第十五讲(LLM-as-Judge 与评测基础设施)配套小实验:零依赖实现三类评分器、
pass@k / pass^k、位置偏差校准、长度控制回归与人工标签校准裁判。

对应官方讲义 lecture15.pdf 的几块内容:
  - 代码评分器 vs. 量规评分器:pass/fail 之外还有部分得分      —— 讲义「Motivation / Grader Types」(p6–7, p13, p20)
  - pass@k 与 pass^k:至少一次 vs. 每次都成                    —— 讲义「pass@k」「pass^k」(p85–87)
  - 位置偏差:换序冲突率与平衡位置校准(BPC)                 —— 讲义「LLMs Are Not Fair Evaluators」(p47, p72–73)
  - 冗长偏差与长度控制回归(等长反事实)                      —— 讲义「Length-Controlled AlpacaEval」(p75–76)
  - 用一小把人工标签挑选并加权裁判                            —— 讲义「AutoMetrics」(p79–81)
  - G-Eval 式的概率加权打分                                   —— 讲义「G-Eval」(p28)

运行:  python3 judge_mini.py
没有任何第三方依赖、不调用任何 LLM;所有「评审」都用手写规则或查表模拟(README 里有诚实说明)。
"""
import math
import random

random.seed(15)   # 固定种子,结果可复现


# ───────────────────────── 【1】代码评分器 vs. 量规评分器 ─────────────────────────
# 任务:把一段活动通知压缩成一句话摘要。四份提交,其中两份都能通过单元测试。
NOTICE = "周二 16 点在 302 教室有智能体读书会,主题是评测,带上周的笔记,大约 45 分钟。"
SUBMISSIONS = [
    ("s1 完整版", "周二16点302教室智能体读书会,主题评测,带笔记,约45分钟。"),
    ("s2 精炼版", "周二16点302教室的读书会将讨论智能体评测。"),
    ("s3 答非所问", "302教室每周都有很多活动,欢迎参加。"),
    ("s4 丢了时间", "302教室读书会讨论评测,请带上笔记。"),
]
GOLD_KEYWORDS = ("周二", "16", "302")   # 单元测试断言:参考答案里的三处硬信息
RUBRIC = ("要点覆盖", "切题", "保留数字", "保留细节(笔记/45分钟)")

def code_grader(text):
    """确定性检查:三个关键词全命中才 pass(把参考答案当唯一真理)"""
    return all(k in text for k in GOLD_KEYWORDS)

def rubric_scores(text):
    """量规评分:每条 0–2 分(手写规则模拟一个 LLM 评审按量规会怎么给分)"""
    key = sum(1 for k in GOLD_KEYWORDS if k in text)                  # 要点覆盖
    ontopic = 0 if ("很多活动" in text or "欢迎" in text) else 2       # 是否答非所问
    digit = 2 if any(c.isdigit() for c in text) else 0                # 保留数字
    detail = 2 if ("笔记" in text or "45" in text) else 0             # 细节保留
    return [min(2, key), ontopic, digit, detail]

def part1():
    print("\n【1】代码评分器 vs. 量规评分器(p6–7:对错之外还有质量、部分得分)")
    print(f"  原通知:{NOTICE}")
    for name, text in SUBMISSIONS:
        ok = code_grader(text)
        scores = rubric_scores(text)
        print(f"  {name}:{text}")
        print(f"    代码评分器:{'pass' if ok else 'fail'}(关键词必须全命中)"
              f"   量规(0-2×4):{scores} 合计 {sum(scores)}/8")
    print(f"  量规四问:{'、'.join(RUBRIC)}")
    print("  结论:s1、s2 都 pass(代码评分器只说得出过/不过),量规却是 8/8 对 6/8;")
    print("        s4 被代码判 fail,量规仍有 7/8——丢的恰好是关键时间,其余都好。")
    print("        通过/失败之外还有部分得分与质量差异,这正是讲义 p7 列出的两道缝。")


# ───────────────────────── 【2】pass@k 与 pass^k ─────────────────────────
def pass_at_k(n, c, k):
    """pass@k = 1 - C(n-c,k)/C(n,k):从 n 次尝试抽 k 个,至少一个通过的概率(讲义 p85)"""
    return 1.0 - math.comb(n - c, k) / math.comb(n, k)

def pass_hat_k(n, c, k):
    """pass^k = C(c,k)/C(n,k):从 n 次尝试抽 k 个,全部通过的比例(讲义 p86)"""
    return math.comb(c, k) / math.comb(n, k)

def agent_report(agent):
    """agent: 任务名 -> 4 次尝试的 0/1 列表;返回 (平均, [pass@k], [pass^k]) for k=1..4"""
    n_tasks = len(agent)
    avg = sum(sum(t) / len(t) for t in agent.values()) / n_tasks
    ks = range(1, 5)
    pks = [sum(pass_at_k(len(t), sum(t), k) for t in agent.values()) / n_tasks for k in ks]
    hks = [sum(pass_hat_k(len(t), sum(t), k) for t in agent.values()) / n_tasks for k in ks]
    return avg, pks, hks

def part2():
    print("\n【2】pass@k 与 pass^k(p85–87)")
    print(f"  复现讲义例 1:n=5, c=2, k=3 → pass@3 = 1 - C(3,3)/C(5,3) = {pass_at_k(5, 2, 3):.0%}(讲义 = 90%)")
    print(f"  复现讲义例 2:n=5, c=3, k=2 → pass^2 = C(3,2)/C(5,2) = {pass_hat_k(5, 3, 2):.0%}(讲义 = 30%)")
    # 讲义 p87 的两个智能体:每任务 4 次尝试
    agent_a = {  # 掷硬币型:每个任务恰好 2 过 2 挂(照抄讲义网格)
        "任务1": [1, 0, 1, 0], "任务2": [0, 1, 0, 1], "任务3": [1, 1, 0, 0], "任务4": [0, 0, 1, 1],
    }
    agent_b = {  # 两个任务全过、两个任务全挂
        "任务1": [1, 1, 1, 1], "任务2": [1, 1, 1, 1], "任务3": [0, 0, 0, 0], "任务4": [0, 0, 0, 0],
    }
    avg_a, pks_a, hks_a = agent_report(agent_a)
    avg_b, pks_b, hks_b = agent_report(agent_b)
    print(f"  讲义 p87:Agent A(掷硬币型) 平均 {avg_a:.0%} → pass@2 = {pks_a[1]:.0%}, pass^2 = {hks_a[1]:.0%}")
    print(f"          Agent B(2 过 2 挂) 平均 {avg_b:.0%} → pass@2 = {pks_b[1]:.0%}, pass^2 = {hks_b[1]:.0%}")
    print("  逐个 k 看(k = 允许的尝试数):")
    print("      k:          1      2      3      4")
    print(f"    A: pass@k  {pks_a[0]:5.0%}  {pks_a[1]:5.0%}  {pks_a[2]:5.0%}  {pks_a[3]:5.0%}")
    print(f"    A: pass^k  {hks_a[0]:5.0%}  {hks_a[1]:5.0%}  {hks_a[2]:5.0%}  {hks_a[3]:5.0%}")
    print(f"    B: pass@k  {pks_b[0]:5.0%}  {pks_b[1]:5.0%}  {pks_b[2]:5.0%}  {pks_b[3]:5.0%}")
    print(f"    B: pass^k  {hks_b[0]:5.0%}  {hks_b[1]:5.0%}  {hks_b[2]:5.0%}  {hks_b[3]:5.0%}")
    print("  结论:两人平均都是 50%,但 A 的 pass@2 高达 83%(重试很有用)、pass^2 只有 17%;")
    print("        B 两个指标都是 50%(重试没用,可解出的任务每次都解出)——只报平均分不出性格。")


# ───────────────────────── 【3】位置偏差与平衡位置校准(BPC) ─────────────────────────
# 模拟评审:给回答打分 score = 质量 q + 位置加分(若在第一位);分高者胜(查表规则,不是真模型)
POS_BONUS = 0.8   # 「偏向第一个回答」的强度(讲义 p47:Claude-v1 默认提示下 75% 偏向第一个)

def judge_order_first(qa, qb):
    """A 在前的裁决;返回 (赢家, A 的得分, B 的得分)"""
    sa, sb = qa + POS_BONUS, qb
    return ("A" if sa >= sb else "B"), sa, sb

def judge_order_second(qa, qb):
    """B 在前的裁决(B 拿位置加分)"""
    sb, sa = qb + POS_BONUS, qa
    return ("B" if sb >= sa else "A"), sa, sb

def part3():
    print("\n【3】位置偏差:换序冲突率与 BPC(p47, p72–73)")
    n_pairs = 60
    pairs = []
    for _ in range(n_pairs):
        qa, qb = random.gauss(0, 1), random.gauss(0, 1)
        if abs(qa - qb) < 1e-9:
            qb += 0.1
        pairs.append((qa, qb))
    truth = ["A" if qa > qb else "B" for qa, qb in pairs]
    v12 = [judge_order_first(qa, qb)[0] for qa, qb in pairs]     # A 先评
    v21 = [judge_order_second(qa, qb)[0] for qa, qb in pairs]    # 对调后评
    conflicts = sum(1 for x, y in zip(v12, v21) if x != y)
    toward_first = sum(1 for w in v12 if w == "A") / n_pairs
    acc = sum(1 for w, t in zip(v12, truth) if w == t) / n_pairs
    print(f"  模拟评审(位置加分 {POS_BONUS})在 {n_pairs} 对回答上:")
    print(f"    冲突率 = (Σ 1[ER12≠ER21]) / N = {conflicts}/{n_pairs} = {conflicts / n_pairs:.1%}(讲义 p72 的公式)")
    print(f"    裁决偏向第一个回答(A 在前)的比例:{toward_first:.1%}   A 在前时的准确率:{acc:.1%}")
    # BPC(讲义 p73):两种顺序都评一遍,对每个回答把两次得分取平均,再加权比较
    bpc = []
    for qa, qb in pairs:
        sa = (judge_order_first(qa, qb)[1] + judge_order_second(qa, qb)[1]) / 2   # A 两序得分平均
        sb = (judge_order_first(qa, qb)[2] + judge_order_second(qa, qb)[2]) / 2   # B 两序得分平均
        bpc.append("A" if sa >= sb else "B")
    acc_bpc = sum(1 for w, t in zip(bpc, truth) if w == t) / n_pairs
    flipped = sum(1 for x, y in zip(v12, bpc) if x != y)
    print(f"  平衡位置校准(BPC:两序得分取平均)后:")
    print(f"    裁决被 BPC 纠正的题数:{flipped}/{n_pairs}   准确率:{acc:.1%} → {acc_bpc:.1%}")
    print("  结论:位置加分让换序就翻案(冲突率不为 0);BPC 把两种顺序都评一遍再平均,")
    print(f"        位置加分在平均里抵消(A、B 各得 +{POS_BONUS / 2:.1f}),评审退回只看质量。")


# ───────────────────────── 【4】冗长偏差与长度控制回归 ─────────────────────────
def sigmoid(x):
    return 1 / (1 + math.exp(-x))

def part4():
    print("\n【4】冗长偏差与长度控制回归(p75–78:等长反事实)")
    # 真实情况:4 个模型相对基线的真实强弱 theta(等长时真正的偏好),以及回答的典型长度差 z
    # z = tanh(长度差 / std),即讲义 p76 公式里经过归一化的长度项;每个模型的 z 有自己的典型值
    models = [("m1 简短但弱", -0.6, -0.30), ("m2 中庸", 0.0, 0.00),
              ("m3 冗长刷分", -0.15, 0.85), ("m4 冗长且强", 0.9, 0.80)]
    PHI_LEN = 0.55           # 裁判「有多看长度」(模拟偏爱长回答的裁判,讲义 p76 的长度项)
    N_JUDGE = 800            # 每个模型的裁判次数
    data = []                # (model_index, z, y);y=1 表示裁判判该模型胜
    for mi, (_, theta_true, mu_z) in enumerate(models):
        for _ in range(N_JUDGE):
            z = max(-0.95, min(0.95, random.gauss(mu_z, 0.35)))
            y = 1 if random.random() < sigmoid(theta_true + PHI_LEN * z) else 0
            data.append((mi, z, y))
    raw = [sum(y for m, _, y in data if m == mi) / N_JUDGE for mi in range(len(models))]
    # 长度控制:拟合 logit = theta_m + phi·z(讲义 p76 公式的 Model + Length 两项;梯度下降)
    theta = [0.0] * len(models)
    phi = 0.0
    lr, epochs = 0.5, 4000
    for _ in range(epochs):
        g = [0.0] * len(models)
        gp = 0.0
        for mi, z, y in data:
            err = sigmoid(theta[mi] + phi * z) - y
            g[mi] += err
            gp += err * z
        for mi in range(len(models)):
            theta[mi] -= lr * g[mi] / len(data)
        phi -= lr * gp / len(data)
    print(f"  裁判的长度偏好真值 phi = {PHI_LEN},拟合出 phi = {phi:.2f}(方向一致:裁判确实偏长)")
    print("  模型          真实等长胜率   原始胜率(被长度吹大)   长度控制胜率(等长反事实)")
    for (name, theta_true, _), rw, t in zip(models, raw, theta):
        print(f"  {name:<12}    {sigmoid(theta_true):5.0%}          {rw:5.0%}                    {sigmoid(t):5.0%}")
    def rank(vals):
        return [models[i][0] for i in sorted(range(len(models)), key=lambda i: -vals[i])]
    print(f"  真实强弱排名:{rank([sigmoid(m[1]) for m in models])}")
    print(f"  原始胜率排名:{rank(raw)}")
    print(f"  长度控制排名:{rank([sigmoid(t) for t in theta])}")
    print("  结论:冗长的 m3 靠长度把原始胜率抬到 m2 之上(排名被刷反);把长度差置零再预测,")
    print("        排名恢复真实强弱——这正是讲义里 AlpacaEval 0.94 → 0.98 背后的机制。")


# ───────────────────────── 【5】用一小把人工标签挑选并加权裁判(AutoMetrics) ─────────────────────────
def pearson(xs, ys):
    n = len(xs)
    mx, my = sum(xs) / n, sum(ys) / n
    cov = sum((x - mx) * (y - my) for x, y in zip(xs, ys))
    vx = math.sqrt(sum((x - mx) ** 2 for x in xs))
    vy = math.sqrt(sum((y - my) ** 2 for y in ys))
    return cov / (vx * vy) if vx and vy else 0.0

def part5():
    print("\n【5】用 40 个人工标签挑裁判、配权重(AutoMetrics 思想,p79–81)")
    n = 40
    # 造 40 条「旅行规划」候选文本:每条随机覆盖 4 个要点中的若干个
    ASPECTS = ("文化", "价格", "交通", "住宿")
    texts = []
    for _ in range(n):
        k = random.randint(1, 4)
        picked = random.sample(ASPECTS, k)
        texts.append("、".join(picked) + " 已规划")
    # 人工标签:这位用户只认可「同时谈到文化且价格」的规划(10% 噪声)
    human = []
    for t in texts:
        good = ("文化" in t and "价格" in t)
        human.append(1 if random.random() < (0.9 if good else 0.1) else 0)
    # 候选指标(输出都在 [0,1]);「裁判」均为查表/规则模拟,不是真模型
    cands = {}
    cands["规则:要点覆盖率"] = [sum(1 for a in ASPECTS if a in t) / 4 for t in texts]
    cands["规则:只看交通住宿"] = [(("交通" in t) + ("住宿" in t)) / 2 for t in texts]
    cands["裁判A(查表)"] = [max(0.0, min(1.0, random.gauss(0.62 * (h or 0) + 0.25, 0.18))) for h in human]
    cands["裁判B(查表)"] = [max(0.0, min(1.0, random.gauss(0.5, 0.28))) for _ in texts]      # 与标签无关
    cands["裁判C(查表)"] = [max(0.0, min(1.0, random.gauss(0.25 + 0.4 * h, 0.15))) for h in human]
    cands["裁判D(查表)"] = [max(0.0, min(1.0, random.gauss(0.55 - 0.5 * h, 0.18))) for h in human]  # 反着打分
    print(f"  人工标签 {n} 条(点赞/点踩);候选指标与人工标签的 Pearson 相关:")
    ranked = sorted(cands, key=lambda k: -pearson(cands[k], human))
    for k in ranked:
        print(f"    {k:<16} r = {pearson(cands[k], human):+.3f}")
    best, second = ranked[0], ranked[1]
    wbest, rcomb = max(((w / 20, pearson([w / 20 * a + (1 - w / 20) * b
                                          for a, b in zip(cands[best], cands[second])], human))
                        for w in range(21)), key=lambda t: t[1])
    rbest = pearson(cands[best], human)
    print(f"  把前两名凸组合:w·({best}) + (1-w)·({second}) → 最优 w = {wbest:.2f},r = {rcomb:+.3f}")
    print(f"  单指标最好 r = {rbest:+.3f} → 组合后 {rcomb:+.3f}({'更高' if rcomb > rbest else '持平,受样本噪声影响'})")
    print("  结论:不到 100 个人工标签,就足以把贴人的裁判挑出来、再把两个指标加权成一个更好的——")
    print("        讲义里 AutoMetrics 用 MetricBank + PLS 回归做的是同一件事,只是规模更大。")


# ───────────────────────── 【6】G-Eval 式的概率加权打分 ─────────────────────────
def part6():
    print("\n【6】G-Eval 式打分:argmax vs. 概率加权(p28)")
    # 「裁判」对三份摘要分别在「连贯性」量规上给 1–5 分的伪概率分布(查表模拟)
    judge_dist = {
        "摘要 X(支离破碎)": [0.55, 0.25, 0.15, 0.04, 0.01],
        "摘要 Y(大体通顺)": [0.02, 0.10, 0.50, 0.30, 0.08],
        "摘要 Z(浑然一体)": [0.00, 0.01, 0.08, 0.35, 0.56],
    }
    print("  量规:连贯性 1–5;裁判对每个分数给出概率(模拟 G-Eval 拿到的似然)")
    weighted_all = {}
    for name, dist in judge_dist.items():
        argmax = max(range(1, 6), key=lambda i: dist[i - 1])
        weighted = sum(i * p for i, p in enumerate(dist, start=1))
        weighted_all[name] = weighted
        print(f"    {name}  分布 {['%.2f' % p for p in dist]} → argmax = {argmax}  加权 = {weighted:.2f}")
    print("  (讲义 p28 的示例:分布落在 1–5 之间,加权总分 2.59——比任何单个整数都细)")
    print(f"  加权分排序:{sorted(weighted_all, key=lambda k: weighted_all[k])}")
    print("  结论:argmax 把 X 硬压到 1 分;加权分保住了三者的连续差距,排序相同但分辨率更高,")
    print("        这正是 G-Eval「对 1–5 的似然做加权平均」的目的。")


def main():
    print("第十五讲配套实验 judge_mini.py:所有「评审」均为手写规则/查表模拟,非真实 LLM。")
    part1()
    part2()
    part3()
    part4()
    part5()
    part6()


if __name__ == "__main__":
    main()
