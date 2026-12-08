---
title: "Cognitive Architectures for Language Agents"
title_zh: "CoALA:语言智能体的认知架构"
authors: Theodore R. Sumers, Shunyu Yao, Karthik Narasimhan, Thomas L. Griffiths
venue: "TMLR 2024 · Princeton University"
kind: paper
tags: CoALA,语言智能体,认知架构,Agent 记忆,产生式系统,决策与规划
summary: 提出语言智能体的认知架构(CoALA):把智能体组织为工作、情景、语义、程序性四类记忆,内部(检索、推理、学习)与外部(接地)动作空间,以及「规划-执行」决策循环;统一梳理 SayCan、ReAct、Voyager 等系统并给出方向。
---

## 导读

2023 年前后,LLM 智能体井喷:SayCan、ReAct、Voyager……但各家用「工具使用」「接地」等自定义术语描述内部过程,难以比较异同、也难看清领域走向。这篇 TMLR 2024 论文借认知科学的积累,为语言智能体画出统一的「设计图纸」:CoALA(语言智能体的认知架构)。

CoALA 出自一组历史类比:产生式系统这种「前提条件→动作」的规则系统,后经 Newell 与 Simon 发展为 Soar 等认知架构——给产生式配上记忆、接地与决策循环;LLM 本质上是概率化的产生式系统(每次调用采样一个补全),提示工程就是它的控制流。沿此类比,CoALA 用三个维度刻画语言智能体:①记忆——工作记忆之外,长期记忆分情景、语义、程序性三种;②动作空间——外部接地动作,加内部检索(读长期)、推理(读写工作记忆)、学习(写长期);③决策——「规划(提议-评估-选择)+执行」循环,如同程序的 main 函数。

案例立现其威力:SayCan 只有程序性记忆与 551 个固定技能,靠 LLM 配值函数单步规划;ReAct 只剩推理与接地,最简;Voyager 与 Generative Agents 四类动作齐备(代码技能入程序性记忆;「反思」把情景记忆提炼成语义知识);Tree of Thoughts 用树搜索做显式的提议-评估-选择。第 6、7 节进而给出模块化、读写长期记忆、更深思决策等方向与开放问题。

放在「Agent 记忆」一讲,它是同讲材料的理论骨架:MemGPT「上下文视为主存」的分层管理,对应工作记忆/长期记忆之分;Generative Agents 的记忆流、检索三打分与反思,则是情景记忆、检索动作与学习动作的完整实例。各家设计从此可以互相对照。

## 全文对照翻译

> **译注**:覆盖 TMLR 正式版 PDF(共 32 页)第 1–19 页:摘要之外的正文第 1–8 节全部、作者脚注与 Soar 脚注(∗†)、图 1–4 图注、表 1–2 表注及致谢;第 19–32 页参考文献未收录,图 2–4 内部模块标签、表 1–2 表体为图内文字/表格,不收录,数字与结构请对照原 PDF。版式噪声已逐条对照 PDF 修正:①页/栏/浮动体切断的段落已合并为完整一段,断开的半句以 skip 标注:#5+#8(图 1)、#18+#19(图 2,恒温器四条规则在提取中错序,已按版面重排为 LaTeX)、#29+#31、#40+#42(表 1 与图 3)、#44+#45(图 4)、#50+#51(图 5)、#84+#85(表 2)、#120+#121;②公式压扁已补排(两栏均已按 PDF 排为 LaTeX):#14 的 XYZ→XWZ、#16 马尔可夫算法三条规则与「输入 11→商 2 余 1」的序列(第二条规则为 ∗→∗ 并带停机标记 •−→,LaTeX 以箭头上标呈现)、#35 的采样箭头(提取为「∼∼▸」,还原为 \leadsto);③串入正文的图 2/4/5、表 1/2 表注已从英文侧剔除、以括注形式译出附于相关段末;④提取文本中「if and possible」系提取噪声,PDF 原文为「if possible」。提取器未提取的四个脚注已译出并附于相关段末:‡ 与 §(第 6 页,属 3.1 节)、¶ 与 ‖(第 13 页,属表 2)。原文自身笔误按原样保留:artifical(第 1 页)、collabrative(4.2 节)、distillion(4.5 节)、stochasity(4.5 节)、Practioners 与 a internal(7 节)、decison making(7 节)、图 2 内部标签 Evalutation。

### 1 引言(Introduction)

::: en
Language agents (Weng, 2023; Wang et al., 2023b; Xi et al., 2023; Yao and Narasimhan, 2023) are an emerging class of artifical intelligence (AI) systems that use large language models (LLMs; Vaswani et al., 2017; Brown et al., 2020; Devlin et al., 2019; OpenAI, 2023a) to interact with the world. They apply the latest advances in LLMs to the existing field of agent design (Russell and Norvig, 2013). Intriguingly, this synthesis offers benefits for both fields. On one hand, LLMs possess limited knowledge and reasoning capabilities. Language agents mitigate these issues by connecting LLMs to internal memory and environments, grounding them to existing knowledge or external observations. On the other hand, traditional agents often require handcrafted rules (Wilkins, 2014) or reinforcement learning (Sutton and Barto, 2018), making generalization to new environments challenging (Lake et al., 2016). Language agents leverage commonsense priors present in LLMs to adapt to novel tasks, reducing the dependence on human annotation or trial-and-error learning.
:::

语言智能体(language agents;Weng, 2023; Wang et al., 2023b; Xi et al., 2023; Yao and Narasimhan, 2023)是一类新兴的人工智能(AI)系统,它们利用大语言模型(Large Language Models,LLMs;Vaswani et al., 2017; Brown et al., 2020; Devlin et al., 2019; OpenAI, 2023a)与世界交互。它们把 LLM 的最新进展应用到既有的智能体设计领域(Russell and Norvig, 2013)。有趣的是,这种结合对两个领域都有益处。一方面,LLM 的知识与推理能力有限;语言智能体通过把 LLM 连接到内部记忆和外部环境、将其接地(grounding)到已有知识或外部观察上来缓解这些问题。另一方面,传统智能体通常需要手工编写的规则(Wilkins, 2014)或强化学习(Sutton and Barto, 2018),难以泛化到新环境(Lake et al., 2016)。语言智能体则利用 LLM 中蕴含的常识先验来适应新任务,降低了对人工标注或试错学习的依赖。

::: en
While the earliest agents used LLMs to directly select or generate actions (Figure 1B; Ahn et al., 2022; Huang et al., 2022b), more recent agents additionally use them to reason (Yao et al., 2022b), plan (Hao et al., 2023; Yao et al., 2023), and manage long-term memory (Park et al., 2023; Wang et al., 2023a) to improve decision-making. This latest generation of cognitive language agents use remarkably sophisticated internal processes (Figure 1C). Today, however, individual works use custom terminology to describe these processes (such as ‘tool use’, ‘grounding’, ‘actions’), making it difficult to compare different agents, understand how they are evolving over time, or build new agents with clean and consistent abstractions.
:::

最早的智能体直接用 LLM 来选择或生成动作(图 1B;Ahn et al., 2022; Huang et al., 2022b),而较新的智能体还进一步用 LLM 进行推理(Yao et al., 2022b)、规划(Hao et al., 2023; Yao et al., 2023)并管理长期记忆(Park et al., 2023; Wang et al., 2023a),以改进决策。这最新一代「认知语言智能体」使用了相当复杂的内部过程(图 1C)。然而如今,各个工作都在用自定义术语描述这些过程(如「工具使用」「接地」「动作」),这使得我们难以比较不同智能体、理解它们如何随时间演化,或以干净一致的抽象来构建新智能体。

::: en
In order to establish a conceptual framework organizing these efforts, we draw parallels with two ideas from the history of computing and artificial intelligence (AI): production systems and cognitive architectures. Production systems generate a set of outcomes by iteratively applying rules (Newell and Simon, 1972). They originated as string manipulation systems – an analog of the problem that LLMs solve – and were subsequently adopted by the AI community to define systems capable of complex, hierarchically structured behaviors (Newell et al., 1989). To do so, they were incorporated into cognitive architectures that specified control flow for selecting, applying, and even generating new productions (Laird et al., 1987; Laird, 2022; Kotseruba and Tsotsos, 2020). We suggest a meaningful analogy between production systems and LLMs: just as productions indicate possible ways to modify strings, LLMs define a distribution over changes or additions to text. This further suggests that controls from cognitive architectures used with production systems might be equally applicable to transform LLMs into language agents.
:::

为了建立一个组织这些工作的概念框架,我们与计算和人工智能(AI)历史上的两个思想进行类比:产生式系统(production systems)与认知架构(cognitive architectures)。产生式系统通过迭代地应用规则来生成一组结果(Newell and Simon, 1972)。它起源于字符串操纵系统——与 LLM 所解决的问题同构——随后被 AI 界采用来定义能够产生复杂、层级化结构行为的系统(Newell et al., 1989)。为此,它们被纳入认知架构之中,由认知架构规定选择、应用乃至生成新产生式(production)的控制流(Laird et al., 1987; Laird, 2022; Kotseruba and Tsotsos, 2020)。我们认为产生式系统与 LLM 之间存在有意义的类比:正如产生式指出了修改字符串的可能方式,LLM 为文本的变更或增补定义了一个分布。这进一步暗示,与产生式系统搭配使用的认知架构控制机制,或许同样适用于把 LLM 转变为语言智能体。

::: en
∗Equal contribution, order decided by coin flip. Each person reserves the right to list their name first. A CoALA-based repo of recent work on language agents: https://github.com/ysymyth/awesome-language-agents.
:::

**脚注** *同等贡献,署名顺序由掷硬币决定,每人保留把名字列在首位的权利。基于 CoALA 的语言智能体近期工作仓库:https://github.com/ysymyth/awesome-language-agents。

::: en
Figure 1: Different uses of large language models (LLMs). A: In natural language processing (NLP), an LLM takes text as input and outputs text. B: Language agents (Ahn et al., 2022; Huang et al., 2022c) place the LLM in a direct feedback loop with the external environment by transforming observations into text and using the LLM to choose actions. C: Cognitive language agents (Yao et al., 2022b; Shinn et al., 2023; Wang et al., 2023a) additionally use the LLM to manage the agent’s internal state via processes such as learning and reasoning. In this work, we propose a blueprint to structure such agents.
:::

**图 1**:大语言模型(LLM)的不同用法。A:在自然语言处理(NLP)中,LLM 以文本为输入、输出文本。B:语言智能体(Ahn et al., 2022; Huang et al., 2022c)通过把观察转化为文本、并用 LLM 选择动作,将 LLM 置于与外部环境的直接反馈回路之中。C:认知语言智能体(Yao et al., 2022b; Shinn et al., 2023; Wang et al., 2023a)还利用 LLM 通过学习与推理等过程管理智能体的内部状态。本文提出一个构建此类智能体的蓝图。

::: en
Thus, we propose Cognitive Architectures for Language Agents (CoALA), a conceptual framework to characterize and design general purpose language agents. CoALA organizes agents along three key dimensions: their information storage (divided into working and long-term memories); their action space (divided into internal and external actions); and their decision-making procedure (which is structured as an interactive loop with planning and execution). Through these three concepts (memory, action, and decision-making), we show CoALA can neatly express a large body of existing agents and identify underexplored directions to develop new ones. Notably, while several recent papers propose conceptual architectures for general intelligence (LeCun, 2022; McClelland et al., 2019) or empirically survey language models and agents (Mialon et al., 2023; Weng, 2023; Wang et al., 2023b), this paper combines elements of both: we propose a theoretical framework and use it to organize diverse empirical work. This grounds our theory to existing practices and allows us to identify both short-term and long-term directions for future work.
:::

因此,我们提出「语言智能体的认知架构」(Cognitive Architectures for Language Agents,CoALA)——一个用于刻画与设计通用语言智能体的概念框架。CoALA 沿三个关键维度组织智能体:信息存储(分为工作记忆与长期记忆)、动作空间(分为内部动作与外部动作)、决策过程(结构化为带规划与执行的交互循环)。通过记忆、动作与决策这三个概念,我们展示了 CoALA 能简洁地刻画大量现有智能体,并指出尚未充分探索的方向以开发新智能体。值得注意的是,近期有几篇论文提出面向通用智能的概念架构(LeCun, 2022; McClelland et al., 2019),或对语言模型与智能体做实证综述(Mialon et al., 2023; Weng, 2023; Wang et al., 2023b);本文兼取两者:我们提出一个理论框架,并用它来组织多样的实证工作。这让我们的理论扎根于现有实践,也让我们得以同时指出短期与长期的未来方向。

::: en
The plan for the rest of the paper is as follows. We first introduce production systems and cognitive architectures (Section 2) and show how these recent developments in LLMs and language agents recapitulate these historical ideas (Section 3). Motivated by these parallels, Section 4 introduces the CoALA framework and uses it to survey existing language agents. Section 5 provides a deeper case study of several prominent agents. Section 6 suggests actionable steps to construct future language agents, while Section 7 highlights open questions in the broader arc of cognitive science and AI. Finally, Section 8 concludes. Readers interested in applied agent design may prioritize Sections 4-6.
:::

本文其余部分安排如下。我们首先介绍产生式系统与认知架构(第 2 节),并说明 LLM 与语言智能体的这些近期进展如何重演了这些历史思想(第 3 节)。受这些类比的启发,第 4 节介绍 CoALA 框架,并用它考察现有语言智能体。第 5 节对若干著名智能体做更深入的案例研究。第 6 节给出构建未来语言智能体的可行步骤,第 7 节则点出认知科学与 AI 更宏观脉络中的开放问题。最后,第 8 节总结。对应用型智能体设计感兴趣的读者可优先阅读第 4–6 节。

### 2 背景:从字符串到符号 AGI(Background: From Strings to Symbolic AGI)

::: en
We first introduce production systems and cognitive architectures, providing a historical perspective on cognitive science and artificial intelligence: beginning with theories of logic and computation (Post, 1943), and ending with attempts to build symbolic artificial general intelligence (Newell et al., 1989). We then briefly introduce language models and language agents. Section 3 will connect these ideas, drawing parallels between production systems and language models.
:::

我们首先介绍产生式系统与认知架构,从历史视角回顾认知科学与人工智能:从逻辑与计算的理论(Post, 1943)开始,到构建符号人工通用智能的尝试(Newell et al., 1989)为止。随后我们简要介绍语言模型与语言智能体。第 3 节将把这两组思想联系起来,在产生式系统与语言模型之间建立类比。

### 2.1 用于字符串操纵的产生式系统(Production systems for string manipulation)

::: en
In the first half of the twentieth century, a significant line of intellectual work led to the reduction of mathematics (Whitehead and Russell, 1997) and computation (Church, 1932; Turing et al., 1936) to symbolic manipulation. Production systems are one such formalism. Intuitively, production systems consist of a set of rules, each specifying a precondition and an action. When the precondition is met, the action can be taken. The idea originates in efforts to characterize the limits of computation. Post (1943) proposed thinking about arbitrary logical systems in these terms, where formulas are expressed as strings and the conclusions they license are identified by production rules (as one string “produces” another). This formulation was subsequently shown to be equivalent to a simpler string rewriting system. In such a system, we specify rules of the form $X Y Z \rightarrow X W Z$ indicating that the string $XYZ$ can be rewritten to the string $XWZ$. String rewriting plays a significant role in the theory of formal languages, in the form of Chomsky’s phrase structure grammar (Chomsky, 1956).
:::

二十世纪上半叶,一条重要的思想脉络把数学(Whitehead and Russell, 1997)与计算(Church, 1932; Turing et al., 1936)归约为符号操纵。产生式系统正是这样一种形式化方案。直观地说,产生式系统由一组规则构成,每条规则规定一个前提条件(precondition)与一个动作(action);前提条件满足时,便可执行相应动作。这一思想源于刻画计算极限的努力。Post (1943) 提出以此方式思考任意逻辑系统:公式被表达为字符串,而公式所许可的结论由产生式规则识别(即一个字符串「产生」另一个字符串)。这一表述随后被证明等价于一个更简单的字符串重写系统。在这类系统中,我们规定形如 $XYZ \rightarrow XWZ$ 的规则,它表明字符串 $XYZ$ 可以重写为字符串 $XWZ$。字符串重写以乔姆斯基短语结构语法(Chomsky, 1956)的形式,在形式语言理论中扮演重要角色。

