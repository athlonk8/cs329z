---
title: "AI Agents That Matter"
title_zh: "AI Agents That Matter:重要的 AI 智能体"
authors: Sayash Kapoor, Benedikt Stroebl, Zachary S. Siegel, Nitya Nadgir, Arvind Narayanan
venue: "TMLR 2025 · Princeton University"
kind: paper
tags: 智能体评估,基准测试,成本控制,联合优化,过拟合与留出集,可复现性
summary: 对智能体评估的系统批评:只看准确率使 SOTA 智能体复杂而昂贵,HumanEval 上简单基线以低近两个数量级的成本比肩 SOTA;HotPotQA 联合优化降本 53%/41%;主张成本可控、区分模型与下游评估、按泛化层级配留出集。
---

## 导读

「AI 智能体该怎么评估?」是这篇 TMLR 2025 论文要回答的问题。智能体的发展由基准测试驱动,但普林斯顿的作者们对现有智能体基准与评估实践做了一次系统体检,发现四大缺陷正在把领域带偏:只看准确率、模型评估与下游评估被混为一谈、留出集缺失、评估不可复现。标题一语双关——重要的是「在真实世界有用的智能体」,而不只是「在基准上准确的智能体」。

核心主张是把成本变成与准确率并列的一等指标。作者重跑了 HumanEval 排行榜上的 LDB、LATS、Reflexion,发现它们并不比三个随手构造的简单基线(重试、升温、升级)更准,而成本相差近两个数量级——Reflexion 与 LDB 贵 50% 以上,LATS 贵 50 倍以上。沿此思路,他们改造 DSPy 并用 Optuna 做成本-准确率联合优化,在 HotPotQA 上保持准确率的同时把 GPT-3.5 的可变成本降低 53%、Llama-3-70B 降低 41%。论文进一步给出:NovelQA 的一次性问答会高估 RAG 真实成本约十倍;17 个智能体基准中,领域通用基准仅 1/8 有恰当留出任务;WebArena 榜首 STeP 的 35.8% 靠硬编码策略;简单人类反馈能把 GPT-4 编程成绩从 0% 拉到 86% 以上。

把它放在「课程导论」一讲,是因为它为整门课立了评估的规矩:后面每一讲介绍具体智能体(ReAct、Reflexion、CodeAct 等)时,都应带着「性能提升花了几美元、是否对基准过拟合」的眼光去读。这也正是「从模型到复合 AI 系统」的转向中,工程上最容易被忽视的一环。

## 全文对照翻译

> **译注**:译文覆盖摘要、第 1-7 节与致谢(原文第 1-12 页);参考文献与附录 A-C 未收录。第 1 页标题、摘要与引言在自动提取中相互串行,第 6 页图 2 的表注混入正文,均已对照 PDF 原文修正;表 1 的单元格内容未收录、仅译出表注;个别原文笔误(如 makes it is hard)按原样保留。

### 1 引言(Introduction)

::: en
AI Agents That Matter. Sayash Kapoor∗, Benedikt Stroebl∗, Zachary S. Siegel, Nitya Nadgir, Arvind Narayanan Abstract. AI agents are an exciting new research direction, and agent development is driven by benchmarks. Our analysis of current agent benchmarks and evaluation practices reveals several shortcomings that hinder their usefulness in real-world applications. First, there is a narrow focus on accuracy without attention to other metrics. As a result, SOTA agents are needlessly complex and costly, and the community has reached mistaken conclusions about the sources of accuracy gains. Our focus on cost in addition to accuracy motivates the new goal of jointly optimizing the two metrics. We design and implement one such optimization, showing its potential to greatly reduce cost while maintaining accuracy. Second, the benchmarking needs of model and downstream developers have been conflated, making it hard to identify which agent would be best suited for a particular application. Third, many agent benchmarks have inadequate holdout sets, and sometimes none at all. This has led to agents that are fragile because they take shortcuts and overfit to the benchmark in various ways. We prescribe a principled framework for avoiding overfitting. Finally, there is a lack of standardization in evaluation practices, leading to a pervasive lack of reproducibility. We hope that the steps we introduce for addressing these shortcomings will spur the development of agents that are useful in the real world and not just accurate on benchmarks. Compound AI systems, or AI agents, are becoming an important research direction. Zaharia et al. [63] argue that “compound AI systems will likely be the best way to maximize AI results in the future, and might be one of the most impactful trends in AI in 2024.” Over a dozen agent benchmarks have been released, spanning domains such as web interaction [66], programming [21] and tool use [39]. Many benchmarks developed for LLM evaluation have also been used for agent evaluation.
:::

《AI Agents That Matter》(重要的 AI 智能体)。Sayash Kapoor∗、Benedikt Stroebl∗、Zachary S. Siegel、Nitya Nadgir、Arvind Narayanan 摘要 AI 智能体(agent)是一个令人振奋的新研究方向,而智能体的发展由基准测试(benchmark)驱动。我们对当前智能体基准测试与评估实践的分析揭示了若干妨碍其在真实世界应用中发挥作用的缺陷。其一,狭隘地只关注准确率而忽视其他指标,其结果是 SOTA(最先进)智能体不必要地复杂且昂贵,社区也对准确率提升的来源得出了错误结论。在准确率之外引入对成本的关注,催生了联合优化这两个指标的新目标。我们设计并实现了一个这样的优化,展示了其在保持准确率的同时大幅降低成本的潜力。其二,模型开发者与下游开发者(downstream developer)的基准测试需求被混为一谈,使人难以识别哪个智能体最适合某个特定应用。其三,许多智能体基准测试的留出集(holdout set)不足,有时甚至完全没有,由此产生了脆弱的智能体——它们以各种方式走捷径、对基准过拟合(overfit)。我们给出了避免过拟合的原则性框架。最后,评估实践缺乏标准化,导致普遍缺乏可复现性。我们希望,我们为应对这些缺陷而提出的步骤,将促进那些在真实世界中有用、而不只是在基准上准确的智能体的发展。复合 AI 系统(compound AI systems),即 AI 智能体,正在成为一个重要的研究方向。Zaharia 等 [63] 认为,“复合 AI 系统很可能是未来最大化 AI 成果的最佳方式,并且可能是 2024 年 AI 领域最具影响力的趋势之一。”已有十余个智能体基准测试发布,覆盖网页交互 [66]、编程 [21] 与工具使用 [39] 等领域。许多为 LLM 评估开发的基准测试也被用于智能体评估。

::: en
Agent evaluation differs from language model evaluation in fundamental ways. Agents can be used on tasks that are harder, more realistic, have more real-world utility, and usually don’t have a single correct answer. For example, agents can use the command line to carry out tasks; SWE-Agent even includes its own agent-computer interface [59]. Agents can cost much more than a single model call. For example, the authors of SWE-Agent capped each run of the agent at \$4 USD, which translates to hundreds of thousands of language model tokens. As a result, agent benchmarking comes with distinct challenges. This paper empirically demonstrates these challenges and provides recommendations for addressing them. Specifically, we make five contributions.
:::

智能体评估与语言模型评估存在根本差异。智能体可以用于更难、更真实、更具现实效用、且通常没有唯一正确答案的任务。例如,智能体可以用命令行来执行任务;SWE-Agent 甚至自带一个智能体-计算机界面 [59]。智能体的成本可能远高于单次模型调用。例如,SWE-Agent 的作者把智能体每次运行的费用上限设为 4 美元,这折合数十万语言模型词元(token)。因此,智能体基准测试带来了独特的挑战。本文以实证方式展示这些挑战,并给出应对建议。具体而言,我们做出五项贡献。

### 1 AI 智能体评估必须控制成本(AI agent evaluations must be cost-controlled (Section 2))

::: en
The language models underlying most AI agents are stochastic. This means simply calling the underlying model multiple times can increase accuracy [27, 6, 26]. We introduce three new simple baseline agents and empirically show that they outperform many SoTA complex agent architectures on HumanEval [64, 65, 44] while costing much less. Therefore, agent evaluations must be cost-controlled; otherwise it will encourage researchers to develop extremely costly agents just to claim they topped the leaderboard. 2. Jointly optimizing accuracy and cost can yield better agent design (Section 3). Visualizing evaluation results as a Pareto curve of accuracy and inference cost opens up a new space of agent design: jointly optimizing the two metrics. We modify the DSPy framework [24] for joint optimization, lowering cost while maintaining accuracy on HotPotQA [60].
:::

大多数 AI 智能体底层的语言模型是随机的(stochastic)。这意味着仅仅多次调用底层模型就能提高准确率 [27, 6, 26]。我们引入三个新的简单基线智能体,并以实证表明它们在 HumanEval [64, 65, 44] 上以低得多的成本胜过许多 SOTA 复杂智能体架构。因此,智能体评估必须控制成本(cost-controlled);否则会鼓励研究者开发极其昂贵的智能体,只为宣称自己登上了排行榜(leaderboard)榜首。2. 联合优化准确率与成本可带来更好的智能体设计(第 3 节)。把评估结果可视化为准确率与推理成本的帕累托曲线(Pareto curve),开辟了智能体设计的新空间:联合优化这两个指标。我们修改 DSPy 框架 [24] 进行联合优化,在 HotPotQA [60] 上降低成本的同时保持准确率。

::: en
3. Model developers and downstream developers have distinct benchmarking needs (Section 4).
:::

3. 模型开发者与下游开发者的基准测试需求各不相同(第 4 节)。

::: en
Through a case study of NovelQA [53], we show how benchmarks meant for model evaluation can be misleading when used for downstream evaluation. We argue that downstream evaluation should account for dollar costs, rather than proxies for cost such as the number of model parameters. 4. Agent benchmarks enable shortcuts (Section 5). We show that many types of overfitting to agent benchmarks are possible. We identify 4 levels of generality of agents and argue that different types of hold-out samples are needed based on the desired level of generality. Without proper hold-outs, agent developers can take shortcuts, even unintentionally. We illustrate this with a case study of the WebArena benchmark [66].
:::

