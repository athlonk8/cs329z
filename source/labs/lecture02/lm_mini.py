#!/usr/bin/env python3
"""第二讲(LLMs for Builders)配套小实验:零依赖实现温度采样、解码策略、交叉熵与注意力。

对应官方讲义 lecture02.pdf 的几块内容:
  - softmax 与温度 T:重塑下一个词元的分布        —— 讲义「Temperature」(p20)
  - 贪心 / top-k / top-p 三种解码策略             —— 讲义 p15–19
  - 链式法则、连乘下溢与交叉熵损失                 —— 讲义 p7–8、p99–100
  - 因果掩码与 softmax(QK^T/√d_k)V               —— 讲义 p36–40
  - 线性注意力 Q(K^T V)、状态更新与 KV cache 内存  —— 讲义 p66–67、p87

运行:  python3 lm_mini.py
只用 Python 标准库;「语言模型」全部用讲义里公布的真实概率查表模拟,不调用任何模型、不联网。
"""
import math
import random

# ───────────── 「模型」:讲义里公布的下一词元分布(查表模拟,不是真模型) ─────────────
# p16:「The class was about」之后的下一词元分布(讲义展示了前 10 个词元,合计 0.9895,
#      其余概率质量在词表的其他词元上;这里按前 10 项重新归一化后使用)
P_ABOUT = [("to", 0.3171), ("as", 0.0491), ("the", 0.036), ("a", 0.033), ("two", 0.0147),
           ("how", 0.0124), ("getting", 0.0101), ("three", 0.01), ("time", 0.0091), ('"', 0.0081)]
# p18:接上「to」之后的下一词元分布(同样取前 10 项)
P_TO = [("be", 0.1501), ("begin", 0.0855), ("go", 0.0627), ("start", 0.0496), ("get", 0.0390),
        ("become", 0.0342), ("enter", 0.0313), ("take", 0.0220), ("end", 0.0192), ("graduate", 0.0180)]


def normalize(pairs):
    """把讲义展示的前 10 项重新归一化成完整的分布(其余词元被忽略,见 README 的诚实说明)"""
    total = sum(p for _, p in pairs)
    return [(t, p / total) for t, p in pairs]


def softmax(z, temperature=1.0):
    m = max(z)
    exps = [math.exp((x - m) / temperature) for x in z]
    s = sum(exps)
    return [e / s for e in exps]


# ───────────── 【1】softmax 与温度:分布的形状随 T 变化(讲义 p20) ─────────────
def part1_temperature():
    print("【1】温度 T:同一组 logits,分布形状大不同(讲义 p20 用 T=0.1/0.5/1.0/2.0)")
    # 讲义 p20 的例句是 "I am tired, I will take a ___",候选词 nap/break/rest/bath/shower;
    # 讲义图里没有给数值,这里自拟一组 logits 只为重现「低温变尖、高温变平」的定性效果。
    words = ["nap", "break", "rest", "bath", "shower"]
    logits = [3.0, 1.5, 0.9, 0.6, 0.5]
    for T in (0.1, 0.5, 1.0, 2.0):
        p = softmax(logits, T)
        top = max(zip(words, p), key=lambda wp: wp[1])
        print(f"  T={T:<4} nap 概率 = {p[0] * 100:6.2f}%   最大词元 = {top[0]}({top[1] * 100:.2f}%)"
              f"   其余各词 = {' '.join(f'{w}:{q * 100:.1f}' for w, q in zip(words[1:], p[1:]))}")
    print("  结论:T→0 分布退化成贪心(全押 nap);T 变大分布变平,低概率词元开始有机会。")


# ───────────── 【2】解码策略:贪心 / top-k / top-p(讲义 p15–19) ─────────────
def truncate_topk(pairs, k):
    return pairs[:k]


def truncate_topp(pairs, p):
    """核采样:取累计概率达到 p 的最小前缀集合"""
    out, cum = [], 0.0
    for t, q in pairs:
        out.append((t, q))
        cum += q
        if cum >= p:
            break
    return out


def sample(pairs, rng):
    r, cum = rng.random(), 0.0
    for t, q in pairs:
        cum += q
        if r <= cum:
            return t
    return pairs[-1][0]


