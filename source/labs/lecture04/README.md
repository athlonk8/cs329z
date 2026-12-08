# 第四讲配套实验:用零依赖的 Python 把工具调用循环搭一遍

一个 260 行的脚本 `tool_call_mini.py`,把第四讲的「函数调用」拆开重装一遍:JSON Schema 校验、模型输出的解析与容错、MCP 风格的 `tools/list` / `tools/call` 分发、带最大步数的 ReAct 式循环,以及 $\text{pass}^{k}$ / pass@k 可靠性指标。语料/数据只有三件:一个查表天气工具、一个只准四则运算的计算器、三个不同难度的模拟任务。不下载模型、不调用 LLM、不联网、不需要 API Key,任何装了 Python 3 的机器都能直接跑,几秒出结果。

## 怎么运行

```bash
python3 tool_call_mini.py
```

没有任何第三方依赖,也没有可选的重依赖部分。

## 它演示了什么

| 脚本里的部分 | 对应讲义内容 | 你能看到的结论 |
|---|---|---|
| 【1】迷你 JSON Schema 校验器 | Function Calling:工具即 JSON Schema(p50);MCP 的 inputSchema(p53) | 缺必填字段、类型不对、enum 取值非法,全都能被机械判定,报错还能定位到具体字段 |
| 【2】解析脏输出 + 相关性检测 | BFCL 例题(p60);失败模式:幻觉工具、编造参数(p67) | 代码围栏和前后废话不妨碍抽出调用;请求列表外的工具拿到的是「unknown tool」报错,而不是程序崩溃 |
| 【3】tools/list 与 tools/call | MCP 工具发现与执行(p53–54) | name 挑工具、arguments 过 schema、结果包成 content 数组回填——MCP 的两根支柱就是这么回事 |
| 【4】ReAct 循环 + 最大步数 | τ-bench 的调用轨迹(p63);No stopping rule(p4);恢复失败(p67) | 观察里的报错回填给「模型」后它能自我纠错(缺 location → 补上),4 步答完;而重试不换路的「模型」被 MAX_STEPS=6 强制停下 |
| 【5】$\text{pass}^{k}$ vs. pass@k | $\text{Pass}^{k}$ 公式(p64) | 同一组 20 次试验:平均 pass@3 = 0.76,平均 $\text{pass}^{3}$ 只有 0.34——「对一次就行」和「次次都对」是两个世界 |

一个诚实的说明:**脚本里的「模型」不是真的 LLM**。`ScriptedModel` 是一份手写剧本(按目标查表给出下一步),唯一的「智能」是一条纠错规则——收到「缺少必填字段 X」的报错就带上 X 重发,用来模拟真模型读到报错后的自我修正。第【4】(b) 个任务里那个「原样重试 6 次」的病态剧本,是对讲义 p67「retries the same failing call instead of backing off」的故意复现,不是脚本的 bug。工具执行、校验、分发、循环骨架则是真实可复用的代码,换上一个真的 LLM 决策函数就能直接当智能体外壳用。

另外两处简化:天气是查表(数值取自讲义 p49 的 Stanford 例子:74°F、sunny);计算器用 `ast` 白名单只放行加减乘除——所以 `sqrt(2)` 永远执行失败,这正是【4】(b) 里那个循环停不下来的原因。第【5】部分的 $\text{pass}^{k}$ / pass@k 不是跑了 τ-bench,而是按讲义 p64 的公式,对模拟出的「每任务 $n=20$ 次试验成功 $c$ 次」直接用 $\text{pass}^k=\binom{c}{k}/\binom{n}{k}$、$\text{pass@}k=1-\binom{n-c}{k}/\binom{n}{k}$ 计算;三个任务的难度 $p=0.9/0.5/0.2$ 是本实验的假设,不是任何论文里的数字。

## 运行输出(节选)