### 2.2 控制流:从字符串到算法(Control flow: From strings to algorithms)

::: en
By itself, a production system simply characterizes the set of strings that can be generated from a starting point. However, they can be used to specify algorithms if we impose control flow to determine which productions are executed. For example, Markov algorithms are production systems with a priority ordering (Markov, 1954). The following algorithm implements division-with-remainder by converting a number written as strokes | into the form $Q*R$, where $Q$ is the quotient of division by 5 and $R$ is the remainder: $*|||||\ \rightarrow\ |*$ ; $*\ \bullet\!\!-\!\!\rightarrow\ *$ ; $\rightarrow\ *$ , where the priority order runs from top to bottom, productions are applied to the first substring matching their preconditions when moving from left to right (including the empty substring, in the last production), and $\bullet\!\!-\!\!\rightarrow$ indicates the algorithm halts after executing the rule. The first rule effectively “subtracts” five if possible; the second handles the termination condition when no more subtraction is possible; and the third handles the empty substring input case. For example, given the input 11, this would yield the sequence of productions $*|||||||||||\ \rightarrow\ |*||||||\ \rightarrow\ ||*|\ \bullet\!\!-\!\!\rightarrow\ ||*|$ which is interpreted as 2 remainder 1. Simple productions can result in complex behavior – Markov algorithms can be shown to be Turing complete.
:::

产生式系统本身只刻画了从一个起点出发能生成的字符串集合;但如果我们施加控制流来决定执行哪些产生式,它们就可以用来规定算法。例如,马尔可夫算法(Markov algorithms)就是带优先级排序的产生式系统(Markov, 1954)。下面的算法以「竖线 | 计数」的记数法实现了带余除法:把写成竖线串的数字转换为 $Q*R$ 的形式,其中 $Q$ 是除以 5 的商,$R$ 是余数。三条规则自上而下按优先级排列:$*||||| \rightarrow |*$(只要可能就有效地「减去五」);$* \overset{\bullet-\rightarrow}{\rightarrow} *$(无法再减时处理终止条件,$\bullet-\rightarrow$ 表示执行该规则后算法停机);$\rightarrow *$(空子串,处理输入为空子串的情形)。应用规则时,从左到右找到第一个匹配前提条件的子串并替换。例如给定输入 11,将得到产生式序列 $*||||||||||| \rightarrow |*|||||| \rightarrow ||*| \overset{\bullet-\rightarrow}{\rightarrow} ||*|$,解读为「商 2 余 1」。简单的产生式可以导致复杂的行为——可以证明马尔可夫算法是图灵完备的。

### 2.3 认知架构:从算法到智能体(Cognitive architectures: From algorithms to agents)

::: en
Production systems were popularized in the AI community by Allen Newell, who was looking for a formalism to capture human problem solving (Newell, 1967; Newell and Simon, 1972). Productions were generalized beyond string rewriting to logical operations: preconditions that could be checked against the agent’s goals and world state, and actions that should be taken if the preconditions were satisfied. In their landmark book Human Problem Solving (Newell and Simon, 1972), Allen Newell and Herbert Simon gave the example of a simple production system implementing a thermostat agent: $(\text{temperature} > 70^\circ) \wedge (\text{temperature} < 72^\circ) \rightarrow$ stop ; $\text{temperature} < 32^\circ \rightarrow$ call for repairs; turn on electric heater ; $(\text{temperature} < 70^\circ) \wedge (\text{furnace off}) \rightarrow$ turn on furnace ; $(\text{temperature} > 72^\circ) \wedge (\text{furnace on}) \rightarrow$ turn off furnace . Following this work, production systems were adopted by the AI community. The resulting agents contained large production systems connected to external sensors, actuators, and knowledge bases – requiring correspondingly sophisticated control flow. AI researchers defined “cognitive architectures” that mimicked human cognition – explicitly instantiating processes such as perception, memory, and planning (Adams et al., 2012) to achieve flexible, rational, real-time behaviors (Sun, 2004; Newell, 1980; 1992; Anderson and Lebiere, 2003). This led to applications from psychological modeling to robotics, with hundreds of architectures and thousands of publications (see Kotseruba and Tsotsos (2020) for a recent survey).
:::

产生式系统在 AI 界的普及归功于 Allen Newell,他一直在寻找一种能刻画人类问题求解的形式化方案(Newell, 1967; Newell and Simon, 1972)。产生式被从字符串重写推广到逻辑操作:前提条件可以对照智能体的目标与世界状态加以检验,前提条件满足时便应执行相应动作。在里程碑式的著作《Human Problem Solving》(Newell and Simon, 1972)中,Allen Newell 与 Herbert Simon 给出了一个实现恒温器智能体的简单产生式系统的例子:(温度 > 70°) ∧ (温度 < 72°) → 停止;温度 < 32° → 呼叫维修;打开电暖器;(温度 < 70°) ∧ (炉子关闭) → 打开炉子;(温度 > 72°) ∧ (炉子开启) → 关闭炉子。这项工作之后,产生式系统被 AI 界广泛采纳。由此产生的智能体包含连接外部传感器、执行器与知识库的大型产生式系统——相应地也需要复杂精密的控制流。AI 研究者定义了模仿人类认知的「认知架构」——显式实例化感知、记忆与规划等过程(Adams et al., 2012),以实现灵活、理性、实时的行为(Sun, 2004; Newell, 1980; 1992; Anderson and Lebiere, 2003)。这带来了从心理建模到机器人学的应用,催生了数百种架构与数千篇论文(近期综述见 Kotseruba and Tsotsos (2020))。 (**图 2**:认知架构在生产系统之上增加了感官接地、长期记忆,以及用于选择动作的决策程序。A:Soar 架构,经许可转载自 Laird (2022)。B:Soar 的决策过程利用产生式来选择并实施动作;这些动作可以是内部的(如修改智能体的记忆),也可以是外部的(如电机指令)。)

::: en
A canonical example is the Soar architecture (Fig. 2A). Soar stores productions in long-term memory and executes them based on how well their preconditions match working memory (Fig. 2B). These productions specify actions that modify the contents of working and long-term memory. We next provide a brief overview of Soar and refer readers to Laird (2022; 2019) for deeper introductions.
:::

一个典型的例子是 Soar 架构(图 2A)。Soar 把产生式存储在长期记忆中,并依据其前提条件与工作记忆的匹配程度来执行它们(图 2B)。这些产生式规定了修改工作记忆与长期记忆内容的动作。下面我们简要概述 Soar,更深入的介绍请参见 Laird (2022; 2019)。

::: en
Memory. Building on psychological theories, Soar uses several types of memory to track the agent’s state (Atkinson and Shiffrin, 1968). Working memory (Baddeley and Hitch, 1974) reflects the agent’s current circumstances: it stores the agent’s recent perceptual input, goals, and results from intermediate, internal reasoning. Long term memory is divided into three distinct types. Procedural memory stores the production system itself: the set of rules that can be applied to working memory to determine the agent’s behavior. Semantic memory stores facts about the world (Lindes and Laird, 2016), while episodic memory stores sequences of the agent’s past behaviors (Nuxoll and Laird, 2007).
:::

**记忆**。基于心理学理论,Soar 使用多种类型的记忆来跟踪智能体的状态(Atkinson and Shiffrin, 1968)。工作记忆(working memory;Baddeley and Hitch, 1974)反映智能体当前的处境:它存储智能体近期的感知输入、目标,以及中间内部推理的结果。长期记忆分为三种不同类型。程序性记忆(procedural memory)存储产生式系统本身:即可应用于工作记忆、决定智能体行为的规则集合。语义记忆(semantic memory)存储关于世界的事实(Lindes and Laird, 2016),而情景记忆(episodic memory)存储智能体过去行为序列(Nuxoll and Laird, 2007)。

::: en
Grounding. Soar can be instantiated in simulations (Tambe et al., 1995; Jones et al., 1999) or real-world robotic systems (Laird et al., 2012). In embodied contexts, a variety of sensors stream perceptual input into working memory, where it is available for decision-making. Soar agents can also be equipped with actuators, allowing for physical actions and interactive learning via language (Mohan et al., 2012; Mohan and Laird, 2014; Kirk and Laird, 2014).
:::

**接地**。Soar 可以实例化在仿真环境中(Tambe et al., 1995; Jones et al., 1999)或真实世界的机器人系统上(Laird et al., 2012)。在具身情境中,各类传感器把感知输入持续送入工作记忆,供决策使用。Soar 智能体还可以配备执行器,实现物理动作以及通过语言进行的交互式学习(Mohan et al., 2012; Mohan and Laird, 2014; Kirk and Laird, 2014)。

::: en
Decision making. Soar implements a decision loop that evaluates productions and applies the one that matches best (Fig. 2B). Productions are stored in long-term procedural memory. During each decision cycle, their preconditions are checked against the agent’s working memory. In the proposal and evaluation phase, a set of productions is used to generate and rank a candidate set of possible actions.∗The best action is then chosen.† Another set of productions is then used to implement the action – for example, modifying the contents of working memory or issuing a motor command.
:::

**决策**。Soar 实现了一个决策循环,评估各产生式并应用匹配最好的那一条(图 2B)。产生式存储在长期程序性记忆中;在每个决策周期里,系统把它们的前提条件与智能体的工作记忆相对照。在提议与评估阶段,一组产生式被用来生成候选动作集合并排序。*随后选出最佳动作。†接着用另一组产生式来实施该动作——例如修改工作记忆的内容,或发出一个电机指令。

::: en
Learning. Soar supports multiple modes of learning. First, new information can be stored directly in long-term memory: facts can be written to semantic memory, while experiences can be written to episodic memory (Derbinsky et al., 2012). This information can later be retrieved back into working memory when needed for decision-making. Second, behaviors can be modified. Reinforcement learning (Sutton and Barto, 2018) can be used to up-weight productions that have yielded good outcomes, allowing the agent to learn from experience (Nason and Laird, 2005). Most remarkably, Soar is also capable of writing new productions into its procedural memory (Laird et al., 1986) – effectively updating its source code.
:::

**学习**。Soar 支持多种学习模式。第一,新信息可以直接存入长期记忆:事实可写入语义记忆,经历可写入情景记忆(Derbinsky et al., 2012);这些信息日后可在决策需要时被检索回工作记忆。第二,行为可以被修改。强化学习(Sutton and Barto, 2018)可用于上调曾带来好结果的产生式的权重,让智能体从经验中学习(Nason and Laird, 2005)。最引人注目的是,Soar 还能把新产生式写入自己的程序性记忆(Laird et al., 1986)——相当于更新自己的源代码。

::: en
Cognitive architectures were used broadly across psychology and computer science, with applications including robotics (Laird et al., 2012), military simulations (Jones et al., 1999; Tambe et al., 1995), and intelligent tutoring (Koedinger et al., 1997). Yet they have become less popular in the AI community over the last few decades. This decrease in popularity reflects two of the challenges involved in such systems: they are limited to domains that can be described by logical predicates and require many pre-specified rules to function.
:::

认知架构曾被广泛用于心理学与计算机科学,应用包括机器人学(Laird et al., 2012)、军事仿真(Jones et al., 1999; Tambe et al., 1995)与智能辅导(Koedinger et al., 1997)。然而过去几十年里,它们在 AI 界的流行度下降了。这种下降反映了此类系统面临的两大挑战:它们只能用于可用逻辑谓词描述的领域,而且需要预先指定大量规则才能运作。

::: en
Intriguingly, LLMs appear well-posed to meet these challenges. First, they operate over arbitrary text, making them more flexible than logic-based systems. Second, rather than requiring the user to specify productions, they learn a distribution over productions via pre-training on an internet corpus. Recognizing this, researchers have begun to use LLMs within cognitive architectures, leveraging their implicit world knowledge (Wray et al., 2021) to augment traditional symbolic approaches (Kirk et al., 2023; Romero et al., 2023). Here, we instead import principles from cognitive architecture to guide the design of LLM-based agents.
:::

有趣的是,LLM 看起来恰好能应对这些挑战。首先,它们处理任意文本,比基于逻辑的系统更灵活。其次,它们不要求用户指定产生式,而是通过在互联网语料上预训练,学到一个「产生式之上的分布」。意识到这一点,研究者已开始把 LLM 用于认知架构之中,利用其隐式世界知识(Wray et al., 2021)来增强传统符号方法(Kirk et al., 2023; Romero et al., 2023)。而我们在本文中反其道而行:从认知架构中引入原则,指导基于 LLM 的智能体设计。

### 2.4 语言模型与智能体(Language models and agents)

::: en
Language modeling is a decades-old endeavor in the NLP and AI communities, aiming to develop systems that can generate text given some context (Jurafsky, 2000). Formally, language models learn a distribution $P(w_i \mid w_{<i})$, where each $w$ is an individual token (word). This model can then generate text by sampling from the distribution, one token at a time. At its core, a language model is a probabilistic input-output system, since there are inherently several ways to continue a text (e.g., “I went to the” →“market” | “beach” | ...). While earlier attempts at modeling language (e.g., n-grams) faced challenges in generalization and scaling, there has been a recent resurgence of the area due to the rise of Transformer-based (Vaswani et al., 2017) LLMs with a large number (billions) of parameters (e.g., GPT-4; OpenAI, 2023a) and smart tokenization schemes. Modern LLMs are trained on enormous amounts of data, which helps them accumulate knowledge from a large number of input-output combinations and successfully generate human-like text (Andreas, 2022).
:::

语言建模是 NLP 与 AI 界数十年的事业,目标是开发能依据某些上下文生成文本的系统(Jurafsky, 2000)。形式上,语言模型学习一个分布 $P(w_i \mid w_{<i})$,其中每个 $w$ 是一个 token(词)。该模型随后从这个分布中逐 token 采样来生成文本。从本质上看,语言模型是一个概率性的输入-输出系统,因为一段文本天然存在多种续写方式(如「I went to the」→「market」|「beach」|……)。早期的语言建模尝试(如 n-gram)在泛化与扩展上遇到困难;而近年来,随着基于 Transformer(Vaswani et al., 2017)、拥有数十亿参数(如 GPT-4;OpenAI, 2023a)的 LLM 与巧妙的分词方案兴起,该领域重新焕发活力。现代 LLM 在海量数据上训练,这帮助它们从大量输入-输出组合中积累知识,成功地生成类人文本(Andreas, 2022)。

::: en
Unexpectedly, training these models on internet-scale text also made them useful for many tasks beyond generating text, such as writing code (Li et al., 2022b; Rozière et al., 2023; Li et al., 2023c), modeling proteins (Meier et al., 2021), and acting in interactive environments (Yao et al., 2022b; Nakano et al., 2021). The latter has led to the rise of “language agents” – systems that use LLMs as a core computation unit to reason, plan, and act – with applications in areas such as robotics (Ahn et al., 2022), manufacturing (Xia et al., 2023), web manipulation (Yao et al., 2022a; Deng et al., 2023), puzzle solving (Yao et al., 2023; Hao et al., 2023) and interactive code generation (Yang et al., 2023). The combination of language understanding and decision-making capabilities is an exciting and emerging direction that promises to bring these agents closer to human-like intelligence.
:::

出人意料的是,在互联网规模的文本上训练这些模型,还让它们在生成文本之外的许多任务上派上用场,例如写代码(Li et al., 2022b; Rozière et al., 2023; Li et al., 2023c)、建模蛋白质(Meier et al., 2021),以及在交互环境中行动(Yao et al., 2022b; Nakano et al., 2021)。后者催生了「语言智能体」的兴起——以 LLM 作为核心计算单元进行推理、规划与行动的系统——应用于机器人(Ahn et al., 2022)、制造(Xia et al., 2023)、网页操作(Yao et al., 2022a; Deng et al., 2023)、谜题求解(Yao et al., 2023; Hao et al., 2023)与交互式代码生成(Yang et al., 2023)等领域。语言理解与决策能力的结合是一个令人兴奋的新兴方向,有望让这些智能体更接近类人的智能。

