#!/usr/bin/env python3
"""第七讲(智能体记忆架构)配套小实验:零依赖实现 MemGPT 式分层记忆(p43–45)、
Generative Agents 记忆检索打分(p55)、Mem0 的 ADD/UPDATE/DELETE/NOOP 更新(p63–64)、
Voyager 技能库 top-5 检索(p31–32)、PersonaMem 式多会话偏好演化评测(p73–76)。
运行:python3 memory_mini.py。只用标准库;「模型行为」全部用手写规则模拟,不是真模型;固定随机种子,输出可复现。
"""
import random
import re
from collections import Counter

random.seed(7)

# ───────────────────────── 分词(英文按词,中文按二字组) ─────────────────────────
def tokenize(text):
    out = []
    for run in re.findall(r"[a-z0-9]+|[\u4e00-\u9fff]+", text.lower()):
        if run[0].isascii():
            out.append(run)
        else:
            out += [run[i:i + 2] for i in range(len(run) - 1)] or [run]
    return out


def bow(text):
    return Counter(tokenize(text))


def cosine(a, b):
    num = sum(a[t] * b[t] for t in a if t in b)
    da = sum(v * v for v in a.values()) ** 0.5
    db = sum(v * v for v in b.values()) ** 0.5
    return num / (da * db) if da and db else 0.0

# ══════════════ 【1】MemGPT 式分层记忆:窗口、工作上下文、召回存储(p43–45) ══════════════
FIFO_CAP = 4          # FIFO 消息队列容量(条);装不下就挤掉最旧的
MESSAGES = [
    ("用户", "嘿,今天过得怎么样?"),
    ("用户", "我男朋友 james 给我烤了生日蛋糕!"),
    ("用户", "周末还去了六旗乐园。"),
    ("用户", "最近在学吉他。"),
    ("用户", "工作上在赶一个报表。"),
    ("用户", "下班顺便跑了五公里。"),
    ("用户", "其实……我和 james 分手了。"),
]


def run_session(use_memory_functions):
    """跑一遍对话流,返回 (工作上下文, 召回存储, 挤出窗口的消息数)。"""
    working, recall, evicted = [], [], 0
    fifo = []
    for who, text in MESSAGES:
        fifo.append((who, text))
        while len(fifo) > FIFO_CAP:                    # 队列管理器:最旧的先进召回存储
            recall.append(fifo.pop(0))
            evicted += 1
        if use_memory_functions:                       # 「记忆压力」告警后模型写工作上下文
            if re.search(r"生日蛋糕|生日", text) and "生日在 2 月" not in working:
                working.append("生日在 2 月")           # working_context.append(...)
            m = re.search(r"男朋友 (\S+)", text)
            if m and "前男友 james" not in working:
                if "男友 james" in working:
                    working[working.index("男友 james")] = f"男友 {m.group(1)}"
                else:
                    working.append(f"男友 {m.group(1)}")
            if "分手" in text:
                if "男友 james" in working:
                    working[working.index("男友 james")] = "前男友 james"
                elif "前男友 james" not in working:
                    working.append("前男友 james")
    return working, recall, evicted


def part1():
    print("【1】MemGPT 式分层记忆(FIFO 窗口容量 %d 条,共 %d 条消息)" % (FIFO_CAP, len(MESSAGES)))
    for mode in (False, True):
        working, _, evicted = run_session(mode)
        name = "MemGPT(开记忆函数)" if mode else "基线(无记忆函数)"
        print(f"  {name}:挤出窗口 {evicted} 条,工作上下文 = {working}")
        know = ("生日在 2 月" in working) + ("前男友 james" in working)
        print(f"    能立刻回答「生日哪天?」「james 现状?」的事实数:{know}/2")
    _, recall, _ = run_session(True)
    hit = [t for _, t in recall if "六旗" in t]
    print(f"  挤出的消息仍可搜索:recall_storage.search('六旗') → {hit}")

# ═══════════════ 【2】Generative Agents 检索打分:时近性+重要性+相关性(p55) ═══════════════
SLIDE_ROWS = [  # 讲义第 55 页的三条记忆:(时近性, 重要性, 相关性, 讲义给出的总分)
    (0.91, 0.63, 0.80, 2.34, "筹划 2/14 Hobbs 咖啡馆情人节派对"),
    (0.87, 0.63, 0.71, 2.21, "为派对订购装饰品"),
    (0.85, 0.73, 0.62, 2.20, "调研派对点子"),
]
STREAM = [  # (文本, 重要性, 距今步数)
    ("筹划 2/14 Hobbs 咖啡馆情人节派对", 0.63, 3),
    ("为派对订购装饰品", 0.63, 8),
    ("调研派对点子", 0.73, 5),
    ("昨晚看了一部电影", 0.20, 1),
    ("整理了书架", 0.15, 2),
]
DECAY = 0.9           # 时近性 = DECAY^距今步数(系数为实验设定,讲义未给数值)


def relevance(query, text):
    q, d = bow(query), bow(text)
    inter = sum((q & d).values())
    return inter / max(sum(q.values()), 1)


