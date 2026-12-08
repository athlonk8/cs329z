---
title: "Reflexion: Language Agents with Verbal Reinforcement Learning"
title_zh: "Reflexion:通过言语强化学习的语言智能体"
authors: Noah Shinn, Federico Cassano, Edward Berman, Ashwin Gopinath, Karthik Narasimhan, Shunyu Yao
venue: "NeurIPS 2023 · Northeastern / MIT / Princeton"
kind: paper
tags: Reflexion,语言智能体,言语强化学习,自我反思,情景记忆,Agent 设计模式
summary: Reflexion 把任务反馈转成言语自我反思、存入情景记忆,权重不动;Actor、Evaluator、Self-Reflection 迭代,AlfWorld +22%、HotPotQA +20%,HumanEval pass@1 91%。
---

## 导读

让 LLM 智能体从试错中学习是 agent 设计的核心难题:传统强化学习需要海量样本与昂贵微调,巨模型 agent 只能靠上下文示例「教学」。Reflexion 给出第三条路:权重一概不动,把环境反馈放大成自然语言的自我反思、存入情景记忆——不改参数的「语义」梯度信号。

机制上,Reflexion 由三模块构成:Actor($M_a$,LLM 充当,实例化为 CoT 或 ReAct)生成文本与动作;Evaluator($M_e$)为轨迹打分,可取精确匹配、启发式或另一个 LLM;Self-Reflection($M_{sr}$)消化 $\{\tau_t, r_t\}$,以第一人称写出教训——「动作 $a_i$ 导致了错误的 $a_{i+1}$,本应选 $a'_i$」。轨迹历史是短期记忆,反思文本是长期记忆,滑动窗口限最近 1–3 条,循环到 Evaluator 判定正确(算法 1)。

结果:AlfWorld 的 134 个环境中,ReAct + Reflexion 以启发式检测幻觉与低效规划,12 轮内完成 130/134,较基线绝对提升 22%;HotPotQA 提升 20%,自我反思比情景记忆(EPM)多 8% 绝对增益;HumanEval Python pass@1 91%,超此前最先进 GPT-4(80%),Rust 版 68.0 对 60.0;消融去测试生成 52%、去自我反思 60%,完整 68%。

放进「Agent 设计模式」一讲,Reflexion 奠定「反思模式」:以同讲的 ReAct 为 Actor,组成「行动 + 反思」;「经验以语言写入记忆」是同讲《Context Engineering》《Building Effective Agents》的先声;《CodeAct》展示同一循环在代码环境中的形态。

## 全文对照翻译

> **译注**:覆盖 arXiv v4 版 PDF(2023-10-10,共 19 页)第 1–9 页:摘要、第 1–8 节全部正文、图 1–4 图注、算法 1 与表 1–3 表注;参考文献(第 10–11 页)与附录 A–D(第 12–19 页:多模型评估、决策/编程/推理任务的提示词与完整示例)未收录。图 1 内嵌的三个示例轨迹与反思文字、图 3/图 4 的坐标轴与图例、两张「相关工作」对比表(推理与决策、编程)及表 1–3 的表体均不收录,仅译出图表注;表中数字请对照原 PDF。提取噪声已逐条对照 PDF 修正:第 1 页标题/作者块串入摘要段(作者为 Noah Shinn、Federico Cassano、Edward Berman、Ashwin Gopinath、Karthik Narasimhan、Shunyu Yao 六人),已剔除;引言首段跨页漏句「of compute and time」已补回;跨行连字 value-based、decision-makers、MultiPL-E 已复原;算法 1 在提取中漏掉「生成初始轨迹/评估 τ0/置 mem←[sr0]/置 t=0/t 加一」诸行,已按 PDF 补全;自我反思段漏掉的 a′(i+1) 已补;相关工作段被对比表切成两半(「Nair et al.」与「[16] use decider models…」)已合并为一段;ALFWorld 分析段被图 3 切成两半,已合并;编程「结果」段前的表 2 表头碎片已剔除;图 1/图 4/表 1/表 3 的图内文字与表体碎片以 skip 跳过,仅保留图注/表注。数学符号(Ma、Me、Msr、τt、srt、πθ、$\Omega$、Q→A、Cgt、{t0,…,tn}、P(·|·))在提取中被压扁,已按 PDF 排为 LaTeX。特别注意:本 arXiv 版的交叉引用编号本身残缺,正文出现「in 1」「in 3」「3 shows」「4 shows」「In 2」「MBPP Python 1」「accuracy 1」等裸数字(缺 Figure/Table/Section 前缀),英文侧一律按 PDF 原样保留,译文按上下文补全为算法 1/图 3/图 4/表 1/表 2/表 3/第 3 节/4.1 节。原文笔误按原样保留:that can are used as、is appended mem、temperature of 0.7 之后无句点、This adaption、which test the agent、these agents were put into misuse,以及小写的 in figure 1 与图 1 图注中以裸数字指代节号(4.1/4.3/4.2)。

### 1 引言(Introduction)

::: en
Large language models (LLMs) have been increasingly used to interact with external environments (e.g., games, compilers, APIs) as goal-driven agents. However, it remains challenging for these language agents to quickly and efficiently learn from trial-and-error as traditional reinforcement learning methods require extensive training samples and expensive model fine-tuning. We propose Reflexion, a novel framework to reinforce language agents not by updating weights, but instead through linguistic feedback. Concretely, Reflexion agents verbally reflect on task feedback signals, then maintain their own reflective text in an episodic memory buffer to induce better decision-making in subsequent trials. Reflexion is flexible enough to incorporate various types (scalar values or free-form language) and sources (external or internally simulated) of feedback signals, and obtains significant improvements over a baseline agent across diverse tasks (sequential decision-making, coding, language reasoning). For example, Reflexion achieves a 91% pass@1 accuracy on the HumanEval coding benchmark, surpassing the previous state-of-the-art GPT-4 that achieves 80%. We also conduct ablation and analysis studies using different feedback signals, feedback incorporation methods, and agent types, and provide insights into how they affect performance. We release all code, demos, and datasets at https://github.com/noahshinn024/reflexion.
:::

大语言模型(large language models,LLM)正被越来越多地用作以目标为驱动的智能体(agent),与外部环境(如游戏、编译器、API)交互。然而,要让这些语言智能体从试错中快速且高效地学习仍然困难,因为传统强化学习方法需要大量训练样本和昂贵的模型微调。我们提出 Reflexion——一个不靠更新权重、而是靠语言反馈来强化语言智能体的新框架。具体而言,Reflexion 智能体对任务反馈信号进行言语反思,把自己的反思文本保存在情景记忆缓冲区(episodic memory buffer)中,以在后续试验中诱导更好的决策。Reflexion 足够灵活,可以纳入各种类型(标量值或自由形式语言)与各种来源(外部或内部模拟)的反馈信号,并在多种任务(序列决策、编程、语言推理)上取得对基线智能体的显著改进。例如,Reflexion 在 HumanEval 编程基准上取得 **91%** 的 pass@1 准确率,超过了此前取得 **80%** 的最先进模型 GPT-4。我们还利用不同的反馈信号、反馈纳入方式与智能体类型开展了消融与分析研究,就它们如何影响性能给出了洞见。全部代码、演示与数据集发布于 https://github.com/noahshinn024/reflexion。