::: en
∗In more detail, Soar divides productions into two types: “operators,” which we refer to as actions, and “rules” which are used to propose, evaluate, and execute operators. †If no actions are valid, or multiple actions tie, then an impasse occurs. Soar creates a subgoal to resolve the impasse, resulting in hierarchical task decomposition. We refer the reader to Laird (2022) for a more detailed discussion.
:::

**脚注** *更详细地说,Soar 把产生式分为两类:「算子」(operators,我们称之为动作),以及用于提议、评估和执行算子的「规则」(rules)。 †如果没有动作有效,或多个动作并列,就会出现僵局(impasse)。Soar 会创建一个子目标来解决僵局,从而形成层级化的任务分解。更详细的讨论参见 Laird (2022)。

### 3 语言模型与产生式系统的联系(Connections between Language Models and Production Systems)

::: en
Based on their common origins in processing strings, there is a natural analogy between production systems and language models. We develop this analogy, then show that prompting methods recapitulate the algorithms and agents based on production systems. The correspondence between production systems and language models motivates our use of cognitive architectures to build language agents, which we introduce in Section 4.
:::

基于两者在处理字符串上的共同渊源,产生式系统与语言模型之间存在自然的类比。我们先发展这一类比,再说明各种提示方法如何重演了基于产生式系统的算法与智能体。产生式系统与语言模型的这种对应,促使我们用认知架构来构建语言智能体,这将在第 4 节介绍。

### 3.1 作为概率产生式系统的语言模型(Language models as probabilistic production systems)

::: en
In their original instantiation, production systems specified the set of strings that could be generated from a starting point, breaking this process down into a series of string rewriting operations. Language models also define a possible set of expansions or modifications of a string – the prompt provided to the model.‡ For example, we can formulate the problem of completing a piece of text as a production. If $X$ is the prompt and $Y$ the continuation, then we can write this as the production $X \rightarrow X Y$.§ We might want to allow multiple possible continuations, in which case we have $X \rightarrow X Y_i$ for some set of $Y_i$. LLMs assign a probability to each of these completions. Viewed from this perspective, the LLM defines a probability distribution over which productions to select when presented with input $X$, yielding a distribution $P(Y_i|X)$ over possible completions (Dohan et al., 2022). LLMs can thus be viewed as probabilistic production systems that sample a possible completion each time they are called, e.g., $X \leadsto X Y$.
:::

在最初的形态中,产生式系统规定了从一个起点出发可以生成的字符串集合,并把这一过程分解为一系列字符串重写操作。语言模型同样定义了对一个字符串——即提供给模型的提示(prompt)——的一组可能的扩展或修改。‡ 例如,我们可以把「补全一段文本」的问题表述为一个产生式:若 $X$ 是提示、$Y$ 是续写,则可写作产生式 $X \rightarrow XY$。§ 我们可能希望允许多种可能的续写,即对某个集合 $\{Y_i\}$ 有 $X \rightarrow XY_i$。LLM 会为每个这样的补全赋予一个概率。从这个视角看,LLM 定义了一个「面对输入 $X$ 时选择哪个产生式」的概率分布,也就是在可能补全上的分布 $P(Y_i \mid X)$(Dohan et al., 2022)。因此,LLM 可以被看作概率性的产生式系统:每次被调用时采样出一个可能的补全,例如 $X \leadsto XY$。 (‡ 本文聚焦语言智能体通常使用的自回归 LLM;不过,双向 LLM(如 BERT;Devlin et al., 2019)也可作类似理解:它们定义的是「填充(in-filling)产生式」上的分布。 § 或者,我们也可以把提示视为输入、把 LLM 的输出视为下一状态,记作产生式 $X \rightarrow Y$——这是重写的一种更字面的形式。)

::: en
This probabilistic form offers both advantages and disadvantages compared to traditional production systems. The primary disadvantage of LLMs is their inherent opaqueness: while production systems are defined by discrete and human-legible rules, LLMs consist of billions of uninterpretable parameters. This opaqueness – coupled with inherent randomness from their probabilistic formulation – makes it challenging to analyze or control their behaviors (Romero et al., 2023; Valmeekam et al., 2022). Nonetheless, their scale and pre-training provide massive advantages over traditional production systems. LLMs pre-trained on large-scale internet data learn a remarkably effective prior over string completions, allowing them to solve a wide range of tasks out of the box (Huang et al., 2022b).
:::

与传统产生式系统相比,这种概率形式既有优势也有劣势。LLM 的首要劣势是其固有的不透明性:产生式系统由离散且人类可读的规则定义,而 LLM 由数十亿个不可解释的参数构成。这种不透明性——加上其概率表述带来的内在随机性——使得分析或控制其行为颇具挑战(Romero et al., 2023; Valmeekam et al., 2022)。尽管如此,其规模与预训练带来了相对传统产生式系统的巨大优势:在大规模互联网数据上预训练的 LLM 学到了极其有效的字符串补全先验,使它们能够开箱即用地解决广泛任务(Huang et al., 2022b)。

### 3.2 作为控制流的提示工程(Prompt engineering as control flow)

::: en
The weights of an LLM define a prioritization over output strings (completions), conditioned by the input string (the prompt). The resulting distribution can be interpreted as a task-specific prioritization of productions – in other words, a simple control flow. Tasks such as question answering can be formulated directly as an input string (the question), yielding conditional distributions over completions (possible answers).
:::

LLM 的权重在以输入字符串(提示)为条件时,定义了输出字符串(补全)上的优先级排序。得到的分布可以解读为对产生式的任务相关优先级排序——换言之,一种简单的控制流。问答之类的任务可以直接表述为输入字符串(问题),从而得到补全(可能的答案)上的条件分布。

::: en
Early work on few-shot learning (Brown et al., 2020) and prompt engineering (Wei et al., 2022b; Kojima et al., 2022; Xu et al., 2023c) found that the LLM could be further biased towards high-quality productions by pre-processing the input string. These simple manipulations – typically concatenating additional text to the input – can themselves be seen as productions, meaning that these methods define a sequence of productions (Table 1). Later work extended these approaches to dynamic, context-sensitive prompts: for example, selecting few-shot examples that are maximally relevant to the input (Liu et al., 2021) or populating a template with external observations from video (Zeng et al., 2022) or databases (Lewis et al., 2020). For a survey of such prompting techniques, see Liu et al. (2023d).
:::

少样本学习(Brown et al., 2020)与提示工程(Wei et al., 2022b; Kojima et al., 2022; Xu et al., 2023c)的早期工作发现,通过对输入字符串做预处理,可以进一步把 LLM 偏向高质量的产生式。这些简单的操作——通常是向输入拼接额外文本——本身就可以看作产生式,也就是说这些方法定义了一个产生式序列(表 1)。后续工作把这些方法扩展到动态的、上下文相关的提示:例如,选取与输入最大相关的少样本示例(Liu et al., 2021),或用来自视频(Zeng et al., 2022)或数据库(Lewis et al., 2020)的外部观察填充模板。此类提示技术的综述见 Liu et al. (2023d)。

::: en
Subsequent work used the LLM itself as a pre-processing step, eliciting targeted reasoning to foreground a particular aspect of the problem (Bai et al., 2022; Jin et al., 2022; Ganguli et al., 2023; Madaan et al., 2023; Saunders et al., 2022; Kim et al., 2023; Kirk et al., 2023) or generate intermediate reasoning steps (Tafjord et al., 2021; Creswell et al., 2023; Yao et al., 2023) before returning an answer. Chaining multiple calls to an LLM (Wu et al., 2022a;b; Dohan et al., 2022) allows for increasingly complicated algorithms (Fig. 3).
:::

后续工作把 LLM 本身用作预处理步骤,引导有针对性的推理来凸显问题的某个特定方面(Bai et al., 2022; Jin et al., 2022; Ganguli et al., 2023; Madaan et al., 2023; Saunders et al., 2022; Kim et al., 2023; Kirk et al., 2023),或在返回答案前生成中间推理步骤(Tafjord et al., 2021; Creswell et al., 2023; Yao et al., 2023)。把多次 LLM 调用链接起来(Wu et al., 2022a;b; Dohan et al., 2022),可以实现越来越复杂的算法(图 3)。 (**表 1**:概念图,说明各提示方法如何在生成补全之前操纵输入字符串。$Q$ = 问题,$A$ = 答案,$O$ = 观察,$C$ = 批评,$\leadsto$ 表示从随机产生式中采样。这些预处理操作——可以动用其他模型(如视觉-语言模型 VLM),甚至动用 LLM 本身——都可以看作产生式。因此,提示方法定义了一个产生式序列。)

::: en
Figure 3: From language models to language agents. A: Basic structure of an LLM call. Prompt construction selects a template and populates it with variables from working memory. After calling the LLM, the string output is parsed into an action space and executed. An LLM call may result in one or more actions – for example, returning an answer, calling a function, or issuing motor commands. B: Prompt chaining techniques such as Self-Critique (Wang et al., 2022b) or Selection-Inference (Creswell et al., 2023) use a pre-defined sequence of LLM calls to generate an output. C: Language agents such as Inner Monologue (Huang et al., 2022c) and ReAct (Yao et al., 2022b) instead use an interactive feedback loop with the external environment. Vision-language models (VLMs) can be used to translate perceptual data into text for the LLM to process.
:::

**图 3**:从语言模型到语言智能体。A:一次 LLM 调用的基本结构。提示构造选择一个模板,并用来自工作记忆的变量填充它;调用 LLM 后,字符串输出被解析进动作空间并执行。一次 LLM 调用可能产生一个或多个动作——例如返回一个答案、调用一个函数,或发出电机指令。B:Self-Critique(Wang et al., 2022b)或 Selection-Inference(Creswell et al., 2023)等提示链接技术,用预先定义的 LLM 调用序列来生成输出。C:Inner Monologue(Huang et al., 2022c)与 ReAct(Yao et al., 2022b)等语言智能体则使用与外部环境的交互式反馈回路。视觉-语言模型(VLM)可用于把感知数据转译成文本供 LLM 处理。

### 3.3 迈向认知语言智能体(Towards cognitive language agents)

::: en
Language agents move beyond pre-defined prompt chains and instead place the LLM in a feedback loop with the external environment (Fig. 1B). These approaches first transform multimodal input into text and pass it to the LLM. The LLM’s output is then parsed and used to determine an external action (Fig. 3C). Early agents interfaced the LLM directly with the external environment, using it to produce high-level instructions based on the agent’s state (Ahn et al., 2022; Huang et al., 2022c; Dasgupta et al., 2022). Later work developed more sophisticated language agents that use the LLM to perform intermediate reasoning before selecting an action (Yao et al., 2022b). The most recent agents incorporate sophisticated learning strategies such as reflecting on episodic memory to generate new semantic inferences (Shinn et al., 2023) or modifying their program code to generate procedural knowledge (Wang et al., 2023a), using their previous experience to adapt their future behaviors.
:::

语言智能体超越了预先定义的提示链,转而把 LLM 置于与外部环境的反馈回路中(图 1B)。这类方法先把多模态输入转化为文本并传给 LLM;LLM 的输出随后被解析,用于确定一个外部动作(图 3C)。早期的智能体让 LLM 直接与外部环境对接,依据智能体状态生成高层指令(Ahn et al., 2022; Huang et al., 2022c; Dasgupta et al., 2022)。后来的工作发展出更复杂的语言智能体,在选定动作之前用 LLM 进行中间推理(Yao et al., 2022b)。最新的智能体则纳入了精细的学习策略,例如反思情景记忆以生成新的语义推断(Shinn et al., 2023),或修改自己的程序代码以生成程序性知识(Wang et al., 2023a),利用过往经验调整未来行为。 (**图 4**:语言智能体的认知架构(CoALA)。A:CoALA 定义了一组相互作用的模块与过程。决策过程执行智能体的源代码;这些源代码由与 LLM 交互(提示模板与解析器)、与内部记忆交互(检索与学习)、与外部环境交互(接地)的过程构成。B:在时间维度上,智能体的决策过程在与外部环境的循环中执行一个决策周期:每个周期内,智能体用检索与推理进行规划,提议并评估候选的学习或接地动作;随后选出最佳动作并执行;可以做出一次观察,然后循环重新开始。)

::: en
These cognitive language agents employ nontrivial LLM-based reasoning and learning (Fig. 1C). Just as cognitive architectures were used to structure production systems’ interactions with agents’ internal state and external environments, we suggest that they can help design LLM-based cognitive agents. In the remainder of the paper, we use this perspective to organize existing approaches and highlight promising extensions.
:::

这些认知语言智能体运用了不平凡的基于 LLM 的推理与学习(图 1C)。正如认知架构曾被用来组织产生式系统与智能体内部状态、外部环境的交互,我们认为它们同样有助于设计基于 LLM 的认知智能体。在本文余下部分,我们将用这一视角组织现有方法,并指出有前景的扩展方向。

### 4 语言智能体的认知架构(CoALA):概念框架(Cognitive Architectures for Language Agents (CoALA): A Conceptual Framework)

::: en
We present Cognitive Architectures for Language Agents (CoALA) as a framework to organize existing language agents and guide the development of new ones. CoALA positions the LLM as the core component of a larger cognitive architecture (Figure 4). Under CoALA, a language agent stores information in memory modules (Section 4.1), and acts in an action space structured into external and internal parts (Figure 5): • External actions interact with external environments (e.g., control a robot, communicate with a human, navigate a website) through grounding (Section 4.2).
:::

我们提出「语言智能体的认知架构」(CoALA),作为组织现有语言智能体并指导新智能体开发的框架。CoALA 把 LLM 定位为更大认知架构的核心组件(图 4)。在 CoALA 之下,语言智能体把信息存储于记忆模块中(第 4.1 节),并在一个划分为外部与内部两部分的动作空间中行动(图 5): • 外部动作通过接地(grounding)与外部环境交互(如控制机器人、与人交流、浏览网站)(第 4.2 节)。

::: en
• Internal actions interact with internal memories. Depending on which memory gets accessed and whether the access is read or write, internal actions can be further decomposed into three kinds: retrieval (read from long-term memory; Section 4.3), reasoning (update the short-term working memory with LLM; Section 4.4), and learning (write to long-term memory; Section 4.5).
:::

• 内部动作与内部记忆交互。依据所访问的是哪种记忆、访问是读还是写,内部动作可进一步分解为三类:检索(从长期记忆读取;第 4.3 节)、推理(用 LLM 更新短期的工作记忆;第 4.4 节)与学习(写入长期记忆;第 4.5 节)。

::: en
Language agents choose actions via decision-making, which follows a repeated cycle (Section 4.6, Figure 4B). In each cycle, the agent can use reasoning and retrieval actions to plan. This planning subprocess selects a grounding or learning action, which is executed to affect the outside world or the agent’s long-term memory. CoALA’s decision cycle is analogous to a program’s “main” procedure (a method without return values, as opposed to functions) that runs in loops continuously, accepting new perceptual input and calling various action procedures in response.
:::

语言智能体通过决策来选择动作,决策遵循一个反复循环(第 4.6 节,图 4B)。每个周期中,智能体可以用推理与检索动作进行规划;这一规划子过程选出一个接地动作或学习动作,然后执行之,以影响外部世界或智能体的长期记忆。CoALA 的决策周期类似于程序的「main」过程(没有返回值的方法,区别于函数),它持续循环运行,接受新的感知输入,并调用各种动作过程予以响应。 (**图 5**:智能体的动作空间可分为对内部记忆的访问与对外部世界的交互;推理与检索动作用来支持规划。)

::: en
CoALA (Figure 4) is inspired by the decades of research in cognitive architectures (Section 2.3), leveraging key concepts such as memory, grounding, learning, and decision-making. Yet the incorporation of an LLM leads to the addition of “reasoning” actions, which can flexibly produce new knowledge and heuristics for various purposes – replacing hand-written rules in traditional cognitive architectures. It also makes text the de facto internal representation, streamlining agents’ memory modules. Finally, recent advances in vision-language models (VLMs; Alayrac et al., 2022) can simplify grounding by providing a straightforward translation of perceptual data into text (Zeng et al., 2022).
:::

CoALA(图 4)的灵感来自认知架构数十年的研究积累(第 2.3 节),沿用了记忆、接地、学习与决策等关键概念。而引入 LLM 带来了「推理」动作的增设——它能灵活地为各种目的生成新知识与启发式,取代了传统认知架构中的手写规则。它还让文本成为事实上的内部表示,简化了智能体的记忆模块。最后,视觉-语言模型(VLM;Alayrac et al., 2022)的最新进展能把感知数据直接翻译成文本(Zeng et al., 2022),从而简化接地。

