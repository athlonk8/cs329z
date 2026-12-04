#!/usr/bin/env node
// 全文搜索索引(Pagefind):给构建产物里的阅读页、讲次页面和首页建索引 → <站点目录>/pagefind/
// 只索引带 data-pagefind-body 的正文区;originals/ 下的英文存档页与材料总目录不进索引。
// 由 build.py 在写完 HTML 后调用;需要先在本目录执行 `npm ci`(只装 pagefind 一个包)。
// 用法: node pagefind_index.mjs <站点输出目录>
import * as pagefind from "pagefind";
import { readFile } from "node:fs/promises";

const site = process.argv[2];
if (!site) {
  console.error("用法: node pagefind_index.mjs <站点输出目录>");
  process.exit(2);
}
const { index } = await pagefind.createIndex();
const reading = await index.addDirectory({ path: site, glob: "reading/**/*.html" });
const lectures = await index.addDirectory({ path: site, glob: "lectures/*.html" });
const home = await index.addHTMLFile({ sourcePath: "index.html", content: await readFile(`${site}/index.html`, "utf8") });
const errors = [...reading.errors, ...lectures.errors, ...home.errors];
if (errors.length) {
  console.error(errors.join("\n"));
}
const written = await index.writeFiles({ outputPath: `${site}/pagefind` });
if (written.errors.length) {
  console.error(written.errors.join("\n"));
  process.exit(1);
}
console.log(`pagefind: indexed ${reading.page_count + lectures.page_count + 1} pages -> ${site}/pagefind`);
try { await index.deleteIndex(); } catch { /* 旧版本没有这个方法,进程退出时自然释放 */ }