::: en
Recent works such as ReAct [30], SayCan [1], Toolformer [22], HuggingGPT [23], generative agents [19], and WebGPT [17] have demonstrated the feasibility of autonomous decision-making agents that are built on top of a large language model (LLM) core. These methods use LLMs to generate text and ‘actions‘ that can be used in API calls and executed in an environment. Since they rely on massive models with an enormous number of parameters, such approaches have been so far limited to using in-context examples as a way of teaching the agents, since more traditional optimization schemes like reinforcement learning with gradient descent require substantial amounts of compute and time. In this paper, we propose an alternative approach called Reflexion that uses verbal reinforcement to help agents learn from prior failings. Reflexion converts binary or scalar feedback from the environment into verbal feedback in the form of a textual summary, which is then added as additional context for the LLM agent in the next episode. This self-reflective feedback acts as a ‘semantic’ gradient signal by providing the agent with a concrete direction to improve upon, helping it learn from prior mistakes to perform better on the task. This is akin to how humans iteratively learn to accomplish complex tasks in a few-shot manner – by reflecting on their previous failures in order to form an improved plan of attack for the next attempt. For example, in figure 1, a Reflexion agent learns to optimize its own behavior to solve decision-making, programming, and reasoning tasks through trial, error, and self-reflection.
:::

ReAct [30]、SayCan [1]、Toolformer [22]、HuggingGPT [23]、生成式智能体(generative agents)[19]、WebGPT [17] 等近期工作已经证明:在大语言模型(LLM)核心之上构建自主决策智能体是可行的。这些方法用 LLM 生成文本与可用于 API 调用、可在环境中执行的“动作”。由于它们依赖参数量巨大的模型,这类方法迄今只能把上下文示例(in-context examples)当作教导智能体的手段,因为更传统的优化方案——如基于梯度下降的强化学习——需要大量的计算与时间。本文提出另一种思路:Reflexion,用言语强化(verbal reinforcement)帮助智能体从既往失败中学习。Reflexion 把来自环境的二值或标量反馈转换成文本摘要形式的言语反馈,作为 LLM 智能体在下一轮情节(episode)中的额外上下文。这种自我反思式反馈充当“语义”梯度信号,为智能体提供具体的改进方向,帮助它从先前的错误中学习、在任务上表现得更好。这类似于人类以少样本方式迭代学习完成复杂任务的过程——通过反思自己先前的失败,为下一次尝试形成改进的行动方案。例如在图 1 中,一个 Reflexion 智能体通过尝试、出错与自我反思,学会优化自身行为,去解决决策、编程与推理任务。

::: en
Generating useful reflective feedback is challenging since it requires a good understanding of where the model made mistakes (i.e. the credit assignment problem [25]) as well as the ability to generate a summary containing actionable insights for improvement. We explore three ways for doing this – simple binary environment feedback, pre-defined heuristics for common failure cases, and self-evaluation such as binary classification using LLMs (decision-making) or self-written unit tests (programming). In all implementations, the evaluation signal is amplified to natural language experience summaries which can be stored in long-term memory.
:::

生成有用的反思反馈颇具挑战:它既要求很好地理解模型在哪里犯了错(即信用分配问题(credit assignment problem)[25]),又要求能生成一份包含可执行改进洞见的总结。我们探索了三种做法——简单的二值环境反馈、针对常见失败情形的预定义启发式规则,以及自我评估(如用 LLM 做二值分类(决策任务),或自行编写单元测试(编程任务))。在所有实现中,评估信号都被放大为可存入长期记忆的自然语言经验总结。

::: en
Reflexion has several advantages compared to more traditional RL approaches like policy or value-based learning: 1) it is lightweight and doesn’t require finetuning the LLM, 2) it allows for more nuanced forms of feedback (e.g. targeted changes in actions), compared to scalar or vector rewards that are challenging to perform accurate credit assignment with, 3) it allows for a more explicit and interpretable form of episodic memory over prior experiences, and 4) it provides more explicit hints for actions in future episodes. At the same time, it does have the disadvantages of relying on the power of the LLM’s self-evaluation capabilities (or heuristics) and not having a formal guarantee for success. However, as LLM capabilities improve, we only expect this paradigm to get better over time.
:::

与策略学习或基于价值(value-based)的学习等更传统的 RL 方法相比,Reflexion 有几个优势:1)轻量,不需要对 LLM 做微调;2)允许更细致的反馈形式(例如对动作的针对性修改),而标量或向量奖励很难据此完成准确的信用分配;3)对既往经验提供更显式、更可解释的情景记忆形式;4)为未来情节中的动作提供更明确的提示。与此同时,它也有缺点:依赖 LLM 自我评估能力(或启发式规则)的强大程度,并且对成功没有形式化保证。不过,随着 LLM 能力的提升,我们只期望这一范式会随时间变得越来越好。

::: en
We perform experiments on (1) decision-making tasks to test sequential action choices over long trajectories, (2) reasoning tasks to test knowledge-intensive, single-step generation improvement, and (3) programming tasks to teach the agent to effectively use external tools such as compilers and interpreters. Across all three types of tasks, we observe Reflexion agents are better decision-makers, reasoners, and programmers. More concretely, Reflexion agents improve on decision-making AlfWorld [24] tasks over strong baseline approaches by an absolute 22% in 12 iterative learning steps, and on reasoning questions in HotPotQA [28] by 20%, and Python programming tasks on HumanEval [6] by as much as 11%.
:::

我们在三类任务上开展实验:(1)决策任务,测试长轨迹上的序列动作选择;(2)推理任务,测试知识密集型的单步生成改进;(3)编程任务,教智能体有效使用编译器、解释器等外部工具。在这三类任务上,我们都观察到 Reflexion 智能体是更好的决策者、推理者和程序员。更具体地说,Reflexion 智能体在决策任务 AlfWorld [24] 上,经 **12** 轮迭代学习步骤,比强基线方法绝对提升 **22%**;在 HotPotQA [28] 推理问题上提升 **20%**;在 HumanEval [6] Python 编程任务上提升多达 **11%**。

::: en
To summarize, our contributions are the following: • We propose Reflexion, a new paradigm for ‘verbal‘ reinforcement that parameterizes a policy as an agent’s memory encoding paired with a choice of LLM parameters. • We explore this emergent property of self-reflection in LLMs and empirically show that self-reflection is extremely useful to learn complex tasks over a handful of trials.
:::

概括而言,我们的贡献如下:• 我们提出 Reflexion,一种“言语”强化的新范式,它把策略参数化为智能体的记忆编码与 LLM 参数选择的组合。• 我们探索了 LLM 中自我反思这一涌现特性,并以实验证明自我反思对在少数几次尝试内学习复杂任务极为有用。

::: en
• We introduce LeetcodeHardGym, a code-generation RL gym environment consisting of 40 challenging Leetcode questions (‘hard-level‘) in 19 programming languages.
:::

• 我们提出 LeetcodeHardGym,一个代码生成 RL gym 环境,包含 40 道(「hard 级」)有挑战性的 Leetcode 题目,覆盖 19 种编程语言。

::: en
• We show that Reflexion achieves improvements over strong baselines across several tasks, and achieves state-of-the-art results on various code generation benchmarks.
:::

• 我们证明 Reflexion 在多项任务上取得对强基线的改进,并在多个代码生成基准上达到最先进结果。

### 2 相关工作(Related work)

::: en
Reasoning and decision-making Self-Refine [15] employs an iterative framework for self-refinement to autonomously improve generation through self-evaluation. These self-evaluation and self-improvement steps are conditioned on given task constraints, such as "How can this generation be written in a more positive way". Self-Refine is effective but is limited to single-generation reasoning tasks. Pryzant et al. [21] performs a similar semantic prompt-writing optimization, but is also limited to single-generation tasks. Paul et al. [20] fine-tune critic models to provide intermediate feedback within trajectories to improve reasoning responses. Xie et al. [27] use stochastic beam search over actions to perform a more efficient decision-making search strategy which allows the agent to use foresight advantage due to its self-evaluation component. Yoran et al. [31] and Nair et al. [16] use decider models to reason over several generations. Kim et al. [10] use a retry pattern over a fixed number of steps without an evaluation step. Goodman [9] perform a qualitative evaluation step that proposes optimizations to the previous generation. In this paper, we show that several of these concepts can be enhanced with self-reflection to build a persisting memory of self-reflective experiences which allows an agent to identify its own errors and self-suggest lessons to learn from its mistakes over time.
:::

