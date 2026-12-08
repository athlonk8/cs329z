---
title: "HarnessTax: How Much Does the Harness Matter for Coding Agents?"
title_zh: "HarnessTax:脚手架对编程智能体到底有多重要?"
authors: Arena Team(M. Z. Pan、S. Yang、N. Arabzadeh、W.-L. Chiang、I. Stoica、M. Zaharia)
venue: "Arena Blog · 2026-09-16"
kind: blog
tags: 编程智能体, 智能体评测, 脚手架, SWE-bench, 成本效率
summary: Arena 团队测试 21 个「模型–脚手架」组合(SWE-bench Lite、Terminal-Bench 2.0):脚手架对成功率影响很小,却能让同一模型成本最多相差 5 倍,极简开源的 Pi 也能站上帕累托前沿。
---

## 导读

本文发布于 Arena(Arena Intelligence Inc.)的团队博客,2026 年 9 月 16 日,作者为 M. Z. Pan、S. Yang、N. Arabzadeh、W.-L. Chiang、I. Stoica 与 M. Zaharia。它回答的是编程智能体选型中的一个基础问题:模型之外,「脚手架(harness)」——即管理模型工具、上下文与任务执行的软件系统——对表现到底有多大影响?团队在 SWE-bench Lite 与 Terminal-Bench 2.0 两个开源基准上,评测了 7 个模型与 3 种脚手架(Claude Code、Codex CLI、Pi)组成的 21 个组合:每个基准随机抽 30 题、每题运行 3 次,用各基准的官方评测器判定成功,并以 10,000 次 bootstrap 重采样估计 95% 置信区间。

主要结论有三。其一,脚手架选择对任务成功率影响很小(在 SWE-bench Lite 上平均保持在 ±2% 以内),却显著影响成本:同一模型可以在最多相差 5 倍的成本下取得相近的成功率,作者把这笔多付的钱称为「脚手架税」。其二,只提供 read、write、edit、bash 四个工具的极简开源脚手架 Pi,也能在两个基准上都到达帕累托前沿。其三,模型在非厂商自家脚手架下往往同样出色:在 6 个 Anthropic 与 OpenAI 模型、两个基准的十二组比较中,有九组是由「别家」脚手架取得该模型观察到的最高成功率。

这篇文章与课程第五讲「框架与编排」直接相关:脚手架正是编排层的具体形态,本文为「脚手架值得单独评测、单独选择」提供了实证证据。文中使用的两个基准,对应站内的 SWE-bench(Jimenez 等)与 Terminal-Bench(Merrill 等)材料,也是课程作业会用到的评测;先平均、再以 bootstrap 报告置信区间并计入成本的做法,与站内《AI Agents That Matter》强调评测应报告成本与统计不确定性的主张相呼应;脚手架设计本身则可对照站内 Young 的《Effective harnesses for long-running agents》(即本文参考文献 [3])。

## 全文中译

*(Arena 博客,2026 年 9 月 16 日;作者:Arena Team)*

**HarnessTax:脚手架对编程智能体到底有多重要?**

我们在 Claude Code、Codex CLI 与 Pi 上测试了 21 个编程智能体「模型–脚手架」组合,以理解脚手架的选择对性能与成本的影响。结果显示:即使任务成功率相近,脚手架的选择也可能显著影响成本。

语言模型正在改变我们构建软件、求解计算问题的方式 [1] [2]。编程智能体通过脚手架(harness)把这些能力付诸实践——脚手架是管理模型工具、上下文与任务执行的软件系统 [3] [4]。模型为编程智能体提供核心智能,而脚手架则越来越被视为决定这份智能能否被有效利用的关键 [5] [3]。因此,选择一个编程智能体,实际上意味着同时选择一个模型和一个脚手架,即使明面上只关注模型本身 [6]。

数以百万计的人已经在使用编程智能体 [7],但脚手架选择的影响仍不清楚。**换一个脚手架,能否让同一个模型解出更多任务、或者降低成本?**

