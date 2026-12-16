#!/usr/bin/env python3
"""第六讲(智能体设计模式与脚手架)配套实验 · Level 2(选做):让一个真实模型跑 ReAct 循环,失败后用 Reflexion 重试。

Level 1(agent_scaffold_mini.py)里 ReAct 的「思考」是照讲义例子写死的。这个脚本把模型换成任意一个
「OpenAI 兼容」接口上的真模型:每一步都由模型自己决定「想什么、搜什么」,直到给出回答;没答对的题,
让它先写一句反思,再带着反思重试——这正是 Reflexion 的回路。
  - ReAct:思考(Thought)→ 行动(Action)→ 观察(Observation)交替        —— 讲义 p33–36
  - Reflexion:评估未通过 → 自我反思写进记忆 → 下一轮尝试              —— 讲义 p38–40
  - 「No stopping rule」:循环必须设步数上限                             —— 讲义 p4、p63

默认不配任何接口:脚本在本机起一个只会按剧本回答的假接口(127.0.0.1 的临时端口),把整条链路原样走一遍——
不联网、不花钱、输出可复现。想看真模型的表现,先设好三个环境变量再运行:
    export CS329Z_BASE_URL=https://你的接口/v1      # 任何 OpenAI 兼容接口,本地(如 Ollama)或云端都行
    export CS329Z_API_KEY=你的密钥                   # 本地接口可以不设
    export CS329Z_MODEL=模型名
运行:  python3 react_llm.py
只用 Python 标准库。接真实模型时每次请求都会消耗词元,是否收费取决于你选的服务。
"""
import json
import os
import sys
import threading
import time
import urllib.error
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

MAX_STEPS = 6    # 一轮里最多走几步(思考 + 搜索算一步)
MAX_TRIALS = 3   # Reflexion 最多试几轮

# ───────────────────────── 迷你知识库:8 个虚构的条目 ─────────────────────────
KB = {
    "青溪大桥": "青溪大桥横跨青溪,连接临江市的南北两区,1937 年建成,设计者是建筑师周岚。",
    "周岚": "周岚(1900—1976),建筑师,出生于南川市,代表作是青溪大桥。",
    "临江市": "临江市是北原省的省会,青溪从城中穿过;建筑师沈拓出生在这里。",
    "沈拓": "沈拓(1910—1985),建筑师,出生于临江市,代表作是听雨塔。",
    "听雨塔": "听雨塔建于 1952 年,位于南川市郊的云顶山,设计者是建筑师沈拓。",
    "北原省": "北原省的省会是临江市,境内最大的河流是青溪。",
    "云顶山": "云顶山位于南川市郊,海拔 1,200 米,山上有听雨塔。",
    "南川市": "南川市是北原省的第二大城市,以石材加工闻名。",
}


def fn_search(query):
    """搜索:条目名出现在查询里,或查询出现在条目名里,就算命中。"""
    hits = [{"title": k, "text": v} for k, v in KB.items() if k in query or query in k]
    return {"hits": hits[:2]} if hits else {"error": "没有找到相关条目"}


# 把「思考」并进工具的参数:模型每次搜索都必须先写出自己在想什么,轨迹里才看得到 Thought → Action
TOOLS = [{"name": "think_and_search", "description": "先写下你此刻的思考,再用一个简短的查询词搜索知识库",
          "parameters": {"type": "object",
                         "properties": {"thought": {"type": "string", "description": "一句话:我为什么接下来要搜这个"},
                                        "query": {"type": "string", "description": "搜索词,如人名、地名、建筑名"}},
                         "required": ["thought", "query"]}}]
IMPL = {"think_and_search": fn_search}


def show(result):
    """把搜索结果写成一行给人看:「条目名:正文」"""
    return ";".join(f"{h['title']}:{h['text']}" for h in result.get("hits", [])) or result.get("error", "")


def call_tool(name, raw_args):
    """校验 + 执行。→ (回填给模型的结果, 给人看的思考与行动)"""
    try:
        args = json.loads(raw_args) if isinstance(raw_args, str) else dict(raw_args)
    except (ValueError, TypeError):
        args = {}
    missing = [k for k in TOOLS[0]["parameters"]["required"] if not isinstance(args.get(k), str)]
    if name != "think_and_search" or missing:
        return {"error": f"参数不合规:{'、'.join(missing) or '没有这个工具'}"}, None
    return IMPL[name](args["query"]), (args["thought"], args["query"])


# ───────────────────────── 假接口:只会按剧本回答的「模型」 ─────────────────────────
Q1 = "设计青溪大桥的建筑师出生在哪个城市?"
Q2 = "青溪大桥位于哪个省?"
Q3 = "出生于临江市的建筑师设计过哪座塔?"
REFLECTION = "我不该直接搜「建筑师」这种泛词;应该从城市名临江市入手,查出生在临江市的人。"
PLANS = {                                      # 每一步:(思考, 搜索词);走完就给出最后的回答
    (Q1, False): ([("先查青溪大桥,找到设计者", "青溪大桥"), ("设计者是周岚,再查她的出生地", "周岚")],
                   "设计青溪大桥的建筑师周岚出生在南川市。"),
    (Q2, False): ([("先查青溪大桥在哪个城市", "青溪大桥"), ("青溪大桥在临江市,再查临江市属于哪个省", "临江市")],
                   "青溪大桥在临江市,临江市是北原省的省会,所以它在北原省。"),
    (Q3, False): ([("直接搜「建筑师」", "建筑师")], "没有找到出生于临江市的建筑师。"),      # 第一轮故意走错路
    (Q3, True): ([("从城市名临江市入手,查出生在这里的人", "临江市"), ("查到建筑师沈拓,再查他的代表作", "沈拓")],
                  "出生于临江市的建筑师沈拓设计过听雨塔。"),
}


