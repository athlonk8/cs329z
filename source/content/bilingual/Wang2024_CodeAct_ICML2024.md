---
title: "Executable Code Actions Elicit Better LLM Agents"
title_zh: "CodeAct:可执行的代码动作能造就更好的 LLM 智能体"
authors: Xingyao Wang, Yangyi Chen, Lifan Yuan, Yizhe Zhang, Yunzhu Li, Hao Peng, Heng Ji
venue: "ICML 2024 · UIUC / Apple"
kind: paper
tags: LLM 智能体,CodeAct,代码动作,工具调用,指令微调,自我调试
summary: 提出 CodeAct:以可执行代码统一智能体动作空间,多轮交互中自我调试;17 个 LLM 上成功率最高超文本/JSON 20%,最佳模型高 20.7%;据 7k 轨迹 CodeActInstruct 微调出 CodeActAgent。
---

## 导读

LLM 智能体要解决现实问题就得「发出动作」。主流做法是按预定义格式输出 JSON 或文本,但动作空间被人工圈定在有限工具集内,难以一步组合多工具。动作该怎么表示,正是「Agent 设计模式」一讲的核心设计选择之一。

CodeAct 的答案:用可执行 Python 代码统一动作空间。每个动作是一段 Python 程序,交由集成解释器执行,结果与报错作为观察返回,模型多轮交互中动态修订动作。四大优势:①解释器自带反馈,支撑自我调试;②直接复用 PyPI 现有包;③预训练语料含大量代码,模型天然熟悉;④原生支持控制流与数据流,一个 for 循环即可把同一工具序列作用于全部输入。

实证对比 17 个 LLM:API-Bank 原子工具调用(消融控制/数据流)上,多数模型用 CodeAct 相当或更优,开源模型收益最大;在新基准 M3ToolEval(82 个人工构建任务)上,17 个模型中 12 个的成功率与轮数由 CodeAct 最优,gpt-4-1106-preview 比次优文本动作高 20.7%、少 2.1 轮,开源最好(13.4%)与闭源最好(74.4%)差距仍大。据此构建的 CodeActInstruct(7k 轨迹)微调出 CodeActAgent(LLaMA-2/Mistral-7B),智能体任务提升而通用能力不损,相对 AgentInstruct/FireAct 提升 24%/119%。

放在本讲,它与同讲材料互为参照:ReAct 用自然语言写「思考+动作」,CodeAct 换成可执行代码;Reflexion 靠自我反思改进,解释器报错即最即时的反思信号;LangChain 与 Anthropic 两篇材料中的工具编排,在此被压缩成一段 Python 代码。

## 全文对照翻译

> **译注**:覆盖正文第 1–9 页:摘要、第 1–5 节全部正文、表 1 的三条表注、图 2/图 3 图注、表 4 表注、致谢与影响陈述;第 10–25 页的参考文献与附录 A–H 未收录,正文引用的 §A/§B/§C–§H 与附表 A.6–A.9 请对照原 PDF。图 1–图 3 内嵌的示例对话/代码/报错与表 2/3/5 的表体碎片以 skip 跳过;图 1 图注与表 2/3/5 表注因被拆碎串入正文而随英文修正剔除,相关表格数字请对照原文 PDF。双栏排版噪声已逐条按 PDF 修正:跨页/跨栏断句(bene-fits、lan-guage、pan-das、Code-ActInstruct、「(RQs) using 17 LLMs」等)已合并;丢失的连字符已补(API-Bank、cost-effective、hand-crafted、if-statement、multi-turn、fine-tuning、self-improved 等);串入正文的页眉与图内文字已剔除;提取器漏掉的三处原文(§2.2 段尾 code data during their training.、§3.1 段首 domains to generate trajectories:、§3.1 段首 Comparing CodeActInstruct with Prior Work.)已按 PDF 补回。原文自身笔误按原样保留,如 an LLM using with CodeAct、mainly focus using text as action、the best closed-source model gpt-4-1106-preview 74.4%(缺谓语)。表 5 的 Miniwob++ 在正文中作 MiniWob++,译文以正文为准;脚注标记(如摘要末 self-debug 的上标 1)原样保留。

::: en
Abstract. Large Language Model (LLM) agents, capable of performing a broad range of actions, such as invoking tools and controlling robots, show great potential in tackling real-world challenges. LLM agents are typically prompted to produce actions by generating JSON or text in a pre-defined format, which is usually limited by constrained action space (e.g., the scope of pre-defined tools) and restricted flexibility (e.g., inability to compose multiple tools). This work proposes to use executable Python code to consolidate LLM agents' actions into a unified action space (CodeAct). Integrated with a Python interpreter, CodeAct can execute code actions and dynamically revise prior actions or emit new actions upon new observations through multi-turn interactions. Our extensive analysis of 17 LLMs on API-Bank and a newly curated benchmark shows that CodeAct outperforms widely used alternatives (up to 20% higher success rate). The encouraging performance of CodeAct motivates us to build an open-source LLM agent that interacts with environments by executing interpretable code and collaborates with users using natural language. To this end, we collect an instruction-tuning dataset CodeActInstruct that consists of 7k multi-turn interactions using CodeAct. We show that it can be used with existing data to improve models in agent-oriented tasks without compromising their general capability. CodeActAgent, finetuned from Llama2 and Mistral, is integrated with Python interpreter and uniquely tailored to perform sophisticated tasks (e.g., model training) using existing libraries and autonomously self-debug1.
:::

摘要:大语言模型(LLM)智能体能够执行调用工具(invoking tools)、控制机器人(controlling robots)等广泛动作,在应对现实世界挑战方面展现出巨大潜力。LLM 智能体通常被提示以预定义格式生成 JSON 或文本来产生动作,这往往受限于受限的动作空间(如预定义工具的范围)与受限的灵活性(如无法组合多个工具)。本工作提出用可执行的 Python 代码把 LLM 智能体的动作统一到一个动作空间中(CodeAct)。借助集成的 Python 解释器,CodeAct 可以执行代码动作,并在多轮交互中根据新的观察动态修订先前动作或发出新动作。我们对 17 个 LLM 在 API-Bank 和一个新构建基准上的广泛分析表明,CodeAct 的表现优于广泛使用的替代方案(成功率最高可高出 20%)。CodeAct 令人鼓舞的表现促使我们构建一个开源 LLM 智能体:它通过执行可解释的代码与环境交互,并用自然语言与用户协作。为此,我们收集了指令微调数据集 CodeActInstruct,由 7k 段使用 CodeAct 的多轮交互组成。我们证明它可以与现有数据结合使用,在不损害模型通用能力的前提下提升其在面向智能体任务上的表现。从 Llama2 和 Mistral 微调而来的 CodeActAgent 集成了 Python 解释器,并经过独特定制,能够利用现有库执行复杂任务(如模型训练)并自主进行自我调试¹(self-debug)。

### 1 引言(Introduction)

::: en
Large Language Models (LLMs) have emerged as a pivotal breakthrough in natural language processing (NLP). When augmented with action modules that allow access to APIs, their action space expands beyond conventional text processing, allowing LLMs to acquire capabilities such as tool invocation and memory management (Mialon et al., 2023; Schick et al., 2023) and venture into real-world tasks such as controlling robots (Ahn et al., 2022; Huang et al., 2023; Ma et al., 2023) and performing scientific experiments (Bran et al., 2023).
:::

大语言模型(LLM)已成为自然语言处理(NLP)领域的一项关键突破。当配备允许访问 API 的动作模块后,其动作空间便扩展到常规文本处理之外,使 LLM 能够获得工具调用(tool invocation)与记忆管理(memory management)等能力(Mialon et al., 2023;Schick et al., 2023),并涉足控制机器人(Ahn et al., 2022;Huang et al., 2023;Ma et al., 2023)、开展科学实验(Bran et al., 2023)等现实世界任务。