通过对 NovelQA [53] 的案例研究,我们展示了为模型评估(model evaluation)设计的基准在被用于下游评估(downstream evaluation)时会如何产生误导。我们主张下游评估应计入美元成本,而不是使用诸如模型参数量之类的成本代理指标。4. 智能体基准测试允许走捷径(shortcut)(第 5 节)。我们展示了对智能体基准测试的许多种过拟合都是可能的。我们识别出智能体的 4 个泛化层级,并论证应根据所期望的泛化程度使用不同类型的留出(hold-out)样本。没有恰当的留出集,智能体开发者就可能走捷径,甚至是无意的。我们以 WebArena 基准 [66] 的案例研究来说明这一点。

### 5 智能体评估缺乏标准化与可复现性(Agent evaluations lack standardization and reproducibility (Section 6))

::: en
We found pervasive shortcomings in the reproducibility of WebArena and HumanEval evaluations (Table A6). These errors inflate accuracy estimates and lead to overoptimism about agent capabilities.
:::

我们发现 WebArena 与 HumanEval 评估的可复现性存在普遍缺陷(表 A6)。这些错误推高了准确率估计,导致对智能体能力的过度乐观。

::: en
The overarching goal of our work is to stimulate the development of agents that are useful in the real world and not just accurate on benchmarks. (1) and (2) above do this by incorporating metrics beyond accuracy into agent evaluation and optimization; (4) and (5) do so by improving precision about what a benchmark aims to measures and ensuring that it actually measures that; and (3) does both.
:::

我们工作的总体目标是促进那些在真实世界中有用、而不只是在基准上准确的智能体的发展。上文 (1) 与 (2) 通过在智能体评估与优化中纳入准确率之外的指标来实现这一点;(4) 与 (5) 通过更精确地刻画基准意欲测量什么、并确保它确实测量了该内容来实现这一点;(3) 则两者兼顾。

### 1.1 什么是 AI 智能体?(What is an AI agent?)

::: en
In traditional AI, agents are defined as entities that perceive and act upon their environment [40]. In the LLM era, the term is used in a narrower way (a thermostat would qualify as an agent under the traditional definition). Many researchers have tried to formalize the community’s intuitive understanding of what constitutes an agent in the context of language-model-based systems. Many of them view it as a spectrum — sometimes denoted by the term ‘agentic’ [38] — rather than a binary definition of an agent. We agree with this perspective. Since there are already many definitions, we do not provide a new one, but rather identify the factors that cause an AI system to be considered more agentic according to existing definitions. We found three clusters of factors.
:::

在传统 AI 中,智能体被定义为感知环境并对环境施加作用的实体 [40]。在 LLM 时代,这个术语在更窄的意义上使用(按传统定义,恒温器也能算作智能体)。许多研究者试图把社区对“基于语言模型的系统中什么构成智能体”的直觉理解形式化。其中许多人把它看作一个光谱——有时用“agentic(具智能体性)”一词表示 [38]——而不是对智能体的二元定义。我们同意这一视角。既然定义已经很多,我们不再提出新定义,而是识别出按现有定义会让一个 AI 系统被视为更具智能体性的因素。我们找到了三类因素。

::: en
• Environment and goals. The more complex the environment — e.g. range of tasks and domains, multi-stakeholder, long time horizon, unexpected changes — the more AI systems operating in that environment are agentic [41, 14]. Systems that pursue complex goals without being instructed on how to pursue the goal are more agentic [41, 4, 14]. • User interface and supervision. AI systems that can be instructed in natural language and act autonomously on the user’s behalf are more agentic [14]. In particular, systems that require less user supervision are more agentic [41, 4, 14]. We discuss the user supervision aspect in more detail in Section 5.2. • System design: Systems that use design patterns such as tool use (e.g., web search, programming) or planning (e.g., reflection, subgoal decomposition) are more agentic [57, 38]. Systems whose control flow is driven by an LLM, and hence dynamic, are more agentic [57, 5].
:::

• 环境与目标。环境越复杂——例如任务与领域范围广、涉及多方利益相关者、时间长、存在意外变化——在该环境中运行的 AI 系统就越具智能体性 [41, 14]。在未被指示如何追求目标的情况下追求复杂目标的系统更具智能体性 [41, 4, 14]。• 用户界面与监督。能用自然语言接受指令、并代表用户自主行动的 AI 系统更具智能体性 [14]。尤其是,所需用户监督越少的系统越具智能体性 [41, 4, 14]。我们在第 5.2 节更详细地讨论用户监督这一方面。• 系统设计:使用工具使用(如网页搜索、编程)或规划(如反思、子目标分解)等设计模式的系统更具智能体性 [57, 38];控制流由 LLM 驱动、因而是动态的系统更具智能体性 [57, 5]。

### 2 AI 智能体评估必须控制成本(AI agent evaluations must be cost-controlled)

### 2.1 最大化准确率可能导致无上限的成本(Maximizing accuracy can lead to unbounded cost)

::: en
Calling language models repeatedly and taking a majority vote can lead to non-trivial increases in accuracy across benchmarks like GSM-8K, MATH, Chess, and MMLU [26, 6, 48].
:::

反复调用语言模型并取多数表决,可以在 GSM-8K、MATH、Chess 和 MMLU 等基准上带来不容忽视的准确率提升 [26, 6, 48]。

::: en
When the agent environment has easy signals to check if an answer is correct, repeatedly retrying can lead to even more compelling performance gains [51]. Li et al. [27] showed that the accuracy of AlphaCode increases from close to 0% zero-shot to over 15% with 1,000 retries and over 30% with a million retries (accuracy is measured by how often one of the top 10 answers generated by the model is correct). Thus, there is seemingly no limit to the amount of inference compute that can increase accuracy, and increasing the generation budget has been shown to improve performance in various applications [56]. Coding competitions often include signals of correctness, such as test cases to check if a given solution is correct. Agent developers can keep sampling from an underlying model until the solution passes the test cases. Our results below show that this is true for HumanEval.
:::

当智能体环境中有便于检查答案是否正确的信号时,反复重试能带来更加惊人的性能提升 [51]。Li 等 [27] 表明,AlphaCode 的准确率从零样本下的接近 0%,到 1,000 次重试后超过 15%、100 万次重试后超过 30%(准确率按模型生成的前 10 个答案之一正确的频率来度量)。如此看来,能提升准确率的推理计算量似乎没有上限,而且已有工作表明增大生成预算可在各种应用中改善性能 [56]。编程竞赛通常包含正确性信号,例如检查给定解是否正确的测试用例。智能体开发者可以持续从底层模型采样,直到解通过测试用例。我们下面的结果表明,对 HumanEval 来说确实如此。

### 2.2 用帕累托曲线可视化准确率-成本权衡(Visualizing the accuracy-cost tradeoff using a Pareto curve)

::: en
In the last year, many agents have been claimed to achieve state-of-the-art accuracy on coding tasks. But at what cost? To visualize the tradeoff, we re-evaluated the accuracy of three agents.
:::

过去一年里,许多智能体被宣称在编程任务上达到了最先进的准确率。但代价是什么?为了将这一权衡可视化,我们重新评估了三个智能体的准确率。

::: en
Specifically, we included agents from the HumanEval leaderboard on PapersWithCode that share their code publicly [7]: LDB [64], LATS [65], and Reflexion [44]. 1 These agents rely on running the code generated by the model, and if it fails the test cases provided with the problem description, they try to debug the code [64], look at alternative paths in the code generation process [65], or “reflect” on why the model’s outputs were incorrect before generating another solution [44, 65, 64].
:::

具体而言,我们纳入了 PapersWithCode 上 HumanEval 排行榜中公开了代码的智能体 [7]:LDB [64]、LATS [65] 与 Reflexion [44]。1 这些智能体依赖运行模型生成的代码,如果代码未通过题目描述所附的测试用例,它们会尝试调试代码 [64]、查看代码生成过程中的其他路径 [65],或者在生成另一个解之前“反思”模型输出为何不正确 [44, 65, 64]。

::: en
We also evaluated the cost and time requirements of running these agents. In addition, we calculated the accuracy, cost, and running time of a few simple baselines.
:::

我们还评估了运行这些智能体的成本与时间需求。此外,我们计算了几个简单基线的准确率、成本与运行时间。

::: en
• GPT-3.5 and GPT-4 models (zero shot; no agent architecture) • Retry: We repeatedly invoke a model with the temperature set to zero, up to five times, if it fails the test cases provided with the problem description. Retrying makes sense because LLMs aren’t deterministic even at temperature zero (Appendix A.1). • Warming: This is the same as the retry strategy, but we gradually increase the temperature of the underlying model with each run, from 0 to 0.5. This increases the stochasticity of the model and, we hope, increases the likelihood that at least one of the retries will succeed. • Escalation: We start with a cheap model (Llama-3 8B) and escalate to more expensive models (GPT-3.5, Llama-3 70B, GPT-4) if we encounter a test case failure.
:::

• GPT-3.5 与 GPT-4 模型(零样本;无智能体架构) • 重试(Retry):我们把温度设为零反复调用模型,最多五次,前提是它未通过题目描述所附的测试用例。重试是有道理的,因为即使在温度为零时 LLM 也并非确定性的(附录 A.1)。 • 升温(Warming):与重试策略相同,但我们每次运行时逐渐提高底层模型的温度,从 0 升到 0.5。这会增加模型的随机性,我们希望这样能提高至少一次重试成功的可能性。 • 升级(Escalation):我们从便宜的模型(Llama-3 8B)开始,遇到测试用例失败时升级到更贵的模型(GPT-3.5、Llama-3 70B、GPT-4)。

::: en
We use the modified benchmark version of HumanEval provided with the LDB paper [64] since it includes example test cases for all 164 tasks (in the original benchmark, example test cases are provided for only 161 of 164 tasks, as detailed in Section 6).
:::

我们使用 LDB 论文 [64] 提供的修改版 HumanEval 基准,因为它为全部 164 个任务都提供了示例测试用例(原基准中,164 个任务里只有 161 个提供了示例测试用例,详见第 6 节)。

### 2.3 二维评估带来出人意料的洞见(Two-dimensional evaluation yields surprising insights)

