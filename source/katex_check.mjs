// 发布前把关:把站点里每一处公式(.math-inline / .math-display)逐条用 KaTeX 试渲染,报告解析失败的公式。
// 由 build.py 在写出全部页面后调用;也可以手动运行:node katex_check.mjs <site 目录>
import fs from "node:fs";
import path from "node:path";
import { createRequire } from "node:module";

const site = process.argv[2] || "site";
const katex = createRequire(import.meta.url)(path.join(site, "assets", "katex", "katex.min.js"));
const SKIP = new Set(["pagefind", "originals", "source", "katex", "figures", "hw", "docs", ".git"]);
const walk = (d) => fs.readdirSync(d, { withFileTypes: true }).flatMap((e) => {
  const p = path.join(d, e.name);
  return e.isDirectory() ? (SKIP.has(e.name) ? [] : walk(p)) : (p.endsWith(".html") ? [p] : []);
});
const unescape = (s) => s.replace(/&lt;/g, "<").replace(/&gt;/g, ">").replace(/&quot;/g, '"')
  .replace(/&#x27;/g, "'").replace(/&#39;/g, "'").replace(/&amp;/g, "&");

let total = 0, failed = 0, pages = 0;
for (const file of walk(site)) {
  const html = fs.readFileSync(file, "utf8");
  const re = /<(span|div) class="math-(inline|display)">([\s\S]*?)<\/\1>/g;
  let m, n = 0, bad = [];
  while ((m = re.exec(html))) {
    n++; total++;
    const tex = unescape(m[3]).trim().replace(/^\$\$?/, "").replace(/\$\$?$/, "").trim();
    try {
      katex.renderToString(tex, { displayMode: m[2] === "display", throwOnError: true, strict: false });
    } catch (err) {
      bad.push(`${m[2]}: ${tex.slice(0, 80)}  →  ${String(err.message).slice(0, 100)}`);
    }
  }
  if (n) pages++;
  if (bad.length) { failed += bad.length; console.log(`${path.relative(site, file)}: ${bad.length} / ${n} 处公式解析失败`); for (const b of bad) console.log(`   ${b}`); }
}
console.log(`公式检查: ${pages} 个页面共 ${total} 处公式,解析失败 ${failed} 处`);
process.exit(failed ? 1 : 0);