::: en
We inquire: how to effectively expand LLM agents’ action space for solving complex real-world problems? Much existing research has examined using text (Yao et al., 2022b; Park et al., 2023, inter alia) or JSON (Qin et al., 2023b; Chase, 2022, inter alia) to produce actions (e.g., tool uses in Fig. 1 top left). However, both methods typically suffer from constrained scope of action spaces (actions are usually tailored for specific tasks) and restricted flexibility (e.g., inability to compose multiple tools in a single action). As an alternative approach, several work (Liang et al., 2022; Singh et al., 2023; Wang et al., 2023a) demonstrate the potential of using LLMs to generate code to control robots or game characters. However, they typically rely on pre-specified control primitives and hand-engineered prompts and, more importantly, struggle to dynamically adjust or emit actions based on new environmental observation and feedback.
:::

我们追问:如何有效地扩展 LLM 智能体的动作空间,以解决复杂的现实世界问题?许多现有研究考察了用文本(Yao et al., 2022b;Park et al., 2023 等)或 JSON(Qin et al., 2023b;Chase, 2022 等)来产生动作(例如图 1 左上的工具使用)。然而,这两种方法通常都受制于动作空间范围受限(动作通常为特定任务量身定制)和灵活性受限(例如无法在单个动作中组合多个工具)。作为另一种思路,若干工作(Liang et al., 2022;Singh et al., 2023;Wang et al., 2023a)展示了用 LLM 生成代码来控制机器人或游戏角色的潜力。然而,它们通常依赖预先指定的控制原语和手工设计的提示词,更重要的是,难以根据新的环境观察与反馈动态调整或发出动作。

