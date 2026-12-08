#!/usr/bin/env python3
"""第四讲(工具使用与函数调用)配套小实验:零依赖实现一个「工具调用循环」的骨架。

对应官方讲义 lecture04.pdf 的几块内容:
  - 工具即 JSON Schema、模型输出 tool_call、结果回填   —— 讲义「Function Calling: Tools as JSON Schemas」(p50)
  - MCP 的 tools/list(发现)与 tools/call(执行,content 数组)—— 讲义 p53–54
  - 失败模式:编造参数、选错工具、幻觉工具、失败后重试不换路 —— 讲义「Failure Modes in Tool Use」(p67)
  - BFCL 的相关性检测(只给 add 却问乘法,不该硬调)    —— 讲义 p60
  - 带最大步数的 ReAct 式循环(无停止规则的危害)        —— 讲义 p63、p4「No stopping rule」
  - pass^k / pass@k:可靠性与「蒙对一次」的差距          —— 讲义 p64

重要说明:本脚本里的「模型」不是真的 LLM,而是手写的规则/查表(脚本内叫 ScriptedModel),
用它来模拟「模型会怎么决定下一步」;工具执行、校验、分发、循环骨架则是真实可复用的代码。

运行:  python3 tool_call_mini.py
只用 Python 标准库,不联网、不需要 API Key,随机种子固定,输出可复现。
"""
import ast
import json
import math
import operator
import random
import re

MAX_STEPS = 6   # 循环的最大步数:没有停止规则的智能体会在这里被强制停下

# ───────────────────────── 工具注册表:每个工具 = schema + 实现 ─────────────────────────
def fn_get_weather(location, units="imperial"):
    """天气查表(模拟远端天气服务器,对应讲义 p49 的 Stanford 例子)"""
    table = {"Stanford": {"temp_f": 74, "conditions": "sunny"},
             "北京": {"temp_f": 50, "conditions": "cloudy"}}
    if location not in table:
        return {"error": f"未知城市 {location!r}"}
    out = dict(table[location])
    if units == "metric":
        out["temp_c"] = round((out["temp_f"] - 32) * 5 / 9, 1)
    return out

def fn_calculator(expression):
    """计算器:只允许加减乘除和括号(用 ast 白名单解析,杜绝任意代码执行)"""
    ops = {ast.Add: operator.add, ast.Sub: operator.sub,
           ast.Mult: operator.mul, ast.Div: operator.truediv}
    def ev(n):
        if isinstance(n, ast.Constant) and isinstance(n.value, (int, float)):
            return n.value
        if isinstance(n, ast.BinOp) and type(n.op) in ops:
            return ops[type(n.op)](ev(n.left), ev(n.right))
        if isinstance(n, ast.UnaryOp) and isinstance(n.op, ast.USub):
            return -ev(n.operand)
        raise ValueError(f"不支持的表达式 {n.value!r}" if isinstance(n, ast.Constant)
                         else f"表达式里有不允许的运算: {ast.dump(n)[:40]}")
    return round(ev(ast.parse(expression, mode="eval").body), 4)

def fn_add(a, b):
    return a + b

TOOLS = {
    "get_weather": {
        "description": "Current weather for a location",
        "schema": {"type": "object",
                   "properties": {"location": {"type": "string"},
                                  "units": {"type": "string", "enum": ["metric", "imperial"]}},
                   "required": ["location"]},
        "fn": fn_get_weather,
    },
    "calculator": {
        "description": "四则运算计算器",
        "schema": {"type": "object",
                   "properties": {"expression": {"type": "string"}},
                   "required": ["expression"]},
        "fn": fn_calculator,
    },
    "add": {
        "description": "两数相加(BFCL 例子里仅有的工具之一)",
        "schema": {"type": "object",
                   "properties": {"a": {"type": "number"}, "b": {"type": "number"}},
                   "required": ["a", "b"]},
        "fn": fn_add,
    },
}

# ─────────────────────────【1】迷你 JSON Schema 校验器 ─────────────────────────
def validate(instance, schema, path="$"):
    """支持 type / properties / required / enum 的最小校验器,返回错误列表"""
    errors = []
    types = {"object": dict, "string": str, "array": list,
             "number": (int, float), "integer": int, "boolean": bool}
    t = schema.get("type")
    if t and not isinstance(instance, types[t]) or (
            t in ("number", "integer") and isinstance(instance, bool)):
        errors.append(f"{path}: 期望类型 {t},实际是 {type(instance).__name__}({instance!r})")
        return errors
    if "enum" in schema and instance not in schema["enum"]:
        errors.append(f"{path}: {instance!r} 不在允许的取值 {schema['enum']} 里")
    if t == "object":
        for r in schema.get("required", []):
            if r not in instance:
                errors.append(f"{path}: 缺少必填字段 {r!r}")
        for k, v in instance.items():
            if k in schema.get("properties", {}):
                errors += validate(v, schema["properties"][k], f"{path}.{k}")
    return errors


