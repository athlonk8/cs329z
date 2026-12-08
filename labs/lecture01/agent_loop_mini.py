#!/usr/bin/env python3
"""第一讲(Intro to Agentic Systems)配套小实验:零依赖模拟智能体循环、记忆检索、自洽性投票、辩论收敛与可靠性统计。

对应官方讲义 lecture01.pdf 的几块内容:
  【1】智能体—环境循环与 ReAct 轨迹(Think/Act/Obs)      —— 讲义 p22(智能体—环境循环)、p29(Anatomy of an Agent)、p36(Reasoning with acting)
  【2】情景记忆:append-only 记忆流 + 新近度×重要性×相关性检索 —— 讲义 p45(The Need for Memory)、p47(Episodic Memory)
  【3】Self-Consistency:多条推理路径投票                  —— 讲义 p38(Self-Consistency)
  【4】多智能体辩论:互看答案、逐轮更新                    —— 讲义 p41–42(Multi-agent debate)
  【5】可靠性:同一任务跑两遍结果是否一致                  —— 讲义 p62(Reliability vs Evaluation)、p63(HAL 仪表盘)

运行:  python3 agent_loop_mini.py
只用 Python 标准库;固定随机种子,输出可复现。
重要:全程不调用任何 LLM——所有「模型的决策」都用手写的规则或查表模拟,
所有「采样分布」都是直接给出的数字,详见各部分的注释与 README。
"""
import math
import random
import re
from collections import Counter

random.seed(20260923)   # 固定种子:每次运行结果完全一致


# ═════════════════════ 【1】智能体—环境循环:一个小厨房里的 ReAct ═════════════════════
# 讲义 p29 把一条 ReAct 轨迹拆成五个组件:模型=LLM 核心、Think=规划与推理、
# 轨迹=记忆、Act=工具、Obs=环境;p36 的示例就是在厨房里找胡椒瓶放进抽屉。
# 这里用一个 6 行的规则表代替 LLM(查表模拟!),环境是一个字典。

SEARCH_ORDER = ["橱柜 1", "橱柜 2", "台面 1", "台面 2"]      # 「模型」的搜索偏好:先柜后台面


class Kitchen:
    """环境:物品放哪、抽屉开没开。observe() 返回 Obs 文本,apply() 执行 Act。"""

    def __init__(self, shaker_at, drawer_open=False):
        self.shaker_at = shaker_at          # 胡椒瓶在哪
        self.drawer_open = drawer_open
        self.things = {
            "橱柜 1": "花瓶 ×2",
            "橱柜 2": "储物盒 ×3",
            "台面 1": "面包 1",
            "台面 2": "苹果 1、胡椒瓶 1",
        }
        self.things[shaker_at] = "苹果 1、胡椒瓶 1"   # 保证胡椒瓶真的在那里

    def observe(self, loc):
        return f"{loc}:{self.things[loc]}"

    def apply(self, act):
        act = act.strip()
        if act.startswith("go to "):
            return self.observe(act[6:])
        if act == "take pepper shaker":
            return "你拿起了胡椒瓶"
        if act == "open drawer 1":
            self.drawer_open = True
            return "抽屉 1 打开了"
        if act == "put pepper shaker in drawer 1":
            return "胡椒瓶在抽屉 1 里" if self.drawer_open else "抽屉还关着,放不进去"
        return "什么也没发生"


def llm_decide(state, last_obs):
    """「LLM 核心」:这里是一张手写规则表(模拟,不是真模型)。
    输入当前状态和上一条 Obs,输出 (Think 文本, Act 文本)。"""
    if state["holding"]:
        if not state["drawer_open"]:
            return ("胡椒瓶到手了,接下来放进抽屉 1;抽屉还关着,先打开。", "open drawer 1")
        return ("抽屉已打开,把胡椒瓶放进去,任务完成。", "put pepper shaker in drawer 1")
    if "胡椒瓶" in last_obs:
        return (f"在{last_obs.split(':')[0]}看到胡椒瓶了,拿起它。", "take pepper shaker")
    nxt = SEARCH_ORDER[state["search_idx"]]
    return (f"还没找到胡椒瓶;先翻{nxt}。", f"go to {nxt}")