推理与决策 Self-Refine [15] 采用一个自我精炼(self-refinement)的迭代框架,通过自我评估自主改进生成结果。这些自我评估与自我改进步骤以给定的任务约束为条件,例如“这个生成结果如何能写得更积极”。Self-Refine 有效,但仅限于单次生成的推理任务。Pryzant et al. [21] 做了类似的语义化提示词编写优化,但同样限于单次生成任务。Paul et al. [20] 微调评论(critic)模型,在轨迹内部提供中间反馈以改进推理回答。Xie et al. [27] 在动作上使用随机束搜索(stochastic beam search),实现更高效的决策搜索策略;由于其自我评估组件,智能体得以利用前瞻优势。Yoran et al. [31] 与 Nair et al. [16] 使用 decider 模型对多个生成结果进行推理。Kim et al. [10] 在固定步数上使用重试模式,而没有评估步骤。Goodman [9] 执行一个定性的评估步骤,对上一次生成提出优化建议。本文中,我们展示这些概念中有几个可以借自我反思得到增强,构建持久的自我反思经验记忆,使智能体能够识别自己的错误,并自我总结应当从错误中吸取的教训。

::: en
Figure 1: Reflexion works on decision-making 4.1, programming 4.3, and reasoning 4.2 tasks.
:::

**图 1**:Reflexion 适用于决策制定(4.1 节)、编程(4.3 节)与推理(4.2 节)任务。

::: en
Programming Several past and recent works employ variations of test-driven development or code debugging practices. AlphaCode [14] evaluates a set of generations on hidden test cases. CodeT [5] uses self-generated unit tests that are used to score generated function implementations. Self-Debugging [7] employs a debugging component that is used to improve existing implementations given feedback from a code execution environment. CodeRL [12] sets the problem in an RL framework using an actor-critic setup to debug programs given feedback from an execution environment. AlphaCode, Self-Debugging and CodeRL are effective in fixing less-complex program bugs, but they rely upon ground truth test cases that invalidate pass@1 eligibility, and do not use self-reflection to bridge the gap between error identification and implementation improvement. CodeT does not access hidden test cases but does not implement a self-learning step to improve code writing.
:::

编程 既往与近来的若干工作采用了测试驱动开发或代码调试实践的种种变体。AlphaCode [14] 在隐藏测试用例上评估一组生成结果。CodeT [5] 使用自生成的单元测试来为生成的函数实现打分。Self-Debugging [7] 采用一个调试组件,在代码执行环境的反馈下改进已有实现。CodeRL [12] 把问题置于 RL 框架中,使用 actor-critic 结构,根据执行环境的反馈调试程序。AlphaCode、Self-Debugging 和 CodeRL 在修复较简单的程序 bug 上有效,但它们依赖真值(ground truth)测试用例,从而失去 pass@1 参评资格,也没有用自我反思来弥合错误识别与实现改进之间的鸿沟。CodeT 不访问隐藏测试用例,但没有实现自我学习步骤来改进代码写作。

### 3 Reflexion:通过言语反思进行强化(Reflexion: reinforcement via verbal reflection)

::: en
We develop a modular formulation for Reflexion, utilizing three distinct models: an Actor, denoted as $M_a$, which generates text and actions; an Evaluator model, represented by $M_e$, that scores the outputs produced by $M_a$; and a Self-Reflection model, denoted as $M_{sr}$, which generates verbal reinforcement cues to assist the Actor in self-improvement. We provide a detailed description of each of these models and subsequently elucidate their collaborative functioning within the Reflexion framework.
:::

我们为 Reflexion 建立一个模块化的形式化表述,使用三个不同的模型:Actor(执行者),记作 $M_a$,生成文本与动作;Evaluator(评估器),记作 $M_e$,为 $M_a$ 产生的输出打分;Self-Reflection(自我反思)模型,记作 $M_{sr}$,生成言语强化线索,协助 Actor 自我改进。下文将逐一详细介绍这些模型,并阐明它们在 Reflexion 框架中如何协同运作。

::: en
Algorithm 1 Reinforcement via self-reflection. Initialize Actor, Evaluator, Self-Reflection: $M_a$, $M_e$, $M_{sr}$; Initialize policy $\pi_\theta(a_i|s_i)$, $\theta = \{M_a, mem\}$; Generate initial trajectory using $\pi_\theta$; Evaluate $\tau_0$ using $M_e$; Generate initial self-reflection $sr_0$ using $M_{sr}$; Set $mem$ $\leftarrow [sr_0]$; Set $t = 0$; while $M_e$ not pass or $t <$ max trials do: Generate $\tau_t = [a_0, o_0, \ldots, a_i, o_i]$ using $\pi_\theta$; Evaluate $\tau_t$ using $M_e$; Generate self-reflection $sr_t$ using $M_{sr}$; Append $sr_t$ to $mem$; Increment $t$; end while; return. Figure 2: (a) Diagram of Reflexion. (b) Reflexion reinforcement algorithm. Actor The Actor is built upon a large language model (LLM) that is specifically prompted to generate the necessary text and actions conditioned on the state observations. Analogous to traditional policy-based RL setups, we sample an action or generation, $a_t$, from the current policy $\pi_\theta$ at time $t$, receive an observation from the environment $o_t$. We explore various Actor models, including Chain of Thought [26] and ReAct [30]. These diverse generation models allow us to explore different aspects of text and action generation within the Reflexion framework, providing valuable insights into their performance and effectiveness. In addition, we also add a memory component $mem$ that provides additional context to this agent. This adaption was inspired by Brooks et al. [3], who suggest a policy iteration approach using in-context learning. Details on how this is populated are provided below.
:::

**算法 1**(通过自我反思进行强化):初始化 Actor、Evaluator、Self-Reflection:$M_a$、$M_e$、$M_{sr}$;初始化策略 $\pi_\theta(a_i|s_i)$,$\theta = \{M_a, mem\}$;用 $\pi_\theta$ 生成初始轨迹;用 $M_e$ 评估 $\tau_0$;用 $M_{sr}$ 生成初始自我反思 $sr_0$;置 $mem$ $\leftarrow [sr_0]$;置 $t = 0$;当 $M_e$ 未通过或 $t <$ 最大试验次数时循环:用 $\pi_\theta$ 生成 $\tau_t = [a_0, o_0, \ldots, a_i, o_i]$;用 $M_e$ 评估 $\tau_t$;用 $M_{sr}$ 生成自我反思 $sr_t$;把 $sr_t$ 追加进 $mem$;$t$ 加一;结束循环;返回。**图 2**:(a) Reflexion 示意图;(b) Reflexion 强化算法。**Actor**:Actor 构建在大语言模型(LLM)之上,经专门提示,依据状态观测生成所需的文本与动作。与传统基于策略(policy-based)的 RL 设定类似,我们在时刻 $t$ 从当前策略 $\pi_\theta$ 采样一个动作或生成结果 $a_t$,并从环境接收观测 $o_t$。我们探索了多种 Actor 模型,包括思维链(Chain of Thought)[26] 与 ReAct [30]。这些多样的生成模型让我们能在 Reflexion 框架内探索文本与动作生成的不同侧面,为了解其性能与有效性提供有价值的洞见。此外,我们还为该智能体添加了记忆组件 $mem$,为其提供额外上下文。这一改编受到 Brooks et al. [3] 的启发,他们提出了一种使用上下文学习的策略迭代方法。mem 如何填充的细节见下文。

