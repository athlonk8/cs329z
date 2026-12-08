#!/usr/bin/env python3
"""第五讲(Frameworks & Orchestration)配套小实验:零依赖实现签名式抽取、指标评测、
指令优化、LangGraph 式状态图与 Temporal 式持久执行。

对应官方讲义 lecture05.pdf 的几块内容:
  - 签名/结构化输出:ExtractEvent 契约与类型校验           —— 讲义 p24–28、p61
  - 数据与指标:50 封邮件、全字段精确匹配 event_metric      —— 讲义 p37–41
  - 优化器模拟:反思失败样例 → 改"指令" → 前后对比         —— 讲义 p42–44(GEPA)
  - LangGraph:State / Node / 条件 Edge 的最小状态图        —— 讲义 p53–71
  - Temporal:Activity 重试、执行历史重放、持久 sleep       —— 讲义 p95–117
  - 可观测性:从执行历史算延迟分位/成功率/成本的迷你仪表盘  —— 讲义 p118–121

运行:  python3 orchestrate_mini.py
只用 Python 标准库,不联网、不调用任何 LLM——所有"模型"输出都由手写规则模拟。
"""
import json
import random
import re
import statistics
import sys
from collections import Counter

random.seed(0)

# ───────────── 【0】语料:仿照讲义生成 50 封带金标签的邮件(p37) ─────────────
TITLES = ["haircut", "dentist appointment", "lab meeting", "phone interview",
          "coffee with John", "thesis defense", "office hours", "group sync"]
NAMES = ["Jesse", "Wei Zhang", "Maria", "the team"]
DUR_WORDS = [("one hour", 60), ("30 minutes", 30), ("45 minutes", 45), ("two hours", 120)]
MONTHS = ["January", "February", "March", "April", "May", "June", "July",
          "August", "September", "October", "November", "December"]
NO_EVENT = ["Thanks for sending the slides, they look great!",
            "CS329Z Open Router Credits have arrived! Please check your inbox.",
            "Loved your talk today — slides were super clear.",
            "Reminder that the reading response is due Sunday."]


def gen_rows(n=50):
    rows = []
    for i in range(n):
        if i % 5 == 4:                                  # 每 5 封有 1 封没有事件
            rows.append({"email": NO_EVENT[i % len(NO_EVENT)], "event_name": None,
                         "date": None, "start": None, "duration_minutes": None})
            continue
        title = TITLES[(i * 3) % len(TITLES)]
        m, day, year = MONTHS[i % 12], 3 + (i * 7) % 25, 2026
        hour24, mm = 9 + (i * 5) % 9, (i * 15) % 60
        if i % 2 == 0:                                  # 一半用 12 小时制,一半用 24 小时制
            tstr = f"{hour24 % 12 or 12}:{mm:02d}{'am' if hour24 < 12 else 'pm'}"
        else:
            tstr = f"{hour24:02d}:{mm:02d}"
        words, dur = DUR_WORDS[i % len(DUR_WORDS)]       # 一半是 "N minutes",一半是 hour 短语
        email = (f"Appointment reminder: {title} with {NAMES[i % len(NAMES)]} "
                 f"on {m} {day}, {year} at {tstr}. It will run for {words}.")
        rows.append({"email": email, "event_name": title,
                     "date": f"{year}-{MONTHS.index(m) + 1:02d}-{day:02d}",
                     "start": f"{hour24:02d}:{mm:02d}", "duration_minutes": dur})
    return rows


ROWS = gen_rows()
random.Random(0).shuffle(ROWS)                # 固定种子,复现讲义 p38 的 30/20 切分
TRAIN, TEST = ROWS[:30], ROWS[30:]

# ───────── 【1】签名:用规则模拟一个"模型",输出须满足 ExtractEvent 契约(p24–28、p61) ─────────
EVENT_RE = re.compile(r"reminder: (.*?) with .*? on (\w+) (\d+), (\d+) at "
                      r"(\d{1,2}):(\d{2})(am|pm)?\. It will run for (.+?)\.")
PHRASES = {"one hour": 60, "an hour": 60, "half an hour": 30, "two hours": 120}


