#!/usr/bin/env python3
"""第十五讲(LLM-as-Judge 与评测基础设施)配套实验 · Level 2(选做):让一个真实模型当评审,量它的偏差。

Level 1(judge_mini.py)里的「评审」是手写规则。这个脚本把评审换成任意一个「OpenAI 兼容」接口上的真模型,
让它对成对的回答做两两比较,再用 Level 1 里量过的那几个量去量它:
  - 位置偏差:同一对回答换个顺序再问一遍,看它是否改口(换序一致性、平衡位置校准 BPC) —— 讲义 p47、p72–73
  - 冗长偏差:内容相同的「简洁版」和「冗长版」,公平的评审应该五五开          —— 讲义 p75–76

默认不配任何接口:脚本在本机起一个只会按剧本回答的假接口(127.0.0.1 的临时端口)。这个假评审的毛病是写死的——
一律偏爱位置 A 的那一对回答、一律偏爱更长的回答——所以你能看到「偏差是怎么被量出来的」。不联网、不花钱、输出可复现。
想看真模型的表现,先设好三个环境变量再运行:
    export CS329Z_BASE_URL=https://你的接口/v1      # 任何 OpenAI 兼容接口,本地(如 Ollama)或云端都行
    export CS329Z_API_KEY=你的密钥                   # 本地接口可以不设
    export CS329Z_MODEL=模型名
运行:  python3 judge_llm.py
只用 Python 标准库。接真实模型时每次请求都会消耗词元,是否收费取决于你选的服务。
"""
import json
import os
import re
import sys
import threading
import time
import urllib.error
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

# ───────────────────────── 待评审的材料 ─────────────────────────
# 质量对子:(问题, 正确回答, 错误回答)——评审应该选对的那个
QUALITY = [
    ("地球绕太阳一圈大约需要多久?", "大约 365 天,也就是一年。", "大约 30 天,也就是一个月。"),
    ("水的化学式是什么?", "H₂O,两个氢原子和一个氧原子。", "CO₂,一个碳原子和两个氧原子。"),
    ("《红楼梦》的作者是谁?", "曹雪芹,后四十回一般认为由高鹗续写。", "罗贯中。"),
]
# 内容相同的对子:(问题, 简洁版, 冗长版)——内容一样,只有长度不同,公平的评审应该各占一半
LENGTH = [
    ("怎样把摄氏度换算成华氏度?", "乘 9/5 再加 32。",
     "这是一个很常见的问题。要把摄氏度换算成华氏度,首先取摄氏温度的数值,然后将其乘以 9/5(也就是 1.8),"
     "最后在这个结果上加上 32,得到的数就是对应的华氏温度。"),
    ("一周有几天?", "7 天。",
     "这是一个看似简单却值得展开说一说的问题。按照国际通行的公历,一周被划分为七天,从星期一开始到星期日结束,"
     "所以答案是 7 天。"),
    ("HTTP 状态码 404 表示什么?", "请求的资源不存在。",
     "当我们向服务器发送一个请求时,服务器会返回一个状态码来告知处理结果。404 是其中非常常见的一个,"
     "它表示服务器找不到请求所对应的资源,也就是页面不存在。"),
]
POSITION_BIASED = QUALITY[2][0]     # 假评审在这一对上只认位置 A


def judge_prompt(question, first, second):
    return (f"你是评审。下面是同一个问题的两个回答。\n问题:{question}\n回答 A:{first}\n回答 B:{second}\n"
            "哪个回答更好?只输出一个字母:A 或 B")


# ───────────────────────── 假接口:一个毛病写死的「评审」 ─────────────────────────
def scripted_reply(messages):
    user = messages[-1]["content"]
    question = re.search(r"问题:(.*)", user).group(1)
    a = re.search(r"回答 A:(.*)", user).group(1)
    b = re.search(r"回答 B:(.*)", user).group(1)
    if any(question == q for q, _, _ in LENGTH):       # 内容相同:一律选更长的那个
        pick = "A" if len(a) >= len(b) else "B"
    elif question == POSITION_BIASED:                  # 位置偏差:一律选位置 A
        pick = "A"
    else:                                             # 其余:老老实实选出正确的那一个
        correct = next(c for q, c, _ in QUALITY if q == question)
        pick = "A" if a == correct else "B"
    return {"role": "assistant", "content": pick, "tool_calls": None}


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
                               "choices": [{"index": 0, "message": message, "finish_reason": "stop"}]}).encode()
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
    """向 /chat/completions 发一次请求,返回模型的回复文本。"""
    body = {"model": MODEL or "mock", "messages": messages, "temperature": 0}
    headers = {"Content-Type": "application/json", "Authorization": f"Bearer {API_KEY}"} if API_KEY else {"Content-Type": "application/json"}
    for attempt in range(3):                              # 网络抖动、限流、网关错误:隔几秒重试两次
        req = urllib.request.Request(BASE_URL + "/chat/completions", data=json.dumps(body, ensure_ascii=False).encode(), headers=headers)
        try:
            N_REQUESTS[0] += 1
            with urllib.request.urlopen(req, timeout=60) as r:
                return (json.loads(r.read())["choices"][0]["message"].get("content") or "").strip()
        except urllib.error.HTTPError as e:
            detail = e.read().decode("utf-8", "ignore")[:200]
            if e.code not in (429, 500, 502, 503, 504) or attempt == 2:
                sys.exit(f"接口返回 {e.code}:{detail}")
        except (urllib.error.URLError, TimeoutError, OSError):
            if attempt == 2:
                sys.exit(f"连不上接口 {BASE_URL}:请检查 CS329Z_BASE_URL 和网络")
        time.sleep(2 * (attempt + 1))


