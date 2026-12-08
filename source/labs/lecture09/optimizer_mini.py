#!/usr/bin/env python3
"""第九讲(Optimization)配套小实验:零依赖模拟提示优化与组相对策略优化(GRPO)。

对应官方讲义 lecture09.pdf 的几块内容:
  - 提示顺序敏感 + 用熵挑顺序(GlobalE / LocalE)        —— 讲义 p15–18(Lu et al., 2022)
  - DSPy 式引导少样本 + 搜索组合                         —— 讲义 p21–22(Khattab et al., 2023)
  - OPRO 式迭代优化 与 MIPROv2 式信念(代理模型)搜索     —— 讲义 p24、p48–57
  - GRPO 的组优势 z-score:Â = (R − mean) / std          —— 讲义 p92–93
  - SFT vs RL vs 在线策略蒸馏的三种监督信号              —— 讲义 p98–100

运行:python3 optimizer_mini.py;只用 Python 标准库;固定随机种子,输出可复现。
注意:脚本里没有任何真模型——「LLM」全部用确定性规则 + 哈希噪声模拟,详见 README。"""
import hashlib
import itertools
import math
import random


def u32(data):
    """把字节哈希成 [0,1) 的确定性均匀数——给「模拟 LLM」当噪声源。"""
    h = hashlib.blake2b(data, digest_size=8).digest()
    return int.from_bytes(h, "big") / 2 ** 64

def sigmoid(x):
    return 1.0 / (1.0 + math.exp(-x))
def entropy(probs):
    return -sum(p * math.log(p) for p in probs if p > 1e-12)


# ───────────────────────── 语料:一个玩具情感分类任务 ─────────────────────────
LEXICON = {"棒": 2.0, "惊艳": 1.6, "喜爱": 1.8, "推荐": 1.2, "喜欢": 1.0, "不错": 0.8,
           "精美": 0.9, "用心": 1.0, "真实": 0.6, "差": -2.0, "糟糕": -1.6, "讨厌": -1.8,
           "失望": -1.2, "无聊": -1.0, "拖沓": -0.8, "混乱": -0.9, "平淡": -0.5,
           "平庸": -0.6, "尴尬": -1.0, "瑕疵": -0.7}

class Ex:
    def __init__(self, pid, text, label):
        self.id, self.text, self.label = pid, text, label  # label: 1 正 / 0 负
        self.base = sum(w for t, w in LEXICON.items() if t in text)


TRAIN = [Ex("t%02d" % i, t, y) for i, (t, y) in enumerate([
    ("画面精美,剧情也不错,推荐", 1), ("节奏拖沓,看得很无聊", 0), ("配乐惊艳,我非常喜爱", 1),
    ("剧本混乱,令人失望", 0), ("演员演技不错,值得一看", 1), ("特效糟糕,我讨厌这种风格", 0),
    ("整体平淡,但足够用心", 1), ("剪辑混乱,看着很累", 0), ("故事棒极了,强烈推荐", 1),
    ("台词无聊,情节拖沓", 0), ("画面精美,我喜欢这种画风", 1), ("表演平淡,结局失望", 0),
    ("细节丰富,非常棒", 1), ("节奏糟糕,越看越无聊", 0), ("配乐不错,氛围到位", 1),
    ("剧本平淡,缺乏惊喜", 0)])]

# 探测集:12 条,9 正 3 负;特意放了几条词面很弱的「边界样本」(分数绝对值 0.3–0.5)
PROBE = [Ex("q%02d" % i, t, y) for i, (t, y) in enumerate([
    ("演出惊艳,我深深喜爱", 1), ("镜头语言非常棒", 1), ("很喜欢这部片子的质感", 1),
    ("细节用心,整体平淡", 1), ("画面精美,配乐不错", 1), ("故事真实,值得推荐", 1),
    ("节奏舒服,还算用心", 1), ("细节用心,虽有小瑕疵", 1), ("表演平庸,好在剧情用心", 1),
    ("情节混乱,让人失望", 0), ("台词尴尬,节奏拖沓", 0), ("不算难看,但也平淡", 0)])]

# ───────────────────────── 模拟 LLM:词面分数 + 与提示相关的噪声 ─────────────────────────
def mock_prob(order, ex, amp=None):
    """返回「预测为正面」的概率。base 是词面分数;amp 刻画这个提示(顺序 /
    示例组合)的干扰强度:提示越好 → amp 越小,边界样本越不容易被翻错——
    这就是「好提示」在本模拟里的全部含义。"""
    if amp is None:
        amp = 0.05 + 1.05 * u32("|".join(order).encode())   # 每个提示一个固有噪声幅度
    noise = amp * (2 * u32(("|".join(order) + "#" + ex.id).encode()) - 1)
    return sigmoid(4.0 * (ex.base + noise))


