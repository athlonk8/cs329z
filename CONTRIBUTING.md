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

其中 12 篇(`source/extracted/batch2/` 里有对应 `.zh.json` 的)是由译文源文件**生成**出来的:`make_bilingual.py` 读 `<slug>.zh.json`(逐段中文)+ `<slug>.meta.json`(导读 / 译注 / 要点)拼成 md。这几篇要改译文,最省事的是直接改 `.zh.json` / `.meta.json`,再运行 `python3 make_bilingual.py <slug 关键词>` 重新生成。直接改 md 也可以,但生成工具会发现「md 在上次生成之后被改过」并拒绝覆盖(免得把改动冲掉)——这时先把改动写回源文件,确实要覆盖再加 `--force`。

### 翻译守则

- **术语对照**(常见约定,保持一致):
  - agent → 智能体;benchmark → 基准(测试)
  - tool use → 工具调用;prompt → 提示(词);in-context learning → 上下文学习
  - 首次出现的专有名词、系统名、数据集名保留英文(如 ReAct、SWE-bench、DSPy)
- **数字、模型名、引用标记**(如 [12]、Figure 3)**与原文严格一致**
- **公式不翻译**,保持 LaTeX 原样:一律写成 `$…$` / `$$…$$`,不要用 Unicode 数学斜体字符(𝑅、𝛽 这类从 PDF 复制出来的往往是坏的,上下标和空格都丢了)。`::: en` 块里也一样——英文栏是纯文本 + LaTeX,不能写 Markdown / HTML;需要逐行排列的示例块用 `⏎` 表示换行。正文里的美元金额写成 `\$1.33`(反斜杠只是转义,页面上仍显示 `$`):不转义的话,金额后面 200 字符内一旦出现公式,两个 `$` 会被错配成一条公式,把中间的文字都排成公式
- **显示公式(`$$…$$`)的排法由构建决定,不用手工对齐**:英文块里带显示公式时,`build.py` 会把它和后面的中文内容按「文字段 / 显示公式」逐项合并——文字对文字仍排成左右对照,公式对公式居中独占一行(两栏完全相同的共用一条;只差 `\text{…}` 里译文的上下排成「中英公式对照」)。所以写的时候让两栏的公式出现在对应位置、TeX 写得一致即可。公式后面紧接的那段文字不要以句号开头(显示公式后不加标点)。一行放不下的长公式按论文的多行排版写成 `\begin{aligned}…\\…\end{aligned}`,断行位置照原文;只比版心宽一点的公式页面会自动略微缩小,不用管
- 长句优先拆分,不为通顺牺牲准确性,也不为准确牺牲可读性

### 构建与验证

```bash
cd source
pip install -r ../requirements.txt
python3 build.py                    # 构建到 source/site/
python3 -m http.server -d site 8329 # 本地预览 http://127.0.0.1:8329
```

构建末尾会调用 Pagefind 重建全文搜索索引 `pagefind/`:需要 Node(在 `source/` 下执行 `npm ci`,只装 pagefind 一个包);没有 Node 时构建照常完成,只是索引保持旧样。

构建最后会把全站公式逐条用 KaTeX 试渲染(`katex_check.mjs`,需要 Node):有解析失败的公式会逐条列出——多半是 LaTeX 写错或 `$` 没有成对,请修正后再提交。同一处还会检查产物里的畸形外链(多半是引文编号紧贴括号被当成了链接)和讲义正文里误入的三连反引号。

改动了讲义或配套实验,再跑两个检查脚本(都在 `source/` 下):

```bash
python3 check_notes.py [--sections]   # 讲义里带页码的数字逐个回到讲义 PDF 上核对;--sections 连没写页码的句子也按小节页码范围核(需要 poppler 的 pdftotext)
python3 check_labs.py                 # 每个实验拷到空目录跑两遍:输出逐字可复现、README 里贴的输出属实、脚本只用标准库
python3 check_urls.py site            # 构建后跑:本站页面里的站外链接逐个请求一遍(需联网;403 / 429 多半是对方反爬,要用浏览器确认)
python3 check_translation.py         # 对照页中英数字一致性:英文块和中文段里的数字逐块比对,报出疑似抄错一位的
```

改了对照页的译文,跑 `python3 check_translation.py <文件关键词>` 只查那一篇。它只能发现「抄错一位」的数,整段漏掉的数和差得远的错数发现不了,数字还是要在翻译时对着原文核。

`check_notes.py` 报出来的条目需要对照原页人工判断:读图得到的数和讲义自己算出来的数,文字层里本来就没有,不是错;页码引偏、数字抄错才是。

确认改动渲染正常后提交 PR。

### 新增一篇论文的全译对照(维护者流程)

课表、阅读清单与截止日期都来自官网仓库的结构化数据,`build.py` 不再手写这些;新增论文的流程是:

1. `python3 source/sync_official.py` 对账,确认官网新增了哪篇;`--write` 把官网数据写入快照 `source/data/upstream.json`,并在 `source/new_readings.json` 补上该条的标题与简介
2. 原 PDF 放入 `originals/`(路径与 `new_readings.json` 的 `file` 一致);在 `source/split_paragraphs.py` 的 `BATCH2` 列表加上文件名(不含 `.pdf`),运行 `python3 source/split_paragraphs.py <slug 关键词>` 按版式切成段落(`source/extracted/batch2/<slug>.paras.json`)
3. 逐段翻译,写成 `<slug>.zh.json`(每个段落一条中文;提取噪声用 `en` 给出核对过的原文、`skip` 跳过非正文碎片)和 `<slug>.meta.json`(标签 / 导读 / 译注 / 要点速览 / 简介)
4. `python3 source/make_bilingual.py <slug 关键词>`:每一段都有着落才会写出 `source/content/bilingual/<slug>.md` 并登记 manifest(md 在上次生成后被直接改过时会拒绝覆盖,见上文);插图用 `python3 source/render_figures.py <slug 关键词>`——按课程 PDF 整图渲染到 `figures/<slug>/figNN.png` 并带图注,先 `--out <目录>` 试渲染、逐张目检后再正式输出;网页 / arXiv HTML 版的材料用 `extract_figures.py`、`arxiv_figures.py`
5. 博客 / 文档类全文中译不逐段对照:直接写 `source/content/<slug>.md`(含「导读 / 全文中译 / 要点速览」),再 `python3 source/make_bilingual.py --blog <slug 关键词>` 校验并登记