::: en
Evaluator The Evaluator component of the Reflexion framework plays a crucial role in assessing the quality of the generated outputs produced by the Actor. It takes as input a generated trajectory and computes a reward score that reflects its performance within the given task context. Defining effective value and reward functions that apply to semantic spaces is difficult, so we investigate several variants of the Evaluator model. For reasoning tasks, we explore reward functions based on exact match (EM) grading, ensuring that the generated output aligns closely with the expected solution. In decision-making tasks, we employ pre-defined heuristic functions that are tailored to specific evaluation criteria. Additionally, we experiment with using a different instantiation of an LLM itself as an Evaluator, generating rewards for decision-making and programming tasks. This multi-faceted approach to Evaluator design allows us to examine different strategies for scoring generated outputs, offering insights into their effectiveness and suitability across a range of tasks.
:::

**Evaluator**:Evaluator 组件在 Reflexion 框架中扮演关键角色,负责评估 Actor 生成输出的质量。它以生成的轨迹为输入,计算一个反映其在给定任务情境中表现的奖励分数。定义适用于语义空间的有效价值与奖励函数很困难,因此我们研究了 Evaluator 模型的若干变体。对推理任务,我们探索基于精确匹配(exact match,EM)评分的奖励函数,确保生成的输出与期望答案紧密对齐。对决策任务,我们采用为特定评估标准定制的预定义启发式函数。此外,我们还试验用另一个 LLM 实例充当 Evaluator,为决策与编程任务生成奖励。这种多侧面的 Evaluator 设计让我们能考察为生成输出打分的不同策略,并洞察它们在一系列任务上的有效性与适配性。

::: en
Self-reflection The Self-Reflection model instantiated as an LLM, plays a crucial role in the Reflexion framework by generating verbal self-reflections to provide valuable feedback for future trials. Given a sparse reward signal, such as a binary success status (success/fail), the current trajectory, and its persistent memory mem, the self-reflection model generates nuanced and specific feedback. This feedback, which is more informative than scalar rewards, is then stored in the agent’s memory (mem). For instance, in a multi-step decision-making task, when the agent receives a failure signal, it can infer that a specific action $a_i$ led to subsequent incorrect actions $a_{i+1}$ and $a_{i+2}$. The agent can then verbally state that it should have taken a different action, $a'_i$, which would have resulted in $a'_{i+1}$ and $a'_{i+2}$, and store this experience in its memory. In subsequent trials, the agent can leverage its past experiences to adapt its decision-making approach at time $t$ by choosing action $a'_i$. This iterative process of trial, error, self-reflection, and persisting memory enables the agent to rapidly improve its decision-making ability in various environments by utilizing informative feedback signals.
:::

**Self-reflection**:实例化为 LLM 的 Self-Reflection 模型在 Reflexion 框架中扮演关键角色,它生成言语自我反思,为未来的试验提供有价值的反馈。给定稀疏的奖励信号(如二值成功状态(成功/失败))、当前轨迹及其持久记忆 mem,自我反思模型会生成细致而具体的反馈。这一反馈比标量奖励信息更丰富,随后被存入智能体的记忆(mem)。例如,在一个多步决策任务中,当智能体收到失败信号时,它可以推断出某个具体动作 $a_i$ 导致了后续不正确的动作 $a_{i+1}$ 与 $a_{i+2}$。接着智能体可以用言语陈述:它本应采取另一个动作 $a'_i$,那将导致 $a'_{i+1}$ 与 $a'_{i+2}$,并把这一经验存入记忆。在后续试验中,智能体就能利用既往经验,通过选择动作 $a'_i$ 来调整自己在时刻 $t$ 的决策方式。这种尝试、出错、自我反思与持久记忆的迭代过程,使智能体得以利用信息丰富的反馈信号,在多种环境中快速改进其决策能力。

::: en
Memory Core components of the Reflexion process are the notion of short-term and long-term memory. At inference time, the Actor conditions its decisions on short and long-term memory, similar to the way that humans remember fine-grain recent details while also recalling distilled important experiences from long-term memory. In the RL setup, the trajectory history serves as the short-term memory while outputs from the Self-Reflection model are stored in long-term memory. These two memory components work together to provide context that is specific but also influenced by lessons learned over several trials, which is a key advantage of Reflexion agents over other LLM action choice works.
:::

**Memory**:Reflexion 过程的核心组成部分是短期记忆与长期记忆的概念。在推理时,Actor 把自己的决策同时条件于短期与长期记忆,类似人类既记住近期的细粒度细节、又从长期记忆中回忆起提炼过的重要经验。在 RL 设定中,轨迹历史充当短期记忆,而 Self-Reflection 模型的输出存入长期记忆。这两个记忆组件协同工作,提供既具体、又受多轮试验教训影响的上下文——这是 Reflexion 智能体相对于其他 LLM 动作选择工作的关键优势。

::: en
The Reflexion process Reflexion is formalized as an iterative optimization process in 1. In the first trial, the Actor produces a trajectory $\tau_0$ by interacting with the environment. The Evaluator then produces a score $r_0$ which is computed as $r_t = M_e(\tau_0)$. $r_t$ is only a scalar reward for trial $t$ that improves as task-specific performance increases. After the first trial, to amplify $r_0$ to a feedback form that can be used for improvement by an LLM, the Self-Reflection model analyzes the set of $\{\tau_0, r_0\}$ to produce a summary $sr_0$ which is stored in the memory $mem$. $sr_t$ is a verbal experience feedback for trial $t$. The Actor, Evaluator, and Self-Reflection models work together through trials in a loop until the Evaluator deems $\tau_t$ to be correct. As mentioned in 3, the memory component of Reflexion is crucial to its effectiveness. After each trial $t$, $sr_t$, is appended $mem$. In practice, we bound $mem$ by a maximum number of stored experiences, $\Omega$ (usually set to 1-3) to adhere to max context LLM limitations.
:::

**Reflexion 过程**:Reflexion 被形式化为算法 1 中的一个迭代优化过程。第一次试验中,Actor 通过与环境交互产生轨迹 $\tau_0$。Evaluator 随后产生分数 $r_0$,按 $r_t = M_e(\tau_0)$ 计算。$r_t$ 只是试验 $t$ 的标量奖励,随任务特定性能的提升而提高。第一次试验之后,为把 $r_0$ 放大为 LLM 可用于改进的反馈形式,Self-Reflection 模型分析集合 $\{\tau_0, r_0\}$,产生存入记忆 $mem$ 的总结 $sr_0$。$sr_t$ 是试验 $t$ 的言语经验反馈。Actor、Evaluator 与 Self-Reflection 模型在多轮试验中循环协作,直到 Evaluator 认为 $\tau_t$ 正确。如第 3 节所述,Reflexion 的记忆组件对其有效性至关重要。每次试验 $t$ 之后,$sr_t$ 被追加进 $mem$。实践中,我们把 $mem$ 限制在最多存储 $\Omega$ 条经验(通常设为 1–3 条),以遵守 LLM 最大上下文的限制。

### 4 实验(Experiments)