def model_naive(email):
    """未经"优化指令"的小模型:只会 24 小时制和 'N minutes'(对应讲义 p41 的低分状态)"""
    m = EVENT_RE.search(email)
    if not m:
        return {"event_name": None, "date": None, "start": None, "duration_minutes": None}
    title, mon, day, year, hh, mi, ap, durw = m.groups()
    dm = re.fullmatch(r"(\d+) minutes", durw)
    return {"event_name": title,
            "date": f"{year}-{MONTHS.index(mon) + 1:0>2}-{day:0>2}",
            "start": f"{int(hh):02d}:{mi}",          # 直接当 24 小时制,am/pm 丢失!
            "duration_minutes": int(dm.group(1)) if dm else None}


def model_optimized(email):
    """带"学出来的指令"的同一模型:am/pm 换算 + hour 短语 + 严格契约(p42–44)"""
    out = model_naive(email)
    m = EVENT_RE.search(email)
    if not m:
        return out
    title, mon, day, year, hh, mi, ap, durw = m.groups()
    if ap:                                            # 12 小时制才需要换算(pm 加 12)
        hour = int(hh) % 12 + (12 if ap == "pm" else 0)
    else:                                             # 已是 24 小时制,原样保留
        hour = int(hh)
    dm = re.fullmatch(r"(\d+) minutes", durw)
    return {"event_name": title,
            "date": f"{year}-{MONTHS.index(mon) + 1:0>2}-{day:0>2}",
            "start": f"{hour:02d}:{mi}",
            "duration_minutes": int(dm.group(1)) if dm else PHRASES.get(durw)}


# ─────────────── 【2】指标:date/start/duration 全字段精确匹配才算对(p39) ───────────────
def event_metric(gold, pred):
    """event_name 是自由文本不评分;同时返回给"反思模型"看的反馈文本(p39)"""
    checks = {"date": pred["date"] == gold["date"],
              "start": pred["start"] == gold["start"],
              "duration_minutes": pred["duration_minutes"] == gold["duration_minutes"]}
    score = float(all(checks.values()))
    wrong = [f"{k}: expected {gold[k]!r}, got {pred[k]!r}"
             for k, ok in checks.items() if not ok]
    feedback = "All fields correct." if not wrong else "Wrong -> " + "; ".join(wrong)
    return score, feedback


def evaluate(model, devset):
    return sum(event_metric(gold, model(gold["email"]))[0] for gold in devset) / len(devset)


# ─────────── 【4】LangGraph 式状态图:State + Node + 条件 Edge(p53–71) ───────────
EMOJI = {"dentist": "🦷", "coffee": "☕", "meeting": "📅", "lecture": "📚",
         "walk": "🚶", "interview": "📞", "office": "🕐", "defense": "🎓",
         "sync": "🔄", "haircut": "💈"}
END = "__end__"
CALENDAR = {}                                          # 由节点写入的"日历"


def pick_emoji_for(title):
    for key, e in EMOJI.items():
        if key in (title or "").lower():
            return e
    return "📌"


def build_calendar_graph():
    """mini StateGraph:节点返回增量,条件边返回下一个节点名(p62–70)"""
    nodes = {}

    def extract(state):                               # 节点只返回你改动的部分(p63)
        return {"details": model_optimized(state["email"])}

    def route(state):                                 # 普通 Python 决定去向(p69)
        d = state["details"]
        return "pick_emoji" if d["event_name"] and d["date"] and d["start"] else END

    nodes["extract"] = extract
    nodes["pick_emoji"] = lambda s: {"emoji": pick_emoji_for(s["details"]["event_name"])}
    nodes["add_to_calendar"] = lambda s: (
        CALENDAR.setdefault(s["details"]["date"], []).append(
            {"title": s["details"]["event_name"], "start": s["details"]["start"],
             "emoji": s["emoji"]}) or {"status": "added to calendar"})
    edges = {"extract": route, "pick_emoji": "add_to_calendar", "add_to_calendar": END}

    def invoke(initial):
        state, path, name = dict(initial), ["START"], "extract"
        while name != END:
            state.update(nodes[name](state))           # 增量合并
            path.append(name)
            name = edges[name](state) if callable(edges[name]) else edges[name]
        path.append(END)
        return state, path

    return invoke