def part2_sampling():
    print("\n【2】解码策略:在讲义 p16 的真实分布上采样(前 10 项已归一化)")
    dist = normalize(P_ABOUT)
    print("  归一化后的分布:" + ", ".join(f"{t}:{p:.4f}" for t, p in dist))
    print(f"  贪心          → {max(dist, key=lambda wp: wp[1])[0]}(直接取概率最大的词元)")
    for k in (1, 3, 5):
        sub = truncate_topk(dist, k)
        print(f"  top-k k={k}     → 候选 {len(sub)} 个: {[t for t, _ in sub]}")
    for p in (0.35, 0.5, 0.9):
        sub = truncate_topp(dist, p)
        cum = sum(q for _, q in sub)
        print(f"  top-p p={p:<4} → 候选 {len(sub)} 个: {[t for t, _ in sub]}(累计概率 {cum:.3f})")
    print("  注:讲义原始数字里 to 占 0.3171(约 1/3);按前 10 项归一化后它独占 0.63,")
    print("      所以 top-p 取 p=0.5 时只剩它一个,p=0.9 也只取到前 5 个词元。")
    rng = random.Random(42)
    print("  固定种子随机采样 6 次两步生成(The class was about → ? → ?):")
    for i in range(6):
        w1 = sample(dist, rng)
        step2 = sample(normalize(P_TO), rng) if w1 == "to" else "(无后继分布表,停)"
        print(f"    #{i + 1}: The class was about {w1} {step2}")
    print("  结论:贪心每次都得到 to be;采样策略在同一条分布上产生多样的合法句子。")


# ───────────── 【3】链式法则、连乘下溢与交叉熵(讲义 p7–8、p99–100) ─────────────
def part3_loss():
    print("\n【3】链式法则与交叉熵损失")
    probs = [p for _, p in normalize(P_ABOUT)]
    product = 1.0
    for p in probs:
        product *= p
    logsum = sum(math.log(p) for p in probs)
    print(f"  10 个词元概率连乘  = {product:.3e}(乘到后面直接沉底)")
    print(f"  对数之和 exp(Σlog) = {math.exp(logsum):.3e}(两者一致,但 Σlog 不会下溢)")
    print("  讲义 p8 同样的演示:整句连乘得到 1.2e-17,所以实践改为 Σ log p。")
    p_how = 0.0124                      # 讲义 p99:数据里真实的下一个词元 how,模型只给了 0.0124
    print(f"  交叉熵(单目标):L = -log p(how) = -log({p_how})")
    print(f"    以 10 为底(讲义 p99 的写法):{-math.log10(p_how):.3f}  ← 讲义给出的 1.907")
    print(f"    以 e 为底(工程实践惯例):{-math.log(p_how):.3f}")
    print("  结论:交叉熵公式 L=-Σ y_i log p_i 里 y 只有一个 1,所以损失就是 -log p(真实词元)。")


# ───────────── 【4】因果掩码与 softmax(QK^T/√d_k)V(讲义 p36–40) ─────────────
THE, CLASS_, WAS, ABOUT = "The", "class", "was", "about"
# 手工设定的 4×4 词元表示与对角投影矩阵(数字是编的,机制与讲义一致)
EMB = [[0.8, 0.1, 0.2, 0.3], [0.2, 0.9, 0.1, 0.4], [0.5, 0.3, 0.8, 0.2], [0.1, 0.6, 0.4, 0.7]]
WQ = [1.0, 0.5, 0.8, 0.3]
WK = [0.6, 1.0, 0.4, 0.9]
WV = [0.9, 0.4, 1.0, 0.5]


def mat_vec(M, scale, v):
    return [sum(M[i][j] * scale[j] * v[j] for j in range(len(v))) for i in range(len(M))]


def attention(Q, K, V, mask=True, scale_sqrt_dk=True):
    d_k = len(Q[0])
    n = len(Q)
    out, weights = [], []
    for i in range(n):
        scores = []
        for j in range(n):
            if mask and j > i:                       # 因果掩码:看不到未来(p37)
                scores.append(float("-inf"))
            else:
                s = sum(Q[i][t] * K[j][t] for t in range(d_k))
                if scale_sqrt_dk:                    # ÷√d_k(p38)
                    s /= math.sqrt(d_k)
                scores.append(s)
        m = max(scores)
        exps = [math.exp(s - m) if s != float("-inf") else 0.0 for s in scores]
        tot = sum(exps)
        w = [e / tot for e in exps]                  # softmax(p39)
        weights.append(w)
        out.append([sum(w[j] * V[j][t] for j in range(n)) for t in range(d_k)])
    return out, weights


