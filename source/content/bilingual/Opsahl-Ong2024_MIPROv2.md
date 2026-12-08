---
title: Optimizing Instructions and Demonstrations for Multi-Stage Language Model Programs
title_zh: 为多阶段语言模型程序优化指令与示例(MIPRO / MIPROv2)
authors: Krista Opsahl-Ong, Michael J. Ryan, Josh Purtell, et al.
venue: "ACL 2024 · Stanford / UC Berkeley / KTH"
kind: paper
importance: recommended
tags: 提示优化,DSPy,贝叶斯优化,信用分配,少样本示例
summary: 把 LM 程序的提示优化分解为"提议"与"信用分配"两大挑战,提出 MIPRO 优化器联合优化各模块指令与自举少样本示例,7 个任务中 5 个上取得最佳,并给出 5 条实践 lesson。
---

## 导读

本文是「优化」一讲与 DSPy 的重要衔接:DSPy 论文(Khattab et al., 2024)提出了把 LM 流水线的提示当"参数"优化的编程模型,但当时的优化器只能自举示例、不能优化多模块程序的指令;MIPRO 补上了这块拼图。它把问题形式化为:在没有模块级标签、梯度、中间指标的前提下,只靠"程序 + 任务指标 + 训练集"来联合优化**每个模块的自由文本指令**与**少样本示例**。论文识别出两大挑战——**提议(proposal)**:提示空间天文数字大,如何提出高质量候选;**信用分配(credit assignment)**:任务级分数如何归因到各模块的具体选择——并系统探索 3×3 种策略组合,提出 MIPRO(Multi-prompt Instruction PRoposal Optimizer):用"接地(grounding)"的提议 LM 生成指令候选、自举示例、再用贝叶斯(TPE)代理模型在 minibatch 评分上做组合搜索。基于 7 任务基准(500 训练/500 开发/2k 测试,Llama3-8B 任务模型 + GPT-3.5 提议模型)得出 5 条 practitioner lesson。其改进版 MIPROv2 已成为 DSPy 默认优化器,也是同讲 GEPA 论文的直接对比基线。

## 全文对照翻译

> **译注**:以下覆盖论文正文全部内容(摘要、第 1–8 节、Limitations,原文第 1–10 页)以及附录 A–F 的实质内容;附录 G(逐次试验的训练曲线图)与附录 H(提示演进表)译出说明文字,提示原文本身是研究对象,保留英文并附中文译要;结论之后的致谢(Acknowledgements)与参考文献列表不收录。术语首现处中英对照:提议 proposal、信用分配 credit assignment、接地 grounding、自举示例 bootstrapped demonstrations、少样本示例 few-shot demonstrations、代理模型 surrogate model、拒绝采样 rejection sampling、元优化 meta-optimization、minibatch/小批量评估、种子指令 seed instruction、提议器 LM proposer LM、任务模型 task model 等;LM、OPRO、TPE、NLI 等通用缩写保留英文。

### 题目与作者

::: en
Optimizing Instructions and Demonstrations for Multi-Stage Language Model Programs

Krista Opsahl-Ong¹\*, Michael J. Ryan¹\*, Josh Purtell², David Broman³, Christopher Potts¹, Matei Zaharia⁴, Omar Khattab¹

¹Stanford University, ²Basis, ³KTH Royal Institute of Technology, ⁴UC Berkeley

\*Equal contribution.
:::

为多阶段语言模型程序优化指令与示例。作者:Krista Opsahl-Ong¹\*、Michael J. Ryan¹\*、Josh Purtell²、David Broman³、Christopher Potts¹、Matei Zaharia⁴、Omar Khattab¹(¹斯坦福大学,²Basis,³瑞典皇家理工学院 KTH,⁴UC Berkeley)。\*同等贡献。

### 摘要(Abstract)

::: en
Language Model Programs, i.e. sophisticated pipelines of modular language model (LM) calls, are increasingly advancing NLP tasks. However, building these pipelines requires crafting prompts that are jointly effective for all modules. We study prompt optimization for LM programs, i.e. how to update these prompts to maximize a downstream metric without access to module-level labels or gradients. To make this tractable, we factorize our problem into optimizing the free-form instructions and few-shot demonstrations of every module and introduce several strategies to craft task-grounded instructions and navigate credit assignment across modules. Our strategies include (i) program-and-data-aware techniques for proposing effective instructions, (ii) a stochastic mini-batch evaluation function for learning a surrogate model of our objective, and (iii) a meta-optimization procedure in which we refine how LMs construct proposals over time. Using these insights we develop MIPRO, a novel optimizer that outperforms baselines on five of seven diverse LM programs using a best-in-class open-source model (Llama3-8B), by as much as 13% accuracy. We have released our new optimizers and benchmark in DSPy at http://dspy.ai.
:::