def run_agent(world, verbose=True):
    """跑一个完整的 ReAct 循环:Think → Act → Obs →(写进记忆)→ 再 Think……"""
    state = {"holding": False, "drawer_open": world.drawer_open, "search_idx": 0}
    obs = world.observe(SEARCH_ORDER[0])       # 初始观察
    trace, step = [], 1
    while True:
        think, act = llm_decide(state, obs)     # 「推理」(查表模拟)
        obs = world.apply(act)                  # 「行动」并拿到新「观察」
        trace.append((think, act, obs))
        if verbose:
            print(f"  Think {step}: {think}")
            print(f"  Act {step}: {act}")
            print(f"  Obs {step}: {obs}")
        if act == "go to " + SEARCH_ORDER[state["search_idx"]]:
            if "胡椒瓶" not in obs:
                state["search_idx"] += 1
        if act == "take pepper shaker":
            state["holding"] = True
        if act == "open drawer 1":
            state["drawer_open"] = True          # 把环境的变化写回智能体自己的状态
        if act == "put pepper shaker in drawer 1":
            return trace, "任务完成" if world.drawer_open else "失败"
        step += 1
        if step > 12:                           # 防死循环的保险丝
            return trace, "超步数"


def part1_loop():
    print("\n【1】智能体循环:同一套规则策略,两个不同的厨房")
    for name, shaker in (("厨房 A(胡椒瓶在台面 2)", "台面 2"),
                         ("厨房 B(胡椒瓶在橱柜 2)", "橱柜 2")):
        print(f"  — {name}")
        trace, result = run_agent(Kitchen(shaker))
        print(f"  共 {len(trace)} 步,{result};"
              f"其中 Think(推理){len(trace)} 次、Act(工具动作){len(trace)} 次")
    print("  结论:策略(查表模拟的 LLM)和环境(字典)是解耦的——胡椒瓶换位置,")
    print("        同一个循环照样完成任务,因为每一步的决策都来自最新的 Obs。")


# ═════════════════════ 【2】情景记忆:记忆流 + 启发式检索 ═════════════════════
# 讲义 p45:上下文窗口装不下全部事件流 → 记忆流(append-only)+ 检索;
# p47:读取按「新近度 recency、重要性 importance、相关性 relevance」打分
# (截图里三条派对记忆得分 2.34 / 2.21 / 2.20)。这里实现一个透明可算的简化版:
#   score = recency × importance × relevance
#   recency  = exp(-(t_now − t) / τ)
#   importance = 人工标注的 1–10
#   relevance  = 记忆与查询共享的二字词比例(真实系统用嵌入相似度,这里用词面重叠近似)

def bigrams(text):
    runs = re.findall(r"[\u4e00-\u9fff]+", text)
    out = []
    for r in runs:
        out += [r[i:i + 2] for i in range(len(r) - 1)] or [r]
    return set(out)


MEMORIES = [   # (时间步, 记忆文本, 重要性 1–10)
    (1,  "早上把实验台的耗材清点了一遍",             3),
    (3,  "上午的组会讨论了评测进度",                 5),
    (5,  "帮师弟修好了评测脚本的一个报错",           4),
    (7,  "在日历上记了周五的智能体讲座",             6),
    (9,  "和朋友定好了周末野餐的时间和地点",         7),
    (11, "查了天气:周末晴,适合野餐",               6),
    (13, "已经开始期待周末的野餐了",               5),
]
QUERY = "我最期待的周末野餐快到了吗?"
T_NOW = 13


def retrieve(query, tau, top=3):
    q = bigrams(query)
    scored = []
    for t, text, imp in MEMORIES:
        rel = len(bigrams(text) & q) / len(q)                    # 相关性:二字词重叠比例
        rec = math.exp(-(T_NOW - t) / tau)                        # 新近度:指数衰减
        scored.append((rec * imp * rel, rec, imp, rel, t, text))
    return sorted(scored, reverse=True)[:top]


