#!/usr/bin/env python3
"""第四讲(工具使用与函数调用)配套实验 · Level 2(选做):让一个真实模型来调用工具。

Level 1(tool_call_mini.py)里的「模型」是手写的规则。这个脚本把模型换成任意一个「OpenAI 兼容」接口上的
真模型,其余部分——工具的 JSON Schema、参数校验、执行、结果回填、循环骨架——用的都是同一套代码。
  - 工具即 JSON Schema,模型输出 tool_call,结果回填          —— 讲义「Function Calling」(p50)
  - 模型给出的参数不一定合规:校验、把报错回填给模型让它改   —— 讲义「Failure Modes in Tool Use」(p67)

默认不配任何接口:脚本在本机起一个只会按剧本回答的假接口(127.0.0.1 的临时端口),把整条链路原样走一遍——
不联网、不花钱、输出可复现。想看真模型的表现,先设好三个环境变量再运行:
    export CS329Z_BASE_URL=https://你的接口/v1      # 任何 OpenAI 兼容接口,本地(如 Ollama)或云端都行
    export CS329Z_API_KEY=你的密钥                   # 本地接口可以不设
    export CS329Z_MODEL=模型名
运行:  python3 tool_call_llm.py
只用 Python 标准库。接真实模型时每次请求都会消耗词元,是否收费取决于你选的服务。
"""
import ast
import json
import operator
import os
import sys
import threading
import time
import urllib.error
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

MAX_STEPS = 6   # 一个任务里最多问模型几次:没有上限,失败的调用就可能无限循环(讲义 p4、p63 的「No stopping rule」)


# ───────────────────────── 工具:每个工具 = JSON Schema + 实现 ─────────────────────────
def fn_get_weather(location, units="imperial"):
    """天气查表(模拟远端天气服务器,数据同 Level 1)"""
    table = {"Stanford": {"temp_f": 74, "conditions": "sunny"},
             "北京": {"temp_f": 50, "conditions": "cloudy"}}
    if location not in table:
        return {"error": f"未知城市 {location!r}"}
    out = dict(table[location])
    if units == "metric":
        out["temp_c"] = round((out["temp_f"] - 32) * 5 / 9, 1)
    return out


def fn_calculator(expression):
    """计算器:只允许加减乘除和括号(ast 白名单,杜绝任意代码执行)"""
    ops = {ast.Add: operator.add, ast.Sub: operator.sub, ast.Mult: operator.mul, ast.Div: operator.truediv}

    def ev(n):
        if isinstance(n, ast.Constant) and isinstance(n.value, (int, float)):
            return n.value
        if isinstance(n, ast.BinOp) and type(n.op) in ops:
            return ops[type(n.op)](ev(n.left), ev(n.right))
        if isinstance(n, ast.UnaryOp) and isinstance(n.op, ast.USub):
            return -ev(n.operand)
        raise ValueError("表达式里有不允许的运算")
    return {"value": round(ev(ast.parse(expression, mode="eval").body), 4)}


TOOLS = [
    {"name": "get_weather", "description": "查询某个城市当前的天气",
     "parameters": {"type": "object",
                    "properties": {"location": {"type": "string", "description": "城市名,如 Stanford 或 北京"},
                                   "units": {"type": "string", "enum": ["imperial", "metric"], "description": "温度单位,默认 imperial"}},
                    "required": ["location"]}},
    {"name": "calculator", "description": "计算一个四则运算表达式",
     "parameters": {"type": "object", "properties": {"expression": {"type": "string", "description": "表达式,如 2 * (3 + 4)"}},
                    "required": ["expression"]}},
]
IMPL = {"get_weather": fn_get_weather, "calculator": fn_calculator}
TYPES = {"string": str, "number": (int, float), "integer": int}


def validate(spec, args):
    """迷你 JSON Schema 校验:必填、类型、枚举。返回错误信息列表(空列表 = 合规)。"""
    errors = []
    for key in spec["parameters"].get("required", []):
        if key not in args:
            errors.append(f"缺少必填参数 {key}")
    for key, val in args.items():
        rule = spec["parameters"].get("properties", {}).get(key)
        if rule is None:
            errors.append(f"多出了 schema 里没有的参数 {key}")
        elif "enum" in rule and val not in rule["enum"]:
            errors.append(f"参数 {key} 只能是 {rule['enum']} 之一,收到 {val!r}")
        elif "type" in rule and not isinstance(val, TYPES[rule["type"]]):
            errors.append(f"参数 {key} 应为 {rule['type']},收到 {type(val).__name__}")
    return errors