::: en
The rest of this section details key concepts in CoALA: memory, actions (grounding, reasoning, retrieval, and learning), and decision-making. For each concept, we use existing language agents (or relevant NLP/RL methods) as examples – or note gaps in the literature for future directions.
:::

本节余下部分详述 CoALA 的关键概念:记忆、动作(接地、推理、检索与学习)与决策。对每个概念,我们都以现有语言智能体(或相关的 NLP/RL 方法)为例——或指出文献中的空白作为未来方向。

### 4.1 记忆(Memory)

::: en
Language models are stateless: they do not persist information across calls. In contrast, language agents may store and maintain information internally for multi-step interaction with the world. Under the CoALA framework, language agents explicitly organize information (mainly textural, but other modalities also allowed) into multiple memory modules, each containing a different form of information. These include short-term working memory and several long-term memories: episodic, semantic, and procedural.
:::

语言模型是无状态的:它们不跨调用保存信息。相比之下,语言智能体可以在内部存储并维护信息,以实现与世界的多步交互。在 CoALA 框架下,语言智能体把信息(主要以文本形式,但也允许其他模态)显式地组织进多个记忆模块,每个模块承载不同形式的信息,包括短期的工作记忆以及若干长期记忆:情景记忆、语义记忆与程序性记忆。

::: en
Working memory. Working memory maintains active and readily available information as symbolic variables for the current decision cycle (Section 4.6). This includes perceptual inputs, active knowledge (generated by reasoning or retrieved from long-term memory), and other core information carried over from the previous decision cycle (e.g., agent’s active goals). Previous methods encourage the LLM to generate intermediate reasoning (Wei et al., 2022b; Nye et al., 2021), using the LLM’s own context as a form of working memory. CoALA’s notion of working memory is more general: it is a data structure that persists across LLM calls. On each LLM call, the LLM input is synthesized from a subset of working memory (e.g., a prompt template and relevant variables). The LLM output is then parsed back into other variables (e.g., an action name and arguments) which are stored back in working memory and used to execute the corresponding action (Figure 3A). Besides the LLM, the working memory also interacts with long-term memories and grounding interfaces. It thus serves as the central hub connecting different components of a language agent.
:::

**工作记忆**。工作记忆以符号变量的形式,为当前决策周期(第 4.6 节)维护活跃且随时可用的信息,包括感知输入、活跃知识(由推理生成或从长期记忆检索而来),以及从上一个决策周期延续下来的其他核心信息(如智能体的当前目标)。以往方法鼓励 LLM 生成中间推理(Wei et al., 2022b; Nye et al., 2021),把 LLM 自身的上下文当作一种工作记忆。CoALA 的工作记忆概念更一般:它是一个跨 LLM 调用持续存在的数据结构。每次调用 LLM 时,LLM 的输入由工作记忆的一个子集合成(如一个提示模板与相关变量);LLM 的输出随后被解析回其他变量(如动作名与参数),存回工作记忆并用于执行相应动作(图 3A)。除 LLM 之外,工作记忆还与长期记忆及接地接口交互——它由此成为连接语言智能体各组件的中心枢纽。

::: en
Episodic memory. Episodic memory stores experience from earlier decision cycles. This can consist of training input-output pairs (Rubin et al., 2021), history event flows (Weston et al., 2014; Park et al., 2023), game trajectories from previous episodes (Yao et al., 2020; Tuyls et al., 2022), or other representations of the agent’s experiences. During the planning stage of a decision cycle, these episodes may be retrieved into working memory to support reasoning. An agent can also write new experiences from working to episodic memory as a form of learning (Section 4.5).
:::

**情景记忆**。情景记忆存储来自更早决策周期的经验。它可以是训练用的输入-输出对(Rubin et al., 2021)、历史事件流(Weston et al., 2014; Park et al., 2023)、以往回合的游戏轨迹(Yao et al., 2020; Tuyls et al., 2022),或智能体经验的其他表示。在决策周期的规划阶段,这些情节可被检索进工作记忆以支持推理。智能体也可以把新经验从工作记忆写入情景记忆,作为学习的一种形式(第 4.5 节)。

::: en
Semantic memory. Semantic memory stores an agent’s knowledge about the world and itself. Traditional NLP or RL approaches that leverage retrieval for reasoning or decision-making initialize semantic memory from an external database for knowledge support. For example, retrieval-augmented methods in NLP (Lewis et al., 2020; Borgeaud et al., 2022; Chen et al., 2017) can be viewed as retrieving from a semantic memory of unstructured text (e.g., Wikipedia). In RL, “reading to learn” approaches (Branavan et al., 2012; Narasimhan et al., 2018; Hanjie et al., 2021; Zhong et al., 2021) leverage game manuals and facts as a semantic memory to affect the policy. While these examples essentially employ a fixed, read-only semantic memory, language agents may also write new knowledge obtained from LLM reasoning into semantic memory as a form of learning (Section 4.5) to incrementally build up world knowledge from experience.
:::

**语义记忆**。语义记忆存储智能体关于世界与自身的知识。利用检索来支持推理或决策的传统 NLP 或 RL 方法,会从外部数据库初始化语义记忆以提供知识支撑。例如,NLP 中的检索增强方法(Lewis et al., 2020; Borgeaud et al., 2022; Chen et al., 2017)可视为从一个由非结构化文本(如 Wikipedia)构成的语义记忆中检索;在 RL 中,「阅读以学习」(reading to learn)类方法(Branavan et al., 2012; Narasimhan et al., 2018; Hanjie et al., 2021; Zhong et al., 2021)利用游戏手册与事实作为语义记忆来影响策略。这些例子本质上采用固定、只读的语义记忆;而语言智能体还可以把 LLM 推理得到的新知识写入语义记忆,作为学习的一种形式(第 4.5 节),从经验出发逐步积累世界知识。

::: en
Procedural memory. Language agents contain two forms of procedural memory: implicit knowledge stored in the LLM weights, and explicit knowledge written in the agent’s code. The agent’s code can be further divided into two types: procedures that implement actions (reasoning, retrieval, grounding, and learning procedures), and procedures that implement decision-making itself (Section 4.6). During a decision cycle, the LLM can be accessed via reasoning actions, and various code-based procedures can be retrieved and executed. Unlike episodic or semantic memory that may be initially empty or even absent, procedural memory must be initialized by the designer with proper code to bootstrap the agent. Finally, while learning new actions by writing to procedural memory is possible (Section 4.5), it is significantly riskier than writing to episodic or semantic memory, as it can easily introduce bugs or allow an agent to subvert its designers’ intentions.
:::

**程序性记忆**。语言智能体包含两种形式的程序性记忆:存储在 LLM 权重中的隐式知识,以及写在智能体代码中的显式知识。智能体代码又可分为两类:实现动作的过程(推理、检索、接地与学习过程),以及实现决策本身的过程(第 4.6 节)。在决策周期中,LLM 可通过推理动作访问,各类基于代码的过程可被检索并执行。与可能初始为空甚至不存在的情景或语义记忆不同,程序性记忆必须由设计者用适当的代码初始化,才能启动智能体。最后,虽然通过写程序性记忆来学习新动作是可能的(第 4.5 节),但它比写情景或语义记忆的风险大得多:很容易引入 bug,或让智能体背离设计者的意图。

### 4.2 接地动作(Grounding actions)

::: en
Grounding procedures execute external actions and process environmental feedback into working memory as text. This effectively simplifies the agent’s interaction with the outside world as a “text game” with textual observations and actions. We categorize three kinds of external environments: Physical environments. Physical embodiment is the oldest instantiation envisioned for AI agents (Nilsson, 1984). It involves processing perceptual inputs (visual, audio, tactile) into textual observations (e.g., via pre-trained captioning models), and affecting the physical environments via robotic planners that take language-based commands. Recent advances in LLMs have led to numerous robotic projects (Ahn et al., 2022; Liang et al., 2023a; Singh et al., 2023; Palo et al., 2023; Ren et al., 2023) that leverage LLMs as a “brain” for robots to generate actions or plans in the physical world. For perceptual input, vision-language models are typically used to convert images to text (Alayrac et al., 2022; Sumers et al., 2023) providing additional context for the LLM (Driess et al., 2023; Huang et al., 2023; Brohan et al., 2022; 2023).
:::

接地过程执行外部动作,并把环境反馈加工成文本送入工作记忆。这实际上把智能体与外部世界的交互简化为一场「文字游戏」:观察与动作都是文本。我们把外部环境分为三类。**物理环境**。物理具身是 AI 智能体最早设想的形态(Nilsson, 1984)。它要求把感知输入(视觉、听觉、触觉)加工成文本观察(如通过预训练的描述生成模型),并借助接受语言指令的机器人规划器来影响物理环境。LLM 的最新进展催生了大量机器人项目(Ahn et al., 2022; Liang et al., 2023a; Singh et al., 2023; Palo et al., 2023; Ren et al., 2023),把 LLM 用作机器人的「大脑」,在物理世界中生成动作或规划。在感知输入方面,通常用视觉-语言模型把图像转成文本(Alayrac et al., 2022; Sumers et al., 2023),为 LLM 提供额外上下文(Driess et al., 2023; Huang et al., 2023; Brohan et al., 2022; 2023)。

::: en
Dialogue with humans or other agents. Classic linguistic interactions allow the agent to accept instructions (Winograd, 1972; Tellex et al., 2011; Chen and Mooney, 2011; Bisk et al., 2016) or learn from people (Nguyen et al., 2021; Sumers et al., 2022; 2021; Wang et al., 2016). Agents capable of generating language may ask for help (Ren et al., 2023; Nguyen et al., 2022b; 2019; Nguyen and Daumé III, 2019) or clarification (Biyik and Palan, 2019; Sadigh et al., 2017; Padmakumar et al., 2022; Thomason et al., 2020; Narayan-Chen et al., 2019) – or entertain or emotionally help people (Zhang et al., 2020; Zhou et al., 2018; Pataranutaporn et al., 2021; Hasan et al., 2023; Ma et al., 2023). Recent work also investigates interaction among multiple language agents for social simulation (Park et al., 2023; Jinxin et al., 2023; Gao et al., 2023), debate (Chan et al., 2023; Liang et al., 2023b; Du et al., 2023), improved safety (Irving et al., 2018), or collabrative task solving (Qian et al., 2023; Wu et al., 2023; Hong et al., 2023a; Dong et al., 2023).
:::

**与人类或其他智能体的对话**。经典的语言交互让智能体能够接受指令(Winograd, 1972; Tellex et al., 2011; Chen and Mooney, 2011; Bisk et al., 2016)或向人学习(Nguyen et al., 2021; Sumers et al., 2022; 2021; Wang et al., 2016)。能生成语言的智能体可以求助(Ren et al., 2023; Nguyen et al., 2022b; 2019; Nguyen and Daumé III, 2019)或请求澄清(Biyik and Palan, 2019; Sadigh et al., 2017; Padmakumar et al., 2022; Thomason et al., 2020; Narayan-Chen et al., 2019)——或陪伴、抚慰人心(Zhang et al., 2020; Zhou et al., 2018; Pataranutaporn et al., 2021; Hasan et al., 2023; Ma et al., 2023)。近期工作还研究多个语言智能体之间的交互,用于社会模拟(Park et al., 2023; Jinxin et al., 2023; Gao et al., 2023)、辩论(Chan et al., 2023; Liang et al., 2023b; Du et al., 2023)、提升安全性(Irving et al., 2018)或协作完成任务(Qian et al., 2023; Wu et al., 2023; Hong et al., 2023a; Dong et al., 2023)。

::: en
Digital environments. This includes interacting with games (Hausknecht et al., 2020; Côté et al., 2019; Shridhar et al., 2020; Wang et al., 2022a; Liu et al., 2023e), APIs (Schick et al., 2023; Yao et al., 2022b; Parisi et al., 2022; Tang et al., 2023b), and websites (Shi et al., 2017; Nakano et al., 2021; Yao et al., 2022a; Zhou et al., 2023b; Gur et al., 2023; Deng et al., 2023) as well as general code execution (Yang et al., 2023; Le et al., 2022; Ni et al., 2023). Such digital grounding is cheaper and faster than physical or human interaction. It is thus a convenient testbed for language agents and has been studied with increasing intensity in recent years. In particular, for NLP tasks that require augmentation of external knowledge or computation, stateless digital APIs (e.g., search, calculator, translator) are often packaged as “tools” (Parisi et al., 2022; Schick et al., 2023; Xu et al., 2023a; Tang et al., 2023b; Qin et al., 2023), which can be viewed as special “single-use” digital environments.
:::

**数字环境**。包括与游戏(Hausknecht et al., 2020; Côté et al., 2019; Shridhar et al., 2020; Wang et al., 2022a; Liu et al., 2023e)、API(Schick et al., 2023; Yao et al., 2022b; Parisi et al., 2022; Tang et al., 2023b)以及网站(Shi et al., 2017; Nakano et al., 2021; Yao et al., 2022a; Zhou et al., 2023b; Gur et al., 2023; Deng et al., 2023)的交互,还有通用代码执行(Yang et al., 2023; Le et al., 2022; Ni et al., 2023)。这类数字接地比物理或人际交互更便宜、更快速,因此成为语言智能体便捷的试验场,近年来研究热度不断上升。特别是,对需要增补外部知识或计算的 NLP 任务,无状态的数字 API(如搜索、计算器、翻译器)常被打包成「工具」(Parisi et al., 2022; Schick et al., 2023; Xu et al., 2023a; Tang et al., 2023b; Qin et al., 2023),可视为特殊的「一次性」数字环境。

### 4.3 检索动作(Retrieval actions)

::: en
In CoALA, a retrieval procedure (Li et al., 2022a; Gu et al., 2018) reads information from long-term memories into working memory. Depending on the information and memory type, it could be implemented in various ways, e.g., rule-based, sparse, or dense retrieval. For example, Voyager (Wang et al., 2023a) loads code-based skills from a skill library via dense retrieval to interact with the Minecraft world – effectively retrieving grounding procedures from a procedural memory. Generative Agents (Park et al., 2023) retrieves relevant events from episodic memory via a combination of recency (rule-based), importance (reasoning-based), and relevance (embedding-based) scores. DocPrompting (Zhou et al., 2022a) proposes to leverage library documents to assist code generation, which can be seen as retrieving knowledge from semantic memory. While retrieval plays a key role in human decision-making (Zhou et al., 2023a; Zhao et al., 2022), adaptive and context-specific recall remains understudied in language agents. In Section 6, we suggest a principled integration of decision-making and retrieval as an important future direction.
:::

在 CoALA 中,检索过程(Li et al., 2022a; Gu et al., 2018)把信息从长期记忆读取进工作记忆。依据信息与记忆类型的不同,它可以用多种方式实现,如基于规则、稀疏或稠密检索。例如,Voyager(Wang et al., 2023a)通过稠密检索从技能库中加载基于代码的技能来与 Minecraft 世界交互——相当于从程序性记忆中检索接地过程。Generative Agents(Park et al., 2023)用新近性(基于规则)、重要性(基于推理)与相关性(基于嵌入)三种得分的组合,从情景记忆中检索相关事件。DocPrompting(Zhou et al., 2022a)提出利用库文档辅助代码生成,可视为从语义记忆中检索知识。虽然检索在人类决策中扮演关键角色(Zhou et al., 2023a; Zhao et al., 2022),语言智能体中自适应、情境化的回忆仍研究不足。在第 6 节中,我们建议把决策与检索原则性地整合起来,作为一个重要的未来方向。

### 4.4 推理动作(Reasoning actions)

::: en
Reasoning allows language agents to process the contents of working memory to generate new information. Unlike retrieval (which reads from long-term memory into working memory), reasoning reads from and writes to working memory. This allows the agent to summarize and distill insights about the most recent observation (Yao et al., 2022b; Peng et al., 2023), the most recent trajectory (Shinn et al., 2023), or information retrieved from long-term memory (Park et al., 2023). Reasoning can be used to support learning (by writing the results into long-term memory) or decision-making (by using the results as additional context for subsequent LLM calls).
:::