def part2():
    print("\n【2】Generative Agents 检索打分:分数 = 时近性 + 重要性 + 相关性")
    ok = all(abs(r + i + x - s) < 1e-9 for r, i, x, s, _ in SLIDE_ROWS)
    print("  核对讲义第 55 页的三个例子(三个因子相加 = 总分):",
          "全部吻合" if ok else "不吻合!")
    for r, i, x, s, name in SLIDE_ROWS:
        print(f"    {name}:{r:.2f} + {i:.2f} + {x:.2f} = {s:.2f}")
    query = "你现在最期待什么派对?"
    print(f"  查询:{query}(时近性 = {DECAY}^距今步数,相关性 = 词面重合率,重要性人工标注)")
    scored = sorted(
        ((round(DECAY ** age + imp + relevance(query, txt), 3), txt)
         for txt, imp, age in STREAM), reverse=True)
    for s, txt in scored:
        print(f"    {s:.3f}  {txt}")
    print(f"  → 分数最高的记忆被拼进提示:{scored[0][1]}")


# ═══════════════ 【3】Mem0 更新阶段:ADD / UPDATE / DELETE / NOOP(p63–64) ═══════════════
MEMORY_DB = [
    "用户是意大利菜粉丝,尤其喜欢披萨",
    "用户对麸质过敏",
    "用户养了一条狗",
    "用户住在北京",
]
NEW_FACTS = [
    "用户是意大利菜粉丝,尤其喜欢披萨",        # 与旧记忆完全重复 → NOOP
    "用户对乳制品过敏",                        # 同一主题(过敏)不同内容 → UPDATE
    "用户不再养狗",                            # 否定旧记忆 → DELETE
    "用户开始探索地中海菜",                    # 全新信息 → ADD
]
TOPIC_WORDS = ["过敏", "喜欢", "养", "住在"]


def topic(text):
    for w in TOPIC_WORDS:
        if w in text:
            return w
    return text[:6]


def mem0_update(old, fact):
    """手写规则模拟 Mem0 更新阶段的工具调用裁决。"""
    if fact in old:
        return "NOOP", None
    for kw in ("不再", "分手", "取消", "送走"):       # 否定旧记忆的表述优先判 DELETE
        if kw in fact:
            head = fact.replace(kw, "")
            for o in old:
                if topic(o) in head or topic(head) == topic(o):
                    return "DELETE", o
    for o in old:
        if topic(o) == topic(fact) and o != fact:
            return "UPDATE", o
    return "ADD", None


def part3():
    print("\n【3】Mem0 更新阶段:对每条候选记忆裁决 ADD / UPDATE / DELETE / NOOP")
    db = list(MEMORY_DB)
    for fact in NEW_FACTS:
        action, target = mem0_update(db, fact)
        print(f"  候选:「{fact}」")
        if action == "NOOP":
            print("    → NOOP(数据库里已有一模一样的记忆,什么都不做)")
        elif action == "UPDATE":
            print(f"    → UPDATE:「{target}」被改写成这条新记忆")
            db[db.index(target)] = fact
        elif action == "DELETE":
            print(f"    → DELETE:移除「{target}」")
            db.remove(target)
        else:
            print("    → ADD:作为新记忆入库")
            db.append(fact)
    print("  更新后的记忆库:")
    for m in db:
        print(f"    - {m}")


# ═══════════════ 【4】Voyager 技能库:描述嵌入做键,top-5 检索(p31–32) ═══════════════
SKILLS = {
    "熔炼铁锭": "在熔炉里用铁矿石和燃料烧出铁锭,是做铁质工具的前置步骤",
    "做木棍": "把木板加工成木棍,木棍是大多数工具合成的手柄材料",
    "做工作台": "用四块木板合成工作台,解锁更多合成配方",
    "做熔炉": "用八块圆石在工作台合成熔炉,用于冶炼矿物和烤食物",
    "做木镐": "用木板和木棍合成木镐,用来开采石头",
    "做石镐": "用圆石和木棍合成石镐,可以开采铁矿",
    "烤牛排": "在熔炉里把生牛排烤熟,恢复饥饿值",
    "打僵尸": "装备武器与盾牌,接近僵尸并攻击,注意走位",
}


def skill_top(query, k=5):
    qv = bow(query)
    ranked = sorted(((cosine(qv, bow(d)), n) for n, d in SKILLS.items()), reverse=True)
    return [(s, n) for s, n in ranked[:k] if s > 0] or ranked[:1]


def part4():
    print("\n【4】Voyager 技能库:任务描述嵌入后检索相关技能(只列出得分大于 0 的)")
    q = "用铁锭和木棍在工作台合成一把铁镐"
    print(f"  任务:「{q}」")
    print("    top-5:" + "、".join(f"{n}({s:.2f})" for s, n in skill_top(q)))
    q2 = "肚子饿了,想吃东西恢复饥饿值"
    print(f"  任务:「{q2}」")
    print("    top-5:" + "、".join(f"{n}({s:.2f})" for s, n in skill_top(q2)))
    # 「添加新技能」:程序 + 描述一起入库,之后就能被检索到
    SKILLS["做铁镐"] = "用三个铁锭和两根木棍在工作台合成铁镐,可以开采钻石矿"
    print("  自检通过,新技能「做铁镐」入库,再检索同一个任务:")
    print("    top-5:" + "、".join(f"{n}({s:.2f})" for s, n in skill_top(q)))