```
【1】迷你 JSON Schema 校验器(对应 p50 的 get_weather schema)
  合法调用      {"location": "Stanford", "units": "metric"}   -> 通过
  缺必填字段     {"units": "metric"}                           -> $: 缺少必填字段 'location'
  类型不对      {"location": 123}                             -> $.location: 期望类型 string,实际是 int(123)
  enum 取值非法 {"location": "Stanford", "units": "fahrenheit"} -> $.units: 'fahrenheit' 不在允许的取值 ['metric', 'imperial'] 里

【2】解析模型的脏输出 + 相关性检测(对应 p60、p67)
  从围栏+废话里解析出: {'name': 'get_weather', 'arguments': {'location': 'Stanford'}}
  只提供 add 却请求 mult -> unknown tool 'mult'(工具列表里没有它)
  幻觉工具 book_flight        -> unknown tool 'book_flight'(工具列表里没有它)

【3】tools/list 与 tools/call(对应 p53–54)
  tools/list -> ['get_weather', 'calculator', 'add']
  tools/call calculator((68-32)*5/9) -> content = 20.0

【4】ReAct 式循环(最大 6 步;模型由规则/查表模拟,非真 LLM)
  (a) 正常任务:查 Stanford 天气,把华氏温度换算成摄氏度
    目标:Stanford 现在多少摄氏度?
    步1 思考:先查天气
         调用 get_weather({"units": "imperial"})
         观察:参数校验失败: $: 缺少必填字段 'location'
    步2 思考:报错说缺 location,我补上再试
         调用 get_weather({"units": "imperial", "location": "Stanford"})
         观察:{"temp_f": 74, "conditions": "sunny"}
    步3 思考:74°F 不是摄氏度,换算一下
         调用 calculator({"expression": "(74-32)*5/9"})
         观察:23.3333
    步4 [最终回答] 信息齐了:74°F(晴)约等于 23.3°C
    结果:success(用了 4 步)

  (b) 病态任务:模型反复重试同一个失败调用,不知道换路
    目标:sqrt(2) 是多少?
    步1 思考:好像只是没跑成,原样再试一次
         调用 calculator({"expression": "sqrt(2)"})
         观察:执行出错: 表达式里有不允许的运算: Call(func=Name(id='sqrt'), args=[Constan
    ……步 2 到步 6 的「思考 / 调用 / 观察」与步 1 完全相同……
    达到最大步数 6,循环被强制终止(p4「No stopping rule」)
    结果:max_steps(用了 6 步)

【5】pass^k vs. pass@k(对应 p64;n=20 次试验,种子 42)
  任务          c/n   pass^1  pass^2  pass^3  pass^5   | pass@1 pass@2 pass@3 pass@5
  易 p=0.9      20/20    1.00   1.00   1.00   1.00 |   1.00  1.00  1.00  1.00
  中 p=0.5       6/20    0.30   0.08   0.02   0.00 |   0.30  0.52  0.68  0.87
  难 p=0.2       5/20    0.25   0.05   0.01   0.00 |   0.25  0.45  0.60  0.81
  -----------------------------------------------------------------------------------
  平均(E_task)        0.52   0.38   0.34   0.33 |   0.52  0.66  0.76  0.89
  结论:k 越大,pass^k(要求 k 次全对)一路下降,pass@k(对一次就行)一路上升;
        同一个『平均不到一半成功率』的智能体,pass@3 好看,pass^3 却已经很难看。
```

(以上为完整运行输出,仅【4】(b) 的步 2–6 六行重复内容折叠为一行省略号;把脚本跑一遍即可逐行核对。)

两个数字值得盯一眼:第【4】(a) 个任务里,「模型」第一次调用就忘了必填字段,靠观察里的报错在第 2 步自愈——这就是讲义把「参数错误」列为失败模式、把报错回填列为恢复手段的含义(p67);第【5】部分里,「中 p=0.5」这个任务 20 次试验只成功了 6 次,单看 pass@3 = 0.68 像个能用的智能体,$\text{pass}^{3}$ = 0.02 才暴露了它几乎不可能连对三次。

## 可以动手改的地方

1. **把 `MAX_STEPS` 改成 3**:正常任务(a)也会在拿到天气后被截断——观察「步数预算」和「任务完成」怎么打架;这就是为什么真实框架里最大步数要配一个「还差多少步就先总结」的策略。
2. **给纠错规则再加一条**:在 `ScriptedModel.next()` 里,遇到观察含 `unknown tool` 时改调注册表里的 `add` 或承认答不了(讲义 p60 相关性检测的正确行为);现在的剧本只会拿到报错。
3. **玩坏 schema**:把 `get_weather` 的 `units` 枚举里加一个 `"kelvin"`,看【1】的校验输出怎么变;再往 (a) 的第一次调用里塞 `"units": "fahrenheit"`,观察纠错规则只补 `location`、不修 enum——报错信息有多精确,模型自愈就有多容易。
4. **改 pass_trials 的参数**:`n_trials=100` 或换 `seed`,看 $\text{pass}^{k}$ / pass@k 曲线怎么随随机涨落移动;再对 $p=0.5$ 手算一下 $k=3$ 的理论值,和「中 p=0.5」这一行的实测对比。

本实验由本站整理,代码以 MIT 许可开源;内容依据斯坦福 CS 329Z 第四讲讲义,讲义版权归原作者所有。
