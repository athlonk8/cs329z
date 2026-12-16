> 本页由本站根据官方讲义 `lecture18.pdf`(共 84 页,2026-11-30,Diyi Yang、Michael Ryan、John Yang 主讲)整理,页码均指该 PDF;原讲义与录像版权归原作者所有,以原讲义为准。凡本站补充的解释,均标注「本站补充」。

## 学习目标

讲义开篇的路线图(p2)把整讲分成五段:「什么才算一个编码/软件工程智能体」(5 分钟)、「会写代码的机器:一段简史」(10 分钟)、「会写代码的语言模型:评测第一部分」(30 分钟)、「会写代码的语言模型:智能体」(30 分钟)、「会写代码的语言模型:评测第二部分」(5 分钟)。整讲的 tl;dr 是:**在研究语境里把「编码智能体」这个说法形式化,然后沿着「评测」与「智能体设计」如何互相推动这条线,一路讲到今天的 LM 编码系统**(p2)。评测被刻意拆成两半夹住中间的「智能体」一节:先看评测怎么从文本相似度演进到基于执行的评测(p26–50),再看评测推动出的脚手架设计(p51–73),最后回到评测本身,看它如何与模型能力共生演化(p74–82)。

## 一、什么是编码智能体(p3–11)

p3 是本讲第一节的主题页。讲义先用一页广告牌照片点出现状(p4):OpenHands、Claude Code、Codex、Cursor、Devin、Factory、Muse Code、Antigravity、GitHub Copilot、xAI Grok Code——编码智能体的广告已经铺天盖地,照片里 Devin 的广告牌写着「It's time to be ambitious」,Claude 写着「Question your questions」,Factory 写着「Agents write code. Droids ship software.」。广告归广告,研究上需要一个可操作的定义,于是讲义分三步把它形式化:先回顾 ReAct,再把它特化到终端环境,最后说明怎么评测。

**本站补充**:SWE 是软件工程(Software Engineering)的缩写,所以 SWE-agent、SWE-bench 就是「软件工程智能体」「软件工程基准」。

### 1.1 出发点:ReAct(p5–6)

讲义提醒读者回忆之前讲过的 **ReAct**(Yao et al., 2023)——最重要、最广为人知的智能体设计模式之一(p5)。幻灯片上放了一张经典轨迹,问题问的是「除了 Apple Remote,还有什么设备能控制 Apple Remote 最初配套的那个程序?」。模型交替输出 Thought(想什么)、Act(做什么)、Observation(环境返回什么):第 1 轮 Thought 说「我需要搜 Apple Remote,找到它最初配套的程序」,Act 是 `Search[Apple Remote]`,Observation 返回这是 Apple 2005 年 10 月推出、用于控制 Front Row 媒体中心程序的遥控器;第 2 轮接着搜「Front Row」,Act 2 是 `Search[Front Row]`,但返回的是 'Front Row Seat to Earth'、'Front Row Motorsports'、'Front Row (software)' 这样一串不相关的结果;第 3 轮模型意识到要加限定词,改搜 `Search[Front Row (software)]`,拿到正文;第 4 轮 Thought 推理出「Front Row 由 Apple Remote 或键盘功能键控制,所以答案是键盘功能键」,Act 是 `Finish[keyboard function keys]`,任务结束。这条轨迹展示的正是 ReAct 的两个关键点:推理和行动交织,以及**观察失败后调整下一步动作**(换个搜索词再来)。

ReAct 引入的是一个**提示范式**:让语言模型通过「动作—观察」循环(action–observation loop)与环境交互(p6)。幻灯片的图示出自 CoALA(Sumers et al., 2023):语言智能体拿到 Observations,产出 Actions,作用于 Environment,环境再把新的观察喂回来——一个闭环。

### 1.2 形式化定义:环境是终端,动作空间是 bash(p7–8)

讲义给出全文的核心定义(p7):**「编码智能体」是 ReAct 设置的一个具体实例化——环境(environment)是终端(terminal),动作空间(action space)是 bash 代码**。幻灯片引用了 SWE-agent 的架构图(Yang et al., 2024):语言模型智能体通过一个**智能体—计算机接口**(Agent–Computer Interface,ACI)与计算机交互。ACI 由两部分组成:一是「对 LM 友好的命令」,包括导航仓库、搜索文件、查看文件、编辑行;二是「对 LM 友好的环境反馈」,把计算机的输出整理成模型好读的形式。计算机那一侧是终端加文件系统(图中画着 sklearn/、examples/、README.rst)。这个接口不是可有可无的装饰——第六节会看到,接口怎么设计直接决定成败。

定义了任务,还要定义评测。讲义说(p8):**编码智能体在「可以在终端里完成的任务」上评测**,比如修复一个 GitHub issue,或者从零写出一个代码库(vibecoding)。幻灯片再次引用 SWE-bench 的图(Jimenez et al., 2023),这次把三个框的细节都画了出来:左侧是任务输入——一个 issue(「GBDT 因 warm start 导致数据泄露……这是关于非直方图版本的问题」)和一个代码库快照(sklearn/、examples/、README.rst、reqs.txt、setup.cfg、setup.py);中间是语言模型产出的 Generated PR,改动 +20 −12 行,涉及 gradient_boosting.py、helper.py、utils;右侧是判定成败的单元测试表,列出每个测试在补丁前(Pre PR)和补丁后(Post PR)的状态:`join_struct_col`、`vstack_struct_col`、`dstack_struct_col` 三个测试从失败变通过,`matrix_transform`、`euclidean_diff` 两个本来通过的测试保持通过。SWE-bench 从真实世界的 Python 仓库取材,把 GitHub issue 和解决它们的已合并 pull request 配对得到任务实例;模型拿到 issue 文本和代码库快照,生成补丁(patch),再运行仓库里的真实单元测试来判定。

**本站补充**:vibecoding 大致指「不太细看代码、凭模型的产出把整个代码库从零生成出来」的用法;讲义把它当作终端任务的另一个例子提了一句。

### 1.3 循环长什么样(p9–11)

接下来三页用同一个产品截图把这个循环实际跑起来的样子展示出来(p9–11,截图出自 ProgramBench,Yang 2026):**智能体写代码,然后通过 CLI 收到执行代码的标准输出;代码还可能改变环境状态;然后重复**。三张截图分别是同一条轨迹的第 1、2、3 步:

- 第 1 步(用时 00:00:00,花费 0.02 美元):智能体说「我先探索一下工作区」,执行 `ls -la`,看到根目录里有一个 1,789,520 字节的 `executable`,还有 LICENSE、README.md、assets/ 等文件;
- 第 2 步(用时 00:00:02,花费 0.01 美元):执行 `cat README.md; ls -la assets; head -30 LICENSE`,得知这是一个找 ZIP 压缩包密码的工具 zip-password-finder,支持 ZipCrypto 与 AES 加密的压缩包、字典攻击(词典文件一行一个词)和可配置字符集与密码长度范围的暴力破解,还有多线程加速;
- 第 3 步(用时 00:00:04,花费 0.02 美元):执行三组探查——`./executable --help`、`./executable -V` 和不带参数直接 `./executable`,每组后面都接一个 `echo`,把上一条命令的返回码打印出来——从而查看到程序的用法说明(选项 `--inputFile`、`--workers`、`--passwordDictionary`、`--charset`、`--charsetFile`、`--minPasswordLen` 等)。

把每条命令的返回码(RC)一并打印出来,正是「环境反馈」的一部分:模型不仅看到帮助文本,还知道哪些调用是成功的。这三页同时把「动作改变环境」演了出来——后面的步骤建立在前面命令留下的知识之上。