我们在 SWE-bench Lite 与 Terminal-Bench 2.0 上评测了 21 个「模型–脚手架」组合,涵盖 7 个模型与 3 种脚手架——Claude Code、Codex CLI 与 Pi [8] [9]。在这两个开源基准上,我们的研究揭示了三个出人意料的发现:

- **脚手架的选择对任务成功率影响很小,却可能显著影响我们所测基准上的成本。** 同一个模型可以在最多相差 5 倍的成本下,取得相近的成功率。
- **简单的脚手架也能有竞争力。** Pi 这个极简的*开源*脚手架,在成本与任务成功率上都可以有竞争力。
- **模型用别的脚手架,可能比用自家的表现得更好。** **所以,你的 Claude 模型也许并不需要 Claude Code…… 🤔**

我们在下文逐一考察这些发现,并将公开我们的剖析轨迹(profiling traces)。

*(图 1 注:平均 token 成本与成功率。阶梯线表示我们在每个成本水平及以下观察到的最高成功率(即帕累托前沿)。可使用按钮比较不同的模型与脚手架。)*

### 实验设置(Experiment Setup)

我们在每个基准(SWE-bench Lite 与 Terminal-Bench 2.0)上,使用相同的 30 个随机抽样任务来比较 21 个「模型–脚手架」组合。每个组合在每个任务上运行 3 次,以捕捉不同尝试之间的波动。我们从每种脚手架的原生配置出发,选用其高 effort 档位,并把每次尝试的上限设为 100 个 agent turn,以控制长时间运行的成本。回合数与 effort 档位均遵循各脚手架自身的定义。我们使用每个基准的官方评测器来度量任务是否成功。

*测量细节。* 我们先对每个任务的 3 次尝试取成本与成功的平均值,再对 30 个任务取平均。我们用 10,000 次 bootstrap 重采样估计 95% 置信区间:每次有放回地抽取 30 个任务均值,并重新计算总体均值。token 成本按 2026 年 9 月 1 日的固定直连 API 价目表计算,同一模型在所有脚手架下使用相同的价格。

在 SWE-bench Lite 上,我们屏蔽了所有任务容器的外部网络访问,禁用了 Claude Code 与 Codex 的默认 web 工具,并在 API 请求层面拒绝托管工具声明。

对 Pi,我们添加了两个包,用于配置订阅密钥并控制 agent turn。Kimi K3 经由 Fireworks AI 访问,并在全部三种脚手架下都使用该模型唯一的原生思考模式。

### 脚手架对成本的影响大于对正确性的影响(Harness affects cost more than correctness)

**同一个模型往往能在成本相差悬殊的情况下,取得相近的成功率。** GPT-5.6 Luna 在两个基准上都给出最低成本,而 Claude Fable 5 在 SWE-bench Lite 上达到最高成功率。开源权重模型 Kimi K3 在 SWE-bench Lite 上紧邻 GPT-5.6 Sol、接近帕累托前沿,在 Terminal-Bench 2.0 上也仅略低于帕累托前沿。然而,这些模型在不同脚手架之间并未表现出实质性的性能差异。Claude Fable 5 在 Claude Code 中解决了 97.8% 的尝试,在 Codex 与 Pi 中均为 96.7%,而 Claude Code 的成本约为 Pi 的两倍(\$1.33 vs \$0.67)。

**Fable 5 在 Claude Code 中比在 Pi 中取得略高的成功率,代价是约两倍的成本。** 这一成本差距并不限于 Fable 5。就各家共享的模型而言,按成本比的几何平均计算,在 SWE-bench Lite 上 Claude Code 的成本约为 Pi 的 **2.0 倍**、Codex 的 **1.6 倍**;在 Terminal-Bench 2.0 上约为 Pi 的 **1.5 倍**。与此同时,脚手架对成功率的平均影响,在 SWE-bench Lite 上保持在 **±2%** 以内,在 Terminal-Bench 2.0 上约在 **±5%** 以内。