def call_tool(name, raw_args):
    """校验 + 执行。→ (回填给模型的结果, 是否合规, 给人看的调用记录)"""
    spec = next((t for t in TOOLS if t["name"] == name), None)
    try:
        args = json.loads(raw_args) if isinstance(raw_args, str) else dict(raw_args)
        if not isinstance(args, dict):
            raise ValueError
    except (ValueError, TypeError):
        return {"error": "arguments 不是合法的 JSON 对象"}, False, f"{name}(参数不是合法 JSON:{str(raw_args)[:30]!r})"
    if spec is None:
        return {"error": f"没有叫 {name} 的工具,可用工具:{', '.join(t['name'] for t in TOOLS)}"}, False, f"{name}(?!)"
    shown = f"{name}({json.dumps(args, ensure_ascii=False, sort_keys=True)})"
    errors = validate(spec, args)
    if errors:
        return {"error": ";".join(errors)}, False, f"{shown}   参数不合规:{errors[0]}"
    try:
        return IMPL[name](**args), True, shown
    except Exception as e:                                # 工具自己抛的错也原样回填,让模型知道没成功
        return {"error": f"{type(e).__name__}: {e}"}, True, f"{shown}   执行出错:{type(e).__name__}"


# ───────────────────────── 假接口:只会按剧本回答的「模型」 ─────────────────────────
def scripted_reply(messages):
    """根据对话走到哪一步决定下一句话。两个剧本故意安排了一次「漏了必填参数」。"""
    user = next(m["content"] for m in messages if m["role"] == "user")
    tool_msgs = [m for m in messages if m["role"] == "tool"]
    last = json.loads(tool_msgs[-1]["content"]) if tool_msgs else {}

    def call(name, args):
        return {"role": "assistant", "content": None, "tool_calls": [
            {"id": f"call_{len(tool_msgs) + 1}", "type": "function", "function": {"name": name, "arguments": json.dumps(args, ensure_ascii=False)}}]}

    def say(text):
        return {"role": "assistant", "content": text, "tool_calls": None}

    if "17" in user:                                      # 算术题:先算括号,再去除
        if not tool_msgs:
            return call("calculator", {"expression": "17 * 23 + 4"})
        if len(tool_msgs) == 1:
            return call("calculator", {"expression": "395 / 5"})
        return say("(17 × 23 + 4) ÷ 5 = 79。")
    if "北京" in user:                                    # 第一次故意漏掉必填的 location,靠报错改对
        if not tool_msgs:
            return call("get_weather", {"units": "metric"})
        if "error" in last:
            return call("get_weather", {"location": "北京", "units": "metric"})
        return say(f"北京现在 {last['temp_c']}°C,天气 {last['conditions']}。")
    if "摄氏度" in user:                                  # 斯坦福,要摄氏度
        if not tool_msgs:
            return call("get_weather", {"location": "Stanford", "units": "metric"})
        return say(f"斯坦福现在 {last['temp_c']}°C,天气 {last['conditions']}。")
    if not tool_msgs:                                     # 斯坦福,华氏度
        return call("get_weather", {"location": "Stanford"})
    return say(f"斯坦福现在 {last['temp_f']}°F,天气 {last['conditions']}。")


def start_mock():
    """在本机临时端口起一个 OpenAI 兼容的假接口。→ base_url"""
    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *a):
            pass

        def do_POST(self):
            body = json.loads(self.rfile.read(int(self.headers.get("Content-Length", 0))))
            try:
                message = scripted_reply(body.get("messages", []))
            except Exception as e:                        # 剧本没覆盖到的对话:照实报告,不悄悄吞掉
                message = {"role": "assistant", "content": f"[mock] 剧本没覆盖到这里:{e}", "tool_calls": None}
            data = json.dumps({"id": "mock", "object": "chat.completion", "model": "mock",
                               "choices": [{"index": 0, "message": message,
                                            "finish_reason": "tool_calls" if message.get("tool_calls") else "stop"}]}).encode()
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)

    server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)   # 端口 0 = 系统随便分一个,不会和别的程序撞
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return f"http://127.0.0.1:{server.server_address[1]}/v1", server


BASE_URL = os.environ.get("CS329Z_BASE_URL", "").rstrip("/")
API_KEY = os.environ.get("CS329Z_API_KEY", "")
MODEL = os.environ.get("CS329Z_MODEL", "")
N_REQUESTS = [0]