def part2_memory():
    print("\n【2】情景记忆:「你现在最期待什么?」的检索打分")
    print(f"  查询:{QUERY}(共 {len(bigrams(QUERY))} 个二字词)")
    print("  ① τ = 6(新近度衰减快,越近越占便宜)")
    print("  检索分 = 新近度 × 重要性 × 相关性")
    for s, rec, imp, rel, t, text in retrieve(QUERY, tau=6):
        print(f"    {s:5.2f} = {rec:5.2f} × {imp}(t={t}) × {rel:.2f}  {text}")
    top1 = retrieve(QUERY, tau=6)[0][-1]
    print(f"  → 检索最靠前的是「{top1}」,智能体的回答会围着它转")

    print("  ② τ = 60(新近度几乎不衰减,重要性和相关性说了算)")
    top2 = retrieve(QUERY, tau=60)[0][-1]
    for s, rec, imp, rel, t, text in retrieve(QUERY, tau=60):
        print(f"    {s:5.2f} = {rec:5.2f} × {imp}(t={t}) × {rel:.2f}  {text}")
    if top1 != top2:
        print(f"  → 第一名从「{top1}」换成了「{top2}」:新近度和重要性在竞争,τ 就是裁判")
    else:
        print(f"  → 第一名仍是「{top1}」")
    print("  结论:记忆读取 = 按启发式分数检索,写入 = 只追加的事件流(p47);" )
    print("        打分函数怎么定,直接决定智能体「惦记」什么。")


# ═════════════════════ 【3】Self-Consistency:多条路径投票 ═════════════════════
# 讲义 p38:贪心解码一次得 14 美元(错);采样多条路径得到 18/26/18 美元,聚合出 18 美元(对)。
# 真的生成推理路径需要 LLM,这里用查表模拟:给定「若采样,答案服从的分布」,
# 观察投票在 k 从小到大时有多大概率得到正确答案。

PATH_DIST = {"18": 0.62, "26": 0.22, "14": 0.16}   # 采样一条路径得到各答案的概率(查表)
GREEDY = "14"                                       # 贪心解码的单一答案(查表,模拟 p38 的情形)
CORRECT = "18"
TRIALS = 4000


def majority(sample, cand_order):
    """多数投票;票数并列时随机打破(种子固定,可复现)"""
    c = Counter(sample)
    best = max(c.values())
    winners = [x for x in cand_order if c[x] == best]
    return winners[0] if len(winners) == 1 else random.choice(winners)


def vote_hits_correct(k, trials=TRIALS):
    cand_order = list(PATH_DIST)
    hits = sum(
        majority(random.choices(cand_order, weights=PATH_DIST.values(), k=k),
                 cand_order) == CORRECT
        for _ in range(trials))
    return hits / trials


def part3_selfconsistency():
    print("\n【3】Self-Consistency:投票为什么能救回贪心解码")
    print(f"  模拟设定(查表,非真模型):贪心解码答案 = {GREEDY}(讲义里恰好是错的);")
    print(f"  采样路径的答案分布:{PATH_DIST};正确答案 = {CORRECT}")
    print(f"  把同一任务重复 {TRIALS} 组,看 k 条路径多数票命中正确答案的频率:")
    for k in (1, 3, 5, 9):
        p = vote_hits_correct(k)
        print(f"    k = {k}:  投票命中 {CORRECT} 的比例 = {p:.3f}")
    print("  结论:k 越大,投票越可能落在「最一致」的答案上。对照:贪心解码一次(讲义里)")
    print(f"        答了 14;k=1 的单条采样也只有约 {PATH_DIST[CORRECT]:.2f} 的概率碰对,投票把命中率一路推向 1。")


# ═════════════════════ 【4】多智能体辩论:互看答案、逐轮更新 ═════════════════════
# 讲义 p41–42 的宝石题(答案应为 595):两个智能体三轮的答案演化照讲义抄成查表,
# 演示「辩论不保证单调收敛」——智能体 1 第 2 轮反而改错了。

