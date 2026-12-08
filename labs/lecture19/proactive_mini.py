#!/usr/bin/env python3
"""第十九讲(Proactive Agents,主动式智能体)配套小实验:零依赖实现五个核心概念。

对应官方讲义 lecture19.pdf 的几块内容:
  - 主动 vs. 被动:提示负担与自动完成                       —— 讲义 p6–8(reactive vs. proactive)
  - GUM:观察 → 命题 → 提出/检索/修订                       —— 讲义 p24–25(General User Model)
  - 何时开口:期望效用与打断门槛                            —— 讲义 p12、p27(GUMBO trigger condition)
  - NAP:从事件序列预测下一个动作                           —— 讲义 p32–33、p37(Next Action Prediction)
  - 观察者智能体:四象限与时机指标(准确率/精确率/召回率/F1) —— 讲义 p40、p44、p48–49

运行:  python3 proactive_mini.py
只用 Python 标准库;不联网、不需要 API Key;所有「智能体会怎么做」的地方
都用手写的小规则或查表来模拟,不是真模型(详见同目录 README)。
"""
import random
import re
from collections import Counter, defaultdict

SEED = 19


# ───────────────────── 【1】主动 vs. 被动:提示负担(讲义 p6–8) ─────────────────────
CONTEXTS = [
    ("收到会议邀请邮件", "把会排进日历"),
    ("截图里出现报错信息", "检索这个报错"),
    ("日历上两场会撞车", "提议改期"),
    ("开始写周报的时间到了", "起草周报"),
    ("下载了一堆发票 PDF", "把发票汇总成表"),
]


def reactive_vs_proactive():
    """同一天的工作:被动式每次都要用户下指令;主动式见过两次的情境就直接做。"""
    print("\n【1】主动 vs. 被动:同一天,两种智能体")
    # 一天的事件:五个情境轮番出现(哪个情境、第几次出现都是确定的)
    order = [0, 2, 1, 0, 3, 1, 4, 0, 2, 1, 3, 0, 4, 1]
    day = [CONTEXTS[i] for i in order]
    seen = Counter()
    asked_reactive = asked_proactive = 0
    auto = 0
    for ctx, act in day:
        asked_reactive += 1                 # 被动式:每件事都等用户开口
        seen[ctx] += 1
        if seen[ctx] == 1:
            asked_proactive += 1            # 主动式:第一次见到这个情境,问一句并记住
        else:
            auto += 1                       # 之后再见直接做,不再打扰
    n = len(day)
    print(f"  一天 {n} 件事,来自 {len(CONTEXTS)} 种重复出现的情境")
    print(f"  被动式智能体:用户要输入 {asked_reactive} 条指令(每件事都得自己说)")
    print(f"  主动式智能体:用户只输入 {asked_proactive} 条指令,其余 {auto} 件自动完成")
    print("  结论:主动性把提示负担从『事件数』降到『情境数』——这正是讲义 p8 的『lower prompting burden』。")


# ───────────────────── 【2】GUM:提出—检索—修订(讲义 p24–25) ─────────────────────
def feats(text):
    """极简特征:中文按字、英文按词,用来算命题之间的 Jaccard 相似度。"""
    return set(re.findall(r"[a-z0-9]+|[\u4e00-\u9fff]", text.lower()))


def jaccard(a, b):
    return len(a & b) / len(a | b)