def chat(messages):
    """向 /chat/completions 发一次请求,返回模型的 message(可能是最终回答,也可能带 tool_calls)。"""
    body = {"model": MODEL or "mock", "messages": messages, "temperature": 0,
            "tools": [{"type": "function", "function": t} for t in TOOLS]}
    headers = {"Content-Type": "application/json", "Authorization": f"Bearer {API_KEY}"} if API_KEY else {"Content-Type": "application/json"}
    for attempt in range(3):                              # 网络抖动、限流、网关错误:隔几秒重试两次
        req = urllib.request.Request(BASE_URL + "/chat/completions", data=json.dumps(body, ensure_ascii=False).encode(), headers=headers)
        try:
            N_REQUESTS[0] += 1
            with urllib.request.urlopen(req, timeout=60) as r:
                return json.loads(r.read())["choices"][0]["message"]
        except urllib.error.HTTPError as e:
            detail = e.read().decode("utf-8", "ignore")[:200]
            if e.code not in (429, 500, 502, 503, 504) or attempt == 2:
                sys.exit(f"接口返回 {e.code}:{detail}")
        except (urllib.error.URLError, TimeoutError, OSError):
            if attempt == 2:
                sys.exit(f"连不上接口 {BASE_URL}:请检查 CS329Z_BASE_URL 和网络")
        time.sleep(2 * (attempt + 1))


SYSTEM = "你是一个会使用工具的助手。需要外部信息或计算时先调用工具,每次只调一个;拿到结果后用一句中文回答。"


def run_task(question):
    """一个完整的工具调用循环。→ (逐行记录, 最终回答或 None, 调用次数, 合规次数)"""
    messages = [{"role": "system", "content": SYSTEM}, {"role": "user", "content": question}]
    lines, calls, ok_calls = [], 0, 0
    for step in range(1, MAX_STEPS + 1):
        msg = chat(messages)
        tool_calls = msg.get("tool_calls") or []
        if not tool_calls:                               # 不再调工具 = 给出最终回答
            answer = (msg.get("content") or "").strip()
            lines.append(f"    步 {step} → 最终回答:{answer[:70]}")
            return lines, answer, calls, ok_calls
        messages.append({"role": "assistant", "content": msg.get("content") or "", "tool_calls": tool_calls})
        for c in tool_calls:
            result, ok, shown = call_tool(c["function"]["name"], c["function"].get("arguments") or "{}")
            calls += 1
            ok_calls += ok
            lines.append(f"    步 {step} → {shown}")
            lines.append(f"           观察:{json.dumps(result, ensure_ascii=False)}")
            messages.append({"role": "tool", "tool_call_id": c.get("id", ""), "content": json.dumps(result, ensure_ascii=False)})
    lines.append(f"    达到最大步数 {MAX_STEPS},循环被强制终止")
    return lines, None, calls, ok_calls


TASKS = [("斯坦福现在的天气怎么样?(用华氏度)", "74"),
         ("北京现在多少摄氏度?", "10"),
         ("(17 × 23 + 4) ÷ 5 等于多少?", "79"),
         ("斯坦福现在多少摄氏度?", "23.3")]


def main():
    mock = None
    if not BASE_URL or not MODEL:
        base, mock = start_mock()
        globals()["BASE_URL"] = base
    try:
        print("=" * 66)
        print("CS 329Z 第四讲 Level 2 实验:让模型真的来调用工具(OpenAI 兼容接口)")
        print("=" * 66)
        where = "本地假接口(mock,127.0.0.1 临时端口)" if mock else BASE_URL
        print(f"接口:{where}")
        print(f"模型:{MODEL or 'mock'}")
        print("\n【1】发给模型的工具清单(JSON Schema)")
        for t in TOOLS:
            print(f"  {t['name']}:必填 {t['parameters']['required']}")
        print(f"\n【2】逐个任务跑工具调用循环(每个任务最多 {MAX_STEPS} 步)")
        total_calls = total_ok = solved = 0
        for i, (q, expect) in enumerate(TASKS, 1):
            lines, answer, calls, ok = run_task(q)
            total_calls += calls
            total_ok += ok
            good = answer is not None and expect in answer
            solved += good
            print(f"  任务 {i}:{q}")
            print("\n".join(lines))
            print(f"    判定:{'答对' if good else '没答对'}(期望回答里出现 {expect})")
        print("\n【3】小结")
        print(f"  向接口发了 {N_REQUESTS[0]} 次请求;工具被调用 {total_calls} 次,其中参数合规 {total_ok} 次、被校验器拦下 {total_calls - total_ok} 次")
        print(f"  {len(TASKS)} 个任务答对 {solved} 个")
        if total_calls != total_ok:
            print("  被拦下的那次调用,模型下一步就按报错改对了:校验 + 把报错回填,是工具调用最便宜的自愈手段")
    finally:
        if mock:
            mock.shutdown()
            mock.server_close()


if __name__ == "__main__":
    main()
