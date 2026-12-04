# 贡献指南

感谢你愿意帮忙改进这个翻译项目!错译在所难免,每一处纠错都会让数千读者受益。

## 报告错译(最简单的方式)

1. 打开 [Issues](https://github.com/athlonk8/cs329z/issues/new/choose),选择「译文纠错」模板
2. 填写:阅读页面链接、原文位置(小节名即可)、现有译文、建议译文
3. 提交即可,无需会写代码

## 直接提交译文修改(PR)

### 全译对照文件的格式

论文源文件在 `source/content/bilingual/*.md`,每段是「英文原文块 + 中文段落」成对出现:

```markdown
::: en
Original English paragraph...
:::

对应的中文译文段落……
```

修改时**只改中文段落,不要动 `::: en` 块**(它是对照的原文)。

### 翻译守则

- **术语对照**(常见约定,保持一致):
  - agent → 智能体;benchmark → 基准(测试)
  - tool use → 工具调用;prompt → 提示(词);in-context learning → 上下文学习
  - 首次出现的专有名词、系统名、数据集名保留英文(如 ReAct、SWE-bench、DSPy)
- **数字、模型名、引用标记**(如 [12]、Figure 3)**与原文严格一致**
- **公式不翻译**,保持 LaTeX 原样:一律写成 `$…$` / `$$…$$`,不要用 Unicode 数学斜体字符(𝑅、𝛽 这类从 PDF 复制出来的往往是坏的,上下标和空格都丢了)。`::: en` 块里也一样——英文栏是纯文本 + LaTeX,不能写 Markdown / HTML;需要逐行排列的示例块用 `⏎` 表示换行。美元金额(`$1.33`)照常写,不会被当成公式
- 长句优先拆分,不为通顺牺牲准确性,也不为准确牺牲可读性

### 构建与验证

```bash
cd source
pip install -r ../requirements.txt
python3 build.py                    # 构建到 source/site/
python3 -m http.server -d site 8329 # 本地预览 http://127.0.0.1:8329
```

构建末尾会调用 Pagefind 重建全文搜索索引 `pagefind/`:需要 Node(在 `source/` 下执行 `npm ci`,只装 pagefind 一个包);没有 Node 时构建照常完成,只是索引保持旧样。

构建最后会把全站公式逐条用 KaTeX 试渲染(`katex_check.mjs`,需要 Node):有解析失败的公式会逐条列出——多半是 LaTeX 写错或 `$` 没有成对,请修正后再提交。

确认改动渲染正常后提交 PR。

### 新增一篇论文的全译对照(维护者流程)

课表、阅读清单与截止日期都来自官网仓库的结构化数据,`build.py` 不再手写这些;新增论文的流程是:

1. `python3 source/sync_official.py` 对账,确认官网新增了哪篇;`--write` 把官网数据写入快照 `source/data/upstream.json`,并在 `source/new_readings.json` 补上该条的标题与简介
2. 原 PDF 放入 `originals/`(路径与 `new_readings.json` 的 `file` 一致);在 `source/split_paragraphs.py` 的 `BATCH2` 列表加上文件名(不含 `.pdf`),运行 `python3 source/split_paragraphs.py <slug 关键词>` 按版式切成段落(`source/extracted/batch2/<slug>.paras.json`)
3. 逐段翻译,写成 `<slug>.zh.json`(每个段落一条中文;提取噪声用 `en` 给出核对过的原文、`skip` 跳过非正文碎片)和 `<slug>.meta.json`(标签 / 导读 / 译注 / 要点速览 / 简介)
4. `python3 source/make_bilingual.py <slug 关键词>`:每一段都有着落才会写出 `source/content/bilingual/<slug>.md` 并登记 manifest;`python3 source/extract_figures.py <slug 关键词>` 与 `python3 source/arxiv_figures.py <slug 关键词>` 提取插图
5. 博客 / 文档类全文中译不逐段对照:直接写 `source/content/<slug>.md`(含「导读 / 全文中译 / 要点速览」),再 `python3 source/make_bilingual.py --blog <slug 关键词>` 校验并登记

### 给某一讲写中文讲义 / 配套实验

- 讲义:`source/content/lectures/<key>.md`(`<key>` 为 `lecture01` 这样的讲义文件名,或 `guest-11-16` 这样的活动键),用 Markdown 写;构建时自动渲染进该讲的页面,有公式的会自动加载 KaTeX
- 实验:`source/labs/<key>/README.md`(说明页,第一个标题和第一段会显示在讲次页面的实验卡片上)+ 脚本文件,构建时拷贝到 `labs/<key>/` 并生成说明页。脚本尽量零依赖、不需要 API Key 即可运行
- **内容必须有据**:讲义只整理官方讲义已有的内容,标注页码(如 p12–13),以原讲义为准;凡本站补充的解释,明确标注「本站补充」。数字、公式、引用要能对应到讲义原文,不确定的不写

## 同步新讲义 / 新材料

课程官网会随进度放出讲义和作业:

1. `python3 source/sync_official.py` 会列出需要补的东西:新挂的 slides(给出下载地址)、没有中文标题的新讲次、新的截止日期
2. 下载 PDF 放入仓库根目录 `slides/`(文件名与官网一致,如 `lectureNN.pdf`);若该讲在 `source/build.py` 的 `LECTURE_ZH` 里没有中文标题,补一行
3. 新讲次还需要中文标题与中文简介:`source/build.py` 的 `LECTURE_ZH`(或 `VIDEO_ZH`),以及 `source/data/lecture_intro_zh.json`(官网英文简介的译文,讲次页面用)
4. `python3 source/sync_official.py --write` 更新快照,重新构建并推送,线上自动部署

## 其他

- 新功能想法、网站问题、合作意向都欢迎开 Issue 讨论
- 保持友善,对事不对人 🤝
