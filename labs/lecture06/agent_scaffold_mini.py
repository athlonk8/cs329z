#!/usr/bin/env python3
"""第六讲(Agent Design Patterns & Scaffolds)配套小实验:零依赖模拟智能体脚手架的五种核心机制。

对应官方讲义 lecture06.pdf 的几块内容:
  - 工作流模式:提示链+门 / 路由 / 投票            —— 讲义 p15–20
  - ReAct:先思考再行动(查表模拟的推理—行动循环)  —— 讲义 p33–36
  - Reflexion:反思写进记忆,成功率随尝试上升        —— 讲义 p37–40
  - LLMCompiler:DAG 并行执行 vs 串行               —— 讲义 p50–52
  - 上下文管理:事件日志 / 压缩 / 观测掩蔽           —— 讲义 p61–68

运行:  python3 agent_scaffold_mini.py
只使用 Python 标准库,不联网、不需要 API Key,几秒跑完。
重要:脚本里所有「LLM」都是手写规则和查表模拟,不是真模型;目的是把模式的
「骨架」(控制流、状态、账本)跑给你看,而不是复现模型行为。
"""
import random
import re

SEED = 6          # 固定随机种子,输出可复现
random.seed(SEED)


# ────────────────── 【1】工作流模式:提示链 + 路由 + 投票(讲义 p15–20)──────────────────
EVENTS = [
    "团建聚餐 2026-03-14 晚上 6 点,老地方见",
    "周五下午记得交周报,不用带电脑",
]

def chain_extract(text):
    """提示链第 1 步:抽取日期(程序化的门 Gate 会检查这一步)。"""
    m = re.search(r"\d{4}-\d{2}-\d{2}", text)
    return m.group(0) if m else None

def chain_tag(date):
    """提示链第 2 步:按日期选标签(查表模拟 LLM)。"""
    return "meal-plan" if date.endswith(("14", "15", "16")) else "note"

def prompt_chaining_demo():
    print("\n【1a】提示链 + 门:不合格的中间产物提前退出(p16)")
    for text in EVENTS:
        date = chain_extract(text)
        if date is None:                       # 门:Pass / Fail
            print(f"  「{text[:12]}…」 → 门:Fail,第 1 步后退出,省掉后面 2 次调用")
            continue
        print(f"  「{text[:12]}…」 → 门:Pass → calendar[{date}] tag={chain_tag(date)}")

ROUTES = [
    ("我的账单好像重复扣了一笔,要退款", "billing"),
    ("登录页面报错 stack trace 如下……", "bug"),
    ("怎么把日程导出成文件?", "howto"),
    ("发票抬头写错了,帮忙改一下", "billing"),
    ("App 一到上传图片就崩溃", "bug"),
    ("哪里能看到历史归档?", "howto"),
]
STRONG, WEAK = 5, 1   # 每张工单的处理成本(模拟:强模型 5、弱模型 1)

def routing_demo():
    print("\n【1b】路由:简单工单走弱模型,省成本(p17)")
    cost = 0
    for text, kind in ROUTES:
        model = STRONG if kind == "bug" else WEAK     # bug → 强模型,其余 → 弱模型
        cost += model
        print(f"  「{text[:14]}…」 → {kind:<7} → {'强模型' if model == STRONG else '弱模型'}(成本 {model})")
    flat = STRONG * len(ROUTES)
    print(f"  总成本 {cost} vs 一律强模型 {flat},节省 {(1 - cost / flat) * 100:.0f}%")

def voting_demo():
    print("\n【1c】投票:三个模拟裁判(各 75% 正确)多数决,比单裁判稳(p18)")
    n_items, judge_acc = 30, 0.75
    single_hits = vote_hits = 0
    for _ in range(n_items):
        truth = random.random() < 0.5
        votes = []
        for _ in range(3):                       # 同一输入处理三次(推理期扩展)
            correct = random.random() < judge_acc
            votes.append(truth if correct else not truth)
        single_hits += votes[0] == truth         # 单裁判
        vote_hits += (sum(votes) >= 2) == truth  # 聚合器:多数票下最终结论
    print(f"  30 个条目:单个裁判正确率 {single_hits / n_items:.2f},3 票多数决 {vote_hits / n_items:.2f}")