仅仅因为使用了不同的脚手架,就要为本质上相同的质量多付钱,这就像是在支付一笔……*Harness Tax*(脚手架税)💰……[10] **而且,当你不加比较地接受某个编程智能体的默认脚手架时,你可能正在支付这种隐藏的「脚手架税」。** 因此,模型评测应当在常用脚手架之间,比较同一个模型的成本与任务成功率。

### 简单的脚手架也能有竞争力(A simple harness can be competitive)

**Pi 仅靠提供 read、write、edit、bash 四个工具,就在两个基准上都到达了帕累托前沿 [11]。** 为了理解脚手架设计如何影响开销,我们从已完成的尝试、记录的回合数与初始上下文三个方面考察成本。

*(图 2 注:累计成本–成功率曲线。我们把已完成的尝试从最便宜到最贵排序,成本相同者归为一组,然后累加其成本与成功次数,再把两个总数分别除以尝试次数。失败的尝试只增加成本、不带来成功。曲线采用九点移动平均;未平滑的端点与图 1 一致。)*

**智能体可以在回合数相近的情况下,产生相差悬殊的成本。** 在 SWE-bench Lite 上,对 Fable 5,Pi 与 Claude Code 平均每次尝试分别记录 15.4 与 15.3 个回合,但 Claude Code 只把成功率提高了 1.1%,成本却约为两倍。这意味着每个被记录回合的花费更高——尽管回合的定义在各脚手架之间并不相同。

*(图 3 注:SWE-bench Lite 上第一次主要模型调用中的上下文,以均值 ± 标准差表示。指令与工具 schema 的长度按字符数计。厂商上报的输入 token 衡量包含任务提示在内的完整初始上下文。)*

**脚手架税可以从第一次模型调用就开始。** 在全部七个模型上,Claude Code 的平均初始上下文超过 Pi 的 **10 倍**,指令更长、工具 schema 更大。这些额外的上下文可能推高成本,不过总开销还取决于缓存、生成的 token 以及后续的调用。

**Pi 与 Codex 的有效性表明,围绕现有模型开展开源脚手架研究大有可为。** 研究者无需接触专有脚手架、也无需与模型共同训练,就能在 SOTA 级编程脚手架上开展工作。更丰富的脚手架特性仍可能让其他模型、工作负载或交互形态受益。因此,脚手架的复杂度应当被当作一个经验性的权衡来对待。

### 模型在厂商自家脚手架之外也能有竞争力的表现(Models can perform competitively outside their provider's harness)

**厂商专属优化并不保证最佳配对。** 厂商有时会针对自家的编程环境优化模型:例如 OpenAI 在描述 GPT-5-Codex 时,称其在 Codex 中针对软件工程做了优化 [12]。然而,在 6 个 Anthropic 与 OpenAI 模型、两个基准的十二组比较中,**有九组是由替代脚手架取得了观察到的最高成功率**。

*(图 4 注:各模型在 Pi、Codex CLI 与 Claude Code 下、于 SWE-bench Lite 和 Terminal-Bench 2.0 上每次尝试的平均 token 成本与成功率。须线表示 95% 置信区间。绿色轮廓分别标出每个模型的最低成本与最高成功率。断开的成本条表示其数值超出了显示的坐标轴范围。)*

**这一结果超出了 Opus,也超出了 Claude Code。** 在 SWE-bench Lite 上、成本相近的情况下,Sonnet 4.6 在 Codex 中解决了 68.9% 的尝试,而在 Claude Code 中为 66.7%。GPT-5.6 Sol 在自家厂商脚手架之外也表现得有竞争力:在 Terminal-Bench 2.0 上,它在 Pi 中取得 83.3% 的成功率,而在 Codex 中为 78.9%,成本约为一半(\$0.42 vs \$0.76)。在 6 个 Anthropic 与 OpenAI 模型、两个基准的十二组比较中,**有九组是由替代脚手架取得了观察到的最高成功率**。

