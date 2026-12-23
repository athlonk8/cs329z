#!/usr/bin/env python3
"""抓课程录像的章节,生成 data/video_chapters.json(build.py 据此在讲次页面的录像下面排出可点击的时间轴)。

课程团队把章节写在每个 YouTube 视频的简介里(「Chapters:」下面的「0:00 标题」若干行)。这些信息不登录也能读到:
视频页面的内嵌数据(ytInitialData)里有完整简介。本脚本只读公开页面,不用任何账号或 Cookie。

  python3 sync_videos.py              抓取课表里有录像的讲次,列出与现有 video_chapters.json 的差异(不写文件)
  python3 sync_videos.py --write      确认后重新生成 data/video_chapters.json
  python3 sync_videos.py --local DIR  不联网,读取本地保存的录像页面(DIR/<视频 id>.html)
  python3 sync_videos.py --write --only <视频 id>,<视频 id>   只重抓这几个录像,其余沿用 data/video_chapters.json 里的记录

中文标题不在这里:手写在 data/video_chapters_zh.json(视频 id → 按顺序的中文标题),build.py 按位置配对;
对不上(条数不同)的录像先显示英文原标题。"""
import json
import re
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).parent
OUT = ROOT / "data" / "video_chapters.json"
SNAPSHOT = ROOT / "data" / "upstream.json"
UA = ("Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) "
      "Chrome/131.0.0.0 Safari/537.36")
CHAPTER = re.compile(r"(?m)^\s*(\d{1,2}:\d{2}(?::\d{2})?)[ \t]+(.+?)[ \t]*$")


def video_id(url):
    m = re.search(r"(?:youtu\.be/|youtube\.com/(?:watch\?v=|embed/|live/))([\w-]{11})", url or "")
    return m.group(1) if m else None


def fetch(vid, tries=4):
    """视频页面的 HTML。不登录时 YouTube 可能拒绝给出播放器(「确认你不是机器人」),但简介仍然在内嵌数据里。"""
    req = urllib.request.Request(f"https://www.youtube.com/watch?v={vid}&hl=en", headers={"User-Agent": UA, "Accept-Language": "en-US,en;q=0.9"})
    for attempt in range(tries):
        try:
            with urllib.request.urlopen(req, timeout=40) as r:
                return r.read().decode("utf-8", "ignore")
        except (urllib.error.URLError, TimeoutError, OSError) as e:
            if attempt == tries - 1:
                raise SystemExit(f"抓不到视频 {vid}(已试 {tries} 次):{e}")
            print(f"  抓 {vid} 失败({e}),{3 * (attempt + 1)} 秒后重试…", file=sys.stderr)
            time.sleep(3 * (attempt + 1))


def initial_data(page):
    m = re.search(r"var ytInitialData\s*=\s*(\{.*?\});\s*(?:var |</script>)", page, flags=re.S)
    return json.loads(m.group(1)) if m else {}


def find_key(obj, key):
    """深度优先找出所有以 key 为键的值"""
    if isinstance(obj, dict):
        for k, v in obj.items():
            if k == key:
                yield v
            yield from find_key(v, key)
    elif isinstance(obj, list):
        for v in obj:
            yield from find_key(v, key)


def parse(page):
    """视频页面 → 章节 [(秒, 英文标题)]。不登录时 YouTube 不给播放器(没有时长等信息),但简介是全的"""
    chapters = []
    data = initial_data(page)
    for desc in find_key(data, "attributedDescription"):
        text = desc.get("content") if isinstance(desc, dict) else None
        if not text or "chapter" not in text.lower():
            continue
        lines = text.splitlines()
        start = next((i for i, l in enumerate(lines) if re.match(r"\s*chapters?\s*:?\s*$", l, flags=re.I)), None)
        if start is None:                                  # 没写「Chapters:」这一行:从头找连续的时间戳行
            start = -1
        for l in lines[start + 1:]:
            m = CHAPTER.match(l)
            if not m:
                if chapters or start >= 0:                # 「Chapters:」下面遇到非章节行就结束
                    break
                continue
            parts = [int(x) for x in m.group(1).split(":")]
            chapters.append((parts[0] * 3600 + parts[1] * 60 + parts[2] if len(parts) == 3 else parts[0] * 60 + parts[1],
                             m.group(2).strip()))
        if chapters:
            break
    if not chapters:                                      # 简介里没有:退而取页面的章节标记(作者在 YouTube 后台设的)
        seen = set()
        for it in find_key(data, "macroMarkersListItemRenderer"):
            t = (it.get("timeDescription") or {}).get("simpleText") or ""
            title_ = (it.get("title") or {}).get("simpleText") or "".join(r.get("text", "") for r in (it.get("title") or {}).get("runs", []))
            if (t, title_) not in seen and title_:
                seen.add((t, title_))
                parts = [int(x) for x in t.split(":")]
                chapters.append((parts[0] * 3600 + parts[1] * 60 + parts[2] if len(parts) == 3 else parts[0] * 60 + parts[1], title_))
    return chapters


def main():
    write = "--write" in sys.argv
    local = Path(sys.argv[sys.argv.index("--local") + 1]) if "--local" in sys.argv else None
    only = set(sys.argv[sys.argv.index("--only") + 1].split(",")) if "--only" in sys.argv else None      # 只抓这几个视频 id
    lectures = [l for l in json.loads(SNAPSHOT.read_text(encoding="utf-8"))["lectures"]
                if l.get("video") and (not only or video_id(l["video"]) in only)]
    old = json.loads(OUT.read_text(encoding="utf-8")).get("videos", {}) if OUT.exists() else {}
    videos, changed = {}, 0
    for l in lectures:
        where = f"第 {l['no']} 讲" if l.get("no") else f"「{(l.get('title') or '')[:30]}」"     # 嘉宾讲座没有讲次号
        vid = video_id(l["video"])
        if not vid:
            print(f"  {where}:认不出录像地址里的视频 id({l['video']})")
            continue
        try:
            page = (local / f"{vid}.html").read_text(encoding="utf-8", errors="ignore") if local else fetch(vid)
            chapters = parse(page)
            for _ in range(2 if not local else 0):          # YouTube 偶尔返回不带完整简介的页面:没抓到章节就再抓两次
                if chapters:
                    break
                time.sleep(3)
                page = fetch(vid)
                chapters = parse(page)
        except SystemExit as e:                            # 这一个录像抓不到:沿用上次的记录,不中断后面的
            if vid in old:
                videos[vid] = old[vid]
            print(f"  {where} {vid}:{e}" + ("(沿用上次的记录)" if vid in old else "  ← 没有可用记录"))
            continue
        if not local:
            time.sleep(1.5)
        rec = {"lecture": l["no"], "chapters": [{"t": t, "title": s} for t, s in chapters]}
        videos[vid] = rec
        if old.get(vid) != rec:
            changed += 1
            state = "新增" if vid not in old else "有变化"
            before = len(old[vid]["chapters"]) if vid in old else 0
            print(f"  {where} {vid}:{state},{len(chapters)} 章" + (f"(原 {before} 章)" if vid in old else "")
                  + ("" if chapters else "  ← 简介里没有章节"))
    print(f"{len(lectures)} 个录像,{len(videos)} 个抓到;与现有文件相比 {changed} 个有变化" + ("(--write 写入)" if changed and not write else ""))
    if write:
        videos = {**{k: v for k, v in old.items() if k not in videos}, **videos}      # --only 时其余录像沿用上次的记录
        OUT.write_text(json.dumps({"synced": time.strftime("%Y-%m-%d"), "videos": videos}, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
        print(f"已写入 {OUT.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