推理让语言智能体能够加工工作记忆的内容,生成新信息。与检索(从长期记忆读入工作记忆)不同,推理对工作记忆既读又写。这使智能体能够总结、提炼关于最近观察(Yao et al., 2022b; Peng et al., 2023)、最近轨迹(Shinn et al., 2023)或从长期记忆检索到的信息(Park et al., 2023)的洞见。推理可用来支持学习(把结果写入长期记忆),或支持决策(把结果用作后续 LLM 调用的额外上下文)。

### 4.5 学习动作(Learning actions)

::: en
Learning occurs by writing information to long-term memory, which includes a spectrum of diverse procedures.
:::

学习通过向长期记忆写入信息来实现,其中包含一系列多样的过程。

::: en
Updating episodic memory with experience. It is common practice for RL agents to store episodic trajectories to update a parametric policy (Blundell et al., 2016; Pritzel et al., 2017) or establish a nonparametric policy (Ecoffet et al., 2019; Tuyls et al., 2022). For language agents, added experiences in episodic memory may be retrieved later as examples and bases for reasoning or decision-making (Weston et al., 2014; Rubin et al., 2021; Park et al., 2023).
:::

**用经验更新情景记忆**。RL 智能体的常见做法是存储情节轨迹,用来更新参数化策略(Blundell et al., 2016; Pritzel et al., 2017)或建立非参数化策略(Ecoffet et al., 2019; Tuyls et al., 2022)。对语言智能体而言,新增到情景记忆中的经验日后可作为示例,以及推理或决策的依据被检索出来(Weston et al., 2014; Rubin et al., 2021; Park et al., 2023)。

::: en
Updating semantic memory with knowledge. Recent work (Shinn et al., 2023; Park et al., 2023) has applied LLMs to reason about raw experiences and store the resulting inferences in semantic memory. For example, Reflexion (Shinn et al., 2023) uses an LLM to reflect on failed episodes and stores the results (e.g., “there is no dishwasher in kitchen”) as semantic knowledge to be attached to LLM context for solving later episodes. Finally, work in robotics (Chen et al., 2023a) uses vision-language models to build a semantic map of the environment, which can later be queried to execute instructions.
:::

**用知识更新语义记忆**。近期工作(Shinn et al., 2023; Park et al., 2023)用 LLM 对原始经验做推理,并把得到的推断存入语义记忆。例如,Reflexion(Shinn et al., 2023)用 LLM 反思失败的回合,并把结果(如「厨房里没有洗碗机」)存为语义知识,附加到 LLM 上下文中以解决后续回合。最后,机器人学中的工作(Chen et al., 2023a)用视觉-语言模型构建环境的语义地图,日后可查询该地图来执行指令。

::: en
Updating LLM parameters (procedural memory). The LLM weights represent implicit procedural knowledge. These can be adjusted to an agent’s domain by fine-tuning during the agent’s lifetime. Such finetuning can be accomplished via supervised (Liu et al., 2023c; Zhang et al., 2023b) or imitation learning (Hussein et al., 2017), reinforcement learning (RL) from environment feedback (Sutton and Barto, 2018), human feedback (RLHF; Christiano et al., 2017; Ouyang et al., 2022; Nakano et al., 2021), or AI feedback (Bai et al., 2022; Liu et al., 2023f). Classic LLM self-improvement methods (Huang et al., 2022a; Zelikman et al., 2022) use an external measure such as consistency Wang et al. (2022b) to select generations to fine-tune on. In reinforcement learning settings, this can be extended to use environmental feedback instead: for example, XTX (Tuyls et al., 2022) periodically fine-tunes a small language model on high-scoring trajectories stored in episodic memory, which serves as a robust “exploitation” policy to reach exploration frontiers in the face of stochasity. Fine-tuning the agent’s LLM is a costly form of learning; thus, present studies specify learning schedules. However, as training becomes more efficient – or if agents utilize smaller subtask-specific LLMs – it may be possible to allow language agents to autonomously determine when and how to fine-tune their LLMs.
:::

**更新 LLM 参数(程序性记忆)**。LLM 权重代表隐式的程序性知识。可以在智能体生命周期内通过微调(fine-tuning),使它们适配智能体所在的领域。这种微调可通过监督学习(Liu et al., 2023c; Zhang et al., 2023b)或模仿学习(Hussein et al., 2017)、基于环境反馈的强化学习(RL)(Sutton and Barto, 2018)、人类反馈(RLHF;Christiano et al., 2017; Ouyang et al., 2022; Nakano et al., 2021)或 AI 反馈(Bai et al., 2022; Liu et al., 2023f)完成。经典的 LLM 自我改进方法(Huang et al., 2022a; Zelikman et al., 2022)用一致性等外部度量(Wang et al. (2022b))来筛选用于微调的生成结果。在强化学习设定中,这可以扩展为使用环境反馈:例如 XTX(Tuyls et al., 2022)周期性地在存储于情景记忆的高分轨迹上微调一个小语言模型,以此作为稳健的「利用」策略,在随机性面前抵达探索前沿。微调智能体的 LLM 是一种昂贵的学习方式,因此现有研究都规定了学习时间表。不过,随着训练变得更高效——或者当智能体使用更小的面向子任务的 LLM 时——或许可以让语言智能体自主决定何时以及如何微调其 LLM。

::: en
Updating agent code (procedural memory). CoALA allows agents to update their source code, thus modifying the implementation of various procedures. These can be broken down as follows: • Updating reasoning (e.g., prompt templates; Gao et al., 2020; Zhou et al., 2022b). For example, APE (Zhou et al., 2022b) infers prompt instructions from input-output examples, then uses these instructions as part of the LLM prompt to assist task solving. Such a prompt update can be seen as a form of learning to reason.
:::

**更新智能体代码(程序性记忆)**。CoALA 允许智能体更新自己的源代码,从而修改各种过程的实现。可细分如下: • 更新推理(如提示模板;Gao et al., 2020; Zhou et al., 2022b)。例如 APE(Zhou et al., 2022b)从输入-输出示例推断提示指令,再把这些指令作为 LLM 提示的一部分来辅助解题。这种提示更新可视为「学习如何推理」的一种形式。

::: en
• Updating grounding (e.g., code-based skills; Liang et al., 2023a; Ellis et al., 2021; Wang et al., 2023a). For example, Voyager (Wang et al., 2023a) maintains a curriculum library. Notably, current methods are limited to creating new code skills to interact with external environments.
:::

• 更新接地(如基于代码的技能;Liang et al., 2023a; Ellis et al., 2021; Wang et al., 2023a)。例如 Voyager(Wang et al., 2023a)维护一个课程库。值得注意的是,现有方法仅限于创建与外部环境交互的新代码技能。

::: en
• Updating retrieval. To our knowledge, these learning options are not studied in recent language agents. Retrieval is usually considered a basic action designed with some fixed implementation (e.g., BM25 or dense retrieval), but research in query/document expansion (Nogueira et al., 2019; Wang et al., 2023c; Tang et al., 2023a) or retrieval distillion (Izacard et al., 2021) may be helpful for language agents to learn better retrieval procedures.
:::

• 更新检索。据我们所知,这类学习选项尚未在近期的语言智能体中被研究。检索通常被视为实现方式固定(如 BM25 或稠密检索)的基础动作,但查询/文档扩展(Nogueira et al., 2019; Wang et al., 2023c; Tang et al., 2023a)或检索蒸馏(retrieval distillation;Izacard et al., 2021)方面的研究,或有助于语言智能体学到更好的检索过程。

::: en
• Updating learning or decision-making. Finally, it is theoretically possible for CoALA agents to learn new procedures for learning or decision-making, thus providing significant adaptability. In general, however, updates to these procedures are risky both for the agent’s functionality and alignment. At present, we are not aware of any language agents that implement this form of learning; we discuss such possibilities more in Section 6.
:::

• 更新学习或决策。最后,从理论上讲,CoALA 智能体可以学习新的学习过程或决策过程,从而获得显著的自适应能力。但一般而言,对这两类过程的更新无论对智能体的功能还是对齐都有风险。目前我们尚不知道有任何语言智能体实现了这种学习形式;我们将在第 6 节进一步讨论这种可能性。

::: en
While RL agents usually fix one way of learning (e.g., Q-learning, PPO, or A3C) and learn by updating model parameters, language agents can select from a diversity of learning procedures. This allows them to learn rapidly by storing task-relevant language (cheaper and quicker than parameter updates), and leverage multiple forms of learning to compound their self-improvement (e.g., Generative Agents discussed in Section 5).
:::

RL 智能体通常固定一种学习方式(如 Q-learning、PPO 或 A3C),通过更新模型参数来学习;语言智能体则可以从多样的学习过程中选择。这使它们能通过存储任务相关的语言来快速学习(比参数更新更便宜、更快),并利用多种学习形式叠加自我改进(如第 5 节讨论的 Generative Agents)。

::: en
Finally, while our discussion has mostly focused on adding to memory, modifying and deleting (a case of “unlearning”) are understudied in recent language agents. We address these areas more in Section 6.
:::

最后,虽然我们的讨论大多聚焦于向记忆添加信息,但修改与删除(「遗忘(unlearning)」的一种情形)在近期语言智能体中研究不足。我们在第 6 节进一步讨论这些方面。

### 4.6 决策(Decision making)

::: en
With various actions (grounding, learning, reasoning, retrieval) in the action space, how should a language agent choose which action to apply? This is handled by the decision-making procedure, which is effectively the top-level or “main” agent program. CoALA structures this top-level program into decision cycles (Figure 4B) which yield an external grounding action (Section 4.2) or internal learning action (Section 4.5). In each cycle, program code defines a sequence of reasoning and retrieval actions to propose and evaluate alternatives (planning stage), then executes the selected action (execution stage) – then the cycle loops again.
:::

动作空间中有了各种动作(接地、学习、推理、检索),语言智能体应如何选择施加哪个动作?这由决策过程处理——它实际上就是顶层的「main」智能体程序。CoALA 把这个顶层程序组织为一个个决策周期(图 4B),每个周期产出一个外部接地动作(第 4.2 节)或内部学习动作(第 4.5 节)。每个周期中,程序代码定义一系列推理与检索动作来提议并评估备选方案(规划阶段),然后执行选定的动作(执行阶段)——随后循环再次开始。

::: en
Planning stage. During planning, reasoning and retrieval can be flexibly applied to propose, evaluate, and select actions, and these sub-stages could interleave or iterate to build up multi-step simulations (Tamari et al., 2020) before taking an external action (Yao et al., 2023; Hao et al., 2023). It also enables agents to iteratively improve candidate solutions – for example, by using the LLM to simulate them, identifying defects, and proposing modifications that address those defects (Kirk et al., 2023; Shinn et al., 2023).
:::

**规划阶段**。规划期间,推理与检索可以灵活地用于提议、评估与选择动作;这些子阶段可以交错或迭代,在施加外部动作之前构建多步模拟(Tamari et al., 2020)(Yao et al., 2023; Hao et al., 2023)。它还使智能体能迭代改进候选方案——例如用 LLM 模拟候选方案、识别缺陷、并提出解决这些缺陷的修改(Kirk et al., 2023; Shinn et al., 2023)。

::: en
• Proposal. The proposal sub-stage generates one or more action candidates. The usual approach is to use reasoning (and optionally retrieval) to sample one (Huang et al., 2022c) or more (Chen et al., 2021; Wang et al., 2022b) external grounding actions from the LLM. For simple domains with limited actions, the proposal stage might simply include all actions (e.g., SayCan in Section 5). More sophisticated agents use if-else or while-if code structures (Wang et al., 2023a; Park et al., 2023); while agents deployed in well-defined domains may utilize structured simulators (Haslum et al., 2019) to generate plausible rollouts (Liu et al., 2023a; Dagan et al., 2023).
:::

• **提议**。提议子阶段生成一个或多个候选动作。通常做法是用推理(及可选的检索)从 LLM 中采样一个(Huang et al., 2022c)或多个(Chen et al., 2021; Wang et al., 2022b)外部接地动作。对动作有限的简单领域,提议阶段可以简单地包含所有动作(如第 5 节的 SayCan)。更复杂的智能体使用 if-else 或 while-if 代码结构(Wang et al., 2023a; Park et al., 2023);部署在明确定义领域的智能体则可利用结构化模拟器(Haslum et al., 2019)生成可信的 rollout(Liu et al., 2023a; Dagan et al., 2023)。

::: en
• Evaluation. If multiple actions are proposed, the evaluation sub-stage assigns a value to each.
:::

• **评估**。如果提议了多个动作,评估子阶段为每个动作赋一个值。

::: en
This may use heuristic rules, LLM (perplexity) values (Ahn et al., 2022), learned values (Yao et al., 2020), LLM reasoning (Yao et al., 2023; Hao et al., 2023), or some combination. Particularly, LLM reasoning can help evaluate actions by internally simulating their grounding feedback from the external world (Hao et al., 2023; Yang et al., 2023).
:::

这可以使用启发式规则、LLM(困惑度)值(Ahn et al., 2022)、学习到的值(Yao et al., 2020)、LLM 推理(Yao et al., 2023; Hao et al., 2023)或某种组合。特别地,LLM 推理可以通过在内部模拟动作接地后来自外部世界的反馈,来帮助评估动作(Hao et al., 2023; Yang et al., 2023)。 (**表 2**:近期一些语言智能体在 CoALA 框架下的归类。表中列出 SayCan(Ahn et al., 2022)、Voyager(Wang et al., 2023a)、Generative Agents(Park et al., 2023)与 Tree of Thoughts(Yao et al., 2023)四种智能体的长期记忆类型、接地类型、内部动作与决策过程,具体取值请见原 PDF。表内脚注 ¶:所有智能体都包含一些程序性记忆(智能体代码与 LLM 权重),因此表中只列出可写的程序性记忆;脚注 ‖:特殊的数字接地,唯一的外部动作是提交最终答案。)

::: en
• Selection. Given a set of actions and their values, the selection step either selects one to execute or rejects them and loops back to the proposal step. Depending on the form of action values, selection may occur via argmax, softmax, or an alternative such as majority vote (Wang et al., 2022b).
:::

• **选择**。给定动作集及其值,选择步骤要么选出其中一个执行,要么拒绝它们并循环回到提议步骤。依据动作值的形式,选择可通过 argmax、softmax 或多数投票(Wang et al., 2022b)等替代方式进行。

::: en
Execution. The selected action is applied by executing the relevant procedures from the agent’s source code. Depending on the agent implementation, this might be an external grounding action (e.g., an API call; Section 4.2) or an internal learning action (e.g., a write to episodic memory; Section 4.5). An observation can be made from the environment, providing feedback from the agent’s action, and the cycle loops again.
:::

**执行**。选定的动作通过执行智能体源代码中的相关过程来施加。取决于智能体的实现,这可能是外部接地动作(如一次 API 调用;第 4.2 节),或内部学习动作(如向情景记忆的一次写入;第 4.5 节)。随后可以从环境做出一次观察,提供关于智能体动作的反馈,循环再次开始。

::: en
Empirically, many early language agents simply use LLMs to propose an action (Schick et al., 2023), a sequence of actions (Huang et al., 2022b), or evaluate a fixed set of actions (Ahn et al., 2022) without intermediate reasoning or retrieval. Followup work (Yao et al., 2022b; Shinn et al., 2023; Xu et al., 2023b; Lin et al., 2023; Wang et al., 2023a; Park et al., 2023) has exploited intermediate reasoning and retrieval to analyze the situation, make and maintain action plans, refine the previous action given the environmental feedback, and leveraged a more complex procedure to propose a single action. Most recently, research has started to investigate more complex decision-making employing iterative proposal and evaluation to consider multiple actions. These procedures are modeled after classical planning algorithms: for example, Tree of Thoughts (Yao et al., 2023) and RAP (Hao et al., 2023) use LLMs to implement BFS/DFS and Monte Carlo Tree Search (MCTS; Browne et al., 2012) respectively. LLMs are used to generate proposals (i.e., to simulate rollouts conditioned on an action) and evaluate them (i.e., to value the outcome of the proposed action).
:::