::: en
Fig. 1 shows our main results for this section. Note that an agent is on the Pareto frontier if there is no other agent that has significantly better performance on both dimensions simultaneously (see Appendix A.1). 2 “State-of-the-art” agent architectures for HumanEval do not outperform simple baselines. There is no significant accuracy difference between our warming strategy and the best-performing agent architecture. In fact, we are not aware of any papers that compare their proposed agent architectures with any of the last three of our simple baselines on HumanEval (retry, warming, escalation).3 Agents differ drastically in terms of cost. For substantially similar accuracy, the cost can differ by almost two orders of magnitude. Yet, the cost of running these agents isn’t a top-line metric reported in any of these papers. Reflexion and LDB cost over 50% more than the warming strategy, and LATS over 50 times more (all these costs are entirely or predominantly from calls to GPT-4, so these ratios will be stable even if model costs change). Meanwhile, the escalation strategy strictly improves accuracy while costing less than half of LDB (GPT-3.5). ¹Reflexion is absent from the PapersWithCode leaderboard, but it has a reported accuracy of 91% (higher than any other agents with publicly available code apart from LDB and LATS), so we included it in our analysis. AgentCoder, listed as the top-performing agent, did not include a link to the code on the benchmark at the time of our analysis (late April 2024), nor did it include a link to the code in the paper, so we did not include it.
:::

图 1 展示了我们本节的主要结果。注意,如果一个智能体位于帕累托前沿(Pareto frontier)上,则不存在在两个维度上同时显著更优的其他智能体(见附录 A.1)。2 “最先进的”HumanEval 智能体架构并不胜过简单基线。我们的升温策略与表现最好的智能体架构之间没有显著的准确率差异。事实上,据我们所知,没有任何论文在 HumanEval 上把自己提出的智能体架构与我们后三个简单基线(重试、升温、升级)中的任何一个作过比较。3 各智能体在成本上差异巨大:在准确率大体相当的情况下,成本可以相差近两个数量级;然而,运行这些智能体的成本在任何一篇这些论文中都不是首要报告指标。Reflexion 与 LDB 比升温策略贵 50% 以上,LATS 贵 50 倍以上(所有这些成本完全或主要来自对 GPT-4 的调用,因此这些比值即使模型成本发生变化也会保持稳定)。与此同时,升级策略以不到 LDB(GPT-3.5)一半的成本,严格提升了准确率。[脚注 1:Reflexion 不在 PapersWithCode 排行榜上,但其报告的准确率为 91%(高于除 LDB 与 LATS 之外任何其他有公开代码的智能体),因此我们将其纳入分析。AgentCoder 虽被列为表现最佳的智能体,但截至我们分析时(2024 年 4 月下旬),它在基准测试页面与论文中都没有给出代码链接,故未纳入。]

::: en
We constrain the Pareto frontier to be convex, because given two points $a$ and $b$ on the graph corresponding to agents A and B, we can always linearly interpolate between them by creating a new agent that invokes A with probability $p$ and B with probability $1 - p$. Hence, for instance, zero-shot GPT-4 is not on the frontier.
:::

**脚注** 我们把帕累托前沿约束为凸的:因为对于图上分别对应智能体 A 与 B 的两点 $a$ 与 $b$,总可以通过构造一个以概率 $p$ 调用 A、以概率 $1-p$ 调用 B 的新智能体,在两者之间线性插值。因此,例如零样本 GPT-4 就不在前沿上。

::: en
Chen et al. [6] do compare the effect of retrying the same model multiple times on HumanEval, but they do not test the performance of GPT-4, nor do they argue for a specific complex agent architecture.
:::

**脚注** Chen 等 [6] 确实比较了在 HumanEval 上多次重试同一模型的效果,但他们没有测试 GPT-4 的性能,也没有为任何具体的复杂智能体架构进行论证。

::: en
Figure 1: Our simple baselines offer Pareto improvements over SOTA agents. We run each agent five times and report the mean accuracy and the mean total cost on the 164 HumanEval problems. Where results for LDB have two models/agents in parenthesis, they indicate the language model or agent used to generate the code, followed by the language model used to debug the code. Where they have just one, they indicate that the same model was used to both generate the code and debug it. Note the nonstandard axes; In Appendix A, we show our results with the full y-axis as well as error bars and provide additional details. Robustness checks are contained in Appendix A.2. Section 4 explains why we measure dollar costs instead of using proxies for cost such as the amount of compute used.
:::

**图 1**:我们的简单基线相比 SOTA 智能体带来帕累托改进。我们在 164 道 HumanEval 题目上把每个智能体运行五次,报告平均准确率与平均总成本。当 LDB 的结果括号里有两个模型/智能体时,前者表示用于生成代码的语言模型或智能体,后者表示用于调试代码的语言模型;只有一个时,表示生成代码与调试代码用的是同一个模型。注意坐标轴是非标准的;在附录 A 中,我们给出了带完整 y 轴与误差棒的结果以及更多细节。稳健性检验见附录 A.2。第 4 节解释我们为何度量美元成本,而不使用诸如所用计算量之类的成本代理指标。

::: en
Lack of evidence that System 2 approaches are responsible for performance gains. Since papers proposing new agents haven’t adequately tested simple baselines, it has led to widespread beliefs in the community that complex ideas like planning, reflection, and debugging are responsible for accuracy gains. Based on our findings, the question of whether debugging, reflection, and other such “System 2” approaches [22] are useful for code generation remains open, in line with other recent findings [50, 18]. In addition, the over-optimism about System 2 approaches is exacerbated by a lack of reproducibility and standardization that we report in Section 6. Failing to identify the sources of empirical gains is a longstanding issue in ML and related fields [29, 16].
:::

缺乏证据表明“系统 2”(System 2)方法是性能提升的来源。由于提出新智能体的论文没有充分测试简单基线,社区普遍相信规划、反思、调试这类复杂想法才是准确率提升的原因。基于我们的发现,调试、反思以及其他“系统 2”方法 [22] 对代码生成是否有用仍是一个悬而未决的问题,这与近期的其他发现一致 [50, 18]。此外,我们在第 6 节报告的可复现性与标准化缺失,加剧了对“系统 2”方法的过度乐观。未能识别实证提升的来源,是机器学习及相关领域的一个长期问题 [29, 16]。

::: en
It is possible that System 2 techniques will be useful on harder programming tasks than those represented in HumanEval, such as SWE-bench [21].
:::

“系统 2”技术有可能在比 HumanEval 所代表的更难的编程任务上发挥作用,例如 SWE-bench [21]。

::: en
To summarize this section, useful agent evaluations must control for cost — even if we ultimately don’t care about cost and only about identifying innovative agent designs. Accuracy alone cannot identify progress because it can be improved by scientifically meaningless methods such as retrying.
:::

总结本节:有用的智能体评估必须控制成本——即使我们最终并不在乎成本、只在乎识别有创新的智能体设计。单靠准确率无法识别进步,因为它可以被重试这类在科学上毫无意义的方法所抬高。

### 3 联合优化成本与准确率可带来更好的智能体设计(Jointly optimizing cost and accuracy can yield better agent designs)

::: en
Visualizing the cost and accuracy of agents as a Pareto frontier opens up a new space for agent design: jointly optimizing cost and accuracy, which can lead to agents that cost less while maintaining accuracy. This formalization is fully generalizable to other desiderata of agent design, such as latency.
:::

把智能体的成本与准确率可视化为帕累托前沿,为智能体设计开辟了新空间:联合优化成本与准确率,从而得到成本更低同时保持准确率的智能体。这一形式化可以完全推广到智能体设计的其他合意目标(desiderata),例如时延。

::: en
The total cost of running an agent includes fixed and variable costs. Fixed costs are one-time expenses incurred when optimizing the agent’s hyperparameters (temperate, prompt, etc.) for a given task. Variable costs are incurred each time the agent is run and depend on the number of input and output tokens. The more an agent is used, the more the variable cost dominates (Appendix B).
:::

运行智能体的总成本包括固定成本与可变成本。固定成本是针对给定任务优化智能体超参数(温度、提示词等)时产生的一次性开销。可变成本在每次运行智能体时产生,取决于输入与输出词元的数量。智能体被使用得越多,可变成本越占主导(附录 B)。

::: en
Joint optimization allows us to trade off the fixed and variable costs of running an agent. By spending more upfront on the one-time optimization of agent design, we can reduce the variable cost of running an agent (e.g., by finding shorter prompts and few-shot examples while maintaining accuracy).
:::

联合优化让我们可以在运行智能体的固定成本与可变成本之间做权衡。通过在一次性优化智能体设计上预先投入更多,我们可以降低运行智能体的可变成本(例如,在保持准确率的前提下找到更短的提示词与少样本示例)。

::: en
As an illustration of the potential of joint optimization, we modify the DSPy framework [24] and evaluate it on the HotPotQA benchmark [60]. We chose HotPotQA because is one of the benchmarks used to illustrate the effectiveness of DSPy in the original paper and has been featured in several official tutorials by the developers. We used the Optuna hyperparameter optimization framework [2] to search for few-shot examples to be included with an agent that minimizes cost while maintaining accuracy. Note that we expect more complex joint optimization approaches to vastly outperform our approach. Our results are only a starting point intended illustrate the vast, underexplored design space in agent design enabled by joint optimization.
:::

作为联合优化潜力的示例,我们修改了 DSPy 框架 [24],并在 HotPotQA 基准 [60] 上进行评估。我们选择 HotPotQA 是因为它是原论文中用来展示 DSPy 有效性的一组示例基准之一,也被开发者的多个官方教程采用。我们用 Optuna 超参数优化框架 [2] 搜索要纳入智能体的少样本示例,使其在保持准确率的同时最小化成本。请注意,我们预期更复杂的联合优化方法会大幅胜过我们的做法。我们的结果只是一个起点,意在展示联合优化为智能体设计开启的广阔而未被充分探索的设计空间。

### 3.1 HotPotQA 评测设置(HotPotQA evaluation setup)

::: en
We implement several agent designs to evaluate performance on multi-hop question-answering using DSPy. For retrieval, we use ColBERTv2 to query Wikipedia based on the HotPotQA task specification [60]. Performance is evaluated by comparing whether the agent successfully retrieved all ground-truth documents that are part of the HotPotQA task. We use 100 samples from the HotPotQA training set to optimize the DSPy pipelines and 200 samples from the evaluation set to evaluate the results (this is consistent with the implementation of the DSPy pipelines provided by the developers to illustrate efficacy at multi-hop retrieval). We evaluate five agent architectures: • Uncompiled: We do not optimize the agent’s prompt or include instructions on formatting HotPotQA queries. Each prompt only contains the instructions for the task and the main content (i.e., question, context, reasoning) but no few-shot examples or formatting instructions.
:::

