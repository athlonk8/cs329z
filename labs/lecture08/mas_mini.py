#!/usr/bin/env python3
"""第八讲(多智能体系统)配套小实验:零依赖模拟编排拓扑、留言板、任务台账、失败统计与从众。

对应官方讲义 lecture08.pdf 的几块内容:
  - 四种编排拓扑的复杂度账本(独立 / 中心化 / 去中心化 / 混合)  —— 讲义 p17–22
  - MetaGPT 式共享消息池:发布 / 订阅的结构化消息                —— 讲义 p40–42
  - 任务台账与停滞检测(Magentic-One,停滞 > 2 重新规划)        —— 讲义 p53–55
  - MAST 失败分类法:标注统计与三大类占比                        —— 讲义 p70–72
  - 从众(conformity):共享留言板如何让选择趋同                  —— 讲义 p77–78

运行:  python3 mas_mini.py
只用 Python 标准库;所有「智能体」都是手写规则,不是真 LLM。
"""
import random
from collections import Counter

random.seed(2026)   # 固定种子,输出可复现


# ───────────────────── 【1】编排拓扑的复杂度账本(讲义 p17–22) ─────────────────────
def topologies(n=4, k=2, d=3, r=2, p=6):
    """返回每种拓扑的 (LLM 调用数, 通信开销, 顺序深度, 并行化因子)。
    对照讲义 p22 的表:独立 O(nk)+O(1)/通信 1;去中心化 O(dnk)+O(1)/d·n;
    中心化 O(rnk)+O(r)/r·n;混合 O(rnk)+O(r)+O(p)/(r·n + p·m)。"""
    return {
        "SAS(单智能体)":      (k,                 0,           k, 1),
        "MAS 独立":            (n * k + 1,         1,           k, n),
        "MAS 去中心化":        (d * n * k + 1,     d * n,       d, n),
        "MAS 中心化":          (r * n * k + r,     r * n,       r, n),
        "MAS 混合":            (r * n * k + r + p, r * n + p,   r, n),
    }


def demo_topology():
    print("\n【1】四种编排拓扑的复杂度账本(n=4 个智能体,k=2 步,d=3 轮,r=2 轮,p=6 条点对点消息)")
    print(f"  {'拓扑':<14}{'LLM 调用':>8}{'通信开销':>8}{'顺序深度':>8}{'并行因子':>8}")
    for name, (calls, msgs, depth, par) in topologies().items():
        print(f"  {name:<14}{calls:>8}{msgs:>8}{depth:>8}{par:>8}")
    print("  结论:独立模式只多付 1 次聚合调用;去中心化的全对全通信随轮数线性放大(d·n);")
    print("        中心化/混合每轮都要过编排器(r·n);并行的收益换来的是协调的账单。")


# ───────────────────── 【2】MetaGPT 式留言板:发布 / 订阅(讲义 p40–42) ─────────────────────
ROLES = ["ProductManager", "Architect", "ProjectManager", "Engineer", "QAEngineer"]
# 每个 SOP 步骤:发布者、消息类型(cause_by)、内容
SOP = [
    ("ProductManager",  "WritePRD",     "需求文档:做一个 Flappy Bird 游戏"),
    ("Architect",       "WriteDesign",  "系统设计:游戏循环 + 碰撞检测两个模块"),
    ("ProjectManager",  "WriteTasks",   "任务拆分:先实现游戏循环,再做碰撞检测"),
    ("Engineer",        "WriteCode",    "代码:game.py 已实现并自测"),
    ("QAEngineer",      "WriteTest",    "测试:通过,可验收"),
]
# 订阅表:每个角色关心哪些消息类型(MetaGPT 的 subscription)
SUBSCRIPTIONS = {
    "Architect":      {"WritePRD"},
    "ProjectManager": {"WriteDesign"},
    "Engineer":       {"WriteTasks"},
    "QAEngineer":     {"WriteCode"},
    "ProductManager": set(),   # 只发布,不订阅
}