::: en
We evaluate various natural language RL setups on decision-making, reasoning, and code generation tasks. Specifically, we challenge an agent to perform search-based question answering on HotPotQA [28], multi-step tasks in common household environments in AlfWorld [24], and code writing tasks in competition-like environments with interpreters and compilers in HumanEval [6], MBPP [2], and LeetcodeHard, a new benchmark. Most notably, Reflexion improves performance over strong baselines by 22% in AlfWorld, 20% in HotPotQA, and 11% on HumanEval.
:::

我们在决策、推理与代码生成任务上评估各种自然语言 RL 设定。具体来说,我们让智能体在 HotPotQA [28] 上执行基于搜索的问答,在 AlfWorld [24] 的常见家居环境中完成多步任务,并在 HumanEval [6]、MBPP [2] 以及新基准 LeetcodeHard 这类带解释器与编译器的竞赛式环境中完成代码写作任务。最值得注意的是,Reflexion 相对强基线在 AlfWorld 上提升 **22%**,在 HotPotQA 上提升 **20%**,在 HumanEval 上提升 **11%**。

### 4.1 序列决策:ALFWorld(Sequential decision making: ALFWorld)

::: en
AlfWorld is a suite of text-based environments that challenge an agent to solve multi-step tasks in a variety of interactive environments based on TextWorld [8]. Following Yao et al. [30], we run the agent in 134 AlfWorld environments across six different tasks, including finding hidden objects (e.g., finding a spatula in a drawer), moving objects (e.g., moving a knife to the cutting board), and manipulating objects with other objects (e.g., chilling a tomato in the fridge). We use ReAct [30] as the action generator as Yao et al. [30] has shown success in long trajectory decisionmaking using explicit intermediate thoughts. AlfWorld tasks naturally require a self-evaluation step as the environment can only signal if a task is complete. To achieve fully autonomous behavior, we implement two self-evaluation techniques: natural language classification using an LLM and a hand-written heuristic. The heuristic is simple: if the agent executes the same action and receives the same response for more than 3 cycles, or if the number of actions taken in the current environment exceeds 30 (inefficient planning), we self-reflect. In the baseline runs, if self-reflection is suggested, we skip the self-reflection process, reset the environment, and start a new trial. In the Reflexion runs, the agent uses self-reflection to find its mistake, update its memory, reset the environment, and start a new trial. To avoid very long prompt windows that may exceed the maximum limit, we truncate the agent’s memory to the last 3 self-reflections (experiences).
:::

AlfWorld 是一套基于文本的环境套件,挑战智能体在基于 TextWorld [8] 的多种交互环境中解决多步任务。遵循 Yao et al. [30],我们在 134 个 AlfWorld 环境上运行智能体,涵盖六类不同任务,包括寻找隐藏物品(如在抽屉里找到锅铲)、移动物品(如把刀移到砧板)以及用其他物品操控物品(如把番茄放进冰箱冷藏)。我们使用 ReAct [30] 作为动作生成器,因为 Yao et al. [30] 已证明借助显式中间思考能在长轨迹决策上取得成功。AlfWorld 任务天然需要一个自我评估步骤,因为环境只能提示任务是否完成。为实现完全自主的行为,我们实现了两种自我评估技术:使用 LLM 的自然语言分类,以及一条手写启发式规则。启发式规则很简单:如果智能体执行相同动作并收到相同响应超过 3 轮,或当前环境中的动作数超过 30(低效规划),就触发自我反思。在基线运行中,如果触发了自我反思,我们跳过反思过程,重置环境并开始新一轮试验;在 Reflexion 运行中,智能体用自我反思找出错误、更新记忆、重置环境并开始新一轮试验。为避免可能超出上限的过长提示窗口,我们把智能体的记忆截断为最近 3 条自我反思(经验)。

::: en
To avoid syntactic errors, we provide two domain-specific few-shot trajectories to the agent. We use the same few-shot trajectory examples as Yao et al. [30] with GPT-3 for the LLM. AlfWorld tasks, ReAct few-shot prompts, and Reflexion examples are included in the appendix.
:::

为避免语法错误,我们向智能体提供两条领域相关的少样本(few-shot)轨迹。LLM 使用 GPT-3,少样本轨迹示例与 Yao et al. [30] 相同。AlfWorld 任务、ReAct 少样本提示与 Reflexion 示例收录于附录。

::: en
Results ReAct + Reflexion significantly outperforms ReAct by completing 130 out of 134 tasks using the simple heuristic to detect hallucinations and inefficient planning. Further, ReAct + Reflexion learns to solve additional tasks by learning in 12 consecutive trials. In the ReAct-only approach, we see that performance increase halts between trials 6 and 7.
:::

**结果**:ReAct + Reflexion 显著优于 ReAct,利用检测幻觉与低效规划的简单启发式规则完成了 134 个任务中的 **130** 个。此外,ReAct + Reflexion 通过在连续 **12** 次试验中学习,学会解决更多任务。在仅用 ReAct 的方法中,我们看到性能提升在第 6 到第 7 次试验之间陷入停滞。

::: en
Analysis A common error in baseline failed AlfWorld trajectories is when an agent thinks that it has possession of an item but does not actually have the item. The agent proceeds to execute several actions in a long trajectory and is not able to backtrack its actions to find the mistake. Reflexion eliminates almost all of these cases by using self-reflection to distill long, failed trajectories into relevant experiences that can are used as "self-hints" in the future. There are two main cases in which long-term memory helps an agent in AlfWorld: 1) An early mistake in a long trajectory can be easily identified. The agent can suggest a new action choice or even a new long-term plan. 2) There are too many surfaces/containers to check for an item. The agent can exploit its experience memory over several trials to thoroughly search a room. In 3, the learning curve suggests that the learning process occurs over several experiences, meaning that the agent is successfully balancing cases 1 and 2 shown in the immediate spike in the improvement between the first two trials, then a steady increase over the next 11 trials to a near-perfect performance. On the other hand, 3 shows a ReAct-only agent converging at a hallucination rate of 22% with no signs of long-term recovery. Figure 3: (a) AlfWorld performance across 134 tasks showing cumulative proportions of solved tasks using self-evaluation techniques of (Heuristic) and (GPT) for binary classification. (b) Classification of AlfWorld trajectories by reason of failure.
:::

**分析**:基线失败的 AlfWorld 轨迹中,一个常见错误是智能体以为自己持有某件物品,实际上并没有。智能体于是继续在长轨迹中执行一串动作,却无法回溯自己的动作来找到错误所在。Reflexion 用自我反思把冗长的失败轨迹蒸馏成相关经验,留作日后使用的“自我提示”(self-hints),从而几乎消除了这类情形。长期记忆在 AlfWorld 中从两种主要情形帮助智能体:1)长轨迹中的早期错误很容易被识别,智能体可以提出新的动作选择,甚至新的长期计划;2)要找一件物品,需要检查的表面/容器太多,智能体可以利用多轮试验积累的经验记忆来彻底搜索一个房间。图 3 的学习曲线表明,学习过程发生在多条经验之上:智能体在前两次试验之间立即跃升,随后在接下来 11 次试验中稳步提高、接近满分,说明它成功地平衡了情形 1 与情形 2。另一方面,图 3 显示仅用 ReAct 的智能体收敛于 **22%** 的幻觉率,没有长期恢复的迹象。**图 3**:(a) 在 134 个 AlfWorld 任务上的表现,展示分别用 (Heuristic) 与 (GPT) 两种自我评估技术做二值分类时已解决任务的累计比例;(b) 按失败原因对 AlfWorld 轨迹进行分类。

### 4.2 推理:HotpotQA(Reasoning: HotpotQA)