我们用 DSPy 实现了多种智能体设计来评估多跳问答的性能。检索方面,我们依据 HotPotQA 任务规范 [60] 用 ColBERTv2 查询维基百科。性能的评估方式是比较智能体是否成功检索到 HotPotQA 任务所含的全部真实(ground-truth)文档。我们用 HotPotQA 训练集中的 100 个样本来优化 DSPy 流水线,用评估集中的 200 个样本来评估结果(这与开发者提供的、用于说明多跳检索有效性的 DSPy 流水线实现一致)。我们评估五种智能体架构: • 未编译(Uncompiled):我们不优化智能体的提示词,也不加入关于 HotPotQA 查询格式的指令。每个提示词只包含任务说明与主要内容(即问题、上下文、推理),没有少样本示例或格式指令。

::: en
• Formatting instructions only: This is the same as the uncompiled baseline, but we add instructions on how to format generated outputs for writing retrieval queries.
:::

• 仅格式指令(Formatting instructions only):与未编译基线相同,但增加了关于如何为撰写检索查询的生成输出设置格式的指令。

::: en
• Few-shot: We use DSPy to identify effective few-shot examples using all 100 samples from the training set. We include formatting instructions. Few-shot examples are selected based on successful predictions generated on the training set.
:::

• 少样本(Few-shot):我们用 DSPy 从训练集全部 100 个样本中识别有效的少样本示例。包含格式指令。少样本示例依据在训练集上生成的成功预测来挑选。

::: en
• Random Search: We use DSPy’s random search optimizer on a subset of the training data (50 of 100 samples) to select the best few-shot examples based on its performance on the remaining 50 samples. We include formatting instructions.
:::

• 随机搜索(Random Search):我们在训练数据的一个子集(100 个样本中的 50 个)上使用 DSPy 的随机搜索优化器,依据其在其余 50 个样本上的表现挑选最好的少样本示例。包含格式指令。

::: en
• Joint optimization: We iterate over half the training set (50 of 100 samples) to collect a set of candidate few-shot examples that improve the model’s accuracy. We use the other 50 samples for validation. We jointly maximize accuracy and minimize the number of tokens in the few-shot examples included in the prompt using parameter search. We implement parameter search using Optuna [2]. We search over the following parameters to find Pareto-optimal agent designs: (a) the temperature for each module within the agent, (b) the number of few-shot examples, (c) the selection of specific examples, and (d) whether to add formatting instructions. Of the candidate agents selected by Optuna, we pick the one with the best accuracy on the development set as our joint optimization model.
:::

• 联合优化(Joint optimization):我们在一半训练集(100 个样本中的 50 个)上迭代,收集一组能提高模型准确率的候选少样本示例;另一半 50 个样本用于验证。我们通过参数搜索联合地最大化准确率、最小化提示词中所含少样本示例的词元数。参数搜索用 Optuna [2] 实现。我们搜索以下参数以找到帕累托最优的智能体设计:(a) 智能体内每个模块的温度,(b) 少样本示例的数量,(c) 具体示例的选择,(d) 是否加入格式指令。在 Optuna 选出的候选智能体中,我们取开发集上准确率最好的一个作为联合优化模型。

::: en
We test all five of the above agent designs on two underlying models: Llama-3-70B and GPT-3.5.
:::

我们在两个底层模型上测试上述全部五种智能体设计:Llama-3-70B 与 GPT-3.5。

### 3.2 HotPotQA 结果:联合优化在保持准确率的同时降低成本(HotPotQA results: Joint optimization reduces cost while maintaining accuracy)

::: en
Fig. 2 shows our main results. We confirm that DSPy offers substantial accuracy improvements over uncompiled baselines, but we find that this comes at a cost. Fortunately, we can mitigate the cost overhead — for GPT-3.5, joint optimization leads to 53% lower variable cost with similar accuracy compared to both default DSPy implementations. Similarly, for Llama-3-70B, it leads to a 41% lower cost while maintaining accuracy.
:::

图 2 展示了我们的主要结果。我们证实 DSPy 相比未编译基线带来可观的准确率提升,但我们发现这是有代价的。幸运的是,这一成本开销可以缓解——对 GPT-3.5 而言,与两个默认 DSPy 实现相比,联合优化在准确率相近的情况下使可变成本降低 53%;同样,对 Llama-3-70B 而言,它在保持准确率的同时使成本降低 41%。

::: en
Tradeoffs between fixed and variable costs for agent design. Our joint optimization formulation provides a way to trade off fixed and variable costs (Appendix B). In particular, we find that if used for HotPotQA tasks, the Llama-3-70B as well as the GPT-3.5 joint optimization model both become cheaper (in terms of total cost) compared to the default DSPy implementation, after 1,350 tasks Figure 2: Joint optimization maintains accuracy while significantly reducing cost. All measurements are averages of 5 runs on the test set. A figure with error bars and other details about our empirical results are included in Appendix B. Note that DSPy has a much higher cost than our baseline agent designs since it always includes up to 8 few-shot examples per prompt (the number being a configurable parameter) without optimizing for cost, whereas the baseline agents include none, and joint optimization uses a variable number of examples.
:::

智能体设计中固定成本与可变成本的权衡。我们的联合优化表述提供了一种在固定成本与可变成本之间做权衡的方法(附录 B)。特别地,我们发现,若用于 HotPotQA 任务,Llama-3-70B 与 GPT-3.5 的联合优化模型在完成 1,350 个任务之后 **图 2**:联合优化在显著降低成本的同时保持准确率。所有度量均为在测试集上运行 5 次的平均值。带误差棒以及我们实证结果其他细节的图见附录 B。注意,DSPy 的成本远高于我们的基线智能体设计,因为它的每个提示词总是包含至多 8 个少样本示例(该数字是可配置参数)而不为成本做优化,基线智能体则一个都不包含,联合优化则使用数量可变的示例。

::: en
(Appendix B). For agents used in large-scale real-world tasks, the variable cost is by far the dominant term compared to the fixed cost, by orders of magnitude, as an agent might be used millions of times.
:::

(附录 B)。对用于大规模真实世界任务的智能体而言,与固定成本相比,可变成本遥遥领先、高出若干数量级,因为智能体可能被使用数百万次。

::: en
In summary, joint optimization allows for efficient agent design. This comes at a small fixed cost for optimizing the design, which is insignificant if the agent is used thousands of times.
:::

总而言之,联合优化带来高效的智能体设计。代价是一笔用于优化设计的少量固定成本,若智能体被使用数千次,这笔成本微不足道。

### 4 模型开发者与下游开发者的基准测试需求各不相同(Model and downstream developers have distinct benchmarking needs)

::: en
AI evaluations are used by model developers and AI researchers to identify which changes to the training data and architecture improve accuracy (model evaluation) and also by downstream developers to decide which AI systems to use in their products for procurement decisions (downstream evaluation). The difference between model evaluation and downstream evaluation is underappreciated. This has led to much confusion about how to factor in the cost of running AI.
:::

AI 评估既被模型开发者与 AI 研究者用于识别哪些训练数据与架构上的改动会提高准确率(模型评估),也被下游开发者用于决定在其产品中采用哪些 AI 系统的采购决策(下游评估)。模型评估与下游评估之间的差异被低估了。这导致了在如何计入运行 AI 的成本方面的许多混乱。

::: en
Model evaluation is a scientific question of interest to researchers. Here, it makes sense to stay away from dollar costs, because reporting costs breaks many properties of benchmarks that we take for granted: measurements don’t change over time (whereas costs tend to come down) and different models compete on a level playing field (whereas some developers may benefit from economies of scale, leading to lower inference costs). Because of this, researchers usually pick a different axis for the Pareto curve, such as parameter count or the amount of compute used to train a model.
:::

模型评估是研究者关心的科学问题。在这里,避开美元成本是合理的,因为报告成本会破坏基准的许多被视为理所当然的性质:测量结果不随时间变化(而成本往往会下降),不同模型在公平竞技场上竞争(而某些开发者可能受益于规模经济、从而推理成本更低)。因此,研究者通常会为帕累托曲线另选一条轴,例如参数量或训练模型所用的计算量。

::: en
For model evaluation, controlling for compute is a reasonable approach: if we normalize the amount of compute used to train a model, we can then understand if factors like architectural changes or changes in the data composition are responsible for improvements, as opposed to more compute [25].
:::

对模型评估而言,控制计算量是合理的做法:如果我们把训练模型所用的计算量归一化,就可以理解到底是架构变化或数据构成变化等因素带来了提升,还是仅仅因为用了更多计算 [25]。

::: en
Downstream evaluation is an engineering question that helps inform a procurement decision of which model or agent to use in a particular application. Here, cost is the actual construct of interest. The downsides of cost measurement in model evaluation are exactly what is needed for downstream evaluation. Namely, inference costs do come down over time, and that greatly matters to downstream developers. It is unnecessary and counterproductive for the evaluation to stay frozen in time.
:::

下游评估是工程问题,为在特定应用中使用哪个模型或智能体的采购决策提供依据。在这里,成本才是真正关心的构念。成本度量在模型评估中的缺点恰恰是下游评估所需要的:也就是说,推理成本确实会随时间下降,而这极大地影响下游开发者;让评估在时间上冻结既无必要、也适得其反。

::: en
Proxies for cost are misleading for downstream evaluation. In the context of downstream evaluation, proxies for cost (such as the number of active parameters or amount of compute used) are misleading. For example, Mistral released a figure alongside their latest model, Mixtral 8x22B, to explain why developers should choose it over competitors [34]. It used the number of active parameters as a proxy for cost. From the perspective of a downstream developer, this proxy is misleading. For example, as of June 2024, Mixtral 8x7B costs twice as much as Llama 2 13B on compute provider Anyscale. Yet Mistral’s figure shows that it costs about the same because it only considers the number of active parameters.
:::