::: diagram l18_agent_terminal_loop
**图 18-1 编码智能体:环境是终端,动作空间是 bash(p5–11)。** 左边是核心定义(p7):LM 智能体隔着智能体—计算机接口 ACI 驱动终端和文件系统,动作向下、观察向上;右边是这个循环跑起来的四步 —— 写代码、CLI 执行、收回标准输出和返回码、环境状态改变,然后重复;怎么评见底部一行。
:::

## 二、会写代码的机器:一段简史(p12–20)

p12 是这一节的主题页,副标题写着「or, 'AI coding before it was called AI coding'」——在「AI 编程」这个词出现之前,机器就已经在写代码了。p13 用一张时间线图概括全节:编程系统从**符号式综合**演化到**神经代码生成**,图上按「给机器的规范怎么写」分四层,自下而上依次是:

| 层 | 给机器什么 | 代表系统(讲义 p13) |
|---|---|---|
| Code | 你写出怎么做 | FORTRAN(Backus),1960 |
| Formal spec | 你证明出是什么 | Green(Waldinger & Lee)、Manna & Waldinger、KIDS(Kestrel)、Sketch |
| Examples & tests | 你展示是什么 | Summers 的 LISP 程序构造、遗传编程(Koza)、GenProg(修复)、FlashFill、DeepCoder、RobustFill |
| Natural language | 你说是是什么 | 「Code is natural」(Hindle et al. 2012)、Hearthstone(Ling et al.)、Spider、CoNaLa、APPS,以及 2021 年的 HumanEval |

时间轴从 1960 年到 2020 年之后;虚线画在 2012 年附近,旁注就是那句「Code is natural」——层次越往上,给机器下的「指令」越接近人话,而本讲的后续内容基本都发生在最上面那一层。

### 2.1 [1950s] 编译器(p14)

编译器常被视为第一类「会写代码的机器」:给它一段高层语言写的程序,机器替你写出汇编(p14)。幻灯片把一个 Fortran 程序 `simple_calc`(声明隐式类型以捕捉拼写/类型错误,读入两个数,计算它们的和,再打印结果)和它对应的 x86 汇编并排放着:汇编里有 `.data` 段的提示语字符串、`.bss` 段为 num1、num2、total 三个变量保留的内存、`.text` 段的 `main`,通过 `extern printf`、`extern scanf` 调用标准库完成输入输出。讲义管这叫「Automatic Programming」——Fortran 到 Assembly:写汇编这件「活儿」第一次被机器接管了。

### 2.2 [1960s] 程序综合:演绎式与归纳式(p15–18)

**程序综合**(Program Synthesis)是编程语言的一个子领域,代表「从规范自动生成程序」的最早努力(p15)。规范有两种给法,由此分出两条路线:

