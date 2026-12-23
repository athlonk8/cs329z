<div align="center">

# Stanford CS 329Z · Engineering AI Agents 中文学习站

**斯坦福 2026 秋季《AI 智能体工程》课程 · 阅读材料中英对照全译**

[![Website](https://img.shields.io/website?down_color=red&down_message=down&up_color=green&up_message=online&url=https%3A%2F%2Fcs.xuyili.com)](https://cs.xuyili.com)
[![License](https://img.shields.io/badge/license-MIT-green.svg)](LICENSE)
[![PRs Welcome](https://img.shields.io/badge/PRs-welcome-brightgreen.svg)](CONTRIBUTING.md)

**[📖 在线阅读 cs.xuyili.com](https://cs.xuyili.com)** · [课程官网](https://cs329z.stanford.edu/) · [材料总目录](https://cs.xuyili.com/materials.html) · [更新日志](#-更新日志)

</div>

---

## 这是什么

**Stanford CS 329Z《Engineering AI Agents》** 是斯坦福 2026 年秋季开设的研究生课程(授课:Diyi Yang、Michael Ryan 等,Stanford NLP Group),从 ReAct、RAG、MCP、记忆系统、多智能体,一路讲到测试时计算、数据工程、评测、安全与编程智能体——恰好是当前 AI 工程方向最抢手的一套能力栈,开课消息公布后在社区引发了大量关注。

本仓库是这个课程的**非官方中文学习站**:把课程阅读材料翻译成中文,做成可在线阅读的静态网站,**完全免费、无广告、无追踪**。阅读清单以课程官网为准,开课后官网每次调整清单,本站都会跟着对齐(最近一次核对:**2026-12-23**,官网清单 57 条)。

| 收录内容 | 数量 | 形式 |
|---|---|---|
| 论文 | **47 篇全部完成逐段中英对照全译**(官网在册 40 篇 + 已下架 7 篇) | 每段英文原文 + 中文全译左右分栏,共 **2,843** 个对照段 |
| 工程博客 / 规范文档 | 18 篇(官网在册 15 篇 + 已下架 3 篇) | 全文中译(含 MCP 规范、Anthropic 工程博客等) |
| 官网新增、翻译中 | 0 条 | 官网清单的 55 条可翻译材料已全部完成(项目网站只列链接);官网再有新增,先列原文链接与本站原件镜像,译完一篇上线一篇 |
| 项目网站 | 2 个 | 官网清单里的项目网站,只列链接(无需翻译) |
| 讲次页面 | 20 页 | 每讲一页:官方录像(可内嵌播放)、讲义 / 代码链接、官网简介中译、该讲阅读清单(含翻译进度) |
| 中文讲义与配套实验 | 17 / 17 讲(已全部完成) | 据官方讲义逐页整理的中文讲义(每节标注讲义页码,带知识体系与自测题)+ 零依赖、可直接运行的 Python 实验(17 个;其中 3 个另带选做的 Level 2,可接真实模型) |
| 背景解读 | 1 篇 | 全文中译(CS329A 免费公开课程背景长文) |
| 课程讲义 slides | 17 讲(L1–13、L15、L17–19) | 官网每放出一讲即收录 PDF 原件(官网编号跳过 14/16 号,含嘉宾讲座);HW1/HW2 讲义与完整仓库均已镜像 |
| 课程视频 | 19 场 | 官方录像(正课 Lecture 1–13、L15、L17–19,另有吴恩达炉边谈话与 SWE-bench 嘉宾讲座),链接见首页「课程讲义」与各讲次页面(YouTube) |
| PDF / HTML 原件 | 65 个 | `originals/` 目录,在线可读 |

> 以上译文与导读合计约 **81 万**汉字。47 篇论文的**全文逐段对照**全部完成——不是摘要式"精读笔记",是从 Abstract 到 Conclusion(多数含实质附录)的完整翻译,参考文献列表保留原文;开课后新增的论文逐篇补译(已完成《AI Agents That Matter》《Attention Is All You Need》《Transformers are RNNs》《Dense Passage Retrieval》《Toolformer》《Gorilla》《Reflexion》《CodeAct》《CoALA》《DeepSeekMath》《Terminal-Bench》《Towards a Science of Scaling Agent Systems》);博客方面新完成 Weng《LLM Powered Autonomous Agents》、LangChain《Context Engineering》、Arena《HarnessTax》与 LangGraph 概览。另有 10 篇官网已不再列出的材料,译文保留备查。

## 网站长什么样

<p align="center">
  <img src="docs/screenshots/home.png" alt="首页:统计与课程讲次表在最前面,每讲列出讲义、录像与读本数" width="820">
</p>

<p align="center">
  <img src="docs/screenshots/bilingual.png" alt="论文页:英文原文 / 中文全译左右对照" width="820">
</p>

<p align="center">
  <img src="docs/screenshots/lectures.png" alt="第三讲讲次页面:讲义 / 代码链接、官方录像内嵌播放,录像下面是可点击的章节时间轴" width="400">
  <img src="docs/screenshots/lecture.png" alt="第三讲中文讲义:本站据官方讲义整理,配有本站绘制的示意图" width="400">
</p>

<p align="center">
  <img src="docs/screenshots/lab.png" alt="配套实验页面:零依赖 Python 脚本,演示分块、BM25、RRF 与检索评价指标" width="400">
  <img src="docs/screenshots/dark.png" alt="深色模式下的中英对照阅读页" width="400">
</p>

- **左右对照** —— 宽屏(≥1240px)下每段英文原文居左、中文全译居右;一键切换"仅看中文"
- **公式排版** —— 本地 KaTeX 渲染全部 LaTeX 公式,零外部依赖;哪些是公式由构建统一判定(正文里的美元金额写成 `\$109.0`,反斜杠只是转义,页面上仍显示 `$`),每次构建都会把全站公式逐条试渲染把关。显示公式居中独占一行,中英两栏在公式处逐段对齐;两栏的公式只差 `\text{…}` 里的译文时,上下排成一条「中英公式对照」;略宽于版心的公式自动略微缩小
- **以讲次为中心** —— 首页顶部就是课程讲次表(讲义、录像、读本数一目了然),点讲次名进入该讲的页面:官方录像内嵌播放、讲义 / 代码链接、官网简介的中译,以及按官网顺序排好的阅读清单(已译的直达本站页面,翻译中的给原文链接)
- **中文讲义与配套实验** —— 官网提供了讲义的 17 讲已全部完成:第 1 讲(导论)、第 2 讲(LLM 基础)、第 3 讲(检索增强生成)、第 4 讲(工具使用与函数调用)、第 5 讲(框架与编排)、第 6 讲(设计模式与脚手架)、第 7 讲(记忆架构)、第 8 讲(多智能体系统)、第 9 讲(优化)、第 10 讲(嘉宾讲座:Terminal-Bench)、第 11 讲(智能体需要什么数据)、第 12 讲(数据选择与质量)、第 13 讲(评测基础与基准设计)、第 15 讲(LLM-as-Judge 与评测基础设施)、第 17 讲(安全与护栏)、第 18 讲(编码与软件智能体)、第 19 讲(主动智能体)。第 14 讲(吴恩达炉边谈话)与第 16 讲(SWE-bench 嘉宾讲座)官网只有录像、没有讲义。每讲一份据官方讲义逐页整理的中文讲义(每节标注讲义页码,带知识体系与自测题,凡本站补充的解释都明确标注),配一个零依赖、可直接运行的 Python 实验,把这一讲的核心概念亲手实现一遍——不下载模型、不联网、不需要 API Key,几秒出结果。其中第 4、6、15 讲的实验另有一个选做的 **Level 2** 脚本:配置自己的模型接口(任何 OpenAI 兼容接口)后,让真实模型来做同一件事——真的调用工具、真的跑 ReAct 循环并反思重试、真的当评审并量它的偏差;不配置时连脚本自带的本地假接口,同样不联网、不花钱
- **全文搜索** —— 顶部搜索框先按标题、作者、简介、标签即时匹配(含尚无译文的新增条目与讲次),再搜索全部译文正文,命中处高亮;全文索引(Pagefind)在首次输入时才加载,不拖慢首屏
- **深色模式** —— 顶栏按钮切换,默认跟随系统,偏好会记住
- **主题导航** —— 阅读材料按 12 个主题大类、再按讲次归类,每讲内部按官网顺序排列;材料总目录支持按类型/清单状态筛选
- **清单状态** —— 「官网清单」= 官网当前列出的材料;「官网新增」= 开课后加入、尚无译文;「官网已下架」= 开课前清单中、官网后来移除的材料。「官网补充阅读」标记的是官网 Additional readings 档的条目(官网自己的分档),本站不另做重要度评价
- **原文图表** —— 阅读页自动嵌入从原始 PDF / 网页 / arXiv HTML 版提取的插图;新增按课程 PDF 整图渲染的工具,图表与课程指定版本逐页一致
- **原创示意图** —— 17 讲中文讲义每讲配 3 张本站绘制的示意图,共 51 张:流程与管道、循环与决策、架构分层、方案对比;只画讲义里已有的内容,图注标着「本站绘制」和对应的讲义页码;配色跟着站点的深浅色模式走,点一下可以放大
- **录像章节时间轴** —— 19 个官方录像的 265 个章节,列在每讲页面录像的下面:章节取自课程团队写在视频简介里的「Chapters」,标题为本站翻译。内嵌播放器可用时,点一章就在页内跳到那一刻并开始播放,播放到哪一章哪一章亮起;播放器报错(如 YouTube 要求登录)或没加载出来时,点章节在新标签页打开 YouTube 并跳到对应时刻,不依赖 JavaScript 也能用。上传者关闭了嵌入播放的录像(目前是第 1、2 讲)不放播不了的播放器,改为一张说明卡片和「在 YouTube 观看」按钮,章节照常可点
- **讲义同步** —— 官网放出的 Lecture slides 同步收录,PDF 直连无需科学上网访问 Google Drive

## 快速开始

**在线阅读(推荐)**:<https://cs.xuyili.com>

**本地构建**(纯 Python,站点本身只依赖一个库;全文搜索索引可选依赖 Node):

```bash
git clone https://github.com/athlonk8/cs329z.git
cd cs329z/source
pip install -r ../requirements.txt   # 只有 markdown 一个依赖
npm ci                              # 可选:装 Pagefind,用于重建全文搜索索引 pagefind/(需要 Node;不装也能构建)
python3 build.py                     # 构建完整站点到 source/site/
python3 make_diagrams.py            # 讲义里的原创示意图:按脚本里写好的布局重新生成 diagrams/*.svg(不改图可以不跑);生成时自带几何检查
python3 -m http.server -d site 8329  # 打开 http://127.0.0.1:8329
```

仓库根目录本身就是**已构建好的站点**(GitHub Pages 直接部署它),`source/` 是它的完整源码——fresh clone 开箱即可构建,讲义、作业与图表直接读取仓库根目录下已提交的原件。

**核对官网有没有更新**:

```bash
python3 sync_official.py             # 抓取官网课表,列出清单/讲义/录像/截止日期的差异
python3 sync_official.py --write     # 确认无误后,把官网数据快照写入 data/upstream.json
python3 sync_videos.py              # 抓课程录像的章节与嵌入状态(只读公开页面,不用登录),列出与现有 video_chapters.json 的差异
python3 sync_videos.py --write      # 确认后写入 data/video_chapters.json;新章节的中文标题手写在 data/video_chapters_zh.json
```

**质量检查**(构建末尾自动做三项:全站公式逐条试渲染、畸形外链、讲义正文里误入的三连反引号;下面的脚本按需手动跑):

```bash
python3 check_labs.py               # 每个实验拷到空目录跑两遍:两遍输出逐字相同、README 里贴的输出确实来自真实运行、脚本只用标准库(含 Level 2 脚本)
python3 check_notes.py              # 讲义里带页码的数字逐个回到讲义 PDF 上核对(需要 poppler 的 pdftotext)
python3 check_notes.py --sections   # 更严一档:没写页码的句子按所在小节的页码范围、或紧挨着的上一处页码引用来核
python3 check_urls.py site          # 构建后跑:本站页面里的站外链接逐个请求一遍,官网 / 讲义 / 录像 / 仓库搬家了能发现(需联网)
python3 check_translation.py       # 对照页中英数字一致性:专查「抄错一位」(数字换位、少一位、有一位不同、小数点移位)
```

这些检查筛出来的条目还需要对照原页人工看一眼——读图得到的数(柱状图、散点图)和讲义自己算出来的数(差值、倍数),文字层里本来就没有;`check_notes.py --ocr <目录>` 可以把文字识别结果一并算进去。`check_translation.py` 反过来只报高置信度的条目(时刻的 12 / 24 小时换算、万 / 亿换算、章节号、图表编号都先排除了),但它只查得出「抄错一位」这一类:整段漏掉的数、差得比较远的错数查不出,不能代替人工对读。

## 项目结构

```
.
├── index.html / materials.html   # 已构建站点(GitHub Pages 部署的就是仓库根目录)
├── reading/                      # 66 个阅读页面(HTML)
├── lectures/                     # 20 个讲次页面(每讲一页)
├── pagefind/                     # 全文搜索索引(由构建生成并随仓库提交,搜索时按需加载)
├── labs/                         # 配套代码实验(每讲一个目录,README 渲染成说明页)
├── originals/                    # 课程 PDF/HTML 原件(65 个,约 174MB)
├── slides/                       # 官网放出的课程讲义 PDF(随课程进度同步)
├── figures/                      # 从原件提取的插图(build.py 嵌入阅读页)
├── assets/                       # 样式 / 脚本 / 搜索索引 / 本地 KaTeX
├── source/                       # ★ 全部源码
│   ├── build.py                  #   静态站点生成器(纯 Python + markdown 库,无框架)
│   ├── sync_official.py          #   官网课表对账脚本(阅读清单 / 讲义 / 录像 / 截止日期)
│   ├── sync_videos.py            #   录像章节抓取脚本:读公开的视频简介、查公开的嵌入状态接口(都不用登录)→ data/video_chapters.json
│   ├── data/upstream.json        #   官网数据快照:课表 / 阅读清单 / 截止日期(在册/下架、讲次、顺序、日期都以它为准)
│   ├── data/video_chapters.json  #   各录像的章节、时刻,以及有没有开放嵌入(sync_videos.py 生成)
│   ├── data/video_chapters_zh.json #  章节的中文标题(手写,按顺序与上一条配对;对不上的录像先显示英文原标题)
│   ├── data/lecture_intro_zh.json #  各讲官网简介的中文译文(讲次页面用)
│   ├── data/github_stars.json   #  GitHub 星标数的上次成功值(接口取不到时兜底,构建成功取到会自动更新)
│   ├── pagefind_index.mjs        #   全文搜索索引脚本(Pagefind),build.py 写完 HTML 后调用
│   ├── katex_check.mjs          #   全站公式逐条用 KaTeX 试渲染(构建最后一步,需要 Node)
│   ├── check_notes.py            #   讲义引用核对:带页码的数字逐个回到讲义 PDF 上找(需要 poppler 的 pdftotext)
│   ├── check_labs.py             #   配套实验核对:空目录里跑两遍,输出可复现、README 贴的输出属实、只用标准库(含 Level 2 脚本)
│   ├── check_urls.py             #   站外链接可达性:本站页面里的外链逐个请求(需联网,手动跑)
│   ├── check_translation.py     #   译文数字核对:对照页里中英文两边的数字逐块比对,报出疑似抄错一位的
│   ├── make_diagrams.py          #   讲义原创示意图的生成脚本:布局用 Python 写,输出到 diagrams/,构建时内嵌进讲义;生成时检查箭头头部不伸进盒子
│   ├── diagrams/                 #   示意图 SVG(只写 class,颜色取自 style.css,深色模式自动换色)
│   ├── package.json              #   Node 依赖,只有 pagefind
│   ├── make_bilingual.py         #   把逐段译文拼成全译对照页(校验每一段都有着落,首次写出时登记 manifest;md 被直接改过时拒绝覆盖)
│   ├── new_readings.json         #   官网新增条目的标题与简介(尚无译文时用于列表展示)
│   ├── split_paragraphs.py       #   把论文 PDF 按版式切成段落,供逐段对照翻译使用
│   ├── render_figures.py         #   按课程 PDF 整图渲染插图(矢量 + 位图,逐张带图注)
│   ├── extract_figures.py / arxiv_figures.py   # 从网页 / arXiv HTML 版提取插图
│   ├── content/                  #   全部译文 Markdown
│   │   ├── bilingual/            #     47 篇论文的全译对照源(::: en 块 + 中文段落)
│   │   ├── lectures/             #     中文讲义(按讲次;<key>.md,有则渲染进讲次页面)
│   │   └── extras/               #     背景阅读
│   ├── assets/                   #   style.css / site.js / KaTeX 本地副本
│   ├── labs/                     #   配套实验源码(<key>/README.md + 脚本,构建时拷贝并生成说明页)
│       ├── extracted/manifest.json   # 材料清单元数据(标题/作者/原件路径)
│       └── extracted/batch2/          # 12 篇论文的逐段译文源(paras / zh / meta JSON,make_bilingual.py 的输入)
├── docs/screenshots/             # README 用截图
└── .github/                      # Issue/PR 模板(另含早期的 Pages 工作流文件;仓库已停用 Actions,部署走分支模式)
```

**全译对照的源文件格式**(`source/content/bilingual/*.md`):

```markdown
---
title: ReAct: Synergizing Reasoning and Acting in Language Models
title_zh: ReAct:在语言模型中协同推理与行动
...

::: en
We introduce ReAct, a new paradigm that...
:::

我们提出 ReAct——一种……的新范式……
```

`build.py` 把每个 `::: en` 块与紧随的中文段落配对渲染成左右分栏;`$$…$$` 公式经占位符保护后交给 KaTeX。英文块里带显示公式时,构建会把它和后面的中文内容按「文字段 / 显示公式」逐项合并:文字对文字仍排成左右对照,公式对公式居中独占一行(两栏相同就共用一条)。详见 [CONTRIBUTING.md](CONTRIBUTING.md)。

## 清单如何与官网保持一致

- 阅读清单**以官网为准**。课程官网本身由 GitHub 仓库 [`cs329z/cs329z.github.io`](https://github.com/cs329z/cs329z.github.io) 生成,讲次、阅读清单与截止日期都是仓库里的结构化数据(`data/schedule.json`、`data/deadlines.json`)。`sync_official.py` 把这两份 JSON 抓下来,连同"官网条目 ↔ 本站页面"的对应关系,写成快照 `data/upstream.json` 随仓库提交;`build.py` 据此推出课表、每讲日期、每篇材料是在册还是已下架、属于哪一讲、排在第几位、重要日期与作业的发布/截止日——这些都不再手写,`build.py` 里只保留官网没有的中文标题和本站镜像文件名
- 官网每讲分「Readings」与「Additional readings」两档;本站按讲次全部列出、按官网顺序排列,不做重要度标注
- 首批 49 篇材料下载于 **2026-09-14**(开课前),已全部完成中文版(35 篇论文逐段对照 + 14 篇博客/规范全文中译);其中 10 篇官网后来不再列出,译文保留并在页面上注明
- 开课后官网新增的条目先以「官网新增」列出(原文链接 + 原件镜像 + 据原文撰写的简介),译完后自动并入正常条目
- 官网新增而本站没有对应页面的条目,`sync_official.py` 会逐条列出(新增讲次、新挂的 slides、没有中文标题或中文简介的新讲次、新的截止日期);全部一致时输出"全部一致,没有差异"
- 讲次页面(`lectures/`)、首页讲义表、重要日期与搜索索引里的讲次条目,同样全部由快照推出;官网放出新录像,重新对账 + 构建后各处同步出现

## 如何贡献

- 🐛 **发现错译/建议** —— 直接 [提 Issue](https://github.com/athlonk8/cs329z/issues/new/choose)(有现成模板,填链接和修改建议即可)
- ✏️ **修改译文** —— 编辑 `source/content/` 下对应 Markdown,欢迎 PR,流程见 [CONTRIBUTING.md](CONTRIBUTING.md)
- ⭐ **点亮 Star** —— 让更多需要的人看到它,是对几十万字翻译工作最好的肯定

## 版权与许可

- **本仓库代码**(站点生成器、样式、脚本)以 [MIT License](LICENSE) 开源
- **原文版权归原作者及机构所有**;译文由 AI 辅助完成、经抽查校对(未逐段人工对读),仅供个人学习研究使用,请勿商用
- 讲义 slides 版权归 Stanford 所有,本站镜像仅为便于国内访问;如有异议请联系删除
- 本项目与 Stanford University 无隶属关系,为爱好者自发维护的学习资源

## 📅 更新日志

| 日期 | 内容 |
|---|---|
| 2026-12-23 | **不开放嵌入的录像改为说明卡片**。第 1、2 讲的录像被上传者关闭了嵌入播放,此前页面上的播放器只显示一个「Video unavailable」的黑框。现在 `sync_videos.py` 抓章节时顺带用 YouTube 的公开接口记下每个录像有没有开放嵌入(不需登录),明确不开放的就不再放播放器,改为一张说明卡片和「在 YouTube 观看」按钮,章节列表照常可点(点了在 YouTube 打开并跳到对应时刻);其余 17 个录像不受影响。这个状态随时可能变,重跑 `sync_videos.py --write` 即可对齐。顺带给抓取脚本加了一道保护:重试后仍没抓到章节、而原来有章节时,沿用原记录,不拿空记录覆盖 |
| 2026-12-23 | **录像章节时间轴**。19 个官方录像(17 讲与 2 场嘉宾讲座)的录像下面新增可点击的章节列表,共 265 章:章节与时刻取自课程团队写在 YouTube 视频简介里的「Chapters」,只读公开页面抓取,不登录、不用任何账号;265 个标题由本站译成中文,术语与中文讲义一致。内嵌播放器可用时,点一章就在页内跳到那一刻并开始播放,播放到哪一章哪一章高亮;播放器没加载出来或报错时,点章节在新标签页打开 YouTube 并跳到对应时刻(关掉 JavaScript 也一样能用)。查到第 1、2 讲的两个视频被上传者限制了嵌入(YouTube 的公开接口对其余 17 个都放行),这两讲的页面会在章节上方显示一行说明。顺带修复:录像框下面「官方录像(YouTube,国内访问需自备网络)」这行说明,自加入录像框起就被外框裁掉、一直没显示出来,现在能看到了。工具:新增 `sync_videos.py`(抓章节,与 `sync_official.py` 一样带断线重试)、`data/video_chapters.json`(抓取结果)与手写的 `data/video_chapters_zh.json`(中文标题)。**验证说明**:与播放器的消息往来照 YouTube 官方 iframe API 的做法逐条对照实测(不加载官方脚本),真实播放器对「跳到第 N 秒」的指令已确认生效;实际的播放画面没法在本机的未登录环境里验证(被 YouTube 的人机验证拦住),只验证到「跳转成功 → 触发验证报错 → 回退为新标签页打开」这一步。同日与官网对账,没有新材料;站外链接体检扩到 359 个(含新增的 265 个章节链接),全部可达 |
| 2026-12-16 | **原创示意图推广到全部 17 讲**。在试点(第 3、4、6 讲各 3 张)的基础上,其余 14 讲的中文讲义各配 3 张本站绘制的示意图,新增 42 张,合计 51 张;每讲 3 张、分属不同的小节,插在所图解的那一节文字之后。各讲的题目:第 1 讲 智能体的历史时间线、五个组件与 observe/act 循环、生成式智能体的记忆流;第 2 讲 链式法则、解码器 Transformer 全景、prefill 与 decode;第 5 讲 框架版图、GEPA 优化循环、Temporal 的执行模型;第 7 讲 CoALA 记忆架构、MemGPT 分层、Mem0 的提取与更新;第 8 讲 四种编排拓扑、A2A 协议、Magentic-One 的控制循环;第 9 讲 MIPROv2 三步流水线、PPO 与 GRPO 对比、Auto Research 实验循环;第 10 讲 演绎式与归纳式、任务的三份文件与评测顺序、任务包版本位 (x, y, z);第 11 讲 轨迹与损失掩码、环境的解剖、五种采集策略;第 12 讲 数据漏斗、任务选择的四步循环、轨迹的四条出路;第 13 讲 考试型基准的四级台阶、两种评测流水线、分数可信的四道关口;第 15 讲 LM-as-a-Judge 的三个阶段、位置偏差的校准三件套、pass@k 与 pass^k;第 17 讲 四类失败与诊断顺序、提示注入的三个入口、三种防御设计模式;第 18 讲 编码智能体与 ACI、SWE-bench 流水线、编辑与搜索两课;第 19 讲 主动式智能体的主循环与九个组件、GUM 三层、Coco 双智能体。每张图只画讲义正文里已有的内容,图里的数字与名称逐个对照讲义核过,图注写明对应的讲义页码;几何检查 51 张全部通过。首页横幅与「关于本站」的说明同步更新 |
| 2026-12-16 | **示意图:几何检查补强、图名统一**。生成脚本的几何检查从「箭头头部不伸进盒子」扩到文字不超出画布、文字不互相叠、文字不压盒子、连线不穿过文字; 靠它查出并修好了已上线的 Toolformer 图里两行超出画布右边缘的文字,以及「控制流」「五种工作流模式」两张图里各一个压到相邻方框角上的标签。图的文件名统一成「讲次_名字」(如 `l03_rag_pipeline`),为其余各讲配图做准备 |
| 2026-12-16 | **首页窄屏修复**。手机上首页的课程讲次表和作业表比屏幕宽,会把整个页面撑出横向滚动条(12 月 4 日首页改版起就有);现在 760px 以下表格在自身内部横向滚动,单元格留白也相应缩小,页面本身不再左右晃 |
| 2026-12-16 | **示意图修正、首页说明对齐、README 截图更新**。当天上线的 9 张示意图里有 3 张有个毛病:相邻方框之间只留了 2–8 像素,而箭头头部有 9 像素长,三角头伸进了上一格的副标题(RAG 全流程图两处、控制流图一处、五种工作流模式图三处)。现在 RAG 全流程图重新排版(盒子之间留足间隙);生成脚本在间隙放不下箭头时自动换小号箭头,并在每次生成时做一遍几何检查(箭头头部伸进盒子就报错)。首页横幅与「关于本站」补上中文讲义、配套实验、Level 2 与示意图的说明(此前只把本站描述成论文翻译库);讲次页的中文讲义一栏有了固定锚点(`lectureNN.html#notes`),页内跳转不再被吸顶导航挡住;README 的 4 张截图按当前页面重新截取 |
| 2026-12-16 | **实验页排版修复**。17 个配套实验页的说明此前没有套用讲义页的排版:代码块没有底色,输出里较宽的行会把整个页面撑出横向滚动(手机上尤其明显),表格没有边框。现在实验页与中文讲义用同一套样式(过宽的行在代码框内滚动,表格带边框),桌面与手机宽度下 17 页都不再横向溢出 |
| 2026-12-16 | **Level 2 实验(试点)**。第 4、6、15 讲的实验各加一个选做的脚本,让真实模型来做 Level 1 里由手写规则模拟的那件事:第 4 讲 `tool_call_llm.py` 是完整的工具调用循环(发 JSON Schema → 模型发出 tool_call → 校验 → 执行 → 结果回填,含一次漏了必填参数、靠报错回填自愈);第 6 讲 `react_llm.py` 让模型自己跑 ReAct 多跳问答,没答对就先反思、再带着反思重试(Reflexion);第 15 讲 `judge_llm.py` 让模型当评审,并用 Level 1 里量过的指标去量它——同一对回答换个顺序问一遍看它改不改口,内容相同的简洁版与冗长版看它偏爱哪个。三个脚本只用标准库,走 OpenAI 兼容接口:默认连脚本自带的本地假接口(127.0.0.1 临时端口,按剧本回答),不出网、输出可复现;设好 `CS329Z_BASE_URL`、`CS329Z_API_KEY`、`CS329Z_MODEL` 三个环境变量后连真实模型(任何 OpenAI 兼容接口,本地的如 Ollama 也行)。`check_labs.py` 相应支持一个实验目录里有多个脚本、各自核对 README 里贴的输出,并在运行时隔离上述环境变量。说明:本站没有用真实模型跑过这三个脚本(没有可用的接口),只用同一协议的本地假接口验证了「配置环境变量后走真实接口」这条路径 |
| 2026-12-16 | **原创教学图(试点)**。第 3、4、6 讲的中文讲义各配 3 张本站绘制的示意图,共 9 张:RAG 一讲是全流程地图、双编码器 / 交叉编码器 / ColBERT 三种打分架构、智能体式 RAG 的三个决定;工具使用一讲是 Toolformer 构造训练数据的三步(带讲义 p28 的损失数字)、MCP 架构(N × M → N + M)、一次完整工具调用的时序图;设计模式一讲是工作流与智能体的控制流对比、五种工作流模式、ReAct 与 Reflexion。图是矢量图,构建时内嵌进讲义页面,颜色取自站点样式(深色模式自动换色),窄屏横向滚动、点一下放大。新增 `make_diagrams.py`(布局用 Python 写,改完可重新生成)和讲义里的 `::: diagram` 写法。顺带修了手机竖屏下顶栏放不下、整页多出 27 像素横向滚动的问题 |
| 2026-12-09 | **译文数字核对 + 几处小修正**。47 篇对照页的 2,843 个中英对照块逐块比对数字:两边对上的 5,000 余个,其余用两种查法(两边各自独有的数、只差一位的疑似抄错)筛出几十处逐条看过,全是时刻换算(`5 p.m.` → `17 点`)、万 / 亿换算、章节号和译者补充的图表数据,没有发现真正的数字错误。新增 `check_translation.py`(上述比对,可重复运行,有疑似时退出码为 1;它只查得出抄错一位这一类,代替不了人工对读)。英文栏的粗体配对挪到换行之前(先在原文的同一行内配对,再把换行变成 `<br>`),不会把上一行落单的星号和下一行配成一对;现有页面显示不变。「关于本站」补一句非官方声明(本站与斯坦福大学、课程团队没有隶属关系),版权说明写全到课程讲义、作业与录像 |
| 2026-12-09 | **讲义校对(续)+ 站外链接体检**。把讲义引用核对里剩下的「只差一页」和读图条目又逐条对了一遍原页,再改正 6 处:第 13 讲 BrowseComp 领域分布里政治类的题数(58 → 59),第 11 讲 RL 奖励曲线跌到的谷值,第 19 讲 GUM 校准曲线的两个读数,第 12 讲「全对样本占比」的读数,第 2 讲重复采样一页的样本数表述。另做了一次全站中文稿的文字体检(乱码字符、重复标点、括号引号配对、表格列数、叠词),改正第 17 讲一处误用的书名号和两个对照页里 3 处反了的引号。新增 `check_urls.py`:本站页面里的 94 个站外链接(课程官网、讲义、录像、代码仓库等)逐个请求,全部可达。`check_notes.py` 支持了「(p72、p76)」这种并列页码引用。**英文栏排版修正**:抽取时按字体转写的 `**粗体**`(17 个对照页共 274 处)此前在英文栏里原样显示成星号,现按粗体显示;作者名后的 `\*`、提示词里的 `\#` 这类转义反斜杠不再露出 |
| 2026-12-08 | **讲义逐项校对 + 质量检查脚本**。把 17 讲中文讲义里的数字逐个拿回讲义核对:带页码的 1,070 个数字直接对到所指页(图表里的数用文字识别补上文字层),没写页码的 2,600 多个按所在小节的页码范围核对;对不上的逐条看原页,改正 20 余处:表格里抄错的数(第 15 讲 Prometheus 相关系数表 2 格与长度控制对照表 1 格,第 18 讲 SWeeper 的补丁行数);读图读偏的数(第 1 讲弹窗截图的坐标,第 4 讲 BFCL 环形图的类别与条数,第 6 讲 Reflexion 曲线,第 9 讲 GEPA 在 IFBench 上的测试星标,第 18 讲 Commit0 的测试通过数);第 18 讲失败模式占比的类别对应;抄错的原文(第 13 讲 τ-bench 任务里的两个价格,第 18 讲 APPS 的引用列表条数、ProgramBench 截图的用时与花费);引偏的页码(第 2 讲一处);第 11 讲正文里误入的代码围栏导致的一段排版错乱。**新增两个发布前检查**:`check_notes.py`(上述核对,可重复运行)与 `check_labs.py`(每个实验拷到空目录跑两遍:输出逐字可复现、README 里贴的输出确实来自真实运行、脚本只用标准库;17 个实验全部通过,顺带改正第 3 讲 README 里过时的脚本行数)。构建末尾新增畸形外链检查与讲义正文三连反引号检查;《Towards a Science of Scaling Agent Systems》一页 6 处被排成坏链接的引文编号已修正,《Dense Passage Retrieval》英文栏一处乱码的作者名已更正 |
| 2026-12-08 | **中文讲义与配套实验:17 讲全部上线**。官网提供了讲义的 17 讲(第 1–13、15、17–19 讲;第 14 讲炉边谈话与第 16 讲 SWE-bench 嘉宾讲座官网只有录像、没有讲义),每讲新增一份据官方讲义逐页整理的中文讲义(第 3 讲为 3 千余字的样板,其余各讲 1.1 万–1.3 万字;逐节标注讲义页码,带知识体系树与自测题,凡本站补充的解释都以「本站补充」单独成段标出)和一个零依赖、可直接运行的 Python 实验(纯标准库,不下载模型、不联网、不需要 API Key,几秒出结果;实验里的「模型」是查表或规则模拟,各讲 README 都写明了哪些是模拟)。各讲实验的主题:第 1 讲 智能体循环、自洽性投票、多智能体辩论与可靠性统计;第 2 讲 温度与解码策略、交叉熵、因果掩码注意力、线性注意力;第 3 讲 分块、BM25 与 RRF 融合检索;第 4 讲 JSON Schema 校验、MCP 式工具调用、pass^k;第 5 讲 签名与结构化输出、状态图、活动重试、遥测;第 6 讲 工作流模式、ReAct、Reflexion、DAG 并行调度;第 7 讲 分层记忆、记忆检索打分、Mem0 更新动作;第 8 讲 编排拓扑的复杂度账本、留言板、任务台账、失败分类;第 9 讲 少样本选择、OPRO、MIPROv2、GRPO;第 10 讲 验证器混淆矩阵、解决率波动、奖励黑客的防线;第 11 讲 轨迹与损失掩码、验证器谱系、脚手架过拟合;第 12 讲 任务难度筛选、组归一化优势、去重;第 13 讲 胜率与 Elo、区分度、误差棒、古德哈特定律;第 15 讲 代码对量规评分器、位置偏差、冗长偏差、G-Eval;第 17 讲 STRIDE、提示注入防御、共谋博弈、思维链监控;第 18 讲 遗传编程、BLEU 与执行反馈、pass@k;第 19 讲 通用用户模型、何时开口、下一动作预测。讲义里的数字与页码均对照官方讲义核对,发布前另抽查了百余个,全部一致;图表上的曲线读数一律写「约」。 |
| 2026-12-08 | **公式转 LaTeX:47 个对照页全部完成 + 构建修正**。47 篇中英对照页里剩余的纯文本公式(约 3,200 处)逐条对照论文 PDF 转成 LaTeX——上下标、帽子、花体、分式的括号范围均照原文;式号写法统一为式末的 `(N)`;抽取压扁或原先转错的地方按论文更正(如 Toolformer 候选 API 调用的记号 `c_i^1, …, c_i^m`、OSWorld 的 POMDP 花体与黑板体 ℝ、Reflexion 的斜体 mem、DSPy 三个丢了下划线的标识符)。**构建修正**:① 正文里的美元金额可以写成 `\$109.0`——此前金额后面 200 字符内一出现公式,两个 `$` 就会被配成一条「公式」,把中间的整段文字都排成公式(WebShop 图 1 说明里出现过);全站近 80 处美元金额已统一转义,τ-bench 这类基准名保持纯文本。② 讲次页的「配套实验」卡片按行内 Markdown 渲染,此前反引号和公式会原样露出。③ CoALA 等页中文栏里被 `$` 包住的半句条件改为普通文字。构建末尾的公式检查现为 75 页 / 6,507 处,解析失败 0;全站页面上不再有被排成公式的金额,也不再有只占半宽的显示公式。 |
| 2026-12-07 | **官网清单 55 条可翻译材料全部完成(100%);公式版式系统整治**。《Towards a Science of Scaling Agent Systems》上线逐段对照(100 个对照段):全文记号按课程 PDF 原件逐式核对后转成 LaTeX(β 带帽与否、轨迹记号、复杂度的大 O 记法等均照原文),式 (1) 按论文的 6 行对齐排版,配 6 张插图——新增 `render_figures.py`,直接从课程 PDF 按整图渲染,不再依赖 arXiv HTML 版(该版与课程指定版本不一致)。Generative Agents、Validators、PrivacyLens、DeepSeekMath 四页英文栏里的 Unicode 数学字符改为 LaTeX。**版式修复**:段中的显示公式此前会把中文栏的公式挤到英文栏下面(涉及 9 页)——构建时改为逐项合并中英内容:文字对文字左右对照,公式居中独占一行,两栏只差 `\text{…}` 译文的排成「中英公式对照」;4 条超宽公式按论文的多行排版断行(GRPO 目标函数排成三行,并把误写的圆括号按论文更正为方括号);略宽于版心的公式自动略微缩小;窄栏里的长网址不再把页面撑出横向滚动;目录里标题的 `&` 不再双重转义;样式 / 脚本引用带内容版本号。构建末尾的公式检查现为 28 页 / 2,758 处、解析失败 0。另收录 Lecture 19(Proactive Agents)录像(累计 19 场);源码镜像补入 12 篇论文的逐段译文源(`source/extracted/batch2/`),生成工具加了覆盖保护(对照页被直接改过时拒绝重新生成) |
| 2026-12-04 | **新增 2 篇全译对照 + 4 篇博客全文中译;公式渲染根治**。《DeepSeekMath》(GRPO)与《Terminal-Bench》上线逐段对照;Weng《LLM Powered Autonomous Agents》、LangChain《Context Engineering》、Arena《HarnessTax》与 LangGraph 概览四篇上线全文中译——官网清单的 55 条可翻译材料已完成 54 条(98%),只剩《Towards a Science of Scaling Agent Systems》在整理公式记号。**修复**:公式改由构建统一判定、浏览器端只渲染已标记的公式,构建末尾新增全站公式逐条试渲染——此前 5 个页面里的美元金额(如 `$1.33 vs $0.67`)被误渲染成公式乱码、讲义公式丢失 `\{` 花括号、英文栏公式里的 `<` 被双重转义,一并解决。第三讲实验页补充实测:语义检索与 BM25 各漏一题、RRF 融合后 Hit@3 从 0.83 升到 1.00。工具:`extract_figures.py` 支持相对图片地址并保护 arXiv 版插图;`arxiv_figures.py` 优先用清单登记的 arXiv 链接 |
| 2026-12-04 | **首页改为以讲次为中心;第三讲做成「完整学习单元」样板**。首页顶部的课程讲次表移到最前面(讲义、录像、读本数一目了然,不再需要向下滚很久),统计口径改为「可翻译材料完成率」(48 / 55 = 87%,项目网站不计入分母,翻译中的条目不含项目网站)。讲次页面新增官方录像内嵌播放;**中文讲义**(`source/content/lectures/<key>.md`)与**配套代码实验**(`source/labs/<key>/`)的挂载机制——第三讲(RAG)作为样板:据官方 63 页讲义逐页整理的中文讲义(含知识体系、自测题)+ 零依赖可运行的 `rag_mini.py`(分块 / BM25 / RRF / Hit@k、MRR@k、Recall@k)。**新增 3 篇全译对照**:《Reflexion》(39 对照段)、《CodeAct》(52)、《CoALA》(104) |
| 2026-12-04 | **讲次页面、全文搜索与深色模式**
| 2026-12-03 | **构建脚本改为从官网数据源推导**
| 2026-12-03 | **阅读清单与官网全面对齐**(逐条核对,官网现共 57 条):新增 18 条开课后加入的材料(12 篇论文 + 4 篇博客/文档 + 2 个项目网站),先列原文链接与原件镜像;Data Flywheels、How to Build Good LM Benchmarks 两篇确认为官网在册,「已下架」调整为 10 篇;《Building Effective Agents》按官网移到 Lecture 6。去掉「必读/推荐/补充」重要度徽章,改为「官网清单 / 官网新增 / 官网已下架」清单状态;各讲内部按官网顺序排列;导读里的周次写法统一改为讲次主题。收录 Lecture 18、19 slides 与 Lecture 17 录像(累计 17 讲 / 17 场);勘误 HW2 发布日为 11/1、截止日为 11/23。**修复构建缺陷**:OSWorld、PrivacyLens、Claude Code 最佳实践三个阅读页此前正文被截断(front matter 解析问题),已恢复全文。新增 `sync_official.py` 对账脚本与 `official_list.json` 快照;源码镜像与构建脚本逐字节同步 |
| 2026-11-30 | 勘误:L11/L12 视频此前各错配到下一讲,已按官网日期修正;L15、L17 上课日期更正为 11/11、11/18。新增 L13、L15 视频与吴恩达炉边谈话录像(累计 15 场);新增 HW2 学生提交评测任务集(104 个)入口 |
| 2026-11-27 | Lecture 11–12 视频上线(累计 12 讲) |
| 2026-11-23 | Lecture 10(Terminal-Bench 嘉宾讲座)视频上线(累计 10 讲) |
| 2026-11-20 | 同步收录 Lecture 17(Safety and Risks)slides;Lecture 8–9 视频上线(累计 9 讲) |
| 2026-11-16 | Lecture 5–7 视频上线(累计 7 讲) |
| 2026-11-14 | 原文图表大升级:接入 arXiv HTML 版抓取,矢量图+原始图注入库(405 张/覆盖更全) |
| 2026-11-13 | Lecture 4(Tool Use)视频上线;README 与站内介绍全面同步视频/讲义现状 |
| 2026-11-12 | 同步收录 Lecture 15(LLM-as-Judge,11/9,官网跳过 14 号)slides;Lecture 3(RAG)视频上线 |
| 2026-11-11 | 官方录像开始放出:L1/L2 视频上线,讲义板块新增「视频」列;新增「原文图表」:阅读页自动嵌入 291 张原始插图(#1);修复 Lecture 10 编号误会说明(#2) |
| 2026-11-09 | 同步收录 Lecture 11–13(数据/数据选择/评测基础)slides;镜像 HW2《Building an Evaluation Task》讲义与完整仓库,附中文概览;Pages 部署切换为经典分支模式(不依赖 Actions,零费用) |
| 2026-11-02 | 勘误:Lecture 10 实为 10/26 嘉宾讲座(Terminal-Bench & Harbor)slides;新增 Lecture 11(What Data Do Agents Need?, 10/28) |
| 2026-10-28 | 同步收录当时误标的 Lecture 10 slides(实为嘉宾讲座);镜像 Paper Video 作业说明 PDF;HW1 当日截止 |
| 2026-10-26 | 镜像 Lecture 5 官方跟练代码仓库(lecture5-frameworks);HW2 发布日,持续关注 |
| 2026-10-22 | 同步收录 Lecture 9(Optimization)slides |
| 2026-10-20 | 同步收录 Lecture 8(Multi-Agent Systems)slides;重要日期表补充 10/26 嘉宾讲座(Terminal-Bench 作者团队) |
| 2026-10-15 | 同步收录 Lecture 7(Memory Architectures)slides |
| 2026-10-13 | 同步收录 Lecture 4–6 slides;新增「课程作业」板块:HW1 作业讲义 PDF 与完整 starter 仓库 zip 均已镜像,附中文作业概览 |
| 2026-10-03 | 同步收录 Lecture 3(RAG)slides;讲义链接切换为官网 stanford.edu 直链 |
| 2026-09-29 | 新增「课程讲义」板块,同步收录 Lecture 1–2 slides;仓库完整化:源码入仓、README/LICENSE/CI/贡献指南 |
| 2026-09-28 | 🎉 35/35 论文逐段全译对照全部完成(2,035 对照段) |
| 2026-09-26 | 宽屏改版;新增 12 主题大类目录与材料总目录筛选;KaTeX 公式渲染 |
| 2026-09-21 | 上线 GitHub Pages,绑定自定义域名 cs.xuyili.com |
| 2026-09-14 | 抓取课程全部 49 篇材料,确定翻译体例,项目启动 |

---

<details>
<summary><b>English TL;DR</b></summary>

Unofficial Chinese study site for Stanford CS 329Z *Engineering AI Agents* (Fall 2026). All 49 materials from the pre-course reading list are translated into Chinese, plus newly added papers as they are finished: **47 papers fully translated paragraph-by-paragraph with side-by-side English/Chinese alignment** (2,843 aligned pairs), 18 blogs/specs fully translated, plus lecture slides mirrored as they are released and a page per lecture (embedded video, slides, reading list). As a pilot, Lecture 3 (RAG) is a complete learning unit: Chinese lecture notes written from the official slides plus a zero-dependency runnable Python lab with measured results for lexical, semantic and fused retrieval. The site tracks the official syllabus — schedule, reading list and deadlines derive from the official course repository's structured data: as of 2026-12-07 the official list has 57 entries — all 55 translatable items have Chinese versions (100%), the other 2 are project sites listed as links, and 10 earlier materials that the official site no longer lists (kept for reference). Full-text search (Pagefind, loaded on demand) and a dark mode are built in; every build compiles all formulas on the site with KaTeX as a release check (currently 2,758 formulas, all valid). Zero-framework Python static site generator. Live at **https://cs.xuyili.com**. Original content belongs to its authors; translations are for personal study only.

</details>