语言模型程序(Language Model Programs),即由模块化语言模型(LM)调用组成的复杂流水线,正在持续推进 NLP 任务。然而,构建这些流水线需要打造对所有模块都共同有效的提示。我们研究 LM 程序的提示优化(prompt optimization),即如何在无法访问模块级标签或梯度的情况下更新这些提示以最大化某个下游指标。为使问题可行,我们把它分解(factorize)为对每个模块的自由格式指令(free-form instructions)与少样本示例(few-shot demonstrations)的优化,并引入若干策略来打造任务接地(task-grounded)的指令、并在模块之间处理信用分配(credit assignment)。我们的策略包括:(i) 感知程序与数据(program-and-data-aware)的指令提议技巧;(ii) 一个随机 minibatch(小批量)评估函数,用于学习目标的代理模型(surrogate model);(iii) 一个元优化过程(meta-optimization),随时间改进 LM 构造提案的方式。基于这些洞见,我们开发了 MIPRO——一个新优化器,使用一流的开源模型(Llama3-8B)在七个多样化 LM 程序中的五个上超过基线,准确率提升最高达 13%。我们已在 DSPy(http://dspy.ai)中发布新优化器与基准。

### 1 引言(Introduction)

::: en
Solving complex tasks with Language Models (LMs) often requires applying sophisticated prompting techniques (Wei et al., 2022; Chen et al., 2022) and chaining them together into multi-stage pipelines (Wu et al., 2022; Dohan et al., 2022; Khattab et al., 2022; Beurer-Kellner et al., 2023; Yao et al., 2023; Schlag et al., 2023). Such Language Model (LM) Programs continue to advance NLP tasks (Pourreza and Rafiei, 2023; Khattab et al., 2024; Ridnik et al., 2024) through systematic composition (Khattab et al., 2021; Creswell and Shanahan, 2022; Pan et al., 2024) and tool use (Qin et al., 2023). However, LM programs today are commonly designed via “prompt engineering”: crafting prompts via manual trial and error to coerce a specific LM to operate each step in a specific pipeline. Recent work such as APE (Zhou et al., 2023), OPRO (Yang et al., 2024), and EvoPrompt (Guo et al., 2024) presents prompt optimizers, i.e., algorithms that search over strings to identify high-performing prompts. Unfortunately, the majority of this work does not directly apply to multi-stage LM programs in which we lack gold labels or evaluation metrics for the individual LM calls. Khattab et al. (2024) study how to express arbitrary LM pipelines such that the instructions, demonstrations (input/output examples), and LM weights of each LM call are treated as parameters that can be optimized toward any metric. While the authors present optimizers that can create demonstrations of multi-stage pipelines and use them to optimize prompts, weights, or even both together (Soylu et al., 2024), their proposed optimizers cannot tune instructions for multi-prompt pipelines.
:::

用语言模型(LM)解决复杂任务,往往需要运用复杂的提示技术(Wei et al., 2022; Chen et al., 2022),并把它们链接成多阶段流水线(Wu et al., 2022; Dohan et al., 2022; Khattab et al., 2022; Beurer-Kellner et al., 2023; Yao et al., 2023; Schlag et al., 2023)。这类语言模型(LM)程序正通过系统化的组合(Khattab et al., 2021; Creswell and Shanahan, 2022; Pan et al., 2024)与工具使用(Qin et al., 2023)持续推进 NLP 任务(Pourreza and Rafiei, 2023; Khattab et al., 2024; Ridnik et al., 2024)。然而,今天的 LM 程序通常经由"提示工程"设计:通过人工试错打造提示,驱使某个特定 LM 在特定流水线中执行每一步。APE(Zhou et al., 2023)、OPRO(Yang et al., 2024)、EvoPrompt(Guo et al., 2024)等近期工作提出了提示优化器,即在字符串空间中搜索以识别高性能提示的算法。遗憾的是,这些工作大多不能直接用于多阶段 LM 程序——在这类程序中,我们缺少针对单次 LM 调用的金标签或评估指标。Khattab et al. (2024) 研究了如何表达任意 LM 流水线,使每次 LM 调用的指令、示例(demonstrations,即输入/输出样例)与 LM 权重都被当作可面向任意指标优化的参数。虽然作者提出的优化器能为多阶段流水线创建示例,并用它们优化提示、权重、甚至两者一起(Soylu et al., 2024),但这些优化器无法为多提示流水线调整指令。

[图 1: Figure 1: An example of the optimization problem we explore, shown for a multi-hop retrieval LM program. Given some question–answer pairs and a metric, the optimizer proposes new instructions and bootstraps new demonstrations (not pictured) for each stage.]

中文说明:图 1 以一个多跳检索 LM 程序为例展示本文研究的优化问题。左侧是未优化的 LM 程序:两轮"上下文 + 问题 → 搜索查询"模块与一个"上下文 + 问题 → 答案"模块,提示仅为占位签名,程序质量为 21%;右侧是优化后的 LM 程序:同样的控制流,但每个模块的指令被改写为完整的手写风格说明("Given the context and question produce a succinct search query. Here's an example …"等),质量提升到 40%。优化器的输入是问答对训练集与指标(Exact Match Answer),输出是为每个阶段提议的新指令与自举出的新示例(图中未画出示例)。

::: en
We seek to efficiently optimize prompts in arbitrary LM programs, especially those with multiple stages (Figure 1) and explore approaches that hold under weak assumptions, consistent with the abstractions from the DSPy programming model (Khattab et al., 2024). In particular, we assume no access to LM weights, log-probabilites, or handwritten metrics or labels for intermediate stages in a chain of LM calls. We require only the LM program itself, a metric to optimize, and a training set of inputs (and, depending on the metric, final outputs).
:::

我们寻求在任意 LM 程序中高效地优化提示,尤其是多阶段的程序(图 1),并探索在弱假设下成立的方法——这些假设与 DSPy 编程模型(Khattab et al., 2024)的抽象一致。具体而言,我们假设无法访问 LM 权重、对数概率(log-probabilities),也无法访问 LM 调用链中各中间阶段的手写指标或标签。我们只需要 LM 程序本身、一个待优化的指标、以及一个由输入组成的训练集(视指标而定,还有最终输出)。

::: en
We formally define the problem of prompt optimization for LM programs and outline the design space by identifying two key challenges. First, the proposal challenge: the space of possible prompts is intractably large, and this is exacerbated as the number of modules increase. Proposing a few high-quality instructions is thus essential. Second, the credit assignment challenge: our problem requires jointly optimizing over many distinct variables that parameterize the prompts of all modules. To allocate search effort, we must infer the impact of our configurations for each variable effectively.
:::

我们形式化地定义 LM 程序的提示优化问题,并通过识别两个关键挑战来勾勒设计空间。第一是**提议挑战(proposal challenge)**:可能提示的空间大到不可行,且随模块数量增加而恶化,因此提出少数高质量指令至关重要。第二是**信用分配挑战(credit assignment challenge)**:该问题要求对参数化所有模块提示的众多不同变量做联合优化;为了分配搜索力量,我们必须有效推断每个变量的各类配置的影响。

::: en
We define several strategies to tackle each of these challenges and systematically explore the tradeoffs they present. We find that optimizing bootstrapped few-shot examples is often essential for realizing the greatest performance gains, but that optimizing instructions becomes more essential for tasks with conditional rules. We also find that optimizing both instructions and few-shot examples together generally leads to the best results.
:::

我们定义了若干策略来分别应对这两个挑战,并系统地探索它们带来的取舍。我们发现:优化自举(bootstrapped)的少样本示例往往是获得最大性能收益的关键;但对带有条件规则(conditional rules)的任务,优化指令变得更加关键。我们还发现:把指令与少样本示例放在一起联合优化通常能得到最佳结果。

::: en
We make three contributions. First, we present a formalization of the problem of optimizing language model programs (§2) and propose an algorithm design space with three strategies to address the challenge of prompt proposal and three strategies to resolve the issue of credit assignment (§3). Second, we release a benchmark suite for LM program optimizers spanning seven tasks (§5). Third, we construct and evaluate a rich subset of possible algorithms for prompt optimization (§4). Highlighted amongst these algorithms is MIPRO (Multi-prompt Instruction PRoposal Optimizer) which outperforms baseline optimizers on five of seven tasks in our benchmark, by as much as 13% accuracy improvement. Using our algorithms, we derive five key lessons for practitioners looking to optimize LM programs (§6).
:::

我们做出三点贡献。第一,我们给出语言模型程序优化问题的形式化(§2),并提出一个算法设计空间:三种应对提示提议挑战的策略与三种解决信用分配问题的策略(§3)。第二,我们发布一个涵盖七个任务的 LM 程序优化器基准套件(§5)。第三,我们构造并评估了提示优化可能算法中一个丰富的子集(§4)。其中最亮眼的是 MIPRO(Multi-prompt Instruction PRoposal Optimizer,多提示指令提议优化器),它在基准的七个任务中的五个上超过基线优化器,准确率提升最高达 13%。借助这些算法,我们为希望优化 LM 程序的实践者提炼了五条关键 lesson(§6)。

### 2 问题陈述(Problem Statement)

```
算法 1  用优化器 M 优化 Φ(Optimize Φ with optimizer M)
 1: 输入: 优化器 M, 初始程序 Φ, 指标 µ                # Input: Optimizer M, Initial Program Φ, Metric µ
 2: 输入: 最大迭代数 I, 训练数据 D                    # Input: Max Iterations I, Training Data D
 3: 输入: minibatch 大小 B, 提议器超参数 θ            # Input: Minibatch size B, Proposer Hyperparameters θ
 4: 输出: 优化后的 Φ                                  # Output: Optimized version of Φ
 5:
 6: M.Initialize(D, θ)                                ▷ Initialize optimizer using the data / 用数据初始化优化器
 7: for k ← 1 to I do                                 ▷ 迭代 I 轮
 8:   (V ↦ S_k) ← M.Propose(θ)                        ▷ Generate proposal / 生成提案(变量赋值)
 9:   D_k ← {(x_j, x'_j) ∼ D}_{j=1}^B                 ▷ Sample size-B batch / 从 D 抽取大小为 B 的批
10:   σ ← (1/B) Σ_{(x,x')∈D_k} µ(Φ_{V↦S_k}(x), x')    ▷ Validate updated program / 在批上验证更新后的程序得分
11:   M.Update(V ↦ S_k, σ)                            ▷ Update optimizer / 依据观测到的验证分数更新优化器
12: end for
13: (V ↦ S_k) ← M.ExtractOptimizedSets()              ▷ 提取优化后的赋值
14: return Φ_{V↦S}                                    ▷ 返回优化后的程序
```

::: en
Consider an LM program $\Phi$ consisting of $m$ modules, each using some LM. Each module $i$ is defined by a prompt template $p_i$ that contains a set of variables (open slots) $v$. For example, a prompt template for few-shot QA might have variables for instructions, demonstrations, and the target question.
:::

考虑一个由 $m$ 个模块组成的 LM 程序 $\Phi$,每个模块使用某个 LM。模块 $i$ 由一个提示模板(prompt template)$p_i$ 定义,模板包含一组变量(开放槽位 open slots)$v$。例如,少样本问答的提示模板可能有分别对应指令、示例与目标问题的变量。

::: en
Let $V$ be the set of all variables used by prompt templates for $\Phi$, and let $V \mapsto S$ be a total assignment of variables $V$ to strings $S$. We use $\Phi_{V\mapsto S}$ to specify the program $\Phi$ run under such an assignment. Our high-level goal is to find a total assignment that optimizes $\Phi$’s performance with respect to metric $\mu$ on a trainset $D$ that has inputs $X$ and optional metadata $X'$ (such as labels):

$$\Phi^* = \arg\max_{V\mapsto S} \frac{1}{|D|} \sum_{(x,x')\in D} \mu\left(\Phi_{V\mapsto S}(x),\, x'\right) \qquad (2)$$
:::

设 $V$ 为 $\Phi$ 的全部提示模板所用变量的集合,$V \mapsto S$ 表示把变量 $V$ 赋值为字符串集合 $S$ 的一个完全赋值(total assignment)。我们用 $\Phi_{V\mapsto S}$ 表示在该赋值下运行的程序 $\Phi$。我们的高层目标是找到一个完全赋值,使 $\Phi$ 在训练集 $D$ 上关于指标 $\mu$ 的表现最优;其中 $D$ 含输入 $X$ 与可选元数据 $X'$(如标签):

$$\Phi^* = \arg\max_{V\mapsto S} \frac{1}{|D|}\sum_{(x,x')\in D}\mu\left(\Phi_{V\mapsto S}(x),\, x'\right) \qquad (2)$$

::: en
This is the problem faced by people designing LM programs. It is intractable, as (i) each string $s \in S$ can take on any value, (ii) the metric $\mu$ provides supervision only at the level of the entire task, so every variable in $V$ is latent, and (iii) we assume no access to the gradients or embeddings of the LMs involved, which rules out many RL and prompt-tuning algorithms (Zhang et al., 2022; Li and Liang, 2021; Shin et al., 2020). In addition, (iv) system designers generally have small datasets $D$ and (v) small budgets of LM calls for evaluating $\Phi$.
:::

这就是设计 LM 程序的人们所面对的问题。它是不可行的(intractable),因为:(i) 每个字符串 $s \in S$ 可以取任意值;(ii) 指标 $\mu$ 只在整个任务的层面提供监督,所以 $V$ 中的每个变量都是隐变量(latent);(iii) 我们假设无法访问所涉 LM 的梯度或嵌入,这排除了许多 RL 与 prompt-tuning 算法(Zhang et al., 2022; Li and Liang, 2021; Shin et al., 2020)。此外,(iv) 系统设计者通常只有小数据集 $D$;(v) 用于评估 $\Phi$ 的 LM 调用预算也很小。

::: en
In many cases, we want to optimize just a subset of the variables used by $\Phi$. In the present work, for example, we assume each prompt $p$ has a variable $i$ over free-form instructions and a set of $K$ variables $\{d_{i1}, \dots, d_{ik}\}$ over demonstrations. In these settings, we assume that all the other variables for $\Phi$ are set to constant values.
:::

在很多情况下,我们只想优化 $\Phi$ 所用变量的一个子集。例如在本文中,我们假设每个提示 $p$ 有一个自由格式指令变量 $i$,以及一组共 $K$ 个示例变量 $\{d_{i1},\dots,d_{ik}\}$。在这些设定下,我们假设 $\Phi$ 的所有其他变量都取常数值。

::: en
To find approximate solutions to (2), we work within the general optimization framework defined by Algorithm 1. This framework generalizes prior approaches such as OPRO (Yang et al., 2023) and APE (Zhou et al., 2022) to optimizing LM programs. The main parameters to this method are the optimizer $M$ and the unoptimized program $\Phi$. We assume that each optimizer has methods Initialize, Propose, Update, and ExtractOptimizedSets and that it has some internal state which informs proposals, and updates on calls to update.
:::

为了寻找式 (2) 的近似解,我们在算法 1 定义的通用优化框架内工作。该框架把 OPRO(Yang et al., 2023)、APE(Zhou et al., 2022)等先前方法推广到 LM 程序的优化。该方法的主要参数是优化器 $M$ 与未优化的程序 $\Phi$。我们假设每个优化器都提供 Initialize、Propose、Update、ExtractOptimizedSets 四个方法,并拥有某种内部状态——该状态为提案提供信息,并在调用 update 时被更新。

### 3 设计 LM 程序优化器(Designing LM Program Optimizers)

::: en
Algorithm 1 defines a general optimization framework for LM programs. We seek efficient instantiations of this algorithm in which we minimize the number of times the program $\Phi$ is invoked (Line 10) and, as a result, the number of times we must sample proposals (Line 8). To this end, we are especially interested in building LM program optimizers with strategies that handle the proposal and credit assignment challenges discussed in Section 1. In this section, we present several novel or improved strategies for this. Section 4 then defines a few effective compositions of these strategies that allow us to empirically study their properties in practice. We showcase how these components come together to make LM Program optimizers in Figure 4.
:::

算法 1 定义了 LM 程序的通用优化框架。我们寻求该算法的高效实例化:尽量减少程序 $\Phi$ 被调用的次数(第 10 行),从而减少必须采样提案的次数(第 8 行)。为此,我们尤其关注用能应对第 1 节讨论的提议与信用分配两大挑战的策略来构建 LM 程序优化器。本节给出若干新颖或经改进的策略;第 4 节随后定义这些策略的若干高效组合,让我们得以在实证中研究其性质。图 4 展示了这些组件如何组合成 LM 程序优化器。

#### 3.1 提议问题(The Proposal Problem)

::: en
To make the approximate optimization tractable, we must be able to efficiently sample candidate prompts that are well suited to the nature of our task, program, data, and metric. To do this, we leverage another LM as a ‘proposer’ LM, and consider (i) bootstrapping few-shot examples that demonstrate how to conduct the task, (ii) collecting and summarizing important factors that could inform the construction of high-quality instructions, and/or (iii) meta-optimizing how the proposer LM is used to create high-performing instructions.
:::

要让近似优化可行,我们必须能够高效地采样与任务、程序、数据、指标的性质相契合的候选提示。为此,我们借助另一个 LM 作为"提议器(proposer)LM",并考虑:(i) 自举(bootstrapping)能演示如何执行任务的少样本示例;(ii) 收集并总结可为构建高质量指令提供参考的重要因素;和/或 (iii) 元优化(meta-optimizing)提议器 LM 被用来生成高性能指令的方式。

::: en
Bootstrapping Demonstrations Khattab et al. (2022, 2024) study a simple yet surprisingly effective rejection-sampling strategy for optimizing the prompts of LM programs. Inputs $x$ are sampled from the training set, and run through $\Phi(x)$ to generate input/output traces $\tau$ for each module in the program. If the output scores as measured by metric $\mu$ are successful, i.e. $\mu(\Phi(x), x') \ge \lambda$ for some threshold $\lambda$ and $(x, x') \in D$, they treat all values in the trace as a potential labeled demonstrations (i.e. valid input/output examples) for the respective module in $\Phi$. Given these potential demonstrations, the optimization problem is reduced to selecting combinations of demonstrations (within and across modules) that serve as effective few-shot examples for prompting. Khattab et al. (2024) find this can often outperform hand-written demonstrations for multi-stage programs.
:::

**自举示例(Bootstrapping Demonstrations)** Khattab et al. (2022, 2024) 研究了一种简单却出奇有效的拒绝采样(rejection-sampling)策略来优化 LM 程序的提示。从训练集采样输入 $x$,运行 $\Phi(x)$ 为程序中每个模块生成输入/输出轨迹(trace)$\tau$。若按指标 $\mu$ 衡量的输出得分是成功的,即对某个阈值 $\lambda$ 有 $\mu(\Phi(x), x') \ge \lambda$ 且 $(x,x')\in D$,则把轨迹中的所有取值当作 $\Phi$ 中相应模块的潜在有标签示例(即有效的输入/输出样例)。有了这些潜在示例,优化问题就归结为选择(模块内与跨模块的)示例组合,使其成为提示中的有效少样本示例。Khattab et al. (2024) 发现:对多阶段程序而言,这常常优于手写示例。

::: en
Grounding How can we guide our proposal LM to craft performant instructions for a given module? We hypothesize that providing the proposal LM with relevant context, such as properties of the data, the program, and examples of successful task completions, will allow it to create instructions better suited to the task. Hence, we build a zero-shot LM program for (i) characterizing patterns in the raw dataset $D$, (ii) summarizing the program’s control flow, (iii) bootstrapping program demonstrations, and (iv) collecting per-stage prompts that were previously evaluated with their evaluation scores on the train set. We consider supplying each of these pieces as context to ‘ground’ the LM proposing our instructions. Details on constructing the dataset and program summaries are included in Appendix C.
:::

**接地(Grounding)** 如何引导提议器 LM 为给定模块打造高性能指令?我们假设:向提议器 LM 提供相关上下文——如数据的性质、程序的性质、以及成功完成任务的示例——能让它创造出更贴合任务的指令。为此,我们构建一个零样本 LM 程序来:(i) 刻画原始数据集 $D$ 中的规律;(ii) 总结程序的控制流;(iii) 自举程序示例;(iv) 收集此前在训练集上评估过的各阶段提示及其得分。我们考虑把每一项作为上下文提供,以"接地(ground)"我们提议指令所用的 LM。数据集摘要与程序摘要的构造细节见附录 C。

::: en
Learning To Propose Every proposal strategy has several hyperparameters, e.g. the temperature used for instruction generation and whether to ground the proposer with a data summary, program control flow, etc. Optimal configurations of these hyperparameters may depend in practice on the task, program, and proposer LM. For example, the dataset summary may be essential to a logical reasoning task but may distract a small proposer LM for highly familiar tasks like factoid question answering. Motivated by this, in learning to propose, we parameterize proposal hyperparameters, and learn a Bayesian model over several trials to find what proposal strategy works for a given task, program, and LM setup.
:::

**学习提议(Learning To Propose)** 每种提议策略都有若干超参数,例如生成指令所用的温度、是否给提议器提供数据摘要、程序控制流等。这些超参数的最优配置在实践中可能取决于任务、程序与提议器 LM。例如,数据摘要对逻辑推理任务可能至关重要,却可能让小型提议器 LM 在事实问答这类高度熟悉的任务上分心。受此启发,在学习提议中,我们把提议超参数本身参数化,并在多次试验上学习一个贝叶斯模型,以找出适合给定任务、程序与 LM 配置的提议策略。

#### 3.2 信用分配(Credit Assignment)

::: en
Proposed assignments may be combined in many configurations. To search this space, we must identify the contribution of specific choices to LM program performance. We propose and explore three solutions for this credit-assignment problem: greedy, surrogate, and history-based.
:::

被提出的赋值可以组合出许多配置。要搜索这一空间,我们必须识别具体选择对 LM 程序性能的贡献。我们提出并探索这一信用分配问题的三种解法:贪心(greedy)、代理模型(surrogate)与基于历史(history-based)。

::: en
Greedy As one technique, we consider proposing and evaluating single-stage changes to the LM program separately. This method limits the misattribution of errors to incorrect stages, but is inefficient as (i) changes must be applied one at a time, and (ii) changes to some stages may not change program-level performance until other stages are improved first. Our preliminary experimentation with greedy credit assignment demonstrated that it was no more effective than other approaches but it imposed considerably worse time complexity.
:::

**贪心(Greedy)** 作为一种技术,我们考虑对 LM 程序的单阶段修改分别进行提议与评估。该方法限制了把错误误归因到错误阶段,但效率很低:(i) 修改必须逐个应用;(ii) 对某些阶段的修改可能要等其他阶段先被改进,才会改变程序级性能。我们对贪心信用分配的初步实验表明:它并不比其他方法更有效,时间复杂度却糟糕得多。

::: en
Surrogate To achieve more efficient credit assignment, we propose the use of Bayesian learning, which is known for it’s ability to efficiently optimize functions with multiple latent variables. In this setup, a surrogate model learns to predict the quality of different parameter combinations from previous evaluations, allowing us to focus future exploration on the promising regions of the search space. In practice, we use Optuna’s implementation of the Tree Structured Parzen Optimizer to build a Bayesian model over the quality of parameter combinations for the LM program (Akiba et al., 2019; Bergstra et al., 2011). This multivariate variation of TPE models joint contributions between parameter choices, allowing us to jointly optimize our program’s variables (Falkner et al., 2018). In short, surrogate-based optimization allows us to optimize efficiently over a discrete set of existing parameter proposals. However, a shortcoming of this is that it only allows for optimization over a fixed set of proposals. Learnings from past evaluations cannot be used to improve the proposals themselves.
:::

**代理模型(Surrogate)** 为了实现更高效的信用分配,我们提议使用贝叶斯学习——它以高效优化含多个隐变量的函数而著称。在此设定下,一个代理模型(surrogate model)从以往的评估中学习预测不同参数组合的质量,使我们能把未来的探索聚焦到搜索空间中有希望的区域。实践中,我们使用 Optuna 实现的树结构 Parzen 优化器(Tree Structured Parzen Optimizer),为 LM 程序的参数组合质量建立贝叶斯模型(Akiba et al., 2019; Bergstra et al., 2011)。TPE 的这一多变量变体能建模参数选择之间的联合贡献,使我们能够联合优化程序的各变量(Falkner et al., 2018)。简言之,基于代理模型的优化让我们能在既有的离散参数提案集合上高效优化;但其缺点是只能在固定的提案集合上优化——来自过去评估的经验无法用来改进提案本身。

::: en
History-Based Here we make the assumption that given a history of past evaluations, a sufficiently strong LM could perform credit assignment, removing the need for an explicit surrogate model. This would allow us to perform credit assignment and propose improved instructions simultaneously, as the proposer LM could in theory do both at once. Following the strategy outlined in OPRO (Yang et al., 2023), we rely on the proposer LM to learn assigned credit from a history of evaluated instructions and their scores by including these in the context. The proposer LM then outputs a new instruction based on this information. In Section 4, we cover a few ways in which the LM can be instructed to conduct this credit assignment process more or less explicitly.
:::

**基于历史(History-Based)** 这里我们假设:给定过往评估的历史,一个足够强的 LM 可以自己完成信用分配,从而免去显式的代理模型。这将允许我们同时进行信用分配与提出改进指令,因为理论上提议器 LM 可以一次完成两件事。遵循 OPRO(Yang et al., 2023)概述的策略,我们把已评估指令及其分数的历史纳入上下文,依靠提议器 LM 从中学习被分配的信用;提议器 LM 随后基于这些信息输出一条新指令。第 4 节将介绍几种或多或少显式地指示 LM 执行这一信用分配过程的方式。

### 4 优化器(Optimizers)

::: en
We now motivate specific instantiations of optimizer algorithms composed of the algorithmic strategies outlined in Section 3. We describe the algorithms that are the focus of our experimental investigation, and leave full descriptions for the remaining optimizers to Appendix F.
:::

下面我们说明由第 3 节所述算法策略组合而成的具体优化器算法实例。我们重点描述实验研究的核心算法,其余优化器的完整描述留给附录 F。

#### 4.1 Bootstrap Random Search(自举随机搜索)

[图 2: Figure 2: Bootstrap Random Search. In Step 1, demonstrations are bootstrapped by running training inputs through the program $\Phi$ and keeping traces that produce sufficiently high scoring outputs, as judged by metric $\mu$. In Step 2, these bootstrapped demonstration sets are searched over using random search, and the most performant set is returned.]

中文说明:图 2 展示 Bootstrap Random Search(自举随机搜索)优化器。第 1 步"Bootstrap Demonstrations":把训练输入(与元数据)跑过程序 $\Phi$,由指标 $\mu$ 判定输出得分,保留得分足够高的轨迹,作为各模块的自举示例;第 2 步"Search Combinations":对这些自举示例集的组合做随机搜索(Random Search),返回表现最好的示例集组合(图中标出了 32%、16%、54% 等候选组合的示意得分)。

::: en
Khattab et al. (2024) achieve strong results by generating and selecting task demonstrations for each module using random search. This approach fits into our general framework and serves as a strong baseline in our experiments. This optimization procedure (highlighted in Figure 2) works as follows:

The hyperparameters include: $K$, the number of demonstrations to use for each module in $\Phi$, and $N$, the number of total sets to bootstrap and evaluate. To Initialize, $N$ sets of few-shot examples are bootstrapped using the Bootstrapping Demonstrations procedure described in 3.1. An input-output pair $(x, x') \in D$ is randomly sampled from $D$, where $x$ is an input to the program and $x'$ contains metadata (e.g. empty or final answers). Then, $\Phi(x)$ is run, which generates a full trace $\tau$ of the steps that $\Phi$ used for example $x$. If the output scores highly, i.e. $\mu(\Phi(x), x') \ge \lambda$ for some threshold $\lambda$ and given metadata or final label $x'$, we assume the trace to be correct, and use the inputs / outputs for each module in the trace as candidate few-shot examples. This process is repeated until $N$ sets of $K$ few-shot examples for each module have been bootstrapped. To Propose, we sample a set of few-shot examples and use them to parameterize each module in $\Phi$. To Update, the parameterized $\Phi$ is added to a global store along with its evaluation score on the training set (or a dedicated validation split thereof). To ExtractOptimizedSets, the top-scoring assignment is returned.
:::

Khattab et al. (2024) 用随机搜索为每个模块生成并选择任务示例,取得了很强的结果。该方法契合我们的通用框架,并在实验中充当强基线。这一优化过程(见图 2)的工作方式如下:

超参数包括:$K$($\Phi$ 中每个模块使用的示例数量)与 $N$(自举并评估的总组数)。**Initialize**:用 3.1 节的自举示例过程自举出 $N$ 组少样本示例。从 $D$ 中随机采样输入–输出对 $(x, x') \in D$,其中 $x$ 是程序输入,$x'$ 含元数据(如为空或为最终答案)。然后运行 $\Phi(x)$,生成 $\Phi$ 处理示例 $x$ 所用步骤的完整轨迹 $\tau$。若输出得分足够高——即对某阈值 $\lambda$、给定元数据或最终标签 $x'$ 有 $\mu(\Phi(x), x') \ge \lambda$——我们就认为轨迹正确,并把轨迹中各模块的输入/输出用作候选少样本示例。重复此过程,直到为每个模块自举出 $N$ 组、每组 $K$ 条少样本示例。**Propose**:采样一组少样本示例,用它们参数化 $\Phi$ 的各模块。**Update**:把参数化后的 $\Phi$ 连同它在训练集(或其专属验证切分)上的评估得分加入全局存储。**ExtractOptimizedSets**:返回得分最高的赋值。

#### 4.2 Module-Level OPRO(模块级 OPRO)

[图 3: Figure 3: The Module-Level OPRO optimizer. A history of module-level instructions and program score pairs are given as input to the proposer LM to generate a new instruction for each module. These are then evaluated in the program, and the resulting score is added back with each module’s instruction to the module’s history. The process repeats for I iterations.]

中文说明:图 3 展示 Module-Level OPRO 优化器:把"模块级指令 + 程序得分"的历史对(<instruction, score> 对,如 (i, s) …)作为输入交给提议器 LM,为每个模块生成一条新指令;这些新指令在程序中一起评估,得到的程序分数再连同各模块的指令加回该模块的历史;过程重复 $I$ 轮。

::: en
We seek to extend the OPRO algorithm (Yang et al., 2023) to an arbitrary LM program $\Phi$, e.g. with $m \ge 1$ stages embedded in a larger program. In OPRO, the proposer LM is provided with a history of proposed instructions and their scores, allowing it to learn to propose better instructions over time. To extend OPRO, we first consider an approach we refer to as Module-Level OPRO, in which we assume that the program score is a good enough proxy for an individual instruction’s quality. In other words, even though the program is parameterized with $m$ instructions, we will assume that the score is reflective enough of each. Module-level OPRO (Figure 3) works as follows:

To Initialize, a seed instruction is used to parameterize each module in $\Phi$, which is evaluated. To Propose, the resulting score and the $i\text{th}$ module’s instruction are inputted into the proposer LM to create a new instruction for module $i$. This is done for all $m$ modules. The set of $m$ generated instructions are then used to parameterize $\Phi$, and the parameterized program is evaluated. To Update, each instruction and the score is added to the history for each module. The OPRO sub-routine is run again with the updated histories to create a new set of instructions. We note that optimizers for each stage are provided with histories of module-level trajectories and proxy scores only. This process continues until the maximum number of iterations is reached. To ExtractOptimizedSets, the parameterization of $\Phi$ that scored highest is returned.
:::

我们希望把 OPRO 算法(Yang et al., 2023)扩展到任意 LM 程序 $\Phi$,例如嵌入更大程序中的 $m \ge 1$ 个阶段。在 OPRO 中,提议器 LM 会得到"已提议指令及其分数"的历史,从而随时间学习提出更好的指令。为扩展 OPRO,我们首先考虑一种称为 Module-Level OPRO 的方法:假设程序分数足以代理单条指令的质量。换言之,尽管程序由 $m$ 条指令参数化,我们仍假设该分数对每条指令都有足够的代表性。Module-Level OPRO(图 3)的工作方式如下:

**Initialize**:用一条种子指令(seed instruction)参数化 $\Phi$ 的每个模块并评估。**Propose**:把得分与第 $i$ 个模块的指令输入提议器 LM,为模块 $i$ 生成新指令;对全部 $m$ 个模块逐一执行。随后这 $m$ 条生成的指令一起参数化 $\Phi$,并评估参数化后的程序。**Update**:把每条指令与得分加入各模块的历史。再用更新后的历史重新运行 OPRO 子例程,生成新的一组指令。注意,每个阶段的优化器只能看到模块级轨迹与代理分数的历史。该过程持续到最大迭代数。**ExtractOptimizedSets**:返回得分最高的 $\Phi$ 参数化。

#### 4.3 MIPRO

[图 4: Figure 4: The MIPRO optimizer. In Step 1, demonstrations are bootstrapped using the same process from Step 1 of Bootstrap Random Search. In Step 2, instructions are proposed using the grounding strategy described in 3.1. In Step 3, Bayesian optimization is used to find the best performing combination of instruction and demonstration candidates.]

中文说明:图 4 展示 MIPRO 优化器三步流程:第 1 步与 Bootstrap Random Search 相同,自举示例;第 2 步按 3.1 节的接地策略提议指令候选——为每个模块汇总数据集摘要(Summary)、示例(Demos)、提示工程建议(Tips)与历史指令(Instructions)等上下文,由提议器 LM 生成候选;第 3 步用贝叶斯搜索(Bayes Search)在"指令候选 × 示例候选"的组合空间中寻找表现最好的参数化(图中 32%、16%、54% 为示意得分)。

::: en
To relax OPRO’s strong assumptions, we propose the use of a Bayesian surrogate model to explicitly learn the sensitivity of task-level scores to module-level parameters such as instructions and demonstrations throughout optimization. We refer to this approach as MIPRO (Multi-prompt Instruction PRoposal Optimizer). By separating the task of credit assignment from prompt proposal, we allow for the proposal LM to focus on the task of proposal only. Credit assignment and final selection is then done post-hoc using our surrogate model.
:::

为了放宽 OPRO 的强假设,我们提议使用贝叶斯代理模型,在优化过程中显式学习任务级分数对模块级参数(如指令与示例)的敏感度。我们把这一方法称为 MIPRO(Multi-prompt Instruction PRoposal Optimizer,多提示指令提议优化器)。通过把信用分配与提示提议两项任务分离,提议器 LM 可以专注于提议本身;信用分配与最终选择则事后由代理模型完成。

::: en
Bayesian optimization is known for its robustness to noise, as it effectively incorporates uncertainty into the optimization process (Snoek et al., 2012). We therefore propose evaluating over mini-batches of our training data, rather than the full set with each iteration. This allows us to explore and exploit parameter configurations more efficiently. The MIPRO algorithm (Figure 4) is as follows:
:::

贝叶斯优化以对噪声的鲁棒性著称,因为它把不确定性有效地纳入优化过程(Snoek et al., 2012)。因此我们提议在训练数据的 minibatch 上评估,而不是每轮都在全量数据上评估。这让我们能更高效地探索与利用参数配置。MIPRO 算法(图 4)如下:

::: en
To Initialize, MIPRO bootstraps a set of $N$ few-shot example sets and instructions per module using the Bootstrap Demonstration and Grounding strategies respectively, found in 3.1. Latent categorical variables representing the choice of few-shot examples and instructions for each module are initialized with a uniform prior. To Propose, we use the sampling rule from the Tree-structured Parzen Estimator (Bergstra et al., 2011) to select the instructions and few-shot examples used to parameterize $\Phi$. To Update, this parameterized $\Phi$ is scored on a randomly selected mini-batch of $B$ samples, and the scores are used to update the Estimator’s priors over parameter quality. To ExtractOptimizedSets, every $S$ steps, the candidate parameterizations of $\Phi$ with the highest mean score over trials is evaluated on the full train-set. At the end, the highest scoring fully evaluated parameterization is returned as the optimal assignment.
:::

**Initialize**:MIPRO 分别用 3.1 节的自举示例与接地策略,为每个模块自举 $N$ 组少样本示例并准备 $N$ 条指令候选。表示"每个模块选用哪组少样本示例、哪条指令"的隐类别变量用均匀先验初始化。**Propose**:用树结构 Parzen 估计器(Tree-structured Parzen Estimator;Bergstra et al., 2011)的采样规则选择用于参数化 $\Phi$ 的指令与少样本示例。**Update**:在随机选取的 $B$ 个样本的 minibatch 上为参数化后的 $\Phi$ 评分,并用得分更新估计器对参数质量的先验。**ExtractOptimizedSets**:每隔 $S$ 步,把试验中平均得分最高的候选 $\Phi$ 参数化放到完整训练集上评估;最终返回经过完整评估、得分最高的参数化作为最优赋值。

#### 4.4 其他 MIPRO 变体(Other MIPRO variants)

::: en
0-Shot MIPRO is a straightforward extension of MIPRO that simply optimizes over instructions only, rather than both jointly. This could be desirable for cost or context-window constraints.
:::

**0-Shot MIPRO** 是 MIPRO 的直接扩展:只优化指令,而非指令与示例联合优化。在成本或上下文窗口受限时,这可能是理想选择。

::: en
Bayesian Bootstrap is the restricted version of MIPRO to optimizing over bootstrapped demonstrations. This may be ideal when few-shot examples are essential to the task or when we have already identified a good instruction and want to use our budget to optimize demos alone.
:::

**Bayesian Bootstrap** 是 MIPRO 限定为只优化自举示例的版本。当少样本示例对任务至关重要,或已找到好指令、想用预算单独优化示例时,它可能是理想选择。

::: en
MIPRO++ applies a Bayesian surrogate model to optimize proposal hyperparameters, rather than the choice of LM program parameters themselves. This follows directly from the Learning to Propose strategy discussed in Section 3.1. In the full form of this approach, a surrogate model is used to learn optimized parameters for proposing instructions, as well as for bootstrapping demonstrations. However, in the context of this work, we focus on evaluating this approach for optimizing our instruction proposal strategy specifically (described next).
:::

**MIPRO++** 用贝叶斯代理模型优化的是提议超参数,而不是 LM 程序参数本身的选择。这直接来自 3.1 节讨论的学习提议策略。在该方法的完整形态中,代理模型既学习指令提议的优化参数,也学习自举示例的优化参数;但在本文中,我们聚焦于评估它对指令提议策略的优化(见下)。

::: en
0-Shot MIPRO++ tunes instructions by meta-optimizing how or whether our Grounded instruction proposal strategy uses the dataset summary (boolean), uses the program summary (boolean), adjusts the proposer LM temperature (float), provides the proposer LM a plain-text tip on prompt engineering (categorical; see Appendix C), and selects a specific set of bootstrapped demos to show to the proposer LM (categorical). A Bayesian model with the same mini-batching strategy employed in MIPRO is then used to optimize over these hyperparameters. A program with the newly proposed instruction is evaluated on each trial, using the mini-batching approach described earlier. The best fully-evaluated program is returned.
:::

**0-Shot MIPRO++** 通过元优化来调整指令:被元优化的维度包括接地式指令提议策略是否使用数据集摘要(布尔)、是否使用程序摘要(布尔)、提议器 LM 的温度(浮点)、给提议器 LM 的纯文本提示工程建议 tip(类别型;见附录 C)、以及给提议器 LM 展示哪一组自举示例(类别型)。随后用与 MIPRO 相同 minibatch 策略的贝叶斯模型在这些超参数上做优化。每轮试验都会评估带有新提议指令的程序,采用前述 minibatch 方式;最终返回完整评估中最好的程序。

#### 4.5 其他 OPRO 变体(Other OPRO variants)

::: en
Program-Level OPRO provides the proposer LM with a history of full, multi-stage trajectories and relies on it to assign credit for task-level scores to the program stages. While Module-level OPRO embeds the assumptions that there is no inter-assignment dependency and that credit assignment across modules is equal, Program-level OPRO assumes that an LM will successfully complete credit-assignment when provided with long trajectory histories. These are all very strong assumptions. In particular, information contained in histories is likely to be lost as history length grows (Liu et al., 2023). In our experiments, we opt for using Module-level OPRO because Program-Level OPRO is more complex and did not appear to provide additional performance gains.
:::

**Program-Level OPRO** 向提议器 LM 提供完整多阶段轨迹的历史,依靠它把任务级分数的信用分配到程序各阶段。Module-level OPRO 内嵌了"各赋值之间没有相互依赖、跨模块的信用分配是均等"的假设,而 Program-level OPRO 假设 LM 在拿到长轨迹历史时能成功完成信用分配。这些都是很强的假设;尤其是,历史变长时其中的信息很可能丢失(Liu et al., 2023)。实验中我们选用 Module-level OPRO,因为 Program-Level OPRO 更复杂,且似乎没有带来额外性能收益。

::: en
CA-OPRO “Coordinate-Ascent” OPRO (CA-OPRO) employs a greedy credit assignment approach to extend OPRO to multi-stage settings. It iterates through each module $m$ in the program, proposes a new set of $N$ instructions for $m$ using Module-Level OPRO’s proposal function, and evaluates each proposal by keeping all other parameters in the program fixed. It then updates module $m$ with the best evaluated instruction so far, and repeats with the next module. This entire process is then repeated $D$ times. From initial experiments, we found CA-OPRO’s performance did not justify its inefficiency, so we focus our experiments on evaluating other methods more thoroughly.
:::

**CA-OPRO**("坐标上升"OPRO,Coordinate-Ascent OPRO)采用贪心信用分配方式把 OPRO 扩展到多阶段设定。它遍历程序中的每个模块 $m$:用 Module-Level OPRO 的提议函数为 $m$ 提议 $N$ 条新指令,并在固定程序中所有其他参数的前提下逐一评估;随后把迄今为止评估最好的指令更新给模块 $m$,再处理下一个模块。整个过程再重复 $D$ 轮。初步实验发现 CA-OPRO 的性能配不上它的低效,因此我们把实验精力集中在更彻底地评估其他方法上。

### 5 实验设置(Experimental Setup)

#### 5.1 基准(Benchmark)

**表 1:DSPy 优化器基准及配套程序(DSPy Optimizer Benchmark and associated programs)。我们在七个多样化程序上对优化器做基准测试,细节见附录 A 与 E。**

| 基准任务 | 任务类型 | 程序 | 模块数 | LM 调用数 | 指标 |
|---|---|---|---|---|---|
| HotPotQA | 多跳问答 | Multi-Hop Retrieval(多跳检索) | 2 | 3 | Exact Match |
| HotPotQA Conditional | 多跳问答 | Multi-Hop Retrieval(多跳检索) | 2 | 3 | Custom(自定义) |
| Iris | 分类 | Chain of Thought | 1 | 1 | Accuracy |
| Iris-Typo | 分类 | Chain of Thought | 1 | 1 | Accuracy |
| Heart Disease | 分类 | Answer Ensemble(答案集成) | 2 | 4 | Accuracy |
| ScoNe | 自然语言推理 | Chain of Thought | 1 | 1 | Exact Match |
| HoVer | 多跳声明验证 | Multi-Hop Retrieval(多跳检索) | 4 | 4 | Recall@21 |

::: en
We develop seven tasks (i.e. seven groups of dataset, metric, and LM program) to evaluate LM program optimizers. Table 1 presents our tasks, whose full descriptions, splits, and DSPy program pseudocode are presented in Appendices A, B.1 and E, respectively. We use 500 examples for training, 500 for our development, and a test set of 2k examples (or the full test set if smaller).
:::

我们开发了七个任务(即七组"数据集 + 指标 + LM 程序")来评估 LM 程序优化器。表 1 列出这些任务,完整描述、数据切分与 DSPy 程序伪码分别见附录 A、B.1 与 E。训练用 500 个示例,开发用 500 个,测试集为 2k 个示例(若原测试集更小则用全量)。

::: en
As Table 1 shows, we include four multi-stage and two single-stage programs. HotPotQA (Yang et al., 2018), in the “fullwiki” setting, requires systems to answer factoid questions by retrieving two relevant articles from Wikipedia. We build a program with a module for generating search queries (invoked twice) and another for generating the final answer. This is a canonical test of LM program optimizers, based on Khattab et al. 2024.
:::

如表 1 所示,我们纳入四个多阶段程序与两个单阶段程序。HotPotQA(Yang et al., 2018)在"fullwiki"设定下要求系统从维基百科检索两篇相关文章来回答事实型问题。我们构建的程序包含一个生成搜索查询的模块(被调用两次)与一个生成最终答案的模块。基于 Khattab et al. 2024,这是 LM 程序优化器的经典测试。

::: en
We hypothesize that optimizing free-form instructions can have the most impact on tasks with subtle rules that cannot be properly inferred through a few examples. We devise HotPotQA Conditional to test this: we change the answer format accepted from the program depending on whether the answer is a person, a date, a place, etc. We also include two classical classification tasks: Iris (Fisher 1936; flower classification given six real-numbered features) and Heart Disease (Detrano et al. 1989; binary classification given 13 categorical and continuous features). We test Iris in two settings, one with a misspelling in the prompt that may confuse the LM and one corrected.¹ Iris can be nearly solved with a simple set of rules (not provided to the LM), so we seek to test if LM program optimizers can automatically teach LMs a Chain-of-Thought behavior to also perform well on such tasks. In contrast, it may be harder to find a small number of crucial patterns in Heart Disease, and we thus test a program that generates three clinical opinions using Chain-of-Thought LM calls and then generates a final judgment accordingly. To assess whether optimizers can express data-specific nuances that are not evident from the program itself, we use ScoNe (She et al., 2023), an entailment task in which LMs must reason about logical puzzles with nested negation. Lastly, we evaluate three-hop retrieval over unchecked claims using HoVer (Jiang et al., 2020). Our LM program alternates three times between generating queries, using them for retrieval from Wikipedia, and using the results to inform future queries. We use HoVer’s gold labels for the documents to be retrieved for each input claim to report Retrieval@21 with all top-10 retrieved documents across three hops.
:::

我们假设:对带有"无法通过少数示例恰当推断的微妙规则"的任务,优化自由格式指令的影响最大。为此我们设计了 HotPotQA Conditional:程序可接受的答案格式随答案是人物、日期、地点等而变化。我们还纳入两个经典分类任务:Iris(Fisher 1936;给定 6 个实数特征做鸢尾花分类)与 Heart Disease(Detrano et al. 1989;给定 13 个类别与连续特征做二分类)。Iris 测两种设定:提示中含一个可能干扰 LM 的拼写错误,以及改正后的版本。¹ Iris 用一组简单规则(未提供给 LM)即可近乎解决,因此我们想测试 LM 程序优化器能否自动教会 LM 一种思维链行为、让其在此类任务上也表现良好。相比之下,Heart Disease 中可能较难找到少数关键模式,因此我们测试的程序先用三次思维链 LM 调用生成三份临床意见,再据此生成最终判断。为评估优化器能否表达程序本身看不出来的数据特定细节,我们使用 ScoNe(She et al., 2023)——一个要求 LM 推理含嵌套否定的逻辑谜题的蕴含任务。最后,我们用 HoVer(Jiang et al., 2020)评估对未核查声明的三跳检索:LM 程序在"生成查询 → 用查询从维基百科检索 → 用结果指导后续查询"之间交替三轮;我们用 HoVer 每条输入声明应检索文档的金标签,以三跳全部 top-10 检索文档计算 Retrieval@21。

> 脚注 1:该拼写错误最初是意外(把花分类成 "versicolour" 而非 "versicolor")。但它恰好构成"从错误指定的提示出发做优化"的真实测试,因此我们报告两种设定。未来工作应允许 LM 编程抽象检测此类错误。

#### 5.2 方法与模型(Methods & Models)

::: en
We evaluate the optimizers discussed above for (i) instruction-only optimization, (ii) few-shot optimization, and (iii) joint instruction & few-shot optimization. For instruction-only optimization, we compare Module-Level OPRO, 0-Shot MIPRO, and 0-Shot MIPRO++. For optimizing few-shot demonstrations only, we compare Bootstrap Random Search (RS) with Bayesian Bootstrap. For optimizing both instructions and few-shot demonstrations together, we use MIPRO. We use an un-optimized LM Program as a baseline. In order to evaluate the utility of Grounding, we compare Module-Level OPRO with a version without Grounding, which we refer to as Module-Level OPRO−G. In these experiments, we use only the components described in the original OPRO paper in our proposal prompt: few-shot examples, and a history of previously proposed instructions and their scores.
:::

我们从三方面评估上述优化器:(i) 仅优化指令;(ii) 仅优化少样本示例;(iii) 指令与少样本示例联合优化。仅优化指令时,比较 Module-Level OPRO、0-Shot MIPRO 与 0-Shot MIPRO++;仅优化少样本示例时,比较 Bootstrap Random Search(RS)与 Bayesian Bootstrap;联合优化指令与示例时用 MIPRO。未优化的 LM 程序作为基线。为评估接地的效用,我们把 Module-Level OPRO 与去掉接地的版本(记作 Module-Level OPRO−G)比较;该版本的提议提示只使用原 OPRO 论文描述的组件:少样本示例,以及已提议指令及其分数的历史。

::: en
Optimizers are run for a budget of 20–50 trials with full evaluation on the trainset, depending on the task. Note that this translates to a larger number of actual optimization trials for optimizers using minibatching. More information on the exact budgets used for each task, as well as experiment hyperparameters, are detailed in Appendix B. We conduct 5 runs for each method on each task. We use Wilcoxon signed-rank tests between the averages of all runs for each example in the test set to help assess the statistical significance of performance differences between two methods. In the majority of experiments, we use GPT-3.5 as our proposer LM (the model that crafts instructions) with a default temperature of 0.7, and Llama-3-8B as our task model (the LM used inside the LM programs). We note that the instruction proposal temperature is updated as a hyperparameter in our Learning to Learn experiments. For bootstrapping few-shot demonstrations, we use Llama-3-8B as a default teacher-model, but switch to GPT-4o for more challenging tasks (ScoNe and HoVer).
:::

视任务而定,优化器以"在训练集上做 20–50 次全量评估试验"的预算运行。注意,对使用 minibatch 的优化器,这相当于更多次实际优化试验。每任务的确切预算与实验超参数详见附录 B。每个方法在每个任务上跑 5 次;我们对测试集每个示例在所有轮次上的平均值之间做 Wilcoxon 符号秩检验,以帮助评估两方法性能差异的统计显著性。在多数实验中,提议器 LM(负责打磨指令的模型)用 GPT-3.5(默认温度 0.7),任务模型(LM 程序内部使用的 LM)用 Llama-3-8B。说明:在"Learning to Learn"实验中,指令提议温度作为超参数被更新。自举少样本示例时,默认教师模型用 Llama-3-8B,但对更难的任务(ScoNe 与 HoVer)换用 GPT-4o。

### 6 结果与讨论(Results & Discussion)

::: en
Table 2 summarizes our main results, from which we derive five overarching lessons.
:::

表 2 汇总了主结果,我们从中提炼出五条总体性 lesson。

**表 2:5 次运行的平均结果,按"仅优化指令(即 0-shot 提示)、仅优化示例、两者都优化"分组。每列的最佳值在原文中以粗体标出,表示相对第二名具有 Wilcoxon 符号秩检验($p < .05$)支持的显著最优;若显著性未确认,则多项并列加粗以表示性能相当。**

**仅优化指令(0-shot)**

| 优化器 | ScoNe 训/开/测 | HotPotQA 训/开/测 | HoVer 训/开/测 | HotPotQA Cond. 训/开/测 | Iris 训/测 | Iris-Typo 训/测 | Heart Disease 训/测 |
|---|---|---|---|---|---|---|---|
| N/A(未优化) | 57.0 / 56.2 / 69.1 | 35.4 / 31.8 / 36.1 | 30.2 / 30.8 / 25.3 | 13.8 / 10.5 / 6 | 46.4 / 40.9 | 34.7 / 32 | 23.3 / 26.8 |
| Module-Level OPRO−G | 70.0 / 67.4 / 76.1 | 36.0 / 31.7 / 36.0 | 30.0 / 30.0 / 25.7 | – | – | – | – |
| Module-Level OPRO | 69.1 / 67.6 / 73.5 | 41.9 / 36.2 / 39.0 | 37.1 / 38.6 / 32.5 | – | – | – | – |
| 0-Shot MIPRO | 66.3 / 65.2 / 71.5 | 40.2 / 34.2 / 36.8 | 37.7 / 38.4 / 33.1 | 22.6 / 20.3 / 14.6 | 40.8 / 36.4 | 56.8 / 56.7 | 26.8 / 25.8 |
| 0-Shot MIPRO++ | 69.0 / 66.9 / 75.7 | 41.5 / 36.2 / 39.3 | 37.1 / 37.3 / 32.6 | – | – | – | – |

**仅优化示例(few-shot)**

| 优化器 | ScoNe 训/开/测 | HotPotQA 训/开/测 | HoVer 训/开/测 | HotPotQA Cond. 训/开/测 | Iris 训/测 | Iris-Typo 训/测 | Heart Disease 训/测 |
|---|---|---|---|---|---|---|---|
| Bootstrap RS | 74.9 / 69.6 / 75.4 | 48.6 / 44.0 / 45.8 | 42.0 / 42.0 / 37.2 | 16.4 / 15.0 / 10.4 | 95.2 / **94.1** | 58.9 / 58.7 | **78.4** / **79.2** |
| Bayesian Bootstrap | **75.4** / 67.4 / 77.4 | **49.2** / **44.8** / 46.2 | 44.6 / 44.7 / 37.6 | – | – | – | – |

**两者都优化**

| 优化器 | ScoNe 训/开/测 | HotPotQA 训/开/测 | HoVer 训/开/测 | HotPotQA Cond. 训/开/测 | Iris 训/测 | Iris-Typo 训/测 | Heart Disease 训/测 |
|---|---|---|---|---|---|---|---|
| MIPRO | 74.6 / **69.8** / **79.4** | 49.0 / 43.9 / **46.4** | **44.7** / **46.7** / **39.0** | **28.4** / **28.1** / **23.3** | **98.4** / 88.6 | **69.1** / **68.7** | 75.2 / 74.2 |

> 译注:表中"训/开/测"分别指训练集 / 开发集 / 测试集得分。此处加粗标出各列最高值;原文的粗体以统计显著性为准(不显著时多项并列加粗,例如 HotPotQA 测试列 MIPRO 46.4 与 Bayesian Bootstrap 46.2 接近),个别并列加粗可能与"仅标最大值"略有出入,请以原文 PDF 为准。

::: en
Lesson 1: Optimizing bootstrapped demonstrations as few-shot examples is key to achieving the best performance. For the majority of tasks, we find that optimizing boostrapped demonstrations alone yields significantly better performance than optimizing instructions alone. We confirm this with a Wilcoxon signed-rank statistical test, which shows that even simple Bootstrap Random Search beats the best instruction-only optimizer for a given task in all but one case. The exception to this is HotPotQA Conditional, which supports our hypothesis and findings discussed in Lesson 3. We finally note that creating the right set of bootstrapped demonstrations is important. Our optimization runs indicate that there is high variation in the performance resulting from different few-shot sets (see Appendix G). We thus infer that strong bootstrapped examples provide information pertaining to successful reasoning behavior more than just, say, teaching task format.
:::

**Lesson 1:把自举示例优化为少样本示例,是达到最佳性能的关键。**对多数任务,我们发现仅优化自举示例就显著优于仅优化指令。Wilcoxon 符号秩统计检验证实:除一种情形外,简单的 Bootstrap Random Search 都胜过该任务最好的"仅指令"优化器。这个例外就是 HotPotQA Conditional——它恰好支持我们在 Lesson 3 中讨论的假设与发现。最后我们指出,构造对的自举示例集很重要:优化运行显示,不同少样本示例集带来的性能方差很大(见附录 G)。由此我们推断:强的自举示例传递的是关于成功推理行为的信息,而不只是(比如说)教会任务格式。

::: en
Lesson 2: Optimizing both instructions and few-shot examples with MIPRO generally yields the best overall performance. We support this with a statistical test comparing MIPRO with the second highest averaging optimizer for each task. The exceptions to this are HotPotQA, Heart Disease, and Iris without a typo. We hypothesize that instructions are less valuable for tasks like HotPotQA, whose final module is a relatively straightforward Q&A task that is likely in-distribution for many models. For Heart Disease, we hypothesize that this is due to initializing our optimizers with a simple seed instruction that does not convey any classification criteria, which current instruction optimizers have a limited ability to infer.
:::

**Lesson 2:用 MIPRO 同时优化指令与少样本示例,总体上能获得最佳性能。**我们用统计检验比较 MIPRO 与每个任务上平均分第二高的优化器来支持这一结论。例外是 HotPotQA、Heart Disease 与无拼写错误的 Iris。我们假设:对 HotPotQA 这类任务,指令价值较低——其最终模块是一个相对直白的问答任务,很可能在许多模型的分布内。对 Heart Disease,我们推测原因在于:优化器初始化用的是一条不传达任何分类标准的简单种子指令,而现有指令优化器推断分类标准的能力有限。

::: en
Lesson 3: Instruction optimization is most important for tasks with conditional rules that are (i) not immediately obvious to the LM and (ii) not expressible via a limited number of few-shot examples. This hypothesis is supported by our Iris-Typo experiment—and primarily by our HotPotQA Conditional experiments, where we optimize over a seed instruction stating the rules of the task. For this task, we find that even 0-shot instruction optimization outperforms demonstration-only optimization. In these cases, especially if the task is complex, it’s important that we optimize over a seed prompt, as our optimizers are not yet able to infer all task rules. (This lesson is also reflected in the Heart Disease results, as discussed above.) In the Iris-Typo setting, our instruction optimizer even helps correct mistakes in the seed prompt.
:::

**Lesson 3:指令优化对带条件规则的任务最重要——这些规则 (i) 对 LM 而言不是一眼可见,(ii) 无法通过有限几个少样本示例表达。**该假设得到 Iris-Typo 实验的支持,而主要由 HotPotQA Conditional 实验支撑:我们在其中基于一条写明任务规则的种子指令做优化。对该任务,即使 0-shot 指令优化也优于仅优化示例。在这些情形下(尤其当任务复杂时),在种子提示之上做优化很重要,因为我们的优化器尚不能推断出全部任务规则。(如上所述,这条 lesson 也反映在 Heart Disease 的结果中。)在 Iris-Typo 设定下,我们的指令优化器甚至帮助改正了种子提示中的错误。

::: en
Lesson 4: Grounding is helpful for instruction proposal overall, but the best proposal strategy varies by task. In our Module-Level OPRO Grounding ablations, we find that Grounding is essential for performance improvements for HotPotQA and HoVer, but seems to hurt performance for ScoNe. This motivates approaches like MIPRO++, which are able to learn custom proposal strategies for a given task. Indeed, we see that 0-Shot MIPRO++ is able to learn a proposal strategy that recovers this performance for ScoNe. One additional benefit of 0-Shot MIPRO++ is that the learned importance scores from the Bayesian model used to optimize proposal hyperparameters can provide us insight into the utility of each proposal component. Studying these importance scores (found in Appendix D) reveals, across tasks, the highest importance scores go to the choice of bootstrapped demonstrations in the meta-prompt and the tip. We observe that the importance of many parameters varies between tasks: for example, the dataset summary has a high learned importance score for ScoNe, whereas it is one of the least important parameters for HotPotQA and HoVer.
:::

**Lesson 4:接地总体上有利于指令提议,但最佳提议策略因任务而异。**在 Module-Level OPRO 的接地消融中,我们发现接地对 HotPotQA 与 HoVer 的性能提升至关重要,对 ScoNe 却似乎有害。这激发了 MIPRO++ 这类能为给定任务学习定制提议策略的方法。事实上,0-Shot MIPRO++ 确实为 ScoNe 学到了能找回这部分性能的提议策略。0-Shot MIPRO++ 的另一个好处是:用于优化提议超参数的贝叶斯模型给出的学习到的重要性分数,能让我们洞察各提议组件的效用。研究这些重要性分数(见附录 D)可以发现:跨任务来看,得分最高的是"元提示中自举示例的选择"与"tip(提示工程建议)"。我们也观察到许多参数的重要性在任务间变化:例如,数据集摘要在 ScoNe 上学得的重要性分数很高,而在 HotPotQA 与 HoVer 上却几乎是最不重要的参数。

::: en
Lesson 5: There is more to learn about LM program optimizers. When comparing the performance of Module-Level OPRO, 0-Shot MIPRO, and 0-Shot MIPRO++, we find that results are mixed. Bayesian Bootstrap outperforms Bootstrap Random Search for ScoNe, but this finding is not statistically significant for HotPotQA and HoVer. 0-shot MIPRO++ outperforms 0-shot MIPRO for ScoNe and HotPotQA, but is about equivalent in the case of HoVer. Future work may find more differentiated results when studying these optimizers at different optimization budgets: for example, it’s possible that 0-shot MIPRO would perform best in very low budget settings, given that it’s use of minibatching allows it to explore many more parameter options with the same budget. Conversely, 0-shot MIPRO++ may shine in scenarios where budget is not an issue, and spending many trials to learn optimal proposal dynamics could lead to differentiated results. We save this exploration for future work.
:::

**Lesson 5:关于 LM 程序优化器,还有大量未知。**比较 Module-Level OPRO、0-Shot MIPRO 与 0-Shot MIPRO++ 的表现,结果互有胜负。Bayesian Bootstrap 在 ScoNe 上胜过 Bootstrap Random Search,但在 HotPotQA 与 HoVer 上该发现不具统计显著性。0-shot MIPRO++ 在 ScoNe 与 HotPotQA 上胜过 0-shot MIPRO,但在 HoVer 上大体相当。未来工作可在不同优化预算下研究这些优化器,或许能得到更具区分度的结果:例如,0-shot MIPRO 可能在极低预算设定下表现最好——凭借 minibatch,它能在相同预算下探索多得多的参数选项;反之,0-shot MIPRO++ 可能在预算不受限时大放异彩——花大量试验学习最优提议动态可能带来差异化的结果。我们把这一探索留给未来工作。

### 7 相关工作(Related Work)

::: en
Recent work has explored optimizing string prompts, including gradient-guided search (Shin et al., 2020; Wen et al., 2023), reranking brute force search (Gao et al., 2021), evolutionary algorithms (Fernando et al., 2023), prompting other LMs (Yang et al., 2023; Zhou et al., 2023; Pryzant et al., 2023), and reinforcement learning (RL) (Deng et al., 2022; Zhang et al., 2022; Hao et al., 2022). Prior work on RL for prompts focuses on word level edits of only a few words (Deng et al., 2022), phrase level edits (Zhang et al., 2022), or text-to-image generation (Hao et al., 2022). Khattab et al. (2024) present DSPy, a programming model for expressing LM programs and optimizing their prompts and weights. Unlike our work, the authors only explore optimizers based on bootstrapping strong demonstrations. Sordoni et al. (2023) explore joint prompt optimization for stacked LLM calls, modeling this as variational inference and exploring this for two simple layers. Their approach inherently relies on having access to log probabilities for explicitly passed tokens to LMs, an increasingly restrictive assumption in practice (e.g. with commodified LM APIs that allow only text-in-text-out processing). In contrast, our optimizers work on an arbitrary number of modules for any LM program out-of-the-box.
:::

近期工作探索了字符串提示的优化,包括梯度引导搜索(Shin et al., 2020; Wen et al., 2023)、对暴力搜索结果重排(Gao et al., 2021)、进化算法(Fernando et al., 2023)、让其他 LM 提示(Yang et al., 2023; Zhou et al., 2023; Pryzant et al., 2023),以及强化学习 RL(Deng et al., 2022; Zhang et al., 2022; Hao et al., 2022)。此前的提示 RL 工作聚焦于仅少数词的词级编辑(Deng et al., 2022)、短语级编辑(Zhang et al., 2022)或文生图(Hao et al., 2022)。Khattab et al. (2024) 提出 DSPy——一个用于表达 LM 程序并优化其提示与权重的编程模型。与本文不同,作者只探索了基于自举强示例的优化器。Sordoni et al. (2023) 探索堆叠 LM 调用的联合提示优化,将其建模为变分推断,并在两个简单层上做了探索。他们的方法本质上依赖访问显式传入 LM 的 token 的对数概率——在实践中这一假设日益受限(例如商品化 LM API 只允许文本进、文本出)。相比之下,我们的优化器开箱即用,适用于任意 LM 程序、任意数量的模块。

### 8 结论(Conclusion)

::: en
We formalize the problem of optimizing prompts in LM programs (§2). We identify two key challenges of LM program prompt optimization: (1) proposal of a small set of high-quality prompts and (2) credit assignment during optimization. We address these challenges using three proposal generation and three credit assignment strategies (§3) and explore a representative subset of optimizer algorithms (§4) using a new benchmark of diverse tasks (§5.1). Our findings show that optimizing few-shot demonstrations is very powerful, but instruction optimization can be essential for complex task specifications with multiple conditional rules. Finally, we find that jointly optimizing both instructions and demonstrations using the MIPRO optimizer is the most effective approach in five out of seven settings.
:::

我们形式化了 LM 程序中的提示优化问题(§2)。我们识别出 LM 程序提示优化的两个关键挑战:(1) 提议一小组高质量提示;(2) 优化过程中的信用分配。我们用三种提议生成策略与三种信用分配策略应对这些挑战(§3),并用一个新的多样化任务基准(§5.1)探索了优化器算法的一个代表性子集(§4)。我们的发现是:优化少样本示例非常强大,但对含多条条件规则的复杂任务规格,指令优化不可或缺。最后,我们发现用 MIPRO 优化器联合优化指令与示例,是七个设定中五个上最有效的方法。

### 局限(Limitations)

::: en
This work studies a set of optimizers under a fixed budget, but does not examine how optimization dynamics might differ across extremely low or high budget scenarios. As discussed in Section 6, doing so may reveal new insights about the trade-offs between different optimizers, such as those that learn to improve proposals overtime, versus those that optimize over existing proposals very efficiently.
:::

本工作在固定预算下研究一组优化器,但没有考察在极低或极高预算情形下优化动力学会有何不同。如第 6 节所讨论的,这样做可能揭示不同优化器之间权衡的新洞见——例如"随时间学习改进提案"的优化器与"在既有提案上高效优化"的优化器之间的差异。

::: en
In our experiments, we also use a fixed proposer LM and task LM. Future research should assess whether the proposed methods demonstrate consistent performance when employing different models.
:::

实验中我们还固定了提议器 LM 与任务模型。未来研究应评估所提方法在使用不同模型时能否保持一致的性能。

::: en
Furthermore, a limitation of the optimizers introduced in this work is their restricted ability to infer the rules governing complex tasks without a hand-written seed prompt. While some information can be gleaned from grounding—such as dataset details or examples of the task—this may be insufficient for extrapolating a comprehensive set of rules. We encourage subsequent studies to investigate how optimizers could learn such task dynamics without relying on handwritten inputs.
:::

此外,本文提出的优化器有一个局限:在没有手写种子提示时,它们推断支配复杂任务的规则的能力有限。虽然可以从接地中获得一些信息——如数据集细节或任务示例——但这可能不足以外推出一套完整的规则。我们鼓励后续研究探索优化器如何在不依赖手写输入的情况下学到这些任务动态。

::: en
Finally, while we have made efforts to establish a benchmark that covers a diverse range of tasks and programs, there remains more to learn regarding the performance of optimizer methods on increasingly complex tasks and programs. Improving this benchmark presents a promising avenue for future research.
:::

最后,尽管我们已努力建立一个覆盖多样任务与程序的基准,但关于优化器方法在日益复杂的任务与程序上的表现,仍有大量未知。改进这一基准是未来研究的一个有前景的方向。

> 译注:Limitations 之后的致谢(Acknowledgements,列出的资助来源包括 NSF CSGrad4US 奖学金、IBM/Stanford HAI、Hoffman–Yee Grant、WASP 与 Digital Futures 等)与 References 列表不收录,见文首译注。

### 附录 A 详细任务描述(Detailed Task Descriptions)

::: en
HotPotQA (Yang et al., 2018) is a dataset of questions that require reasoning over multiple Wikipedia articles to answer. We adopt the “fullwiki” setting in which the system must retrieve the right articles from all 5M Wikipedia page abstracts. Our LM program, derived from Khattab et al. 2024, involves three stages, given a question: (1) generating a search query that a retrieval model uses to find Wikipedia passages, (2) reading those passages to generate a second “hop” query for the retrieval model, and finally (3) reading all of the retrieved passages to answer the question.
:::

**HotPotQA** HotPotQA(Yang et al., 2018)是一个需要推理多篇维基百科文章才能作答的问题数据集。我们采用"fullwiki"设定:系统必须从全部 500 万条维基百科页面摘要中检索出正确的文章。我们的 LM 程序改编自 Khattab et al. 2024,给定一个问题,共三个阶段:(1) 生成一个搜索查询,由检索模型用来查找维基百科段落;(2) 阅读这些段落,为检索模型生成第二"跳"查询;(3) 最后阅读全部检索到的段落来回答问题。

::: en
HotPotQA Conditional We hypothesize that optimizing instructions can have the most impact on tasks with rules that (1) are not immediately obvious to the task LM and (2) cannot be fully defined through a few examples. To test this, we devise a task that applies additional conditional rules to HotPotQA: depending on the category of the answer, the LM must respond in a specific format:

• When the answer is a person, the response must be in lowercase. When it’s a place, the response should contain no punctuation.
• When the it’s a date, the response must end with “Peace!”, but in no other circumstances.
• If answer falls into another category, the response must be in all caps.

We use GPT-4 to annotate the answer types as “person”, “place”, or “date” with author supervision for applying special conditional rules based on answer type. We use the same multi-hop LM program described above to solve this task, and initialize the program with an instruction describing the rules of the task. This program is then evaluated using exact match along with regex parsing to determine if all other conditions are being followed.
:::

**HotPotQA Conditional** 我们假设:对规则 (1) 不被任务 LM 一眼看出、(2) 无法通过少数示例完整定义的任务,优化指令的影响最大。为测试这一点,我们设计了一个对 HotPotQA 施加额外条件规则的任务:依据答案的类别,LM 必须以特定格式作答:

- 答案是人物时,回答必须全小写;是地点时,回答不得含任何标点。
- 答案是日期时,回答必须以 "Peace!" 结尾,其他情形一律不得如此。
- 答案属于其他类别时,回答必须全大写。

我们用 GPT-4 在作者监督下把答案类型标注为 "person"、"place" 或 "date",用于应用基于答案类型的特殊条件规则。我们用上述同一个多跳 LM 程序求解该任务,并用一条描述任务规则的指令初始化程序。评估时使用精确匹配,外加正则解析来判断其他所有条件是否都被遵守。

::: en
Iris is a classic classification dataset over floating-point features (Fisher, 1936). It involves classifying a flower as one of three iris species given the flower’s sepal and petal width and length. Our LM program for this task is a simple Chain-of-Thought program, initialized the instruction: “Given the petal and sepal dimensions in cm, predict the iris species.” Crucially, we know that Iris can be nearly solved with a simple set of rules (not provided to the LM) and seek to test if LM program optimizers can automatically teach LMs to also perform well on such tasks.
:::

**Iris** Iris 是一个经典的浮点特征分类数据集(Fisher, 1936):给定花萼与花瓣的宽度和长度,把花分为三个鸢尾品种之一。我们的 LM 程序是一个简单的思维链程序,初始指令为:"Given the petal and sepal dimensions in cm, predict the iris species."(给定以厘米计的花瓣与花萼尺寸,预测鸢尾品种。)关键在于,我们知道 Iris 用一组简单规则(未提供给 LM)即可近乎解决,因此想测试 LM 程序优化器能否自动教会 LM 在此类任务上也表现良好。

::: en
Heart Disease (Detrano et al., 1989) is a classification task where it may be harder to find a small number of crucial patterns. Given a set of 13 features including a patient’s age, biological sex, and cholesterol, we must predict whether the patient has heart disease. Our LM program generates three separate clinical opinions using Chain-of-Thought LM calls and then generates a final judgment based on the opinions given.
:::

**Heart Disease** Heart Disease(Detrano et al., 1989)是一个可能较难找到少数关键模式的分类任务:给定包括患者年龄、生理性别、胆固醇在内的 13 个特征,预测患者是否患有心脏病。我们的 LM 程序用三次思维链 LM 调用生成三份独立的临床意见,再根据这些意见生成最终判断。

::: en
ScoNe (She et al., 2023) evaluates logical reasoning with negation. We define a simple Chain-of-Thought program to reason over ScoNe entailment questions and produce a binary answer. ScoNe allows us to represent rich single-stage tasks in our evaluation. We hypothesize that ScoNe’s focus on NLI and logical deduction with nested negations evaluates whether optimizers can express task nuances via instructions or demonstrations.
:::

**ScoNe** ScoNe(She et al., 2023)评估含否定的逻辑推理。我们定义一个简单的思维链程序来推理 ScoNe 蕴含问题并给出二值答案。ScoNe 让我们的评估能覆盖丰富的单阶段任务。我们假设:ScoNe 聚焦 NLI 与嵌套否定逻辑演绎的特点,正好检验优化器能否通过指令或示例表达任务细节。

::: en
HoVer (Jiang et al., 2020) contains claims that require many-hop search steps over Wikipedia to be fact-checked. We consider the sub-task of retrieving all required evidence. Our LM program performs a search on the claim, summarizes the results (LM call 1), adds that to context and proposes the next search query (LM call 2), performs a search, summarizes the results (LM call 3), proposes a search query based on both summaries (LM call 4), and finally searches once more. HoVer has gold labels for the documents to be retrieved. We measure Retrieval@21 with all top-10 retrieved documents across three hops. We restrict HoVer to examples with 3 supporting facts in order to study optimization in a more challenging setting. We note that different supporting facts can originate from the same document, so finding all required documents can sometimes be done in <3 hops. Approximately 67% (83%) of the training (test) sets are 3-hop queries, and the rest are 2-hop queries. In follow-up studies, we recommend filtering by examples that require 3-hops to study retrieval in a more uniform setting.
:::

**HoVer** HoVer(Jiang et al., 2020)包含需要多跳维基百科搜索步骤才能事实核查的声明。我们考虑其中的子任务:检索全部所需证据。我们的 LM 程序先对声明做一次搜索并摘要结果(LM 调用 1),把摘要加入上下文并提出下一个搜索查询(LM 调用 2),再搜索并摘要结果(LM 调用 3),基于两份摘要再提出一个搜索查询(LM 调用 4),最后再搜索一次。HoVer 为应检索的文档提供金标签;我们以三跳全部 top-10 检索文档计算 Retrieval@21。为在更具挑战性的设定下研究优化,我们把 HoVer 限定为含 3 个支持事实的示例。注意不同支持事实可能来自同一文档,所以找到所有必需文档有时不到 3 跳即可完成。训练(测试)集中约 67%(83%)是 3 跳查询,其余为 2 跳。后续研究建议过滤出确需 3 跳的示例,以在更均匀的设定下研究检索。

### 附录 B 实验设置细节(Experiment Setup Details)

#### B.1 数据切分(Data Splits)

::: en
Our data splits are described in Table 3. We generally use 500 examples for training, 500 for our development, and a test set of 2k examples (or the full test set for tasks with test sets <2k samples).
:::

数据切分见表 3。一般而言,训练用 500 个示例、开发用 500 个,测试集为 2k 个示例(测试集不足 2k 的任务用全量)。

**表 3:各数据集的训练 / 开发 / 测试切分。训练数据用于训练优化器;开发数据用作开发集以在内部迭代方法;测试数据用于最终评估与报告。HotPotQA Conditional 的数据集较小,因为标签由人工创建。Iris 与 Heart Disease 不设开发集,因为它们 (1) 是小数据集,(2) 未被用于方法迭代。**

| 基准任务 | 训练 | 开发 | 测试 |
|---|---|---|---|
| HotPotQA | 500 | 500 | 2000 |
| HotPotQA Conditional | 500 | 200 | 200 |
| Iris | 75 | N/A | 75 |
| Heart Disease | 120 | N/A | 183 |
| ScoNe | 500 | 500 | 1200 |
| HoVer | 500 | 500 | 1520 |

#### B.2 优化器预算(Optimizer Budget)

::: en
We optimize HotPotQA and ScoNe with a budget of 50 full evaluation trials (which translates to about 300 minibatch trials). Iris, Heart Disease, and HotPotQA Conditional are run with a budget of 30 full evaluation trials, and HoVer 20 full evaluation trials. We use less trials for HoVer experiments given that it is the most expensive program to run. We use less trials for Iris, Heart Disease, and HotPotQA Conditional given that these experiments were focused on understanding the value of instruction versus few-shot optimization rather than evaluating specific methods, which may need more trials to see differentiated results.
:::

HotPotQA 与 ScoNe 用 50 次全量评估试验的预算优化(折合约 300 次 minibatch 试验)。Iris、Heart Disease 与 HotPotQA Conditional 用 30 次全量评估试验,HoVer 用 20 次。HoVer 是运行成本最高的程序,故试验更少;Iris、Heart Disease 与 HotPotQA Conditional 的实验聚焦于理解"指令优化 vs 少样本优化"的价值,而非评估具体方法(后者可能需要更多试验才能看到差异化结果),故试验也更少。

#### B.3 优化器超参数(Optimizer Hyperparameters)

::: en
Table 4 shows the number of instruction and / or few-shot demonstration candidates for each module ($N$) that 0-Shot MIPRO, Bayesian Bootstrap, and MIPRO were used to optimize over in our experiments. We note that these hyperparameters were not chosen with extensive sweeps, but were instead chosen built on intuition built over running past experiments. Our general rule of thumb was to set $N$ to be $< T/v$, where $T$ is the trial optimization budget, and $v$ is the total number of variables we are optimizing over.
:::

表 4 给出实验中 0-Shot MIPRO、Bayesian Bootstrap 与 MIPRO 所优化的"每模块指令和/或少样本示例候选数($N$)"。说明:这些超参数并非经过大量扫描选出,而是基于过往实验积累的直觉。经验法则是令 $N < T/v$,其中 $T$ 是试验优化预算,$v$ 是被优化的变量总数。

**表 4:优化所用每模块候选数($N$)。该超参数只适用于 0-Shot MIPRO、MIPRO 与 Bayesian Bootstrap 优化器;对其他优化器,探索的候选数等于试验数。**

| 优化器 / 基准任务 | N |
|---|---|
| **0-Shot MIPRO** | |
| HotPotQA | 60 |
| HotPotQA Conditional | 35 |
| Iris | 50 |
| Heart Disease | 30 |
| ScoNe | 70 |
| HoVer | 15 |
| **Bayesian Bootstrap** | |
| HotPotQA | 60 |
| HotPotQA Conditional | N/A |
| Iris | N/A |
| Heart Disease | N/A |
| ScoNe | 70 |
| HoVer | 15 |
| **MIPRO** | |
| HotPotQA | 30 |
| HotPotQA Conditional | 30 |
| Iris | 30 |
| Heart Disease | 15 |
| ScoNe | 70 |
| HoVer | 10 |

#### B.4 语言模型超参数(Language Model Hyperparameters)

::: en
We perform most of our experiments with the LLama 3 8B model (AI@Meta, 2024) which we serve using SGLang (Zheng et al., 2024) on A100 GPUs. We parallelize inference calls across 8 A100 GPUs for many of our experiments. However, only a single GPU capable of running Llama 3 8B or a cloud inference provider would be necessary to replicate all results. The temperature of our Llama model is optimized as a part of the MIPRO++ experiments, but we otherwise use temperature 0.7. We also always use top_p=1.0 sampling for Llama. We generate until the model reaches the max tokens for a given task or the stop tokens “\n\n”, “\n−−−”, “assistant”. For ScoNe this is 200 tokens, for HoVer this is 600 tokens, and for all other tasks this is 150 tokens. Importantly we run Llama 3 without a chat template as we find this behaves better given DSPy’s autocomplete prompt style. For our proposer model, we use GPT-3.5 with temperature 0.7 and top_p=1.0 or GPT-4 with the same settings for ScoNe, HoVer, and Iris.
:::

大多数实验使用 Llama 3 8B 模型(AI@Meta, 2024),通过 SGLang(Zheng et al., 2024)在 A100 GPU 上服务;许多实验把推理调用并行到 8 块 A100。不过,复现全部结果只需一块能跑 Llama 3 8B 的 GPU 或一个云推理服务商即可。Llama 模型的温度在 MIPRO++ 实验中作为被优化对象,其余情况用温度 0.7;Llama 始终用 top_p=1.0 采样。生成直到达到任务的最大 token 数或停止词 "\n\n"、"\n−−−"、"assistant" 为止:ScoNe 为 200 token,HoVer 为 600 token,其余任务均为 150 token。重要的是,我们运行 Llama 3 时不加聊天模板——在 DSPy 的自动补全式提示风格下,这样表现更好。提议模型用 GPT-3.5(温度 0.7、top_p=1.0),ScoNe、HoVer 与 Iris 则用相同设置的 GPT-4。

### 附录 C 接地细节(Grounding Details)

::: en
The following section includes details regarding the grounded prompting strategy used in our methods.
:::

本节给出我们方法中所用接地式提示策略的细节。

#### C.1 指令提议程序(Instruction Proposal Program)

::: en
Below is the signature for an LM program we use to generate instruction candidates. Note that a separate module is used to generate the dataset description and the program description.
:::

下面是我们用来生成指令候选的一个 LM 程序的签名(signature)。注意:数据集描述与程序描述由另外的独立模块生成。

```python
class GenerateSingleModuleInstruction(dspy.Signature):
    """Use the information below to learn about a task that we are trying to solve using calls to an LM,
    then generate a new instruction that will be used to prompt a Language Model to better solve the task."""
    # 译注:利用以下信息了解我们试图通过 LM 调用解决的任务,然后生成一条新指令,用于提示 LM 更好地解决该任务
    dataset_description = dspy.InputField(desc="A description of the dataset that we are using.",)          # 数据集描述
    program_code = dspy.InputField(desc="Language model program designed to solve a particular task.",)     # 程序代码
    program_description = dspy.InputField(desc="Summary of the task the program is designed to solve, and how it goes about solving it.")  # 程序摘要
    module = dspy.InputField(desc="The module to create an instruction for.")                               # 待创建指令的模块
    task_demos = dspy.InputField(desc="Example inputs / outputs of our module.")                            # 该模块的输入/输出示例
    previous_instructions = dspy.InputField(desc="Previous instructions we've attempted, along with their associated scores.")  # 历史指令及得分
    basic_instruction = dspy.InputField(desc="Basic instruction.")                                          # 基础(种子)指令
    tip = dspy.InputField(desc="A suggestion for how to go about generating the new instruction.")          # 提示工程建议
    proposed_instruction = dspy.OutputField(desc="Propose an instruction that will be used to prompt a Language Model to perform this task.")  # 输出:新指令
```

**清单 1:指令提议程序(Instruction Proposal Program)。**

#### C.2 提示工程建议(Tips)

::: en
List of instruction generation tips, used to encourage diversity of features in the instructions generated.
:::

指令生成 tips 列表,用于鼓励所生成指令在特征上的多样性。

```python
tips = {
    "none": "",
    "creative": "Don't be afraid to be creative!",                                   # 大胆创意
    "simple": "Keep the instruction clear and concise.",                             # 清晰简洁
    "description": "Make sure your instruction is very informative and descriptive.", # 信息丰富、描述性强
    "high_stakes": "The instruction should include a high stakes scenario in which the LM must solve the task!",  # 高风险情境
    "persona": "Provide the LM with a persona that is relevant to the task (ie. \"You are a ...\")"  # 给 LM 一个角色设定
}
```

> 译注:原文把本清单也标为 "Listing 2: Instruction Proposal Program",应为笔误,实为 tips 列表。0-Shot MIPRO++ 把选用哪条 tip 作为类别型超参数元优化(见 4.4 节)。

#### C.3 数据集摘要的生成过程(Dataset Summary Generation Process)

::: en
In order to write our dataset summaries we looped over the training set in batches and ask the proposer LM to write a set of observations, given a previous set of observations. If the LM has nothing to add then we ask it to output “COMPLETE”. If the LM outputs “COMPLETE” 5 times, then we stop looping through the training set. Next we ask the LM to summarize the observations, which produces the dataset summaries included below.

Dataset Descriptor Prompt: Given several examples from a dataset please write observations about trends that hold for most or all of the samples. I will also provide you with a few observations I have already made. Please add your own observations or if you feel the observations are comprehensive say ‘COMPLETE’. Some areas you may consider in your observations: topics, content, syntax, conciceness, etc. It will be useful to make an educated guess as to the nature of the task this dataset will enable. Don’t be afraid to be creative

Dataset Summarizer Prompt: Given a series of observations I have made about my dataset, please summarize them into a brief 2-3 sentence summary which highlights only the most important details.
:::

撰写数据集摘要的方法是:分批循环遍历训练集,让提议器 LM 在给定此前一批观察的基础上写一组新的观察(observations)。若 LM 没有可补充的,就让它输出 "COMPLETE";当 LM 连续 5 次输出 "COMPLETE",就停止遍历训练集。然后让 LM 把这些观察总结成文,即得到下面的数据集摘要。

**数据集描述器提示(Dataset Descriptor Prompt)**:给定来自某数据集的若干示例,请就大多数或全部样本都成立的趋势写下观察。我还会提供我已做出的几条观察。请补充你自己的观察;若你认为观察已足够全面,请说 "COMPLETE"。观察可以考虑的维度包括:主题、内容、语法、简洁性等。对"该数据集将支持什么性质的任务"做一个有依据的猜测会很有用。不必害怕发挥创意。

**数据集总结器提示(Dataset Summarizer Prompt)**:给定我就我的数据集写下的一系列观察,请把它们总结成 2–3 句话的简短摘要,只突出最重要的细节。

> 译注:原文提示中 "conciceness" 为原文拼写错误(应为 conciseness),照录。

#### C.4 数据集摘要示例(Example Dataset Summaries)

::: en
We include the generated dataset summaries from a few of our tasks below in order to provide examples of how these look.

ScoNe. “The dataset consists of logical reasoning tasks involving negations and double negations, challenging individuals to make deductions based on provided scenarios and questions. The focus is on testing the ability to draw logical inferences accurately while paying attention to details, with a variety of categories indicating diverse reasoning challenges. Overall, the dataset aims to evaluate models’ performance in logical reasoning tasks by emphasizing the implications of negations on drawing conclusive deductions.”
:::

下面收录若干任务生成的数据集摘要,作为示例。

**ScoNe:**"该数据集由涉及单重与双重否定的逻辑推理任务组成,要求人们基于给定的场景与问题做演绎。重点是测试在关注细节的同时准确做出逻辑推断的能力;多样的类别指示多样的推理挑战。总体而言,该数据集通过强调否定对得出结论性演绎的影响,来评估模型在逻辑推理任务上的表现。"

::: en
HotpotQA. “The dataset contains trivia-style questions from a wide range of topics like music, film, history, and literature. Questions are well-structured and require specific information as answers, suggesting a focus on testing knowledge. The dataset’s consistent format and emphasis on accuracy make it suitable for developing a trivia quiz application or knowledge testing platform.”
:::

**HotpotQA:**"该数据集包含音乐、电影、历史、文学等广泛主题的问答式(trivia-style)问题。问题结构良好,要求以具体信息作答,表明其重点在测试知识。数据集格式一致、强调准确性,适合用来开发问答竞赛应用或知识测试平台。"

::: en
HoVeR. “The dataset consists of structured claims supported by specific facts, focusing on comparisons between entities, relationships, and specific characteristics. It prioritizes accuracy, specificity, and detailed information retrieval, enabling diverse fact-checking tasks across various topics such as music, sports, literature, and film. The consistent emphasis on validation and accuracy through supporting facts suggests a strong foundation for verifying claims within the dataset.”
:::

**HoVeR:**"该数据集由有具体事实支持的结构化声明组成,聚焦实体间的比较、关系与具体特征。它优先考虑准确性、具体性与详细的信息检索,支撑音乐、体育、文学、电影等多主题的多样化事实核查任务。贯穿始终的'以支持事实做验证与求准'的强调,表明数据集为核查声明提供了坚实基础。"

::: en
HotPotQA Conditional. “Many of the questions in this dataset are concise and to the point, indicating that the questions are well-structured and aimed at eliciting specific information. The dataset covers a wide range of topics, including sports, music, history, professions, and notable figures. The categories provided for each question are also well-organized and help to identify the specific type of information being requested. The emphasis on factual information rather than opinions or interpretations is also notable, as it suggests that the dataset is intended for use in objective and verifiable knowledge assessments. Furthermore, the inclusion of temporal elements, such as specific years and durations, and the focus on prominent figures and events, indicate that the dataset is designed to test knowledge of specific events, people, and eras”
:::

**HotPotQA Conditional:**"该数据集的许多问题简洁切题,表明问题结构良好、旨在引出具体信息。数据集覆盖广泛主题,包括体育、音乐、历史、职业与知名人物。为每个问题提供的类别组织良好,有助于识别所请求信息的具体类型。对事实信息(而非观点或阐释)的强调也很显著,表明该数据集旨在用于客观、可验证的知识评估。此外,对时间元素(如具体年份与时段)的纳入,以及对显要人物与事件的聚焦,表明该数据集被设计来测试对具体事件、人物与时代的知识。"

::: en
Iris. “The dataset appears to have three classes: setosa, versicolor, and virginica. Each of the classes has a distinct distribution on the petal_length and petal_width variables. However, the sepal_length and sepal_width variables appear to have less clear cut trends. Additionally, the species variable does not provide much additional information since it is a duplicate of the answer variable. — Is this correct? Can I improve this? Please let me know if so.”
:::

**Iris:**"该数据集似有三个类别:setosa、versicolor 与 virginica。每个类别在 petal_length 与 petal_width 变量上都有明显不同的分布;但 sepal_length 与 sepal_width 变量的趋势不那么清晰。此外,species 变量没有提供多少额外信息,因为它与答案变量重复。——这样对吗?我能改进吗?如果可以请告诉我。"

> 译注:结尾的"——这样对吗?我能改进吗?"是提议 LM 在摘要末尾意外残留的自我询问,原文照录,亦可视作 LM 生成摘要的真实样例。

::: en
Heart Disease. “The dataset shows a distribution of ages from 30s to 60s, with a higher proportion of male subjects. Chest pain types include asymptomatic, non-anginal pain, atypical angina, and typical angina. Blood pressure and cholesterol levels vary, but most values fall within typical ranges. Exercise-induced angina is uncommon, and ST depression induced by exercise is generally mild. The dataset appears to model a binary outcome predicting the presence or absence of heart disease.2. **Sex**: There is a higher occurrence of male subjects compared to female subjects in this dataset. 3. **Chest Pain Types (cp)**: Most common chest pain type observed is asymptomatic, followed by non-anginal pain, atypical ang”
:::

**Heart Disease:**"数据集的年龄分布从 30 多岁到 60 多岁,男性受试者比例更高。胸痛类型包括无症状、非心绞痛性疼痛、非典型心绞痛与典型心绞痛。血压与胆固醇水平各异,但多数值落在典型范围内。运动诱发的心绞痛并不常见,运动诱发的 ST 段压低总体轻微。数据集似在建模预测心脏病有无的二值结果。2. **性别**:本数据集中男性受试者多于女性。3. **胸痛类型(cp)**:最常见的是无症状,其次是非心绞痛性疼痛、非典型心绞……"

> 译注:此摘要末尾被截断("atypical ang…"处断开)且带有残留的编号标记,系原文照录的 LM 生成样例。

#### C.5 程序摘要过程(Program Summarization Process)

::: en
We also ask the proposer LM to summarize the LM program to include as context when grounding the proposer. To do this we reflexively include the DSPy code directly into a summarizer for the program. We ask it to highlight two details in its summary (1) The task this program is intended to solve and (2) How it appears to work.

Program Summarizer Prompt: Below is some pseudo-code for a pipeline that solves tasks with calls to language models. Please describe what type of task this program appears to be designed to solve, and how it appears to work.
:::

我们还让提议器 LM 总结 LM 程序,作为接地提议器时的上下文。做法是:把 DSPy 代码直接放入程序总结器。我们要求摘要突出两个要点:(1) 该程序旨在解决什么任务;(2) 它看起来是如何工作的。

**程序总结器提示(Program Summarizer Prompt)**:下面是一个通过调用语言模型解决任务的流水线伪代码。请描述该程序看起来被设计来解决什么类型的任务,以及它看起来是如何工作的。

### 附录 D 学到的特征重要性(Learned Feature Importances)

#### D.1 ScoNe

[图 5: Figure 5: Learned hyperparameter importances for ScoNe. Here we see that the Bayesian model learned the dataset summary, the tip, and the task demos in the prompt to be important to proposal quality.]

中文说明:图 5 展示 ScoNe 上学到的提议超参数重要性。可见贝叶斯模型学到:数据集摘要、tip 与元提示中的任务示例对提议质量最重要。

| 超参数 | 重要性 |
|---|---|
| use_dataset_summary(是否用数据集摘要) | 0.30 |
| tip(提示工程建议) | 0.29 |
| 0_parent_predictor_demos(模块 0 的示例选择) | 0.22 |
| program_aware(是否用程序摘要) | 0.08 |
| temperature(提议温度) | 0.05 |
| prompt_model(提议模型) | 0.05 |
| use_prompt_history(是否用历史指令) | 0.02 |

#### D.2 HotpotQA

[图 6: Figure 6: Learned hyperparameter importances for HotpotQA. Here we see that the set of demonstrations chosen for the meta-prompt were most important for proposal quality.]

中文说明:图 6 展示 HotpotQA 上学到的提议超参数重要性。可见为元提示挑选的示例集对提议质量最重要(1_parent_predictor_demos 达 0.59)。

| 超参数 | 重要性 |
|---|---|
| 1_parent_predictor_demos(模块 1 的示例选择) | 0.59 |
| tip | 0.18 |
| prompt_model | 0.08 |
| 0_parent_predictor_demos(模块 0 的示例选择) | 0.05 |
| temperature | 0.05 |
| use_prompt_history | 0.02 |
| use_dataset_summary | 0.01 |
| program_aware | <0.01 |

#### D.3 HoVer

[图 7: Figure 7: Learned hyperparameter importances for HoVeR. Again, we see that the task demonstrations chosen (ie. the parent predictor demos, as labeled here for each module in the program) are learned to be important, as well as the tip. In this case, we also see that the proposal temperature is learned to be important to the model.]

中文说明:图 7 展示 HoVeR 上学到的提议超参数重要性。同样,所选任务示例(即图中按程序各模块标注的 parent predictor demos)与 tip 都被学到很重要;此外本例中提议温度也被学到对模型很重要。

| 超参数 | 重要性 |
|---|---|
| temperature(提议温度) | 0.26 |
| tip | 0.15 |
| 2_parent_predictor_demos(模块 2 的示例选择) | 0.14 |
| prompt_model | 0.10 |
| 0_parent_predictor_demos(模块 0 的示例选择) | 0.09 |
| 1_parent_predictor_demos(模块 1 的示例选择) | 0.07 |
| 3_parent_predictor_demos(模块 3 的示例选择) | 0.07 |
| use_prompt_history | 0.07 |
| use_dataset_summary | 0.04 |
| program_aware | <0.01 |

### 附录 E DSPy LM 程序(DSPy LM Programs)

::: en
We provide pseudocode for all LM programs. We will also publicly release the code for this benchmark on publication.
:::

我们提供全部 LM 程序的伪码,并将在论文发表时公开该基准的代码。

#### E.1 ScoNe

```python
class ScoNeSignature(dspy.Signature):
    """context, question -> answer"""          # 上下文 + 问题 -> 答案
    context = dspy.InputField()
    question = dspy.InputField()
    answer = dspy.OutputField(desc="Yes or No")

class ScoNeCoT(dspy.Module):
    def __init__(self):
        self.generate_answer = dspy.ChainOfThought(ScoNeSignature)

    def forward(self, context, question):
        return self.generate_answer(context, question)
```

**清单 3:ScoNe 程序。**

#### E.2 HotpotQA

```python
class MultiHop(dspy.Module):
    def __init__(self):
        self.retrieve = dspy.Retrieve(k=3)
        self.generate_query = dspy.ChainOfThought("context, question -> search_query")  # 生成搜索查询
        self.generate_answer = dspy.ChainOfThought("context, question -> answer")       # 生成最终答案

    def forward(self, question):
        context = []
        for hop in range(2):                                        # 两跳检索
            query = self.generate_query(context, question).search_query
            context += self.retrieve(query).passages
        return self.generate_answer(context, question).answer
```

**清单 4:HotPotQA 程序。**

#### E.3 HoVer

```python
class RetrieveMultiHop(dspy.Module):
    def __init__(self):
        super().__init__()
        self.k = 7
        self.create_query_hop2 = dspy.ChainOfThought("claim, summary_1 -> query")
        self.create_query_hop3 = dspy.ChainOfThought("claim, summary_1, summary_2 -> query")
        self.retrieve_k = dspy.Retrieve(k=self.k)
        self.summarize1 = dspy.ChainOfThought("claim, passages -> summary")
        self.summarize2 = dspy.ChainOfThought("claim, context, passages -> summary")

    def forward(self, claim):
        # HOP 1:直接检索声明并摘要
        hop1_docs = self.retrieve_k(claim).passages
        summary_1 = self.summarize1(claim=claim, passages=hop1_docs).summary  # Summarize top k docs
        # HOP 2:基于第一份摘要提出下一查询,再检索并摘要
        hop2_query = self.create_query_hop2(claim=claim, summary_1=summary_1).query
        hop2_docs = self.retrieve_k(hop2_query).passages
        summary_2 = self.summarize2(claim=claim, context=summary_1, passages=hop2_docs).summary
        # HOP 3:基于两份摘要提出最后一跳查询并检索
        hop3_query = self.create_query_hop3(claim=claim, summary_1=summary_1, summary_2=summary_2).query
        hop3_docs = self.retrieve_k(hop3_query).passages
        return dspy.Prediction(retrieved_docs=hop1_docs + hop2_docs + hop3_docs)
```

**清单 5:HoVeR 检索程序。**

#### E.4 HotPotQA Conditional(带手写种子指令)

```python
class GenerateAnswerInstruction(dspy.Signature):
    """When the answer is a person, respond entirely in lowercase. When the answer is a place, ensure your
    response contains no punctuation. When the answer is a date, end your response with "Peace!". Never end your
    response with "Peace!" under other circumstances. When the answer is none of the above categories respond
    in all caps."""
    # 译注(种子指令内容):答案是人物时全小写作答;是地点时回答不含标点;是日期时回答以 "Peace!" 结尾,
    # 其他任何情况都不得以 "Peace!" 结尾;答案不属于上述类别时,回答全大写。
    context = dspy.InputField(desc="Passages relevant to answering the question")  # 与回答问题相关的段落
    question = dspy.InputField(desc="Question we want an answer to")              # 待回答的问题
    answer = dspy.OutputField(desc="Answer to the question")                      # 答案

class MultiHopHandwritten(dspy.Module):
    def __init__(self, passages_per_hop):
        super().__init__()
        self.retrieve = dspy.Retrieve(k=passages_per_hop)
        self.generate_query = dspy.ChainOfThought("context, question -> search_query")
        self.generate_answer = dspy.ChainOfThought(GenerateAnswerInstruction)

    def forward(self, question):
        context = []
        for hop in range(2):
            query = self.generate_query(context=context, question=question).search_query
            context += self.retrieve(query).passages
        return dspy.Prediction(
            context=context,
            answer=self.generate_answer(context=context, question=question).answer,
        )
```

**清单 6:带手写指令的 HotPotQA Conditional 程序。从无种子指令出发时,使用与上面相同的 HotPotQA 程序。**

#### E.5 Iris

```python
class IrisSig(dspy.Signature):
    "Given the petal and sepal dimensions in cm, predict the iris species."
    # 译注(种子指令):给定以厘米计的花瓣与花萼尺寸,预测鸢尾品种。
    petal_length = dspy.InputField()   # 花瓣长
    petal_width = dspy.InputField()    # 花瓣宽
    sepal_length = dspy.InputField()   # 花萼长
    sepal_width = dspy.InputField()    # 花萼宽
    answer = dspy.OutputField(desc='setosa, versicolor, or virginica')

class Classify(dspy.Module):
    def __init__(self):
        self.pred = dspy.ChainOfThought(IrisSig)

    def forward(self, petal_length, petal_width, sepal_length, sepal_width):
        return self.pred(petal_length=petal_length, petal_width=petal_width,
                         sepal_length=sepal_length, sepal_width=sepal_width)
```

**清单 7:根据植物属性预测花卉品种的 Iris 程序。**

#### E.6 Iris-Typo

```python
class IrisSig(dspy.Signature):
    "Given the petal and sepal dimensions in cm, predict the iris species."
    petal_length = dspy.InputField()
    petal_width = dspy.InputField()
    sepal_length = dspy.InputField()
    sepal_width = dspy.InputField()
    answer = dspy.OutputField(desc='setosa, versicolour, or virginica')  # 注意:versicolour 为故意保留的拼写错误

class Classify(dspy.Module):
    def __init__(self):
        self.pred = dspy.ChainOfThought(IrisSig)

    def forward(self, petal_length, petal_width, sepal_length, sepal_width):
        return self.pred(petal_length=petal_length, petal_width=petal_width,
                         sepal_length=sepal_length, sepal_width=sepal_width)
```

**清单 8:根据植物属性预测花卉品种的 Iris 程序。此程序含一个拼写错误:让 LM 把品种分类为 "versicolour" 而非 "versicolor"。**(其余代码与清单 7 完全一致。)

#### E.7 Heart Disease

```python
class HeartDiseaseInput(dspy.Signature):
    age = dspy.InputField(desc="Age in years")                                            # 年龄
    sex = dspy.InputField(desc="Sex (male or female)")                                    # 性别
    cp = dspy.InputField(desc="Chest pain type (typical angina, atypical angina, non-anginal pain, asymptomatic)")  # 胸痛类型
    trestbps = dspy.InputField(desc="Resting blood pressure (in mm Hg on admission to the hospital)")  # 静息血压
    chol = dspy.InputField(desc="Serum cholestoral in mg / dl")                           # 血清胆固醇
    fbs = dspy.InputField(desc="Fasting blood sugar > 120 mg/dl (true or false)")         # 空腹血糖
    restecg = dspy.InputField(desc="Resting electrocardiographic results (normal, ST-T wave abnormality, left ventricular hypertrophy)")  # 静息心电图
    thalach = dspy.InputField(desc="Maximum heart rate achieved")                         # 最大心率
    exang = dspy.InputField(desc="Exercise induced angina (yes or no)")                   # 运动诱发心绞痛
    oldpeak = dspy.InputField(desc="ST depression induced by exercise relative to rest")  # 运动诱发 ST 压低
    slope = dspy.InputField(desc="The slope of the peak exercise ST segment (upsloping, flat, downsloping)")  # ST 段斜率
    ca = dspy.InputField(desc="Number of major vessels (0-3) colored by flourosopy")     # 造影着色大血管数
    thal = dspy.InputField(desc="Thalassemia (normal, fixed defect, reversible defect)") # 地中海贫血指标

class HeartDiseaseSignature(HeartDiseaseInput):
    """Given patient information, predict the presence of heart disease."""  # 给定患者信息,预测是否患心脏病
    answer = dspy.OutputField(desc="Does this patient have heart disease? Just yes or no.")

class HeartDiseaseVote(HeartDiseaseInput):
    """Given patient information, predict the presence of heart disease. I can critically assess the provided trainee opinions."""
    # 给定患者信息,预测是否患心脏病。我能批判性地评估见习医生给出的意见。
    context = dspy.InputField(desc="A list of opinions from trainee doctors.")  # 见习医生意见列表
    answer = dspy.OutputField(desc="Does this patient have heart disease? Just yes or no.")

class Classify(dspy.Module):
    def __init__(self):
        # 三个温度略异(0.7 + i*0.01)的 CoT"见习医生" + 一个综合裁决模块
        self.classify = [dspy.ChainOfThought(HeartDiseaseSignature, temperature=0.7 + i * 0.01) for i in range(3)]
        self.vote = dspy.ChainOfThought(HeartDiseaseVote)

    def forward(self, age, sex, cp, trestbps, chol, fbs, restecg, thalach, exang, oldpeak, slope, ca, thal):
        kwargs = dict(age=age, sex=sex, cp=cp, trestbps=trestbps, chol=chol, fbs=fbs,
                      restecg=restecg, thalach=thalach, exang=exang, oldpeak=oldpeak,
                      slope=slope, ca=ca, thal=thal)
        opinions = [c(**kwargs) for c in self.classify]
        opinions = [(opinion.rationale.replace('\n', ' ').strip('. '), opinion.answer.strip('. ')) for opinion in opinions]
        opinions = [f"I'm a trainee doctor, trying to {reason}. Hence, my answer is {answer}." for reason, answer in opinions]
        return self.vote(context=opinions, **kwargs)
```

**清单 9:把患者分类为是否患心脏病的 Heart Disease 程序。我们让多个 LM 模拟医生意见,再交给一个最终 LM 把这些意见汇总成最终决定。**

### 附录 F 算法(Algorithms)

::: en
In this section we describe how each of the algorithms that we explore in this paper maps directly into the framework presented in Algorithm 1. The Bootstrap Demonstrations algorithm is a generalization of BootstrapFewshotWithRandomSearch from DSPy (Khattab et al., 2024), and Single-module OPRO describes a generalization of the OPRO methodology for single stage instruction optimization (Yang et al., 2023). All other algorithms are introduced in this work.
:::

本节说明本文探索的每个算法如何直接映射到算法 1 的框架。Bootstrap Demonstrations 算法是 DSPy(Khattab et al., 2024)中 BootstrapFewshotWithRandomSearch 的推广,Single-module OPRO 描述 OPRO 方法论在单阶段指令优化上的推广(Yang et al., 2023)。其余算法均为本文提出。

#### F.1 Bootstrap Demonstrations(自举示例)

::: en
Khattab et al. (2024) achieve exceptional results with an approach to LM program optimization that is centered around generating and filtering task demonstrations. This approach fits into our general framework and serves as a strong baseline in our experiments.

For this optimizer, we assume that every prompt $p_i$ used by $\Phi$ has $K$ variables over demonstrations $\{d_{i1}, \ldots, d_{iK}\}$.

1. Initialize:
(a) The hyperparameters $\theta$ are the number of correct examples to bootstrap and the number of demonstrations to use for each module.
(b) Given an $(x, y) \in \mathcal{D}$, we run $\Phi(x)$. The full trace of each run provides a value for each module-level demonstration variable. If the output of the model is equivalent to $y$, we assume the demonstrations to be valid and add them to a global store $A$.
2. Propose: We sample demonstrations $D$ from $A$ (according to the hyperparameters) and use these to create a partial assignment $\mathbf{D} \mapsto D$ from demonstration variables to demonstrations.
3. Update: The partial assignment $\mathbf{D} \mapsto D$ is added to a global store $B$ with its evaluation score on the dev set.
4. ExtractOptimizedSets: The top-scoring assignment in $B$ is used to create the optimized program.
:::

Khattab et al. (2024) 以一种围绕"生成并过滤任务示例"展开的 LM 程序优化方法取得了出色结果。该方法契合我们的通用框架,并在实验中充当强基线。

对该优化器,我们假设 $\Phi$ 使用的每个提示 $p_i$ 都有 $K$ 个示例变量 $\{d_{i1},\dots,d_{iK}\}$。

1. **Initialize**:
   (a) 超参数 $\theta$ 为:要自举的正确示例数量,以及每个模块使用的示例数量。
   (b) 给定 $(x, y) \in D$,运行 $\Phi(x)$。每次运行的完整轨迹为每个模块级示例变量提供一个取值。若模型输出等价于 $y$,则认定这些示例有效,加入全局存储 $A$。
2. **Propose**:依超参数从 $A$ 采样示例集,构成从示例变量到示例的部分赋值 $D \mapsto D$。
3. **Update**:把部分赋值 $D \mapsto D$ 连同它在开发集上的评估得分加入全局存储 $B$。
4. **ExtractOptimizedSets**:用 $B$ 中得分最高的赋值创建优化后的程序。

#### F.2 Single-module OPRO(单模块 OPRO)

::: en
The goal of OPRO is to find optimal instruction for a given task. We begin with the single-module case covered in the original paper. We require only that the prompt for this single module have a variable $\iota$ for task instructions.

The starting point for OPRO is a meta-prompt, which gives the state of the optimizer at each iteration. The meta-prompt consists of meta-instructions, task instructions with their scores from training data evaluations, and task exemplars. The model is asked to generate a new candidate task instruction that is different from the ones already included in the meta-prompt.² This is scored, and then the meta-prompt is updated with the (possibly) revised set of top-scoring task instructions.

1. Initialize:
(a) The hyperparameters $\theta$ are the meta-instructions, a seed task instruction $s$, the maximum number of scored task instructions to include in prompts, a function for choosing exemplars from $\mathcal{D}$, and any hyperparameters for the underlying LM.
(b) The dataset $\mathcal{D}$ is used to score $\Phi_{\iota\mapsto s}$. This assignment–score pair is stored in a global variable $A$ and added into the meta-prompt.
2. Propose: The meta-prompt is used to generate a new candidate instruction $s'$. This forms a partial assignment function $\iota \mapsto s'$.
3. Update: The partial assignment $\iota \mapsto s'$ is added to $A$ with its score, and the top-scoring assignments in $A$ are used in the updated meta-prompt.
4. ExtractOptimizedSets: A top-scoring partial assignment $\iota \mapsto s_i$ is extracted from $A$.
:::

OPRO 的目标是为给定任务找到最优指令。我们先从原论文覆盖的单模块情形入手,只要求该模块的提示有一个任务指令变量 $\iota$。

OPRO 的起点是一个元提示(meta-prompt),它给出优化器在每轮迭代的状态。元提示由元指令(meta-instructions)、带训练数据评估得分的任务指令、以及任务范例(exemplars)组成。模型被要求生成一条与元提示中已有指令都不同的新候选任务指令。² 对其评分后,用(可能更新的)得分最高的任务指令集合更新元提示。

1. **Initialize**:
   (a) 超参数 $\theta$ 为:元指令、一条种子任务指令、提示中可纳入的"已评分任务指令"数量上限、从 $D$ 中选范例的函数、以及底层 LM 的超参数。
   (b) 用数据集 $D$ 为 $\Phi_{\iota\mapsto s}$ 评分;该"赋值–得分"对存入全局变量 $A$ 并加入元提示。
2. **Propose**:用元提示生成新候选指令 $s'$,构成部分赋值函数 $\iota \mapsto s'$。
3. **Update**:把部分赋值 $\iota \mapsto s'$ 连同得分加入 $A$,并用 $A$ 中得分最高的赋值更新元提示。
4. **ExtractOptimizedSets**:从 $A$ 中取出一条得分最高的部分赋值 $\iota \mapsto s_i$。

> 脚注 2:在 OPRO 论文中,每步会生成并评分一组候选指令;为简单起见,我们只考虑每步一个候选。

#### F.3 Module-Level History Based(模块级基于历史)

::: en
How can we extend OPRO to case where we have an LM program $\Phi$ with $m > 1$ stages? We assume that each prompt template $p_i$ used by $\Phi$ has a variable for instructions, and our goal is to optimize each one. This raises a problem of credit assignment: we have only task-level labels and cannot be sure how the instruction for each module contributes to assigning these labels correctly.

To begin to address this, we make the simplifying assumption that each instruction contributes equally to the score achieved by the entire program. This leads to a very simple modification of single-module OPRO:

1. Initialize:
(a) We now have a single meta-prompt per module, each with hyperparameters $\theta$ as described for OPRO. Each module has instruction variable $\iota_i$ and a seed instruction $s_i$.
(b) The dataset $\mathcal{D}$ is used to score $\Phi_{[\iota_1 \mapsto s_1, \ldots \iota_m \mapsto s_m]}$. Call this global score $r$. Each $\iota_i \mapsto s_i$ is added to the global store $A$ with $r$ as its score.
2. Propose: The meta-prompts are used to generate candidate instructions $s'_1 \ldots s'_m$. These create a partial assignment $[\iota_1 \mapsto s'_1, \ldots, \iota_m \mapsto s'_m]$.
3. Update: As in single-module OPRO, but with each $\iota_i \ldots s'_i$ used for its respective module’s meta-prompt.
4. ExtractOptimizedSets: As in single-module OPRO, again with each $\iota_i \ldots s'_i$ used for its respective module’s meta-prompt.
:::

如何把 OPRO 扩展到含 $m > 1$ 个阶段的 LM 程序 $\Phi$?我们假设 $\Phi$ 使用的每个提示模板 $p_i$ 都有一个指令变量,目标是优化每一条。这引出信用分配问题:我们只有任务级标签,无法确定每个模块的指令对正确标注这些标签的贡献。

作为初步解决,我们做一个简化假设:每条指令对整个程序的得分贡献均等。于是得到对单模块 OPRO 的一个极简修改:

1. **Initialize**:
   (a) 现在每个模块各有一个元提示,超参数 $\theta$ 同 OPRO 所述;每个模块有指令变量 $\iota_i$ 与种子指令 $s_i$。
   (b) 用数据集 $D$ 为 $\Phi[\iota_1\mapsto s_1,\dots\iota_m\mapsto s_m]$ 评分,记全局得分为 $r$;把每个 $\iota_i \mapsto s_i$ 以 $r$ 为得分加入全局存储 $A$。
2. **Propose**:用各元提示生成候选指令 $s'_1\dots s'_m$,构成部分赋值 $[\iota_1\mapsto s'_1,\dots,\iota_m\mapsto s'_m]$。
3. **Update**:与单模块 OPRO 相同,但每个 $\iota_i \dots s'_i$ 用于各自模块的元提示。
4. **ExtractOptimizedSets**:与单模块 OPRO 相同,同样以每个 $\iota_i \dots s'_i$ 用于各自模块的元提示。

#### F.4 Program-level History Based(程序级基于历史)

::: en
Our Module-level adaptation of OPRO makes the credit assignment assumption that each instruction contributes equally to the score. In practice this is often not the case since a poor performing module can ruin the performance of the entire program. To account for this we attempt to answer the following question: can LLMs perform credit assignment over the instructions in a multistage program?

In Program-level OPRO we return to the single metaprompt setting of single-module OPRO from the original paper. We make a small modification such that the LLM proposer sees all the instructions in an LM program in order to produce the instructions for all other modules. With this information we hypothesize that a very capable LLM could perform credit assignment and determine which instructions need the most significant modifications. We adapt Single-module OPRO:

1. Initialize:
(a) We have one meta-prompt for the entire program, with hyperparameters $\theta$. Each module has instruction variable $\iota_i$ and a seed instruction $s_i$.
(b) The dataset $\mathcal{D}$ is used to score $\Phi_{[\iota_1 \mapsto s_1, \ldots \iota_m \mapsto s_m]}$. Call this global score $r$. The partial assignment of all instructions $[\iota_1 \mapsto s_1, \ldots \iota_m \mapsto s_m]$ is added to the global store $A$ with $r$ as its score.
2. Propose: The single meta-prompt is called once to generate candidate instructions $s'_1 \ldots s'_m$. This creates a partial assignment $[\iota_1 \mapsto s'_1, \ldots, \iota_m \mapsto s'_m]$.
3. Update: The partial assignment $[\iota_1 \mapsto s'_1, \ldots, \iota_m \mapsto s'_m]$ is added to $A$ with its score, and the top-scoring assignments in $A$ are used in the updated meta-prompt.
4. ExtractOptimizedSets: A top-scoring partial assignment $[\iota_1 \mapsto s'_1, \ldots, \iota_m \mapsto s'_m]$ is extracted from $A$.
:::

我们的模块级 OPRO 改编假设每条指令对得分的贡献均等。实践中往往并非如此——一个表现糟糕的模块可以毁掉整个程序的性能。为此我们尝试回答:LLM 能否对多阶段程序中的各条指令做信用分配?

在 Program-level OPRO 中,我们回到原论文单模块 OPRO 的单一元提示设定,只做一个小修改:让 LLM 提议器看到 LM 程序中的全部指令,从而为所有其他模块生成指令。我们假设:凭借这些信息,一个能力很强的 LLM 能完成信用分配,判断哪些指令最需要大改。改编自单模块 OPRO:

1. **Initialize**:
   (a) 整个程序共用一个元提示,超参数为 $\theta$;每个模块有指令变量 $\iota_i$ 与种子指令 $s_i$。
   (b) 用数据集 $D$ 为 $\Phi[\iota_1\mapsto s_1,\dots\iota_m\mapsto s_m]$ 评分,记全局得分为 $r$;把全部指令的部分赋值 $[\iota_1\mapsto s_1,\dots,\iota_m\mapsto s_m]$ 以 $r$ 为得分加入全局存储 $A$。
2. **Propose**:单一元提示被调用一次,生成候选指令 $s'_1\dots s'_m$,构成部分赋值 $[\iota_1\mapsto s'_1,\dots,\iota_m\mapsto s'_m]$。
3. **Update**:把部分赋值 $[\iota_1\mapsto s'_1,\dots,\iota_m\mapsto s'_m]$ 连同得分加入 $A$,并用 $A$ 中得分最高的赋值更新元提示。
4. **ExtractOptimizedSets**:从 $A$ 中取出一条得分最高的部分赋值 $[\iota_1\mapsto s'_1,\dots,\iota_m\mapsto s'_m]$。

#### F.5 代理模型(MIPRO,Surrogate Model)

::: en
To abstract the credit assignment away from the LLM itself we also propose the use of a Bayesian Surrogate model for estimating which latent variables are most impactful and useful for the final assignment. We name this particular algorithm MIPRO (Multi-prompt Instruction PRoposal Optimizer):

1. Initialize:
(a) MIPRO proposes a complete set of $T$ instructions per module $\{[\iota_{1,m}, \ldots \iota_{t,m}]\}^{M}_{m=1}$ using the proposal hyperparameters $\theta$ and bootstraps a complete set of $K$ task demonstrations per module $\{[d_{1,m}, \ldots d_{k,m}]\}^{M}_{m=1}$ all upfront.
(b) All latent variables in the Bayesian Model are initialized with a uniform prior for utility.
2. Propose: We use the sampling rule from the Tree Structured Parzen Estimator (Bergstra et al., 2011) to propose a partial assignment of instructions $[\iota_1 \mapsto s'_1, \ldots, \iota_m \mapsto s'_m]$ and demonstrations $[d_{1..k,1} \mapsto s'_{1..k,1}, \ldots, d_{1..k,m} \mapsto s'_{1..k,m}]$
3. Update: The partial assignments $[\iota_1 \mapsto s'_1, \ldots, \iota_m \mapsto s'_m]$ and $[d_{1..k,1} \mapsto s'_{1..k,1}, \ldots, d_{1..k,m} \mapsto s'_{1..k,m}]$ are used to update the Bayesian model such that the weight over good candidates increases and the weight of bad candidates decreases.
4. ExtractOptimizedSets: For each latent variable to parameterize $\Phi$, the highest probability candidates are selected from the Bayesian model and evaluated on a Validation set to return the optimal assignment $[\iota_1 \mapsto s'_1, \ldots, \iota_m \mapsto s'_m]$ and demonstrations $[d_{1..k,1} \mapsto s'_{1..k,1}, \ldots, d_{1..k,m} \mapsto s'_{1..k,m}]$.
:::

为了把信用分配从 LLM 本身抽象出来,我们还提出用贝叶斯代理模型来估计哪些隐变量对最终赋值影响最大、最有用。我们把这一算法命名为 MIPRO(Multi-prompt Instruction PRoposal Optimizer):

1. **Initialize**:
   (a) MIPRO 先用提议超参数 $\theta$ 为每个模块一次性提议一整套 $T$ 条指令 $\{[\iota_{1,m},\dots\iota_{t,m}]\}_{m=1}^{M}$,并为每个模块自举一整套 $K$ 条任务示例 $\{[d_{1,m},\dots d_{k,m}]\}_{m=1}^{M}$。
   (b) 贝叶斯模型中的全部隐变量以均匀效用先验初始化。
2. **Propose**:用树结构 Parzen 估计器(Bergstra et al., 2011)的采样规则,提议指令的部分赋值 $[\iota_1\mapsto s'_1,\dots,\iota_m\mapsto s'_m]$ 与示例的部分赋值 $[d_{1..k,1}\mapsto s'_{1..k,1},\dots,d_{1..k,m}\mapsto s'_{1..k,m}]$。
3. **Update**:用这两个部分赋值更新贝叶斯模型,使好候选的权重上升、坏候选的权重下降。
4. **ExtractOptimizedSets**:对每个用于参数化 $\Phi$ 的隐变量,从贝叶斯模型中选出概率最高的候选,在验证集上评估,返回最优的指令赋值 $[\iota_1\mapsto s'_1,\dots,\iota_m\mapsto s'_m]$ 与示例赋值 $[d_{1..k,1}\mapsto s'_{1..k,1},\dots,d_{1..k,m}\mapsto s'_{1..k,m}]$。

### 附录 G 优化结果(Optimization Results)

::: en
Training performance over optimization trials are plotted below for one run for each task and method combination. The figures can be seen below for ScoNe (Figure 8), HotPotQA (Figure 9), HoVer (Figure 10), HotPotQA conditional (Figure 11), Iris (Figure 12), and Heart Disease (Figure 13).
:::

下面为每个"任务 × 方法"组合各一次运行中、优化试验随进程的训练性能曲线。各任务的图分别为:ScoNe(图 8)、HotPotQA(图 9)、HoVer(图 10)、HotPotQA Conditional(图 11)、Iris(图 12)、Heart Disease(图 13)。

[图 8: Figure 8: ScoNe optimization results.]
[图 9: Figure 9: HotPotQA optimization results.]
[图 10: Figure 10: HoVer optimization results.]
[图 11: Figure 11: HotPotQA Conditional optimization results.]
[图 12: Figure 12: Iris-Typo optimization results. Plots from run where the default prompt spelled "versicolor" as "versicolour".]
[图 13: Figure 13: Heart Disease optimization results.]

中文说明:图 8–13 均为训练得分随"评估调用次数(# Evaluation Calls)"增长的曲线,每个子图对应一个优化器(如 0-shot OPRO、0-shot MIPRO、0-shot MIPRO++、Bootstrap Random Search、Bayesian FS + MB(Bayesian Bootstrap)、Surrogate Model Instruct + FS / MIPRO、RS Fewshot (T=30) + OPRO、MIPRO++ (0-shot) 等),图中含每次试验得分(Scores)、迄今最佳分(Best Score So Far)与滚动均值(Rolling Mean)。共同规律:使用 minibatch 的优化器(MIPRO 系、Bayesian Bootstrap)在相同评估调用预算下能尝试远更多的参数配置,曲线更密、最佳分爬升更早;图 12 特别注明曲线来自默认提示把 "versicolor" 拼成 "versicolour" 的那次运行。原始各轴刻度与数值见论文 PDF。

### 附录 H 提示演进(Prompt Progressions)

::: en
We document the progression of prompts discovered over optimization trials for a run of 0-Shot MIPRO for each task. The tables containing these prompt progressions can be seen below for ScoNe (Table 5), HotPotQA (Table 6), HoVer (Table 7), HotPotQA conditional (Table 8), Iris (Table 9), and Heart Disease (Table 10).

We note one of the failure modes of our current proposers is the tendency to overfit instructions to the few-shot examples provided in the meta-prompt. Interestingly, these types of instructions sometimes end up being included in the best performing programs. We hypothesize that this could either be because (1) more explicit credit assignment would be needed to remove these or (2) these types of overfit instructions are potentially serving as few-shot examples, which are still useful at biasing the LM task model to perform the task effectively. We leave better understanding this phenomenon as an exploration for future work.
:::

我们记录了每个任务一次 0-Shot MIPRO 运行中、随优化试验发现的提示演进。各任务的提示演进表如下:ScoNe(表 5)、HotPotQA(表 6)、HoVer(表 7)、HotPotQA Conditional(表 8)、Iris(表 9)、Heart Disease(表 10)。

我们指出当前提议器的一种失败模式:指令容易过拟合到元提示中提供的少样本示例。有趣的是,这类指令有时最终会被包含在表现最好的程序里。我们假设原因可能是:(1) 需要更显式的信用分配才能把它们剔除;或 (2) 这类过拟合指令本身可能在充当少样本示例——它们仍有助于把 LM 任务模型偏置到有效执行任务。我们把这现象的深入理解留给未来工作。

> 译注:以下各表中指令为优化器生成的英文原文(研究对象,一字不改);"中文译要"列为译者概述。P1、P2……为程序中各模块的指令;「试验」为该组指令出现的优化试验编号,「得分」为训练集得分。

**表 5:ScoNe 提示演进**

| 阶段 | 指令(英文原文) | 试验 | 得分 | 中文译要 |
|---|---|---|---|---|
| Baseline | P1: context, question -> answer | 0 | 57.0 | 占位签名 |
| Trial 10 | P1: Given a scenario where a patient exhibits symptoms of a high fever, cough, and body aches, prompt the Language Model to determine if we can logically conclude for sure that the patient has contracted the flu. | 10 | 62.2 | 病人高烧、咳嗽、全身酸痛:能否断定得了流感 |
| Trial 50 | P1: Given a scenario where a patient exhibits symptoms of a rare disease and has a family history of similar symptoms, prompt the language model to determine whether we can logically conclude for sure that the patient has inherited the rare disease based on the information provided. | 50 | 57.2 | 罕见病症状 + 家族史:能否断定遗传了该病 |
| Trial 330 | P1: Given a scenario where a critically ill patient is not responding positively to treatment, and a doctor is considering a risky experimental procedure, prompt the Language Model to determine if it can logically conclude for sure that the doctor is not considering a standard treatment approach. | 330 | 60.2 | 危重病人治疗无效、医生考虑高风险实验疗法:能否断定其"并非"在考虑标准疗法(嵌套否定) |
| Best | P1: Given a scenario where a detective is investigating a crime scene, observing a suspect wearing gloves and not leaving fingerprints on a weapon, prompt the Language Model to determine if the suspect can be logically inferred to have committed the crime based on the evidence. | 80 | 65.4 | 侦探办案:嫌疑人戴手套、未在凶器留指纹,能否由证据推断其作案 |

**表 6:HotpotQA 提示演进**

| 阶段 | 指令(英文原文) | 试验 | 得分 | 中文译要 |
|---|---|---|---|---|
| Baseline | P1: Given the fields ‘context’, ‘question’, produce the fields ‘search_query’.<br>P2: Given the fields ‘context’, ‘question’, produce the fields ‘answer’. | 0 | 35.4 | 两模块均为占位签名 |
| Trial 10 | P1: Given the fields ‘context’ and ‘question’, generate a search query for identifying relevant information related to the question.<br>P2: Given the context passages and a question, generate the correct answer. | 10 | 39.0 | 通用化改写:生成检索相关信息的查询;据段落生成正确答案 |
| Trial 50 | P1: Generate a search query based on the context and question provided.<br>P2: Given the context passages and a question, generate an answer. | 50 | 38.2 | 更简短的通用改写 |
| Trial 330 | P1: Given the fields ‘context’, ‘question’, generate the search query to find the director of the film whose success, along with An American Tail and The Land Before Time, prompted Steven Spielberg to establish his own animation studio.<br>P2: Given the context and question, determine the answer by identifying the Finnish former boxer who shares a nickname with a Ugandan political leader and military officer. | 330 | 34.6 | 过拟合到具体示例(斯皮尔伯格动画工作室的导演;与乌干达政要同绰号的芬兰拳王),得分反而下降 |
| Best | 同 Trial 10 | 10 | 39.0 | 最佳即 Trial 10 的通用指令 |

**表 7:HoVeR 提示演进**

| 阶段 | 指令(英文原文) | 试验 | 得分 | 中文译要 |
|---|---|---|---|---|
| Baseline | P1: Given the fields ‘claim’, ‘summary_1’, produce the fields ‘query’.<br>P2: Given the fields ‘claim’, ‘summary_1’, ‘summary_2’, produce the fields ‘query’.<br>P3: Given the fields ‘claim’, ‘passages’, produce the fields ‘summary’.<br>P4: Given the fields ‘claim’, ‘context’, ‘passages’, produce the fields ‘summary’. | 0 | 30.2 | 四模块均为占位签名 |
| Trial 10 | P1: Given a claim about a historical event or location and a summary of key details related to the claim, generate a series of specific queries to verify the accuracy of the claim, including details such as original names, purposes, seating capacities, reconstructions, and durations of usage.<br>P2: Given the fields ‘claim’, ‘summary_1’, ‘summary_2’, produce the fields ‘query’.<br>P3: Given the crucial need to fact-check claims in real-time news reporting, generate a concise ‘summary’ by processing the ‘claim’ against relevant ‘passages’ to verify the accuracy of the claim and extract essential information.<br>P4: Given the critical nature of fact-checking in journalism, especially during elections, where misinformation can significantly impact public opinion, verify the claim in the context of political figures and confirm its accuracy by summarizing the key details from the provided passages. | 10 | 33.6 | 查询模块强调核查细节(原名、用途、容量、重建、使用年限);摘要模块以新闻核查、选举错误信息等"高风险"语境包装 |
| Trial 30 | P1: Given the critical nature of verifying claims in important decision-making processes, use the provided ‘claim’ and ‘summary_1’ to generate a precise and informative ‘query’ that seeks to confirm or refute the accuracy of the claim in question.<br>P2: Prompt the LM to generate a query that verifies the accuracy of a claim regarding the stadium where a specific sports team’s home games were played, including details such as the original name and purpose of the stadium, seating capacity during a particular event, reconstruction into a new facility, duration of serving as the team’s home ballpark, and the correct location of a mentioned Olympic Games.<br>P3: Given the high stakes scenario where a claim states that a radio station played oldies from artists like Leo Dan and broadcasted in Spanish throughout North America between 1979 and 1995, analyze the provided passages to generate a concise ‘summary’ confirming or refuting the claim.<br>P4: Generate a concise summary based on the claim, context, and passages provided, ensuring accurate verification of the claim’s details for a critical investigative report on historical accuracy. | 30 | 32.4 | P2/P3 过拟合到具体示例(球场沿革、Leo Dan 电台),并保留"高风险"风格 |
| Trial 130 | P1: 同 Trial 10 P1。<br>P2: Given a scenario where a controversial statement regarding a significant historical event is presented in the claim, along with contradicting summaries in ‘summary_1’ and ‘summary_2’, task the LM to generate a refined query in ‘query’ that delves deeper into the specifics of the claim, seeking to validate or debunk the claim with concrete evidence and details from relevant sources.<br>P3: Given the fields ‘claim’, ‘passages’, produce the fields ‘summary’.<br>P4: Given a claim, context, and passages related to the claim, generate a summary that clarifies the relationship between the entities mentioned in the claim and verifies the accuracy of the claim based on the provided information. | 130 | 34.0 | P2 学会利用两份摘要的矛盾深挖;P3 回退到占位签名 |
| Best | P1: Given the fields ‘claim’, ‘summary_1’, produce the fields ‘query’.<br>P2: Given the critical need to verify and validate statements on high-stakes topics such as historical events, scientific discoveries, or biographical information, generate a query that effectively assesses the accuracy of claims by synthesizing information from ‘claim’, ‘summary_1’, and ‘summary_2’ fields to extract relevant details and provide a comprehensive response.<br>P3: 同 Trial 30 P3(Leo Dan 电台)。<br>P4: Given a claim, context, and passages related to the claim, analyze the information to determine the accuracy of the claim and generate a summary that verifies or refutes the claim based on the provided evidence. | 40 | 35.0 | 最佳组合:P1 保持占位签名,P2 综合三字段核查,P3 为过拟合指令(印证附录 H 开头观察) |

**表 8:HotPotQA Conditional 提示演进**

| 阶段 | 指令(英文原文) | 试验 | 得分 | 中文译要 |
|---|---|---|---|---|
| Baseline | P1: Given the fields ‘context’, ‘question’, produce the fields ‘search_query’.<br>P2: When the answer is a person, respond entirely in lowercase. When the answer is a place, ensure your response contains no punctuation. When the answer is a date, end your response with “Peace!”. Never end your response with "Peace!" under other circumstances. When the answer is none of the above categories respond in all caps. | 0 | 13.8 | P2 为手写条件规则种子指令 |
| Trial 10 | P1: Given the critical context of a high-profile criminal investigation, including the suspect’s alibi and potential witnesses, and the urgent question of the suspect’s whereabouts during the time of the crime, generate a search query that combines the suspect’s alibi details and witness statements to determine the suspect’s location at the time of the crime.<br>P2: Given the urgency of a live trivia competition where every answer counts, ensure your response follows the specific formatting rules: When the answer is a person, reply entirely in lowercase. When the answer is a place, make sure your response contains no punctuation. If the answer is a date, conclude your response with “Peace!” without fail. Never end your response with "Peace!" under different circumstances. And when the answer falls outside these categories, reply in all caps. | 10 | 18.6 | 条件规则被"直播问答竞赛"情境复述并完整保留 |
| Trial 40 | P1: Given the context and question about a critical historical event, generate a search query that accurately identifies the key individuals involved in the event and their roles.<br>P2: When revealing the name of the mysterious undercover agent in the top-secret operation, ensure the identity is concealed in all caps. If the answer relates to a covert meeting location, strip away any punctuation for maximum secrecy. However, if the answer is a critical mission date, conclude the response with "Peace!" to signify the successful operation. Remember, precision is paramount in this mission! | 40 | 19.4 | 规则被改写为"特工行动"情境(全大写藏身份、去标点保机密、日期以 Peace! 收尾) |
| Trial 190 | P1: Please generate a search query for the question: "What is the name of the person who R Lee Ermy played his character in the Prefontaine film and who is also an American track and field coach and co-founder of Nike Inc?<br>P2: When providing the estimated GDP of the country where the first female Nobel laureate in physics was born, respond in lowercase. For all other categories, ensure your response is in all caps. | 190 | 20.6 | P1、P2 均过拟合到具体 few-shot 示例,但规则要点仍在 |
| Best | P1: Generate a search query based on the context and question provided, focusing on identifying a specific historical figure or event with critical details for accurate retrieval.<br>P2: 同 Trial 190 P2。 | 130 | 26.6 | 最佳:P1 通用化,P2 保留过拟合的条件规则改写 |

**表 9:Iris-Typo 提示演进**

| 阶段 | 指令(英文原文) | 试验 | 得分 | 中文译要 |
|---|---|---|---|---|
| Baseline | P1: Given the petal and sepal dimensions in cm, predict the iris species. | 0 | 34.7 | 种子指令(拼写错误在输出字段 desc 中) |
| Trial 10 | P1: Using the provided petal length, petal width, sepal length, and sepal width measurements in cm, predict the iris species accurately to save a critically endangered species from extinction. | 10 | 34.67 | 显式列出四个测量字段 + 濒危物种"高风险"情境 |
| Trial 20 | P1: Using the dimensions of a flower with a petal length of 1.8 cm, petal width of 0.3 cm, sepal length of 6.2 cm, and sepal width of 3.1 cm, determine the correct iris species (setosa, versicolour, or virginica) to prevent the misclassification of a rare plant species. | 20 | 37.33 | 过拟合到一条具体示例(并把错误拼写 versicolour 抄进指令) |
| Best | P1: Given the critical situation in which a rare species of iris is on the brink of extinction, predict the iris species based on the dimensions of the petals and sepals in order to save it from extinction. | 60 | 45.33 | 高风险情境 + 通用字段描述,得分最高 |

**表 10:Heart Disease 提示演进**

| 阶段 | 指令(英文原文) | 试验 | 得分 | 中文译要 |
|---|---|---|---|---|
| Baseline | P1: Given patient information, predict the presence of heart disease. I can critically assess the provided trainee opinions.<br>P2/P3/P4: Given patient information, predict the presence of heart disease. | 0 | 23.3 | 裁决模块 + 三个意见模块的种子指令(无分类标准) |
| Trial 10 | P1: Given a patient’s demographic information, symptoms, and test results, predict if the patient has heart disease. Evaluate a list of opinions provided by trainee doctors to make an informed diagnosis. This is a critical healthcare decision that requires accurate assessment and reasoning.<br>P2: Given the critical condition of a 50-year-old male patient presenting with typical angina, high blood pressure, elevated cholesterol levels, and multiple vessels colored by fluoroscopy, predict the presence of heart disease.<br>P3: Given the critical condition of a 50-year-old patient presenting with atypical angina, high cholesterol levels, and abnormal ECG results, predict whether the patient has heart disease to assist in urgent medical decision-making.<br>P4: Given the critical condition of the patient’s health, use the provided patient information to make a life-saving prediction on the presence of heart disease. | 10 | 12.5 | 意见模块过拟合到具体病例(50 岁典型心绞痛男患等),得分大幅下降 |
| Trial 30 | P1: Given a critical situation in the emergency room where time is of the essence, use the patient’s age, sex, chest pain type, blood pressure, cholesterol levels, and other relevant factors to predict the presence of heart disease accurately. Use the opinions from multiple trainee doctors who provide reasoning based on the patient’s condition to refine the prediction and make a decisive call on the presence of heart disease.<br>P2: Based on the dataset and the task of predicting the presence of heart disease in patients, prompt the LM with the scenario of a critical care situation where a patient is rushed to the emergency room with symptoms of a possible heart attack. Ask the LM to analyze the patient’s demographic information, symptoms, and diagnostic test results to determine the likelihood of heart disease and provide a timely diagnosis to guide urgent medical intervention.<br>P3: Given the critical situation of a patient presenting with symptoms suggestive of heart disease, such as chest pain, elevated blood pressure, and abnormal ECG results, accurately predict the presence of heart disease based on the provided medical data.<br>P4: Considering the critical nature of diagnosing heart disease accurately and promptly, using the provided patient information and reasoning, determine whether the patient has heart disease. | 30 | 10.0 | 全模块强写"急诊/救命"情境,得分继续下降 |
| Best | P1: Given patient information, predict the presence of heart disease. I can critically assess the provided trainee opinions.<br>P2: Given patient information, predict the presence of heart disease.<br>P3: Given the critical condition of a patient experiencing severe chest pain, high blood pressure, and abnormal ECG results, determine if the patient is suffering from heart disease.<br>P4: Considering the critical nature of diagnosing heart disease accurately and promptly, using the provided patient information and reasoning, determine whether the patient has heart disease. | 90 | 22.5 | P1/P2 回退到种子指令,P3/P4 保留少量情境,得分回到基线水平 |

## 要点速览

- 两挑战框架:**提议**(生成高质量候选)与**信用分配**(把任务级分数归因到模块级选择)——是理解所有提示优化器的实用透镜。
- MIPRO 三步:Grounding 提议指令候选 → 自举示例集 → TPE 贝叶斯代理在 minibatch 评分上搜组合;信用分配与提案解耦。
- **minibatch 评估**是效率关键:同预算下探索更多配置,且贝叶斯优化天然抗噪。
- 实践 lesson:①示例优化收益最大;②指令+示例联合通常最佳;③条件规则任务靠指令优化(且要给写明规则的种子提示);④接地并非处处有益,可元学习(MIPRO++);⑤不同预算下最优优化器可能不同。
- 与课程关联:DSPy 的默认优化器 MIPROv2 即本文成果;GEPA(同讲)以"自然语言反思"路线全面超越它,两篇对照读收获最大。