**这些结果表明,模型的能力是可兼容、可泛化的,能够迁移到其他脚手架上。** 厂商确实宣称对某些模型针对自家编程环境做了优化:例如 OpenAI 在描述 GPT-5-Codex 时,称其在 Codex 中针对智能体化软件工程做了优化 [12]。但我们观察到,同一家厂商并不能保证最佳配对。现实中悬而未决的问题仍然是:对一个给定的模型与工作负载,哪个脚手架能在成本与任务成功率之间给出最佳平衡。

### 结语(Ending Notes)

我们的结果显示,同一个模型可以在成本相差悬殊的情况下取得相近的成功率。**在我们所测的基准上,简单的开源脚手架可以有竞争力,模型在自家脚手架之外也能表现良好。** 当我们只盯着任务成功率时,脚手架税可能被悄然忽视。

跨模型来看,Pi 与 Codex 往往能以低于 Claude Code 的成本取得相近的成功。这些发现可能仅限于我们所测的两个开源基准——模型在训练中可能见过它们。在其他基准与工作负载上,结果可能有所不同。

许多已有工作,包括我们在检索智能体上的工作 [13],都表明了把模型与系统配置放在一起选择的价值。鉴于编程智能体使用的规模与普及程度,脚手架的选择对它们而言是一个更加紧迫的问题。自然的下一步,是在真实的开发工作流中评测脚手架并自动完成其选择——在这些工作流中,需求不断演变,开发者会提供反馈 [14],任务会跨越多个会话延续 [3]。

更宏观地说,是否需要不同的脚手架,取决于编程智能体所扮演的角色。对于日常任务,编程智能体本质上是模型智能的接口:它们管理上下文、访问工具并执行任务 [15]。随着模型能力变得更强,编程智能体可能不再需要今天这么多的支撑结构(scaffolding)。因此,通用编程智能体应当优先考虑成本效率与可靠性,因为许多任务可能并不需要花哨的附加功能。而对于处于模型能力边界上的更难问题——包括科学发现——(编程)智能体仍可能受益于那些提供结构化引导的脚手架,帮助其探索想法、评估候选方案并从反馈中学习。脚手架研究可以被看作帮助模型推进知识边界的一种途径,并在此过程中开启智能的下一段进程。不过,这些配置决策不应该由用户自己来做。我们应当设想一种重新设计的脚手架:它能随任务的展开而自适应,同时保持通用性。

### 引用(Citation)

如果 HarnessTax 对你的研究或工作有帮助,请按如下格式引用本项目:

> Pan, M. Z., Yang, S., Arabzadeh, N., Chiang, W.-L., Stoica, I., & Zaharia, M. (2026). HarnessTax: How Much Does Harness Matter for Coding Agents? https://harnesstax.github.io/

### 致谢(Acknowledgement)

作者感谢 Amazon AI Fellowship 提供 AWS 算力额度,感谢 Arena Intelligence 为剖析实验赞助 API 访问,感谢 Laude 提供 Anthropic API 额度。作者感谢 Michael Chang 与 Tyler Griggs 为其研究提供 AI 订阅支持,感谢 Mert Cemri 对这篇博客提出宝贵反馈。

我们实验室的研究得到 Accenture、AMD、Anyscale、Broadcom Inc.、Google、IBM、Intel、Intesa Sanpaolo、Lambda、Mibura Inc.、Samsung SDS 与 SAP 的资助。我们对所有支持开放研究的方面表示感谢。

### 参考文献

[1] Saffron Huang et al. “How AI Is Transforming Work at Anthropic.” Anthropic Research, December 2, 2025.

[2] AlphaEvolve team. “AlphaEvolve: A Gemini-powered coding agent for designing advanced algorithms.” Google DeepMind, May 14, 2025.

[3] Justin Young. “Effective harnesses for long-running agents.” Anthropic Engineering, November 26, 2025.

[4] Michael Bolin. “Unrolling the Codex agent loop.” OpenAI Engineering, January 23, 2026.

