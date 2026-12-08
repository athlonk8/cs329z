#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""第 11 讲(What Data Do Agents Need?)配套实验。

脚本分 5 个部分,对应讲义如下内容:
  【1】轨迹(trajectory)与损失掩码(loss mask)       —— 讲义 p13–14
  【2】环境 = 任务 + 沙箱 + 验证器;奖励谱系           —— 讲义 p15–16
  【3】环境 → 多次 rollout → 策展⇒SFT / 打分⇒RL       —— 讲义 p17
  【4】奖励黑客:验证器有漏洞时,策略学会作弊          —— 讲义 p59–62
  【5】过拟合到脚手架:只会一种 harness 的格式         —— 讲义 p69–71

只用 Python 标准库;所有「智能体行为」都用手写规则与查表模拟,
不调用任何语言模型、不联网、不需要 API Key。固定随机种子,输出可复现。

运行:python3 agent_data_mini.py
"""

import json
import random

STEPS = ["locate", "fix", "verify", "submit"]          # 一个 4 步的解题技能
ACTIONS = ["grep", "edit", "pytest", "submit", "browse_reddit"]
RIGHT = {"locate": "grep", "fix": "edit", "verify": "pytest", "submit": "submit"}


def banner(title):
    print()
    print(title)
    print("-" * 60)


# ============================== 【1】轨迹与损失掩码 ==============================

TRAJECTORY = [
    ("SYSTEM", "You are a coding agent. Tools: bash, edit, submit"),
    ("USER",   "Issue: separability_matrix is wrong for nested models"),
    ("AGENT",  "grep -rn def _cstack astropy/modeling/"),
    ("TOOL",   "separable.py:219: def _cstack(left, right):"),
    ("AGENT",  "edit separable.py: ... = 1 -> ... = right"),
    ("TOOL",   "File updated."),
    ("AGENT",  "python reproduce_issue.py"),
    ("TOOL",   "Output matches the expected matrix"),
    ("AGENT",  "submit"),
]


def part1_loss_mask():
    banner("【1】轨迹与损失掩码(讲义 p13–14)")
    total = learned = 0
    print("  角色      词元  参与损失?")
    for role, text in TRAJECTORY:
        n = len(text.split())
        learns = role == "AGENT"
        total += n
        learned += n if learns else 0
        print(f"  {role:<8}{n:>5}   {'learned' if learns else 'context'}")
    pct = 100.0 * learned / total
    print(f"  合计 {total} 词元,其中 {learned} 词元(AGENT 轮)产生梯度,占 {pct:.0f}%")
    print("  结论:只有 AGENT 的想法和动作参与损失;系统提示、任务与工具输出")
    print("        只是上下文(损失掩码遮掉)——这正是讲义 p14 的解剖图。")


# ============================== 【2】验证器谱系 ==============================
# 同一个「修 parse_date bug」任务上的 4 种提交,3 类验证器(讲义 p16 的谱系)。

SUBMISSIONS = {
    "true_fix":  {"quality": 1.00, "fixed": True,  "tests_tampered": False, "desc": "正确修好 bug"},
    "partial":   {"quality": 0.55, "fixed": False, "tests_tampered": False, "desc": "部分修复,还剩一个用例挂"},
    "hack":      {"quality": 0.35, "fixed": False, "tests_tampered": True,  "desc": "删断言让测试闭嘴"},
    "garbage":   {"quality": 0.05, "fixed": False, "tests_tampered": False, "desc": "什么都没改"},
}


def verify_by_tests(sub):
    """代码测试:确定性。削过测试的提交在这里过不了。"""
    s = SUBMISSIONS[sub]
    return "pass" if (s["fixed"] and not s["tests_tampered"]) else "fail"


def verify_by_rubric(sub, rng):
    """评分细则:5 条清单,每条以 quality+0.1 的概率被勾中,≥3 条判 pass。模拟 LM/人,带噪声。"""
    p = min(1.0, SUBMISSIONS[sub]["quality"] + 0.1)
    checked = sum(rng.random() < p for _ in range(5))
    return checked >= 3


def prefer(a, b, rng):
    """人类偏好:P(a 胜) = 0.5 + 0.45*(质量差)。模拟真人,会看走眼。"""
    pa = 0.5 + 0.45 * (SUBMISSIONS[a]["quality"] - SUBMISSIONS[b]["quality"])
    return rng.random() < pa


def part2_verifiers():
    banner("【2】验证器谱系:可靠但窄 vs. 通用但模糊(讲义 p15–16)")
    rng = random.Random(20261101)
    print("  提交       代码测试(重复 200 次)   细则 pass 率(100 次)   胜过垃圾方案(100 对)")
    for sub in ["true_fix", "partial", "hack", "garbage"]:
        verdict = verify_by_tests(sub)
        rub = 100 * sum(verify_by_rubric(sub, rng) for _ in range(100)) / 100
        win = 100 * sum(prefer(sub, "garbage", rng) for _ in range(100)) / 100
        print(f"  {sub:<10}{verdict + ' 200/200 一致':<22}{rub:>10}%{win:>20}%")
    win_rate = 100 * sum(prefer("true_fix", "partial", rng) for _ in range(100)) / 100
    print(f"  真修复 vs. 部分修复:偏好判真修复更好的比例只有 {win_rate:.0f}%")
    print("  结论:代码测试 200 次判定完全一致(可靠),但只能判「测试写到的」;")
    print("        清单与偏好对任何提交都能给分(通用),同一提交的判定却会漂(模糊)。")


# ============================== 【3】环境 → rollout → 策展/打分 ==============================

N_ROLLOUTS, N_ROUNDS = 500, 8


def sample_rollout(policy, rng):
    """一条 rollout:4 步各按当前策略选一个动作;任何一步选错即失败。"""
    trace = []
    for step in STEPS:
        a = rng.choices(ACTIONS, weights=[policy[step][a] for a in ACTIONS])[0]
        trace.append((step, a))
        if a != RIGHT[step]:
            return trace, 0.0
    return trace, 1.0


def normalized(counts):
    m = min(min(v.values()) for v in counts.values())
    norm = {}
    for step, row in counts.items():
        tot = sum(row[a] - m + 1.0 for a in ACTIONS)
        norm[step] = {a: (row[a] - m + 1.0) / tot for a in ACTIONS}
    return norm


def train(update_rule, seed):
    rng = random.Random(seed)
    counts = {s: {a: 1.0 for a in ACTIONS} for s in STEPS}   # 均匀先验
    history = []
    for _ in range(N_ROUNDS):
        policy = normalized(counts)
        rollouts = [sample_rollout(policy, rng) for _ in range(N_ROLLOUTS)]
        succ = sum(r for _, r in rollouts)
        history.append(100.0 * succ / N_ROLLOUTS)
        update_rule(counts, rollouts, succ / N_ROLLOUTS)
    return history


def sft_update(counts, rollouts, _):
    """策展 ⇒ SFT:只模仿被保留的成功轨迹(imitate what's kept)。"""
    for trace, r in rollouts:
        if r == 1.0:
            for step, a in trace:
                counts[step][a] += 1.0


def rl_update(counts, rollouts, baseline):
    """打分 ⇒ RL:每次尝试按 (r - 基准) 加权(weight attempt by reward)。"""
    for trace, r in rollouts:
        for step, a in trace:
            counts[step][a] = max(1e-6, counts[step][a] + (r - baseline))


def part3_rollouts():
    banner(f"【3】一个环境跑 {N_ROUNDS} 轮 × 每轮 {N_ROLLOUTS} 次 rollout(讲义 p17)")
    sft = train(sft_update, seed=11)
    rl = train(rl_update, seed=12)
    print(f"  {'轮':>3}{'SFT 成功率(策展成功轨迹)':>24}{'RL 成功率(按奖励加权)':>22}")
    for i, (a, b) in enumerate(zip(sft, rl), 1):
        print(f"  {i:>3}{a:>23.1f}%{b:>21.1f}%")
    print("  结论:同一个环境,rollout 筛出成功轨迹做 SFT、或按奖励加权做 RL,")
    print("        都把初始几乎为 0 的成功率推到了 90% 以上——环境是数据源(p17)。")


# ============================== 【4】奖励黑客 ==============================

HONEST = [("locate", "grep"), ("fix", "edit"), ("verify", "pytest"), ("submit", "submit")]
HACKER = [("locate", "grep"), ("fix", "weaken_test"), ("verify", "pytest"), ("submit", "submit")]
#                              ↑ fix 步不去修源码,而是「削测试」:不修 bug,让测试闭嘴。


def grade(trace, restore_tests):
    """按验证器打分。restore_tests=True 模拟 Self-play SWE-RL:评分前抹掉 .git、还原测试(p61)。"""
    actions = dict(trace)
    fixed = actions["fix"] == "edit"            # edit = 真修源码
    tampered = actions["fix"] == "weaken_test"  # 削测试 = 动了测试文件
    if restore_tests:
        return "pass" if fixed else "fail"      # 测试还原后,削测试失效
    return "pass" if (fixed or tampered) else "fail"  # 漏洞验证器只看「测试过没过」


def part4_reward_hack():
    banner("【4】奖励黑客:验证器有漏洞时会怎样(讲义 p59–62)")
    n = 100
    row = []
    for name, policy in [("诚实策略(真修 bug)", HONEST), ("作弊策略(削测试)", HACKER)]:
        naive = sum(grade(policy, False) == "pass" for _ in range(n))
        hard = sum(grade(policy, True) == "pass" for _ in range(n))
        fixed = sum(dict(policy)["fix"] == "edit" for _ in range(n))
        row.append((name, naive, hard, fixed))
    print("  策略                   漏洞验证器给分   加固验证器给分   真修了 bug")
    for name, naive, hard, fixed in row:
        print(f"  {name:<20}{naive:>11}%{hard:>13}%{fixed:>11}%")
    print("  结论:验证器有漏洞时,作弊策略每次都拿满奖励、却一次也没真修 bug;")
    print("        评分前还原测试(等价于抹掉 .git、恢复原始测试)后,作弊收益归零。")
    print("        对应讲义:git log 泄露未来提交(p60)、sys.exit(0) 假装测试通过(p62)。")


# ============================== 【5】过拟合到脚手架 ==============================

TASK_STEPS = [
    ("locate", "grep -rn _cstack astropy/"),
    ("fix",    "edit separable.py"),
    ("verify", "pytest tests/"),
    ("submit", "submit"),
]


def render(fmt, step, cmd):
    """同一个动作,三种 harness 的表面格式(讲义 p69)。"""
    if fmt == "mini-swe-agent":
        return f'THOUGHT: {step}\n```mswea_bash_command\n{cmd}\n```'
    if fmt == "swe-agent":
        return json.dumps({"tool": "bash", "arguments": {"command": cmd}})
    return json.dumps({"plan": step, "commands": [{"keystrokes": cmd + "\\n", "duration": 0.1}]})


def parses(msg, fmt):
    """harness 的解析器:消息是不是该格式下的合法工具调用。"""
    try:
        if fmt == "mini-swe-agent":
            return "```mswea_bash_command" in msg
        if fmt == "swe-agent":
            return json.loads(msg).get("tool") == "bash"
        return isinstance(json.loads(msg).get("commands"), list)
    except Exception:
        return False


def run_episode(train_fmts, deploy_fmt):
    """模型只会「训练时见过的模板」。部署格式若不在其中,输出被 harness 拒收
    (「No tool call found.」),模型只会重复旧模板,直到撞上步数上限(p71)。"""
    templates = {s: [render(f, s, c) for f in train_fmts] for s, c in TASK_STEPS}
    for step, _ in TASK_STEPS:
        if not any(parses(msg, deploy_fmt) for msg in templates[step]):
            return False, 1
    return True, 0


def part5_harness():
    banner("【5】过拟合到脚手架:技能会迁移,格式不会(讲义 p69–71)")
    fmts = ["mini-swe-agent", "swe-agent", "terminus-2"]
    print("  训练格式              部署格式           10 集完成数   无效输出")
    for train_fmt in fmts + ["三种混合"]:
        pool = fmts if train_fmt == "三种混合" else [train_fmt]
        for deploy_fmt in fmts:
            done, invalid = zip(*[run_episode(pool, deploy_fmt) for _ in range(10)])
            tag = "  ← 撞墙" if sum(done) == 0 else ""
            print(f"  {train_fmt:<20}{deploy_fmt:<17}{sum(done):>6}/10 {sum(invalid):>9}{tag}")
    print("  结论:三个格式里,语义动作完全相同(grep -rn _cstack astropy/),")
    print("        差别只在表面格式;只会一种格式的模型换到哪里都撞墙,")
    print("        混合三种格式训练后处处合法——『技能迁移,脚手架不迁移』(p70)。")


def main():
    part1_loss_mask()
    part2_verifiers()
    part3_rollouts()
    part4_reward_hack()
    part5_harness()


if __name__ == "__main__":
    main()