从经验上看,许多早期语言智能体只是用 LLM 提议一个动作(Schick et al., 2023)、一个动作序列(Huang et al., 2022b),或评估一组固定的动作(Ahn et al., 2022),没有中间推理或检索。后续工作(Yao et al., 2022b; Shinn et al., 2023; Xu et al., 2023b; Lin et al., 2023; Wang et al., 2023a; Park et al., 2023)利用中间推理与检索来分析形势、制定并维护行动计划、依据环境反馈修正上一个动作,并用更复杂的过程来提议单个动作。最近,研究开始探索更复杂的决策方式,采用迭代式的提议与评估来考量多个动作。这些过程仿照经典规划算法建模:例如 Tree of Thoughts(Yao et al., 2023)与 RAP(Hao et al., 2023)分别用 LLM 实现广度/深度优先搜索(BFS/DFS)与蒙特卡洛树搜索(MCTS;Browne et al., 2012)。LLM 被用来生成提议(即以某个动作为条件模拟 rollout)并评估它们(即为提议动作的结果赋值)。

### 5 案例研究(Case Studies)

::: en
With variations and ablations of the memory modules, action space, and decision-making procedures, CoALA can express a wide spectrum of language agents. Table 2 lists some popular recent methods across diverse domains — from Minecraft to robotics, from pure reasoning to social simulacra. CoALA helps characterize their internal mechanisms and reveal their similarities and differences in a simple and structured way.
:::

通过对记忆模块、动作空间与决策过程做各种变化与消融,CoALA 可以表达谱系广泛的语言智能体。表 2 列出了一些流行的近期方法,横跨从 Minecraft 到机器人、从纯推理到社会拟像的多样领域。CoALA 以简单而结构化的方式帮助刻画它们的内部机制,并揭示其异同。

::: en
SayCan (Ahn et al., 2022) grounds a language model to robotic interactions in a kitchen to satisfy user commands (e.g., “I just worked out, can you bring me a drink and a snack to recover?”). Its long-term memory is procedural only (an LLM and a learned value function). The action space is external only – a fixed set of 551 grounding skills (e.g., “find the apple”, “go to the table”), with no internal actions of reasoning, retrieval, or learning. During decision-making, SayCan evaluates each action using a combination of LLM and learned values, which balance a skill’s usefulness and groundedness. SayCan therefore employs the LLM (in conjunction with the learned value function) as a single-step planner.
:::

SayCan(Ahn et al., 2022)把语言模型接地到厨房中的机器人交互,以满足用户指令(如「我刚锻炼完,能给我拿点喝的和小吃恢复一下吗?」)。它的长期记忆只有程序性记忆(一个 LLM 和一个学习到的值函数)。其动作空间只有外部动作——551 个固定的接地技能(如「找到苹果」「走到桌边」),没有推理、检索或学习等内部动作。决策时,SayCan 用 LLM 值与学习值的组合来评估每个动作,在技能的有用性与可接地性之间取得平衡。因此,SayCan 把 LLM(连同学习到的值函数)用作单步规划器。

::: en
ReAct (Yao et al., 2022b) is a language agent grounded to various digital environments (e.g., Wikipedia API, text game, website). Like SayCan, it lacks semantic or episodic memory and therefore has no retrieval or learning actions. Its action space consists of (internal) reasoning and (external) grounding. Its decision cycle is fixed to use a single reasoning action to analyze the situation and (re)make action plans, then generates a grounding action without evaluation or selection stages. ReAct can be considered the simplest language agent that leverages both internal and external actions, and is the initial work that demonstrates their synergizing effects: reasoning helps guide acting, while acting provides environmental feedback to support reasoning.
:::

ReAct(Yao et al., 2022b)是接地到各种数字环境(如 Wikipedia API、文字游戏、网站)的语言智能体。与 SayCan 一样,它没有语义或情景记忆,因此没有检索或学习动作。其动作空间由(内部)推理与(外部)接地构成。其决策周期固定为:用一个推理动作分析形势并(重)制行动计划,然后生成一个接地动作,没有评估或选择阶段。ReAct 可视为同时利用内部与外部动作的最简单语言智能体,也是首个展示二者协同效应的工作:推理帮助引导行动,行动提供环境反馈以支持推理。

::: en
Voyager (Wang et al., 2023a) is a language agent grounded to the Minecraft API. Unlike SayCan, which grounds to perception via the learned value function, Voyager’s grounding is text-only. It has a long-term procedural memory that stores a library of code-based grounding procedures a.k.a. skills (e.g., “combatZombie”, “craftStoneSword”). This library is hierarchical: complex skills can use simpler skills as sub-procedures (e.g., “combatZombie” may call “craftStoneSword” if no sword is in inventory). Most impressively, its action space has all four kinds of actions: grounding, reasoning, retrieval, and learning (by adding new grounding procedures). During a decision cycle, Voyager first reasons to propose a new task objective if it is missing in the working memory, then reasons to propose a code-based grounding procedure to solve the task. In the next decision cycle, Voyager reasons over the environmental feedback to determine task completion. If successful, Voyager selects a learning action adding the grounding procedure to procedural memory; otherwise, it uses reasoning to refine the code and re-executes it. The importance of long-term memory and procedural learning is empirically verified by comparing to baselines like ReAct and AutoGPT and ablations without the procedural memory. Voyager is shown to better explore areas, master the tech tree, and zero-shot generalize to unseen tasks.
:::

Voyager(Wang et al., 2023a)是接地到 Minecraft API 的语言智能体。与通过学习到的值函数接地到感知的 SayCan 不同,Voyager 的接地是纯文本的。它拥有长期程序性记忆,存储基于代码的接地过程库,亦称技能(如「combatZombie」「craftStoneSword」)。该库是层级化的:复杂技能可以把更简单的技能用作子过程(如背包里没有剑时,「combatZombie」可以调用「craftStoneSword」)。最令人印象深刻的是,其动作空间包含全部四类动作:接地、推理、检索与学习(通过添加新的接地过程)。在一个决策周期中,Voyager 首先在工作记忆缺失任务目标时用推理提出一个新任务目标,然后推理提出一个基于代码的接地过程来解决该任务。在下一个决策周期中,Voyager 对环境反馈进行推理,判断任务是否完成:若成功,Voyager 选择学习动作,把该接地过程加入程序性记忆;否则,它用推理修正代码并重新执行。通过与 ReAct、AutoGPT 等基线以及去掉程序性记忆的消融版本对比,长期记忆与程序性学习的重要性得到实证验证:Voyager 被证明能更好地探索区域、掌握科技树,并零样本泛化到未见过的任务。

::: en
Generative Agents (Park et al., 2023) are language agents grounded to a sandbox game affording interaction with the environment and other agents. Its action space also has all four kinds of actions: grounding, reasoning, retrieval, and learning. Each agent has a long-term episodic memory that stores events in a list. These agents use retrieval and reasoning to generate reflections on their episodic memory (e.g., “I like to ski now.”) which are then written to long-term semantic memory. During decision-making, it retrieves relevant reflections from semantic memory, then reasons to make a high-level plan of the day. While executing the plan, the agent receives a stream of grounding observations; it can reason over these to maintain or adjust the plan.
:::

Generative Agents(Park et al., 2023)是接地到一个沙盒游戏的语言智能体,该游戏支持与环境及其他智能体交互。其动作空间同样包含全部四类动作:接地、推理、检索与学习。每个智能体拥有长期情景记忆,以列表形式存储事件。这些智能体用检索与推理对情景记忆生成反思(如「我现在喜欢滑雪了。」),然后写入长期语义记忆。决策时,它从语义记忆中检索相关反思,然后推理制定当天的高层计划。执行计划时,智能体接收持续的接地观察流;它可以对这些观察进行推理,以维持或调整计划。

::: en
Tree of Thoughts (ToT) (Yao et al., 2023) can be seen as a special kind of language agent with only one external action: submitting a final solution to a reasoning problem (game of 24, creative writing, crosswords puzzle). It has no long-term memory, and only reasoning in its internal action space, but differs from all previous agents in its deliberate decision-making. During planning, ToT iteratively proposes, evaluates, and selects “thoughts” (reasoning actions) based on LLM reasoning, and maintains them via a tree search algorithm to enable global exploration as well as local backtrack and foresight.
:::

Tree of Thoughts(ToT)(Yao et al., 2023)可视为一种特殊的语言智能体:它只有一个外部动作——为某个推理问题(24 点游戏、创意写作、填字谜)提交最终解答。它没有长期记忆,内部动作空间里只有推理,但在深思式决策上不同于之前所有智能体。规划期间,ToT 基于 LLM 推理迭代地提议、评估与选择「想法」(推理动作),并用树搜索算法维护它们,从而实现全局探索以及局部回溯与前瞻。

### 6 可行的洞见(Actionable Insights)

::: en
Compared to some recent empirical surveys around language agents (Mialon et al., 2023; Weng, 2023; Wang et al., 2023b), CoALA offers a theoretical framework grounded in the well-established research of cognitive architectures. This leads to a unique and complementary set of actionable insights.
:::

与近期一些关于语言智能体的实证综述(Mialon et al., 2023; Weng, 2023; Wang et al., 2023b)相比,CoALA 提供的是一个植根于认知架构成熟研究的理论框架,由此带来一组独特且互补的可行洞见。

::: en
Modular agents: thinking beyond monoliths. Perhaps our most important suggestion is that agents should be structured and modular. Practically, just as standardized software is used across robotics platforms (Quigley, 2009; Macenski et al., 2022), a framework for language agents would consolidate technical investment and improve compatibility.
:::

**模块化智能体:超越单体**。也许我们最重要的建议是:智能体应当结构化、模块化。实践上,正如标准化软件被各机器人平台共用(Quigley, 2009; Macenski et al., 2022),一个语言智能体框架将能整合技术投资并改善兼容性。

::: en
• In academic research, standardized terms allow conceptual comparisons across works (Table 2), and open-source implementations would further facilitate modular plug-and-play and re-use. For example, the theoretical framework of Markov Decision Processes (Puterman, 2014) provides a standardized set of concepts and terminology (e.g., state, action, reward, transition) for reinforcement learning (Sutton and Barto, 2018). Correspondingly, empirical frameworks like OpenAI Gym (Brockman et al., 2016) provided standardized abstractions (e.g., obs, reward, done, info = env.step(action)) that facilitate empirical RL work. Thus, it would be timely and impactful to also implement useful abstractions (e.g., Memory, Action, Agent classes) for language agents, and cast simpler agents into such an empirical CoALA framework as examples for building more complex agents.
:::

• 在学术研究中,标准化术语让各工作之间可以作概念层面的比较(表 2),开源实现将进一步促进模块化即插即用与复用。例如,马尔可夫决策过程的理论框架(Puterman, 2014)为强化学习(Sutton and Barto, 2018)提供了一套标准化的概念与术语(如状态、动作、奖励、转移);相应地,OpenAI Gym(Brockman et al., 2016)这类实证框架提供了标准化的抽象(如 obs, reward, done, info = env.step(action)),便利了实证 RL 研究。因此,现在也为语言智能体实现有用的抽象(如 Memory、Action、Agent 类),并把较简单的智能体改写进这样一个实证化的 CoALA 框架、作为构建更复杂智能体的示例,正当其时且有影响力。

::: en
• In industry applications, maintaining a single company-wide “language agent library” would reduce technical debt (Sculley et al., 2014; Lwakatare et al., 2020) by facilitating testing and component re-use across individual agent deployments. It could also standardize the customer experience: rather than interacting with a hodgepodge of language agents developed by individual teams, end users would experience a context-specific instantiation of the same base agent.
:::

• 在产业应用中,维护一个全公司统一的「语言智能体库」可以减少技术债(Sculley et al., 2014; Lwakatare et al., 2020),因为它便于在各个智能体部署之间进行测试与组件复用。它还能把客户体验标准化:最终用户面对的将不再是各团队开发的语言智能体大杂烩,而是同一个基础智能体在特定情境下的实例化。

::: en
• LLMs vs. code in agent design. CoALA agents possess two forms of procedural memory: agent code (deterministic rules) and LLM parameters (a large, stochastic production system). Agent code is interpretable and extensible, but often brittle in face of stochasticity and limited to address situations the designer anticipates. In contrast, LLM parameters are hard to interpret, but offer significant zero-shot flexibility in new contexts (Huang et al., 2022b). CoALA thus suggests using code sparingly to implement generic algorithms that complement LLM limitations, e.g., implementing tree search to mitigate myopia induced by autoregressive generation (Yao et al., 2023; Hao et al., 2023).
:::

• **智能体设计中的 LLM 与代码**。CoALA 智能体拥有两种形式的程序性记忆:智能体代码(确定性规则)与 LLM 参数(一个庞大的随机产生式系统)。代码可解释、可扩展,但在随机性面前往往脆弱,且只能应对设计者预见到的情形。相反,LLM 参数难以解释,但在新情境中提供显著的零样本灵活性(Huang et al., 2022b)。因此 CoALA 建议谨慎地使用代码,用它来实现弥补 LLM 局限的通用算法,例如实现树搜索以缓解自回归生成带来的短视(Yao et al., 2023; Hao et al., 2023)。

::: en
Agent design: thinking beyond simple reasoning. CoALA defines agents over three distinct concepts: (i) internal memory, (ii) a set of possible internal and external actions, and (iii) a decision making procedure over those actions. Using CoALA to develop an application-specific agent consists of specifying implementations for each of these components in turn. We assume that the agent’s environment and external action space are given, and show how CoALA can be used to determine an appropriate high-level architecture. For example, we can imagine designing a personalized retail assistant (Yao et al., 2022a) that helps users find relevant items based on their queries and purchasing history. In this case, the external actions would consist of dialogue or returning search results to the user.
:::

**智能体设计:超越简单推理**。CoALA 用三个不同的概念定义智能体:(i) 内部记忆;(ii) 一组可能的内部与外部动作;(iii) 在这些动作之上的决策过程。用 CoALA 开发面向具体应用的智能体,就是依次为每个组件确定实现。我们假定智能体的环境与外部动作空间已给定,并展示如何用 CoALA 确定合适的高层架构。例如,设想设计一个个性化零售助手(Yao et al., 2022a),它依据用户的查询与购买历史,帮助用户找到相关商品。此例中,外部动作将包括对话或向用户返回搜索结果。

::: en
• Determine what memory modules are necessary. In our retail assistant example, it would be helpful for the agent to have semantic memory containing the set of items for sale, as well as episodic memory about each customer’s previous purchases and interactions. It will need procedural memory defining functions to query these datastores, as well as working memory to track the dialogue state.
:::

• 确定需要哪些记忆模块。在零售助手的例子中,智能体最好拥有包含在售商品集合的语义记忆,以及关于每位顾客既往购买与交互的情景记忆;它还需要定义查询这些数据存储的函数的程序性记忆,以及跟踪对话状态的工作记忆。

::: en
• Define the agent’s internal action space. This consists primarily of defining read and write access to each of the agent’s memory modules. In our example, the agent should have read and write access to episodic memory (so it can store new interactions with customers), but read-only access to semantic and procedural memory (since it should not update the inventory or its own code).
:::

• 定义智能体的内部动作空间。这主要是定义对每个记忆模块的读写权限。在我们的例子中,智能体应对情景记忆有读写权限(以便存储与顾客的新交互),而对语义记忆与程序性记忆只有只读权限(因为它不应更新库存或自己的代码)。

::: en
• Define the decision-making procedure. This step specifies how reasoning and retrieval actions are taken in order to choose an external or learning action. In general, this requires a tradeoff between performance and generalization: more complex procedures can better fit to a particular problem (e.g., Voyager (Wang et al., 2023a) for Minecraft) while simpler ones are more domain-agnostic and generalizable (e.g., ReAct (Yao et al., 2022b)). For our retail assistant, we may want to encourage retrieval of episodic memory of interactions with a user to provide a prior over their search intent, as well as an explicit evaluation step reasoning about whether a particular set of search results will satisfy that intent. We can simplify the decision procedure by deferring learning to the end of the interaction (Shinn et al., 2023; Park et al., 2023), summarizing the episode prior to storing it in episodic memory.
:::