::: en
HotPotQA [28] is a Wikipedia-based dataset with 113k question-and-answer pairs that challenge agents to parse content and reason over several supporting documents. To test improvement in reasoning only ability, we implement Reflexion + Chain-of-Thought (CoT) [26] for step-by-step $Q \rightarrow A$ and $Q, C_{gt} \rightarrow A$ implementations, where $Q$ is the question, $C_{gt}$ is the ground truth context from the dataset, and $A$ is the final answer. Since CoT is not a multi-step decision-making technique, we give $C_{gt}$ to the agent so that we can isolate the reasoning behavior over large sections of the provided text. To test holistic question and answering ability, which requires reasoning and action choice, we implement a Reflexion + ReAct [30] agent that can retrieve relevant context using a Wikipedia API and infer answers using step-by-step explicit thinking. For CoT implementations, we use 6-shot prompting; for ReAct, we use 2-shot prompting, and for self-reflection, we use 2-shot prompting. All examples can be found in the appendix.
:::

HotPotQA [28] 是基于 Wikipedia 的数据集,含 **113k** 个问答对,挑战智能体解析内容并在多篇支持文档上进行推理。为只测试推理能力的改进,我们实现 Reflexion + 思维链(Chain-of-Thought,CoT)[26],支持逐步的 $Q \rightarrow A$ 与 $Q, C_{gt} \rightarrow A$ 两种实现,其中 $Q$ 是问题,$C_{gt}$ 是数据集提供的真值上下文,$A$ 是最终答案。由于 CoT 不是多步决策技术,我们把 $C_{gt}$ 直接给予智能体,以便在大段给定文本上隔离出推理行为。为测试整体的问答能力(既需推理也需动作选择),我们实现 Reflexion + ReAct [30] 智能体,它可以用 Wikipedia API 检索相关上下文,并用逐步显式思考推断答案。CoT 实现用 6-shot 提示;ReAct 用 2-shot 提示;自我反思用 2-shot 提示。所有示例见附录。

::: en
Robustly evaluating natural language answers is a long-standing problem in NLP. Therefore, between trials, we use exact match answer grading using the environment to give a binary success signal to the agent. After each trial, the self-reflection loop is employed to amplify the binary signal, similar to the decision-making setup 4.1 in AlfWorld with a memory size of 3 experiences.
:::

稳健地评估自然语言答案是 NLP 领域的一个长期难题。因此,在试验之间,我们使用由环境执行的精确匹配答案评分,给智能体一个二值的成功信号。每次试验之后,启用自我反思循环来放大这一二值信号,与 4.1 节 AlfWorld 的决策设定类似,记忆大小为 3 条经验。

::: en
Results Reflexion outperforms all baseline approaches by significant margins over several learning steps. Furthermore, ReAct-only, CoT-only, and CoT (GT)-only implementations fail to probabilistically improve on any tasks, meaning that no failed tasks from the first trial from any of the baseline approaches were able to be solved in subsequent trials using a temperature of 0.7 In the Reflexion runs, we allowed the agent to gather experience and retry on failed tasks until it produced 3 consecutive failed attempts on the particular task. Naturally, the CoT (GT) achieved higher accuracy scores as it was given access to the ground truth context of the question. Still, the CoT (GT) agent is unable to correctly infer the correct answer for 39% of the questions, but Reflexion helps the agent to correct its mistakes without access to the ground truth answer to improve its accuracy by 14%.
:::

**结果**:Reflexion 在多轮学习步骤中以显著优势超过所有基线方法。此外,仅 ReAct、仅 CoT、仅 CoT (GT) 的实现都无法在概率意义上改进任何任务——也就是说,三种基线在第一次试验中失败的任务,在温度 0.7 下的后续试验中没有一个能被解决。在 Reflexion 运行中,我们允许智能体积累经验并在失败任务上重试,直到它在特定任务上连续产生 **3** 次失败尝试。自然,CoT (GT) 因为能访问问题的真值上下文而取得更高的准确率。尽管如此,CoT (GT) 智能体仍无法为 **39%** 的问题正确推断出答案,而 Reflexion 帮助智能体在无法访问真值答案的情况下改正错误,把准确率提升了 **14%**。

::: en
Figure 4: Chain-of-Thought (CoT) and ReAct. Reflexion improves search, information retrieval, and reasoning capabilities on 100 HotPotQA questions. (a) Reflexion ReAct vs Reflexion CoT (b) Reflexion CoT (GT) for reasoning only (c) Reflexion vs episodic memory ablation.
:::

**图 4**:思维链(CoT)与 ReAct。Reflexion 在 100 道 HotPotQA 问题上提升了搜索、信息检索与推理能力。(a) Reflexion ReAct 与 Reflexion CoT;(b) 仅推理的 Reflexion CoT (GT);(c) Reflexion 与情景记忆消融。

::: en
Analysis We perform an ablation experiment to isolate the advantage of the self-reflective step for reasoning using CoT (GT) as the baseline approach 4. Recall that CoT (GT) uses Chain-of-Thought reasoning with provided ground truth context, which tests reasoning ability over long contexts. Next, we add an element of episodic memory (EPM) by including the most recent trajectory. For the Reflexion agent, we implement the standard self-reflection step as a final pass. Intuitively, we test if the agent is iteratively learning more effectively by using verbal explanation using language written in the first person. 4 shows that self-reflection improves learning by an 8% absolute boost over the episodic memory learning advantage. This result supports the argument that refinement-only approaches are not as effective as self-reflection-guided refinement approaches.
:::

**分析**:我们做一个消融实验,以 CoT (GT) 为基线方法,隔离自我反思步骤对推理的助益(图 4)。回顾一下,CoT (GT) 在提供的真值上下文上做思维链推理,测试的是对长上下文的推理能力。接下来,我们通过纳入最近一条轨迹,加入情景记忆(episodic memory,EPM)成分。对 Reflexion 智能体,最后再实现标准的自我反思步骤。直观地说,我们测试的是:用第一人称写成的言语解释,能否让智能体的迭代学习更有效。图 4 显示,自我反思在情景记忆的学习优势之上,还带来 **8%** 的绝对提升。这一结果支持了如下论点:仅做精炼(refinement-only)的方法,不如由自我反思引导的精炼方法有效。

### 4.3 编程(Programming)

::: en
We evaluate the baseline and Reflexion approaches on Python and Rust code writing on MBPP [2], HumanEval [6], and LeetcodeHardGym, our new dataset. MBPP and HumanEval measure function body generation accuracy given natural language descriptions. We use a benchmark language compiler, MultiPL-E [4], to translate subsets of HumanEval and MBPP to the Rust language. MultiPL-E is a collection of small compilers that can be used to translate Python benchmark questions to 18 other languages. We include experiments for Rust code generation to demonstrate that Reflexion implementations for code generation are language-agnostic and can be used for interpreted and compiled languages. Lastly, we introduce a new benchmark, LeetcodeHardGym, which is an interactive programming gym that contains 40 Leetcode hard-rated questions that have been released after October 8, 2022, which is the pre-training cutoff date of GPT-4 [18].
:::

我们在 MBPP [2]、HumanEval [6] 与我们的新数据集 LeetcodeHardGym 上,评估基线与 Reflexion 方法在 Python 与 Rust 代码写作上的表现。MBPP 与 HumanEval 度量在给定自然语言描述下函数体生成的准确率。我们用基准语言编译器 MultiPL-E [4] 把 HumanEval 与 MBPP 的子集翻译成 Rust 语言。MultiPL-E 是一组小编译器的集合,可把 Python 基准题翻译成其他 18 种语言。我们加入 Rust 代码生成实验,以证明 Reflexion 的代码生成实现与语言无关,既可用于解释型语言,也可用于编译型语言。最后,我们提出新基准 LeetcodeHardGym——一个交互式编程 gym,包含 40 道 2022 年 10 月 8 日(即 GPT-4 [18] 的预训练截止日期)之后发布的 Leetcode 高难度(hard)题目。