成本代理指标会误导下游评估。在下游评估的语境下,成本的代理指标(如激活参数量或所用计算量)具有误导性。例如,Mistral 在发布其最新模型 Mixtral 8x22B 时随附了一张图,解释开发者为何应选择它而非竞品 [34]。该图使用激活参数数量作为成本代理。从下游开发者的角度看,这一代理指标具有误导性。例如,截至 2024 年 6 月,在计算提供商 Anyscale 上,Mixtral 8x7B 的价格是 Llama 2 13B 的两倍。而 Mistral 的图却显示两者成本大致相同,因为它只考虑了激活参数的数量。

::: en
Downstream developers don’t care about the number of active parameters when they’re using an API. They simply care about the dollar cost relative to accuracy. Mistral chose “active parameters” as a proxy, presumably because it makes their models look better than dense models such as Meta’s Llama and Cohere’s Command R+. If every model developer picked a proxy that makes their model look good, multi-dimensional evaluation would lose its usefulness.
:::

下游开发者在使用 API 时并不关心激活参数的数量,他们只关心相对于准确率的美元成本。Mistral 选择“激活参数”作为代理指标,大概是因为这使其模型看起来优于 Meta 的 Llama 与 Cohere 的 Command R+ 等稠密模型。如果每个模型开发者都挑选一个让自己模型好看的代理指标,多维评估将失去用处。

::: en
Addressing challenges to cost evaluation. As discussed above, there are several hurdles to cost evaluation. Different providers can charge different amounts for the same model, the cost of an API call might change overnight, and cost might vary based on model developer decisions, such as whether bulk API calls are charged differently.
:::

应对成本评估的挑战。如上所述,成本评估存在若干障碍:不同提供商对同一模型的收费可能不同,API 调用的成本可能一夜之间变化,成本还可能随模型开发者的决策而变化,例如批量 API 调用是否按不同费率计费。

::: en
These downsides can be partly addressed by making the evaluation results customizable using mechanisms to adjust the cost of running models, i.e., providing users the option to adjust the cost of input and output tokens for their provider of choice to recalculate the tradeoff between cost and accuracy. In turn, downstream evaluations of agents should include input/output token counts in addition to dollar costs, so that anyone looking at the evaluation in the future can instantly recalculate the cost using current prices. We have prototyped a simple example of such an interface.4
:::