# ────────────────── 【2】ReAct:思考—行动—观察(讲义 p33–36)──────────────────
KB = {
    "apple remote": "The Apple Remote is a remote control introduced in 2005 ... originally designed to control the Front Row media center program.",
    "front row": "Could not find [Front Row]. Similar: ['Front Row (software)', 'Front Row Seat to Earth', 'Front Row Motorsports']",
    "front row (software)": "Front Row is a discontinued media center software ... controlled by an Apple Remote or the keyboard function keys.",
}
CORRECT = "keyboard function keys"

def react_demo():
    print("\n【2】ReAct vs Act-Only:同样的工具,会不会「先想」结果不同(p34)")
    print(f"  问题:除了 Apple Remote,还有什么设备能控制它最初设计来交互的程序?(正确答案:{CORRECT})")
    def search(page):
        return KB.get(page.lower(), f"Could not find [{page}]")

    # ReAct 策略:查表模拟「思考」——每一步根据上一条观察决定下一步
    trace_react = [
        ("thought", "需要先弄清 Apple Remote 最初为什么设计"),
        ("act", "search(apple remote)"),
        ("obs", search("apple remote")),
        ("thought", "它为 Front Row 媒体中心设计,去搜 Front Row"),
        ("act", "search(front row)"),
        ("obs", search("front row")),
        ("thought", "没找到,改搜相似条目 Front Row (software)"),
        ("act", "search(front row (software))"),
        ("obs", search("front row (software)")),
        ("thought", "观察写明:由 Apple Remote 或键盘功能键控制"),
        ("finish", CORRECT),
    ]
    # Act-Only 策略:不写思考,见到「discontinued」就顺着收工(p34 中的失败路径)
    trace_act = [
        ("act", "search(apple remote)"),
        ("obs", search("apple remote")),
        ("act", "search(front row)"),
        ("obs", search("front row")),
        ("act", "search(front row (software))"),
        ("obs", search("front row (software)")),
        ("finish", "yes"),
    ]
    for name, trace in (("ReAct", trace_react), ("Act-Only", trace_act)):
        got = trace[-1][1]
        verdict = "对" if got == CORRECT else "错(答 yes 没有回答问题)"
        print(f"  {name}:共 {len(trace)} 步,finish({got!r}) → {verdict}")


# ────────────────── 【3】Reflexion:反思写进记忆(讲义 p37–40)──────────────────
CANDIDATES = [
    ("推理小说家", "小说"), ("游记作者", "旅行"), ("科普作家", "科学"),
    ("天体物理学家", "科学"), ("科学记者", "科学"), ("美食评论家", "美食"),
]
HINTS = [("科学随笔", "科学"), ("环球旅行", "旅行"), ("美食专栏", "美食")]
PRIOR_GUESS = "推理小说家"   # 第一次尝试只凭先验(不看题干线索)
N_QUESTIONS, MAX_TRIALS = 30, 4