• 定义决策过程。这一步规定如何施加推理与检索动作,以选定一个外部动作或学习动作。一般而言,这需要在性能与泛化之间权衡:更复杂的过程能更好地拟合特定问题(如面向 Minecraft 的 Voyager(Wang et al., 2023a)),更简单的过程则更不依赖领域、更易泛化(如 ReAct(Yao et al., 2022b))。对我们的零售助手,我们可能希望鼓励检索与该用户交互的情景记忆,以形成对其搜索意图的先验;并加入一个显式的评估步骤,推理某组搜索结果能否满足该意图。我们可以把学习推迟到交互结束时进行(Shinn et al., 2023; Park et al., 2023),在存入情景记忆前先总结整个回合,从而简化决策过程。

::: en
Structured reasoning: thinking beyond prompt engineering. Early work on prompt engineering manipulated the LLM’s input and output via low-level string operations. CoALA suggests a more structured reasoning procedure to update working memory variables.
:::

**结构化推理:超越提示工程**。早期的提示工程通过底层字符串操作来操纵 LLM 的输入与输出。CoALA 建议用更结构化的推理过程来更新工作记忆变量。

::: en
• Prompting frameworks like LangChain (LangChain, 2022) and LlamaIndex (LlamaIndex, 2023) can be used to define higher-level sequences of reasoning steps, reducing the burden of reasoning per LLM call and the low-level prompt crafting efforts. Structural output parsing solutions such as Guidance (Guidance, 2023) and OpenAI function calling (OpenAI, 2023b) can help update working memory variables. Defining and building good working memory modules will also be an important direction of future research. Such modules may be especially important for industry solutions where LLM reasoning needs to seamlessly integrate with large-scale code infrastructure.
:::

• LangChain(LangChain, 2022)与 LlamaIndex(LlamaIndex, 2023)等提示框架可用于定义更高层次的推理步骤序列,减轻每次 LLM 调用的推理负担与底层的提示编写工作。Guidance(Guidance, 2023)与 OpenAI 函数调用(OpenAI, 2023b)等结构化输出解析方案可以帮助更新工作记忆变量。定义并构建好的工作记忆模块也将是未来研究的重要方向;对 LLM 推理需要与大规模代码基础设施无缝集成的产业方案而言,这类模块可能尤为重要。

::: en
• Reasoning usecases in agents can inform and reshape LLM training in terms of the types (e.g., reasoning for self-evaluation, reflection, action generation, etc.) and formats (e.g., CoT (Wei et al., 2022b), ReAct (Yao et al., 2022b), Reflexion (Shinn et al., 2023)) of training instances. By default, existing LLMs are trained and optimized for NLP tasks, but agent applications have explored new modes of LLM reasoning (e.g., self-evaluation) that have proven broadly useful. LLMs trained or finetuned towards these capabilities will more likely be the backbones of future agents.
:::

• 智能体中的推理用例可以从类型(如用于自我评估、反思、动作生成的推理)与格式(如 CoT(Wei et al., 2022b)、ReAct(Yao et al., 2022b)、Reflexion(Shinn et al., 2023))两方面,为 LLM 训练提供信息并重塑训练实例的构成。默认情况下,现有 LLM 为 NLP 任务而训练与优化,但智能体应用已经探索出新的 LLM 推理模式(如自我评估),并被证明具有广泛用途。面向这些能力训练或微调的 LLM,更可能成为未来智能体的骨干。

::: en
Long-term memory: thinking beyond retrieval augmentation. While traditional retrieval-augmented language models (Guu et al., 2020; Lewis et al., 2020; Borgeaud et al., 2022) only read from human-written corpora, memory-augmented language agents can both read and write self-generated content autonomously. This opens up numerous possibilities for efficient lifelong learning.
:::

**长期记忆:超越检索增强**。传统的检索增强语言模型(Guu et al., 2020; Lewis et al., 2020; Borgeaud et al., 2022)只从人类撰写的语料中读取;而记忆增强的语言智能体可以自主地读写自生成的内容。这为高效的终身学习开辟了诸多可能。

::: en
• Combining existing human knowledge with new experience and skills can help agents bootstrap to learn efficiently. For example, a code-writing agent could be endowed with semantic programming knowledge in the form of manuals or textbooks. It could then generate its own episodic knowledge from experience; reflect on these experiences to generate new semantic knowledge; and gradually create procedural knowledge in the form of a code library storing useful methods.
:::

• 把已有的人类知识与新的经验、技能相结合,可以帮助智能体自举、高效地学习。例如,一个写代码的智能体可以被赋予以手册或教科书形式存在的语义编程知识;随后从经验中生成自己的情景知识;反思这些经验以生成新的语义知识;并逐渐以存储有用方法的代码库的形式创建程序性知识。

::: en
• Integrating retrieval and reasoning can help to better ground planning. Recent computational psychological models implicate an integrated process of memory recall and decision-making (Zhou et al., 2023a; Zhao et al., 2022) – suggesting that adaptive mechanisms interleaving memory search and forward simulation will allow agents to make the most of their knowledge.
:::

• 整合检索与推理可以更好地为规划提供依据。近期的计算心理学模型表明,记忆召回与决策是一个整合的过程(Zhou et al., 2023a; Zhao et al., 2022)——这提示,让记忆搜索与前向模拟交错进行的自适应机制,将使智能体充分利用其知识。

::: en
Learning: thinking beyond in-context learning or finetuning. CoALA’s definition of “learning” encompasses these methods, but extends further to storing new experience or knowledge, or writing new agent code (Section 4.5). Important future directions include: • Meta-learning by modifying agent code would allow agents to learn more effectively. For example, learning better retrieval procedures could enable agents to make better use of their experience. Recent expansion-based techniques (Nogueira et al., 2019; Wang et al., 2023c; Tang et al., 2023a) could allow agents to reason about when certain knowledge would be useful, and store this as metadata to facilitate later recall. These forms of meta-learning would enable agents to go beyond human-written code, yet are understudied due to their difficulty and risk.
:::

**学习:超越上下文内学习或微调**。CoALA 对「学习」的定义涵盖这些方法,但更进一步,还包括存储新经验或新知识、或编写新的智能体代码(第 4.5 节)。重要的未来方向包括: • 通过修改智能体代码进行元学习,能让智能体更有效地学习。例如,学到更好的检索过程可以让智能体更好地利用其经验。近期的扩展类技术(Nogueira et al., 2019; Wang et al., 2023c; Tang et al., 2023a)可以让智能体推理「某些知识何时会有用」,并把这一点存为元数据以便日后回忆。这些元学习形式能让智能体超越人类编写的代码,但因难度与风险而研究不足。

::: en
• New forms of learning (and unlearning) could include fine-tuning smaller models for specific reasoning sub-tasks (Zelikman et al., 2022; Huang et al., 2022a; Ahn et al., 2022), deleting unneeded memory items for “unlearning” (Nguyen et al., 2022c), and studying the interaction effects between multiple forms of learning (Tuyls et al., 2022; Park et al., 2023; Xie et al., 2023; Khattab et al., 2022).
:::

• 新的学习(与遗忘)形式可以包括:为特定推理子任务微调更小的模型(Zelikman et al., 2022; Huang et al., 2022a; Ahn et al., 2022);删除不需要的记忆条目以实现「遗忘」(Nguyen et al., 2022c);以及研究多种学习形式之间的交互效应(Tuyls et al., 2022; Park et al., 2023; Xie et al., 2023; Khattab et al., 2022)。

::: en
Action space: thinking beyond external tools or actions. Although “action space” is a standard term in reinforcement learning, it has been used sparingly with language agents. CoALA argues for defining a clear and task-suitable action space with both internal (reasoning, retrieval, learning) and external (grounding) actions, which will help systematize and inform the agent design.
:::

**动作空间:超越外部工具或动作**。虽然「动作空间」是强化学习中的标准术语,但它在语言智能体中一直用得很少。CoALA 主张定义清晰且适合任务的动作空间,同时包含内部(推理、检索、学习)与外部(接地)动作,这将有助于把智能体设计系统化并为之提供指导。

::: en
• Size of the action space. More capable agents (e.g., Voyager, Generative Agents) have larger action spaces – which in turn means they face a more complex decision-making problem. As a result, these agents rely on more customized or hand-crafted decision procedures. The tradeoff of the action space vs. decision-making complexities is a basic problem to be considered before agent development, and taking the minimal action space necessary to solve a given task might be preferred.
:::

• 动作空间的规模。能力更强的智能体(如 Voyager、Generative Agents)拥有更大的动作空间——这反过来意味着它们面临更复杂的决策问题。因此,这些智能体依赖更定制化或手工设计的决策过程。动作空间与决策复杂度之间的权衡,是开发智能体之前要考虑的基本问题;为解决给定任务而取最小的必要动作空间,也许是更可取的做法。

::: en
• Safety of the action space. Some parts of the action space are inherently riskier. “Learning” actions (especially procedural deletion and modification) could cause internal harm, while “grounding” actions (e.g., “rm” in bash terminal, harmful speech in human dialog, holding a knife in physical environments) could cause external harm. Today, safety measures are typically task-specific heuristics (e.g., remove “os” operations in Python (Chen et al., 2021), filter keywords in dialog (Chowdhery et al., 2022; Driess et al., 2023), limit robots to controlled environments (Ahn et al., 2022)). However, as agents are grounded to more complex environments with richer internal mechanisms, it may be necessary to specify and ablate the agent’s action space for worst-case scenario prediction and prevention (Yao and Narasimhan, 2023).
:::

• 动作空间的安全性。动作空间的某些部分天然更具风险。「学习」动作(尤其是程序性记忆的删除与修改)可能造成内部损害;「接地」动作(如 bash 终端里的「rm」、人际对话中的有害言论、物理环境中手持刀具)可能造成外部损害。如今,安全措施通常是任务特定的启发式(如在 Python 中移除「os」操作(Chen et al., 2021)、在对话中过滤关键词(Chowdhery et al., 2022; Driess et al., 2023)、把机器人限制在受控环境中(Ahn et al., 2022))。然而,随着智能体接地到更复杂、内部机制更丰富的环境,可能有必要明确规定并消融智能体的动作空间,以预测和防范最坏情形(Yao and Narasimhan, 2023)。

::: en
Decision making: thinking beyond action generation. We believe one of the most exciting future directions for language agents is decision-making: as detailed in Section 4.6, most works are still confined to proposing (or directly generating) a single action. Present agents have just scratched the surface of more deliberate, propose-evaluate-select decision-making procedures.
:::

**决策:超越动作生成**。我们认为,语言智能体最激动人心的未来方向之一是决策:如第 4.6 节所述,大多数工作仍局限于提议(或直接生成)单个动作。现有智能体对更深思的「提议-评估-选择」式决策过程仅触及皮毛。

::: en
• Mixing language-based reasoning and code-based planning may offer the best of both worlds. Existing approaches either plan directly in natural language (Huang et al., 2022c; Ahn et al., 2022) or use LLMs to translate from natural language to structured world models (Wong et al., 2023; Liu et al., 2023a; Zhang et al., 2023a; Li et al., 2023a; Guan et al., 2023; Silver et al., 2022; 2023). Future work could integrate these: just as Soar incorporates a simulator for physical reasoning (Laird, 2022), agents may write and execute simulation code on the fly to evaluate the consequences of plans. See Section 7 for more discussion.
:::

• 混合基于语言的推理与基于代码的规划,或许能兼得两者之长。现有方法要么直接用自然语言规划(Huang et al., 2022c; Ahn et al., 2022),要么用 LLM 把自然语言翻译成结构化的世界模型(Wong et al., 2023; Liu et al., 2023a; Zhang et al., 2023a; Li et al., 2023a; Guan et al., 2023; Silver et al., 2022; 2023)。未来工作可以整合二者:正如 Soar 为物理推理引入模拟器(Laird, 2022),智能体可以即时编写并执行模拟代码,来评估计划的后果。更多讨论见第 7 节。

::: en
• Extending deliberative reasoning to real-world settings. Initial works have implemented classical planning and tree search (Yao et al., 2023; Hao et al., 2023; Liu et al., 2023a; Dagan et al., 2023), using toy tasks such as game of 24 or block building. Extending these schemes to more complicated tasks with grounding (Qin et al., 2023) and long-term memory is an exciting direction.
:::

• 把深思式推理扩展到真实世界场景。初步工作已在 24 点游戏、搭积木等玩具任务上实现了经典规划与树搜索(Yao et al., 2023; Hao et al., 2023; Liu et al., 2023a; Dagan et al., 2023)。把这些方案扩展到带接地(Qin et al., 2023)与长期记忆的更复杂任务,是一个激动人心的方向。

::: en
• Metareasoning to improve efficiency. LLM calls are both slow and computationally intensive. Using LLMs for decision-making entails a balance between their computational cost and the utility of the resulting improved plan. Most LLM reasoning methods fix a search budget by specifying a depth of reasoning (Yao et al., 2023), but humans appear to adaptively allocate computation (Russek et al., 2022; Lieder and Griffiths, 2020; Callaway et al., 2022; Gershman et al., 2015). Future work should develop mechanisms to estimate the utility of planning (Laidlaw et al., 2023) and modify the decision procedure accordingly, either via amortization (fine-tuning the LLM based on the results of previous actions, e.g. Nguyen, 2023; Hamrick et al., 2019), routing among several decision sub-procedures (e.g., ReAct (Yao et al., 2022b) investigated backing off to CoT (Wei et al., 2022b) and vice versa), or updates to the decision-making procedure.
:::

• **元推理提升效率**。LLM 调用既慢又耗算力。用 LLM 做决策,需要在计算成本与所得改进计划的效用之间取得平衡。大多数 LLM 推理方法通过指定推理深度来固定搜索预算(Yao et al., 2023),但人类似乎会自适应地分配计算(Russek et al., 2022; Lieder and Griffiths, 2020; Callaway et al., 2022; Gershman et al., 2015)。未来工作应开发估算规划效用的机制(Laidlaw et al., 2023),并相应调整决策过程:或通过摊销(amortization,依据先前动作的结果微调 LLM,如 Nguyen, 2023; Hamrick et al., 2019),或在多个决策子过程之间路由(如 ReAct(Yao et al., 2022b)研究了回退到 CoT(Wei et al., 2022b)及反向切换),或直接更新决策过程。

::: en
• Calibration and alignment. More complex decision-making is currently bottlenecked by issues such as over-confidence and miscalibration (Jiang et al., 2021; Braverman et al., 2020; Chen et al., 2022), misalignment with human values or bias (Liang et al., 2021; Feng et al., 2023), hallucinations in self-evaluation (Shinn et al., 2023), and lack of human-in-the-loop mechanisms in face of uncertainties (Nguyen et al., 2022a; Ren et al., 2023). Solving these issues will significantly improve LLMs’ utilities as agent backbones.
:::

• **校准与对齐**。更复杂的决策目前受制于如下问题:过度自信与校准失准(Jiang et al., 2021; Braverman et al., 2020; Chen et al., 2022)、与人类价值不符或存在偏见(Liang et al., 2021; Feng et al., 2023)、自我评估中的幻觉(Shinn et al., 2023),以及面对不确定性时缺乏人在回路机制(Nguyen et al., 2022a; Ren et al., 2023)。解决这些问题将显著提升 LLM 作为智能体骨干的效用。

### 7 讨论(Discussion)

::: en
In addition to the practical insights presented above, CoALA raises a number of open conceptual questions. We briefly highlight the most interesting as important directions for future research and debate.
:::

除上述实践性洞见外,CoALA 还提出了若干开放的概念性问题。我们简要点出其中最有趣的一些,作为未来研究与讨论的重要方向。

::: en
LLMs vs VLMs: should reasoning be language-only or multimodal? Most language agents use language-only models for decision-making (Yao et al., 2022b; Wang et al., 2023a; Yao et al., 2023), employing a separate captioning model to convert environment observations to text when necessary (Ahn et al., 2022; Zeng et al., 2022). However, the latest generation of language models are multimodal, allowing interleaved image and text input (OpenAI, 2023a; Alayrac et al., 2022; Team et al., 2023; Li et al., 2023b). Language agents built on such multimodal models natively reason over both image and text input (Bavishi et al., 2023; Elsen et al., 2023; Liu et al., 2023b; Hong et al., 2023b; Driess et al., 2023), allowing them to ingest perceptual data and directly produce actions. This bypasses the lossy image-to-text conversion; however, it also tightly couples the reasoning and planning process to the model’s input modalities.
:::