def demo_message_board():
    print("\n【2】MetaGPT 式留言板:结构化消息的发布与订阅")
    board = []   # 共享消息池:每条消息是结构化的(带 cause_by / sent_from)
    receipts_all, receipts_sub = Counter(), Counter()
    for sender, kind, content in SOP:
        board.append({"cause_by": kind, "sent_from": sender, "content": content})
        print(f"  发布:{sender:<15} cause_by={kind:<12} 「{content}」")
        for role in ROLES:
            if role == sender:
                continue
            receipts_all[role] += 1                                   # 全广播:人人都能看到
            if kind in SUBSCRIPTIONS[role]:
                receipts_sub[role] += 1                               # 订阅:只收自己关心的类型
    print("  收到的消息条数(全广播 vs. 订阅):")
    for role in ROLES:
        print(f"    {role:<15} 广播 {receipts_all[role]} 条 → 订阅 {receipts_sub[role]} 条")
    print(f"  总投递量:{sum(receipts_all.values())} 条 → {sum(receipts_sub.values())} 条;"
          " 工程师只从 WriteTasks 里拿到任务,不会被需求/设计的消息刷屏。")


# ───────────────────── 【3】任务台账与停滞检测(讲义 p53–55) ─────────────────────
SUBTASKS = ["碰撞检测", "管道生成", "计分系统"]
MAX_STEPS = 12


def worker_attempt(strategy, remaining):
    """模拟一个工人智能体的一轮尝试,返回本轮完成的子任务数。
    (模拟规则:「整体冲一把」永远没有进展——三个子任务互相依赖,合在一起提交总是失败;
    「逐个击破」每个子任务有 0.7 的成功率。用种子随机数代替 LLM 决策。)"""
    if not remaining or strategy == "bulk":
        return 0
    return sum(1 for _ in remaining if random.random() < 0.7)


def run_orchestrator(use_ledger):
    """naive:一条道走到黑;ledger:进度台账 + 停滞计数 > 2 触发重新规划。"""
    remaining, done_list, stall, strategy = list(SUBTASKS), [], 0, "bulk"
    trace, steps = [], 0
    while remaining and steps < MAX_STEPS:
        steps += 1
        before = len(done_list)
        for _ in range(worker_attempt(strategy, remaining)):
            done_list.append(remaining.pop(0))
        progress = len(done_list) > before
        if use_ledger:
            stall = 0 if progress else stall + 1
            tag = "有进展" if progress else f"无进展,停滞计数={stall}"
            if stall > 2:
                strategy = "divide"
                trace.append(f"    第{steps:>2}轮:{tag} > 2 → 重新规划:改用「逐个击破」")
                stall = 0
            else:
                trace.append(f"    第{steps:>2}轮:{tag};当前策略={strategy}")
        else:
            trace.append(f"    第{steps:>2}轮:无进展,仍用「整体冲一把」")
    return steps, done_list, remaining, trace


def demo_ledger():
    print("\n【3】任务台账:停滞检测与重新规划(3 个子任务,最多 12 轮)")
    s1, d1, r1, t1 = run_orchestrator(use_ledger=False)
    s2, d2, r2, t2 = run_orchestrator(use_ledger=True)
    print("  无台账(naive):")
    print(f"    {t1[0].strip()}")
    print("    ……(每一轮都一样)")
    print(f"    {t1[-1].strip()}")
    print(f"    → 未完成:{'/'.join(r1)} 仍待做,12 轮全部空转")
    print("  有台账(Magentic-One 式):")
    print("\n".join(t2))
    print(f"    → 完成:{'/'.join(d2)},用时 {s2} 轮")
    print("  结论:台账把「有没有进展」变成可检查的字段;停滞计数 > 2 触发重新规划,")
    print("        避免在同一个无效循环里烧掉预算(讲义 p55 的 Stall count > 2 分支)。")


