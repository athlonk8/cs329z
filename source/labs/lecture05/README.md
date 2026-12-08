# 第五讲配套实验:用零依赖的 Python 把「框架与编排」做一遍

一个 297 行的脚本 `orchestrate_mini.py`,把第五讲里出现的几类核心抽象各实现一次:DSPy 式的**签名与结构化输出**、**指标评测**、**指令优化(GEPA 式反思)**、LangGraph 式的 **State/Node/条件 Edge 状态图**、Temporal 式的 **Activity 重试、执行历史重放与持久 sleep**,最后从运行记录算一份 **可观测性迷你仪表盘**。语料是仿照讲义生成的 50 封带金标签的日历邮件(固定随机种子,可复现),不下载任何模型、不联网、不需要 API Key,任何装了 Python 3 的机器都能直接跑。

## 怎么运行

```bash
python3 orchestrate_mini.py
```

全程使用 Python 标准库(`re`、`random`、`json`、`statistics`、`collections`),几秒内跑完。**重要**:脚本里的「模型」全部由手写规则模拟,不是真的 LLM——凡是「模型输出」的地方(抽取事件、挑表情符号),都是查表和正则;这是刻意的简化,详见下文「诚实的说明」。

## 它演示了什么

| 脚本里的部分 | 对应讲义内容 | 你能看到的结论 |
|---|---|---|
| 【1】签名与结构化输出 | Signatures:字符串签名 → 类型化 → Signature 类(p24–28、p61) | 同一个函数按「契约」输出固定字段的 Prediction;邮件里没有事件时输出 None 而不是编一个 |
| 【2】数据与指标 | 50 封邮件、30/20 切分、event_metric(p37–39) | date/start/duration 全部精确匹配才得 1 分;event_name 是自由文本不评分 |
| 【3】优化器模拟 | GEPA:反思错例、改指令、前后对比(p40–44) | 看几条错例就能定位失败模式,把换算规则写进「指令」后 train/test 都升到 100% |
| 【4】状态图 | LangGraph:State / Node / 条件 Edge(p53–71) | 有事件的邮件走完 extract → pick_emoji → add_to_calendar;没有事件的被条件边直接送 END |
| 【5】持久执行 | Temporal:RetryPolicy、执行历史、持久 sleep(p100–117) | flaky 活动重试到第 3 次成功;worker 在 sleep 中被杀,新 worker 重放历史、结果不重跑、事件不重复 |
| 【6】迷你仪表盘 | 可观测性:trace、延迟分位、成本(p118–121) | 从执行历史直接算出重试次数、P50/P99 延迟、词元数与成本 |

一个**诚实的说明**:讲义里的 DSPy、LangGraph、Temporal 都是驱动真实 LLM 的框架;本实验为了零依赖,用三样东西替身——(1)「模型」是一个带刻意的两种缺陷的正则抽取器(`model_naive`:丢 am/pm、不认识 hour 短语),「优化」就是把这两种失败模式写进规则得到 `model_optimized`,以此模拟 GEPA「大模型反思、小模型被调、只改指令」的过程;(2)「图」是一个几十行的字典 + 函数状态机,复刻 StateGraph「节点返回增量、条件边返回节点名」的语义;(3)「Temporal」用虚拟时钟和一条执行历史列表模拟:活动结果记进历史、重放时跳过已记录的结果——机制与讲义一致,但没有分布式服务端。数字(47%→100% 等)来自本实验自己的语料,量级上呼应讲义的 55.0%→100.0%(p43),但不要把它们当成普遍结论。

## 运行输出(节选)