### 给某一讲写中文讲义 / 配套实验

- 讲义:`source/content/lectures/<key>.md`(`<key>` 为 `lecture01` 这样的讲义文件名,或 `guest-11-16` 这样的活动键),用 Markdown 写;构建时自动渲染进该讲的页面,有公式的会自动加载 KaTeX
- 实验:`source/labs/<key>/README.md`(说明页,第一个标题和第一段会显示在讲次页面的实验卡片上)+ 脚本文件,构建时拷贝到 `labs/<key>/` 并生成说明页。脚本尽量零依赖、不需要 API Key 即可运行
- **内容必须有据**:讲义只整理官方讲义已有的内容,标注页码(如 p12–13),以原讲义为准;凡本站补充的解释,明确标注「本站补充」。数字、公式、引用要能对应到讲义原文,不确定的不写。表格和紧跟在「结果(p51)」后面的数字也会被 `check_notes.py` 拿去核对,写完跑一遍
- **示意图**:讲义里这样引用——

  ```markdown
  ::: diagram <文件名>
  图注(行内 Markdown,写明对应的讲义页码)
  :::
  ```

  图是 `source/diagrams/<文件名>.svg`,由 `python3 source/make_diagrams.py [文件名]` 生成:布局用 Python 写(盒子、箭头、菱形、分组框都有现成函数,盒子宽度按文字自适应),不要手改 SVG。17 讲每讲 3 张,分属不同的小节,插在所图解的那一节文字之后;图名用「讲次_名字」(如 `l03_rag_pipeline`),生成脚本里每讲一个小节,新图加进对应的小节。生成时会顺带做一遍几何检查:箭头的三角头不许伸进盒子——两个盒子贴得近、放不下 9 像素的箭头头部时,`arrow()` 会自动换成小号箭头,连小号都放不下(间隙不到 5 像素)就把盒子挪开;文字不许超出画布、互相重叠、压在盒子上(特意写在盒子里的说明用 `inside=` 标明);连线不许穿过没垫底的文字。有问题会列出来并以非零状态退出。图里只用脚本约定的 class,颜色由样式表统一给,深色模式自动换色。画完跑 `python3 source/make_diagrams.py --preview`,用本地预览服务器打开 `.diagram_preview_light.html` 和 `.diagram_preview_dark.html`,在浅色、深色下各看一遍,再跑一遍 `python3 source/build.py` 看图在讲义里的实际效果。图只画讲义里已有的内容,标注「本站绘制」,页码写进图注
- **两级实验**:每个实验默认是 Level 1——零依赖、离线、输出可复现;可以再加一个选做的 Level 2(脚本名以 `_llm.py` 结尾),让真模型来做同一件事。Level 2 脚本要守同一个约定:不设环境变量时,连脚本自带的本地假接口(127.0.0.1 的临时端口),不出网、输出可复现;设置了 `CS329Z_BASE_URL`、`CS329Z_API_KEY`(可省)、`CS329Z_MODEL` 之后,才连真实的 OpenAI 兼容接口。README 里两个脚本各配一个「…输出…」小节,`check_labs.py` 按小节前面最近的 `python3` 命令,把输出块对到脚本上
- 实验写完跑 `python3 check_labs.py`:README「运行输出」里贴的行要逐字来自真实输出(省略处用 `...` 或 `……` 另起一行表示),「一个 N 行的脚本」的行数要属实,顶格的 `import` 只能是标准库(可选依赖放进函数或 `try` 里)

## 同步新讲义 / 新材料

课程官网会随进度放出讲义和作业:

1. `python3 source/sync_official.py` 会列出需要补的东西:新挂的 slides(给出下载地址)、没有中文标题的新讲次、新的截止日期
2. 下载 PDF 放入仓库根目录 `slides/`(文件名与官网一致,如 `lectureNN.pdf`);若该讲在 `source/build.py` 的 `LECTURE_ZH` 里没有中文标题,补一行
3. 新讲次还需要中文标题与中文简介:`source/build.py` 的 `LECTURE_ZH`(或 `VIDEO_ZH`),以及 `source/data/lecture_intro_zh.json`(官网英文简介的译文,讲次页面用)
4. `python3 source/sync_official.py --write` 更新快照,重新构建并推送,线上自动部署;顺手跑一次 `python3 source/check_urls.py .`(在仓库根目录,检查已部署页面里的官网链接都还打得开)
5. 新录像,或课程团队给录像补了章节:`python3 source/sync_videos.py` 列出章节的差异(只读公开的视频简介,不用登录),`--write` 写入 `source/data/video_chapters.json`;再到 `source/data/video_chapters_zh.json` 给该录像按顺序补上中文标题(条数对不上时,页面上先显示英文原标题),重新构建。`sync_videos.py` 同时会查每个录像有没有开放嵌入(YouTube 的公开接口,记在 `embed` 字段):上传者关闭了嵌入的录像,页面自动改为说明卡片、不放播放器

## 其他

- 新功能想法、网站问题、合作意向都欢迎开 Issue 讨论
- 保持友善,对事不对人 🤝