# ─────────────────────────【2】解析模型输出:容错 ─────────────────────────
def parse_call(raw):
    """模型可能吐出脏输出:代码围栏、前后废话。抽出第一个 {...} 再解析"""
    m = re.search(r"\{.*\}", raw, re.S)
    if not m:
        raise ValueError("输出里没有 JSON 对象")
    try:
        return json.loads(m.group(0))
    except json.JSONDecodeError as e:
        raise ValueError(f"JSON 解析失败: {e}") from e


# ─────────────────────────【3】tools/list 与 tools/call(MCP 风格)─────────────────────────
def tools_list():
    """对应讲义 p53:服务器返回每个工具的名字、描述与 JSON inputSchema"""
    return [{"name": n, "description": t["description"], "inputSchema": t["schema"]}
            for n, t in TOOLS.items()]

def tools_call(name, arguments):
    """对应讲义 p54:name 挑工具,arguments 过 schema,result 包成 content 数组"""
    if name not in TOOLS:                                   # 幻觉工具(p67)
        return {"error": f"unknown tool {name!r}(工具列表里没有它)"}
    errs = validate(arguments, TOOLS[name]["schema"])       # 外壳验证(p50)
    if errs:
        return {"error": "参数校验失败: " + "; ".join(errs)}
    try:
        result = TOOLS[name]["fn"](**arguments)             # 分发执行
    except Exception as e:
        return {"error": f"执行出错: {e}"}
    return {"content": [{"type": "text", "text": json.dumps(result, ensure_ascii=False)}]}


# ─────────────────────────【4】ReAct 式循环:模型那一步用规则/查表模拟 ─────────────────────────
class ScriptedModel:
    """「模型」是查表的:按剧本给出下一步;唯一的『智能』是一条纠错规则——
    收到『缺少必填字段 X』就带上 X 重发(模拟真模型读到报错后的自我修正)。"""
    def __init__(self, plan, slots):
        self.plan, self.slots, self.i = plan, slots, 0

    def next(self, transcript):
        last = transcript[-1] if transcript else ""
        m = re.search(r"缺少必填字段 '(\w+)'", last)
        if m and self.i >= 1:                               # 纠错规则:补上缺失字段重试
            _, name, args = self.plan[self.i - 1]
            args = dict(args)
            args[m.group(1)] = self.slots.get(m.group(1), "?")
            return "call", name, args, f"报错说缺 {m.group(1)},我补上再试"
        if self.i >= len(self.plan):
            return "stop", None, None, "没有下一步了"
        thought, name, args = self.plan[self.i]
        self.i += 1
        return ("call", name, args, thought) if name else ("answer", None, None, thought)

def run_agent(model, goal, max_steps=MAX_STEPS, verbose=True):
    """ReAct 式循环:思考 → 调用 → 观察 → …… 直到给出最终答案或步数耗尽"""
    transcript = [f"USER: {goal}"]
    if verbose:
        print(f"    目标:{goal}")
    for step in range(1, max_steps + 1):
        kind, name, args, thought = model.next(transcript)
        if kind == "answer":
            if verbose:
                print(f"    步{step} [最终回答] {thought}")
            return "success", step
        if kind == "stop":
            break
        if verbose:
            print(f"    步{step} 思考:{thought}")
            print(f"         调用 {name}({json.dumps(args, ensure_ascii=False)})")
        result = tools_call(name, args)
        text = result.get("content", [{}])[0].get("text") or result.get("error", "")
        transcript.append(text)
        if verbose:
            print(f"         观察:{text}")
    print(f"    达到最大步数 {max_steps},循环被强制终止(p4「No stopping rule」)")
    return "max_steps", max_steps


# ─────────────────────────【5】pass^k 与 pass@k ─────────────────────────
def pass_trials(n_trials=20, seed=42):
    """对应讲义 p64:每任务跑 n 次,成功 c 次,
    pass^k = C(c,k)/C(n,k)(抽 k 次全对),pass@k = 1 − C(n−c,k)/C(n,k)(k 次里对一次就行)"""
    rng = random.Random(seed)
    tasks = [("易 p=0.9", 0.9), ("中 p=0.5", 0.5), ("难 p=0.2", 0.2)]
    ks = (1, 2, 3, 5)
    rows = {}
    for label, p in tasks:
        c = sum(rng.random() < p for _ in range(n_trials))
        rows[label] = (c, [math.comb(c, k) / math.comb(n_trials, k) for k in ks],
                          [1 - math.comb(n_trials - c, k) / math.comb(n_trials, k) for k in ks])
    return tasks, ks, rows