[5] John Yang et al. “SWE-agent: Agent-Computer Interfaces Enable Automated Software Engineering.” NeurIPS, 2024.

[6] Vinay Gaba, Ankit Mathur, Rishabh Singh, Patrick Wendell, and Matei Zaharia. “Benchmarking Coding Agents on Databricks’ Multi-Million Line Codebase.” Databricks, July 8, 2026.

[7] OpenAI. “Codex is becoming a productivity tool for everyone.” June 2, 2026.

[8] Carlos E. Jimenez, John Yang, and Jiayi Geng. “SWE-bench Lite.” Official benchmark description. Accessed September 16, 2026.

[9] Mike A. Merrill et al. “Terminal-Bench: Benchmarking Agents on Hard, Realistic Tasks in Command Line Interfaces.” arXiv:2601.11868, January 17, 2026.

[10] Siddharth Sambharia. “The Harness Tax: The Dead Weight Inside Your Coding Agent.” Portkey, April 13, 2026.

[11] Pi contributors. “Pi coding agent.” GitHub README. Accessed September 16, 2026.

[12] OpenAI. “Introducing upgrades to Codex.” September 15, 2025.

[13] Melissa Z. Pan, Negar Arabzadeh, Mathew Jacob, Fiodar Kazhamiaka, Esha Choukse, and Matei Zaharia. “Natural Language Query to Configuration for Retrieval Agents.” arXiv:2605.27361, May 26, 2026.

[14] Yifan Wu et al. “SWE-Together: Evaluating Coding Agents in Interactive User Sessions.” arXiv:2606.29957, June 29, 2026.

[15] Anthropic. “How Claude Code works.” Claude Code documentation. Accessed September 16, 2026.

## 要点速览

- **实验设计**:7 个模型 × 3 种脚手架(Claude Code、Codex CLI、Pi)共 **21** 个组合;每个基准随机 **30** 题、每题跑 **3** 次,单次尝试上限 **100** 个 agent turn,用各基准官方评测器判分。
- **核心发现「脚手架税」**:同一模型可以在成功率相近时付出最多 **5 倍**的成本;不加比较地接受编程智能体的默认脚手架,可能就在支付这笔隐藏的税。
- **成本差距量化**:按成本比的几何平均,在 SWE-bench Lite 上 Claude Code 的成本约为 Pi 的 **2.0 倍**、Codex 的 **1.6 倍**;在 Terminal-Bench 2.0 上约为 Pi 的 **1.5 倍**。
- **对成功率的影响很小**:脚手架对成功率的平均影响在 SWE-bench Lite 上保持在 **±2%** 以内,在 Terminal-Bench 2.0 上约在 **±5%** 以内。
- **典型案例**:Claude Fable 5 在 Claude Code 中解决 **97.8%** 的尝试,在 Codex 与 Pi 中均为 **96.7%**,但成本约为 **\$1.33** vs **\$0.67**(约两倍)。
- **简单脚手架能打**:Pi 仅靠 read、write、edit、bash 四个工具就在两个基准上到达帕累托前沿;Fable 5 在 Pi 与 Claude Code 下平均每次尝试 **15.4** vs **15.3** 个回合,成功率只差 **1.1%**。
- **初始上下文差距**:在全部七个模型上,Claude Code 的平均初始上下文超过 Pi 的 **10 倍**,指令更长、工具 schema 更大。
- **别家脚手架可能更好**:在 6 个 Anthropic/OpenAI 模型、两个基准的十二组比较中,**九组**由非厂商脚手架拿到最高成功率;例如 Sonnet 4.6 在 Codex **68.9%** vs Claude Code **66.7%**,GPT-5.6 Sol 在 Pi **83.3%** vs Codex **78.9%**(成本 **\$0.42** vs **\$0.76**)。
- **口径与局限**:token 价格采用 2026 年 9 月 1 日的固定直连 API 价目表,置信区间为 95%(10,000 次 bootstrap 重采样);结论限于两个开源基准,模型可能已在训练中见过,换基准或换工作负载结论可能不同。