- **演绎式综合**(Deductive Synthesis):给形式规范,比如「`len(out) = len(in) = n`,`∀i < n: out[i] = in[n-1-i]`」,再用定理证明或程序精化(refinement)一步步把它推导成程序 `def f(xs): return xs[::-1]`。这条路**天生正确(correct by construction),但规范本身难写**(p15;代表工作 Green '59、Manna & Waldinger '80、KIDS '90)。
- **归纳式综合**(Inductive Synthesis):给输入/输出示例,比如 `[1, 2, 3] → [3, 2, 1]`、`[7, 4] → [4, 7]`,再**搜索**一个能同时满足所有示例的程序。这条路**示例好给,但可能过拟合示例**(p15;代表工作 Summers '77、FlashFill '11、DeepCoder '17)。

**归纳式综合**引入了「从示例编程」的概念:给一堆输入/输出对,产出一个程序,程序被建模成一个搜索空间(p16–18)。讲义放了三页材料把这条线讲具体:

- p16 是 Summers 的《A Methodology for LISP Program Construction from Examples》(IBM Thomas J. Watson 研究中心):自动编程系统 THESYS 从示例构造递归 LISP 程序,构造过程被表述为一系列变换——(1) 从每个示例推导它对应的计算,(2) 推导控制流谓词,(3) 推导递归关系与程序模式;右侧那张从示例出发层层展开、最终汇聚到几个程序模式的树状图,就是把「搜索空间」画出来的样子。
- p17 是 Weimer、Nguyen、Le Goues、Forrest 的《Automatically Finding Patches Using Genetic Programming》:软件修复长期以来靠手工调试,这篇工作提出一个自动化技术——不要求形式规范,直接在现成的遗留应用上操作,用遗传编程演化程序变体,直到找到一个既保留原有功能、又修复缺陷的变体;所需的行为编码在通过的正向测试里,缺陷则由一个失败的反向测试体现。
- p18 用一个具体例子演示遗传编程的循环:目标是用三个示例(`1→2、2→5、3→10`)找程序。父代 1 是 $x \cdot x + x$,三个示例里只对了 1 个;父代 2 是 $x + 1$,也只对了 1 个。把两个父代里高亮的子树交换,得到子代 $x \cdot x + 1$,三个示例全对。底下的一行小字就是整个循环:**给每个程序打分 → 保留最好的 → 交换部件并微调 → 重复**。没有真模型、没有学习,只有搜索——但「生成程序」这件事已经是自动的了。

### 2.3 [1980s] 演绎式综合(p19)

到了 1980 年代,演绎式综合登场:拿形式规范(比如约束、不变量),程序通过证明或保持正确性的改写一步步导出,因此**构造即正确**(p19)。幻灯片放的是 Manna(斯坦福大学与 Weizmann 研究所)与 Waldinger(SRI International)的《A Deductive Approach to Program Synthesis》:把程序综合当作定理证明任务,把变换规则、合一(unification)和数学归纳放进同一个框架,用于构造递归程序。

### 2.4 [2010s] 规范变成自然语言(p20)

2010 年代,研究者开始把**自然语言**当作规范格式,论文里讨论「编程语言和自然语言没那么不同」(p20)。幻灯片放的是 Hindle、Barr、Su、Gabel、Devanbu 的《On the Naturalness of Software》,论证分两步:自然语言像英语固然丰富、复杂、有表现力,但绝大多数人的日常话语其实简单、重复、高度可预测,完全可以用现代统计方法建模;软件同理——它由人在工作中迭代产出,受同样的约束与惯例,因此也重复、可预测、更「自然」。作者用广泛采用的 n-gram 语言模型给 Java 代码建模,并做了一个简单的代码补全引擎:即便只是这么简单的方法,也已经改进了 Eclipse 内置的补全能力。这篇论文正是 p13 时间线上「Code is natural」那句旁注的出处。

### 2.5 神经方法进场(p21–25)

p21 把转折点说清楚:更多方法开始「神经化」,人们训练模型做两件事——**像程序那样行动**(program induction,程序归纳)和**写出程序**(program synthesis,程序综合)。幻灯片放了两篇代表作:DeepCoder(Balog et al.)用深度学习从输入/输出示例解竞赛风格的编程题,先训练一个神经网络,让它预测「生成这些输出的程序有什么性质」,再用预测结果去增强程序语言社区现有的搜索技术(枚举式搜索、基于 SMT 的求解器),比未增强的强基线快一个数量级;论文也承认其循环神经网络方法目前只能解出编程竞赛网站上最简单的一类题。Neural Programmer-Interpreters(Reed & de Freitas,DeepMind)则是一个循环且可组合的神经架构,能表示和执行程序,包含程序记忆、领域相关编码器等组件;它的思路是把高层程序分解为底层原语的组合,用完全监督的执行轨迹(示例调用序列)训练,一个 NPI 能学会排序、加法等通用程序和它们的子程序。

到了 2020 年代,一批工作把早期语言模型(BERT、ELMo)的训练与评测组件搬到了代码上(p22–25):

- **code2vec**(Alon et al. 2018,p22):把一段代码表示成向量,再预测它的标签。幻灯片里一段用 `newArray[array.length - index - 1] = array[index]` 倒着填数组的 Java 代码,模型给 `reverseArray` 77.34%、`reverse` 18.18%、`subArray` 1.45%、`copyArray` 0.74%。它还学到方法名之间的语义相似度,比如 `size` 近似 `getSize, length, getCount, getLength`,`done` 近似 `end, stop, terminate`,`toJson` 近似 `serialize, toJsonString, getJson, asJson`,`equal` 近似 `eq, notEqual, greaterOrEqual, lessOrEqual`,`error` 近似 `fatalError, warning, warn`。
- **NL2Bash**(Lin et al. 2018,p23):把自然语言描述映射到 shell 命令。同一个描述往往对应多种写法,比如「在当前目录树中找包含 TODO 的 .java 文件并打印文件名」可以是 `grep -l "TODO" *.java`,也可以是 `find . -name "*.java" -exec grep -il "TODO" {} \;`,还可以是 `find . -name "*.java" | xargs -I {} grep -l "TODO" {}`;「显示当前目录及子目录里最大的 5 个文件」、把 jpg 图片打包成 tar 归档,也都是一行描述对应好几种命令组合。
- **CodeBERT**(Feng et al. 2020,p24):把 BERT 的替换检测预训练目标搬到 NL–PL(自然语言–编程语言)对上。图里的例子是一个解析内存字符串(如 `256n`、`2gb`)的 Python 函数,NL 就是它文档字符串的第一段;双塔里 NL 生成器和 Code 生成器各自从带 `[MASK]` 的输入中恢复被遮住的词元并采样,再由 NL-Code 判别器判断每个词元是原文还是被替换过的。
- **CodeBLEU**(Ren et al. 2020,p25):给生成式方法评文本相似度用的 BLEU 被改造成代码版:

$$\text{CodeBLEU}=\alpha\cdot\text{N-Gram Match (BLEU)}+\beta\cdot\text{Weighted N-Gram Match}+\gamma\cdot\text{Syntactic AST Match}+\delta\cdot\text{Semantic Data-flow Match}$$

在 BLEU 的 n-gram 之外加了三路:加权 n-gram(给关键字更大的权重)、语法上的 AST 匹配(比较抽象语法树)、语义上的数据流匹配(比较变量从哪里来、到哪里去)。幻灯片用一个 `Sign` 函数的机器翻译例子演示三路匹配各自抓住了什么。

## 三、会写代码的语言模型:评测第一部分(p26–33)

p26 是本节主题页。p27 先小结此时已有的东西:神经方法已经能建模和生成程序——Code2Vec、CodeBERT 把代码和查询变成嵌入;CodeXGlue、CodeT5、PLBart 做自然语言到代码的翻译。对生成式方法,常用「输出程序与参考程序之间的文本相似度」来评测,CodeBLEU 就是为代码语义校准过的 BLEU。然后,幻灯片用一个框剧透了接下来的走向:**一串快速推进的观察,把评测从「简单程序的语义相似度」一路搬到「GitHub 仓库的基于执行的评测」**(p27)。

### 3.1 观察 1:代码相似度其实不重要(p28–33)

p28 是观察 1 的标题页。为什么相似度不重要?**你可以写出看起来很不一样、但目的一样的代码**(p29)。讲义用一个阶乘的例子,三个实现摆在一起:参考实现是迭代式(`result = 1; for i in range(2, n + 1): result *= i`);候选 A 是递归式(先判断 `if n <= 1: return 1`,再 `return n * factorial(n - 1)`),和参考实现长得很不一样,BLEU 对参考实现只有 23,但运行测试 `factorial(5)` 得到 120,**通过**;候选 B 几乎逐字照抄参考实现,只是边界差一行(`for i in range(2, n)`),BLEU 高达 86,可 `factorial(5)` 算出 24,测试**失败**(期望 120)。长得像不等于对,长得不像不等于错——这就是「执行才是金标准」的动机。

**HumanEval** 引入了对会写代码的语言模型的**基于执行的评测**(p30),论文是《Evaluating Large Language Models Trained on Code》(Chen et al.,OpenAI)。HumanEval 不再用代码相似度,而是用**单元测试**验证问题(p31):任务是从 docstring 生成独立的 Python 函数,通过单元测试自动判定代码样本的正确性;这与自然语言生成靠启发式或人工评估形成对照——代码的对错可以由机器直接裁定。数据集是 **164 道原创编程题**,每道都带单元测试,考察语言理解、算法和简单数学,有些接近简单的软件工程师面试题(p31)。

题目难度是容易到中等的技术面试题(p32)。幻灯片给了一个例子:给定非空整数列表,返回「处于偶数位置的所有奇数元素之和」——参考答案一行:`return sum(lst[i] for i in range(0, len(lst)) if i % 2 == 0 and lst[i] % 2 == 1)`,三个示例分别是 `solution([5, 8, 7, 1]) = 12`、`solution([3, 3, 3, 3, 3]) = 9`、`solution([30, 13, 24, 321]) = 0`。

评测指标是 **pass@k**(p33):同一道题,编码智能体不会每次写出同一个解,所以要按「$k$ 次采样里至少一次通过」来算。做法:每题生成 $n \geq k$ 个样本(论文里取 $n = 200$、$k \leq 100$),数出通过的样本数 $c$,代入无偏估计量

$$\text{pass@}k := \underset{\text{Problems}}{\mathbb{E}}\left[1 - \frac{\binom{n-c}{k}}{\binom{n}{k}}\right]$$

**本站补充**:$\binom{n-c}{k}/\binom{n}{k}$ 是「从 $n$ 个样本里抽 $k$ 个、抽到的全都不合格」的概率,1 减去它就是「至少抽到一个合格的」的概率——这正是 pass@k 的含义;直接按组合数算会产生天文数字和数值不稳定,所以论文用 $1-(1-\hat{p})^k$ 的连乘形式来实现(讲义脚注:该形式其实有偏,见论文附录 A)。

论文的表(p33)给出 HumanEval 上的几组数字(pass@1 / pass@10 / pass@100):

| 模型 | pass@1 | pass@10 | pass@100 |
|---|---|---|---|
| GPT-Neo 2.7B | 6.41% | 11.27% | 21.37% |
| GPT-J 6B | 11.62% | 15.74% | 27.74% |
| TabNine | 2.58% | 4.35% | 7.59% |
| Codex-300M | 13.17% | 20.37% | 36.27% |
| Codex-2.5B | 21.36% | 35.42% | 59.50% |
| Codex-12B | 28.81% | 46.81% | 72.31% |

(表中完整列出了 GPT-Neo 125M/1.3B/2.7B、GPT-J 6B、TabNine 和 Codex-12M 到 12B 的全部模型;论文的发现是 GPT-J 的 pass@1 介于 Codex-85M 的 8.22% 和 Codex-300M 的 13.17% 之间,而 Codex 的成绩随模型变大单调上涨。)注意这张表的两层含义:其一,同一任务、不同次采样,解法不一致,所以指标必须按「$k$ 次里至少一次」来定义;其二,pass@10、pass@100 大约是 pass@1 的两倍上下,说明单次采样浪费了大量机会——这正是下一条观察「让模型多试几轮」的伏笔。

## 四、观察 2:编程是交互式的(p34–41)

p34 给出第二条观察的完整表述:**人类把写代码当成「写 → 执行 → 修改」的循环来对待,所以也应该在带执行反馈的多轮循环里评测语言模型**。在那之前,HumanEval、APPS、MBPP 评测的都是「函数补全」式任务(p35)——幻灯片以 APPS(Hendrycks et al. 2021)为例:一道 H-Index 题(给定引用次数列表 `[3,0,6,1,4]`,求最大的 $h$ 使得至少有 $h$ 篇论文各被引用至少 $h$ 次,答案是 3),中间是模型生成的 `h_index(counts)` 代码(排序、反转、逐项比较),右侧是两个测试用例:输入 `[1,4,1,4,2,1,3,5,6]` 期望输出 4,输入一份 19 项的引用列表期望输出 15;两个测试都通过。APPS 的评测框架带测试用例和 10,000 道难度分级的代码生成题。

怎么把循环引进来?**不再要求一次直接生成答案,而是套用 ReAct 范式,给语言模型一个终端环境来改进自己的答案**(p36)。这就是 **InterCode**(Yang, Prabhakar, Narasimhan, Yao,普林斯顿大学):论文摘要指出,人类写代码本质上依赖持续的执行反馈来纠错、消歧、分解任务;而当时的编码基准大多把评测当作「一条指令到一段代码」的静态转换,误差会传播,生成的代码和它最终的执行环境是脱节的。InterCode 把交互式编码做成一个标准的强化学习环境:**代码是动作,执行反馈是观察**(p37)。

- **单轮(Single Turn)设置**(p38):给初始消息(「你在帮一个在 MySQL 数据库里干活的用户,请直接给出正确的 SQL 命令……」)和问题(「国家代码和第一个名字是什么……」),模型输出一个动作,**第一条动作之后就评测**——没有第二次机会。
- **ReAct 设置**(p39):同样的初始消息和问题,模型交替输出 Thought 和 Action,收到 Observation(标准输出、报错等),最多 $n$ 轮;思维链结束或超过 $n$ 轮时终止。环境一侧由 Dockerfile、数据集、奖励函数三件套初始化,组成 InterCode 环境,内含执行上下文、执行处理器、数据管理器、奖励函数;接口是标准的 RL 形式——环境用 `step(action)` 返回 reward、observation、done、info,智能体用 `forward(query, observation)` 返回下一个动作。

结论(p40):**只要给模型机会通过终端写答案、调试答案,所有模型在所有任务上无一例外地变好**。InterCode-Bash 上四个文件系统的成功率及平均值(单轮 → Try Again $n=10$,最多重试 10 次):

| 模型 | 单轮平均 | Try Again 平均 |
|---|---|---|
| gpt-4 | 34.0 | **48.5** |
| gpt-3.5-turbo | 34.5 | 46.5 |
| text-davinci-003 | 24.6 | 38.7 |
| text-bison-001 | 17.0 | 22.5 |
| chat-bison-001 | 17.7 | 19.2 |
| StarChat-16B | 17.7 | 23.7 |
| Vicuna-13B | 16.0 | 24.5 |

(表中 gpt-4 在第 3、4 个文件系统上单轮只有 36.7、40.7,多轮后升到 51.7、59.2;text-davinci-003 在文件系统 2 上单轮 32.1、多轮 52.8。)

p41 补了成功率随交互轮数变化的曲线(InterCode-Bash 与 InterCode-SQL 各一张):所有模型的曲线都在前 2–3 轮爬升最快,随后趋平;几个大模型(gpt-4、gpt-3.5)爬得最高、最稳,较弱的模型曲线低但同样在涨。交互带来的收益在第一轮之后最明显——这解释了为什么后面所有「智能体」系统都默认多轮。

## 五、观察 3:现有的题还不算真正的软件工程(p42–50)

p42 是观察 3 的标题页:**现有问题其实反映不了有意义的、真实世界的软件工程(SWE)**。讲义先自嘲一句(p43):好吧,严格说 HumanEval 确实对应真实编程里「面试」那一段——幻灯片放了 LeetCode 的「无重复字符的最长子串」(Medium 难度)题目页和解题 Java 代码:给定字符串 $s$,找没有重复字符的最长子串的长度;示例 `abcabcbb` 的答案是 3(即 `abc`),`bbbb` 的答案是 1。

那真实的软件工作长什么样?讲义把 scikit-learn 代码库的依赖关系图搬上幻灯片(p44):一张几百个模块互相连接的网络图。它有大型的特性 API、复杂的依赖图、庞大的文档、多个维护者和更多的用户。对智能体来说,幻灯片逐条列出挑战:超长的上下文(一个 issue 牵扯的代码远超一次能读进来的量)、要找出 bug 在哪和该改哪些地方(没人告诉你该打开哪个文件)、理解函数之间的关系(改一个函数可能牵动别的调用方)、遵循代码库的结构和风格(新代码得像这个仓库自己写的)、以及「不同解法意味着不同后果」(同一问题常有多种修法,有的引入新依赖,有的只动一行)——底部一行写着「还有太多太多」。一张 LeetCode 题和这个图之间的落差,就是观察 3 的全部内容。

### 5.1 从开源开发流程到 SWE-bench(p45–48)

p45 用一个开源开发的案例研究展示真实任务的来源:scikit-learn 的 issue #14363「ascii.qdp 假定 QDP 命令是大写的」。issue 描述说,qdp 文件中的命令假定必须大写——比如出错信息必须写成 `READ SERR 1 2`,而 QDP 格式本身不区分大小写,允许写 `read serr 1 2`。时间线从 V1.1 走到 V1.2,中间一个「Make ascii.qdp case insensitive」的 PR 被合并,标注「Fixes #14363」,附带的 diff 正是把解析命令改成大小写不敏感的几行 Python。

**能不能把这样的 issue–PR 配对转成编程任务?**(p46)——这正是 SWE-bench 的思路:从真实 Python 仓库取材,把 GitHub issue 和解决它的已合并 PR 配对;模型拿到 issue 文本和代码库快照,生成补丁,再用仓库里的真实测试判定(p46)。

p47 给出一个具体任务实例,四个部分一目了然:**元数据**——仓库 sympy/sympy,实例 ID `sympy__sympy-17022`,issue 编号 [17006],PR 编号 17022,创建时间 2019 年 6 月 9 日,基线提交 b6fbc76;**问题陈述**——「对包含单位矩阵的表达式用 lambdify 得到意料之外的结果」:期望输出 `array([[2, 2], [3, 5]])`,实际却得到把单位矩阵当成 Python 内建复数 1 来解释的结果,打印器应当支持单位矩阵;**测试补丁**——改 `sympy/printing/tests/test_pycode.py`,新增对 `Identity` 的断言(如 `assert p.doprint(Identity(3)) == "numpy.eye(3)"`);**黄金补丁**——改 `sympy/printing/pycode.py`,加上 `_print_Identity`,让它打印成对应科学计算库的单位矩阵写法。任务就是:拿到问题陈述和当时的代码库,让模型自己产出这样的补丁。

规模数据(p48)说明为什么这个任务难:任务分布在 12 个开源 GitHub 仓库上,django 最多(850 题),其后是 sympy(386)、scikit-learn(229)、sphinx(187)、matplotlib(184)、xarray(110)、astropy(95)、pytest(119)、pylint(57)、requests(44)、seaborn(22)、flask(11)。每个任务实例的平均/最大属性:issue 文本平均 195.1 词,最长 4,477 词;代码库平均 3,010 个非测试文件、438K 行,最多 5,890 个文件、886K 行;黄金补丁平均只改 32.8 行、1.7 个文件、3 个函数,但最大改过 5,888 行;测试平均 9.1 个「从失败到通过」(fail-to-pass)的测试、总共 120.8 个,最多 1,633 个 F2P、9,459 个总测试。要在几百个文件、几十万行里找到该改的那三十几行,和一道孤立的函数补全题完全不是一个难度。

::: diagram l18_swebench_task_flow
**图 18-2 SWE-bench:从 issue–PR 配对到基于执行的判定(p46–48)。** 左侧流水线从取材走到判定:配对出的任务实例 = issue 文本 + 代码库快照,模型据此生成补丁,仓库自带的 fail-to-pass 测试全部通过才算解决;右上是一个真实任务实例(sympy__sympy-17022)的四部分,右下是任务在 12 个仓库上的分布。
:::

### 5.2 模型在这个任务上真的很吃力(p49–50)

「模型在这个任务上真的很吃力」(p49)。SWE-bench 上的结果(% Resolved = 补丁让 fail-to-pass 测试全部通过的比例;% Apply = 补丁至少能打上的比例):

| 模型 | % Resolved | % Apply |
|---|---|---|
| Claude 3 Opus | **3.79** | 46.56 |
| Claude 2 | 1.97 | 43.07 |
| ChatGPT-3.5 | 0.17 | 26.33 |
| GPT-4-turbo | 1.31 | 26.90 |
| SWE-Llama 7b | 0.70 | 51.74 |
| SWE-Llama 13b | 0.70 | **53.62** |

注意「补丁能打上」和「补丁真能修好」之间的巨大落差:SWE-Llama 13b 一半以上的补丁可以应用,但只解决了 0.70% 的任务。右边的图还比较了 Claude 2 在不同输入长度下的表现(按输入词元数 <20K/20K–50K/50K–100K/>100K 和按 issue 词元数分桶)——无论怎么分桶,Resolved 的比例都很低。

p50 是评测第一部分的小结,前后对照值得记住:

| | 2020 年:我们从哪出发 | 2024 年:我们走到了哪 |
|---|---|---|
| 模型怎么做 | 从自然语言提示**直接生成**一个程序 | 在终端环境里**编写并迭代**自己的解 |
| 我们怎么评 | 输出与参考程序之间的**语义相似度** | 输出能否通过一组**隐藏单元测试** |

## 六、会写代码的语言模型:智能体(p51–60)

p51 是本节主题页。p52 在同一张「起点 vs. 终点」小结下面加了一个问题框:**模型的表现被「模型怎么触碰环境」强烈影响——我们能不能设计脚手架(scaffold)这个中间件来提高性能?**从这一页起,主角从「评测」换成「智能体怎么设计」。

### 6.1 最早的基线:RAG 式 + 微调出 SWE-Llama(p53)

SWE-bench 最初的基线是一个 **RAG 系统**:拿到 issue 后,先用稀疏检索器找出相关文件,再让模型修改选中的文件(p53)。模型本身靠微调:底座是 CodeLlama-Python 7b/13b(Llama 2 在 Code 和 Python 上继续预训练),训练数据是 SWE-bench-train 的 37 个仓库、19,000 对 issue–PR;微调流程叫 Llamao——LoRA 微调、序列最长 30K 词元、Flash Attention 加多卡序列处理——产出 SWE-Llama 7b 和 13b,就是上一节表里那两个 %Resolved 只有 0.70% 的模型。

### 6.2 为什么不能直接把 GPT-4 接到终端上(p54–55)

最简单的做法是:模型给 bash 动作,标准输出回给模型(p54)。幻灯片演了一遍:问题「把 testbed 目录及子目录里所有文本文件合并成一个文件」,模型先 `pwd`(返回 `/`),再 `ls`(返回 `testbed dir1 dir2 dir3 hello.txt`),再拼一长串 `find /testbed -type f -name '*.txt'...`,收到一长列文件路径,最后 `submit`。这条链路能跑,但有两个问题:语言模型**很难从原始终端输出里读出有意义的信息**,而人类明明靠 bash、VSCode、vim 这类工具来构建软件。LM 却用不了这些工具。为什么?

p55 归纳 LM 与人类及普通软件用户的不同:它们**在环境里以离散的步骤行动**(一下敲一条命令)、**对噪声输入敏感**(一大坨杂乱的输出会干扰它)、**没法依赖 GUI 和视觉信息**(看不了 VSCode 的界面);但是——幻灯片右侧配了一张 VSCode 的截图——人类工具的许多特性(文件树、搜索、语法高亮、结构化视图)它们照样能受益。结论就是:给 LM 造一套为它定制的「VSCode」,这就是 ACI。

### 6.3 SWE-agent 与 ACI(p56–57)

于是有了 **SWE-agent**:把 InterCode 引入的基于 ReAct 的编码循环套到 SWE-bench 上(p56,Yang et al., 2024)。架构就是第 1 页出现过的那张图:LM 智能体通过 ACI 与计算机交互——LM 友好的命令(导航仓库、搜索文件、使用文件查看器、编辑行)加 LM 友好的环境反馈,另一侧是终端和文件系统(sklearn/、examples/、README.rst)。

p57 顺带统一术语:「Agent Computer Interface」「Harness」「Scaffold」「Agent」说的是同一件事——**一个方便 LM 与终端环境交互的接口**。本讲后面这几个词会混着出现,指的都是这层中间件。

### 6.4 裸 bash 为什么不行:两课 ACI 设计(p58–59)

为什么「原始的 InterCode(模型给 bash ⇒ 拿回标准输出)」不行?讲义用两个真实 issue 把教训拆成「编辑」和「搜索」两课。

第一课是编辑(p58),例子是 sympy 仓库 #24102:「`parse_mathematica` 无法解析希腊字符(可能还有别的),旧的 Mathematica 解析器 `mathematica`……」。对比三种做法:

- **纯 bash 策略**:模型先用 `cat` 打开 `parsing/mathematica.py` 看内容,再用 `sed -i` 改行。失败模式有三:(1) 改完没有标准输出,改动是否生效不确定;(2) `cat` 把整个文件灌进上下文窗口;(3) 模型要自己在脑内追踪很多状态——行号、改动前后各是什么。
- **编辑函数、无 lint**:`edit 1055:1058 [Code Snippet] end_of_edit` 用一条专用命令替换指定行。没有 lint 时,编辑命令不检查语法,从自己造成的编辑错误里恢复非常困难——幻灯片里模型把 `_atom_conversions` 字典改成了 `{"1": 1, "PI": pi, "E": E, ...}` 这样一段带语法错误的代码,改坏了还得先把坏的部分改回来。
- **编辑函数、带 lint**:编辑命令返回「你提议的修改引入了新的语法错误(IndentationError)……你的修改**尚未应用**。请修正你的编辑命令再试一次」,并展示「如果不拦着,你的编辑会长什么样」。「以 LM 为中心」的编辑 = (1) 显示改动前后的样子;(2) **把错误挡在发生之前**。

第二课是搜索(p59),例子是 pvlib 仓库 #1224:「应当不可能实例化一个没有 Arrays 的 `PVSystem`,目前 `PVSystem(arrays=[])` 是可行的……」目标是在代码库里找到 `PVSystem` 类的定义:

- **纯 bash 策略**:模型反复 `ls`、`cd`,再用 `grep`、`find`,搜索结果多到爆炸。失败模式:(1) `ls` + `cd` 的无意义重复;(2) `grep`、`find` 带回海量的搜索结果。
- **search V1**:`search_all "PVSystem"` 返回「[Result 1/15 (Line 70)] [File: /pvlib/pvlib.py] (3095 lines total) 22:if a dict of required pa…」这样逐条带省略的结果,模型只好一直 `next`、`prev` 翻完所有 15 条结果——每一条都占一段上下文。
- **search V2**:`search_dir "class PVSystem"` 一次性返回「Found 1 matches for 'class PVSystem' in /pvlib/pvlib-python/pvlib/pvsystem.py」「End of matches」,模型直接 `open pvlib/pvsystem.py`。「以 LM 为中心」的搜索 = (1) 把所有结果放进**单个**输出;(2) 结果太多时**明确告诉智能体重试**(换个更精确的关键词)。

::: diagram l18_aci_edit_search
**图 18-3 两课 ACI 设计:编辑与搜索(p58–59)。** 两个真实 issue,各对比三种做法,越往下越「以 LM 为中心」:编辑课从 cat+sed 走到带 lint 的编辑函数,搜索课从裸 bash 走到一次给全的 search_dir;绿色一行是每课的定论,橙色一行是前两种做法的失败模式。
:::

### 6.5 级联失败与上下文管理(p60)

Claude 3 Opus、GPT 4-Turbo 这类模型常出现「级联」失败(cascading failures):一个格式错误的动作把后面的步骤全带偏,错误滚雪球(p60)。早期的干预手段围绕**上下文管理**展开——从历史里删掉出错的动作,似乎就能帮助模型表现。幻灯片右侧画出了 SWE-agent 的历史结构,自上而下:系统提示(描述环境、给出指令、展示命令文档)→ 演示(展示一条完整成功的示例轨迹)→ issue 陈述 → 然后是交替的 Thought/Action 与折叠后的响应。图上标了三个管理动作:**格式错误的 Thought/Action 会被直接移除**(旧格式错误不进历史)、**旧的观察会被折叠**(省上下文)、**模型没有输出时会显式通知它**(空响应不是装作没发生)。最后是环境响应、Submit,以及一份 diff 形式的补丁文件(图里的例子是 `diff --git a/src/sqlfluff/rules/L060.py b/src/sqlfluff/rules/L060.py` 开头的一段改动)。

### 6.6 SWE-agent 的成绩与消融(p61–63)

性能改进呼应了 InterCode 带来的提升(p61)。SWE-bench 完整版与 Lite 版测试集上的主结果表,对比了 SWE-bench 建立的三种设置(SWE-agent、基础 CLI、RAG),成本是每任务平均花费(美元):

| 设置 | SWE-bench %Resolved / 成本 | SWE-bench Lite %Resolved / 成本 |
|---|---|---|
| RAG + GPT-4 Turbo | 1.31% / 0.13 美元 | 2.67% / 0.13 美元 |
| RAG + Claude 3 Opus | 3.79% / 0.25 美元 | 4.33% / 0.25 美元 |
| Shell-only 智能体(GPT-4 Turbo) | – / – | 11.00% / 1.46 美元 |
| Shell-only、去掉演示 | – / – | 7.33% / 0.79 美元 |
| **SWE-agent(GPT-4 Turbo)** | **12.47%** / 1.59 美元 | **18.00%** / 1.67 美元 |
| SWE-agent(Claude 3 Opus) | 10.46% / 2.59 美元 | 13.00% / 2.18 美元 |

同一个 GPT-4 Turbo,RAG 基线 1.31%,SWE-agent 12.47%——脚手架把成绩抬高了近一个数量级;去掉演示轨迹,Lite 上从 11.00% 掉到 7.33%。

脚手架的每个设计选择都可以消融(p62,在 SWE-bench Lite 上,18.0 是完整版 SWE-agent 的分数,↓ 表示相对完整版掉了多少):

| 组件 | 配置 | 分数 |
|---|---|---|
| 编辑 | edit 动作(无 lint) | 15.0(↓3.0) |
| | 带 lint | 18.0 |
| | 完全不允许编辑 | 10.3(↓7.7) |
| 搜索 | 汇总式(单次输出) | 18.0 |
| | 逐条迭代 | 12.0(↓6.0) |
| | 不提供搜索 | 15.7(↓2.3) |
| 文件查看器 | 30 行窗口 | 14.3(↓3.7) |
| | 100 行窗口 | 18.0 |
| | 整个文件 | 12.7(↓5.3) |
| 上下文 | 最近 5 条观察 | 18.0 |
| | 全部历史 | 15.0(↓3.0) |
| | 去掉演示 | 16.3(↓1.7) |

这四组数字合起来就是 p58–60 那些设计直觉的定量版本:编辑要带 lint、搜索要汇总式、查看窗口别太大也别太小、历史要管理而不是全留。

对 286 条轨迹(完整测试集)的分析还揭示了模型行为(p63):动作频率图上,`search_dir`、`search_file`、`find`、`create`、`edit`、`submit`、`open`、`goto`、`python3`、`pytest` 等动作大多在轨迹前期高频出现、随轮次快速衰减——模型把主要预算花在开头定位问题上。失败模式分布(未解决任务,GPT-4 Turbo,由 LM 自动标注)里最大的一块是**实现错误**(39.9%),其后依次是**无法从编辑错误中恢复**(23.4%)、**找不到该改的位置**(12.9%)、实现过于特化(12.1%),再往后是过早放弃(4.8%)、找不到相关文件(2.4%)、无法复现(2.4%)、时间用完(2.0%)。值得注意的是:修不好更多是因为「写得不对」,而不是「找不到地方」。

### 6.7 2024 年之后:脚手架大爆发(p64–73)

[2024 - now] 脚手架创新很快出现爆发:更好的性能、更省的成本、更强的工具(p64,幻灯片放了 SWE-Bench Verified 在 LLMStats 上的进步曲线)。2024 到 2025 年初,研究者还在同时推进基于智能体和基于工作流两类系统;**到 2025 年年中,几乎所有 AI 编码系统都基于智能体了**(p65)。讲义选了几个代表性工作,每个都对 SWE-agent 的某个假设做了一次修正:

- **AutoCodeRover**(Zhang et al. 2024,p66):仍然更偏 RAG,但**大力约束搜索**。流程分两段:先在「上下文检索阶段」,智能体通过 API 调用收集上下文(「调用 API 收集上下文」「调用的结果是……」)、做上下文分析,循环往复,直到「足够了吗」的判断通过,定位出有 bug 的位置;再进入「补丁生成阶段」,根据「buggy 位置处的代码……请写补丁」生成补丁,补丁打不上就带着「补丁无法应用,请重试」的反馈重来,直到可以应用,产出最终补丁。
- **OpenHands**(Wang et al. 2024,p67):思路类似 SWE-agent,但把工具箱扩大、评测铺得更开,并追问「**编码智能体 = 通用智能体?**」。平台有三个组件:Agent 抽象(社区可以贡献不同实现)、事件流(统一记录动作与观察的历史)、运行时(把所有动作执行成观察);运行时建在 Docker 沙箱上,动作执行 API 提供 IPython Python、Bash Shell 和浏览器三种接口。评测覆盖软件(SWE-bench、HumanEvalFix、MINT、ToolBench、GTA、OSWorld、AgentBench、BIRD 等)、Web(WebArena、MiniWoB++、GAIA)和各类助手基准。
- **Agentless**(Xia et al. 2024,p68):反其道而行——SWE-agent 让模型决定每一步,Agentless **干脆去掉所有决策**,按「定位 → 修复 → 验证」三段流水线走(幻灯片的流程图里,issue 和代码库先被逐层定位到文件、类与函数,再生成补丁、跑测试验证),却以几分之一的成本保持有竞争力的成绩。
- **SWE-Search**(Antoniades et al. 2024,p69):SWE-agent 坚持一条轨迹走到底,SWE-Search 用**蒙特卡洛树搜索**同时探索多条轨迹、从死路回溯,把更多算力花在测试时换来更好的结果。框架里每个状态是树上的一个节点:扩展阶段智能体提议动作,树搜索阶段沿最高收益的分支走、并定期回溯做迭代精化;评估阶段由一个基于 LLM 的值智能体给出「下一步该改哪个文件还是补测试」的定量估计和自然语言解释,低价值的动作被回溯。在 SWE-bench Lite 上五个模型的解决率平均相对提升 23%(如 GPT-4o 从 25.7 升到 31.0)。
- **mini-SWE-agent**(Lieret et al. 2025,p70):SWE-agent 说 LM 需要定制接口,mini-SWE-agent 说**模型一旦足够强,大约 100 行、只用 bash 的脚手架就够了**——「回到 InterCode!」这个「真正有用的 100 行智能体」没有任何花哨的依赖(加上环境、模型、脚本各约 100 行的配套),在 SWE-bench Verified 上拿到超过 74% 的分数,由 SWE-bench、SWE-agent 背后的普林斯顿与斯坦福团队开发,被 Meta、NVIDIA、IBM、Anyscale、普林斯顿、斯坦福等广泛采用。
- **live-SWE-agent**(Xia et al. 2025,p71):在 mini-SWE-agent 之上更进一步,**模型可以在工作中现场合成自己的工具**——论文标题就叫「软件工程智能体能否现场自我进化?」。初始提示就告诉智能体「你可以写自己的工具来帮你把工作做得更好」;流程图里,智能体拿到 issue 描述和项目代码库,跑命令(`cat file.py`、`python tool.py`、`grep -r x`)、发现需求、写下自定义工具代码再用它,最后提交补丁。

这条线讲完,p73 给出本节小结:2024 年我们出发时,智能体系统还相当工作流式(RAG);到 2025 年,智能体系统高度 ReAct 化——**LM 坐在驾驶座上**;而且模型越强,需要的「保姆服务」(提示、工具)越少。最后框里那句话是整讲的题眼之一:**脚手架创新与模型的训练形成共同演化,稳步产出能够驾驭各种脚手架的高性能模型**。

### 6.8 产业跟进(p72)

SWE-bench 上的成绩与模型能力的提升高度相关,也有一批公司开始专门为智能体能力构建强脚手架(p72)。幻灯片引用了几份公开材料:Cognition 的发帖宣布 Devin——「第一个 AI 软件工程师」——在 SWE-bench 端到端无辅助解决 13.86% 的 issue,超过此前无辅助最好成绩 1.96% 和有辅助的 4.80%;Factory 打出「BUILD YOUR SOFTWARE FACTORY」;另一边是各家模型的评测表(Terminal-Bench 2.0 上最高 54.2%,SWE-bench Verified 上各家在 59.6%–77.2% 之间)——数字每月都在刷新,讲义只把它们当作「产业跟进」的证据。

## 七、会写代码的语言模型:评测第二部分(p74–82)

p74 是本节主题页。p75 点出本节的主线:**评测与模型能力已经共生(symbiotic)**,循环有四步:(1) 评测找出真实、困难、现有模型搞不定的任务;(2) 大规模造出环境与这些评测相似的任务;(3) 在这些任务上对 LM 做后训练;(4) 重复。讲义接下来回顾一系列被产业界和学术界用来在不同时间段衡量模型表现的评测——它们普遍在覆盖**还没被跟踪到的软件任务**(p75)。

### 7.1 一张时间线(p76)

p76 把评测与模型画在同一根时间轴上,横轴从 2023 年到 2026 年,纵轴从上到下依次是 HumanEval、SWE-bench Verified、Terminal-Bench 1.0、SWE-bench Multilingual、Terminal-Bench 2.0、SWE-bench Multimodal、SWE-bench Pro、Terminal-Bench 2.1;顶部一排是同期模型(Claude 2、Claude 3、3.5 Sonnet、3.5 Sonnet(new)、3.7 Sonnet、Claude 4、Opus 4.1、Sonnet 4.5、Haiku 4.5、Opus 4.5、Sonnet 4.6、Opus 4.7、Opus 4.8、Sonnet 5、Opus 5 等)。图的样子很说明问题:HumanEval 的活跃期只覆盖最早的几个模型,SWE-bench Verified 覆盖 2024 之后的大部分模型,而更新的基准一个比一个晚出现——模型刷新旧基准,新基准又把新模型拉下水。

### 7.2 SWE-bench 家族:扩语言、扩仓库、扩功能(p77)

SWE-bench 的后续工作扩展了语言、仓库和功能覆盖(p77)。头一个是 OpenAI 在 2024 年 8 月 13 日发布的 **SWE-bench Verified**:人工验证过的 SWE-bench 子集,更可靠地评估模型解决真实软件问题的能力。围绕它有一整排衍生工作,每个补一个维度:Multi-SWE-Bench(多语言 issue 解决)、SWE-PolyBench(多语言、仓库级评测)、SWE-bench Multimodal(「AI 系统能否泛化到视觉化的软件领域?」)、SWE-bench Multilingual(300 道验证过的任务、来自 42 个重要仓库、跨 9 种编程语言)、SWE-bench Science(「编码智能体能否解决科学中的工程任务?」)、SWE-rebench(自动收集任务并做去污染评测的流水线)、SWE-bench Goes Live!(让任务保持更新)。

### 7.3 超出「改 GitHub 仓库」:Terminal-Bench(p78)

能不能不止于编辑 GitHub 仓库?**Terminal-Bench** 引入「大杂烩」式评测:70–100 道**人工策展并复审**的任务(Merrill、Shaw、Carlini 等)。每个任务由指令、Dockerfile、一组测试和一份参考解法组成;智能体在 Docker 容器里运行,测试被复制进容器执行——评测的就是终端里的真实操作。论文标题把定位说得很直白:「在命令行界面上给智能体的困难、真实任务做基准」。讲义页面上还顺带出现了 Terminal-Bench 2.1 与 Terminal-Bench-Science 0.1 等版本的网页截图。

### 7.4 「训练模型」本身当任务(p79)

MLE-bench、PaperBench 和 PostTrainBench 代表另一类方向:**考察模型训练模型的能力**(p79)。MLE-bench(Chan et al. 2024)是一个离线的 Kaggle 竞赛环境:智能体拿到竞赛描述、数据集和评分代码,提交 submission.csv,本地评分,成绩计入排行榜和奖牌;另一组实验里,智能体拿基础 LM、目标基准和一个算力预算(讲义提到 10 小时单卡 H100)做后训练,再在一组「模型 × 基准」配置上评测。PaperBench(Starace et al. 2025)则评「复现 AI 研究论文」:智能体要从零创建代码库,提交被执行以验证结果可复现,再由基于 LLM 的评审按评分细则逐条打分(样例任务得分 34.7%)。这些评测把「会写代码」推到了「会用代码做研究/工程」。

### 7.5 从零写一个代码库(p80)

Commit0、NL2Repo 和 ProgramBench 测的是**从零写一个代码库**(p80)。Commit0(Zhao et al., 2024)给一个函数体全空的初始仓库、规范和一整套单元测试,要求产出能通过全部测试的实现——幻灯片里从 commit 0(0/100 个测试通过)到智能体的第 1 次 commit(12/100)、第 N 次 commit(57/100),展示的是迭代修复空函数体的过程。ProgramBench(Yang et al., 2026)给程序和文档,智能体先「探测」(运行二进制、读文档),再写代码复现同一个程序,产出源代码和 build.sh;评测看**行为等价**——生成的程序和原程序在同样的调用(`--help`、`-v` 等)下表现一致。NL2Repo(Ding et al., 2025)把自然语言描述变成完整仓库,其成绩图显示基于 Claude-Sonnet-4.6 的智能体框架(OpenHands、Claude Code)最好,最好的非智能体方法是加了自定义重试的 Agentless、但仍落后一截——突出了脚手架与智能体化仓库生成的重要性。

### 7.6 安全与「自己找 bug」(p81–82)

**CyBench、CyberGym** 聚焦网络安全任务,比如夺旗赛(CTF)(p81)。CyBench(Zhang et al., 2025)的智能体带着记忆回答子问题(比如「这个漏洞涉及哪些组件?」「旗标是什么?」)、提交答案、由评测器给分。CyberGym(Wang et al., 2025)则面向真实漏洞:包含来自 188 个真实项目的 1,507 个实例,智能体拿到漏洞描述和打补丁前的代码库,生成概念验证(PoC)测试来复现漏洞;更进一步,它还通过检测不完整补丁和零日漏洞来考察直接的「安全影响」。对比表里,其他基准要么是 CTF 题(NYU CTF Bench 200 道、Cybench 40 道),要么实例少(AutoAdvExBench 75、CVE-Bench 40、BountyBench 40、SWE-bench 200),只有 CyberGym 兼具真实世界、1,507 实例、188 项目,并在「零日漏洞」一栏打了勾。

**本站补充**:CTF(capture the flag)是安全竞赛的常见形式,选手要在靶场环境里找出隐藏的「旗标」字符串。

**SWE-sweep、SWeeper-bench** 则把「找 bug」这个负担交还给模型(p82)。SWE-sweep 问的是:LM 能在大型代码库里找出并修掉多少 bug?给定一个真实仓库,智能体必须自己发现并修复尽可能多的 bug——**不给任何关于 bug 类型或位置的提示**(作者来自 Meta Superintelligence Labs、哈佛、华盛顿大学和斯坦福)。幻灯片里的例子是 pandas-dev/pandas:智能体在 core/、arrays/、io/、plotting/、util/ 等目录里探索,最后交出修五个文件的补丁(`core/frame.py` +124 −20、`core/resample.py` +87 −13、`io/html.py` +62 −8、`io/parsers.py` +35 −4、`arrays/mask.py` +23 −56),再由一组隐藏测试评分。SWeeper-bench 进一步把流程画成对比:现有基准都从「用户报 bug」开始,而报 bug 前是缓慢、高成本的部署;SWeeper-bench 里智能体必须自己探索代码和运行中的应用,在用户遇到之前诊断并修掉它——「从等 bug 报告到主动扫 bug」。

## 八、总结(p83–84)

p83 是总结页。p84 把整讲收成六条:早期的自动编程系统是符号式的;早期神经方法深受 2010 年代中期语言模型研究的启发;HumanEval 把「执行」确立为核心评测原则;InterCode、SWE-bench 系列、SWE-agent 引入了智能体式编码;评测与智能体共生演化——**更难的评测造就更好的智能体,更好的模型又催生更难的评测**;Terminal-Bench 系列、DeepSWE、ProgramBench、SWE-sweep 则是继续把编码能力边界往前推的最新评测。

## 九、本讲知识体系

```
Coding & Software Agents
├─ 定义:ReAct 的特化 —— 环境是终端,动作空间是 bash(Yang et al., 2024)
│   ├─ 循环:写代码 → CLI 拿回标准输出(含返回码)→ 改变环境状态 → 重复
│   └─ 评测:能在终端完成的任务(修 GitHub issue、vibecoding),如 SWE-bench
├─ 会写代码的机器:一段简史(规范从底层往上走)
│   ├─ Code:[1950s] 编译器,高层语言 → 汇编(Automatic Programming)
│   ├─ Formal spec:[1980s] 演绎综合,证明 / 保持正确性的改写(Manna & Waldinger)
│   ├─ Examples & tests:[1960s] 归纳综合,示例 → 搜索空间
│   │     ├─ LISP from I/O(Summers)、遗传编程修复补丁(GenProg)
│   │     └─ 循环:打分 → 保留最好 → 交换部件并微调 → 重复
│   ├─ Natural language:[2010s] 「Code is natural」(Hindle et al.)
│   └─ 神经化:program induction(DeepCoder)/ program synthesis(NPI)
│         code2vec、NL2Bash、CodeBERT、CodeBLEU(BLEU + AST + 数据流)
├─ 评测 Pt.1:三个观察
│   ├─ 观察 1:代码相似度不重要(递归 BLEU 23 却 PASS;差一行 BLEU 86 却 FAIL)
│   │     → HumanEval:164 题,单元测试判定,pass@k = E[1 − C(n−c,k)/C(n,k)]
│   ├─ 观察 2:编程是交互式的(write → execute → revise)
│   │     → InterCode:代码是动作、执行反馈是观察;多轮全面胜过单轮
│   └─ 观察 3:现有题 ≠ 真实 SWE(面试 ≠ 代码库工作)
│         → SWE-bench:issue–PR 配对,12 个真实仓库(django 850 …),隐藏测试
├─ 智能体:脚手架 / ACI
│   ├─ SWE-bench 早期基线:RAG 选文件;SWE-Llama(CodeLlama + LoRA 微调)
│   ├─ SWE-agent:ACI = Harness = Scaffold(都是「LM 与终端的接口」)
│   │     ├─ 编辑:带 lint、显示前后;搜索:单次输出全部、超限提示重试
│   │     └─ 上下文管理:删错误动作、折叠旧观察、空输出显式通知
│   │     GPT-4 Turbo:12.47%(full)/ 18.00%(Lite),RAG 基线仅 1.31% / 2.67%
│   ├─ 脚手架谱系:AutoCodeRover(约束检索)→ OpenHands(通用化)
│   │     → Agentless(零决策流水线)→ SWE-Search(MCTS)
│   │     → mini-SWE-agent(100 行纯 bash,>74% Verified)→ live-SWE-agent(现场造工具)
│   └─ 小结:LM 坐上驾驶座;脚手架 × 训练共同演化
├─ 评测 Pt.2:评测与模型共生
│   ├─ 循环:评测找难题 → 造环境 → 后训练 → 重复
│   ├─ SWE-bench 家族:Verified / Multilingual / Multimodal / Pro / Science …
│   ├─ Terminal-Bench:70–100 道人工策展的终端任务
│   ├─ 训练模型类:MLE-bench(Kaggle)、PaperBench(复现论文)、PostTrainBench
│   ├─ 从零写库:Commit0(补全空函数)、NL2Repo、ProgramBench(行为等价)
│   ├─ 安全:CTF(CyBench)、复现漏洞(CyberGym,1,507 实例 / 188 项目)
│   └─ 自己找 bug:SWE-sweep / SWeeper-bench(不给提示,隐藏测试评分)
└─ 总结:更难的评测 ⇔ 更好的智能体与模型,共同把边界推向前
```

## 十、自测题

1. 讲义怎么形式化「编码智能体」?——ReAct 设置的具体实例化:环境是终端,动作空间是 bash 代码,通过智能体—计算机接口(ACI)交互(p7)。
2. 阶乘的例子里,BLEU 86 的候选为什么反而错?——它只是边界差一行(`range(2, n)`),和参考实现长得几乎一样所以 BLEU 高,但 `factorial(5)` 算出 24 而不是 120;相似度衡量不了正确性,必须靠执行(p29)。
3. pass@k 的无偏估计量怎么算?需要哪些量?——每题生成 $n \geq k$ 个样本、数出通过的 $c$ 个,算 $\mathbb{E}\left[1-\binom{n-c}{k}/\binom{n}{k}\right]$;直接算组合数数值不稳定,论文用连乘形式实现(p33)。
4. InterCode 的两个设置差在哪?结果如何?——Single Turn 在第一条动作后就评测;ReAct 设置让模型交替 Thought/Action、最多 $n$ 轮,拿执行反馈改进答案;所有模型在多轮下全部变好(如 gpt-4 34.0 → 48.5)(p38–40)。
5. 「LM-centric」的编辑和搜索各指什么?——编辑 = 显示改动前后 + 带 lint 把错误挡在发生前;搜索 = 所有结果放进单个输出 + 结果太多时明确告诉智能体重试(p58–59)。
6. SWE-agent 的消融里,哪个组件影响最大?——编辑:完全去掉编辑下降 7.7 分(10.3),大于去掉搜索(2.3)、查看器窗口缩到 30 行(3.7)和保留全部历史(3.0)的影响(p62)。
7. 「评测与模型能力共生」的四步循环是什么?——评测找出难任务 → 大规模造相似环境 → 在任务上后训练 LM → 重复(p75)。

## 附:本讲出现的实验与产品(p9–11、p64、p70–72)

p9–11 的终端截图出自 ProgramBench(Yang 2026);p64 的进步曲线来自 LLMStats;mini-SWE-agent 的主页上列着 Meta、NVIDIA、IBM、Anyscale、普林斯顿、斯坦福等使用方,并标注其测试覆盖率 98%(p70);p72 引用了 Cognition(Devin)与 Factory 的公开发帖,以及各家模型的评测表。讲义没有展开这些产品的细节,只把它们作为「脚手架产业爆发」的证据出现。
