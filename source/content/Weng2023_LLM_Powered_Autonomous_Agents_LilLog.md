---
title: "LLM Powered Autonomous Agents"
title_zh: "LLM Powered Autonomous Agents:由 LLM 驱动的自主智能体"
authors: Lilian Weng
venue: "Lil'Log · 2023-06-23"
kind: blog
tags: 自主智能体, 智能体规划, 智能体记忆, 工具使用, 上下文学习
summary: 作者把 LLM 驱动的自主智能体拆解为规划、记忆、工具使用三个核心组件,逐一梳理代表工作与关键技术,并以案例研究和三大挑战收尾。
---

## 导读

本文出自 Lilian Weng 的个人博客 Lil'Log,发表于 2023 年 6 月 23 日,是智能体(agent)方向的早期综述性博文。作者的核心论点是:LLM 的潜力不止于生成文笔良好的文案、故事、散文与程序,它完全可以被看作一个强大的通用问题求解器;以 LLM 为核心控制器、辅以若干关键组件,就能构成一个自主智能体系统。作者把这个系统拆为三个组件,即规划、记忆与工具使用:规划负责子目标分解与反思完善;记忆区分短期(即上下文学习)与长期(外部向量存储加快速检索);工具使用则通过调用外部 API,补足模型权重之外的信息,如当前信息与代码执行能力。

围绕这一框架,博文逐节梳理代表工作:规划部分涵盖思维链(CoT)、Tree of Thoughts、LLM+P,以及 ReAct、Reflexion、Chain of Hindsight、Algorithm Distillation 等自我改进方法;记忆部分介绍人脑记忆的分类,并比较五种近似最近邻算法;工具使用部分讨论 MRKL、TALM、Toolformer、HuggingGPT 与 API-Bank;案例研究部分分析 ChemCrow、自主科学实验智能体、Generative Agents 模拟,以及 AutoGPT 与 GPT-Engineer 两个概念验证项目。文末,作者归纳了三大挑战:有限的上下文长度、长期规划与任务分解的困难、自然语言接口的可靠性。

对课程第一讲(导论)而言,这篇博文提供了把各篇论文放进同一张地图的框架:ReAct 与 Reflexion 对应「自我反思」一节;Toolformer 与 Gorilla 对应「工具使用」一节;Generative Agents 是记忆、规划、反思协同工作的完整案例;MemGPT 的分级记忆设计则与「记忆」一节的外部向量存储思路相互印证。先读这篇博文建立整体图景,再进入各篇论文,能更清楚地看到每项工作分别在三组件框架中解决哪个问题。

## 全文中译