def reflexion_demo():
    print("\n【3】Reflexion:三种记忆策略的累计解题率(模拟 p40 的曲线)")
    kinds = [HINTS[i % len(HINTS)] for i in range(N_QUESTIONS)]
    truths = []
    for _, kind in kinds:
        pool = [c for c, k in CANDIDATES if k == kind]
        truths.append(pool[random.randrange(len(pool))])

    def run(strategy):
        solved_by_trial = [0] * MAX_TRIALS
        for qi, (_, kind) in enumerate(kinds):
            tried = []
            for t in range(MAX_TRIALS):
                if t == 0:
                    cand = PRIOR_GUESS                       # 起点:三种策略相同
                elif strategy == "no-memory":
                    cand = CANDIDATES[random.randrange(len(CANDIDATES))][0]      # 全量乱猜,可重复
                elif strategy == "epm":
                    # 只记轨迹(情景记忆):在没试过的候选里乱猜
                    rest = [c for c, _ in CANDIDATES if c not in tried]
                    cand = random.choice(rest) if rest else None
                else:
                    # 模拟「反思模型」:把失败翻译成一句约束(题干线索指向的类别)写进 mem,
                    # 从此只在「该类别 ∩ 没试过」里选——这是 LLM 反思的查表替身
                    rest = [c for c, k in CANDIDATES if k == kind and c not in tried]
                    cand = random.choice(rest) if rest else None
                if cand is None:
                    break
                tried.append(cand)
                if cand == truths[qi]:
                    solved_by_trial[t] += 1
                    break
        cum, out = 0, []
        for x in solved_by_trial:
            cum += x
            out.append(cum / N_QUESTIONS)
        return out

    rows = {s: run(s) for s in ("no-memory", "epm", "reflexion")}
    print(f"  尝试到第 t 次:  " + "".join(f"{s:>14}" for s in ("无记忆重试", "只记轨迹(EPM)", "反思记忆")))
    for t in range(MAX_TRIALS):
        print(f"  t = {t + 1}          " + "".join(f"{rows[s][t]:>14.2f}" for s in rows))
    print("  结论:三列起点相同;无记忆重试几乎平着涨;只回放轨迹(EPM)略好;")
    print("        加入反思(查表模拟)才大幅跃升——起作用的是反思,不只是把失败轨迹塞回上下文(讲义 p40 右图)。")
    print("  示例(题干含「科学随笔」线索):第 1 次猜「推理小说家」✗ → 反思写入 mem:「线索指向科学类,")
    print("        排除已试候选」→ 第 2 次起只在 科普作家 / 天体物理学家 / 科学记者 中猜。")


# ────────────────── 【4】LLMCompiler:DAG 并行调度(讲义 p50–52)──────────────────
DAG_MARKET = {                      # 复刻讲义 p50 的市值例子
    "search_ms":    [],
    "search_apple": [],
    "math":         ["search_ms", "search_apple"],
    "llm":          ["math"],
}
DAG_BIGGER = {                      # 一条更大一点的依赖图,看加速上限
    "s1": [], "s2": [], "s3": [],
    "j1": ["s1", "s2"], "j2": ["s2", "s3"],
    "final": ["j1", "j2"],
}

def llmcompiler_demo():
    print("\n【4】LLMCompiler:DAG 调度,串行 vs 并行轮数(p50–52)")
    def schedule(dag):
        done, rounds, pending = set(), [], set(dag)
        while pending:
            ready = sorted(t for t in pending if all(d in done for d in dag[t]))
            rounds.append(ready)
            done |= set(ready)
            pending -= set(ready)
        return rounds
    for name, dag in (("市值例子", DAG_MARKET), ("更大的 DAG", DAG_BIGGER)):
        rounds = schedule(dag)
        for i, r in enumerate(rounds, 1):
            print(f"  {name} 并行轮 {i}: {r}")
        serial, par = len(dag), len(rounds)
        print(f"  {name}:串行 {serial} 步 → 并行 {par} 轮,加速 {serial / par:.2f}×")
    print("  结论:加速上限由依赖链(关键路径)决定;独立任务越多,并行越值——")
    print("        与讲义 p52 的 1.40×–3.74× 同一方向:准确率几乎不掉,时间大幅缩短。")