::: en
The task of programming presents a unique opportunity to use more grounded self-evaluation practices such as self-generated unit test suites. Thus, our Reflexion-based programming task implementation is eligible for pass@1 accuracy reporting. To generate a test suite, we use Chain-of-Thought prompting [26] to produce diverse, extensive tests with corresponding natural language descriptions. Then, we filter for syntactically valid test statements by attempting to construct a valid abstract syntax tree (AST) for each proposed test. Finally, we sample $n$ tests from the collection of generated unit tests to produce a test suite $T$, denoted as $\{t_0, t_1, \ldots, t_n\}$. We set $n$ to a maximum of 6 unit tests. Aside from the unit test suite component, the setup for the learning loop for a Reflexion programming agent is identical to the reasoning and decision-making agents with a max memory limit of 1 experience.
:::

编程任务提供了独特的机会,可以使用更扎实(grounded)的自我评估手段,例如自生成的单元测试套件。因此,我们基于 Reflexion 的编程任务实现有资格报告 pass@1 准确率。为生成测试套件,我们用思维链提示 [26] 产生多样、广泛的测试及对应的自然语言描述。然后,我们尝试为每个候选测试构造合法的抽象语法树(abstract syntax tree,AST),以过滤出语法合法的测试语句。最后,我们从生成的单元测试集合中采样 $n$ 个测试,组成测试套件 $T$,记作 $\{t_0, t_1, \ldots, t_n\}$。$n$ 最多设为 **6** 个单元测试。除单元测试套件这一组件外,Reflexion 编程智能体的学习循环设定与推理及决策智能体相同,最大记忆限制为 1 条经验。

::: en
Table 1: Pass@1 accuracy for various model-strategy-language combinations. The base strategy is a single code generation sample. All instruction-based models follow zero-shot code generation.
:::

**表 1**:各种“模型-策略-语言”组合的 pass@1 准确率。基础策略为单次代码生成采样;所有基于指令的模型均采用零样本代码生成。

::: en
Results Reflexion outperforms all baseline accuracies and sets new state-of-the-art standards on all benchmarks for Python and Rust except for MBPP Python 1. We further investigate the inferior performance of Reflexion on MBPP Python.
:::

**结果**:Reflexion 超过所有基线准确率,在除 MBPP Python(表 1)之外的所有 Python 与 Rust 基准上都刷新了最先进水平。我们进一步研究 Reflexion 在 MBPP Python 上表现较弱的原因。

::: en
Analysis We acknowledge that self-reflecting code-generation agents are bound to their ability to write diverse, comprehensive tests. Therefore, in the case in which the model generates a flaky test suite, it is possible that all tests pass on an incorrect solution and lead to a false positive label on a code completion [11]. On the other hand, if the model produces an incorrectly written test suite, it is possible for some of the tests to fail on a correct solution, leading to a self-reflection generation that is conditioned on a false negative code completion. Given the implementation of Reflexion, false negatives are preferred over false positives as the agent may be able to use self-reflection to identify the incorrect test(s) and prompt itself to keep the original code completion intact. On the other hand, if an invalid test suite returns a false positive completion (all internal test cases pass but the implementation is incorrect), the agent will prematurely report an invalid submission. In 2, various conditions are measured to analyze performance beyond pass@1 accuracy. Previously, we displayed the inferior performance of Reflexion to the baseline GPT-4 on MBPP Python. In 2, we observe a notable discrepancy between the false positive labels produced by internal test execution, $P(\text{not pass@1 generation correct} \mid \text{tests pass})$. That is, the probability that a submission will fail given that it passes all unit tests. For HumanEval and MBPP Python, the baseline pass@1 accuracies are relatively similar, 82% and 80%, respectively. However, the false positive test execution rate for MBPP Python is 16.3% while the rate for HumanEval Python is a mere 1.4%, leading to 91% overall accuracy 1.
:::

**分析**:我们承认,能自我反思的代码生成智能体受制于其编写多样、全面测试的能力。因此,当模型生成一个不稳定的(flaky)测试套件时,可能出现所有测试在一个错误解上都通过、从而给某个代码补全贴上假阳性(false positive)标签的情况 [11]。反过来,如果模型写出的测试套件本身有误,某些测试可能在一个正确解上失败,导致自我反思的生成被条件于一个假阴性(false negative)的代码补全。就 Reflexion 的实现而言,假阴性优于假阳性:智能体也许能借助自我反思识别出错误的测试,并提示自己保留原始代码补全;而如果无效的测试套件返回了假阳性的补全(所有内部测试用例都通过但实现是错的),智能体会过早地报告一个无效提交。表 2 中测量了多种条件,以分析 pass@1 准确率之外的性能。前文已展示 Reflexion 在 MBPP Python 上逊于基线 GPT-4。在表 2 中,我们观察到内部测试执行产生的假阳性标签存在显著差异,即 $P(\text{not pass@1 generation correct} \mid \text{tests pass})$——一个提交在通过全部单元测试的条件下仍会失败的概率。对 HumanEval 与 MBPP Python,基线 pass@1 准确率相当接近,分别为 **82%** 与 **80%**;然而 MBPP Python 的假阳性测试执行率为 **16.3%**,而 HumanEval Python 仅为 **1.4%**,最终带来 **91%** 的总体准确率(表 1)。

::: en
Table 3: Pass@1 accuracy for various compromised approaches on the Reflexion approach using GPT-4 as the base model on HumanEval Rust - 50 hardest problems Ablation study We test the composite approach of Reflexion for test generation and self-reflection cooperation on a subset of the 50 hardest HumanEval Rust problems. Our Rust compiler environment provides verbose error logs and helpful debugging hints, therefore serving as a good playground for compromised approaches. First, we omit internal test generation and execution steps, which test the agent to self-reflect without guidance from current implementations. 3 shows an inferior 52% vs 60% (baseline) accuracy, which suggests that the agent is unable to determine if the current implementation is correct without unit tests. Therefore, the agent must participate in all iterations of the run without the option to return early, performing harmful edits to the implementation.
:::

**表 3**:在以 GPT-4 为基础模型、HumanEval Rust 的 50 道最难问题上,Reflexion 各种折衷(compromised)方案的 pass@1 准确率。**消融实验**:我们在 HumanEval Rust 50 道最难问题的一个子集上,测试 Reflexion 中测试生成与自我反思相互配合的复合方案。我们的 Rust 编译器环境提供详细的错误日志与有用的调试提示,因此是折衷方案的良好试验场。首先,我们省略内部测试生成与执行步骤,迫使智能体在没有当前实现指引的情况下自我反思。表 3 显示,此时准确率为 **52%**,低于基线的 **60%**,这表明没有单元测试,智能体无法判断当前实现是否正确。因此,智能体必须在没有提前返回选项的情况下参与运行的全部迭代,对实现做出有害的修改。

::: en
Next, we test self-reflection contribution by omitting the natural language explanation step following failed unit test suite evaluations. Intuitively, this challenges the agent to combine the tasks of error identification and implementation improvement across all failed unit tests. Interestingly, the compromised agent does not improve performance over the baseline run. We observe that the test generation and code compilation steps are able to catch syntax and logic errors, but the implementation fixes do not reflect these indications. These empirical results suggest that several recent works that propose blind trial and error debugging techniques without self-reflection are ineffective on harder tasks such as writing complex programs in Rust.
:::