DEBATE = {                       # 轮次 → (智能体 1 答案, 智能体 2 答案),讲义 p41–42
    1: (225, 595),
    2: (560, 595),
    3: (595, 595),
}
TRUTH = 595
ROUND1_FIVE = [225, 595, 595, 225, 595]   # 模拟练习:假如第 1 轮有 5 个智能体


def part4_debate():
    print("\n【4】多智能体辩论:175 颗钻石 + 35 少 + 两倍 = 几颗宝石?(正确答案 595)")
    for r, (a1, a2) in DEBATE.items():
        mark1 = "✓" if a1 == TRUTH else "✗"
        mark2 = "✓" if a2 == TRUTH else "✗"
        agree = "一致" if a1 == a2 else "不一致"
        print(f"  第 {r} 轮:智能体 1 = {a1} {mark1}   智能体 2 = {a2} {mark2}   [{agree}]")
    print("  结论:第 2 轮智能体 1 反而改错(560),第 3 轮才双双收敛到 595——")
    print("        辩论靠「看过对方的解再重新推理」收敛,不保证一轮就好。")
    w = majority(ROUND1_FIVE, [225, 595])
    print(f"  附:模拟练习——若第 1 轮有 5 个智能体,答案 {ROUND1_FIVE},多数票 = {w},")
    print(f"      一开始就命中正确答案;投票快,但那是另一机制(不看推理过程)。")


# ═════════════════════ 【5】可靠性:同一任务跑两遍,结果一致吗? ═════════════════════
# 讲义 p62 给一致性的定义:同一任务跑两遍,能得到同样的结果吗?
# p63 的 HAL 仪表盘显示「准确率排名 ≠ 可靠性排名」。这里构造两个(手写的)结果分布:
#   配置 A:更准,但成功方式五花八门(直接成功 / 三种绕路);配置 B:较不准,但行为单一。
# 理论一致性 = Σ p_i²(两次独立运行结果相同的概率),再用模拟验证。

CONFIGS = {
    "A(高能力、路径多样)": {"成功": 0.55, "绕路成功-慢": 0.08, "绕路成功-绕远": 0.08,
                            "绕路成功-重试": 0.09, "答错": 0.12, "崩溃": 0.08},
    "B(低能力、行为单一)": {"成功": 0.50, "答错": 0.42, "崩溃": 0.08},
}
PAIRS = 20000


def part5_reliability():
    print(f"\n【5】可靠性:同一任务跑两遍,结果一致吗?(每组 {PAIRS} 对模拟)")
    for name, dist in CONFIGS.items():
        outcomes = list(dist)
        acc = sum(p for o, p in dist.items() if "成功" in o)
        theo = sum(p * p for p in dist.values())               # Σ p²:两次一致的理论概率
        same = 0
        for _ in range(PAIRS):
            r1 = random.choices(outcomes, weights=dist.values())[0]
            r2 = random.choices(outcomes, weights=dist.values())[0]
            same += (r1 == r2)
        print(f"  {name}")
        print(f"    成功率(成功含绕路)= {acc:.2f}   众数占比 = {max(dist.values()):.2f}"
              f"({max(dist, key=dist.get)})")
        print(f"    两次结果一致:理论 Σp² = {theo:.3f}   模拟 = {same / PAIRS:.3f}")
    print("  结论:A 更准(0.80 vs 0.50),但两次运行结果一致的概率反而更低——")
    print("        能力和可靠性是两回事,对应讲义 p63「能力—可靠性鸿沟」:准确率排名 ≠ 可靠性排名。")


# ═════════════════════ 主程序 ═════════════════════
def main():
    print("=" * 72)
    print("CS 329Z 第 1 讲配套实验:零依赖模拟智能体循环 / 记忆 / 投票 / 辩论 / 可靠性")
    print("说明:所有「模型决策」均为手写规则或查表模拟,不调用任何 LLM。")
    print("=" * 72)
    part1_loop()
    part2_memory()
    part3_selfconsistency()
    part4_debate()
    part5_reliability()
    print("\n完成。把某个部分改一改再跑:SEARCH_ORDER、TAU、PATH_DIST、CONFIGS 都是入口。")


if __name__ == "__main__":
    main()