# ───────────────────── 【4】MAST 失败分类统计(讲义 p70–72) ─────────────────────
MODE_NAME = {
    "1.1": "不遵守任务规范", "1.2": "不遵守角色规范", "1.3": "步骤重复",
    "1.4": "丢失对话历史",   "1.5": "不知道终止条件",
    "2.1": "对话重置",       "2.2": "不要求澄清",     "2.3": "任务跑偏",
    "2.4": "隐瞒信息",       "2.5": "无视同伴输入",   "2.6": "推理与行动不符",
    "3.1": "过早终止",       "3.2": "无/不完整验证",  "3.3": "验证不正确",
}
CATEGORY = {"1": "系统设计问题", "2": "智能体间错位", "3": "任务验证"}
# 人工标注的 50 条 toy 轨迹:每条失败轨迹一个模式编号(数字为编造的标注,仅演示统计方法)
LABEL_COUNTS = {"1.1": 6, "1.2": 1, "1.3": 8, "1.4": 1, "1.5": 6,
                "2.1": 1, "2.2": 3, "2.3": 4, "2.4": 1, "2.5": 1, "2.6": 6,
                "3.1": 3, "3.2": 5, "3.3": 4}


def demo_mast():
    print("\n【4】MAST 式失败统计:对 50 条 toy 失败轨迹做分类汇总")
    traces = [f"trace{i:02d}" for i in range(1, sum(LABEL_COUNTS.values()) + 1)]
    labels = [mode for mode, n in LABEL_COUNTS.items() for _ in range(n)]
    random.shuffle(labels)                       # 打乱顺序,统计与顺序无关
    cats, modes = Counter(), Counter(labels)
    for mode in labels:
        cats[CATEGORY[mode[0]]] += 1
    total = len(traces)
    print(f"  共标注 {total} 条失败轨迹,大类占比:")
    for cat, share in [("系统设计问题", 44.2), ("智能体间错位", 32.3), ("任务验证", 23.5)]:
        got = cats[cat]
        print(f"    {cat:<8} {got:>2} 条 = {got / total:.1%}(讲义 p72:{share:.1f}%)")
    top = modes.most_common(3)
    print("  最常见的三个失败模式:" + ";".join(f"{MODE_NAME[m]}({c} 条)" for m, c in top))
    print("  结论:toy 数据里占比最高的也是「系统设计问题」——失败多出在系统怎么搭,")
    print("        与讲义「最大桶是系统设计问题」一致。")


# ───────────────────── 【5】从众:留言板让选择趋同(讲义 p77–78) ─────────────────────
PROJECTS = ["光线追踪器", "自托管编译器", "聊天机器人", "棋类 AI", "天气面板", "Todo 应用"]


def demo_conformity(n_agents=60, chase=0.0):
    """顺序宣布选择;chase = 看到前面人的选择后跟风的概率。"""
    picks = []
    for i in range(n_agents):
        if chase and picks and random.random() < chase:
            choice = Counter(picks).most_common(1)[0][0]        # 跟当前最热门
        else:
            choice = PROJECTS[random.randrange(len(PROJECTS))]  # 按自己的偏好选
        picks.append(choice)
    return picks


def demo_conformity_run():
    print("\n【5】从众:同一群智能体,有没有留言板两种结局(各 60 个智能体、6 个候选项目)")
    solo = demo_conformity(chase=0.0)
    herd = demo_conformity(chase=0.6)
    for name, picks in [("各自独立(无留言板)", solo), ("能看到别人的选择(留言板 + 跟风)", herd)]:
        cnt = Counter(picks)
        (t1, c1), (t2, c2) = cnt.most_common(2)
        print(f"  {name}:第一名 {t1} {c1} 人({c1 / len(picks):.0%}),"
              f"第二名 {t2} {c2} 人;前两名合计 {c1 + c2} 人({(c1 + c2) / len(picks):.0%})")
    print("  结论:留言板 + 跟风倾向让过半智能体挤进同一个项目——讲义 p78 里「超过一半")
    print("        的智能体选择做光线追踪器或自托管编译器」的机制缩影。")


def main():
    print("=" * 68)
    print("第八讲配套实验 mas_mini.py:模拟多智能体系统的编排 / 通信 / 协调 / 失败")
    print("注意:所有「智能体」都是手写规则或查表,不是真 LLM。")
    print("=" * 68)
    demo_topology()
    demo_message_board()
    demo_ledger()
    demo_mast()
    demo_conformity_run()
    return 0


if __name__ == "__main__":
    import sys
    sys.exit(main())