def gum_revise():
    """对每条新命题:检索相似的旧命题,然后支持(置信度升)、矛盾(降)或合并(去重)。"""
    print("\n【2】GUM:从观察到命题,提出—检索—修订")
    # 已有命题:文本 + 证据份数。置信度 = c/(c+2)(伪计数 2 的平滑)
    props = [
        ["喜欢做搞笑幻灯片", 2],
        ["与 michael mernstein 合作做 gum", 8],
        ["对在 acl 演讲感到兴奋", 3],
    ]
    NEG = ("结束", "取消", "不再", "退出")          # 手写的矛盾标记(模拟里用规则代替 LLM)
    # 三条新观察提出的候选命题(对应讲义 p25 右列的三种修订结果)
    candidates = [
        ("喜欢做搞笑幻灯片", 2),                    # 又看到两次 → 支持
        ("与 michael mernstein 合作已结束", 1),     # 看到相反证据 → 置信度下调
        ("对参加 acl 2025 感到兴奋", 2),            # 和旧命题几乎同一件事 → 合并
    ]
    def conf(c):
        return c / (c + 2)
    print("  修订前的命题:" + "、".join(f"『{t}』{conf(c):.2f}" for t, c in props))
    for text, c in candidates:
        best_i, best_s = None, 0.0
        for i, (t, _) in enumerate(props):
            s = jaccard(feats(text), feats(t))
            if s > best_s:
                best_i, best_s = i, s
        target = props[best_i]
        old_text, before = target[0], conf(target[1])
        if any(neg in text for neg in NEG):
            target[1] = max(0, target[1] - 3)
            print(f"  提出『{text}』→ 检索到『{old_text}』(相似度 {best_s:.2f})→ 相反证据,置信度 {before:.2f} → {conf(target[1]):.2f}")
        elif best_s >= 0.4:
            target[1] += c
            merged = text != old_text
            if merged:
                target[0] = text if len(text) > len(old_text) else old_text
            label = "重复已合并" if merged else "同一条命题,置信度更新"
            print(f"  提出『{text}』→ 检索到『{old_text}』(相似度 {best_s:.2f})→ {label},置信度 {before:.2f} → {conf(target[1]):.2f}")
        elif best_s >= 0.15:
            target[1] += c
            print(f"  提出『{text}』→ 检索到『{old_text}』(相似度 {best_s:.2f})→ 支持原命题,置信度 {before:.2f} → {conf(target[1]):.2f}")
        else:
            props.append([text, c])
            print(f"  提出『{text}』→ 最相似的旧命题相似度只有 {best_s:.2f} → 作为新命题加入")
    print("  修订后的命题:")
    for t, c in props:
        print(f"  『{t}』  置信度 {conf(c):.2f}(证据 {c} 份)")
    print("  结论:同一件事的证据让置信度上升,相反的证据让它下降,重复的命题被合并——")
    print("        用户模型从此是一张可维护的表,而不是一团聊天记录(讲义 p24)。")


# ───────────────────── 【3】何时开口:期望效用与打断门槛(讲义 p12、p27) ─────────────────────
def interrupt_gate():
    """GUMBO 的触发条件:E[U_interrupt] > E[U_¬interrupt],解出置信度门槛并扫描验证。"""
    print("\n【3】何时开口:GUMBO 的期望效用与打断门槛")
    B, C_FP, C_FN = 10.0, 6.0, 4.0   # 收益 / 误报代价 / 漏报代价
    threshold = C_FP / (B + C_FP + C_FN)
    print(f"  取 B={B:.0f}, C_FP={C_FP:.0f}, C_FN={C_FN:.0f}:")
    print(f"  E[U_int] = P·B − (1−P)·C_FP,  E[U_¬int] = −P·C_FN")
    print(f"  解不等式得门槛 P* = C_FP/(B+C_FP+C_FN) = {threshold:.2f}")
    print(f"  {'P(τ)':>6} {'E[U_int]':>10} {'E[U_¬int]':>10}  决定")
    for i in range(11):
        p = i / 10
        ei = p * B - (1 - p) * C_FP
        en = -p * C_FN
        en = en if en != 0 else 0.0          # 避免 -0.00
        if ei > en + 1e-9:
            act = "开口"
        elif ei < en - 1e-9:
            act = "沉默"
        else:
            act = "恰在门槛上"
        print(f"  {p:>6.1f} {ei:>10.2f} {en:>10.2f}  {act}")
    print("  误报代价越大,门槛越高——助手越『嘴严』:")
    for b, cfp, cfn in [(10, 2, 8), (10, 6, 4), (2, 8, 2)]:
        print(f"    B={b:>2}, C_FP={cfp}, C_FN={cfn} → P* = {cfp / (b + cfp + cfn):.2f}")
    print("  结论:『何时打断』是一道期望效用的算术题:只有置信度越过门槛才值得打扰用户(讲义 p27)。")


# ───────────────────── 【4】NAP:预测下一个动作(讲义 p32–33、p37) ─────────────────────
USERS = [
    ("小静(习惯性很强)", 0.90, ["起床", "刷邮件", "写代码", "开站会", "看实验", "写论文"]),
    ("小柯(比较有规律)", 0.70, ["起床", "锻炼", "刷邮件", "写代码", "看视频", "睡觉"]),
    ("小任(偶尔随性)", 0.50, ["起床", "刷邮件", "开会", "写代码", "购物", "看视频"]),
    ("小漫(随心所欲)", 0.30, ["起床", "看视频", "写代码", "购物", "刷邮件", "睡觉"]),
]