接下来,我们通过省略单元测试套件评估失败之后的自然语言解释步骤,来测试自我反思的贡献。直观地说,这是迫使智能体把错误识别与实现改进两项任务合而为一,同时应对所有失败的单元测试。有趣的是,这一受损版的智能体并未比基线运行有所提升。我们观察到,测试生成与代码编译步骤能够捕捉语法与逻辑错误,但实现修复并未体现这些线索。这些实证结果表明,近来一些提出“无自我反思的盲目试错调试”技术的工作,在诸如用 Rust 编写复杂程序这类更难的任务上是无效的。

### 5 局限性(Limitations)

::: en
At its core, Reflexion is an optimization technique that uses natural language to do policy optimization. Policy optimization is a powerful approach to improve action choice through experience, but it may still succumb to non-optimal local minima solutions. In this study, we limit long-term memory to a sliding window with maximum capacity, but we encourage future work to extend the memory component of Reflexion with more advanced structures such as vector embedding databases or traditional SQL databases. Specific to code generation, there are many practical limitations to testdriven development in specifying accurate input-output mappings such as non-deterministic generator functions, impure functions that interact with APIs, functions that vary output according to hardware specifications, or functions that invoke parallel or concurrent behavior that may be difficult to predict.
:::

本质上,Reflexion 是一种用自然语言做策略优化的优化技术。策略优化是通过经验改进动作选择的强大方法,但仍可能陷入非最优的局部极小解。本研究中,我们把长期记忆限制在一个容量有上限的滑动窗口内,但我们鼓励后续工作用更高级的结构扩展 Reflexion 的记忆组件,例如向量嵌入数据库或传统 SQL 数据库。具体到代码生成,测试驱动开发在指定精确的输入-输出映射上有许多实际限制,例如非确定性的生成器函数、与 API 交互的不纯(impure)函数、输出随硬件规格变化的函数,或调用难以预测的并行/并发行为的函数。

### 6 更广泛的影响(Broader impact)

::: en
Large language models are increasingly used to interact with external environments (e.g. the Internet, software, robotics, etc.) and humans. Our work has the potential of reinforcing and empowering these agents toward greater automation and work efficiency, but it also amplifies the risks when these agents were put into misuse. We believe that this direction of research will need more effort in safety and ethical considerations.
:::

大语言模型正被越来越多地用于与外部环境(如互联网、软件、机器人等)及人类交互。我们的工作有可能强化并赋能这些智能体,使其更自动化、工作效率更高,但也放大了这些智能体被滥用的风险。我们相信,这一研究方向在安全与伦理考量上还需要更多投入。

::: en
On the other hand, reinforcement learning has suffered from its black-box policy and optimization setups in which interpretability and alignment have been challenging. Our proposed “verbal” reinforcement learning might address some of the issues and turn autonomous agents more interpretable and diagnosable. For example, in the case of tool-usage that may be too hard for humans to understand, self-reflections could be monitored to ensure proper intent before using the tool.
:::

另一方面,强化学习一直受制于其黑箱的策略与优化设定,可解释性与对齐(alignment)都很困难。我们提出的“言语”强化学习或许能解决其中一部分问题,让自主智能体更可解释、更可诊断。例如,在人类难以理解的工具使用场景中,可以监测自我反思的内容,在使用工具之前确认其意图是否正当。

### 7 结论(Conclusion)

::: en
In this work, we present Reflexion, an approach that leverages verbal reinforcement to teach agents to learn from past mistakes. We empirically show that Reflexion agents significantly outperform currently widely-used decision-making approaches by utilizing self-reflection. In future work, Reflexion could be used to employ more advanced techniques that have been thoroughly studied in traditional RL settings, such as value learning in natural language or off-policy exploration techniques.
:::

本文提出 Reflexion,一种利用言语强化教智能体从过去的错误中学习的方法。我们通过实验证明,Reflexion 智能体借助自我反思,显著优于当前广泛使用的决策方法。在未来的工作中,Reflexion 可以采用传统 RL 设定中已被充分研究的更高级技术,例如自然语言形式的价值学习或离策略(off-policy)探索技术。

### 8 可复现性(Reproducibility)

::: en
We highly advise others to use isolated execution environments when running autonomous code writing experiments as the generated code is not validated before execution.
:::

我们强烈建议他人在运行自主代码写作实验时使用隔离的执行环境,因为生成的代码在执行前未经验证。

## 要点速览

- 一句话机制:权重一概不动,把环境的二值/标量反馈放大为言语自我反思并存入情景记忆;反思充当「语义」梯度信号,给出具体改进方向(如「本应选 $a'_i$ 而非 $a_i$」),供下一轮尝试参考。
- 三模块循环(算法 1):Actor($M_a$,LLM 充当,实例化为 CoT 或 ReAct)生成文本与动作,Evaluator($M_e$)用精确匹配/预定义启发式/另一个 LLM 给轨迹打分,Self-Reflection($M_{sr}$)把 $\{\tau_t, r_t\}$ 写成言语教训;循环直到 Evaluator 判定正确。
- 记忆分两层:轨迹历史是短期记忆,反思文本是长期记忆;$mem$ 以滑动窗口限制为最近 **1–3** 条经验($\Omega$),以适应 LLM 最大上下文限制。
- ALFWorld:**134** 个环境、六类任务;用「同一动作同响应超 **3** 轮或动作数超 **30**」的启发式触发反思,ReAct + Reflexion 在 **12** 轮内完成 **130/134**,较 ReAct 基线绝对提升 **22%**;仅 ReAct 收敛于 **22%** 幻觉率且无恢复迹象。
- HotPotQA(**113k** 问答对):提升 **20%**;CoT (GT) 消融中自我反思在情景记忆(EPM)优势之上再增 **8%** 绝对提升;CoT (GT) 仍有 **39%** 问题答错,Reflexion 不看真值答案再提升 **14%**;三种基线在温度 0.7 下对首试失败任务零改进。
- 编程:自生成单元测试套件(思维链出题、AST 过滤、最多 **6** 个测试)使 pass@1 合规;HumanEval Python **91%**,超过此前最先进 GPT-4 的 **80%**;HumanEval Rust **68.0** 对 GPT-4 **60.0**,MBPP Rust **75.4** 对 **70.9**,Leetcode Hard **15.0** 对 **7.5**;唯 MBPP Python **77.1** 低于 GPT-4 **80.1**。
- MBPP Python 落后归因于测试质量:假阳性测试执行率 **16.3%**(HumanEval Python 仅 **1.4%**),即 P(提交未过 pass@1 | 测试全过);基线 pass@1 相近(**82%** 与 **80%**)时,HumanEval 靠低假阳性率达 **91%** 总体准确率;实现上假阴性优于假阳性,因为反思可识别坏测试并保留原实现。
- 消融(HumanEval Rust 50 最难题,GPT-4):去掉测试生成 **52%**、去掉自我反思 **60%**、完整 Reflexion **68%**(基线 **60%**)——没有单元测试就无法判断实现正误,没有反思则修复不落实;无反思的盲目试错调试在难任务上无效。
- 优势与局限:轻量免微调、反馈可细粒度、情景记忆显式可解释、对未来动作提示更明确;但依赖 LLM 自我评估能力、无成功的形式化保证;策略优化可能陷入局部最优,长期记忆可扩展为向量嵌入库或 SQL 数据库,测试驱动开发对非确定性/带副作用函数亦有局限。
- 讲次定位与防数据污染:反思模式的奠基工作,直接以同讲的 ReAct 为 Actor;LeetcodeHardGym 收录 **40** 道 2022-10-08(GPT-4 预训练截止)之后发布的 hard 题、覆盖 **19** 种编程语言,以避开训练数据污染。