GRAPH_RUN = build_calendar_graph()

# ───── 【5】Temporal 式持久执行:重试策略 + 执行历史 + 持久 sleep(p95–117) ─────
CLOCK = {"ms": 0}                                      # 虚拟时钟(不真睡,秒级跑完)
HISTORY = []                                           # 服务端的"执行历史与状态"(p98)
RETRY = {"initial_interval_s": 1, "maximum_attempts": 5}   # 讲义 p102 的 RetryPolicy
LAT = []                                               # 活动耗时(模拟值),供【6】统计


def record(kind, **kw):
    HISTORY.append({"kind": kind, "at_ms": CLOCK["ms"], **kw})


def run_activity(name, fn, *args, fail_below=None):
    """执行一个 activity;服务器按 RetryPolicy 替你重试(p108–109)"""
    for attempt in range(1, RETRY["maximum_attempts"] + 1):
        if fail_below is not None and attempt < fail_below:
            record("activity_retry", name=name, attempt=attempt,
                   error="503 Service Unavailable")
            CLOCK["ms"] += RETRY["initial_interval_s"] * 1000 * attempt   # 退避
            continue
        CLOCK["ms"] += {"extract_event": 12, "select_emoji": 25,
                        "add_to_calendar": 18}[name]
        LAT.append({"extract_event": 12, "select_emoji": 25, "add_to_calendar": 18}[name])
        result = fn(*args)
        record("activity_result", name=name, attempt=attempt, result=result)
        return result
    raise RuntimeError(f"{name} failed after {RETRY['maximum_attempts']} attempts")


def calendar_workflow(email, wf_id):
    """活动结果全部记入历史;工作流本身只做确定性的编排(p102)"""
    record("workflow_started", id=wf_id)
    details = run_activity("extract_event", model_optimized, email)
    if details["event_name"] is None or details["date"] is None or details["start"] is None:
        record("workflow_completed", id=wf_id, result="no event found in email")
        return "no event found in email"
    emoji = run_activity("select_emoji", pick_emoji_for, details["event_name"], fail_below=3)
    run_activity("add_to_calendar",
                 lambda d, e: CALENDAR.setdefault(d["date"], []).append(
                     {"title": d["event_name"], "start": d["start"], "emoji": e}),
                 details, emoji)
    record("workflow_completed", id=wf_id, result="added to calendar")
    return "added to calendar"


def reminder_workflow(email, sleep_s, wf_id):
    """先入历,再 workflow.sleep;worker 可在中途被杀(p113–114)"""
    record("workflow_started", id=wf_id)
    record("child_workflow", id=wf_id + "-calendar")
    calendar_workflow(email, wf_id + "-calendar")
    record("timer_set", id=wf_id, seconds=sleep_s)
    return CLOCK["ms"] + sleep_s * 1000                 # worker 进入 sleep


def replay_and_finish(email, done_at, wf_id):
    """新 worker 从历史重放:已记录的活动结果不重跑(p115)"""
    n = sum(1 for h in HISTORY if h["kind"] == "activity_result")
    print(f"    重放:历史里有 {n} 条已记录的活动结果,全部跳过不再执行(LLM 步骤不重跑)")
    CLOCK["ms"] = done_at                               # 计时器到期
    msg = f"Reminder! ({email[:52]}...)"
    record("workflow_completed", id=wf_id, result=msg)
    return msg