def scripted_reply(messages):
    users = [m["content"] or "" for m in messages if m["role"] == "user"]
    if "请用一句话反思" in users[-1]:                    # 评估失败后,让它反思
        return {"role": "assistant", "content": REFLECTION, "tool_calls": None}
    retry = any("记住这条教训" in (m.get("content") or "") for m in messages)
    steps, final = PLANS[(users[0], retry)]
    obs = [m for m in messages if m["role"] == "tool"]
    if len(obs) >= len(steps):
        return {"role": "assistant", "content": final, "tool_calls": None}
    return {"role": "assistant", "content": None, "tool_calls": [
        {"id": f"call_{len(obs) + 1}", "type": "function",
         "function": {"name": "think_and_search", "arguments": json.dumps(dict(zip(("thought", "query"), steps[len(obs)])), ensure_ascii=False)}}]}


def start_mock():
    """在本机临时端口起一个 OpenAI 兼容的假接口。→ (base_url, 服务器)"""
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


SYSTEM = ("你在一个小知识库里做多跳问答。每一步先用一句话写下你的思考,同时给出搜索词;根据观察继续思考,"
          "直到能回答问题。想清楚了就直接写出最终回答,不再调用工具。")


def attempt(question, reflection, indent):
    """一轮 ReAct 循环(带着反思就是 Reflexion 的下一轮)。→ (回答, 这一轮的对话记录)"""
    system = SYSTEM + (f"\n\n上一轮你没答对这道题。你的反思:{reflection}\n记住这条教训,重新作答。" if reflection else "")
    messages = [{"role": "system", "content": system}, {"role": "user", "content": question}]
    for step in range(1, MAX_STEPS + 1):
        msg = chat(messages)
        tool_calls = msg.get("tool_calls") or []
        if not tool_calls:                               # 不再调工具 = 给出最终回答
            answer = (msg.get("content") or "").strip()
            print(f"{indent}步 {step} → 回答:{answer[:70]}")
            return answer, messages
        messages.append({"role": "assistant", "content": msg.get("content") or "", "tool_calls": tool_calls})
        for c in tool_calls:
            result, act = call_tool(c["function"]["name"], c["function"].get("arguments") or "{}")
            if act:
                shown = show(result)
                print(f"{indent}步 {step} 思考:{act[0]}")
                print(f"{indent}      行动:search({json.dumps(act[1], ensure_ascii=False)})")
                print(f"{indent}      观察:{shown[:40]}{'…' if len(shown) > 40 else ''}")
            else:
                print(f"{indent}步 {step} → 调用不合规:{json.dumps(result, ensure_ascii=False)}")
            messages.append({"role": "tool", "tool_call_id": c.get("id", ""), "content": json.dumps(result, ensure_ascii=False)})
    print(f"{indent}达到最大步数 {MAX_STEPS},这一轮被强制终止")
    return "", messages


def solve(question, expect):
    """一道题:先答一轮;没答对就让它反思,再带着反思重试(Reflexion)。→ 用了几轮才答对(没答对返回 MAX_TRIALS)"""
    reflection = None
    for trial in range(1, MAX_TRIALS + 1):
        print(f"    第 {trial} 轮" + ("(带着上一轮的反思)" if trial > 1 else ""))
        answer, messages = attempt(question, reflection, "      ")
        if expect in answer:
            print(f"      判定:答对(回答里出现 {expect})")
            return trial
        print("      判定:没答对")
        if trial == MAX_TRIALS:
            return trial
        messages.append({"role": "user", "content": "你刚才没能答对这道题。请用一句话反思:哪一步走错了?下次应该先查什么?"})
        reflection = (chat(messages).get("content") or "").strip()
        print(f"      反思:{reflection[:70]}")
    return MAX_TRIALS


TASKS = [(Q1, "南川市"), (Q2, "北原省"), (Q3, "听雨塔")]


def main():
    mock = None
    if not BASE_URL or not MODEL:
        base, mock = start_mock()
        globals()["BASE_URL"] = base
    try:
        print("=" * 68)
        print("CS 329Z 第六讲 Level 2 实验:让真实模型跑 ReAct 循环,失败后用 Reflexion 重试")
        print("=" * 68)
        print(f"接口:{'本地假接口(mock,127.0.0.1 临时端口)' if mock else BASE_URL}")
        print(f"模型:{MODEL or 'mock'}")
        print("\n【1】工具只有一个:think_and_search(thought, query)——把「思考」并进工具参数,")
        print("   模型每次动手前都得先写下自己在想什么,轨迹里才看得到 Thought → Action → Observation")
        print(f"\n【2】三道要跨两个条目的问题(每轮最多 {MAX_STEPS} 步,每题最多试 {MAX_TRIALS} 轮)")
        first_round = later = 0
        for i, (q, expect) in enumerate(TASKS, 1):
            print(f"  第 {i} 题:{q}(期望回答里出现 {expect})")
            trials = solve(q, expect)                    # 1 = 第一轮就答对;更大的数 = 重试后才答对
            if trials == 1:
                first_round += 1
            elif trials < MAX_TRIALS:
                later += 1
        print("\n【3】小结")
        print(f"  第 1 轮就答对 {first_round} 题;带着反思重试后又答对 {later} 题")
        print("  失败要经过「反思」这道加工才兑现:重试时换的是查询思路,不是把同样的搜索再做一遍")
        print(f"  向接口发了 {N_REQUESTS[0]} 次请求")
    finally:
        if mock:
            mock.shutdown()
            mock.server_close()


if __name__ == "__main__":
    main()