**LLM 与 VLM:推理应当只靠语言还是多模态?** 大多数语言智能体用纯语言模型做决策(Yao et al., 2022b; Wang et al., 2023a; Yao et al., 2023),必要时用单独的描述生成模型把环境观察转成文本(Ahn et al., 2022; Zeng et al., 2022)。然而,最新一代语言模型已是多模态的,允许图像与文本交错输入(OpenAI, 2023a; Alayrac et al., 2022; Team et al., 2023; Li et al., 2023b)。构建在这类多模态模型上的语言智能体,可以对图像与文本输入进行原生推理(Bavishi et al., 2023; Elsen et al., 2023; Liu et al., 2023b; Hong et al., 2023b; Driess et al., 2023),从而摄取感知数据并直接产出动作。这绕开了有损的图像到文本转换;但它也把推理与规划过程同模型的输入模态紧耦合在一起。

::: en
At a high level, the two approaches can be seen as different tokenization schemes to convert non-linguistic modalities into the core reasoning model’s language domain. The modular approach uses a separate image-totext model to convert perceptual data into language (Ahn et al., 2022; Zeng et al., 2022), while the integrated approach projects images directly into the language model’s representation space (Bavishi et al., 2023; Elsen et al., 2023; Liu et al., 2023b). Integrated, multimodal reasoning may allow for more human-like behaviors: a VLM-based agent could “see” a webpage, whereas a LLM-based agent would more likely be given raw HTML. However, coupling the agent’s perception and reasoning systems makes the agent more domain-specific and difficult to update. In either case, the basic architectural principles described by CoALA — internal memories, a structured action space, and generalized decision-making — can be used to guide agent design.
:::

从高层看,两种方法可视为把非语言模态转换到核心推理模型之语言域的不同「分词」方案。模块化方法用单独的图像到文本模型把感知数据转成语言(Ahn et al., 2022; Zeng et al., 2022),而整合式方法把图像直接投影进语言模型的表示空间(Bavishi et al., 2023; Elsen et al., 2023; Liu et al., 2023b)。整合式多模态推理或许能实现更类人的行为:基于 VLM 的智能体可以「看到」网页,而基于 LLM 的智能体更可能拿到的是原始 HTML。然而,把智能体的感知与推理系统耦合起来,会让智能体更依赖特定领域、更难更新。无论哪种情形,CoALA 描述的基本架构原则——内部记忆、结构化动作空间与通用决策——都可用于指导智能体设计。

::: en
Internal vs. external: what is the boundary between an agent and its environment? While humans or robots are clearly distinct from their embodied environment, digital language agents have less clear boundaries. For example, is a Wikipedia database an internal semantic memory or an external digital environment (Yao et al., 2022b)? If an agent iteratively executes and improves code before submitting an answer (Shinn et al., 2023; Yang et al., 2023), is the code execution internal or external? If a method consists of proposal and evaluation prompts (Yao et al., 2023), should it be considered a single agent or two collaborating simpler agents (proposer and evaluator)?
:::

**内部与外部:智能体与其环境的边界在哪里?** 人类或机器人显然有别于其具身环境,而数字语言智能体的边界就没那么清晰。例如,Wikipedia 数据库是内部语义记忆还是外部数字环境(Yao et al., 2022b)?如果智能体在提交答案前迭代地执行并改进代码(Shinn et al., 2023; Yang et al., 2023),代码执行是内部还是外部?如果一个方法由提议提示与评估提示构成(Yao et al., 2023),它应被视为单个智能体,还是两个协作的简单智能体(提议者与评估者)?

::: en
We suggest the boundary question can be answered in terms of controllability and coupling. For example, Wikipedia is not controllable: it is an external environment that may be unexpectedly modified by other users. However, an offline version that only the agent may write to is controllable, and thus can be considered an internal memory. Similarly, code execution on a internal virtual environment should be considered an internal reasoning action, whereas code execution on an external machine (which may possess security vulnerabilities) should be considered an external grounding action. Lastly, if aspects of the agent – such as proposal and evaluation prompts – are designed for and dependent on each other, then they are tightly coupled and best conceptualized as components in an individual agent. In contrast, if the steps are independently useful, a multi-agent perspective may be more appropriate. While these dilemmas are primarily conceptual, such understanding can support agent design and help the field align on shared terminology. Practioners may also just choose their preferred framing, as long as it is consistent and useful for their own work.
:::

我们建议用可控性与耦合度来回答边界问题。例如,Wikipedia 不可控:它是一个可能被其他用户意外修改的外部环境。但只有该智能体可写的离线版本是可控的,因此可视为内部记忆。类似地,在内部虚拟环境上执行代码应视为内部推理动作,而在外部机器(可能存在安全漏洞)上执行代码应视为外部接地动作。最后,如果智能体的某些部分——如提议与评估提示——为彼此设计且相互依赖,那么它们紧耦合,最好概念化为单个智能体中的组件;相反,如果各步骤独立有用,多智能体视角也许更合适。虽然这些两难主要是概念性的,这样的理解可以支持智能体设计,并帮助领域就共享术语达成一致。实践者也可以只选自己偏好的框架,只要它一致且对自己的工作有用即可。

::: en
Physical vs. digital: what differences beget attention? While animals only live once in the physical world, digital environments (e.g., the Internet) often allow sequential (via resets) and parallel trials. This means digital agents can more boldly explore (e.g., open a million webpages) and self-clone for parallel task solving (e.g., a million web agents try different web paths), which may result in decision-making procedures different from current ones inspired by human cognition (Griffiths, 2020).
:::

**物理与数字:哪些差异值得关注?** 动物在物理世界中只有一次生命,而数字环境(如互联网)通常允许顺序(通过重置)与并行试验。这意味着数字智能体可以更大胆地探索(如打开一百万个网页)、自我克隆以并行解题(如一百万个网页智能体尝试不同路径),这可能催生不同于当前这些受人类认知启发的决策过程(Griffiths, 2020)。

::: en
Learning vs. acting: how should agents continuously and autonomously learn? In the CoALA framework, learning is a result action of a decision-making cycle just like grounding: the agent deliberately chooses to commit information to long-term memory. This is in contrast to most agents, which simply fix a learning schedule and only use decison making for external actions. Biological agents, however, do not have this luxury: they must balance learning against external actions in their lifetime, choosing when and what to learn (Mattar and Daw, 2018). More flexible language agents (Wang et al., 2023a; Park et al., 2023) would follow a similar design and treat learning on par with external actions. Learning could be proposed as a possible action during regular decision-making, allowing the agent to “defer” it until the appropriate time.
:::

**学习与行动:智能体应如何持续、自主地学习?** 在 CoALA 框架中,学习与接地一样,是决策周期的结果动作:智能体经过深思,选择把信息提交到长期记忆。这与大多数智能体形成对比——它们只是固定一个学习计划,仅把决策用于外部动作。然而,生物智能体没有这种奢侈:它们必须在一生中在学习与外部动作之间权衡,选择何时学、学什么(Mattar and Daw, 2018)。更灵活的语言智能体(Wang et al., 2023a; Park et al., 2023)将遵循类似的设计,把学习置于与外部动作同等的地位。学习可以在常规决策中被提议为一个候选动作,让智能体把它「推迟」到合适的时机。

::: en
GPT-4 vs GPT-N: how would agent design change with more powerful LLMs? Agent design is a moving target as new LLM capabilities emerge with scale (Wei et al., 2022a). For example, earlier language models such as GPT-2 (Radford et al., 2019) would not support LLM agents — indeed, work at that time needed to combine GPT-2 with reinforcement learning for action generation (Yao et al., 2020); GPT-3 (Brown et al., 2020) unlocked flexible few-shot and zero-shot reasoning for NLP tasks; while only GPT-4 (OpenAI, 2023a) starts to afford more reliable self-evaluation (Saunders et al., 2022; Shinn et al., 2023; Yao et al., 2023) and self-refinement (Madaan et al., 2023; Chen et al., 2023b). Will future LLMs further reduce the need for coded rules and extra-learned models? Will this necessitate changes to the CoALA framework? As a thought experiment, imagine GPT-N could “simulate” memory, grounding, learning, and decision-making in context: list all the possible actions, simulate and evaluate each one, and maintain its entire long-term memory explicitly in a very long context. Or even more boldly: perhaps GPT-N+1 succeeds at generating the next action by simulating these implicitly in neurons, without any intermediate reasoning in context. While these extreme cases seem unlikely in the immediate future, incremental improvements may alter the importance of different CoALA components. For example, a longer context window could reduce the importance of long-term memory, while more powerful reasoning for internal evaluation and simulation could allow longer-horizon planning. In general, LLMs are not subject to biological limitations (Griffiths, 2020), and their emergent properties have been difficult to predict. Nonetheless, CoALA – and cognitive science more generally – may still help organize tasks where language agents succeed or fail, and suggest code-based procedures to complement a given LLM on a given task. Even in the most extreme case, where GPT implements all of CoALA’s mechanisms in neurons, it may be helpful to leverage CoALA as a conceptual guide to discover and interpret those implicit circuits. Of course, as discussed in Section 6, agent usecases will also help discover, define and shape LLM capabilities. Similar to how chips and computer architectures have co-evolved, language model and agent design should also develop a reciprocal path forward.
:::

**GPT-4 与 GPT-N:更强大的 LLM 将如何改变智能体设计?** 随着新能力随规模涌现(Wei et al., 2022a),智能体设计是一个移动的靶子。例如,GPT-2(Radford et al., 2019)这类早期语言模型不足以支撑 LLM 智能体——事实上,当时的工作需要把 GPT-2 与强化学习结合来生成动作(Yao et al., 2020);GPT-3(Brown et al., 2020)解锁了 NLP 任务上灵活的少样本与零样本推理;而只有 GPT-4(OpenAI, 2023a)开始能支撑更可靠的自我评估(Saunders et al., 2022; Shinn et al., 2023; Yao et al., 2023)与自我修正(Madaan et al., 2023; Chen et al., 2023b)。未来的 LLM 会进一步减少对编码规则与额外训练模型的需求吗?这会要求修改 CoALA 框架吗?作为思想实验,设想 GPT-N 能在上下文中「模拟」记忆、接地、学习与决策:列出所有可能的动作,模拟并评估每一个,并把整个长期记忆显式地维护在一段超长上下文中。或者更大胆些:也许 GPT-N+1 能在神经元中隐式地模拟这一切,不经任何上下文中的中间推理就直接生成下一个动作。虽然这些极端情形在近期似乎不太可能,但渐进的改进可能改变 CoALA 各组件的重要性。例如,更长的上下文窗口可能降低长期记忆的重要性,而更强大的内部评估与模拟推理可以支撑更长视野的规划。一般而言,LLM 不受生物学限制(Griffiths, 2020),其涌现特性一直难以预测。尽管如此,CoALA——以及更广泛的认知科学——仍可能有助于梳理语言智能体在哪些任务上成功或失败,并为给定 LLM 在给定任务上建议基于代码的互补过程。即便在最极端的情形——GPT 在神经元中实现了 CoALA 的全部机制——把 CoALA 当作概念指南去发现并解读那些隐式回路,也许仍有帮助。当然,如第 6 节所述,智能体用例也将帮助发现、定义并塑造 LLM 能力。正如芯片与计算机架构共同演化,语言模型与智能体设计也应发展出一条相互促进的道路。

### 8 结论(Conclusion)

::: en
We proposed Cognitive Architectures for Language Agents (CoALA), a conceptual framework to describe and build language agents. Our framework draws inspiration from the rich history of symbolic artificial intelligence and cognitive science, connecting decades-old insights to frontier research on large language models. We believe this approach provides a path towards developing more general and more human-like artificial intelligence.
:::

我们提出了「语言智能体的认知架构」(CoALA)——一个用来描述与构建语言智能体的概念框架。我们的框架从符号人工智能与认知科学的丰富历史中汲取灵感,把数十年前的洞见与大语言模型的前沿研究连接起来。我们相信,这一思路为发展更通用、更类人的人工智能提供了一条路径。

::: en
Acknowledgements. We thank Harrison Chase, Baian Chen, Khanh Nguyen, Ofir Press, Noah Shinn, Jens Tuyls for proofreading and valuable feedback, and members from the Princeton NLP Group and Princeton Computational Cognitive Science Lab for helpful discussions. Finally, we thank our anonymous reviewers for insightful comments and suggestions. SY and KN acknowledge support from an Oracle Collaborative Research award and the National Science Foundation under Grant No. 2239363. Any opinions, findings, conclusions, or recommendations expressed in this material are those of the author(s) and do not necessarily reflect the views of the National Science Foundation. SY is also supported by the Harold W. Dodds Fellowship from Princeton. TS is supported by the National Defense Science and Engineering (NDSEG) Graduate Fellowship Program.
:::

**致谢**。我们感谢 Harrison Chase、Baian Chen、Khanh Nguyen、Ofir Press、Noah Shinn、Jens Tuyls 的校对与宝贵反馈,感谢 Princeton NLP Group 与 Princeton 计算认知科学实验室成员们的有益讨论。最后,我们感谢匿名评审人深刻的意见与建议。SY 与 KN 感谢 Oracle Collaborative Research award 以及美国国家科学基金会 Grant No. 2239363 的支持。本材料中表达的任何观点、发现、结论或建议均属作者本人,不一定反映国家科学基金会的观点。SY 还获得 Princeton 的 Harold W. Dodds Fellowship 支持。TS 由国家国防科学与工程(NDSEG)研究生奖学金项目支持。

## 要点速览

- CoALA 用三个维度刻画语言智能体:信息存储(工作记忆+长期记忆)、动作空间(内部+外部)、决策过程(规划+执行)——决策循环相当于整个智能体程序的「main」过程。
- 长期记忆三分:情景记忆存过往决策周期的经验,语义记忆存关于世界与自身的知识,程序性记忆存技能——既包括 LLM 权重(隐式),也包括智能体源代码(显式);写程序性记忆的学习最危险,易引入 bug 或让智能体背离设计者意图。
- 内部动作按读写划分:检索=从长期记忆读到工作记忆,推理=对工作记忆既读又写,学习=写入长期记忆;外部动作即接地,把环境交互简化为只有文本观察与动作的「文字游戏」。
- 理论根基:LLM 是概率化的产生式系统($X \leadsto XY$,每次调用采样一个补全);少样本示例、检索增强、Self-Critique 等提示方法都是产生式序列——提示工程就是 LLM 时代的控制流。
- 决策周期=规划(提议-评估-选择)+执行:评估可用启发式规则、LLM 困惑度值、学习到的值或 LLM 推理(内部模拟接地反馈);选择可用 argmax、softmax 或多数投票;Tree of Thoughts 与 RAP 分别用 LLM 实现 BFS/DFS 与蒙特卡洛树搜索(MCTS)。
- 案例谱系(表 2):SayCan 仅程序性记忆、**551** 个固定接地技能、LLM+学习值函数做单步规划;ReAct 只有推理与接地、无评估选择,是最简配置;Voyager 与 Generative Agents 四类动作齐备;Tree of Thoughts 无长期记忆、仅一个提交最终解答的外部动作。
- Voyager 的实证:通过与 ReAct、AutoGPT 等基线及去除程序性记忆的消融对比,长期记忆与程序性学习(把新代码技能存入可层级调用的技能库)带来更好的探索、科技树掌握与零样本泛化。
- Generative Agents 的完整闭环:情景记忆存事件流,检索(新近性/重要性/相关性)+推理生成「反思」写入语义记忆,决策时检索反思来制定当日计划——「学习」与接地同权,是决策周期的候选动作、可被主动「推迟」。
- 安全与权衡:动作空间越大,决策越复杂、越依赖手工设计的过程,应取解决任务所需的最小动作空间;学习动作(尤其程序性修改)可造成内部损害,接地动作(如 bash 的「rm」、有害言论)可造成外部损害。
- 开放问题:推理用纯语言 LLM 还是多模态 VLM(两种「分词」方案);智能体内外边界用可控性与耦合度判定;数字环境允许重置与并行试验,可能催生不同于人类认知的决策过程;即便 GPT-N 在神经元中隐式实现全部机制,CoALA 仍可作为发现并解读隐式回路的概念指南。