def predict_label(order, ex, amp=None):
    return 1 if mock_prob(order, ex, amp) > 0.5 else 0

# ─────────────────────【1】顺序敏感性与熵选择(Lu et al., 2022,p15–18) ─────────────────────
def part1():
    print("\n【1】提示顺序敏感:24 种顺序,只看模型自己的输出分布挑顺序(不用真值标签)")
    demo_ids = ["t%02d" % i for i in range(4)]
    rows = []
    for perm in itertools.permutations(demo_ids):
        order = list(perm)
        labels, local_e = [], 0.0
        for ex in PROBE:
            p = mock_prob(order, ex)
            labels.append(1 if p > 0.5 else 0)
            local_e += entropy([p, 1 - p])             # LocalE:每个样本的预测置信度
        acc = sum(1 for ex, lab in zip(PROBE, labels) if lab == ex.label) / len(PROBE)
        pos_frac = sum(labels) / len(labels)
        glob_e = entropy([pos_frac, 1 - pos_frac])         # GlobalE:标签分布的熵
        rows.append((order, local_e / len(PROBE), glob_e, acc))
    rows.sort(key=lambda r: r[1])
    accs = [r[3] for r in rows]
    lo = sum(r[3] for r in rows[:5]) / 5                   # 局部熵最低的 5 个顺序
    hi = sum(r[3] for r in rows[-5:]) / 5                  # 局部熵最高的 5 个顺序
    print(f"  同一组示例,24 种顺序的准确率范围:{min(accs):.2f} ~ {max(accs):.2f}")
    print(f"  局部熵 LocalE 最低的 5 个顺序:平均准确率 {lo:.2f}")
    print(f"  局部熵 LocalE 最高的 5 个顺序:平均准确率 {hi:.2f}")
    best = rows[0]
    print(f"  按熵选出的顺序 {'+'.join(best[0])}:LocalE={best[1]:.3f} GlobalE={best[2]:.3f}"
          f" → 准确率 {best[3]:.2f}(真值只用来事后验证)")

# ─────────────────────【2】DSPy 式引导少样本 + 搜索组合(p21–22) ─────────────────────
def part2():
    print("\n【2】引导少样本:跑训练集 → 保留通过指标的轨迹 → 搜索示例组合")
    pool = []
    for ex in TRAIN:   # 引导阶段:每条训练样本「采样」最多 4 次(不同哈希噪声 = 不同采样),
        for k in range(4):  # 保留第一条预测正确的轨迹——拒绝采样(rejection sampling)
            if predict_label(["boot%d" % k], ex, amp=0.9) == ex.label:
                pool.append((ex.id, ex.text, ex.label)); break
    print(f"  训练集 {len(TRAIN)} 条 × 每条最多 4 次采样 → 收到 {len(pool)} 条成功轨迹")
    # 三种少样本配置在同一批探测题上打分。模拟规则:示例的作用是把提示噪声调小
    # (无 amp=1.00 / 随机 amp=0.80 / 引导 amp=0.10),对应讲义 p22 表 1 的现象。
    def acc_with(amp):
        hit = sum(predict_label(["few"], ex, amp=amp) == ex.label for ex in PROBE)
        return hit / len(PROBE)
    acc_none, acc_rand, acc_boot = acc_with(1.00), acc_with(0.80), acc_with(0.10)
    print(f"  无示例准确率 {acc_none:.2f} | 随机示例 {acc_rand:.2f} | 引导示例 {acc_boot:.2f}")
    # 搜索阶段:从成功轨迹池取 6 条,穷举所有 3 条组合;每个组合有自己的噪声幅度
    pool = pool[:6]
    scores = []
    for combo in itertools.combinations(pool, 3):
        ids = [c[0] for c in combo]
        amp = 0.10 + 0.70 * u32(("+".join(ids)).encode())
        hit = sum(predict_label(ids, ex, amp=amp) == ex.label for ex in PROBE)
        scores.append((hit / len(PROBE), ids))
    scores.sort(reverse=True)
    avg = sum(s for s, _ in scores) / len(scores)
    print(f"  穷举 C({len(pool)},3)={len(scores)} 个组合:最好 {scores[0][0]:.2f}"
          f"(组合 {'+'.join(scores[0][1])}),平均 {avg:.2f},最差 {scores[-1][0]:.2f}")

# ─────────────────────【3】OPRO 迭代 与 MIPROv2 信念搜索(p24、p48–57) ─────────────────────
# 12 条候选指令的隐藏质量(顺序打乱,相邻差异大),下标即「指令 i」;指令文本见 README
QUALITY = [0.86, 0.35, 0.62, 0.20, 0.75, 0.50, 0.95, 0.44, 0.68, 0.28, 0.57, 0.80]