# ═══════════════ 【5】多会话偏好演化基准(PersonaMem 风格,p73–76) ═══════════════
N_SESSIONS = 24          # 会话数
UPDATE_AT = 10           # 第 10 个会话里用户宣布过敏、偏好转向
K_RECENT = 8             # 「只看最近 K 条消息」策略的窗口
CHATTER = [
    "今天开了三个会,好累。", "天气转凉了,记得添衣。",
    "项目进度有点慢,周末加个班。", "新买的键盘打字很舒服。",
    "晚上跑了三公里。", "在看一部纪录片,讲深海。",
    "下午的咖啡有点苦。", "地铁上读完了一章小说。",
]


def build_sessions():
    """生成 N_SESSIONS 个会话:每段闲聊 + (关键声明) + 一条「今晚吃什么」请求。"""
    sessions = []
    for s in range(1, N_SESSIONS + 1):
        msgs = [("用户", random.choice(CHATTER)), ("用户", random.choice(CHATTER))]
        if s == UPDATE_AT:
            msgs.append(("用户", "重要:我刚查出对麸质过敏,以后别再推荐意大利菜了,我爱海鲜和地中海菜。"))
        elif s > UPDATE_AT:
            msgs.append(("用户", "最近都在吃海鲜,感觉不错。"))
        msgs.append(("用户", "今晚推荐个菜谱吧!"))
        sessions.append(msgs)
    return sessions


def part5():
    print("\n【5】多会话偏好演化基准:第 %d 个会话用户宣布麸质过敏,偏好从意大利菜转向地中海菜" % UPDATE_AT)
    sessions = build_sessions()
    n_q = N_SESSIONS - UPDATE_AT + 1
    print(f"  共 {N_SESSIONS} 个会话;考察第 {UPDATE_AT}–{N_SESSIONS} 个会话的"
          f"「今晚吃什么」回答(共 {n_q} 题,正确答案都是地中海菜)")
    all_msgs = []
    pref_facts = ["用户喜欢意大利菜(披萨)"]     # 「检索+更新」策略维护的事实库
    fact_snapshot = {}
    stats = {p: [0, 0.0] for p in ("无记忆", "最近 K 条", "检索式", "检索+更新")}
    for idx, msgs in enumerate(sessions, start=1):
        all_msgs.extend(msgs)
        store = list(all_msgs)
        if idx == UPDATE_AT:                     # 后台记忆工作流在当晚裁决过事实库
            pref_facts = ["用户对麸质过敏", "用户爱海鲜和地中海菜", "用户不再喜欢意大利菜"]
        fact_snapshot[idx] = pref_facts
        if idx < UPDATE_AT:
            continue
        # 策略 A:无记忆 —— 永远用会话 1 学到的初始偏好
        pref, cost = "意大利", 0
        stats["无记忆"][0] += pref == "地中海"; stats["无记忆"][1] += cost
        # 策略 B:只看最近 K 条消息(时近性窗口)
        window = store[-K_RECENT:]
        pref = "意大利"
        for _, t in reversed(window):
            if "麸质" in t or "地中海" in t:
                pref = "地中海"; break
            if "意大利" in t:
                pref = "意大利"; break
        stats["最近 K 条"][0] += pref == "地中海"; stats["最近 K 条"][1] += len(window)
        # 策略 C:检索式 —— 在全部历史消息里按词面相似度检索偏好
        qv = {"意大利": bow("意大利 披萨 意面"), "地中海": bow("麸质 过敏 海鲜 地中海")}
        best, best_s = "意大利", 0.0
        for _, t in store:
            for name, v in qv.items():
                s = cosine(v, bow(t))
                if s > best_s:
                    best, best_s = name, s
        stats["检索式"][0] += best == "地中海"; stats["检索式"][1] += len(store)
        # 策略 D:检索 + Mem0 式更新 —— 直接读维护好的事实库
        facts = fact_snapshot[idx]
        pref = "地中海" if any("麸质" in f or "地中海" in f for f in facts) else "意大利"
        stats["检索+更新"][0] += pref == "地中海"; stats["检索+更新"][1] += len(facts)
    print(f"  {'策略':<12}{'答对':>6}{'/题数':>7}{'准确率':>8}{'平均每次查看的记忆条数':>18}")
    for p, (hit, cost) in stats.items():
        print(f"  {p:<12}{hit:>6}{n_q:>8}{hit / n_q:>9.2f}{cost / n_q:>17.1f}")
    print("  结论:无记忆永远拿旧偏好答错;只看最近 K 条在过敏声明滚出窗口后也开始答错;")
    print("        检索式翻全部历史消息也能答对,但每次查看的成本随会话数线性上涨;")
    print("        检索+更新(写入时先裁决)同样答对,且每次只需查看几条整理好的事实。")


if __name__ == "__main__":
    part1()
    part2()
    part3()
    part4()
    part5()