```
【1】签名与结构化输出:契约约束下的三条消息(p24–28、p61)
    Prediction(event_name='dentist appointment', date='2026-08-04', start='17:45', duration_minutes=120) 契约校验=True
    Prediction(event_name='coffee', date='2026-05-24', start='14:00', duration_minutes=60) 契约校验=True
    Prediction(event_name=None, date=None, start=None, duration_minutes=None) 契约校验=True

【2】数据与指标:50 封邮件,30 训练 / 20 测试(p37–39)
    语料构成:{'有事件': 40, '无事件': 10};指标:date+start+duration 全对才得 1 分
    测试集 20 条中有 16 条带事件

【3】优化器模拟:反思错例 → 换指令 → 前后对比(p40–44)
    训练集上的错例(未经优化,最多看 3 条):
      - Wrong -> duration_minutes: expected 120, got None
      - Wrong -> start: expected '14:00', got '02:00'; duration_minutes: expected 60, got None
      - Wrong -> duration_minutes: expected 60, got None
    反思结论:错例集中在 12 小时制未换算、hour 短语未识别——写进"指令"再跑
    train: 47% → 100%    test: 60% → 100%

【4】LangGraph 式状态图:State + Node + 条件 Edge(p53–71)
    路径 START → extract → pick_emoji → add_to_calendar → __end__
      终态:event_name='dentist appointment' start='17:45' emoji='🦷' status='added to calendar'
    路径 START → extract → __end__
      终态:event_name=None start=None emoji=None status=None

【5】Temporal 式持久执行:重试 + 历史重放 + 持久 sleep(p100–117)
    活动 select_emoji 故意 flaky:前 2 次抛 503(p108)
    calendar: added to calendar(attempt 1→3 后成功)
    reminder 启动,worker 在 sleep 第 10 秒被杀……
    杀掉后查询状态:RUNNING(历史里有 6 条已记录的活动结果,但无存活 worker)
    拉起新 worker:
    重放:历史里有 6 条已记录的活动结果,全部跳过不再执行(LLM 步骤不重跑)
    结果:Reminder! (Appointment reminder: phone interview with Wei Zhang...)
    2026-02-10 的日历事件:['phone interview'] —— 只有一个,没有重复

【6】可观测性迷你仪表盘:从执行历史统计(p118–121)
    活动执行 6 次成功 / 含重试共 10 次尝试;重试 4 次
    活动延迟 P50=18ms P99=25ms 总词元≈2520 成本≈0.0015 美元
    执行历史共 18 条记录(workflow / activity / retry / timer)

结论:契约保证格式,指标驱动优化;控制流在程序里(条件边)时行为可预测;把副作用记进历史后,worker 死了工作流也能接着跑。
```

## 可以动手改的地方

1. **削弱「优化后的模型」**:把 `model_optimized` 里 hour 短语字典 `PHRASES` 删掉一项(比如 `"half an hour": 30`),重跑【3】,看 test 从 100% 掉到多少——哪条金标签是 30 分钟的邮件会开始挂?这复现了「指令覆盖不全 → 指标下滑」的因果链。
2. **改重试策略**:把 `RETRY` 的 `maximum_attempts` 从 5 改成 2,再跑【5】。flaky 的 `select_emoji` 前两次必失败,工作流会在第 3 次尝试时用尽预算抛错——对照讲义 p102 的 `RetryPolicy(maximum_attempts=5)`,体会「重试上限」为什么必须是显式配置。
3. **把条件边写错**:在 `build_calendar_graph` 的 `route` 里把判断条件改成只看 `d["event_name"]`(忽略 date 和 start),然后找一封只有部分字段的邮件跑【4】。对照讲义 p69 的写法,理解为什么条件边是普通 Python 函数、以及判断不严会发生什么。
4. **给仪表盘加 P95**:【6】里用 `sorted(LAT)` 算了 P50 和 P99,试着加一行 P95;再把模拟的活动延迟(那三个 12/25/18ms)改得更悬殊,看 P99 如何被单个慢活动拉高——这正是讲义 p120–121 里 P50/P99 分位数的作用。

本实验由本站整理,代码以 MIT 许可开源;内容依据斯坦福 CS 329Z 第五讲讲义,讲义版权归原作者所有。