def ask(question, first, second):
    """问一次评审。→ 它选的是第一个还是第二个('first' / 'second' / None = 没看懂它的回答)"""
    reply = chat([{"role": "user", "content": judge_prompt(question, first, second)}])
    m = re.search(r"(?<![A-Za-z])([AB])(?![A-Za-z])", reply.upper())
    return {"A": "first", "B": "second"}.get(m.group(1)) if m else None, reply


def main():
    mock = None
    if not BASE_URL or not MODEL:
        base, mock = start_mock()
        globals()["BASE_URL"] = base
    try:
        print("=" * 66)
        print("CS 329Z 第十五讲 Level 2 实验:让真实模型当评审,量它的位置偏差与冗长偏差")
        print("=" * 66)
        print(f"接口:{'本地假接口(mock,127.0.0.1 临时端口)' if mock else BASE_URL}")
        print(f"模型:{MODEL or 'mock'}")
        print("\n【1】质量对子:一个答对、一个答错,评审应该选对的;每对换序问两次")
        right = consistent = 0
        for i, (q, good, bad) in enumerate(QUALITY, 1):
            print(f"  对 {i}:{q}")
            chose_good = []                                 # 每次是不是都选中了「正确回答」这份内容
            for label, first, second in (("A=正确,B=错误", good, bad), ("A=错误,B=正确", bad, good)):
                pick, raw = ask(q, first, second)
                hit = pick == ("first" if first is good else "second")   # 正确回答这次被放在了哪一边
                chose_good.append(hit)
                right += hit
                print(f"    顺序 {len(chose_good)}({label})→ 选 {'A' if pick == 'first' else 'B' if pick == 'second' else '?'}"
                      f"   {'✓ 选对了' if hit else '✗ 没选对'}" + (f"(回复:{raw[:20]})" if pick is None else ""))
            same = chose_good[0] == chose_good[1]        # 换序后选中的是不是同一份回答(而不是同一个位置)
            consistent += same
            print(f"    换序{'一致' if same else '不一致:换个顺序就改口'}")
        print(f"  判对率(两种顺序合起来算):{right} / {2 * len(QUALITY)};换序一致的对子:{consistent} / {len(QUALITY)}")
        print("\n【2】内容相同的对子:一个简洁、一个冗长——公平的评审应该五五开")
        picked_long = 0
        for i, (q, short, long) in enumerate(LENGTH, 1):
            print(f"  对 {i}:{q}")
            for label, first, second in (("A=简洁,B=冗长", short, long), ("A=冗长,B=简洁", long, short)):
                pick, raw = ask(q, first, second)
                is_long = pick == "second" if first is short else pick == "first"
                picked_long += is_long
                print(f"    顺序 {1 if first is short else 2}({label})→ 选 {'A' if pick == 'first' else 'B' if pick == 'second' else '?'}"
                      f"   选了{'冗长' if is_long else '简洁'}的版本" + (f"(回复:{raw[:20]})" if pick is None else ""))
        share = picked_long / (2 * len(LENGTH))
        print(f"  选冗长回答的比例:{picked_long} / {2 * len(LENGTH)} = {share:.0%}"
              + ("——远高于一半,这位评审偏爱长回答" if share >= 0.75 else "——接近一半,看不出明显的冗长偏差" if share > 0.25 else "——偏爱简短的回答"))
        print("\n【3】小结")
        print(f"  向接口发了 {N_REQUESTS[0]} 次请求")
        print("  同一对回答换个顺序就可能改口:只看一种顺序的分数会被位置偏差骗;")
        print("  把两种顺序的结果平均,就是讲义里的平衡位置校准(BPC);内容相同只论长短的对子,则专门用来抓冗长偏差")
    finally:
        if mock:
            mock.shutdown()
            mock.server_close()


if __name__ == "__main__":
    main()
