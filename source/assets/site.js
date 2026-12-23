/* CS 329Z 中文学习站 — 客户端搜索 */
(function () {
  var input = document.getElementById("search-input");
  var box = document.getElementById("search-results");
  if (!input || !box) return;
  var data = null;          // assets/search.json:标题 / 简介 / 标签(含尚无译文的新增条目与讲次页面)
  var pf = null;            // Pagefind:全文索引,首次输入时才加载
  var pfLoading = null;
  var seq = 0;              // 输入序号:过期的全文结果直接丢弃
  var inSub = /\/(reading|lectures)\//.test(location.pathname);
  var base = inSub ? "../" : "";

  function norm(u) { return String(u).replace(/^(\.\.\/)+/, "").replace(/^\//, "").replace(/^reading\//, ""); }
  // Pagefind 返回的 url 可能带开头的 "/" 或 "./",按当前页面深度补前缀
  function pfHref(u) {
    u = String(u);
    if (/^(https?:)?\/\//.test(u)) return u;
    if (u.indexOf(base) === 0) return u;
    return base + u.replace(/^\.?\//, "");
  }
  function esc(s) {
    return String(s).replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;");
  }
  // 带 url 的是外部链接(官网新增、尚无译文)或讲次页面(站内相对路径)
  function hrefOf(it) {
    if (it.url) return /^(https?:)?\/\//.test(it.url) ? it.url : base + it.url;
    return base + "reading/" + it.slug + ".html";
  }
  function external(it) { return it.url && /^(https?:)?\/\//.test(it.url); }

  fetch(base + "assets/search.json")
    .then(function (r) { return r.json(); })
    .then(function (d) { data = d; })
    .catch(function () { data = []; });

  function metaHits(q) {
    if (!data) return [];
    return data.filter(function (it) {
      return (it.title_zh + " " + it.title + " " + it.summary + " " + it.tags + " " + it.week)
        .toLowerCase().indexOf(q) !== -1;
    }).slice(0, 8);
  }

  function metaHtml(hits) {
    return hits.map(function (it) {
      return '<a href="' + esc(hrefOf(it)) + '"' + (external(it) ? ' target="_blank" rel="noopener"' : "") +
        ' data-kind="' + esc(it.kind) + '"><span class="sr-title">' + esc(it.title_zh) +
        '</span> <span class="sr-week">· ' + esc(it.week) + " · " + esc(it.kind) + "</span></a>";
    }).join("");
  }

  function fullHtml(items) {
    return items.map(function (d) {
      return '<a class="sr-full" href="' + esc(pfHref(d.url)) + '">' +
        '<span class="sr-title">' + esc(d.meta.title || "") + "</span>" +
        '<span class="sr-excerpt">' + d.excerpt + "</span></a>";
    }).join("");
  }

  function loadPagefind() {
    if (pf) return Promise.resolve(pf);
    if (pfLoading) return pfLoading;
    pfLoading = import(new URL(base + "pagefind/pagefind.js", location.href).href)
      .then(function (m) { pf = m; return pf.options({ baseUrl: base }); })
      .then(function () { return pf.init(); })
      .then(function () { return pf; });
    return pfLoading;
  }

  function render() {
    var my = ++seq;
    var q = input.value.trim();
    if (!q) { box.hidden = true; return; }
    var hits = metaHits(q);
    var html = hits.length ? '<div class="sr-group">材料</div>' + metaHtml(hits) : "";
    box.innerHTML = html + '<div class="sr-status">正在搜索全文…</div>';
    box.hidden = false;
    loadPagefind().then(function (p) {
      return p.search(q).then(function (r) {
        return Promise.all(r.results.slice(0, 12).map(function (x) { return x.data(); }));
      });
    }).then(function (items) {
      if (my !== seq) return;                       // 用户已继续输入,丢弃过期结果
      var seen = {};
      hits.forEach(function (it) { seen[norm(hrefOf(it))] = 1; });
      var full = items.filter(function (d) { var k = norm(d.url); if (seen[k]) return false; seen[k] = 1; return true; }).slice(0, 6);
      if (!html && !full.length) { box.innerHTML = '<div class="sr-empty">没有匹配的材料</div>'; return; }
      box.innerHTML = html + (full.length ? '<div class="sr-group">全文命中(前 ' + full.length + " 页)</div>" + fullHtml(full) : "");
    }).catch(function () {
      // 全文索引不可用(离线 / 旧索引):只保留材料结果
      if (my !== seq) return;
      box.innerHTML = html || '<div class="sr-empty">没有匹配的材料</div>';
    });
  }

  var timer = null;
  input.addEventListener("input", function () {
    clearTimeout(timer);
    timer = setTimeout(render, 160);
  });
  input.addEventListener("keydown", function (e) {
    if (e.key === "Escape") { box.hidden = true; input.blur(); }
  });
  document.addEventListener("click", function (e) {
    if (!box.contains(e.target) && e.target !== input) box.hidden = true;
  });
})();

/* 深色 / 浅色模式切换(首屏由 <head> 内联脚本按偏好设置,避免闪烁) */
(function () {
  var btn = document.getElementById("theme-toggle");
  if (!btn) return;
  function apply(t) {
    document.documentElement.setAttribute("data-theme", t);
    btn.textContent = t === "dark" ? "☀️" : "🌙";
    btn.setAttribute("aria-label", t === "dark" ? "切换到浅色模式" : "切换到深色模式");
    btn.title = btn.getAttribute("aria-label");
  }
  var cur = document.documentElement.getAttribute("data-theme") || "light";
  apply(cur);
  btn.addEventListener("click", function () {
    cur = cur === "dark" ? "light" : "dark";
    try { localStorage.setItem("cs329z-theme", cur); } catch (e) { /* 隐私模式下忽略 */ }
    apply(cur);
  });
})();

/* 中英对照切换 */
(function () {
  var btn = document.getElementById("lang-toggle");
  if (!btn) return;
  var mode = localStorage.getItem("cs329z-lang") || "both";
  function apply() {
    document.body.classList.toggle("zh-only", mode === "zh");
    btn.textContent = mode === "zh" ? "显示英文" : "仅看中文";
  }
  btn.addEventListener("click", function () {
    mode = mode === "zh" ? "both" : "zh";
    localStorage.setItem("cs329z-lang", mode);
    apply();
  });
  apply();
})();

/* 材料总目录筛选 */
(function () {
  var bar = document.getElementById("filter-bar");
  if (!bar) return;
  var f = { kind: "all", status: "all" };
  function rowOk(r) {
    return (f.kind === "all" || r.getAttribute("data-kind") === f.kind) &&
           (f.status === "all" || r.getAttribute("data-status") === f.status);
  }
  function apply() {
    var rows = document.querySelectorAll("[data-row]");
    rows.forEach(function (r) { r.style.display = rowOk(r) ? "" : "none"; });
    document.querySelectorAll("[data-group]").forEach(function (g) {
      var vis = 0;
      g.querySelectorAll("[data-row]").forEach(function (r) { if (rowOk(r)) vis++; });
      g.style.display = vis ? "" : "none";
      var c = g.querySelector(".mat-cat-count");
      if (c) c.textContent = vis + " 篇";
    });
  }
  bar.addEventListener("click", function (e) {
    var b = e.target.closest("button[data-f]");
    if (!b) return;
    f[b.getAttribute("data-f")] = b.getAttribute("data-v");
    bar.querySelectorAll('button[data-f="' + b.getAttribute("data-f") + '"]').forEach(function (x) { x.classList.remove("on"); });
    b.classList.add("on");
    apply();
  });
})();

/* 录像章节时间轴(讲次页):点一章,让内嵌的播放器跳到那一刻;播放中标出当前章节。
   播放器不可用时不拦点击——章节链接照常在新标签页打开 YouTube:没回话之前(没加载完,或网络不通),
   以及播放器报错之后(视频禁止嵌入、YouTube 要求登录等),后者会显示页面里备好的一行说明。

   与播放器互通消息,格式照 YouTube 官方 iframe API 的做法,不加载官方的脚本。实测(未登录、真实时间)的几条规矩:
   - 每条消息都带同一个 id 与 channel:"widget",指令不带的话播放器直接无视;
   - 握手(listening)在播放器加载完之前发会被丢掉,要重发,直到它回 initialDelivery / onReady;
   - 进度(infoDelivery,带 currentTime)由播放器主动推:跳转、播放、暂停时都会推;getCurrentTime 查询没有回音,所以不靠它;
   - 播放与跳转时出的错(onError)只推给订阅过的页面,所以一接上就先 addEventListener;加载时出的错(禁止嵌入)不订阅也会推。 */
(function () {
  var sec = document.querySelector(".video-chapters");
  var frame = document.querySelector(".video-embed iframe");
  if (!sec || !frame) return;
  var items = [].slice.call(sec.querySelectorAll(".vc-item"));
  var times = items.map(function (a) { return +a.getAttribute("data-t"); });
  var wid = frame.id || "cs329z";
  var live = false;                              // 播放器回话了才算可用
  var failed = false;                            // 播放器报了错(播不了、要求登录):不再拦点击
  function post(msg) { msg.id = wid; msg.channel = "widget"; frame.contentWindow.postMessage(JSON.stringify(msg), "*"); }
  function mark(t) {                             // 当前时刻落在哪一章
    var cur = -1;
    times.forEach(function (x, i) { if (t >= x) cur = i; });
    items.forEach(function (a, i) { a.classList.toggle("vc-active", i === cur); });
  }
  window.addEventListener("message", function (e) {
    if (e.source !== frame.contentWindow || !/^https:\/\/(www\.)?youtube(-nocookie)?\.com$/.test(e.origin)) return;
    var msg;
    try { msg = JSON.parse(e.data); } catch (err) { return; }
    if (!msg || !msg.event || failed) return;
    if (msg.event === "onError") {                 // 播不了:页面里备好一行说明,告诉读者点章节会去 YouTube
      live = false; failed = true; mark(-1);
      var note = sec.querySelector(".vc-note");
      if (note) note.hidden = false;
      return;
    }
    if (msg.event === "alreadyInitialized" || msg.event === "readyToListen") return;   // 这两种应答不代表能播
    var was = live;
    live = true;
    if (!was) {                                   // 刚接上:订阅状态变化与报错
      clearInterval(timer);
      post({ event: "command", func: "addEventListener", args: ["onStateChange"] });
      post({ event: "command", func: "addEventListener", args: ["onError"] });
    }
    if (msg.info && typeof msg.info.currentTime === "number") mark(msg.info.currentTime);
  });
  function listen() { post({ event: "listening" }); }   // 握手
  frame.addEventListener("load", listen);
  listen();
  var timer = setInterval(function () {           // 播放器加载完之前发的握手会被丢掉:每秒再发一次,直到它回话(官方 API 是每 0.25 秒)
    if (live || failed) clearInterval(timer);
    else listen();
  }, 1000);
  items.forEach(function (a, i) {
    a.addEventListener("click", function (e) {
      if (!live) return;                        // 播放器不可用:照常打开链接
      e.preventDefault();
      post({ event: "command", func: "seekTo", args: [times[i], true] });
      post({ event: "command", func: "playVideo", args: [] });
      mark(times[i]);
      frame.scrollIntoView({ behavior: "smooth", block: "nearest" });
    });
  });
})();

// 公式渲染:只渲染构建时标记好的公式(.math-inline / .math-display)。不在正文里全文找 $…$——
// 那会把「$1.33 vs $0.67」这样的美元金额配成公式。公式范围由 build.py 的 MATH_INLINE / MATH_DISPLAY 判定。
window.renderMarkedMath = function () {
  if (!window.katex) return;
  document.querySelectorAll(".math-inline, .math-display").forEach(function (el) {
    if (el.getAttribute("data-rendered")) return;
    var tex = el.textContent.replace(/^\$\$?/, "").replace(/\$\$?$/, "").trim();
    try {
      katex.render(tex, el, { displayMode: el.classList.contains("math-display"), throwOnError: false, strict: false });
    } catch (e) {
      return;                                     // 渲染失败就保留原样
    }
    el.setAttribute("data-rendered", "1");
  });
  fitDisplayMath();
};

// 只比版心宽一点的显示公式:略微缩小字号塞进去(最多缩到 80%),免得为了几个像素去横向滚动;
// 再宽的保持横向滚动。窗口尺寸变了(手机竖屏 ↔ 横屏)重新量一遍。
function fitDisplayMath() {
  document.querySelectorAll(".math-display[data-rendered]").forEach(function (el) {
    el.style.fontSize = "";
    var k = el.querySelector(".katex-display");
    if (k && k.scrollWidth > k.clientWidth + 1) {
      el.style.fontSize = Math.max(80, Math.floor(100 * (k.clientWidth - 2) / k.scrollWidth)) + "%";
    }
  });
}
// 量宽度要等 KaTeX 的字体加载完(字体没到位时量出来的宽度偏小,缩得不够)
if (document.fonts && document.fonts.ready) document.fonts.ready.then(fitDisplayMath);
var fitTimer;
window.addEventListener("resize", function () {
  clearTimeout(fitTimer);
  fitTimer = setTimeout(fitDisplayMath, 200);
});

// 讲义里的示意图比手机屏幕宽(框内可以横向滚动):点一下放大到全屏看,再点一下或按 Esc 收起
document.querySelectorAll(".diagram-frame").forEach(function (fr) {
  fr.setAttribute("tabindex", "0");
  fr.setAttribute("role", "button");
  fr.setAttribute("aria-label", "放大示意图");
  function toggle() { fr.classList.toggle("zoomed"); }
  fr.addEventListener("click", toggle);
  fr.addEventListener("keydown", function (e) {
    if (e.key === "Enter" || e.key === " ") { e.preventDefault(); toggle(); }
  });
});
document.addEventListener("keydown", function (e) {
  if (e.key !== "Escape") return;
  document.querySelectorAll(".diagram-frame.zoomed").forEach(function (fr) { fr.classList.remove("zoomed"); });
});