def part3():
    print("\n【3】OPRO 式迭代 vs 随机搜索;MIPROv2 式信念(代理模型)搜索")
    finals_opro, finals_rand = [], []
    for run in range(5):
        rng = random.Random(1000 + run)

        def ev(i):
            return QUALITY[i] + rng.gauss(0, 0.20)         # 评测有噪声,不是真值
        # OPRO:看着「指令—分数」历史,把大部分评测预算花在历史最优附近
        hist, best = [], -1.0
        for _ in range(16):
            if hist and rng.random() < 0.7:
                i = hist[rng.randrange(min(3, len(hist)))][1]
            else:
                i = rng.randrange(len(QUALITY))
            s = ev(i)
            hist.append((s, i)); hist.sort(reverse=True); hist = hist[:5]
            best = max(best, s)
        finals_opro.append(best)
        best = -1.0                                    # 随机搜索:同样的评测预算
        for _ in range(16):
            best = max(best, ev(rng.randrange(len(QUALITY))))
        finals_rand.append(best)
    print(f"  OPRO 式(16 次评测 × 5 轮):找到的指令平均最优得分 {sum(finals_opro) / 5:.3f}")
    print(f"  纯随机搜索(同预算)      :找到的指令平均最优得分 {sum(finals_rand) / 5:.3f}")
    # MIPROv2:指令 × 示范组 的组合;贝叶斯代理 = 每个臂一个 Beta 后验,Thompson 采样
    rng = random.Random(7)
    demo_quality = [0.35, 0.50, 0.62, 0.80, 0.92]          # 5 组示范的隐藏质量
    def true_score(i, d):
        return 0.6 * QUALITY[i] + 0.4 * demo_quality[d]
    def minibatch(i, d):                                   # 4 条样本的 0/1 结果
        p = sigmoid(4.0 * (true_score(i, d) - 0.5))
        return [1 if rng.random() < p else 0 for _ in range(4)]

    a_i = [1.0] * len(QUALITY); b_i = [1.0] * len(QUALITY)
    a_d = [1.0] * len(demo_quality); b_d = [1.0] * len(demo_quality)
    evals = 0
    for step in range(50):                                 # 50 个 minibatch
        si = [rng.betavariate(a_i[i], b_i[i]) for i in range(len(QUALITY))]
        sd = [rng.betavariate(a_d[d], b_d[d]) for d in range(len(demo_quality))]
        i = max(range(len(QUALITY)), key=lambda k: 0.6 * si[k])
        d = max(range(len(demo_quality)), key=lambda k: 0.4 * sd[k])
        for outcome in minibatch(i, d):
            evals += 1
            a_i[i] += outcome; b_i[i] += 1 - outcome
            a_d[d] += outcome; b_d[d] += 1 - outcome
    mean_i = [a / (a + b) for a, b in zip(a_i, b_i)]
    mean_d = [a / (a + b) for a, b in zip(a_d, b_d)]
    n_d = len(demo_quality)
    fi, fd = max(((0.6 * mean_i[i] + 0.4 * mean_d[d], i, d)
                  for i in range(len(QUALITY)) for d in range(n_d)))[1:]
    glob = max(((true_score(i, d), i, d) for i in range(len(QUALITY)) for d in range(n_d)))
    rand_best = sum(max(true_score(rng.randrange(len(QUALITY)), rng.randrange(n_d))
                        for _ in range(50)) for _ in range(5)) / 5
    print(f"  MIPROv2 式:{evals} 条样本评测(50 个 minibatch × 4)→ 信念最优组合"
          f" 指令{fi}+示范组{fd},真实得分 {true_score(fi, fd):.3f}")
    print(f"  全量最优组合:指令{glob[1]}+示范组{glob[2]},真实得分 {glob[0]:.3f};"
          f"等预算(50 个组合)随机搜索的平均最优 {rand_best:.3f}")