def part4_attention():
    print("\n【4】因果注意力:softmax(QK^T/√d_k)V,词元序列 The class was about")
    Q = [[x * w for x, w in zip(row, WQ)] for row in EMB]
    K = [[x * w for x, w in zip(row, WK)] for row in EMB]
    V = [[x * w for x, w in zip(row, WV)] for row in EMB]
    _, w_causal = attention(Q, K, V, mask=True)
    print("  因果注意力权重(行=当前词元,列=被看的词元,上三角必须全为 0):")
    for name, row in zip((THE, CLASS_, WAS, ABOUT), w_causal):
        print(f"    {name:<6} " + " ".join(f"{x:.3f}" for x in row) + f"   行和={sum(row):.3f}")
    print("  每一行都是一个和为 1 的分布,且上三角全 0:任何位置都看不见未来的词元。")
    o_masked, _ = attention(Q, K, V, mask=True)
    o_full, w_full = attention(Q, K, V, mask=False)
    diff = max(abs(a - b) for rm, rf in zip(o_masked, o_full) for a, b in zip(rm, rf))
    print(f"  去掉掩码后,class 一行的权重变为 " + " ".join(f"{x:.3f}" for x in w_full[1])
          + f"(因果版是 " + " ".join(f"{x:.3f}" for x in w_causal[1]) + ":后两位被掩码压成 0)")
    print(f"  去掉掩码前后,输出向量的最大差 = {diff:.4f} —— 掩码确实改变了后续位置的输出。")
    o_noscale, w_noscale = attention(Q, K, V, mask=True, scale_sqrt_dk=False)
    print(f"  不除以 √d_k 时 about 行权重变为 " + " ".join(f"{x:.3f}" for x in w_noscale[3])
          + f"(除以 √d_k 后是 " + " ".join(f"{x:.3f}" for x in w_causal[3]) + ")")


# ───────────── 【5】线性注意力:换结合律、状态更新与内存(讲义 p66–67、p87) ─────────────
def part5_linear():
    print("\n【5】线性注意力:丢 softmax、换结合律,状态 S = K^T V 的滚动更新")
    Q = [[x * w for x, w in zip(row, WQ)] for row in EMB]
    K = [[x * w for x, w in zip(row, WK)] for row in EMB]
    V = [[x * w for x, w in zip(row, WV)] for row in EMB]
    d = len(Q[0])
    # 批处理视角:对每个位置 t,output_t = q_t · (K[:t+1]^T · V[:t+1]) —— 先算 K^T V
    batch = []
    for t in range(len(Q)):
        S = [[sum(K[j][a] * V[j][b] for j in range(t + 1)) for b in range(d)] for a in range(d)]
        batch.append([sum(Q[t][a] * S[a][b] for a in range(d)) for b in range(d)])
    # 顺序视角:讲义 p75–82 的状态滚动:S ← S + k^T v;output = q · S
    seq, S = [], [[0.0] * d for _ in range(d)]
    for t in range(len(Q)):
        for a in range(d):
            for b in range(d):
                S[a][b] += K[t][a] * V[t][b]
        seq.append([sum(Q[t][a] * S[a][b] for a in range(d)) for b in range(d)])
    diff = max(abs(a - b) for rb, rs in zip(batch, seq) for a, b in zip(rb, rs))
    print(f"  两种算法(Q(K^T V) 前缀积 vs. 状态逐词元累加)最大差 = {diff:.2e} —— 完全等价")
    print("  这正是讲义 p67 说的:乘法满足结合律,先算 K 和 V 的乘积。")
    print("\n  内存对账(讲义 p87:KV cache 随 n 线性增长,线性注意力状态是常数)")
    d_model = 64
    print(f"  设每头维度 d={d_model},缓存 K 和 V 两个矩阵:")
    print(f"  {'序列长度 n':>10} | {'KV cache 存的数 2·n·d':>22} | {'线性状态 d·d(常数)':>20}")
    for n in (10, 100, 1_000, 10_000, 100_000):
        print(f"  {n:>10} | {2 * n * d_model:>22,} | {d_model * d_model:>20,}")
    print("  结论:n 到 10 万时 KV cache 已要存上千万个数,线性注意力状态永远是 4096 个。")


def main():
    part1_temperature()
    part2_sampling()
    part3_loss()
    part4_attention()
    part5_linear()
    print("\n全部 5 部分跑完:分布 → 采样 → 损失 → 因果注意力 → 线性注意力与内存。")


if __name__ == "__main__":
    main()
