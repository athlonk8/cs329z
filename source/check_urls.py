#!/usr/bin/env python3
"""发布后或每学期跑一次:本站自己写的页面里的站外链接,逐个请求一遍(不带任何登录信息),看有没有失效的
官方链接——课程官网、讲义、录像、代码仓库搬家了,在这里能发现。 originals/ 里镜像的原文不算(那是别人
页面里自带的链接),公共 CDN 也不算。反爬严格的站点会回 403 / 429,不等于链接失效,要用浏览器点一下确认。

用法:python3 check_urls.py [<站点目录>]        默认 site/(先 python3 build.py 构建出来)
全部 200 时退出码为 0,否则为 1。需要联网,每个链接超时 20 秒。"""
import concurrent.futures
import pathlib
import re
import sys
import urllib.error
import urllib.request
from collections import Counter

SITE = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else "site")
SKIP_DIR = {"source", "pagefind", "originals"}
SKIP_HOST = ("fonts.googleapis.com", "fonts.gstatic.com", "cdn.jsdelivr.net", "unpkg.com", "cdnjs.cloudflare.com")
UA = "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0 Safari/537.36"


def collect():
    urls = {}
    for f in sorted(SITE.rglob("*.html")):
        if f.relative_to(SITE).parts[0] in SKIP_DIR:
            continue
        html = f.read_text(encoding="utf-8", errors="ignore")
        for u in re.findall(r'(?:href|src)="(https?://[^"#\s]+)', html):
            if not any(h in u for h in SKIP_HOST):
                urls.setdefault(u, str(f.relative_to(SITE)))
    return urls


def probe(url):
    err = ""
    for method in ("HEAD", "GET"):                # 有的站点不接 HEAD(405),或对 HEAD 一律 403,再试 GET
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "*/*"}, method=method)
            return urllib.request.urlopen(req, timeout=20).status
        except urllib.error.HTTPError as e:
            if method == "HEAD" and e.code in (403, 405, 429, 503):
                continue
            return e.code
        except Exception as e:
            err = type(e).__name__
    return 0 if not err else -1


def main():
    if not SITE.is_dir():
        sys.exit(f"找不到站点目录 {SITE}(先 python3 build.py)")
    urls = collect()
    if not urls:
        sys.exit(f"{SITE} 里没有找到站外链接")
    with concurrent.futures.ThreadPoolExecutor(8) as ex:
        codes = dict(zip(urls, ex.map(probe, urls)))
    for code, n in sorted(Counter(codes.values()).items(), key=lambda x: -x[1]):
        print(f"  {n:3d} 个链接返回 {code if code >= 0 else '连接失败'}")
    bad = sorted((codes[u], u, p) for u, p in urls.items() if codes[u] != 200)
    for c, u, p in bad[:40]:
        print(f"  {c if c >= 0 else '连接失败'} {u[:90]}  ← {p}")
    print(f"外链检查:{len(urls)} 个链接,不是 200 的 {len(bad)} 个")
    if bad:
        sys.exit(1)


if __name__ == "__main__":
    main()