def nap_predict():
    """事件序列上的下一动作预测:从每个用户的历史里学『上一个动作 → 下一动作』的转移。"""
    print("\n【4】NAP:给定过去 k=1 个事件,预测下一个动作")
    rng = random.Random(SEED)
    print(f"  {'用户':<14} {'习惯强度':>6} {'训练事件':>6} {'测试事件':>6} {'预测准确率':>8}")
    for name, p, chain in USERS:
        n_act = len(chain)
        nxt = {chain[i]: chain[(i + 1) % n_act] for i in range(n_act)}   # 这个用户的习惯环路
        seq = [rng.randrange(n_act)]
        for _ in range(500):
            if rng.random() < p:
                seq.append(chain.index(nxt[chain[seq[-1]]]))
            else:                       # 随心一下:均匀跳到任意动作
                seq.append(rng.randrange(n_act))
        train, test = seq[:400], seq[400:]
        trans = defaultdict(Counter)    # 只用训练段统计转移计数
        for a, b in zip(train, train[1:]):
            trans[a][b] += 1
        hit = 0
        for a, b in zip(test, test[1:]):
            pred = trans[a].most_common(1)[0][0] if trans[a] else 0
            hit += (pred == b)
        acc = hit / (len(test) - 1)
        print(f"  {name:<14} {p:>6.2f} {len(train):>6} {len(test) - 1:>6} {acc:>10.2f}")
    print("  结论:同一个预测器,习惯性用户的准确率能到 0.9,随心的用户只有 0.4 上下——")
    print("        『some users are more predictable than others』(讲义 p37)。")


# ───────────────────── 【5】观察者智能体:四象限与时机指标(讲义 p40、p44、p48–49) ─────────────────────
def observer_quadrants():
    """模拟一条工作流时间线:启发式观察者决定何时触发,按四种结果分类并算时机指标。"""
    print("\n【5】观察者智能体:四象限与时机(When to Assist)的 P/R/F1")
    rng = random.Random(SEED)
    moments = []                       # (重复次数, 是否卡住, 用户是否真的需要帮助)
    rep, stuck = 1, False
    for _ in range(400):
        if rng.random() < 0.35 and rep < 12:
            rep += 1                   # 又做了一次同样的操作
        else:
            rep = 1                    # 换了个操作
        stuck = rng.random() < 0.08
        pattern = rep >= 3 or stuck    # 讲义 p49 的证据:反复同一操作、卡住
        needs = pattern
        if needs and rng.random() < 0.15:
            needs = False              # 用户其实自己搞得定
        if not needs and rng.random() < 0.05:
            needs = True               # 偶发的真实需求,行为上看不出来
        moments.append((rep, stuck, needs))

    def run(threshold):
        quad = Counter()               # 讲义 p48 的四象限
        for rep, stuck, needs in moments:
            prompt = rep >= threshold or stuck
            if needs and prompt:
                quad["正确检测"] += 1
            elif needs and not prompt:
                quad["漏掉所需"] += 1
            elif not needs and prompt:
                quad["误检测"] += 1
            else:
                quad["无响应"] += 1
        tp = quad["正确检测"]
        prec = tp / (tp + quad["误检测"]) if tp + quad["误检测"] else 0.0
        rec = tp / (tp + quad["漏掉所需"]) if tp + quad["漏掉所需"] else 0.0
        f1 = 2 * prec * rec / (prec + rec) if prec + rec else 0.0
        return quad, prec, rec, f1

    for label, th in [("着急的观察者(重复 ≥2 就出手)", 2), ("谨慎的观察者(重复 ≥4 才出手)", 4)]:
        quad, prec, rec, f1 = run(th)
        print(f"  {label}:")
        print(f"    正确检测 {quad['正确检测']:>3} | 漏掉所需 {quad['漏掉所需']:>3} | "
              f"误检测 {quad['误检测']:>3} | 无响应 {quad['无响应']:>3}")
        print(f"    准确率 {(quad['正确检测'] + quad['无响应']) / len(moments):.2f}  "
              f"精确率 {prec:.2f}  召回率 {rec:.2f}  F1 {f1:.2f}")
    print("  结论:门槛放低召回率高但误检测多(在不需要的时刻打扰人),门槛收紧后误检测变少、")
    print("        漏掉所需变多——『何时出手』本质上就是在精确率和召回率之间取舍(讲义 p44–45)。")


def main():
    print("=" * 68)
    print("第十九讲配套实验:主动式智能体的五个核心概念(规则模拟,非真模型)")
    print("=" * 68)
    reactive_vs_proactive()
    gum_revise()
    interrupt_gate()
    nap_predict()
    observer_quadrants()
    return 0


if __name__ == "__main__":
    import sys
    sys.exit(main())