::: en
This work proposes CodeAct, a general-purpose framework that allows LLMs to generate executable Python code as actions (Fig. 1 top right). CodeAct is designed to handle a variety of applications and comes with unique advantages: (1) Integrated with a Python interpreter, CodeAct can execute code actions and dynamically adjust prior actions or emit new action based on observations (e.g., code execution results) it receives through multiple turns of interactions. (2) Code actions allow LLM to leverage existing software packages. CodeAct can use readily available Python packages for an expanded action space instead of hand-crafted task-specific tools (Yuan et al., 2023; Shen et al., 2023). It also allows LLM to use automated feedback (e.g., error messages) implemented in most software to improve task-solving by self-debugging its generated code (Chen et al., 2023b; Wang et al., 2023d). (3) Code data is widely used in pre-training today's LLMs (Yang et al., 2024b). These models are already familiar with structured programming languages, allowing cost-effective adoption of CodeAct. (4) Compared to JSON and text with a pre-defined format, code inherently supports control and data flow, allowing for the storage of intermediate results as variables for reuse and the composition of multiple tools to perform complex logical operations (e.g., if-statements, for-loops) with one piece of code, thereby unlocking LLMs' potential to tackle complex tasks by leveraging its pre-trained knowledge of programming. In Fig. 1, an LLM using with CodeAct (top right) can apply the same sequence of tools (e.g., passing one tool's output as input to another tool using the data flow feature) to all inputs through for-loops (i.e., control flow feature) with one action; while text or JSON have to take action for every input (top left).
:::

本工作提出 CodeAct,一个让 LLM 生成可执行 Python 代码作为动作的通用框架(图 1 右上)。CodeAct 旨在应对多种应用,并具备独特优势:(1)借助集成的 Python 解释器,CodeAct 可以执行代码动作,并根据其在多轮交互中收到的观察(如代码执行结果)动态调整先前的动作或发出新动作。(2)代码动作使 LLM 能够利用现有软件包。CodeAct 可以使用现成的 Python 包来扩展动作空间,而不必依赖手工制作的任务特定工具(Yuan et al., 2023;Shen et al., 2023)。它还允许 LLM 利用大多数软件中现成的自动反馈(如错误信息),通过自我调试(self-debug)其生成的代码(Chen et al., 2023b;Wang et al., 2023d)来改进任务求解。(3)代码数据在当今 LLM 的预训练中被广泛使用(Yang et al., 2024b)。这些模型已经熟悉结构化的编程语言,使 CodeAct 能以低成本的方式被采用。(4)与预定义格式的 JSON 和文本相比,代码天然支持控制流与数据流:可以把中间结果存为变量以便复用,并用一段代码组合多个工具来执行复杂的逻辑运算(如 if 语句、for 循环),从而借助其预训练的编程知识释放 LLM 处理复杂任务的潜力。在图 1 中,使用 CodeAct 的 LLM(右上)可以通过 for 循环(即控制流特性)用一个动作把同一工具序列(例如利用数据流特性把一个工具的输出作为另一个工具的输入)应用于所有输入;而文本或 JSON 则必须对每个输入分别采取动作(左上)。

::: en
Our extensive experiments with 17 LLMs (including both open-source and proprietary ones) confirm the above benefits (3 & 4) of CodeAct.
:::

我们对 17 个 LLM(既包括开源模型也包括闭源专有模型)的广泛实验证实了 CodeAct 的上述优势(优势 3 与 4)。

::: en
To demonstrate benefit (3), our first experiment (§2.2) compares CodeAct to baselines on basic tasks involving atomic tool use (i.e., only one tool is used per action), ablating the control and data flow advantage offered by CodeAct. The results show that, for most LLMs, CodeAct achieves comparable or better performance than the baselines. CodeAct's performance gains are more prominent on complex tasks, as demonstrated in our second experiment (benefit 4). We curate a new benchmark consisting of 82 human-curated tasks that typically require multiple calls to multiple tools in multi-turn interactions (M3ToolEval; §2.3). Problems in this benchmark often require intricate coordination and composition of multiple tools. With its strengths in control and data flow, CodeAct achieves up to a 20% absolute improvement over baselines on the success rate of solving the problems while requiring up to 30% fewer actions. These performance gains widen as the capabilities of the LLMs increase (Fig. 1 bottom).
:::

为了验证优势(3),我们的第一个实验(§2.2)在涉及原子工具使用(即每个动作只用一个工具)的基础任务上把 CodeAct 与基线比较,消融掉 CodeAct 在控制流与数据流上的优势。结果表明,对大多数 LLM 而言,CodeAct 取得了与基线相当或更好的性能。CodeAct 的性能增益在复杂任务上更为突出,我们的第二个实验(优势 4)展示了这一点。我们构建了一个由 82 个人工精心构建的任务组成的新基准,这些任务通常需要在多轮交互中对多个工具进行多次调用(M3ToolEval;§2.3)。该基准中的问题往往需要多个工具之间复杂的协调与组合。凭借在控制流与数据流上的优势,CodeAct 在解决这些问题的成功率上比基线最高取得 20% 的绝对提升,同时所需动作最多减少 30%。随着 LLM 能力的增强,这些性能增益还会进一步扩大(图 1 下)。

::: en
The promising performance of CodeAct motivates an open-source LLM agent that can effectively act through CodeAct, and collaborate with humans through natural language. To this end, we collect an instruction-tuning dataset CodeActInstruct consisting of 7k high-quality multi-turn interaction trajectories with CodeAct (§3.1). CodeActInstruct is motivated by a general agent framework consisting of agent, user, and environments (Fig. 2) and focuses on agent-environment interactions with the computer (information seeking, software package use, external memory) and the physical world (robot planning). On CodeActInstruct, we perform careful data selection to promote the capability of improving from multi-turn interaction (e.g., self-debug). We show that CodeActInstruct can be used with commonly used instruction tuning data to improve the models' performance in agent tasks without compromising their general capabilities (e.g., knowledge-based QA, coding, instruction following, §3.2). Our model, dubbed CodeActAgent, is fine-tuned from LLaMA-2 (Touvron et al., 2023) and Mistral-7B (Jiang et al., 2023) and improves on out-of-domain agent tasks with not only CodeAct, but also text action in a pre-defined format (§3.2).
:::

CodeAct 的出色表现促使我们构建一个能够通过 CodeAct 有效行动、并用自然语言与人类协作的开源 LLM 智能体。为此,我们收集了指令微调数据集 CodeActInstruct,由 7k 段使用 CodeAct 的高质量多轮交互轨迹组成(§3.1)。CodeActInstruct 的设计动机来自一个由智能体(agent)、用户(user)和环境(environment)构成的通用智能体框架(图 2),聚焦于与计算机的智能体-环境交互(信息寻求、软件包使用、外部记忆)以及与物理世界的交互(机器人规划)。在 CodeActInstruct 上,我们进行了细致的数据筛选,以促进「从多轮交互中改进」的能力(如自我调试)。我们证明,CodeActInstruct 可以与常用的指令微调数据结合使用,在不损害模型通用能力(如基于知识的问答、编程、指令遵循,§3.2)的情况下提升其在智能体任务上的表现。我们的模型名为 CodeActAgent,由 LLaMA-2(Touvron et al., 2023)和 Mistral-7B(Jiang et al., 2023)微调而来,不仅在 CodeAct 上、也在预定义格式的文本动作上改进了域外智能体任务的表现(§3.2)。

::: en
CodeAct can further benefit from multi-turn interactions and existing software (benefit 1 & 2, §2.4). As shown in Fig. 3, CodeActAgent, designed for seamless integration with Python, can carry out sophisticated tasks (e.g., model training, data visualization) using existing Python packages. Error messages from the environment further enable it to rectify errors autonomously through self-debugging in multi-turn interaction. Thanks to LLM's extensive programming knowledge acquired during pre-training, these are achieved without needing in-context demonstrations, reducing the human efforts for adapting CodeActAgent to different tasks.
:::

CodeAct 还能进一步从多轮交互和现有软件中获益(优势 1 与 2,§2.4)。如图 3 所示,为与 Python 无缝集成而设计的 CodeActAgent 可以使用现有的 Python 包执行复杂任务(如模型训练、数据可视化)。来自环境的错误信息进一步使它能够在多轮交互中通过自我调试自主纠正错误。得益于 LLM 在预训练中获得的丰富编程知识,这些都无需上下文示例(in-context demonstrations)即可实现,减少了将 CodeActAgent 适配到不同任务所需的人力。

### 2 CodeAct 让 LLM 成为更好的智能体(CodeAct Makes LLMs Better Agents)

::: en
In this section, we first describe CodeAct framework (§2.1) and provide empirical evidence that supports the choice of CodeAct. We focus on Python as the programming language for CodeAct due to its popularity (ranked top-1 at (TIOBE Index, 2024)) and numerous open-source packages. We aim to answer several research questions (RQs) using 17 off-the-shelf LLMs.
:::

在本节中,我们首先描述 CodeAct 框架(§2.1),并为选择 CodeAct 提供实证支持。我们选择 Python 作为 CodeAct 的编程语言,因为它广受欢迎(在 (TIOBE Index, 2024) 中排名第一)且拥有大量开源包。我们旨在用 17 个开箱即用的(off-the-shelf)LLM 回答若干研究问题(RQ)。

::: en
1 Including code demonstrating useful behaviors for LLM agents (e.g., task decomposition, coordination of multiple function calls to different tools). 2 Human-written Python packages covering a wide range of applications are available on https://pypi.org/. 3 For example, in Python, errors and exceptions (https://docs.python.org/3/tutorial/errors.html) are available. Most software provides error messages in natural language to help human programmers debug their code. CodeAct enables LLM to use them directly.
:::

**脚注** 1 包括展示对 LLM 智能体有用行为的代码(例如任务分解、对调用不同工具的多个函数调用之间的协调)。2 覆盖广泛应用的、由人工编写的 Python 包可在 https://pypi.org/ 获取。3 例如,Python 中的错误与异常(https://docs.python.org/3/tutorial/errors.html)是现成可用的。大多数软件都会提供自然语言的错误信息来帮助人类程序员调试代码,CodeAct 使 LLM 能够直接使用它们。

::: en
In §2.2, we examine RQ1: Does LLMs' familiarity with code due to a large amount of code pre-training data bring CodeAct advantages over text and JSON? We discuss RQ2 in §2.3: Does CodeAct benefit from Python's innate control and data flow feature in complex problems? Finally, as an additional benefit, we discuss how using CodeAct further enhances LLM agents by enabling multi-turn interactions and allowing them to access existing software in §2.4 and Fig. 3.
:::

在 §2.2 中,我们考察 RQ1:由于大量代码预训练数据而带来的对代码的熟悉,是否使 CodeAct 相比文本和 JSON 更具优势?我们在 §2.3 讨论 RQ2:在复杂问题中,CodeAct 是否受益于 Python 天生的控制流与数据流特性?最后,作为一项额外的优势,我们在 §2.4 和图 3 中讨论使用 CodeAct 如何通过支持多轮交互并允许访问现有软件,进一步增强 LLM 智能体。

### 2.1 什么是 CodeAct?(What is CodeAct?)

::: en
In Fig. 2, we first introduce a general multi-turn interaction framework for LLM agents’ real-world usage that considers three roles (Yang et al., 2024c): agent, user, and environment. We define interaction as the information exchange between the agent and an external entity (user or environment). For each turn of interaction, the agent receives an observation (input) either from the user (e.g., natural language instruction) or the environment (e.g., code execution result), optionally planning for its action through chain-of-thought (Wei et al., 2022), and emits an action (output) to either user in natural language or the environment. CodeAct employs Python code to consolidate all actions for agent-environment interaction. In CodeAct, each emitted action to the environment is a piece of Python code, and the agent will receive outputs of code execution (e.g., results, errors) as observation. We include an example prompt of CodeAct in §E.
:::

在图 2 中,我们首先为 LLM 智能体的现实使用引入一个通用的多轮交互框架,其中考虑三种角色(Yang et al., 2024c):智能体(agent)、用户(user)和环境(environment)。我们把交互(interaction)定义为智能体与外部实体(用户或环境)之间的信息交换。在每一轮交互中,智能体从用户(如自然语言指令)或环境(如代码执行结果)接收观察(输入),可选地通过思维链(chain-of-thought)(Wei et al., 2022)为其动作做规划,然后向用户以自然语言或向环境发出动作(输出)。CodeAct 用 Python 代码来统一智能体-环境交互的所有动作。在 CodeAct 中,发向环境的每个动作都是一段 Python 代码,智能体会收到代码执行的输出(如结果、错误)作为观察。我们在 §E 中给出 CodeAct 的示例提示词。

### 2.2 CodeAct 展现出作为强大工具使用的潜力(CodeAct Shows the Promise as a Strong Tool Use)

::: en
Framework. In this section, we perform a controlled experiment to understand which format (text, JSON, CodeAct) is more likely to lead an LLM to generate correct atomic tool calls. The performance in this experiment reflects LLM's familiarity with the corresponding format. We hypothesize that using CodeAct to call tools is a more natural way to use tools for the models, which typically have extensive exposure to code data during their training.
:::

**框架(Framework).** 在本节中,我们进行一个受控实验,以了解哪种格式(文本、JSON、CodeAct)更容易引导 LLM 生成正确的原子工具调用。该实验中的性能反映 LLM 对相应格式的熟悉程度。我们假设,对这些在训练中通常大量接触代码数据的模型而言,用 CodeAct 调用工具是一种更自然的工具使用方式。

::: en
Setup. We re-purpose API-Bank (Li et al., 2023) and test LLMs' API-calling performance, comparing CodeAct, JSON, and text actions. For each evaluation instance, we instruct LLM to generate one atomic tool call in the format of a Python function call, JSON object, or text expression in a pre-defined format. A concrete example is shown in Tab. A.6. We use API-Bank's level-1 instructions and the provided toolset. To evaluate API-calling, we follow their correctness metric, matching the ground-truth API outputs with the actual model-generated API's execution outputs.
:::

**实验设置(Setup).** 我们重新利用(re-purpose)API-Bank(Li et al., 2023)来测试 LLM 的 API 调用性能,比较 CodeAct、JSON 和文本动作。对每个评测实例,我们指示 LLM 分别以 Python 函数调用、JSON 对象或预定义格式文本表达的形式生成一个原子工具调用。具体示例见附表 A.6。我们使用 API-Bank 的 level-1 指令及其提供的工具集。为评测 API 调用,我们沿用其正确性指标,将标准答案(ground-truth)的 API 输出与模型实际生成的 API 执行输出进行匹配。

::: en
Results. We present results in Tab. 2. For most LLMs, CodeAct achieves comparable or better performance even in atomic actions (the simplistic tool use scenario) where its control and data flow strengths are ablated. Compared to closed-source LLMs, CodeAct’s improvements are more prominent in open-source models. Furthermore, code data is usually more accessible for fine-tuning open-source LLMs than the specialized JSON or text tool-calling format. Although JSON is consistently weaker than other approaches for open-source models, it achieves decent performance with closed-source LLMs, indicating that these closed-source models may have gone through targeted fine-tuning toward their JSON capabilities. These results suggest optimizing for CodeAct is a better route for open-source LLMs than alternatives to improve their tool-use capabilities, as they already show good initial CodeAct capability due to extensive exposure to code data during pre-training.
:::

**结果(Results).** 结果见表 2。对大多数 LLM 来说,即使在原子动作(最简单的工具使用场景,CodeAct 在控制流与数据流上的优势在此被消融)中,CodeAct 也取得了相当或更好的性能。与闭源 LLM 相比,CodeAct 在开源模型上的改进更为显著。此外,对开源 LLM 进行微调时,代码数据通常比专用的 JSON 或文本工具调用格式更容易获得。虽然 JSON 在开源模型上一致弱于其他方法,但它在闭源 LLM 上取得了不错的性能,表明这些闭源模型可能已针对其 JSON 能力做过定向微调。这些结果表明,对开源 LLM 而言,优化 CodeAct 是比其他替代方案更好的提升工具使用能力的路线,因为凭借预训练期间对代码数据的大量接触,它们已表现出良好的初始 CodeAct 能力。

### 2.3 CodeAct 以更少交互完成更多任务(CodeAct Gets More Done with Fewer Interactions)

::: en
In this section, we investigate whether LLM agents can benefit from the control and data flow of code on problems that require complex patterns of tool use.
:::

在本节中,我们考察 LLM 智能体能否在需要复杂工具使用模式的问题上受益于代码的控制流与数据流。

::: en
Figure 2: General agent multi-turn interaction framework that describes the role of CodeAct and motivates the construction of our data mixture. CodeActInstruct focuses on the agent-environment interactions and specifically filters for the self-improved planning behavior, while general conversation data we include focuses on agent-user interaction (§3.1).
:::

**图 2**:通用智能体多轮交互框架,描述了 CodeAct 的角色,也是我们构建数据混合(data mixture)的动机所在。CodeActInstruct 聚焦于智能体-环境交互,并专门筛选出「自我改进的规划行为」,而我们纳入的通用对话数据则聚焦于智能体-用户交互(§3.1)。

::: en
M3ToolEval. As shown in Tab. A.7, to the best of our knowledge, no existing tool-use benchmarks contain complex tasks requiring the composition of multiple tools while supporting evaluating different action formats. Hence, we curate a benchmark M3ToolEval to fill this gap, which evaluates LLMs’ capabilities in solving complex tasks that typically require multiple calls to multiple tools in multi-turn interactions. It contains 82 human-curated instances, spanning tasks including web browsing, finance, travel itinerary planning, science, and information processing. Each domain is accompanied by a unique set of manually crafted tools. We intentionally keep the prompt simple (examples in §F) and avoid providing any demonstration to test the LLM’s zero-shot ability to use tools, similar to how a novice user without knowledge of few-shot prompting would use the model.
:::

**M3ToolEval.** 如附表 A.7 所示,据我们所知,现有工具使用基准中没有一个既包含需要组合多个工具的复杂任务、又支持评测不同动作格式。因此,我们构建了 M3ToolEval 基准来填补这一空缺,它评测 LLM 解决复杂任务的能力,这些任务通常需要在多轮交互中对多个工具进行多次调用。它包含 82 个人工构建的实例,涵盖网页浏览、金融、旅行行程规划、科学和信息处理等任务。每个领域都配有一组独特的人工制作工具。我们有意保持提示词简单(示例见 §F),且不提供任何示例演示,以测试 LLM 零样本使用工具的能力,就像不懂少样本提示(few-shot prompting)的新手用户使用模型那样。

::: en
Setup. We allow the model to generate fully functional Python code that enables control and data flow (e.g., if-statement, for-loop). We follow the action format for JSON and text described in Tab. A.6. Within each turn, the model can either emit an action or propose an answer to be verified by an exact match with the ground-truth solution. The interaction will terminate when a maximum of 10 interaction turns are reached or a correct solution has been submitted, similar to (Wang et al., 2023e).
:::

**实验设置(Setup).** 我们允许模型生成具备完整功能的 Python 代码,以启用控制流与数据流(如 if 语句、for 循环)。JSON 与文本的动作格式遵循附表 A.6 中的描述。在每一轮中,模型既可以发出一个动作,也可以提出一个答案,该答案通过与标准答案精确匹配来验证。当达到最多 10 轮交互或已提交正确答案时,交互即终止,与 (Wang et al., 2023e) 类似。

::: en
Metric. We measure the success rate by calculating the percentage of the model proposed answers that match the ground-truth solutions. We also include the avg. turns metric: the average number of turns on all evaluated instances.
:::

**指标(Metric).** 我们通过计算模型给出的答案与标准答案匹配的百分比来衡量成功率。我们还纳入平均轮数(avg. turns)指标:所有被评测实例上的平均交互轮数。

::: en
Quantitative Results on M3ToolEval. We include full results in Tab. 3 and a subset of results for visualization in Fig. 1.
:::

**M3ToolEval 上的定量结果(Quantitative Results on M3ToolEval).** 完整结果见表 3,图 1 给出了部分结果的可视化。

::: en
CodeAct generally has a higher task success rate (12 out of 17 evaluated LLMs), similar to the trend in §2.2. Moreover, using CodeAct requires a lower average number of turns (12 out of 17 evaluated LLMs). For example, the best model gpt-4-1106-preview achieves a 20.7% absolute improvement compared to the next best action format (text) while requiring 2.1 fewer interaction turns on average. However, there is still a significant gap in terms of absolute CodeAct performance between open- and closed-source LLMs as the best open-source model achieving 13.4% while the best closed-source model gpt-4-1106-preview 74.4%. This is potentially due to open-source models' weak task-solving capability and inability to follow complex instructions without demonstration, suggesting an urgent need to improve open-source LLMs for practical, real-world tasks under the zero-shot setting.
:::

CodeAct 总体上具有更高的任务成功率(17 个被评测 LLM 中的 12 个),与 §2.2 的趋势类似。此外,使用 CodeAct 所需的平均轮数更少(17 个被评测 LLM 中的 12 个)。例如,最佳模型 gpt-4-1106-preview 相比次优动作格式(文本)取得 20.7% 的绝对提升,同时平均少用 2.1 轮交互。然而,开源与闭源 LLM 在 CodeAct 绝对性能上仍存在显著差距:最好的开源模型为 13.4%,而最好的闭源模型 gpt-4-1106-preview 达到 74.4%。这可能是由于开源模型任务解决能力较弱、且在没有示例演示时难以遵循复杂指令,表明在零样本设定下为实际现实世界任务改进开源 LLM 的需求十分迫切。

### 2.4 CodeAct 受益于多轮交互与现有软件包(CodeAct Benefits from Multi-turn Interactions and Existing Software Packages)

::: en
In Fig. 3, we show how an LLM agent can integrate with Python (i.e., CodeActAgent we trained in §3.2) and use existing software to perform complex tasks in multi-turn interactions. Thanks to its extensive knowledge of Python learned during pre-training, the LLM agent can automatically import the correct Python libraries to solve tasks without requiring user-provided tools or demonstrations. As illustrated in Fig. 3, CodeActAgent can use Pandas to download and process tabular data, use Scikit-Learn for machine learning train-test data split and regression model training, and use Matplotlib for data visualization. Furthermore, using the interactive Python interpreter for code execution allows automated error messages that help the LLM agent 'self-debug' their actions in a multi-turn interaction and eventually complete the human user's request correctly.
:::

在图 3 中,我们展示一个 LLM 智能体如何与 Python 集成(即我们在 §3.2 中训练的 CodeActAgent),并在多轮交互中使用现有软件执行复杂任务。凭借其在预训练中学到的丰富 Python 知识,LLM 智能体可以自动导入正确的 Python 库来完成任务,无需用户提供工具或示例演示。如图 3 所示,CodeActAgent 可以使用 Pandas 下载并处理表格数据,使用 Scikit-Learn 进行机器学习的训练-测试数据划分和回归模型训练,并使用 Matplotlib 进行数据可视化。此外,使用交互式 Python 解释器执行代码可以产生自动化的错误信息,帮助 LLM 智能体在多轮交互中「自我调试」(self-debug)其动作,最终正确完成人类用户的请求。

### 3 赋能开源 LLM 智能体更擅长 CodeAct(Empowering Open-source LLM Agent to be Better at CodeAct)

::: en
The promising results achieved by CodeAct motivate us to build an open-source LLM agent that can both interact with environments through CodeAct and communicate with humans using language. To improve open-source LLMs' CodeAct capability, in §3.1, we introduce CodeActInstruct, an instruction finetuning dataset that contains agent-environment interaction trajectories. We discuss data selection procedures in §3.1 to promote improvement from interaction behavior. Additionally, we show that CodeAct can be used together with existing agent-user conversation data (§3.1) to balance the dialog capability of the resulting LLM. Our model CodeActAgent, finetuned from LLaMA-2 (Touvron et al., 2023) and Mistral-7B (Jiang et al., 2023) on a mixture of CodeActInstruct and general conversations, improves CodeAct performances without hurting LLM's general performance on a diverse suite of tasks (§3.2).
:::

CodeAct 取得的出色结果促使我们构建一个开源 LLM 智能体,它既能通过 CodeAct 与环境交互,又能用语言与人类沟通。为提升开源 LLM 的 CodeAct 能力,我们在 §3.1 中介绍 CodeActInstruct,一个包含智能体-环境交互轨迹的指令微调数据集。我们在 §3.1 中讨论数据筛选流程,以促进「从交互行为中改进」的能力。此外,我们证明 CodeAct 可以与现有的智能体-用户对话数据(§3.1)结合使用,以平衡所得 LLM 的对话能力。我们的模型 CodeActAgent 在 CodeActInstruct 与通用对话的混合数据上从 LLaMA-2(Touvron et al., 2023)和 Mistral-7B(Jiang et al., 2023)微调而来,在提升 CodeAct 性能的同时,不损害 LLM 在多样化任务套装上的通用性能(§3.2)。

### 3.1 CodeActInstruct:智能体-环境交互(CodeActInstruct: Agent-Environment Interactions)

::: en
We consider four main use cases in agent-environment interaction and repurpose five existing datasets across different domains to generate trajectories:
:::

我们考虑智能体-环境交互中的四种主要用例,并跨不同领域重新利用(repurpose)五个现有数据集来生成轨迹:

::: en
• Information Seeking: We use a training subset of HotpotQA (Yang et al., 2018) to generate information-seeking trajectories, where LLMs use the wikipedia search API (provided as a Python function) to search for information to answer questions.
:::

• 信息寻求(Information Seeking):我们使用 HotpotQA(Yang et al., 2018)的训练子集生成信息寻求轨迹,其中 LLM 使用 wikipedia 搜索 API(以 Python 函数形式提供)搜索信息来回答问题。

::: en
• Software Package (Tool) Usage: We use the training set of code generation problems in APPS (Hendrycks et al., 2021a) and math problems in MATH (Hendrycks et al., 2021b). The code generation tasks already involve importing packages and/or creating new tools by defining a new Python function. For MATH, we provide an in-context demonstration of importing Python packages (e.g., sympy for symbolic math) for problem-solving. • External Memory: We repurpose the training subset of WikiTableQuestion (Pasupat & Liang, 2015) and tweak it into two variants of tabular reasoning tasks that require accessing external memory: (1) SQL-based, requiring the LLM to interact with an SQL database through sqlite3 package to answer the question via SQL execution; (2) Pandas-based, requiring the model to interact with pandas tables to perform data operations (e.g., select, filter). Examples of instructions can be found in §G.3.1.
:::

• 软件包(工具)使用(Software Package (Tool) Usage):我们使用 APPS(Hendrycks et al., 2021a)中代码生成问题的训练集和 MATH(Hendrycks et al., 2021b)中的数学问题。代码生成任务本身已涉及导入包和/或通过定义新的 Python 函数来创建新工具。对于 MATH,我们提供一个导入 Python 包(如用于符号数学的 sympy)求解问题的上下文示例。• 外部记忆(External Memory):我们重新利用 WikiTableQuestion(Pasupat & Liang, 2015)的训练子集,将其改造成需要访问外部记忆的表格推理任务的两个变体:(1)基于 SQL 的变体,要求 LLM 通过 sqlite3 包与 SQL 数据库交互,通过执行 SQL 来回答问题;(2)基于 Pandas 的变体,要求模型与 pandas 表交互以执行数据操作(如选择 select、过滤 filter)。指令示例见 §G.3.1。

::: en
Figure 3: Example multi-turn interaction with Python packages using CodeActAgent (Mistral-7b). No in-context demonstrations are provided to the model. Some messages are omitted for space. See https://chat.xwang.dev/r/Vqn108G for complete interaction.
:::

**图 3**:使用 CodeActAgent(Mistral-7b)与 Python 包进行多轮交互的示例。未向模型提供任何上下文示例。为节省篇幅,部分消息已省略。完整交互见 https://chat.xwang.dev/r/Vqn108G。

::: en
• Robot Planning: We use ALFWorld (Shridhar et al., 2020), a text-only embodied environment simulator, to generate trajectories that use robot-control APIs (repurposed as Python function) to complete household tasks. Following MINT (Wang et al., 2023e), we provide an in-context demonstration to encourage the use of for-loop and if-statement code blocks to automate repetitive operations (e.g., searching for items by visiting different locations).
:::

• 机器人规划(Robot Planning):我们使用 ALFWorld(Shridhar et al., 2020)——一个纯文本的具身环境模拟器——生成使用机器人控制 API(改造为 Python 函数)完成家务任务的轨迹。遵循 MINT(Wang et al., 2023e),我们提供一个上下文示例,鼓励使用 for 循环和 if 语句代码块来自动化重复性操作(如通过访问不同位置来搜索物品)。

::: en
Data Down-sampling. We down-sample each dataset by keeping only the most challenging instances, aiming to make trajectory generation more efficient and cost-effective. Furthermore, it also helps remove simple instances that existing LLMs can already solve. The statistics of the filtered dataset can be found in Tab. A.9. Please refer to §G.1 for details about the down-sample process.
:::

**数据降采样(Data Down-sampling).** 我们对每个数据集降采样,只保留最具挑战性的实例,目的是让轨迹生成更高效、更具成本效益。此外,这也有助于移除现有 LLM 已能解决的简单实例。筛选后数据集的统计信息见附表 A.9。降采样流程详情请参见 §G.1。

::: en
Repurpose Data for Multi-turn Interaction. Some datasets (APPS, MATH, WikiTableQuestions) are initially single-turn problems that expect one solution per instruction, whereas, in a realistic agent use case, we often require multi-turn interaction to complete each task (Fig. 1 top). Following MINT (Wang et al., 2023e), we repurpose single-turn problems into multi-turn ones by allowing LLM to interact with the environment for multiple turns before it decides to submit one solution for evaluation. Specifically for code generation problems, we provide an in-context example to guide LLMs to test their solution on provided test cases before they submit the solution. Metrics from the original data will evaluate the submitted solution to determine its correctness. We include examples in §G.3.
:::

**将数据改造为多轮交互(Repurpose Data for Multi-turn Interaction).** 一些数据集(APPS、MATH、WikiTableQuestions)最初是单轮问题,每条指令只期望一个解答;而在现实的智能体用例中,我们往往需要多轮交互才能完成每个任务(图 1 上)。遵循 MINT(Wang et al., 2023e),我们把单轮问题改造为多轮问题:允许 LLM 在决定提交一个解答供评测之前与环境交互多轮。特别针对代码生成问题,我们提供一个上下文示例,引导 LLM 在提交解答之前先在提供的测试用例上测试其解答。原数据的指标将评测所提交解答的正确性。示例见 §G.3。

::: en
Trajectory Generation. We use MINT’s evaluation framework (Wang et al., 2023e) to generate interaction trajectories for the aforementioned datasets and determine the correctness of each trajectory. We run gpt-3.5-turbo-0613 from OpenAI, claude-1-instant and claude-2 from Anthropic on down-sampled data, except code generation, which we use a longer-context version of GPT-3.5 (gpt-3.5-turbo-0613-16k) due to the long-context requirement of the self-debugging process. On a subset of problems that none of these models can solve, we use gpt-4-0613 to generate trajectories.
:::

**轨迹生成(Trajectory Generation).** 我们使用 MINT 的评测框架(Wang et al., 2023e)为上述数据集生成交互轨迹并判定每条轨迹的正确性。我们在降采样后的数据上运行 OpenAI 的 gpt-3.5-turbo-0613 以及 Anthropic 的 claude-1-instant 和 claude-2;代码生成除外——由于自我调试过程对长上下文的要求,我们使用更长上下文版本的 GPT-3.5(gpt-3.5-turbo-0613-16k)。在所有这些模型都无法解决的一部分问题上,我们使用 gpt-4-0613 生成轨迹。

::: en
Enhancing Agent’s Capabilities of Improving from Interaction. We select a high-quality subset of all the generated trajectories from CodeActInstruct to promote the agent’s ability to improve the next action based on prior observations (e.g., self-debugging from code execution error message, a planning capability in Fig. 2). To achieve this, we selectively preserve those trajectories wherein the model initially encounters errors but rectifies these inaccuracies in later interactions. For these instances, the LLM typically engages in self-reflection following the initial error, thereby proactively enhancing its future actions. Other filtering details are discussed in §G.2. On all trajectories generated, we keep 411 trajectories from gpt-4-0613 and 6728 trajectories from gpt-3.5 and claude. The statistics of the resulting dataset CodeActInstruct are shown in Tab. 4.
:::

**增强智能体「从交互中改进」的能力(Enhancing Agent's Capabilities of Improving from Interaction).** 我们从 CodeActInstruct 生成的全部轨迹中挑选高质量子集,以促进智能体根据先前观察改进下一动作的能力(例如从代码执行错误信息中进行自我调试,即图 2 中的一种规划能力)。为此,我们选择性地保留那些模型最初遇到错误、但在后续交互中纠正了这些错误的轨迹。在这些实例中,LLM 通常会在初始错误之后进行自我反思(self-reflection),从而主动改进其后续动作。其他筛选细节在 §G.2 中讨论。在生成的全部轨迹中,我们保留了来自 gpt-4-0613 的 411 条轨迹和来自 gpt-3.5 与 claude 的 6728 条轨迹。最终数据集 CodeActInstruct 的统计信息见表 4。

::: en
Table 4: Statistics of our training mixture and comparison with prior work. Please refer to §3.1 for details about CodeActInstruct and general conversation data. Token statistics are computed using Llama-2 tokenizer.
:::

**表 4**:我们训练数据混合的统计信息及与先前工作的对比。CodeActInstruct 与通用对话数据的详情请参见 §3.1。token 统计使用 Llama-2 分词器计算。

::: en
Comparing CodeActInstruct with Prior Work. Compared with prior work AgentInstruct (Zeng et al., 2023) and FireAct (Chen et al., 2023a) that mainly focus using text as action, CodeActInstruct results in models that are more practical in real-world implementation, as such models using CodeAct can directly interact with Python interpreters and open-source toolkits (Fig. 3), reducing the development effort for action parsing and tool creations. CodeActInstruct is systematically constructed following the general agent framework (Fig. 2). It covers diverse domains (e.g., compared to FireAct that only considers QA-task and search API), contains quality data (e.g., promotes agent's capability of self-debug) and of larger size (3.8x / 3.5x more data trajectories and 5x / 19x more tokens compared to AgentInstruct / FireAct respectively in Tab. 4). As we empirically show in Tab. 5, the resulting model (same backbone) of CodeActInstruct achieves 24% and 119% relative improvement compared to AgentInstruct and FireAct.
:::

**将 CodeActInstruct 与先前工作比较(Comparing CodeActInstruct with Prior Work).** 先前工作 AgentInstruct(Zeng et al., 2023)和 FireAct(Chen et al., 2023a)主要使用文本作为动作;与之相比,CodeActInstruct 得到的模型在现实部署中更实用,因为使用 CodeAct 的此类模型可以直接与 Python 解释器和开源工具包交互(图 3),减少了动作解析和工具创建的开发工作量。CodeActInstruct 遵循通用智能体框架(图 2)系统地构建:它覆盖多样的领域(相比之下 FireAct 只考虑问答任务和搜索 API),包含高质量数据(例如促进智能体的自我调试能力),规模也更大(表 4 中,数据轨迹数分别是 AgentInstruct / FireAct 的 3.8 倍 / 3.5 倍,token 数分别是 5 倍 / 19 倍)。正如我们在表 5 中以实证展示的,CodeActInstruct 所得模型(相同骨干)相比 AgentInstruct 和 FireAct 分别取得 24% 和 119% 的相对提升。

::: en
CodeActInstruct Can Be Used With Existing Agent-User Conversation Data.
:::

**CodeActInstruct 可与现有的智能体-用户对话数据结合使用(CodeActInstruct Can Be Used With Existing Agent-User Conversation Data).**

::: en
We use a sub-sampled set of OpenOrca (Lian et al., 2023) that focuses on single-turn chain-of-thought (CoT) reasoning, ShareGPT (Anonymous, 2023; OpenChat, 2023) from two sources that contain multi-turn conversations between human and LLM, and CapyBara (LDJnr, 2023) that focuses on reasoning in multi-turn conversations. Statistics and down-sampling details can be found in Tab. 4 and §C.
:::

我们使用聚焦单轮思维链(CoT)推理的 OpenOrca(Lian et al., 2023)子采样集、来自两个来源、包含人与 LLM 多轮对话的 ShareGPT(Anonymous, 2023;OpenChat, 2023),以及聚焦多轮对话推理的 CapyBara(LDJnr, 2023)。统计与降采样细节见表 4 与附录 §C。

### 3.2 CodeActAgent 模型(CodeActAgent)

::: en
We fine-tune Llama-2 7B (Touvron et al., 2023) and Mistral 7B (Jiang et al., 2023) on a mixture of CodeActInstruct and general conversations (Tab. 4) to obtain CodeActAgent.
:::

我们在 CodeActInstruct 与通用对话的混合数据(表 4)上微调 Llama-2 7B(Touvron et al., 2023)和 Mistral 7B(Jiang et al., 2023),得到 CodeActAgent。

::: en
Training Setup. We perform full-parameter supervised fine-tuning with a sequence length of 4,096 tokens for Llama-2 and 16,384 for Mistral. Please refer to §D for more details.
:::

**训练设置(Training Setup).** 我们进行全参数监督微调,序列长度对 Llama-2 为 4,096 个 token,对 Mistral 为 16,384 个 token。更多细节请参见 §D。

::: en
Evaluation Setup. We use MINT (Wang et al., 2023e) to evaluate LLMs with CodeAct on a diverse range of agent tasks. CodeActAgent has some training domains overlapping with MINT's evaluation (i.e., MINT includes ALFWorld and MATH), hence we report separate numbers for MINT's in- and out-of-domain performance. Unless otherwise specified, we measure MINT tasks' success rates with interaction turn $k = 5$. We also evaluate out-of-domain agent tasks using text actions from MiniWob++ (computer tasks, (Kim et al., 2023)) and ScienceWorld (text-based simulator for elementary science curriculum, (Wang et al., 2022a)) to test whether CodeActAgent can generalize to different action formats. Finally, we include a suite of general LLM evaluation tasks to assess general capability: MMLU (Hendrycks et al., 2020) for knowledge-based QA, HumanEval (Chen et al., 2021) for single-turn code-generation, GSM8K (Cobbe et al., 2021) for single-turn tool-free math reasoning, and MTBench (Zheng et al., 2023) for instruction-following.
:::

**评测设置(Evaluation Setup).** 我们使用 MINT(Wang et al., 2023e)在多样化的智能体任务上评测使用 CodeAct 的 LLM。CodeActAgent 的一些训练领域与 MINT 的评测重叠(即 MINT 包含 ALFWorld 和 MATH),因此我们分别为 MINT 的域内与域外性能报告数字。除非另有说明,我们以交互轮数 $k = 5$ 测量 MINT 任务的成功率。我们还使用来自 MiniWob++(计算机任务,(Kim et al., 2023))和 ScienceWorld(小学科学课程的文本模拟器,(Wang et al., 2022a))的文本动作来评测域外智能体任务,以检验 CodeActAgent 能否泛化到不同的动作格式。最后,我们纳入一组通用 LLM 评测任务来评估通用能力:MMLU(Hendrycks et al., 2020)评测基于知识的问答,HumanEval(Chen et al., 2021)评测单轮代码生成,GSM8K(Cobbe et al., 2021)评测单轮无工具数学推理,MTBench(Zheng et al., 2023)评测指令遵循。

::: en
CodeActAgent Excels in CodeAct Task. As shown in Tab. 5, CodeActAgent (both variants) perform better than all evaluated open-source LLMs on both the in- and out-of-domain subsets of MINT. On M3ToolEval, we find CodeActAgent (Mistral) outperforms open-source LLMs of similar size (7B and 13B) and even reaches similar performance to those 70B models (Tab. 3). Surprisingly, no improvement is observed for the Llama-2 variant. We discuss potential reasons in §H.
:::

**CodeActAgent 在 CodeAct 任务上表现出色(CodeActAgent Excels in CodeAct Task).** 如表 5 所示,CodeActAgent(两个变体)在 MINT 的域内和域外子集上都优于所有被评测的开源 LLM。在 M3ToolEval 上,我们发现 CodeActAgent(Mistral)优于同等规模(7B 与 13B)的开源 LLM,甚至达到与那些 70B 模型相近的性能(表 3)。出乎意料的是,Llama-2 变体未观察到提升。我们在 §H 中讨论可能的原因。

::: en
CodeActAgent Generalizes to Text Action. When evaluated on out-of-domain text actions, CodeActAgent (LLaMA2, 7B), which has never been optimized for text action, achieves comparable performance to AgentLM-7B (Zeng et al., 2023) which has explicit tuning for text actions.
:::

**CodeActAgent 泛化到文本动作(CodeActAgent Generalizes to Text Action).** 在域外文本动作上评测时,从未针对文本动作优化过的 CodeActAgent(LLaMA2, 7B)取得了与针对文本动作做过显式调优的 AgentLM-7B(Zeng et al., 2023)相当的性能。

::: en
CodeActAgent Maintains or Improves the Performance on General LLM Tasks. In Tab. 5, we find that CodeActAgent (both variants) performs better on generic LLM tasks we tested, except for a slight degradation on MMLU for CodeActAgent (Mistral, 7B).
:::

**CodeActAgent 在通用 LLM 任务上保持或改进性能(CodeActAgent Maintains or Improves the Performance on General LLM Tasks).** 在表 5 中,我们发现 CodeActAgent(两个变体)在我们测试的通用 LLM 任务上表现更好,唯独 CodeActAgent(Mistral, 7B)在 MMLU 上略有下降。

::: en
Ablation Study. Tab. A.8 presents ablation experiments to determine the importance of CodeActInstruct and general conversations. Both CodeActInstruct and general conversations contribute to agent tasks, while general conversations are essential to maintain performance on general tasks.
:::

**消融研究(Ablation Study).** 附表 A.8 给出了确定 CodeActInstruct 与通用对话重要性的消融实验。CodeActInstruct 与通用对话都对智能体任务有贡献,而通用对话对保持通用任务上的性能至关重要。

### 4 相关工作(Related Work)

### 4.1 LLM 智能体中的动作模块(Action Module in LLM Agents)

::: en
As detailed in (Wang et al., 2023b), LLM-based autonomous agents are typically structured around four components: customized profiles (Park et al., 2023; Qian et al., 2023), longterm memory capabilities (Zhu et al., 2023; Fischer, 2023), reasoning and planning algorithms (Wei et al., 2022; Chen et al., 2023d), and, most crucially, action modules. The action modules are key to facilitating LLM agents to effectively interact with external entities, including humans (Lee et al., 2022) and tools (Qin et al., 2023a) in the environment (Wang et al., 2023e; Yang et al., 2024a). In this study, we address the critical problem of standardizing the action space for LLM agents. We further discuss the difference between CodeAct and the line of work that uses code generation for problem-solving in §A. We notice a concurrent study TaskWeaver (Qiao et al., 2023) similarly endorses the use of code. We discuss the principal distinctions in §B.
:::

如 (Wang et al., 2023b) 所详述,基于 LLM 的自主智能体通常围绕四个组件构建:定制的画像(profiles)(Park et al., 2023;Qian et al., 2023)、长期记忆能力(Zhu et al., 2023;Fischer, 2023)、推理与规划算法(Wei et al., 2022;Chen et al., 2023d),以及最关键的动作模块。动作模块是让 LLM 智能体能够有效地与环境中的外部实体(包括人类(Lee et al., 2022)与工具(Qin et al., 2023a))交互的关键(Wang et al., 2023e;Yang et al., 2024a)。在本研究中,我们解决为 LLM 智能体标准化动作空间这一关键问题。我们在 §A 中进一步讨论 CodeAct 与「使用代码生成做问题求解」这一工作路线之间的区别。我们注意到同期工作 TaskWeaver(Qiao et al., 2023)同样支持使用代码。我们在 §B 中讨论主要区别。

### 4.2 改进 LLM 智能体(Improving LLM Agents)

::: en
Two primary methods for enhancing LLM agents are prompt engineering and instruction tuning, as surveyed by (Wang et al., 2023b). For prompt engineering (Liu et al., 2023a), numerous strategies have been introduced to improve the chain-of-thought reasoning (Wei et al., 2022), including self-consistency-based reasoning (Wang et al., 2022b; Chen et al., 2023d) and tree-based approaches (Yao et al., 2023a). Moreover, LLMs can be strategically prompted to reflect on previous plans (Yao et al., 2023b; Wang et al., 2023f; Zhang et al., 2023), enabling them to refine initial actions through trial and error. Contrast to prompt engineering, instruction tuning intrinsically enhances LLMs (Chung et al., 2022), particularly in their agent capabilities (Zeng et al., 2023; Chen et al., 2023a). For effective training, human annotators can curate expert demonstrations for specific agent tasks, such as web browsing (Yao et al., 2022a; Nakano et al., 2021). To minimize human annotation efforts, prior work creates synthetic datasets using stronger LLMs to distill agent capabilities into local models, focusing on tool usage (Qin et al., 2023b), interaction (Chen et al., 2023c), and social skills (Liu et al., 2023b). CodeActInstruct aligns with the latter approach and creates datasets using stronger LLMs.
:::

如 (Wang et al., 2023b) 所综述,增强 LLM 智能体的两种主要方法是提示工程(prompt engineering)和指令微调(instruction tuning)。对于提示工程(Liu et al., 2023a),已有众多策略被提出以改进思维链推理(Wei et al., 2022),包括基于自我一致性的推理(Wang et al., 2022b;Chen et al., 2023d)和基于树的方法(Yao et al., 2023a)。此外,可以通过策略性地提示 LLM 反思先前的计划(Yao et al., 2023b;Wang et al., 2023f;Zhang et al., 2023),使其通过试错来改进初始动作。与提示工程相对,指令微调从内在提升 LLM(Chung et al., 2022),尤其是其智能体能力(Zeng et al., 2023;Chen et al., 2023a)。为了有效训练,人类标注者可以为特定智能体任务(如网页浏览(Yao et al., 2022a;Nakano et al., 2021))策划专家示范。为尽量减少人工标注,先前工作使用更强的 LLM 创建合成数据集,把智能体能力蒸馏到本地模型中,聚焦工具使用(Qin et al., 2023b)、交互(Chen et al., 2023c)和社交技能(Liu et al., 2023b)。CodeActInstruct 与后一种做法一致,使用更强的 LLM 来创建数据集。

### 5 结论(Conclusions)

::: en
This work introduces CodeAct that employs executable Python code for the LLM agent’s action, which is advantageous over using text or JSON action, especially in complex scenarios. We collect CodeAct-focused multi-turn interaction trajectories CodeActInstruct for instruction tuning, and train CodeActAgent that is specially designed for seamless integration with Python and can execute sophisticated tasks (e.g., model training) leveraging existing Python packages and autonomously rectifying errors through self-debugging.
:::

本工作提出 CodeAct,它使用可执行的 Python 代码作为 LLM 智能体的动作,优于使用文本或 JSON 动作,在复杂场景中尤甚。我们收集了聚焦 CodeAct 的多轮交互轨迹 CodeActInstruct 用于指令微调,并训练了 CodeActAgent——它为与 Python 无缝集成而专门设计,能够利用现有 Python 包执行复杂任务(如模型训练),并通过自我调试自主纠正错误。

::: en
Acknowledgement. We thank the anonymous reviewers for their suggestions and comments. This research is based upon work supported by U.S. DARPA ECOLE Program No. HR00112390060 and U.S. DARPA ITM Program No. FA8650-23-C-7316 and KAIROS Program No. FA8750-19-2-1004. The views and conclusions contained herein are those of the authors and should not be interpreted as necessarily representing the official policies, either expressed or implied, of DARPA, or the U.S. Government. The U.S. Government is authorized to reproduce and distribute reprints for governmental purposes notwithstanding any copyright annotation therein. This work used the Delta system at the National Center for Supercomputing Applications through allocation CIS230256 from the Advanced Cyberinfrastructure Coordination Ecosystem: Services & Support (ACCESS, Boerner et al. 2023) program, which is supported by National Science Foundation grants #2138259, #2138286, #2138307, #2137603, and #2138296.
:::

**致谢(Acknowledgement).** 我们感谢匿名评审的建议与意见。本研究基于美国 DARPA ECOLE 项目(编号 HR00112390060)、美国 DARPA ITM 项目(编号 FA8650-23-C-7316)和 KAIROS 项目(编号 FA8750-19-2-1004)支持的工作。本文所含观点与结论属于作者,不应被解释为必然代表 DARPA 或美国政府的官方政策(无论明示或暗示)。美国政府有权为政府目的复制和分发再版,而不受其中任何版权标注的限制。本工作使用了国家超级计算应用中心(NCSA)的 Delta 系统(通过 ACCESS(Advanced Cyberinfrastructure Coordination Ecosystem: Services & Support,Boerner et al. 2023)计划的分配编号 CIS230256),该计划由美国国家科学基金会资助(编号 #2138259、#2138286、#2138307、#2137603、#2138296)。

::: en
Impact Statement. This paper presents work whose goal is to advance LLM-based autonomous agents that can communicate with humans through natural language and assist human users by performing tasks in environments on behalf of humans. In this section, we discuss potential societal consequences, limitations, and future work related to our work and its goal.
:::

**影响陈述(Impact Statement).** 本文提出的工作,其目标是推进能够通过自然语言与人类沟通、并代表人类在环境中执行任务来协助人类用户的基于 LLM 的自主智能体。在本节中,我们讨论与本工作及其目标相关的潜在社会影响、局限与未来工作。

::: en
CodeActAgent is an initial prototype of an autonomous agent and still has several practical limitations. For example, it may suffer from hallucination commonly seen in LLMs (e.g., imagine the content of a variable without actually printing it out), suggesting the need for subsequent alignment (Ouyang et al., 2022) for further improvements.
:::

CodeActAgent 是自主智能体的一个初始原型,仍有若干实际局限。例如,它可能受到 LLM 中常见的幻觉(hallucination)困扰(例如,并未实际打印出变量就臆测其内容),这表明需要后续的对齐(alignment)(Ouyang et al., 2022)来进一步改进。

::: en
Despite being a prototype, CodeActAgent has already demonstrated limited self-improving capability (e.g., self-debug error messages to improve its action) and the ability to interact with environments. Future work may build upon CodeActAgent to develop better agents by having them perform extensive interactions within a given environment and iteratively bootstrap their self-improving capability to learn to improve from past mistakes. More powerful agents, as results of such algorithms, are potentially beneficial for solving a wide range of real-world problems (e.g., theorem proving, drug discovery). As extensively discussed in (Eloundou et al., 2023), a fully autonomous agent may transform the current landscape of the labor market and impact the jobs of existing workers.
:::

尽管只是原型,CodeActAgent 已经展示了有限的自改进能力(例如,对错误信息进行自我调试以改进其动作)和与环境交互的能力。未来工作可以在 CodeActAgent 的基础上开发更好的智能体:让它们在给定环境内进行大量交互,并迭代式地自举(bootstrap)其自改进能力,学会从过去的错误中改进。作为此类算法成果的更强大智能体,潜在地有益于解决广泛的现实世界问题(如定理证明、药物发现)。正如 (Eloundou et al., 2023) 的广泛讨论,完全自主的智能体可能改变当前劳动力市场的格局,并影响现有工人的工作。

::: en
Furthermore, since CodeAct directly grants access for the agent to freely execute code in a sandbox environment, in the worst scenario (e.g., in Sci-Fi movies), such an agent may potentially break free of the sandbox restriction and cause harm to the world through cyber-attack, highlighting the need for future work to design better safety mechanism to safeguard autonomous agents (Tang et al., 2024).
:::

此外,由于 CodeAct 直接授权智能体在沙箱环境中自由执行代码,在最坏的情形下(例如科幻电影中),此类智能体有可能挣脱沙箱限制,通过网络攻击对世界造成危害,这凸显了未来工作需要设计更好的安全机制来保护自主智能体(Tang et al., 2024)。

## 要点速览

- 动作空间设计是 Agent 的基础模式之一:CodeAct 用可执行 Python 代码统一动作格式,一个动作就是一段可运行、可解释的程序。
- 解释器即工具层:执行结果与报错自动返回上下文,模型在多轮交互中动态修订或发出新动作,并为自我调试(self-debug)提供现成反馈。
- 代码原生支持控制流与数据流:一个 for 循环即可把同一工具序列(前一工具的输出作为后一工具的输入)作用于所有输入;文本/JSON 动作须对每个输入分别调用。
- 四大优势:自动反馈、复用现有 Python 包、预训练代码数据丰富、控制/数据流;③④ 由 17 个 LLM 的对照实验验证,①② 由 CodeActAgent 演示(§2.4)。
- API-Bank 原子调用(消融了控制/数据流)上,大多数 LLM 用 CodeAct 相当或更优;开源模型收益最大,闭源模型的 JSON 较强或因定向微调。
- M3ToolEval(82 个人工构建任务):**12**/17 个模型的成功率与 **12**/17 个的平均轮数由 CodeAct 最优;gpt-4-1106-preview 比次优的文本动作高 **20.7%**(绝对值)、平均少 **2.1** 轮。
- 开源/闭源鸿沟:CodeAct 下最好的开源模型仅 **13.4%**,最好的闭源 gpt-4-1106-preview 达 **74.4%**;引言报告成功率最高提升 **20%**、所需动作最多减少 **30%**。
- CodeActInstruct:共 **7,139** 条多轮轨迹(表 4),覆盖信息寻求/软件包使用/外部记忆/机器人规划四类用例;特意保留「先犯错后纠正」的轨迹来训练从交互中改进的能力。
- CodeActAgent(LLaMA-2 / Mistral-7B 全参微调,序列长 **4,096** / **16,384**):MINT 域内外均超所有被测开源 LLM,Mistral 版在 M3ToolEval 上追平 70B 模型;相对 AgentInstruct / FireAct 提升 **24%** / **119%**(数据量为 **3.8x** / **3.5x**,token 为 **5x** / **19x**)。
- 局限与安全:原型仍会幻觉(未打印变量就臆测内容);允许在沙箱内自由执行代码存在被绕过的风险,作者呼吁为自主智能体设计更强的安全机制。