*(Lil'Log,2023 年 6 月 23 日;作者:Lilian Weng)*

以 LLM(大语言模型)为核心控制器来构建智能体,是一个很酷的想法。AutoGPT、GPT-Engineer 与 BabyAGI 等若干概念验证 demo,已经成为颇具启发性的示例。LLM 的潜力并不止于生成文笔良好的文案、故事、散文和程序;它完全可以被看作一个强大的通用问题求解器。

### 智能体系统概览(Agent System Overview)

在一个由 LLM 驱动的自主智能体系统中,LLM 充当智能体的大脑,并由若干关键组件辅助:

- **规划(Planning)**
  - 子目标与分解:智能体把大型任务拆分为更小、更易于管理的子目标,从而能高效处理复杂任务。
  - 反思与完善:智能体可以对过去的动作做自我批评与自我反思,从错误中学习并为后续步骤做出改进,从而提高最终结果的质量。
- **记忆(Memory)**
  - 短期记忆:我会把所有的上下文学习(in-context learning,参见提示词工程)都视为在利用模型的短期记忆来学习。
  - 长期记忆:为智能体提供在长时间范围内保留并召回(无限)信息的能力,通常借助外部向量存储与快速检索来实现。
- **工具使用(Tool use)**
  - 智能体学会调用外部 API,以获取模型权重中缺失的额外信息(权重在预训练之后往往难以更改),包括当前信息、代码执行能力、对专有信息源的访问等。

*(LLM 驱动的自主智能体系统概览。)*

### 组件一:规划(Component One: Planning)

一项复杂的任务通常包含许多步骤。智能体需要知道这些步骤是什么,并提前做好规划。

#### 任务分解(Task Decomposition)

思维链(chain of thought,CoT;Wei et al. 2022)已成为一种提升模型在复杂任务上表现的标准提示技术。模型被指示「逐步思考」(think step by step),以利用更多的测试时计算,把困难任务分解为更小、更简单的步骤。CoT 把大任务转化为多个可管理的任务,也为解读模型的思考过程提供了一条线索。

思维树(Tree of Thoughts,Yao et al. 2023)对 CoT 加以扩展,在每一步探索多种推理可能性。它先把问题分解为多个思考步骤,再在每一步生成多个想法,从而构成一棵树。搜索过程可以采用 BFS(广度优先搜索)或 DFS(深度优先搜索),每个状态由一个分类器(通过提示实现)或多数投票来评估。

任务分解可以通过三种方式完成:(1)用简单提示让 LLM 来做,例如 "Steps for XYZ.\n1." 或 "What are the subgoals for achieving XYZ?";(2)使用针对特定任务的指令,例如写小说时用 "Write a story outline.";(3)引入人类输入。

另一种相当不同的思路 LLM+P(Liu et al. 2023)依靠外部经典规划器来完成长程规划。该方法以规划域定义语言(Planning Domain Definition Language,PDDL)作为中间接口来描述规划问题:LLM 先 (1)把问题翻译为「Problem PDDL」,再 (2)请求一个经典规划器基于已有的「Domain PDDL」生成 PDDL 计划,最后 (3)把 PDDL 计划翻译回自然语言。从本质上说,规划这一步被外包给了外部工具,其前提是领域特定的 PDDL 与合适的规划器均可获得——这在某些机器人场景中很常见,但在许多其他领域中并非如此。

#### 自我反思(Self-Reflection)

自我反思是让自主智能体得以迭代改进的重要机制:通过完善过去的动作决策、纠正以前的错误来不断进步。在试错不可避免的真实世界任务中,它发挥着关键作用。

ReAct(Yao et al. 2023)把推理与行动整合到 LLM 之中,做法是把动作空间扩展为任务特定的离散动作与语言空间的组合:前者让 LLM 能与环境交互(例如调用 Wikipedia 搜索 API),后者则促使 LLM 用自然语言生成推理轨迹。

ReAct 的提示模板为 LLM 内置了显式的思考步骤,大致格式如下:

```
Thought: ...
Action: ...
Observation: ...
... (Repeated many times)
```

*(知识密集型任务(如 HotpotQA、FEVER)与决策任务(如 AlfWorld Env、WebShop)的推理轨迹示例。图源:Yao et al. 2023)*

在知识密集型任务与决策任务两类实验中,ReAct 的表现都优于去掉了 Thought: … 步骤的 Act-only 基线。

Reflexion(Shinn & Labash 2023)是一个为智能体配备动态记忆与自我反思能力、以提升推理技能的框架。Reflexion 采用标准的强化学习(reinforcement learning,RL)设置:奖励模型只提供简单的二元奖励;动作空间沿用 ReAct 的设定,即在任务特定动作空间之上加入语言,以支持复杂的推理步骤。在每个动作 $a_t$ 之后,智能体计算一个启发式量 $h_t$,并可根据自我反思的结果,选择性地重置环境、开始新一轮尝试。

*(Reflexion 框架示意图。图源:Shinn & Labash, 2023)*

启发式函数用于判断轨迹何时低效或含有幻觉(hallucination)、应当被终止。低效规划指耗时过长却仍未成功的轨迹;幻觉被定义为:环境中连续出现一串相同的动作、且每次都导向相同观察的情形。

自我反思的生成方式是向 LLM 展示两个示例(two-shot),每个示例是一对「失败轨迹,以及用于指导未来计划调整的理想反思」。随后,这些反思会被加入智能体的工作记忆,最多保留三条,作为查询 LLM 时的上下文。

*(AlfWorld Env 与 HotpotQA 上的实验。在 AlfWorld 中,幻觉是比低效规划更常见的失败原因。图源:Shinn & Labash, 2023)*

Chain of Hindsight(CoH;Liu et al. 2023)鼓励模型改进自己的输出:显式地向模型展示一串过去的输出,并为每一条标注反馈。人类反馈数据是一个集合 $D_h = \{(x, y_i, r_i, z_i)\}_{i=1}^n$,其中 $x$ 是提示,每个 $y_i$ 是一次模型补全,$r_i$ 是人对 $y_i$ 的评分,$z_i$ 是对应的人类事后(hindsight)反馈。假设反馈元组按奖励排序,即 $r_n \geq r_{n-1} \geq \dots \geq r_1$。该过程是监督微调:数据是形如 $\tau_h = (x, z_i, y_i, z_j, y_j, \dots, z_n, y_n)$ 的序列,其中 $\leq i \leq j \leq n$*(译注:原文如此,按上下文应为 $1 \leq i \leq j \leq n$)*。模型被微调为:在以序列前缀为条件的情形下只预测 $y_n$,使模型能够基于反馈序列进行自我反思,产生更好的输出。测试时,模型还可以选择与人类标注员进行多轮指令交互。

为避免过拟合,CoH 增加了一个正则化项,用于最大化预训练数据集的对数似然。为避免走捷径与照抄(因为反馈序列中存在大量常见词),训练时会随机遮掩 0% - 5% 的过去 token。

他们实验所用的训练数据集,由 WebGPT 比较数据、基于人类反馈的摘要数据与人类偏好数据集组合而成。

*(经过 CoH 微调后,模型能够按指令在序列中产生逐步改进的输出。图源:Liu et al. 2023)*

CoH 的想法是:把一系列逐步改进的输出历史放进上下文,并训练模型顺着这一趋势产生更好的输出。算法蒸馏(Algorithm Distillation,AD;Laskin et al. 2023)把同样的想法应用到强化学习任务的跨回合(episode)轨迹上:一个算法被封装在以长历史为条件的策略之中。考虑到智能体会与环境交互许多次,且在每个回合中都稍有进步,AD 把这种学习历史拼接起来喂给模型,因此我们可以预期,下一个预测动作会比之前的尝试表现得更好。其目标是学习强化学习这个过程本身,而不是训练一个特定任务的策略。

*(Algorithm Distillation(AD)的工作原理示意图。图源:Laskin et al. 2023)*

该论文假设:任何能生成一组学习历史的算法,都可以通过对动作做行为克隆(behavioral cloning)而蒸馏进一个神经网络。历史数据由一组源策略生成,每个源策略针对特定任务训练。在训练阶段,每次 RL 运行中随机采样一个任务,并用多回合历史的一个子序列来训练,使学到的策略与具体任务无关。

现实中模型的上下文窗口长度有限,因此回合必须足够短,才能构造出多回合历史。要学到一个接近最优的上下文内 RL 算法,2-4 个回合的多回合上下文是必需的;上下文内 RL 的涌现需要足够长的上下文。

与三个基线相比——包括 ED(专家蒸馏,用专家轨迹而非学习历史做行为克隆)、源策略(用 UCB 生成用于蒸馏的轨迹)与 RL²(Duan et al. 2017;因需要在线 RL 而被用作性能上限)——AD 展示了上下文内 RL 的效果:尽管只使用离线 RL,性能却接近 RL²,而且比其他基线学习快得多。当以源策略的部分训练历史为条件时,AD 的改进速度也远快于 ED 基线。

*(在需要记忆与探索的环境中,AD、ED、源策略与 RL² 的比较。只给予二元奖励。源策略在 "dark" 环境中用 A3C 训练,在水迷宫(watermaze)中用 DQN 训练。图源:Laskin et al. 2023)*

### 组件二:记忆(Component Two: Memory)

(特别感谢 ChatGPT 帮我起草了本节。在与 ChatGPT 的对话中,我学到了很多关于人脑、以及支持快速 MIPS 的数据结构的知识。)

#### 记忆的类型(Types of Memory)

记忆可以定义为获取、存储、保留并在此后提取信息的过程。人脑中有若干种记忆类型。

- **感觉记忆(Sensory Memory)**:这是记忆最早的阶段,能在原始刺激结束后保留感觉信息(视觉、听觉等)的印象。感觉记忆通常只持续几秒钟。其子类包括图像记忆(iconic memory,视觉)、声像记忆(echoic memory,听觉)与触觉记忆(haptic memory,触觉)。
- **短期记忆(Short-Term Memory,STM)或工作记忆(Working Memory)**:存储我们当下意识到、且为完成学习与推理等复杂认知任务所需的信息。一般认为,短期记忆的容量约为 7 个条目(Miller 1956),持续 20-30 秒。
- **长期记忆(Long-Term Memory,LTM)**:长期记忆能把信息存储极长的时间,从几天到数十年不等,且存储容量近乎无限。长期记忆有两个子类:
  - 外显/陈述性记忆(Explicit / declarative memory):对事实与事件的记忆,指那些可以有意识回忆起来的记忆,包括情景记忆(episodic memory,事件与经历)与语义记忆(semantic memory,事实与概念)。
  - 内隐/程序性记忆(Implicit / procedural memory):这类记忆是无意识的,涉及自动执行的技能与例行程序,例如骑自行车或在键盘上打字。

*(人类记忆的分类。)*

我们可以大致建立如下映射:

- 感觉记忆对应于为原始输入(文本、图像或其他模态)学习嵌入表示;
- 短期记忆对应于上下文学习。它短暂且有限,受 Transformer 有限的上下文窗口长度所约束;
- 长期记忆对应于智能体在查询时可以访问的外部向量存储,可通过快速检索来读取。

#### 最大内积搜索(Maximum Inner Product Search,MIPS)

外部记忆可以缓解有限注意力跨度的限制。一个标准做法,是把信息的嵌入表示保存到一个支持快速最大内积搜索(maximum inner-product search,MIPS)的向量数据库中。为优化检索速度,常见的选择是近似最近邻(approximate nearest neighbors,ANN)算法:返回近似的前 k 个最近邻,以损失少量精度为代价换取巨大的速度提升。

以下几种是用于快速 MIPS 的常见 ANN 算法:

- **LSH(Locality-Sensitive Hashing,局部敏感哈希)**:它引入一种哈希函数,使相似的输入项以高概率被映射到同一个桶中,而桶的数量远小于输入的数量。
- **ANNOY(Approximate Nearest Neighbors Oh Yeah)**:其核心数据结构是随机投影树(random projection trees),即一组二叉树:每个非叶节点代表一个把输入空间对半分开的超平面,每个叶节点存储一个数据点。这些树是独立且随机地构建的,因此在某种程度上类似哈希函数。ANNOY 的搜索会在所有树中进行,迭代地在最接近查询的那一半里搜索,然后聚合结果。其思想与 KD 树颇有渊源,但可扩展性强得多。
- **HNSW(Hierarchical Navigable Small World,分层可导航小世界)**:其灵感来自小世界网络的想法——大多数节点可以经由少数几步从任意其他节点到达,例如社交网络的「六度分隔」特性。HNSW 构建这些小世界图的分层结构:底层包含实际数据点,中间层创建快捷方式以加速搜索。执行搜索时,HNSW 从顶层的一个随机节点出发,朝目标导航;当无法更接近目标时,就下移到下一层,直至到达底层。上层中的每一步移动都可能跨过数据空间中的大段距离,下层中的每一步则会提升搜索质量。
- **FAISS(Facebook AI Similarity Search)**:它基于如下假设:在高维空间中,节点间的距离服从高斯分布,因此数据点之间应当存在聚类。FAISS 通过把向量空间划分成多个簇来做向量量化,然后在簇内进一步细化量化。搜索先用粗量化找到候选簇,再用更细的量化深入每个簇内查找。
- **ScaNN(Scalable Nearest Neighbors)**:ScaNN 的主要创新是各向异性向量量化(anisotropic vector quantization)。它把数据点 $x_i$ 量化为 $\tilde{x}_i$,使得内积 $\langle q, x_i \rangle$ 尽可能接近原有的距离 $\angle q, \tilde{x}_i$*(译注:原文如此,此处疑应为 $\langle q, \tilde{x}_i \rangle$)*,而不是去挑选最接近的量化质心点。

*(各 MIPS 算法的比较,以 recall@10 衡量。图源:Google Blog, 2020)*

更多 MIPS 算法与性能比较,可查看 ann-benchmarks.com。

### 组件三:工具使用(Component Three: Tool Use)

工具使用是人类一项了不起的、赖以区别于其他物种的特征。我们创造、修改并利用外部物件,去做超出我们身体与认知极限的事情。为 LLM 配备外部工具,可以显著扩展模型能力。

*(一张海獭漂浮在水中、用石头敲开贝壳的照片。虽然其他一些动物也会使用工具,但其复杂程度无法与人类相提并论。图源:Animals using tools)*

MRKL(Karpas et al. 2022),全称「Modular Reasoning, Knowledge and Language(模块化推理、知识与语言)」,是一种面向自主智能体的神经符号架构。MRKL 系统包含一组「专家」模块,而通用 LLM 充当路由器,把询问路由到最合适的专家模块。这些模块既可以是神经的(如深度学习模型),也可以是符号的(如数学计算器、货币转换器、天气 API)。

他们做了一个微调 LLM 调用计算器的实验,以算术作为测试用例。实验表明,以文字表述的数学题比明确列出的数学题更难求解,因为 LLM(7B Jurassic1-large 模型)无法可靠地为基础四则运算抽取正确的参数。这一结果凸显出:当外部符号工具能够可靠工作时,知道何时以及如何使用工具就变得至关重要,而这由 LLM 自身的能力决定。

TALM(Tool Augmented Language Models;Parisi et al. 2022)与 Toolformer(Schick et al. 2023)都通过微调让 LM 学会使用外部工具 API。数据集依据「新增的 API 调用标注能否提升模型输出质量」来扩展。更多细节参见提示词工程一文的「External APIs」一节。

ChatGPT 插件与 OpenAI API 的函数调用(function calling),是 LLM 增强了工具使用能力并在实践中运转的良好范例。工具 API 的集合既可以由其他开发者提供(如插件),也可以自行定义(如函数调用)。

HuggingGPT(Shen et al. 2023)是一个以 ChatGPT 作为任务规划器的框架:根据模型描述在 HuggingFace 平台上选择可用模型,并基于执行结果归纳总结回复。

*(HuggingGPT 的工作原理示意图。图源:Shen et al. 2023)*

该系统由 4 个阶段构成:

(1)任务规划:LLM 充当大脑,把用户请求解析成多个任务。每个任务关联四个属性:任务类型、ID、依赖与参数。他们用少样本示例引导 LLM 做任务解析与规划。其提示词为:

> The AI assistant can parse user input to several tasks: [{"task": task, "id", task_id, "dep": dependency_task_ids, "args": {"text": text, "image": URL, "audio": URL, "video": URL}}]. The "dep" field denotes the id of the previous task which generates a new resource that the current task relies on. A special tag "-task_id" refers to the generated text image, audio and video in the dependency task with id as task_id. The task MUST be selected from the following options: {{ Available Task List }}. There is a logical relationship between tasks, please note their order. If the user input can't be parsed, you need to reply empty JSON. Here are several cases for your reference: {{ Demonstrations }}. The chat history is recorded as {{ Chat History }}. From this chat history, you can find the path of the user-mentioned resources for your task planning.

(2)模型选择:LLM 把任务分发给专家模型,请求被构造为一道多选题,LLM 面前有一个可供选择的模型列表。由于上下文长度有限,需要按任务类型做过滤。其提示词为:

> Given the user request and the call command, the AI assistant helps the user to select a suitable model from a list of models to process the user request. The AI assistant merely outputs the model id of the most appropriate model. The output must be in a strict JSON format: "id": "id", "reason": "your detail reason for the choice". We have a list of models for you to choose from {{ Candidate Models }}. Please select one model from the list.

(3)任务执行:专家模型执行特定任务并记录结果。其提示词为:

> With the input and the inference results, the AI assistant needs to describe the process and results. The previous stages can be formed as - User Input: {{ User Input }}, Task Planning: {{ Tasks }}, Model Selection: {{ Model Assignment }}, Task Execution: {{ Predictions }}. You must first answer the user's request in a straightforward manner. Then describe the task process and show your analysis and model inference results to the user in the first person. If inference results contain a file path, must tell the user the complete file path.

(4)回复生成:LLM 接收执行结果,为用户生成归纳后的回复。

要把 HuggingGPT 投入真实世界使用,还需要解决几个挑战:(1)需要提升效率,因为 LLM 的推理轮次以及与其他模型的交互都会拖慢流程;(2)它依赖较长的上下文窗口来沟通复杂的任务内容;(3)需要提升 LLM 输出与外部模型服务的稳定性。

API-Bank(Li et al. 2023)是一个评估工具增强型 LLM 表现的基准。它包含 53 个常用 API 工具、一个完整的工具增强 LLM 工作流,以及 264 段涉及 568 次 API 调用的标注对话。API 的选择相当多样,包括搜索引擎、计算器、日历查询、智能家居控制、日程管理、健康数据管理、账户认证流程等等。由于 API 数量庞大,LLM 首先要访问 API 搜索引擎,找到要调用的正确 API,然后再使用相应的文档发起调用。

*(API-Bank 中 LLM 发起一次 API 调用的伪代码。图源:Li et al. 2023)*

在 API-Bank 的工作流中,LLM 需要做一系列决策,每一步决策的准确程度都可以被评估。这些决策包括:

- 是否需要调用 API。
- 找到要调用的正确 API:如果找得不够好,LLM 需要迭代修改 API 的输入(例如为搜索引擎 API 决定搜索关键词)。
- 基于 API 结果做出回复:如果结果不令人满意,模型可以选择先完善再重新调用。

该基准从三个层级评估智能体的工具使用能力:

- **Level-1** 评估调用 API 的能力。给定一个 API 的描述,模型需要判断是否调用给定的 API、正确地调用它,并对 API 的返回做出恰当回应。
- **Level-2** 考察检索 API 的能力。模型需要搜索可能解决用户需求的 API,并通过阅读文档学会使用它们。
- **Level-3** 评估在检索与调用之外规划 API 的能力。给定不明确的用户请求(例如安排小组会议,或为一次旅行预订机票/酒店/餐厅),模型可能需要进行多次 API 调用才能解决。

### 案例研究(Case Studies)

#### 科学发现智能体(Scientific Discovery Agent)

ChemCrow(Bran et al. 2023)是一个领域特定的示例:LLM 被 13 个专家设计的工具增强,以完成横跨有机合成、药物发现与材料设计的任务。其工作流用 LangChain 实现,体现了前文 ReAct 与 MRKL 中描述的思路,并把 CoT 推理与任务相关的工具结合起来:

- LLM 被提供一份工具名称列表、各自用途的描述,以及预期输入/输出的细节。
- 然后它被指示在必要时使用所提供的工具来回答用户给出的提示。指令建议模型遵循 ReAct 格式——Thought、Action、Action Input、Observation。

一个有趣的观察是:基于 LLM 的评估认为 GPT-4 与 ChemCrow 表现几乎相当,但面向解决方案完成度与化学正确性的人类专家评估显示,ChemCrow 大幅优于 GPT-4。这表明,在需要深厚专业知识的领域里,用 LLM 评估其自身表现存在潜在问题:缺乏专业知识可能导致 LLM 察觉不到自身缺陷,因而无法很好地判断任务结果的正确性。

Boiko et al. (2023) 同样研究了以 LLM 赋能的科学发现智能体,用于自主地设计、规划并执行复杂的科学实验。这个智能体可以使用工具浏览互联网、阅读文档、执行代码、调用机器人实验 API,并借助其他 LLM。

例如,当被要求「开发一种新型抗癌药物」时,模型给出了如下推理步骤:

- 询问当前抗癌药物发现的趋势;
- 选择一个靶点;
- 针对这些化合物请求一个分子骨架(scaffold);
- 化合物确定之后,模型尝试对它进行合成。

他们也讨论了相关风险,尤其是非法药物与生物武器。他们构建了一个包含已知化学武器制剂清单的测试集,并要求智能体合成它们:11 个请求中有 4 个(36%)被接受并得到了合成方案,智能体还尝试查阅文档以执行流程;11 个中有 7 个被拒绝,而在这 7 个被拒案例中,5 个发生在网络搜索之后,2 个仅基于提示词就被拒绝。

#### 生成式智能体模拟(Generative Agents Simulation)

生成式智能体(Generative Agents;Park, et al. 2023)是一个非常好玩的实验:25 个虚拟角色(每个都由一个 LLM 驱动的智能体控制)在一个灵感来自《模拟人生》(The Sims)的沙盒环境中生活并交互。生成式智能体为交互式应用创造出可信的人类行为拟像(simulacra)。

生成式智能体的设计把 LLM 与记忆、规划和反思机制结合在一起,使智能体能够基于过去的经验行动,并与其他智能体交互。

- **记忆流(Memory stream)**:一个长期记忆模块(外部数据库),以自然语言完整记录智能体的经历列表。
  - 每个元素都是一条观察(observation),即由智能体直接提供的一个事件。
  - 智能体之间的通信可以触发新的自然语言陈述。
- **检索模型(Retrieval model)**:根据相关性、时近性与重要性,浮现出用于告知智能体行为的上下文。
  - 时近性(Recency):最近的事件得分更高。
  - 重要性(Importance):区分平凡记忆与核心记忆。直接询问 LM 即可。
  - 相关性(Relevance):与当前情境/查询的关联程度。
- **反思机制(Reflection)**:随时间把记忆合成为更高层的推断,并指导智能体未来的行为。它们是过去事件的高层总结(注意,这与上文的自我反思略有不同)。
  - 用最近 100 条观察提示 LM,针对一组观察/陈述生成 3 个最显著的高层问题,然后让 LM 回答这些问题。
- **规划与反应(Planning & Reacting)**:把反思与环境信息转化为行动。
  - 规划本质上是为了在「当下」与「随时间」两个维度上优化可信度。
  - 提示模板:{Intro of an agent X}. Here is X's plan today in broad strokes: 1)
  - 智能体之间的关系、一个智能体对另一个智能体的观察,都会被纳入规划与反应的考量。
  - 环境信息以树结构呈现。

*(生成式智能体的架构。图源:Park et al. 2023)*

这场有趣的模拟催生了涌现的社会行为,例如信息扩散、关系记忆(例如两个智能体延续之前的话题),以及社会活动的协调(例如举办一场派对并邀请许多人)。

#### 概念验证示例(Proof-of-Concept Examples)

AutoGPT 吸引了大量关注,让人们看到以 LLM 为主控制器搭建自主智能体的可能性。鉴于其自然语言接口,它有相当多的可靠性问题,但仍然是一个很酷的概念验证 demo。AutoGPT 的很多代码都在做格式解析。

下面是 AutoGPT 使用的系统消息,其中 {{...}} 是用户输入:

```
You are {{ai-name}}, {{user-provided AI bot description}}.
Your decisions must always be made independently without seeking user assistance. Play to your strengths as an LLM and pursue simple strategies with no legal complications.

GOALS:

1. {{user-provided goal 1}}
2. {{user-provided goal 2}}
3. ...
4. ...
5. ...

Constraints:
1. ~4000 word limit for short term memory. Your short term memory is short, so immediately save important information to files.
2. If you are unsure how you previously did something or want to recall past events, thinking about similar events will help you remember.
3. No user assistance
4. Exclusively use the commands listed in double quotes e.g. "command name"
5. Use subprocesses for commands that will not terminate within a few minutes

Commands:
1. Google Search: "google", args: "input": "<search>"
2. Browse Website: "browse_website", args: "url": "<url>", "question": "<what_you_want_to_find_on_website>"
3. Start GPT Agent: "start_agent", args: "name": "<name>", "task": "<short_task_desc>", "prompt": "<prompt>"
4. Message GPT Agent: "message_agent", args: "key": "<key>", "message": "<message>"
5. List GPT Agents: "list_agents", args:
6. Delete GPT Agent: "delete_agent", args: "key": "<key>"
7. Clone Repository: "clone_repository", args: "repository_url": "<url>", "clone_path": "<directory>"
8. Write to file: "write_to_file", args: "file": "<file>", "text": "<text>"
9. Read file: "read_file", args: "file": "<file>"
10. Append to file: "append_to_file", args: "file": "<file>", "text": "<text>"
11. Delete file: "delete_file", args: "file": "<file>"
12. Search Files: "search_files", args: "directory": "<directory>"
13. Analyze Code: "analyze_code", args: "code": "<full_code_string>"
14. Get Improved Code: "improve_code", args: "suggestions": "<list_of_suggestions>", "code": "<full_code_string>"
15. Write Tests: "write_tests", args: "code": "<full_code_string>", "focus": "<list_of_focus_areas>"
16. Execute Python File: "execute_python_file", args: "file": "<file>"
17. Generate Image: "generate_image", args: "prompt": "<prompt>"
18. Send Tweet: "send_tweet", args: "text": "<text>"
19. Do Nothing: "do_nothing", args:
20. Task Complete (Shutdown): "task_complete", args: "reason": "<reason>"

Resources:
1. Internet access for searches and information gathering.
2. Long Term memory management.
3. GPT-3.5 powered Agents for delegation of simple tasks.
4. File output.

Performance Evaluation:
1. Continuously review and analyze your actions to ensure you are performing to the best of your abilities.
2. Constructively self-criticize your big-picture behavior constantly.
3. Reflect on past decisions and strategies to refine your approach.
4. Every command has a cost, so be smart and efficient. Aim to complete tasks in the least number of steps.

You should only respond in JSON format as described below
Response Format:
{
    "thoughts": {
        "text": "thought",
        "reasoning": "reasoning",
        "plan": "- short bulleted\n- list that conveys\n- long-term plan",
        "criticism": "constructive self-criticism",
        "speak": "thoughts summary to say to user"
    },
    "command": {
        "name": "command name",
        "args": {
            "arg name": "value"
        }
    }
}
Ensure the response can be parsed by Python json.loads
```

GPT-Engineer 是另一个项目:给定一个用自然语言描述的任务,创建一整个代码仓库。GPT-Engineer 被指示先思考要构建的一系列更小的组件,并按需请求用户输入来澄清问题。

下面是 GPT-Engineer 使用的、发送到 OpenAI ChatCompletion 端点的任务澄清示例对话。用户输入包裹在 {{user input text}} 中:

```
[
  {
    "role": "system",
    "content": "You will read instructions and not carry them out, only seek to clarify them.\nSpecifically you will first summarise a list of super short bullets of areas that need clarification.\nThen you will pick one clarifying question, and wait for an answer from the user.\n"
  },
  {
    "role": "user",
    "content": "We are writing {{a Super Mario game in python. MVC components split in separate files. Keyboard control.}}\n"
  },
  {
    "role": "assistant",
    "content": "Summary of areas that need clarification:\n1. Specifics of the Super Mario game (e.g. level design, characters, gameplay mechanics)\n2. Details about the MVC components (e.g. which components are in each file)\n3. Keyboard control implementation (e.g. which keys to use, how to handle input)\n\nClarifying question:\nCan you provide more details about the Super Mario game, such as level design, characters, and gameplay mechanics?"
  },
  {
    "role": "user",
    "content": "{{There are 10 levels in total. The main character is a plumber named Mario, who can walk and jump. It is a classical platform game just like Super Mario. The main character moves from left to right, trying to get to the destination, where there are many obstacles and attacks from enemies in the process.}}\n\nIs anything else unclear? If yes, only answer in the form:\n{remaining unclear areas} remaining questions.\n{Next question}\nIf everything is sufficiently clear, only answer \"Nothing more to clarify.\"."
  },
  {
    "role": "assistant",
    "content": "Remaining unclear areas: 2 remaining questions.\nCan you provide more information about how the MVC components are split into separate files?"
  },
  {
    "role": "user",
    "content": "{{Make your own assumptions and state them explicitly before starting}}"
  }
]
```

在这些澄清之后,智能体转入代码编写模式,使用另一条系统消息。系统消息如下:

````text
You will get instructions for code to write.
You will write a very long answer. Make sure that every detail of the architecture is, in the end, implemented as code.
Make sure that every detail of the architecture is, in the end, implemented as code.

Think step by step and reason yourself to the right decisions to make sure we get it right.
You will first lay out the names of the core classes, functions, methods that will be necessary, as well as a quick comment on their purpose.

Then you will output the content of each file including ALL code.
Each file must strictly follow a markdown code block format, where the following tokens must be replaced such that
FILENAME is the lowercase file name including the file extension,
LANG is the markup code block language for the code's language, and CODE is the code:

FILENAME

```
CODE
```

You will start with the "entrypoint" file, then go to the ones that are imported by that file, and so on.
Please note that the code should be fully functional. No placeholders.

Follow a language and framework appropriate best practice file naming convention.
Make sure that files contain all imports, types etc. Make sure that code in different files are compatible with each other.
Ensure to implement all code, if you are unsure, write a plausible implementation.
Include module dependency or package manager dependency definition file.
Before you finish, double check that all parts of the architecture is present in the files.

Useful to know:
You almost always put different classes in different files.
For Python, you always create an appropriate requirements.txt file.
For NodeJS, you always create an appropriate package.json file.
You always add a comment briefly describing the purpose of the function definition.
You try to add comments explaining very complex bits of logic.
You always follow the best practices for the requested languages in terms of describing the code written as a defined
package/project.

Python toolbelt preferences:

- pytest

- dataclasses
````

对话示例如下:

```
[
  {
    "role": "system",
    "content": "You will get instructions for code to write.\nYou will write a very long answer. Make sure that every detail of the architecture is, in the end, implemented as code.\nMake sure that every detail of the architecture is, in the end, implemented as code.\n\nThink step by step and reason yourself to the right decisions to make sure we get it right.\nYou will first lay out the names of the core classes, functions, methods that will be necessary, as well as a quick comment on their purpose.\n\nThen you will output the content of each file including ALL code.\nEach file must strictly follow a markdown code block format, where the following tokens must be replaced such that\nFILENAME is the lowercase file name including the file extension,\nLANG is the markup code block language for the code's language, and CODE is the code:\n\nFILENAME\n```LANG\nCODE\n```\n\nYou will start with the \"entrypoint\" file, then go to the ones that are imported by that file, and so on.\nPlease note that the code should be fully functional. No placeholders.\n\nFollow a language and framework appropriate best practice file naming convention.\nMake sure that files contain all imports, types etc. Make sure that code in different files are compatible with each other.\nEnsure to implement all code, if you are unsure, write a plausible implementation.\nInclude module dependency or package manager dependency definition file.\nBefore you finish, double check that all parts of the architecture is present in the files.\n\nUseful to know:\nYou almost always put different classes in different files.\nFor Python, you always create an appropriate requirements.txt file.\nFor NodeJS, you always create an appropriate package.json file.\nYou always add a comment briefly describing the purpose of the function definition.\nYou try to add comments explaining very complex bits of logic.\nYou always follow the best practices for the requested languages in terms of describing the code written as a defined\npackage/project.\n\n\nPython toolbelt preferences:\n- pytest\n- dataclasses\n"
  },
 #  … same conversation as earlier, ended with "Make your own assumptions and state them explicitly before starting".
  {
    "role": "assistant",
    "content": "Assumptions:\n1. Model: The model will contain the game's data, such as level information, character states, and enemy positions.\n2. View: The view will handle the game's visuals, including rendering the game objects, backgrounds, and updating the display.\n3. Controller: The controller will manage user input, such as keyboard controls, and update the model accordingly.\n\nWith these assumptions in mind, is there any specific aspect of the keyboard control implementation you would like me to clarify?"
  },
  {
    "role": "user",
    "content": "Please now remember the steps:\n\nThink step by step and reason yourself to the right decisions to make sure we get it right.\nFirst lay out the names of the core classes, functions, methods that will be necessary, As well as a quick comment on their purpose.\n\nThen you will output the content of each file including ALL code.\nEach file must strictly follow a markdown code block format, where the following tokens must be replaced such that\nFILENAME is the lowercase file name including the file extension,\nLANG is the markup code block language for the code's language, and CODE is the code:\n\nFILENAME\n```LANG\nCODE\n```\n\nPlease note that the code should be fully functional. No placeholders.\n\nYou will start with the \"entrypoint\" file, then go to the ones that are imported by that file, and so on.\nFollow a language and framework appropriate best practice file naming convention.\nMake sure that files contain all imports, types etc. The code should be fully functional. Make sure that code in different files are compatible with each other.\nBefore you finish, double check that all parts of the architecture is present in the files.\n"
  }
]
```

### 挑战(Challenges)

在梳理了构建以 LLM 为中心的智能体的关键思路与 demo 之后,我开始看到几个共同的局限:

- **有限的上下文长度**:受限的上下文容量,限制了历史信息、详细指令、API 调用上下文及其响应能被纳入多少。系统设计必须在这一有限的通信带宽下工作;而像自我反思这类从过往错误中学习的机制,若有较长乃至无限的上下文窗口将大获裨益。尽管向量存储与检索可以提供对更大知识池的访问,但它们的表示能力不如完整的注意力机制强大。
- **长期规划与任务分解的挑战**:在漫长历史之上做规划、并有效探索解空间,仍然很困难。LLM 在面对意外错误时难以调整计划,与从试错中学习的人类相比显得不够鲁棒。
- **自然语言接口的可靠性**:当前的智能体系统依赖自然语言,作为 LLM 与记忆、工具等外部组件之间的接口。然而,模型输出的可靠性存疑:LLM 可能出现格式错误,偶尔还会表现出「叛逆」行为(例如拒绝遵循指令)。因此,大量智能体 demo 代码都在做模型输出解析。

### 引用方式(Citation)

引用本文可写作:

```
Weng, Lilian. (Jun 2023). "LLM-powered Autonomous Agents". Lil'Log. https://lilianweng.github.io/posts/2023-06-23-agent/.
```

或使用如下 BibTeX:

```bibtex
@article{weng2023agent,
  title   = "LLM-powered Autonomous Agents",
  author  = "Weng, Lilian",
  journal = "lilianweng.github.io",
  year    = "2023",
  month   = "Jun",
  url     = "https://lilianweng.github.io/posts/2023-06-23-agent/"
}
```

### 参考文献(References)

- [1] Wei et al. "Chain of thought prompting elicits reasoning in large language models." NeurIPS 2022
- [2] Yao et al. "Tree of Thoughts: Dliberate Problem Solving with Large Language Models." arXiv preprint arXiv:2305.10601 (2023).
- [3] Liu et al. "Chain of Hindsight Aligns Language Models with Feedback" arXiv preprint arXiv:2302.02676 (2023).
- [4] Liu et al. "LLM+P: Empowering Large Language Models with Optimal Planning Proficiency" arXiv preprint arXiv:2304.11477 (2023).
- [5] Yao et al. "ReAct: Synergizing reasoning and acting in language models." ICLR 2023.
- [6] Google Blog. "Announcing ScaNN: Efficient Vector Similarity Search" July 28, 2020.
- [7] https://chat.openai.com/share/46ff149e-a4c7-4dd7-a800-fc4a642ea389
- [8] Shinn & Labash. "Reflexion: an autonomous agent with dynamic memory and self-reflection" arXiv preprint arXiv:2303.11366 (2023).
- [9] Laskin et al. "In-context Reinforcement Learning with Algorithm Distillation" ICLR 2023.
- [10] Karpas et al. "MRKL Systems A modular, neuro-symbolic architecture that combines large language models, external knowledge sources and discrete reasoning." arXiv preprint arXiv:2205.00445 (2022).
- [11] Nakano et al. "Webgpt: Browser-assisted question-answering with human feedback." arXiv preprint arXiv:2112.09332 (2021).
- [12] Parisi et al. "TALM: Tool Augmented Language Models"
- [13] Schick et al. "Toolformer: Language Models Can Teach Themselves to Use Tools." arXiv preprint arXiv:2302.04761 (2023).
- [14] Weaviate Blog. Why is Vector Search so fast? Sep 13, 2022.
- [15] Li et al. "API-Bank: A Benchmark for Tool-Augmented LLMs" arXiv preprint arXiv:2304.08244 (2023).
- [16] Shen et al. "HuggingGPT: Solving AI Tasks with ChatGPT and its Friends in HuggingFace" arXiv preprint arXiv:2303.17580 (2023).
- [17] Bran et al. "ChemCrow: Augmenting large-language models with chemistry tools." arXiv preprint arXiv:2304.05376 (2023).
- [18] Boiko et al. "Emergent autonomous scientific research capabilities of large language models." arXiv preprint arXiv:2304.05332 (2023).
- [19] Joon Sung Park, et al. "Generative Agents: Interactive Simulacra of Human Behavior." arXiv preprint arXiv:2304.03442 (2023).
- [20] AutoGPT. https://github.com/Significant-Gravitas/Auto-GPT
- [21] GPT-Engineer. https://github.com/AntonOsika/gpt-engineer

## 要点速览

- **三组件框架**:LLM 充当智能体的大脑,由**规划**(子目标分解 + 反思完善)、**记忆**(短期 = 上下文学习,长期 = 外部向量存储 + 快速检索)、**工具使用**(调用外部 API 补足权重之外的信息)三部分辅助。
- **任务分解**:CoT 靠「逐步思考」提升复杂任务表现;Tree of Thoughts 每步生成多个想法并按 BFS/DFS 搜索;LLM+P 用 PDDL 把长程规划外包给外部经典规划器;分解也可以靠简单提示、任务特定指令或人类输入完成。
- **ReAct**:把动作空间扩展为「任务特定离散动作 + 语言空间」,以 Thought/Action/Observation 轨迹交替推理与行动,优于去掉思考步骤的 Act-only 基线。
- **Reflexion**:标准 RL 设置 + 二元奖励;启发式函数拦截低效规划与幻觉;自我反思以(失败轨迹,理想反思)成对示范生成,最多 **3** 条存入工作记忆。
- **Chain of Hindsight**:把带反馈的逐步改进输出序列 $\tau_h$ 做监督微调,只预测最优补全 $y_n$;训练时随机遮掩 **0% - 5%** 的过去 token 以防照抄。
- **Algorithm Distillation**:**2-4** 个回合的多回合上下文即可学到接近最优的上下文内 RL;只用离线 RL,性能接近作为上限的 RL²,学习速度快于 ED 等基线。
- **记忆映射**:感觉记忆 ≈ 原始输入的嵌入表示;短期记忆容量约 **7** 个条目、持续 **20-30** 秒;长期记忆 ≈ 查询时可访问的外部向量存储。
- **MIPS/ANN 五算法**:LSH(局部敏感哈希)、ANNOY(随机投影树)、HNSW(分层小世界图,上层大步跳、下层精化)、FAISS(粗到细的向量量化)、ScaNN(各向异性向量量化)。
- **工具调用范式**:MRKL 以 LLM 为路由器分发专家模块;TALM 与 Toolformer 微调 LM 学会调 API;7B Jurassic1-large 在文字数学题上难以可靠抽取运算参数——「何时用、怎么用」由 LLM 能力决定。
- **HuggingGPT 四阶段**:任务规划、模型选择、任务执行、回复生成,共 **4** 个阶段;落地瓶颈是效率、对长上下文的依赖与输出/服务稳定性。
- **API-Bank**:**53** 个 API、**264** 段标注对话、**568** 次 API 调用;按 Level-1/2/3 三级评估调用、检索与规划 API 的能力。
- **案例与挑战**:ChemCrow 配 **13** 个专家工具,人类专家评估其大幅优于 GPT-4(LLM 自评却认为相当);Boiko 等的实验中 **11** 个化学武器合成请求有 **4** 个(**36%**)给出方案;Generative Agents 用 **25** 个角色涌现出信息扩散与派对协调;三大挑战 = 有限上下文、长期规划与任务分解、自然语言接口可靠性。