这些缺点可以部分化解:让评估结果可定制,提供调整模型运行成本的机制,即让用户可以为其选定的提供商调整输入/输出词元的单价,重新计算成本与准确率之间的权衡。相应地,智能体的下游评估除了美元成本,还应包含输入/输出词元数,这样以后任何查看该评估的人都能按当前价格立即重新计算成本。我们已经原型化实现了这样一个简单界面。4(脚注 4:见 https://benediktstroebl.github.io/agent-eval-webapp/。)

### 4.1 以 NovelQA 案例研究看对基准设计的启示(Implications for benchmark design using a case study of NovelQA)

::: en
The difference between model and downstream evaluation can also lead to challenges in benchmark design. We show how such challenges arise with a case study of the NovelQA benchmark [53]. The benchmark is motivated by the need to evaluate language models with long context windows. Novel lengths in the benchmark range from 50,000 to over a million words. Each novel has between 5 and 100 questions about it. To evaluate an AI system on NovelQA, developers submit their model responses to benchmark questions to a centralized platform (CodaBench), and top-performing submissions are included in a public leaderboard.
:::

模型评估与下游评估之间的差异也会给基准设计带来挑战。我们以 NovelQA 基准 [53] 的案例研究来展示这类挑战如何出现。该基准的动机是评估具有长上下文窗口的语言模型。基准中小说的长度从 50,000 词到超过 100 万词不等,每部小说附有 5 到 100 个问题。要在 NovelQA 上评估一个 AI 系统,开发者把模型对基准问题的回答提交到集中式平台(CodaBench),表现最好的提交会被收入公开排行榜。

::: en
This is a good benchmark for model evaluation, but it would be misleading if used for downstream evaluation by a developer looking to build a bot for answering questions about novels. Like the other benchmarks we have discussed, the NovelQA leaderboard does not measure cost. Nor is it easy to construct such a leaderboard. That’s because NovelQA evaluates language models by asking all questions about a novel in one go, right after inputting the novel’s content. However, this does not represent how users would ask questions about novels in practice. Even if users have many questions about a novel, they will likely ask them individually rather than all at once. Such sequential queries would cost orders of magnitude more because the novel has to be re-processed each time. In other words, the task of answering multiple questions about a novel (as implemented by NovelQA) doesn’t tell us anything about the cost of asking questions sequentially.
:::

这是一个很好的模型评估基准,但如果被一个想构建小说问答机器人的开发者用于下游评估,就会产生误导。与我们讨论过的其他基准一样,NovelQA 排行榜不度量成本,而且构建这样的排行榜也不容易。这是因为 NovelQA 评估语言模型的方式,是在输入小说内容之后一次性问完关于该小说的所有问题。然而,这并不代表用户在实践中会如何就小说提问。即使用户对一部小说有很多问题,他们也很可能逐个提问而非一次全问。这种顺序式提问的成本会高出若干数量级,因为每次都要重新处理整部小说。换言之,回答关于一部小说的多个问题这一任务(如 NovelQA 所实现的)并不能告诉我们顺序提问的成本是多少。

::: en
In particular, when comparing the two main approaches to novel-based QA — long-context models and retrieval-augmented generation (RAG) — NovelQA makes RAG look much worse than it is in a real-world scenario. Specifically, we found that the two approaches are roughly equally accurate, with RAG costing more than 20 times less (Table A5). But on NovelQA, RAG costs half as much (a tenfold overestimate). As a result, the NovelQA leaderboard is misleading for downstream evaluation. Although NovelQA authors don’t claim otherwise, in general it is common for downstream developers to look to model evaluation benchmarks. Instead, we argue that downstream evaluation benchmarks must be separate from, or at least variants of, model evaluation benchmarks.
:::

尤其是,在比较基于小说问答的两种主要方法——长上下文模型与检索增强生成(RAG)——时,NovelQA 把 RAG 显得比它在真实场景中差得多。具体来说,我们发现两种方法的准确率大致相当,而 RAG 的成本低 20 倍以上(表 A5);但在 NovelQA 上,RAG 只便宜一半(成本被高估十倍)。因此,NovelQA 排行榜对下游评估具有误导性。尽管 NovelQA 作者并未另有主张,但总体而言,下游开发者去看模型评估基准是常有的事。我们的主张是:下游评估基准必须与模型评估基准分开,或者至少是其变体。

### 5 智能体基准测试允许走捷径(Agent benchmarks allow shortcuts)

::: en
Benchmarks are useful if they give us an estimate of real-world accuracy. If a benchmark allows shortcuts, accuracy on the benchmark does not translate to the real world [32, 33, 52].
:::

基准只有在我们能据此估计真实世界准确率时才有用。如果基准允许走捷径,基准上的准确率就无法转化到真实世界 [32, 33, 52]。

::: en
Overfitting is one prominent type of shortcut, and a serious problem for agent benchmarks, since they tend to be small — typically a few hundred samples. This is a much more serious problem than LLM training data contamination, as knowledge of test samples can be directly programmed into the agent as opposed to merely being exposed to them during training. In principle, a lookup table can achieve 100% accuracy on many agent benchmarks. Overfitting would be obvious to spot if an agent used a lookup table, but other types of overfitting can be much more subtle and hard to detect, which is of course why held-out test sets are crucial in machine learning. Yet, surprisingly, we find that many agent benchmarks do not include held-out test sets. In addition to creating a test set, benchmark developers should consider keeping it secret to prevent LLM contamination or agent overfitting.
:::

过拟合是突出的一类捷径,对智能体基准测试是个严重问题,因为它们往往很小——通常只有几百个样本。这比 LLM 训练数据污染严重得多:测试样本的知识可以被直接编程进智能体,而不只是在训练中被接触过。原则上,一张查找表就能在许多智能体基准上达到 100% 的准确率。如果智能体用了查找表,过拟合会一目了然;但其他类型的过拟合可能隐蔽得多、难以发现——这当然就是在机器学习中留出测试集至关重要的原因。然而出人意料的是,我们发现许多智能体基准并不包含留出测试集。除了构造测试集,基准开发者还应考虑对其保密,以防 LLM 数据污染或智能体过拟合。

::: en
But we can go further. What about overfitting to a task? For example, if an agent scores highly on a Python programming benchmark but cannot program in any other language, is it a problem?
:::

但我们还可以更进一步。对某个任务的过拟合呢?例如,如果一个智能体在 Python 编程基准上得分很高,却不能用任何其他语言编程,这算问题吗?

::: en
This depends entirely on the agent’s purpose and what the benchmark creator desires in terms of the generality of the agent [10, 35]. In our survey, we have found four levels of generality:
:::

这完全取决于智能体的用途,以及基准创建者对智能体泛化性(generality)的期望 [10, 35]。在我们的调研中,我们发现了四个泛化层级:

### 1 分布特定基准仅限于特定任务,且不考虑分布偏移(Distribution-specific benchmarks are limited to a specific task, such as U.S. grade school math problems, and do not account for distribution shifts)

::: en
2. Task-specific benchmarks are limited to a specific task such as booking a flight, placing an order on an e-commerce website [61], or solving a GitHub issue [21], and account for the possibility of distribution shifts, including drift. After all, an agent that can book flights today but breaks if the flight booking website change its layout would not be very useful. 3. Domain-general benchmarks aim to measure the ability to perform any task in a specific domain, such as web browsing or tool use [66]. 4. General-purpose benchmarks measure the accuracy of agents across different domains, such as the same agent being able to perform web browsing and robotics tasks. It is unclear if such benchmarks are necessary or if aggregating domain-general benchmarks can better serve the purpose.
:::

2. 任务特定基准限于某个具体任务,例如预订航班、在电商网站下单 [61] 或解决 GitHub issue [21],并考虑分布偏移(distribution shift,包括漂移 drift)的可能性。毕竟,一个今天还能订机票、订票网站一改版面就失效的智能体不会太有用。 3. 领域通用(domain-general)基准旨在度量在某个特定领域内完成任何任务的能力,例如网页浏览或工具使用 [66]。 4. 通用目的(general-purpose)基准度量智能体跨不同领域的准确率,例如同一个智能体既能做网页浏览任务又能做机器人任务。这类基准是否有必要、或者聚合领域通用基准能否更好地达到目的,尚不清楚。

::: en
We propose as a core principle that the more general the intended generality of the agent, the more the held-out set should differ from the training set, as detailed in Table 1. For example, if a benchmark is intended to be domain-general but doesn’t contain held-out tasks, agent developers may (intentionally or unintentionally) take shortcuts that work only for the specific tasks represented in the dataset, resulting in agents that don’t work well for other tasks in the domain. Benchmark developers must do their best to ensure that shortcuts are impossible. We view this as the responsibility of benchmark developers rather than agent developers, because designing benchmarks that don’t allow shortcuts is much easier than checking every single agent to see if it takes shortcuts. Benchmarks that create a level playing field are the core reason for the rapid progress of ML over the last half century [12, 46].
:::

我们提出一条核心原则:智能体期望的泛化程度越高,留出集就应当与训练集差异越大,详见表 1。例如,一个本意是领域通用的基准若不包含留出任务,智能体开发者就可能(有意或无意地)走只对数据集中所代表的具体任务有效的捷径,得到的智能体在该领域的其他任务上表现不佳。基准开发者必须尽力让捷径无从施展。我们认为这是基准开发者而非智能体开发者的责任,因为设计不允许捷径的基准,远比逐个检查每个智能体是否走捷径容易。营造公平竞技场的基准,是过去半个世纪机器学习快速进步的核心原因 [12, 46]。

::: en
Table 1: Appropriate holdouts based on level of generality. See Appendix for full details.
:::

**表 1**:按泛化水平确定恰当的留出集。完整细节见附录。

::: en
There are many types of distribution shifts, and benchmark developers can’t necessarily model all of them. But they must attempt to identify which distribution shifts are particularly likely for the task in question. Another approach — not always practical — is to evaluate sim2real transfer, where leading agents are evaluated not just on benchmark tasks but also the corresponding real-world tasks — for example, Amazon shopping for a web shopping benchmark [61].
:::

分布偏移有很多类型,基准开发者未必能为所有类型建模,但必须尽力识别哪些分布偏移对所讨论的任务特别可能发生。另一种方法——并不总是可行——是评估 sim2real(仿真到真实)迁移:不仅在基准任务上,也在对应的真实世界任务上评估领先的智能体——例如,对网页购物基准 [61] 而言就是亚马逊购物。

::: en
We analyzed 17 agent benchmarks into the four levels of generality (Table A4). Most are either task-specific or domain-general. In many cases, it wasn’t clear which level of generality the benchmark developers had in mind, and we made our best guess based on how it was presented in the paper. This lack of clarity is problematic as it makes it hard to know what we can and can’t conclude about the agents that perform well on that benchmark.
:::

我们把 17 个智能体基准归入四个泛化层级(表 A4)。它们大多是任务特定或领域通用的。在许多情况下,基准开发者心目中的泛化层级并不清楚,我们只能依据论文中的呈现方式做出最佳猜测。这种不明确是有问题的:它使人难以判断,对在该基准上表现好的智能体,我们能下、不能下哪些结论。

::: en
We recognize that time and resource constraints may hinder benchmark designers from creating a holdout set at the correct generality level. Hence we count a holdout as appropriate if there actually exists a holdout at the appropriate level of generality or the benchmark designers indicate intent to create such a holdout. However, as shown in Table 1 and Appendix C, the majority of benchmarks do not include an appropriate held-out set, including 7 that have no hold-out and no indication that a holdout set will be added in future editions of the benchmark.
:::

我们承认,时间与资源限制可能妨碍基准设计者构建正确泛化层级的留出集。因此,只要在适当泛化层级上确实存在留出集,或基准设计者表明了打算创建此类留出集的意图,我们就把该留出集计为恰当的。然而,如表 1 与附录 C 所示,大多数基准并不包含恰当的留出集,其中 7 个既没有留出集、也没有迹象表明会在基准的未来版本中加入留出集。

::: en
Note that in traditional machine learning research, held-out test sets are usually at the level of in-distribution or out-of-distribution samples (the first two rows of the Table 1). This is sufficient because models are specific to a single task, say image classification or spam classification. But LLMs and domain-general agents are expected to handle tasks that are not known ahead of time and may be specified in natural language in some cases. This motivates the need for held-out tasks during evaluation.
:::

请注意,在传统机器学习研究中,留出测试集通常处于分布内或分布外样本的层级(表 1 的前两行)。这就足够了,因为模型特定于单一任务,比如图像分类或垃圾邮件分类。但 LLM 与领域通用智能体被期望处理事先未知、有时以自然语言指定的任务。这就要求在评估中使用留出任务。

::: en
5.1 Case study of the STeP agent on WebArena.
:::

5.1 WebArena 上 STeP 智能体的案例研究。

::: en
Web agents can be evaluated on many capabilities: navigating to a website, scrolling, selecting the right web element etc. There are many different types of websites that can be used such benchmarks: e-commerce, social media, information search etc. WebArena is an agent benchmark that aims to evaluate agents on tasks on the web [66]. It includes clones of six different websites (GitLab, Reddit, Wikipedia, OpenStreetMaps, an e-commerce platform, and a content management system) and two tools (calculator and scratchpad). It has 812 different tasks that involve interacting with these websites, such as “find the address of all US international airports that are within a driving distance of 60 km to the Niagara Falls” and “post a question on a subreddit related to New York City”.
:::

网页智能体可以在多种能力上评估:导航到网站、滚动、选中正确的网页元素等等。可用于此类基准的网站也有很多类型:电商、社交媒体、信息检索等等。WebArena 是一个旨在评估智能体完成网页任务的基准 [66]。它包含六个不同网站的克隆(GitLab、Reddit、Wikipedia、OpenStreetMaps、一个电商平台和一个内容管理系统)与两个工具(计算器和草稿板 scratchpad)。它有 812 个涉及与这些网站交互的不同任务,例如“找出与尼亚加拉大瀑布驾车距离 60 km 以内的所有美国国际机场的地址”和“在与纽约市相关的 subreddit 上发布一个问题”。

::: en
WebArena’s core stated selling point seems to be realism, which means that it should be difficult to find shortcuts. If we consider WebArena a task-specific benchmark, the key type of distribution shift is drift: agents should be robust to changes made to a website over time. However, WebArena does not model drift.
:::

WebArena 宣称的核心卖点似乎是真实感,这意味着应该很难找到捷径。如果我们将 WebArena 视为任务特定基准,关键的分布偏移类型就是漂移(drift):智能体应当对网站随时间发生的变化保持稳健。然而,WebArena 并不为漂移建模。

::: en
To be clear, it is challenging to model drift. Benchmark developers would need to find changes made to published websites and incorporate those into the test sets. Further, as we discuss above, the held-out set would need to be kept secret, since agent developers could otherwise overfit to the specific changes in the benchmark. Still, we view these steps as necessary for meaningful evaluation.
:::

需要说明,为漂移建模是有挑战的。基准开发者需要找出已上线网站发生的变化,并把它们纳入测试集;此外,如上文所述,留出集需要保密,否则智能体开发者可能对基准中的特定变化过拟合。尽管如此,我们认为这些步骤对有意义的评估而言是必要的。

::: en
Consider the top agent on the WebArena leaderboard, called STeP [47]. It has an accuracy of 35.8%, more than double the accuracy of the top-performing baseline agent introduced in the WebArena paper, and over 10 percentage points more than the next-best agent [13]. How does STeP achieve this high accuracy?
:::

考虑 WebArena 排行榜上名为 STeP [47] 的榜首智能体。它的准确率为 35.8%,是 WebArena 论文中引入的表现最好的基线智能体的两倍多,比次优的智能体高出 10 个百分点以上 [13]。STeP 是如何取得如此高的准确率的?

::: en
It turns out that STeP hardcodes policies to solve the specific tasks included in WebArena. For example, several WebArena Reddit tasks involve navigating to a user’s profile. The STeP policy for this task is to look at the current base URL and add a suffix ‘/user/user_name’. This is brittle: the policy would no longer be effective if the website updates its URL structure (an example of drift). Even if the probability of an individual policy failing is small, an agent might need to call different policies dozens of times for each task. The overall probability of failure compounds quickly.
:::

事实证明,STeP 为解决 WebArena 中包含的特定任务硬编码了策略。例如,WebArena 的若干 Reddit 任务涉及导航到某个用户的个人主页,STeP 为该任务设定的策略是查看当前基础 URL 并加上后缀 ‘/user/user_name’。这很脆弱:一旦网站更新其 URL 结构(漂移的一个例子),该策略就会失效。即使单个策略失败的概率很小,智能体执行每个任务可能需要调用不同的策略几十次,总体失败概率会迅速复合放大。

::: en
To be clear, the STeP developers’ goals are orthogonal to the benchmark developers’ goals—creating composable policies for accomplishing fixed tasks that are known apriori. From this perspective, STeP’s design choices make sense Yet the leaderboard accuracy on WebArena (such as the accuracy of the STeP agent) is misleading from the perspective of downstream developers, who might be using the WebArena leaderboard to understand the accuracy of web agents on real-world tasks and make decisions about which agent to adopt in an application.
:::

需要说明,STeP 开发者的目标与基准开发者的目标是正交的——为事先已知的固定任务创建可组合的策略。从这个角度看,STeP 的设计选择是合理的。然而,从下游开发者的角度看,WebArena 排行榜上的准确率(例如 STeP 智能体的准确率)具有误导性:他们可能正利用这个排行榜来了解网页智能体在真实任务上的准确率,并决策在应用中采用哪个智能体。

::: en
Things become even more problematic if we consider WebArena a domain-general benchmark. This can be justified based on the claim that for previous web benchmarks, “the functionality of many environments is a limited version of their real-world counterparts, leading to a lack of task diversity” [66]. This suggests that the WebArena developers aim to stimulate the development of agents that can accomplish many different tasks on the web.
:::

如果我们把 WebArena 视为领域通用基准,问题就变得更加突出。这一看法可以由如下论断支持:此前的网页基准“许多环境的功能只是其真实世界对应物的有限版本,导致任务多样性缺失” [66]。这表明 WebArena 开发者志在促进能完成网页上多种不同任务的智能体的发展。

::: en
Unfortunately, WebArena lacks a held-out test set for evaluating whether an agent can perform well on unseen web tasks. (It is hard to confirm if building a domain-general benchmark is indeed their main objective. This lack of clarity is problematic as it makes it hard to assess whether benchmark developers deliver on their promises and what the leaderboard accuracy truly reflects.)
:::

遗憾的是,WebArena 缺少用于评估智能体能否在未见过的网页任务上表现良好的留出测试集。(很难确证构建领域通用基准是否确为其主要目标。这种不明确是有问题的:它使人难以评估基准开发者是否兑现了其承诺、排行榜准确率究竟反映了什么。)

::: en
Note that if the held-out set contained different tasks (such as samples from completely new and unseen websites) compared to those in the training set, the accuracy agents like STeP would be drastically lower, because none of the hardcoded policies would be effective.
:::

请注意,如果留出集包含与训练集不同的任务(例如来自全新且未见过的网站的样本),STeP 这类智能体的准确率将大幅降低,因为所有硬编码的策略都将失效。

### 5.2 智能体基准测试未考虑人在回路(Agent benchmarks don’t account for humans in the loop)

::: en
The degree of human supervision, feedback, and intervention required for an agent to perform a task can be seen as a spectrum. Consider a data analysis task. On one end of the spectrum, the analyst might use a chatbot to help with tasks like debugging. Here the user is firmly in control and verifies all chatbot outputs. Or the analyst might ask the agent to write and execute code for certain data visualization tasks. The analyst might not review every line of code but only intervene if something appears to be wrong. At the other extreme, an analyst might give the agent a dataset and a task (e.g. identify how the presence of a swimming pool impacts property value using a home sale database), giving it full autonomy over all aspects of the task such as how to perform causal inference.
:::

智能体完成任务所需的人类监督、反馈与干预的程度可以看作一个光谱。以一个数据分析任务为例。在光谱一端,分析师可能用聊天机器人辅助调试之类的工作:用户牢牢掌控,核查聊天机器人的所有输出;或者分析师让智能体为某些数据可视化任务编写并执行代码:分析师未必逐行审查代码,只在看起来有问题时才介入。在另一极端,分析师可能给智能体一个数据集和一个任务(例如,利用房屋成交数据库识别游泳池的存在如何影响房产价值),让它在任务的各个方面(例如如何做因果推断)拥有完全自主权。

::: en
Current evaluations predominantly focus on these two extremes: they either evaluate the capacity of chatbots to answer questions correctly (e.g., MMLU [17]), or whether agents can perform a task with no supervision (e.g., the agent benchmarks in Table A4).
:::

当前的评估主要聚焦于这两个极端:要么评估聊天机器人正确回答问题的能力(如 MMLU [17]),要么评估智能体能否在无监督下完成任务(如表 A4 中的智能体基准)。

::: en
However, these evaluations do not reflect how people use chatbots and agents in the real world. For example, the humans using a chatbot might steer it towards the correct answer, give feedback on where it went wrong, or ask it to change something about the output. Similarly, an agent might have the capacity to take an action, but require user confirmation for consequential actions. For example, users read emails using ChatGPT’s Zapier plugin by connecting their email accounts, but sending an email requires confirmation from the end user.
:::

然而,这些评估并不反映人们在真实世界中使用聊天机器人与智能体的方式。例如,使用聊天机器人的人可能会把它引向正确答案、就其出错之处给出反馈,或要求它修改输出的某些方面。类似地,智能体可能有能力采取某个动作,但对后果重大的动作需要用户确认。例如,用户把邮箱账户接入 ChatGPT 的 Zapier 插件来读取邮件,但发送邮件需要终端用户确认。

::: en
Human feedback might greatly increase accuracy. For example, Shi et al. [43] find that simple feedback increases the performance of GPT-4 from 0% to over 86% on challenging programming problems—from entirely useless to almost perfect. Thus, the lack of human-in-the-loop evaluation of agents might lead us to underestimate their usefulness (whereas the lack of held-out test sets leads to overoptimism).
:::

人类反馈可能大幅提高准确率。例如,Shi 等 [43] 发现,简单的反馈把 GPT-4 在有挑战性的编程问题上的表现从 0% 提高到 86% 以上——从完全无用近乎完美。因此,缺少人在回路(human-in-the-loop)评估可能使我们低估智能体的用处(而缺少留出测试集则导致过度乐观)。

::: en
Of course, human-in-the-loop evaluation is costly and tricky. The agent’s accuracy will depend not just on the system but also on the skill level of humans interacting with it. Despite these limitations, it is an important direction for future research. Ibrahim et al. [20] provide a detailed overview of implementing such evaluations in the context of safety evaluation.
:::

当然,人在回路评估成本高且棘手:智能体的准确率不仅取决于系统,还取决于与它交互的人的技能水平。尽管有这些局限,它仍是未来研究的一个重要方向。Ibrahim 等 [20] 详细综述了在安全评估语境下实施此类评估的方法。

### 6 基准标准化不足导致智能体评估不可复现(Inadequate benchmark standardization leads to irreproducible agent evaluations)

::: en
During our experiments, we identified several shortcomings in the reproducibility and standardization of agent benchmarks and evaluations. Our analysis is based on a widely accepted definition of reproducibility: that the code and data accompanying a paper should be enough to reproduce the results that it reports [37]. Without reproducible agent evaluation, it is hard to distinguish genuine improvements in agent designs from artifacts of the differences in evaluation choices. Since agents are often intended to be used by downstream developers, lack of reproducibility also misleads developers adopting agents in real-world applications. Finally, irreproducible results impose a huge time cost on researchers trying to build on claims of state-of-the-art results.
:::

在实验过程中,我们发现了智能体基准与评估在可复现性和标准化上的若干缺陷。我们的分析基于一个被广泛接受的可复现性定义:论文随附的代码与数据应足以复现其报告的结果 [37]。没有可复现的智能体评估,就难以把智能体设计的真正改进与评估选择差异造成的假象区分开。由于智能体往往供下游开发者使用,可复现性的缺失也会误导在真实应用中采用智能体的开发者。最后,不可复现的结果给试图在 SOTA 结果之上继续构建的研究者带来巨大的时间成本。

::: en
We identified five root causes for the lack of standardized and reproducible agent evaluations, all of which arise from the differences between LLM evaluation and agent evaluation. Since these issues relate to standardization, we view them as primarily the responsibility of benchmark developers rather than agent developers.
:::

我们找出了智能体评估缺乏标准化与可复现性的五个根源,它们都源于 LLM 评估与智能体评估之间的差异。由于这些问题与标准化相关,我们认为它们主要是基准开发者而非智能体开发者的责任。

::: en
1. Evaluation scripts make assumptions about agent design that aren’t satisfied by all agents.
:::

1. 评估脚本对智能体设计做了并非所有智能体都满足的假设。

::: en
Many evaluation shortcomings result from the lack of a clear standard for releasing evaluation scripts alongside benchmarks [3]. Agent developers need to implement their own evaluation for their agents either because the evaluation script does not account for different agent designs or because the script provided by the benchmark developer itself has bugs. This leaves open the possibility for non-standard evaluation scripts leading to incomparable results across agent developers evaluating their agents on the same benchmark.
:::

许多评估缺陷源于“随基准一起发布评估脚本”缺乏明确标准 [3]。智能体开发者需要为自己的智能体自行实现评估,或是因为评估脚本没有考虑不同的智能体设计,或是因为基准开发者提供的脚本本身有 bug。这就留下了非标准评估脚本的可能性,导致不同智能体开发者在同一基准上评估各自智能体时得到不可比较的结果。

::: en
2. Repurposing LLM evaluation benchmarks for agent evaluation introduces inconsistencies.
:::

2. 把 LLM 评估基准改用于智能体评估会引入不一致。

::: en
In some cases, even if benchmark developers provide evaluation scripts, agent developers need to re-implement these scripts. This is because many prominent benchmarks have been designed for language model evaluation. Using these benchmarks to evaluate agents can require changes to the benchmark design and evaluation. For example, HumanEval does not include example test cases for 3 of the 164 problems. In addition, the example test cases are included in the docstring accompanying a problem, rather than being machine readable and easily extractable. Both of these design choices are suitable for evaluating language models, since models can be evaluated by prompting them with the included docstrings, even if there are no example test cases. But this benchmark design does not work for agents that rely on using the included example test cases and regenerate solutions if they are incorrect (such as LDB, Reflexion, LATS, and our simple baselines in Section 2). As a result, developers evaluate agents using varying subsets of benchmarks or adding example test cases to the original benchmark. For example, the Reflexion [44] and LATS [65] modified HumanEval by removing the problems without example tests. LDB [64] added example tests to the 3 problems which did not originally include them and convert examples to a machine-readable format (we use the version provided by the authors of LDB). But agent and model evaluations are clubbed together on leaderboard websites such as PapersWithCode, despite the varying evaluation methods. Aggregators of benchmark results (such as PapersWithCode) must ensure that evaluations on the same leaderboard were all conducted using the same methods.
:::

在某些情况下,即使基准开发者提供了评估脚本,智能体开发者也需要重新实现这些脚本。这是因为许多著名基准是为语言模型评估设计的,用这些基准评估智能体可能需要改动基准设计与评估。例如,HumanEval 的 164 道题中有 3 道不含示例测试用例,而且示例测试用例写在题目随附的 docstring 里,并非机器可读、易于抽取。这两个设计选择对评估语言模型是合适的:即使没有示例测试用例,模型也可以用所附的 docstring 提示来评估。但这一基准设计对依赖所附示例测试用例、在解不正确时重新生成解的智能体(如 LDB、Reflexion、LATS 以及第 2 节中我们的简单基线)行不通。于是,开发者用基准的不同子集、或向原基准添加示例测试用例来评估智能体。例如,Reflexion [44] 与 LATS [65] 通过删除没有示例测试的题目修改了 HumanEval;LDB [64] 为原本没有示例测试的 3 道题添加了示例测试,并把示例转换为机器可读格式(我们使用 LDB 作者提供的版本)。但是,尽管评估方法各异,智能体与模型评估却被混排在 PapersWithCode 这类排行榜网站上。基准结果的聚合方(如 PapersWithCode)必须确保同一排行榜上的评估都是用相同方法进行的。

### 3 评估智能体的成本高昂,使置信区间难以估计(The high cost of evaluating agents makes it is hard to estimate confidence intervals)

::: en
Agents might call the underlying language models hundreds (or thousands) of times. This means that evaluating agents can be extremely expensive. For example, SWE-bench [21] consists of over 2,000 programming tasks. The authors of SWE-Agent [59] set a cost limit of USD 4 per task. Evaluating SWE-Agent on the entire benchmark could cost over USD 8,000 for a single evaluation run. The high cost makes it infeasible to run evaluations multiple times, and perhaps as a result, agent evaluations are rarely accompanied by error bars. This makes it hard to understand the variance of reported results. We found that many reported accuracy scores were above the maximum of five runs that we performed in our reproduction attempts, and the reported baselines were in some cases lower than the minimum of five runs we performed.
:::

智能体可能调用底层语言模型数百(乃至数千)次,这意味着评估智能体可能极其昂贵。例如,SWE-bench [21] 包含超过 2,000 个编程任务;SWE-Agent [59] 的作者把每个任务的成本上限设为 4 美元,在整个基准上评估 SWE-Agent,单次评估运行的成本就可能超过 8,000 美元。高昂的成本使得多次运行评估不可行,或许正因如此,智能体评估很少附带误差棒(error bar),这使人难以了解已报告结果的方差。我们发现,许多已报告的准确率分数高于我们复现尝试中五次运行的最大值,而已报告的基线在有些情况下低于我们五次运行的最小值。

### 4 智能体评估依赖与环境交互等外部因素,可能引入隐蔽错误(Agent evaluation relies on external factors such as interacting with an environment which can lead to subtle errors)

::: en
LLM benchmarks typically consist of input strings and rely on strings as outputs, whereas agents often involve dynamic interactions with environments such as the web or a command line, which are not easily reducible to static inputs and outputs. This can lead to incorrect assumptions. For example, one common assumption in evaluation is invariance to the order in which tasks in a benchmark are evaluated, as tasks are presumed to be independent. This assumption fails for WebArena [66]. One of the websites included in the benchmark (a clone of Reddit) has rate limits for certain agent actions, such as posting content. As a result, if the tasks involving Reddit posts are evaluated one after another, they are much more likely to fail. This affects the evaluation of the STeP agent [47].
:::

LLM 基准通常由输入字符串构成、以字符串作为输出,而智能体往往涉及与网页或命令行等环境的动态交互,不易归结为静态的输入与输出。这可能引致错误的假设。例如,评估中的一个常见假设是对基准中任务的评估顺序不变,因为任务被假定相互独立。这一假设对 WebArena [66] 不成立:基准所含网站之一(Reddit 克隆)对某些智能体动作(如发布内容)有速率限制,如果涉及 Reddit 发帖的任务被连续评估,它们失败的概率会大得多。这影响了 STeP 智能体 [47] 的评估。

::: en
5. The lack of standardized evaluation leads to subtle bugs in agent evaluation and development.
:::

5. 缺乏标准化评估导致智能体评估与开发中出现隐蔽 bug。

::: en
Perhaps due to the issues above, we encountered several bugs with agent developers’ implementation of their agents and their evaluations. For example, both LATS [65] and STeP [47] marked some incorrectly completed tasks as correct. Similarly, both agents removed a small number of tasks from the benchmark (1 and 8 tasks for LATS and STeP respectively).
:::

或许由于上述问题,我们在智能体开发者对其智能体及评估的实现中遇到了若干 bug。例如,LATS [65] 与 STeP [47] 都把一些未正确完成的任务标记为正确;类似地,两个智能体都从基准中删除了少量任务(LATS 与 STeP 分别删除 1 个和 8 个任务)。

::: en
The need for a standardized evaluation framework. These shortcomings stem from three distinct (but related) reasons. First, as of yet, there are no clear standards for providing agent evaluation scripts (shortcoming 1). As a result, the differences between model and agent benchmarks are not appreciated (shortcomings 1-3). Finally, due to the lack of community norms on evaluation, there is scope for bugs to creep in during agent development and evaluation (shortcoming 5). We include examples and more details on each in Table A6. Shortcomings with standardization have also been observed for LLM evaluation. Evaluation frameworks like HELM [28] and LM Evaluation Harness [3] address these shortcomings for model evaluations by providing standardized evaluation results. But as we have seen, these frameworks don’t suffice for evaluating AI agents. Developing an agent evaluation framework is a ripe area for future work.
:::

对标准化评估框架的需求。这些缺陷源于三个不同(但相关)的原因。首先,提供智能体评估脚本至今没有明确标准(缺陷 1);其结果是,模型基准与智能体基准之间的差异未被充分认识(缺陷 1-3);最后,由于评估方面缺乏社区规范,智能体开发与评估过程中有可能混入 bug(缺陷 5)。我们在表 A6 中给出了每个方面的示例与更多细节。LLM 评估中也观察到了标准化方面的缺陷,HELM [28] 与 LM Evaluation Harness [3] 等评估框架通过提供标准化的评估结果解决了模型评估的这些缺陷。但如我们所见,这些框架不足以评估 AI 智能体。开发智能体评估框架是未来工作的一片沃土。

### 7 结论(Conclusion)

::: en
AI agent benchmarking is new and best practices haven’t yet been established, making it hard to distinguish genuine advances from hype. Our thesis is that agents are sufficiently different from models that benchmarking practices need to be rethought. We have taken the first steps toward a principled approach to agent benchmarking, resulting in recommendations including cost-controlled comparisons, separating model and downstream evaluation, preventing shortcuts using appropriate hold-outs, and greater standardization of evaluation practices. We hope these steps will raise the rigor of AI agent evaluation and provide a firm foundation for progress.
:::

AI 智能体基准测试还很新,最佳实践尚未确立,这使得很难把真正的进步与炒作区分开。我们的论点是:智能体与模型的差异足够大,基准测试实践需要被重新思考。我们朝着有原则的智能体基准测试方法迈出了第一步,形成的建议包括:控制成本的比较、分离模型评估与下游评估、用恰当的留出集防止捷径,以及更高的评估实践标准化。我们希望这些步骤能提高 AI 智能体评估的严谨性,并为进步奠定坚实基础。

::: en
Acknowledgments and Disclosure of Funding. We thank Rishi Bommasani, Rumman Chowdhury, Omar Khattab, Percy Liang, Shayne Longpre, Yifan Mai, Morgan McGuire, Matt Salganik, Hailey Schoelkopf, and Venia Veselovsky for discussions and inputs that informed our analysis. We are grateful to the authors of the papers we engage with for their quick responses and for sharing their code, which makes such reproduction analysis possible in the first place. In particular, we are grateful to Karthik Narasimhan (Reflexion), Paloma Sodhi and Yoav Artzi (STeP), Cunxiang Wang and Ruoxi Ning (NovelQA), Zilong Wang (LDB), and Andy Zhou (LATS), who gave us feedback in response to a draft of this paper. We acknowledge compute support from Princeton University’s Center for Statistics and Machine Learning and OpenAI’s researcher access program.
:::

致谢与经费披露。我们感谢 Rishi Bommasani、Rumman Chowdhury、Omar Khattab、Percy Liang、Shayne Longpre、Yifan Mai、Morgan McGuire、Matt Salganik、Hailey Schoelkopf 与 Venia Veselovsky,他们的讨论与意见启发了我们的分析。我们感谢与我们交锋的各论文作者迅速回应并分享代码,正是这才使此类复现分析成为可能。特别感谢 Karthik Narasimhan(Reflexion)、Paloma Sodhi 与 Yoav Artzi(STeP)、Cunxiang Wang 与 Ruoxi Ning(NovelQA)、Zilong Wang(LDB)以及 Andy Zhou(LATS),他们对本文草稿给出了反馈。我们感谢普林斯顿大学统计与机器学习中心以及 OpenAI 研究者访问计划提供的计算支持。

## 要点速览

- 评估必须成本可控(cost-controlled):底层模型是随机的,反复调用就能刷高准确率——AlphaCode 靠重试从近 0% 升到 1,000 次重试的 **15% 以上**、100 万次重试的 **30% 以上**。
- HumanEval 上三个简单基线(重试/升温/升级)与最佳 SOTA 智能体架构准确率无显著差异,而成本相差近**两个数量级**:Reflexion 与 LDB 贵 **50% 以上**,LATS 贵 **50 倍以上**。
- 联合优化可行:改造 DSPy + Optuna,HotPotQA 上 GPT-3.5 可变成本降 **53%**、Llama-3-70B 降 **41%**,准确率保持不变。
- 固定与可变成本可折算:HotPotQA 上完成 **1,350 个任务**后,联合优化模型的总成本即低于默认 DSPy;大规模使用时可变成本占绝对主导。
- 模型评估不等于下游评估:NovelQA 的一次性问答把 RAG 的真实成本高估约**十倍**(真实场景 RAG 便宜 **20 倍以上**);成本代理指标同样误导——Mixtral 8x7B 在 Anyscale 上的实际价格是 Llama 2 13B 的**两倍**。
- 基准要按泛化层级配留出集:17 个智能体基准中,领域通用基准仅 **1/8** 有恰当留出任务、**7 个**完全没有留出集;WebArena 榜首 STeP 靠硬编码策略拿到 **35.8%** 的准确率。
- 人在回路几乎无人评估:简单人类反馈可把 GPT-4 在困难编程题上的成绩从 **0%** 提到 **86% 以上**,现有无监督评估可能系统性低估智能体的用处。
- 可复现性堪忧:LATS 与 STeP 都把错题判对、并删题(分别删 **1 个**与 **8 个**);SWE-bench 上完整跑一遍 SWE-Agent 可能花费超 **8,000 美元**,误差棒因此罕见。
- 给本课程的启示:读后面每一讲的智能体(ReAct、Reflexion、CodeAct 等)时,都要追问「提升值多少美元、是否过拟合基准」——这是「课程导论」一讲立下的工程规矩。
