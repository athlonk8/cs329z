<div align="center">

# Stanford CS 329Z · Engineering AI Agents 中文学习站

**斯坦福 2026 秋季《AI 智能体工程》课程 · 全部阅读材料逐段中英对照全译**

[![Website](https://img.shields.io/website?down_color=red&down_message=down&up_color=green&up_message=online&url=https%3A%2F%2Fcs.xuyili.com)](https://cs.xuyili.com)
[![License](https://img.shields.io/badge/license-MIT-green.svg)](LICENSE)
[![PRs Welcome](https://img.shields.io/badge/PRs-welcome-brightgreen.svg)](CONTRIBUTING.md)

**[📖 在线阅读 cs.xuyili.com](https://cs.xuyili.com)** · [课程官网](https://cs329z.stanford.edu/) · [材料总目录](https://cs.xuyili.com/materials.html) · [更新日志](#-更新日志)

</div>

---

## 这是什么

**Stanford CS 329Z《Engineering AI Agents》** 是斯坦福 2026 年秋季开设的研究生课程(授课:Diyi Yang、Michael Ryan 等,Stanford NLP Group),从 ReAct、RAG、MCP、记忆系统、多智能体,一路讲到测试时计算、数据工程、评测、安全与编程智能体——恰好是当前 AI 工程方向最抢手的一套能力栈,开课消息公布后在社区引发了大量关注。

本仓库是这个课程的**非官方中文学习站**:把课程公开的全部阅读材料翻译成中文,做成可在线阅读的静态网站,**完全免费、无广告、无追踪**。

| 收录内容 | 数量 | 形式 |
|---|---|---|
| 课程必读/推荐论文 | **35 篇全部完成逐段中英对照全译** | 每段英文原文 + 中文全译左右分栏,共 **2,035** 个对照段、约 **45 万** 中文字 |
| 工程博客 / 规范文档 | 14 篇 | 全文中译(含 MCP 规范、Anthropic 工程博客等) |
| 背景解读 | 1 篇 | 全文中译(CS329A 免费公开课程背景长文) |
| 课程讲义 slides | 持续同步 | 官网每放出一讲即收录 PDF 原件(已收录 15 讲(L1–13、L15、L17;官网编号跳过 14/16 号,含嘉宾讲座));HW1/HW2 讲义与完整仓库均已镜像 |
| 课程视频 | 逐讲放出中 | 官方录像已上线 15 场(正课 Lecture 1–13、L15 及两场嘉宾/座谈),链接见首页「课程讲义」视频列(YouTube 渠道) |
| PDF / HTML 原件 | 49 篇全部收录 | `originals/` 目录,在线可读 |

> 35 篇论文的**全文逐段对照**全部完成——不是摘要式"精读笔记",是从 Abstract 到 Conclusion(多数含实质附录)的完整翻译,参考文献列表保留原文。

## 网站长什么样

<p align="center">
  <img src="docs/screenshots/home.png" alt="首页:课程表按 12 个主题大类组织" width="820">
</p>

<p align="center">
  <img src="docs/screenshots/bilingual.png" alt="论文页:英文原文/中文全译左右对照" width="400">
  <img src="docs/screenshots/lectures.png" alt="课程讲义板块:同步收录官网 slides PDF" width="400">
</p>

- **左右对照** —— 宽屏(≥1240px)下每段英文原文居左、中文全译居右;一键切换"仅看中文"
- **公式排版** —— 本地 KaTeX 渲染全部 LaTeX 公式,零外部依赖
- **主题导航** —— 49 篇材料按 12 个主题大类归类,支持按类型/重要度筛选、全文搜索
- **重要度徽章** —— 必读 / 推荐 / 补充(编者依据课程大纲判断)
- **讲义同步** —— 官网放出的 Lecture slides 同步收录,PDF 直连无需科学上网访问 Google Drive

## 快速开始

**在线阅读(推荐)**:<https://cs.xuyili.com>

**本地构建**(纯 Python,仅依赖一个库):

```bash
git clone https://github.com/athlonk8/cs329z.git
cd cs329z/source
pip install -r ../requirements.txt   # 只有 markdown 一个依赖
python3 build.py                     # 构建完整站点到 source/site/
python3 -m http.server -d site 8329  # 打开 http://127.0.0.1:8329
```

仓库根目录本身就是**已构建好的站点**(GitHub Pages 直接部署它),`source/` 是它的完整源码——fresh clone 开箱即可构建。

## 项目结构

```
.
├── index.html / materials.html   # 已构建站点(GitHub Pages 部署的就是仓库根目录)
├── reading/                      # 50 个阅读页面(HTML)
├── originals/                    # 课程官方 49 篇 PDF/HTML 原件(约 150MB)
├── slides/                       # 官网放出的课程讲义 PDF(随课程进度同步)
├── assets/                       # 样式 / 脚本 / 搜索索引 / 本地 KaTeX
├── source/                       # ★ 全部源码
│   ├── build.py                  #   静态站点生成器(纯 Python + markdown 库,无框架)
│   ├── content/                  #   全部译文 Markdown
│   │   ├── bilingual/            #     35 篇论文的全译对照源(::: en 块 + 中文段落)
│   │   └── extras/               #     背景阅读
│   ├── assets/                   #   style.css / site.js / KaTeX 本地副本
│   └── extracted/manifest.json   #   材料清单元数据(标题/作者/讲次/分类)
├── docs/screenshots/             # README 用截图
└── .github/                      # Pages 自动部署工作流 + Issue/PR 模板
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

`build.py` 把每个 `::: en` 块与紧随的中文段落配对渲染成左右分栏;`$$…$$` 公式经占位符保护后交给 KaTeX。详见 [CONTRIBUTING.md](CONTRIBUTING.md)。

## 内容时效与同步策略

- 阅读材料下载于 **2026-09-14**(开课前),覆盖课程大纲公布的全部 49 篇
- 课程 **9/23 开课**,官网随进度放出讲义与作业 → 本站同步收录(现为 15 讲(L1–13、L15、L17),HW2 今日(11/20)截止)
- **HW1 将于 10/5 发布**、HW2 于 10/26 发布,公开后跟进收录
- 课程**视频逐讲公开中**:已上线 15 场(YouTube 官方渠道,含 Terminal-Bench 嘉宾讲座与吴恩达炉边谈话);看视频搭配本站中译阅读材料,学习闭环完整

## 如何贡献

- 🐛 **发现错译/建议** —— 直接 [提 Issue](https://github.com/athlonk8/cs329z/issues/new/choose)(有现成模板,填链接和修改建议即可)
- ✏️ **修改译文** —— 编辑 `source/content/` 下对应 Markdown,欢迎 PR,流程见 [CONTRIBUTING.md](CONTRIBUTING.md)
- ⭐ **点亮 Star** —— 让更多需要的人看到它,是对几十万字翻译工作最好的肯定

## 版权与许可

- **本仓库代码**(站点生成器、样式、脚本)以 [MIT License](LICENSE) 开源
- **原文版权归原作者及机构所有**;译文为 AI 辅助 + 人工校对,仅供个人学习研究使用,请勿商用
- 讲义 slides 版权归 Stanford 所有,本站镜像仅为便于国内访问;如有异议请联系删除
- 本项目与 Stanford University 无隶属关系,为爱好者自发维护的学习资源

## 📅 更新日志

| 日期 | 内容 |
|---|---|
| 2026-11-30 | 勘误:L11/L12 视频此前各错配到下一讲,已按官网日期修正;L15、L17 上课日期更正为 11/11、11/18。新增 L13、L15 视频与吴恩达炉边谈话录像(累计 15 场);新增 HW2 学生提交评测任务集(104 个)入口 |
| 2026-11-27 | Lecture 11–12 视频上线(累计 12 讲) |
| 2026-11-23 | Lecture 10(Terminal-Bench 嘉宾讲座)视频上线(累计 10 讲) |
| 2026-11-20 | 同步收录 Lecture 17(Safety and Risks)slides;Lecture 8–9 视频上线(累计 9 讲);HW2 今日截止 |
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

Unofficial Chinese study site for Stanford CS 329Z *Engineering AI Agents* (Fall 2026). All 49 course reading materials translated into Chinese: **35 papers fully translated paragraph-by-paragraph with side-by-side English/Chinese alignment** (2,035 aligned pairs), 14 blogs/specs fully translated, plus lecture slides mirrored as they are released. Zero-dependency Python static site generator. Live at **https://cs.xuyili.com**. Original content belongs to its authors; translations are for personal study only.

</details>