# ─────────────────────【4】GRPO 组优势(p92–93) ─────────────────────
def part4():
    print("\n【4】GRPO:一组 G 个输出,奖励做 z-score 得到组优势")
    answers = [42, 44, 46, 48, 50, 52, 56, 58]  # 候选答案;可验证奖励:等于 50 才得 1
    logits = [0.0] * len(answers)
    logits[answers.index(56)] = 0.4                  # 初始策略偏爱一个错误答案
    logits[answers.index(50)] = 0.2
    lr, G, rng = 0.5, 8, random.Random(42)
    def sample_group():
        picks = []
        for _ in range(G):
            weights = [math.exp(l) for l in logits]
            r, acc = rng.random() * sum(weights), 0.0
            for j, w in enumerate(weights):
                acc += w
                if acc >= r:
                    picks.append(j)
                    break
        return picks
    def rewards_of(picks):
        return [1.0 if answers[j] == 50 else 0.0 for j in picks]

    for _ in range(50):  # 找第一个「组内有差异」的组来展示 z-score
        picks = sample_group()
        rewards = rewards_of(picks)
        if max(rewards) != min(rewards):
            break
    mean_r = sum(rewards) / G
    std_r = math.sqrt(sum((r - mean_r) ** 2 for r in rewards) / G)
    adv = [(r - mean_r) / std_r for r in rewards]
    print(f"  某组 G={G} 个输出:奖励 {rewards} → 组均值 {mean_r:.3f},标准差 {std_r:.3f}")
    print(f"  组优势 z-score:Â = (R − {mean_r:.2f}) / {std_r:.2f} → "
          f"{[round(a, 2) for a in adv]}")
    print("  答对的输出优势为正(被推高),答错的为负(被压低)")
    for step in range(1, 301):
        picks = sample_group()
        rewards = rewards_of(picks)
        mean_r = sum(rewards) / G
        std_r = math.sqrt(sum((r - mean_r) ** 2 for r in rewards) / G)
        if std_r > 1e-9:                             # 全组同分 → 优势全 0,没有学习信号
            for j in set(picks):
                a_sum = sum((r - mean_r) / std_r
                            for j2, r in zip(picks, rewards) if j2 == j)
                logits[j] += lr * a_sum / G
        if step in (100, 200, 300):
            p50 = math.exp(logits[answers.index(50)]) / sum(math.exp(l) for l in logits)
            print(f"  第 {step:>3} 组:组平均奖励 {mean_r:.3f},P(答对 50)={p50:.2f}")
    zero = 0
    for _ in range(200):
        rewards = rewards_of(sample_group())
        if max(rewards) == min(rewards):
            zero += 1
    print(f"  训练后 200 个组里有 {zero} 个组奖励全相同(优势全 0,不产生梯度)"
          f"——GRPO「组内没差异就没信号」的性质")

# ─────────────────【5】SFT vs RL vs 在线策略蒸馏的三种信号(p98–100) ─────────────────
def part5():
    print("\n【5】三种权重优化的监督信号:SFT(离策略稠密)/ RL(在策略稀疏)/ 在线策略蒸馏")
    path = ["7", "×", "6", "=", "42", "完"]          # 教师会走的正确路径(答案 42)
    vocab = sorted(set(path + ["24", "48", "+"]))    # 候选词元表(9 个)
    teacher = []                                     # 教师分布:0.9 压在正确词元上
    for t in path:
        probs = {w: 0.1 / (len(vocab) - 1) for w in vocab if w != t}
        probs[t] = 0.9; teacher.append(probs)

    def student_prob(pos, token):
        """没学好的学生:分布扁平,正确词元只比别的词元高一点点。"""
        return 0.22 if token == path[pos] else 0.78 / (len(vocab) - 1)

    rng = random.Random(42)
    def student_sample():
        seq = []
        for pos in range(len(path)):
            w = [student_prob(pos, tok) for tok in vocab]
            r, acc = rng.random() * sum(w), 0.0
            for k, ww in enumerate(w):
                acc += ww
                if acc >= r:
                    seq.append(vocab[k])
                    break
        return seq

    # SFT 信号:教师在正确路径的每个词元上给监督;看学生在这些词元上的概率
    sft_p = [student_prob(pos, path[pos]) for pos in range(len(path))]
    print(f"  SFT:教师在『{''.join(path)}』的每个词元上给监督;学生在这些词元上的平均概率 "
          f"{sum(sft_p) / len(sft_p):.2f} → 低:监督大多落在学生本来不太会选的词上(离策略)")
    # RL 信号:学生自己采样整条序列,整条序列只换来一个 0/1 奖励
    trials = [student_sample() for _ in range(300)]
    hits = sum(1 for s in trials if s == path)
    print(f"  RL :学生自己采样 300 条完整序列,只有 {hits} 条的奖励是 1"
          f"(平均奖励 {hits / 300:.3f})→ 在策略,但整条序列只有一个标量(稀疏)")
    seq = trials[0]                                    # 在线策略蒸馏:学生轨迹上的教师逐词元概率
    tprob = [teacher[pos].get(seq[pos], 0.0) for pos in range(len(seq))]
    print(f"  OPD:学生自己的轨迹『{''.join(seq)}』,教师概率逐词元都有定义:"
          f"{[round(p, 2) for p in tprob]}(均值 {sum(tprob) / len(tprob):.2f})")
    print("      → 在策略且稠密:学生走歪的每个词元上都有一份「教练点评」,而 RL 整条轨迹只有 1 个标量")

def main():
    print("=" * 66)
    print("第九讲配套实验:优化(提示/权重/智能体)的五个核心机制,零依赖模拟")
    print("=" * 66)
    part1()
    part2()
    part3()
    part4()
    part5()
    print("\n注:所有「模型」都是确定性规则 + 哈希噪声的模拟,不是真 LLM;固定随机种子,重跑输出完全一致。")


if __name__ == "__main__":
    main()