# ────────────────── 【5】上下文管理:事件日志 / 压缩 / 掩蔽(讲义 p61–68)──────────────────
LOG = [  # (类型, 文本):一个编码智能体的 4 轮轨迹,观察是「工具输出」,天然很长
    ("system", "You are a coding agent working inside a sandboxed workspace."),
    ("user",   "Create a web page listing the numbers 1 to 10 and serve it on port 5000."),
    ("reason", "I should create the file first."),
    ("action", "run: python3 -c \"open('app.py','w').write(code)\""),
    ("obs",    "[File: /workspace/app.py (1 lines total)] [File app.py created.] ok"),
    ("reason", "Now I will write the server code for port 5000."),
    ("action", "run: python3 app.py > server.log 2>&1 & cat server.log"),
    ("obs",    "* Serving Flask app 'app' * Debug mode: off WARNING: This is a development server. "
               "Do not use it in a production deployment. Use a production WSGI server instead. "
               "* Running on http://127.0.0.1:5000 Press CTRL+C to quit"),
    ("reason", "The server is running. Let me check the page renders."),
    ("action", "browse: http://127.0.0.1:5000"),
    ("obs",    "Browser output: <html> <body> <h1>Numbers</h1> <ol> <li>1</li> <li>2</li> <li>3</li> "
               "<li>4</li> <li>5</li> <li>6</li> <li>7</li> <li>8</li> <li>9</li> <li>10</li> </ol> "
               "</body> </html> rendered with status 200"),
    ("reason", "The page shows 1 to 10 correctly. I can finish now."),
    ("action", "finish: done"),
    ("obs",    "Task finished. Files changed: app.py, server.log. 3 tool calls in 4 turns, all checks passed."),
]
SUMMARY = ("Earlier: created app.py, started a Flask server on port 5000, "
           "and opened the page in a browser.")
BUDGET = 110  # 词元预算(模拟:词元 = 按空格切词)

def context_demo():
    print("\n【5】上下文账本:原始 / 压缩 / 观测掩蔽(讲义 p61–68)")
    def tokens(view):
        return sum(len(t.split()) for _, t in view)

    types = {}
    for k, t in LOG:
        types[k] = types.get(k, 0) + len(t.split())
    total = tokens(LOG)
    print(f"  原始事件日志共 {total} 词元;类型分布:观察 {types['obs'] / total:.0%} / "
          f"推理 {types['reason'] / total:.0%} / 动作 {types['action'] / total:.0%} / "
          f"系统+用户 {(types['system'] + types['user']) / total:.0%}")
    print("  (与讲义 p66 同向:观察是最大头;本例工具输出较短,占比低于讲义的 83.9%)")

    head = [e for e in LOG if e[0] in ("system", "user")]
    turns = [e for e in LOG if e[0] not in ("system", "user")]
    last_turn, old_turns = turns[-3:], turns[:-3]           # 最近一轮 = reason+action+obs

    def build_view(strategy):
        """从 append-only 日志重建上下文视图(OpenHands 思路:日志不动,改的是视图)。"""
        if strategy == "raw":
            return head + turns
        if strategy == "compact":                            # 旧轮次 → 1 条摘要
            return head + [("summary", SUMMARY)] + last_turn
        masks = [("obs-mask", "[... masked ...]")] * sum(1 for e in old_turns if e[0] == "obs")
        kept = [e for e in old_turns if e[0] != "obs"]       # 旧推理与动作原样保留
        return head + kept + masks + last_turn

    for name, s in (("原始", "raw"), ("压缩(LLM 摘要)", "compact"), ("观测掩蔽", "mask")):
        n = tokens(build_view(s))
        state = "✓ 在预算内" if n <= BUDGET else f"✗ 超出预算(预算 {BUDGET})"
        print(f"  {name:<12} {n:>3} 词元  {state}")

    print("  保留情况:压缩保住最后一轮观察(状态 200 / 任务完成),旧轮次推理只剩摘要;")
    print("            掩蔽原样保住旧推理与动作,旧观察全部截断——两种视图都比原始便宜。")
    again = build_view("compact")                            # 「每次调用都从日志重建」
    print(f"  append-only 校验:同一策略从日志再建一次,与第一次{'一致' if again == build_view('compact') else '不一致'} ✓")


# ────────────────── 主程序 ──────────────────
def main():
    print("=" * 66)
    print("CS 329Z 第六讲配套实验:智能体设计模式的零依赖模拟(所有 LLM 为查表模拟)")
    print("=" * 66)
    prompt_chaining_demo()
    routing_demo()
    voting_demo()
    react_demo()
    reflexion_demo()
    llmcompiler_demo()
    context_demo()
    return 0


if __name__ == "__main__":
    import sys
    sys.exit(main())