# ───────────────────────────── 主程序 ─────────────────────────────
def main():
    print("【1】签名与结构化输出:契约约束下的三条消息(p24–28、p61)")
    for email in [ROWS[0]["email"], ROWS[2]["email"], NO_EVENT[0]]:
        d = model_optimized(email)
        ok = isinstance(d["duration_minutes"], int) or d["duration_minutes"] is None
        print(f"    Prediction(event_name={d['event_name']!r}, date={d['date']!r}, "
              f"start={d['start']!r}, duration_minutes={d['duration_minutes']!r})"
              f" 契约校验={ok}")

    print(f"\n【2】数据与指标:{len(ROWS)} 封邮件,{len(TRAIN)} 训练 / {len(TEST)} 测试(p37–39)")
    kinds = Counter("无事件" if r["event_name"] is None else "有事件" for r in ROWS)
    print(f"    语料构成:{dict(kinds)};指标:date+start+duration 全对才得 1 分")
    print(f"    测试集 {len(TEST)} 条中有 {sum(1 for r in TEST if r['event_name'])} 条带事件")

    print("\n【3】优化器模拟:反思错例 → 换指令 → 前后对比(p40–44)")
    print("    训练集上的错例(未经优化,最多看 3 条):")
    shown = 0
    for gold in TRAIN:
        _, fb = event_metric(gold, model_naive(gold["email"]))
        if fb != "All fields correct." and shown < 3:
            print(f"      - {fb}")
            shown += 1
    print("    反思结论:错例集中在 12 小时制未换算、hour 短语未识别——写进\"指令\"再跑")
    print(f"    train: {evaluate(model_naive, TRAIN):.0%} → {evaluate(model_optimized, TRAIN):.0%}"
          f"    test: {evaluate(model_naive, TEST):.0%} → {evaluate(model_optimized, TEST):.0%}")

    print("\n【4】LangGraph 式状态图:State + Node + 条件 Edge(p53–71)")
    ev_row = next(r for r in ROWS if r["event_name"])
    for email in [ev_row["email"], NO_EVENT[1]]:
        state, path = GRAPH_RUN({"email": email})
        d = state["details"]
        print(f"    路径 {' → '.join(path)}")
        print(f"      终态:event_name={d['event_name']!r} start={d['start']!r}"
              f" emoji={state.get('emoji')!r} status={state.get('status')!r}")

    print("\n【5】Temporal 式持久执行:重试 + 历史重放 + 持久 sleep(p100–117)")
    rem_row = next(r for r in ROWS if r["event_name"] and r["date"] != ev_row["date"])
    print("    活动 select_emoji 故意 flaky:前 2 次抛 503(p108)")
    print(f"    calendar: {calendar_workflow(ev_row['email'], 'retry-1')}(attempt 1→3 后成功)")
    t0 = CLOCK["ms"]
    done_at = reminder_workflow(rem_row["email"], 20, "reminder-1")
    print("    reminder 启动,worker 在 sleep 第 10 秒被杀……")
    CLOCK["ms"] = t0 + 10_000
    n_done = sum(1 for h in HISTORY if h["kind"] == "activity_result")
    print(f"    杀掉后查询状态:RUNNING(历史里有 {n_done} 条已记录的活动结果,但无存活 worker)")
    print("    拉起新 worker:")
    print(f"    结果:{replay_and_finish(rem_row['email'], done_at, 'reminder-1')}")
    titles = [e["title"] for e in CALENDAR.get(rem_row["date"], [])]
    print(f"    {rem_row['date']} 的日历事件:{titles} —— 只有一个,没有重复")

    print("\n【6】可观测性迷你仪表盘:从执行历史统计(p118–121)")
    ok_n = sum(1 for h in HISTORY if h["kind"] == "activity_result")
    tries = ok_n + sum(1 for h in HISTORY if h["kind"] == "activity_retry")
    tokens = 420 * ok_n                                 # 模拟:每次活动约 420 词元
    cost = tokens / 1_000_000 * 0.6                     # 模拟单价:0.6 美元/百万词元
    print(f"    活动执行 {ok_n} 次成功 / 含重试共 {tries} 次尝试;重试 {tries - ok_n} 次")
    print(f"    活动延迟 P50={statistics.median(LAT):.0f}ms"
          f" P99={sorted(LAT)[max(int(len(LAT) * 0.99) - 1, 0)]:.0f}ms"
          f" 总词元≈{tokens} 成本≈{cost:.4f} 美元")
    print(f"    执行历史共 {len(HISTORY)} 条记录(workflow / activity / retry / timer)")
    print("\n结论:契约保证格式,指标驱动优化;控制流在程序里(条件边)时行为可预测;"
          "把副作用记进历史后,worker 死了工作流也能接着跑。")
    return 0


if __name__ == "__main__":
    sys.exit(main())