# ───────────────────────── 主程序 ─────────────────────────
def main():
    print("【1】迷你 JSON Schema 校验器(对应 p50 的 get_weather schema)")
    schema = TOOLS["get_weather"]["schema"]
    cases = [
        ("合法调用", {"location": "Stanford", "units": "metric"}),
        ("缺必填字段", {"units": "metric"}),
        ("类型不对", {"location": 123}),
        ("enum 取值非法", {"location": "Stanford", "units": "fahrenheit"}),
    ]
    for label, args in cases:
        errs = validate(args, schema)
        print(f"  {label:<10}{json.dumps(args, ensure_ascii=False):<45} -> {'通过' if not errs else errs[0]}")

    print("\n【2】解析模型的脏输出 + 相关性检测(对应 p60、p67)")
    dirty = '好的,我来查天气。\n```json\n{"name": "get_weather", "arguments": {"location": "Stanford"}}\n```'
    call = parse_call(dirty)
    print(f"  从围栏+废话里解析出: {call}")
    mult_q = {"name": "mult", "arguments": {"a": 2, "b": 3}}      # 用户问 2*3,但只有 add
    print(f"  只提供 add 却请求 mult -> {tools_call(mult_q['name'], mult_q['arguments'])['error']}")
    ghost = {"name": "book_flight", "arguments": {"from": "SFO", "to": "PEK"}}
    print(f"  幻觉工具 book_flight        -> {tools_call(ghost['name'], ghost['arguments'])['error']}")

    print("\n【3】tools/list 与 tools/call(对应 p53–54)")
    listing = tools_list()
    print(f"  tools/list -> {[t['name'] for t in listing]}")
    res = tools_call("calculator", {"expression": "(68-32)*5/9"})
    print(f"  tools/call calculator((68-32)*5/9) -> content = {res['content'][0]['text']}")

    print(f"\n【4】ReAct 式循环(最大 {MAX_STEPS} 步;模型由规则/查表模拟,非真 LLM)")
    print("  (a) 正常任务:查 Stanford 天气,把华氏温度换算成摄氏度")
    plan_a = [
        ("先查天气", "get_weather", {"units": "imperial"}),          # 故意漏 location
        ("74°F 不是摄氏度,换算一下", "calculator", {"expression": "(74-32)*5/9"}),
        ("信息齐了:74°F(晴)约等于 23.3°C", None, None),
    ]
    slots = {"location": "Stanford"}
    status, steps = run_agent(ScriptedModel(plan_a, slots), "Stanford 现在多少摄氏度?")
    print(f"    结果:{status}(用了 {steps} 步)")

    print("\n  (b) 病态任务:模型反复重试同一个失败调用,不知道换路")
    plan_b = [("好像只是没跑成,原样再试一次", "calculator", {"expression": "sqrt(2)"})] * 10
    status, steps = run_agent(ScriptedModel(plan_b, {}), "sqrt(2) 是多少?")
    print(f"    结果:{status}(用了 {steps} 步)")

    print("\n【5】pass^k vs. pass@k(对应 p64;n=20 次试验,种子 42)")
    tasks, ks, rows = pass_trials()
    header = "  任务          c/n   " + "".join(f"pass^{k:<2} " for k in ks) + " | " + "".join(f"pass@{k:<2}" for k in ks)
    print(header)
    for label, _ in tasks:
        c, pk, pat = rows[label]
        left = "".join(f"{v:6.2f} " for v in pk)
        right = "".join(f"{v:6.2f}" for v in pat)
        print(f"  {label:<12}{c:>3}/20  {left}| {right}")
    avg_pk = [sum(rows[l][1][i] for l, _ in tasks) / len(tasks) for i in range(len(ks))]
    avg_pat = [sum(rows[l][2][i] for l, _ in tasks) / len(tasks) for i in range(len(ks))]
    print("  " + "-" * len(header))
    print("  平均(E_task)      " + "".join(f"{v:6.2f} " for v in avg_pk) + "| " + "".join(f"{v:6.2f}" for v in avg_pat))
    print("  结论:k 越大,pass^k(要求 k 次全对)一路下降,pass@k(对一次就行)一路上升;")
    print("        同一个『平均不到一半成功率』的智能体,pass@3 好看,pass^3 却已经很难看。")

if __name__ == "__main__":
    main()
