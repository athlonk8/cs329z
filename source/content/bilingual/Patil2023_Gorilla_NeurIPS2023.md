---
title: "Gorilla: Large Language Model Connected with Massive APIs"
title_zh: "Gorilla:连接海量 API 的大语言模型"
authors: Shishir G. Patil, Tianjun Zhang, Xin Wang, Joseph E. Gonzalez
venue: "NeurIPS 2023 · UC Berkeley / Microsoft Research"
kind: paper
tags: 工具调用,API 调用,指令微调,检索增强,幻觉,APIBench
summary: LLM 写 API 调用易幻觉。构建含 1,645 个 API 的 APIBench,以 AST 子树匹配评测;对 LLaMA-7B 检索感知微调得 Gorilla,零样本准确率超 GPT-4 20.43%,适应测试时文档变更、减少幻觉。
---

## 导读

GPT-4 写 API 调用也不可靠:参数不准、幻觉出不存在的用法。论文(NeurIPS 2023)指出:LLM 受制于固定权重与有限上下文,而现实世界的 API 海量、重叠且频繁更新,塞不进单个上下文——准确调用外部工具是 LLM 接入真实计算设施的关键与难点。

论文分两步作答。其一,构建 APIBench:抓取三个 hub 的模型卡(TorchHub 94 个全量、TensorFlow Hub v2 过滤后 626 个、HuggingFace 每类前 20 共 925 个),统一为 10 字段 json;再用 GPT-4 做 self-instruct 生成不带名称提示的指令- API 对。评测用 AST 子树匹配:按预定义参数匹配子树,不匹配任何 API 即记为幻觉。其二,Gorilla:对 LLaMA-7B 检索感知微调,训练时在提示后拼接检索到的 API 文档。

结果:零样本 Gorilla 比 GPT-4 高 20.43%、比 ChatGPT 高 10.75%、比开源 LLaMA 高 83%;测试时外接 BM25/GPT-Index 反而大跌(21.50%/47.57%),带 oracle 文档微调比不带高 12.37%/23.46%,现有检索器距 oracle 仍差 29.20%/52.27%。幻觉上 GPT-3.5 反而少于 GPT-4,推测与 RLHF 有关。

放进「工具调用与 MCP」一讲,是因为它与同讲的 Toolformer 互补:Toolformer 自监督学会插入少数固定工具调用,Gorilla 面向海量变化的 API 给出「数据集 + 检索感知微调 + AST 评测」的系统管线;「文档随时在变,模型如何跟上」正是 MCP 要回答的问题。

## 全文对照翻译

> **译注**:译文覆盖原文第 1–10 页全部正文:摘要、第 1–7 节与致谢;第 10–18 页参考文献与附录未收录。图 1–6 的图注随所在段译出;图内文字(图 1 的三段示例代码、图 3/4 的节点与流程标签、图 5 柱状图数值、图 6 的示例对话)、表 1–3 的表体均未收录,表中数字请对照原 PDF。提取噪声已对照 PDF 逐条修正:idx 2 中摘要与引言前两段粘连、且 “reasoning capabilities.” 半句在提取中丢失,已补全;idx 3 段尾 “considered a small well documented set of APIs...” 被图 1 内容切断、后半句丢失,已按 PDF 补全并剔除图 1 代码文字;idx 20/22、idx 40/41 各被图 3、图 5 切断,两半合并为一段(后半 skip);idx 21、34 为图 3/4 图注,剔除图内文字;idx 42 补回连字 state-of-the-art(原文 “his suggests” 缺首字母,照原样保留);idx 44 为表 1 注 + 被图 6 切断的正文段 + 图 6 注合并,idx 45 为表 2 注 + 正文合并(Auto-Model、golden-truth 连字补回),idx 53 为表 3 注 + 正文合并。原文笔误按原样保留并照义翻译:hosts and servers、mode cards、were chose、includin、It is not longer possible、a new novel pipeline、UC Berkley、at least one-dataset、图 6 注 demonstrate(应为 demonstrates)等。原文数字两处自相矛盾,均照原文译出、未强行统一:引言称 TensorHub 收录 696 个 API 调用,3.1 节称 v2 共 801 个、过滤后 626 个;引言称 TorchHub 94 个 API 调用,3.1 节称 Torch Hub 得 95 个模型。图 3 内标注的 16,450 {instruction,API} 对与第 6 节「发布逾 11,000 对」亦为原文各自表述。

### 1 引言(Introduction)

::: en
Abstract. Large Language Models (LLMs) have seen an impressive wave of advances recently, with models now excelling in a variety of tasks, such as mathematical reasoning and program synthesis. However, their potential to effectively use tools via API calls remains unfulfilled. This is a challenging task even for today’s state-of-the-art LLMs such as GPT-4, largely due to their inability to generate accurate input arguments and their tendency to hallucinate the wrong usage of an API call. We release Gorilla, a finetuned LLaMA-based model that surpasses the performance of GPT-4 on writing API calls. When combined with a document retriever, Gorilla demonstrates a strong capability to adapt to test-time document changes, enabling flexible user updates or version changes. It also substantially mitigates the issue of hallucination, commonly encountered when prompting LLMs directly. To evaluate the model’s ability, we introduce APIBench, a comprehensive dataset consisting of HuggingFace, TorchHub, and TensorHub APIs. The successful integration of the retrieval system with Gorilla demonstrates the potential for LLMs to use tools more accurately, keep up with frequently updated documentation, and consequently increase the reliability and applicability of their outputs. Gorilla’s code, model, data, and demo are available at https://gorilla.cs.berkeley.edu Recent advances in large language models (LLMs) [10, 5, 32, 6, 29, 30] have enabled significant new capabilities including natural dialogue, mathematical reasoning, and program synthesis. However, despite these advances, LLMs are still fundamentally limited by the information they can store in a fixed set of weights and the things they can compute using a static computation graph and limited context. Furthermore, as the world changes, LLMs require retraining to update their knowledge and reasoning capabilities. By empowering LLMs to use tools [33], we can grant access to vastly larger and changing knowledge bases and accomplish complex computational tasks. By providing access to search technologies and databases, [26, 39, 37] demonstrated that we can augment LLMs to address a significantly larger and more dynamic knowledge space. Similarly, by providing access to computational tools, [39, 2] demonstrated that LLMs can accomplish complex computational tasks. Consequently, leading LLM providers[29], have started to integrate plugins to allow LLMs to invoke external tools through APIs.
:::

**摘要** 大语言模型(LLM)近来发展迅猛,模型已在数学推理、程序合成等多种任务上表现出色。然而,它们通过 API 调用有效使用工具的潜力仍未兑现。即使对当今 GPT-4 这类最先进的 LLM 而言,这也是一项艰巨的挑战,主要原因是它们无法生成准确的输入参数,并且倾向于幻觉(hallucinate)出错误的 API 调用用法。我们发布了 Gorilla,一个经过微调的 LLaMA 系模型,在编写 API 调用上超越了 GPT-4。配合文档检索器(document retriever)时,Gorilla 展现出适应测试时文档变更的强大能力,支持用户灵活地更新或更换版本;它还大幅缓解了直接提示(prompting)大语言模型时常见的幻觉问题。为评估模型能力,我们引入 APIBench,一个由 HuggingFace、TorchHub 与 TensorHub API 组成的综合数据集。检索系统与 Gorilla 的成功结合,展示出大语言模型更准确地使用工具、跟上频繁更新的文档、进而提高输出可靠性与适用性的潜力。Gorilla 的代码、模型、数据与演示见 https://gorilla.cs.berkeley.edu。近来大语言模型的进展 [10, 5, 32, 6, 29, 30] 带来了自然对话、数学推理和程序合成等重要新能力。然而,尽管有这些进展,LLM 仍受到根本性的限制:一是固定权重所能存储的信息,二是静态计算图与有限上下文所能完成的计算。此外,随着世界的变化,LLM 需要重新训练才能更新其知识与推理能力。通过赋能 LLM 使用工具 [33],我们可以让它访问庞大得多且不断变化的知识库,完成复杂的计算任务。[26, 39, 37] 表明,提供搜索技术与数据库的访问,能增强 LLM 去应对大得多、更动态的知识空间;类似地,[39, 2] 表明,提供计算工具的访问,LLM 便能完成复杂的计算任务。因此,领先的 LLM 提供商 [29] 已开始集成插件,让 LLM 能够通过 API 调用外部工具。

::: en
This transition from a small set of hand-coded tools, to the ability to invoke a vast space of changing cloud APIs could transform LLMs into the primary interface to computing infrastructure and the web. Tasks ranging from booking an entire vacation to hosting a conference, could become as simple as talking to an LLM that has access to the flight, car rental, hotel, catering, and entertainment web APIs. However, much of the prior work [35, 24] integrating tools into LLMs considered a small well documented set of APIs that can be easily injected into the prompt.
:::

从少量手工编码的工具,到能够调用海量不断变化的云 API,这一转变可能把大语言模型变成计算基础设施与网络的首要接口。从预订一整套度假行程到筹办一场会议,都可能变得像跟一个能访问航班、租车、酒店、餐饮和娱乐 Web API 的大语言模型对话一样简单。然而,先前把工具整合进大语言模型的工作 [35, 24] 大多只考虑了少量文档完善(well documented)、可以轻松注入提示词的 API。

::: en
Prompt: Help me find an API to convert the spoken language in a recorded audio to text using Torch Hub.
:::

**图 1 提示词**:请帮我找一个 API,使用 Torch Hub 把一段录音里的人声话语转换成文字。

::: en
Figure 1: Examples of API calls. Example API calls generated by GPT-4 [29], Claude [3], and Gorilla for the given prompt. In this example, GPT-4 presents a model that doesn’t exist, and Claude picks an incorrect library. In contrast, our Gorilla model can identify the task correctly and suggest a fully-qualified API call.
:::

**图 1**:API 调用示例。针对所给提示词,由 GPT-4 [29]、Claude [3] 与 Gorilla 生成的 API 调用示例。本例中,GPT-4 给出了一个并不存在的模型,Claude 则选错了库;相比之下,我们的 Gorilla 模型能正确识别任务,并给出全限定(fully-qualified)的 API 调用。

::: en
Figure 2: Accuracy (vs) hallucination in four settings, that is, zero-shot (i.e., without any retriever), and with retrievers. BM25 and GPT are commonly used retrievers and the oracle retriever returns relevant documents at 100%, indicating an upper bound. Higher in the graph (higher accuracy) and to the left is better (lower hallucination). Across the entire dataset, our model, Gorilla, improves accuracy while reducing hallucination.
:::

**图 2**:四种设置——即零样本(zero-shot,不使用任何检索器)与使用检索器——下的准确率(对比)幻觉。BM25 与 GPT 是常用检索器,oracle 检索器则以 100% 的比例返回相关文档,代表上限。图中越高(准确率越高)、越靠左(幻觉越少)越好。在整个数据集上,我们的模型 Gorilla 在提升准确率的同时降低了幻觉。

::: en
Supporting a web scale collection of potentially millions of changing APIs requires rethinking our approach to how we integrate tools. It is not longer possible to describe the full set of APIs in a single context. Many of the APIs will have overlapping functionality with nuanced limitations and constraints. Simply evaluating LLMs in this new setting requires new benchmarks.
:::

支撑一个可能包含数百万个不断变化的 API 的 Web 规模集合,需要我们重新思考整合工具的方法。把全部 API 描述在单个上下文里已不再可能。许多 API 的功能相互重叠,又各有细微的限制与约束。在这种新设定下评估大语言模型,同样需要新的基准。

::: en
In this paper, we explore the use of self-instruct fine-tuning and retrieval to enable LLMs to accurately select from a large, overlapping, and changing set tools expressed using their APIs and API documentation. We construct, APIBench, a large corpus of APIs with complex and often overlapping functionality by scraping ML APIs (models) from public model hubs. We choose three major model hubs for dataset construction: TorchHub, TensorHub and HuggingFace. We exhaustively include every API call in TorchHub (94 API calls) and TensorHub (696 API calls); For HuggingFace, since the models come in a large number and lots of the models don’t have a specification, we choose the most downloaded 20 models per task category (in a total of 925). We also generate 10 synthetic user question prompts per API using Self-Instruct [42]. Thus, each entry in the dataset becomes an instruction reference API pair. We adopt a common AST sub-tree matching technique to evaluate the functional correctness of the generated API. We first parse the generated code into an AST tree, then find a sub-tree whose root node is the API call that we care about (e.g., torch.hub.load) and use it to index our dataset. We check the functional correctness and hallucination problem for the LLMs, reporting the corresponding accuracy.
:::

本文探索用自指令(self-instruct)微调与检索,让大语言模型能够从大量相互重叠、不断变化的工具——以其 API 与 API 文档表达——中准确做出选择。我们通过从公共模型 hub 抓取 ML API(模型),构建了 APIBench,一个由功能复杂且经常重叠的 API 组成的大型语料库。我们选择三个主要模型 hub 来构建数据集:TorchHub、TensorHub 与 HuggingFace。我们穷尽式地收录了 TorchHub(94 个 API 调用)和 TensorHub(696 个 API 调用)中的每一个 API 调用;至于 HuggingFace,由于模型数量庞大且许多模型没有规格说明,我们选取每个任务类别下载量最多的 20 个模型(总计 925 个)。我们还用 Self-Instruct [42] 为每个 API 生成 10 条合成的用户提问提示。这样,数据集中的每条目都成为一个指令-参考- API 对。我们采用常见的 AST 子树匹配技术来评估所生成 API 的功能正确性:先把生成的代码解析成 AST 树,再找出根节点为我们所关心的 API 调用(例如 torch.hub.load)的子树,并用它在我们数据集中做索引。我们检查大语言模型的功能正确性与幻觉问题,并报告相应的准确率。

::: en
We then finetune Gorilla, a LLaMA-7B-based model with document retrieval using our dataset. We find that Gorilla significantly outperforms GPT-4 in terms of API functionality accuracy as well as reducing hallucination errors. We show an example output in Fig. 1. Further, our retrieval-aware training of Gorilla enables the model to adapt to changes in the API documentation. Finally, we demonstrate Gorilla’s ability to understand and reason about constraints.
:::

随后,我们用该数据集对 Gorilla——一个基于 LLaMA-7B 并结合文档检索的模型——进行微调。我们发现,Gorilla 在 API 功能准确率与减少幻觉错误两方面都显著优于 GPT-4;我们在图 1 中展示了一个输出示例。此外,我们对 Gorilla 的检索感知训练使其能够适应 API 文档的变化。最后,我们展示了 Gorilla 理解并推理约束的能力。

### 2 相关工作(Related Work)

::: en
Large Language Models Recent strides in the field of LLMs have renovated many downstream domains [10, 40, 48, 47], not only in traditional natural language processing tasks but also in program synthesis. Many of these advances are achieved by augmenting pre-trained LLMs by prompting [44, 14] and instruction fine-tuning [11, 31, 43, 15]. Recent open-sourced models like LLaMa [40], Alpaca [38], and Vicuna [9] have furthered the understanding of LLMs and facilitated their experimentation. While our approach, Gorilla, incorporates techniques akin to those mentioned, its primary emphasis is on enhancing the LLMs’ ability to utilize millions of tools, as opposed to refining their conversational skills. Additionally, we pioneer the study of fine-tuning a base model by supplementing it with information retrieval - a first, to the best of our knowledge.
:::

**大语言模型** 近来 LLM 领域的迅猛进展革新了许多下游领域 [10, 40, 48, 47],不仅包括传统的自然语言处理任务,也包括程序合成。其中许多进展来自用提示 [44, 14] 与指令微调 [11, 31, 43, 15] 增强预训练大语言模型。LLaMa [40]、Alpaca [38] 与 Vicuna [9] 等近期的开源模型加深了对大语言模型的理解,也便利了对它们的实验。我们的方法 Gorilla 虽然采用了与上述类似的技术,但其重点在于增强大语言模型使用数百万工具的能力,而非打磨其对话技巧。此外,据我们所知,我们率先研究了通过补充信息检索来微调基座模型。

::: en
Tool Usage The discussion of tool usage within LLMs has seen an upsurge, with models like Toolformer taking the lead [33, 19, 21, 26]. Tools often incorporated include web-browsing [34], calculators [12, 39], translation systems [39], and Python interpreters [14]. While these efforts can be seen as preliminary explorations of marrying LLMs with tool usage, they generally focus on specific tools. Our paper, in contrast, aims to explore a vast array of tools (i.e., API calls) in an open-ended fashion, potentially covering a wide range of applications.
:::

**工具使用** 大语言模型中工具使用的讨论日益升温,以 Toolformer 等模型为代表 [33, 19, 21, 26]。常被纳入的工具包括网页浏览 [34]、计算器 [12, 39]、翻译系统 [39] 和 Python 解释器 [14]。这些工作可以视为把大语言模型与工具使用相结合的初步探索,但它们大多只关注特定工具。与之相反,我们的论文旨在开放式地探索大量工具(即 API 调用),可能覆盖广泛的应用。

::: en
With the recent launch of Toolformer [33] and GPT-4 [29], the importance of API calls has been highlighted, encouraging many works in employing API calls as tooling [35, 24]. Moreover, the application of API calls in robotics has been explored to some extent [41, 1]. However, these works primarily aim at showcasing the potential of “prompting” LLMs rather than establishing a systematic method for evaluation and training (including fine-tuning). Our work, on the other hand, concentrates on systematic evaluation and building a pipeline for future use.
:::

随着 Toolformer [33] 与 GPT-4 [29] 的近期发布,API 调用的重要性得到凸显,催生了许多把 API 调用用作工具的工作 [35, 24]。此外,API 调用在机器人学中的应用也得到了一定程度的探索 [41, 1]。然而,这些工作主要旨在展示“提示”大语言模型的潜力,而不是建立系统的评估与训练(包括微调)方法。我们的工作则专注于系统化评估,并为未来使用构建完整管线。

::: en
LLMs for Program Synthesis Harnessing LLMs for program synthesis has historically been a challenging task [23, 7, 45, 16, 13, 20]. Researchers have proposed an array of strategies to prompt LLMs to perform better in coding tasks, including in-context learning [44, 18, 7], task decomposition [17, 46], and self-debugging [8, 36]. Besides prompting, there have also been efforts to pretrain language models specifically for code generation [28, 22, 27].
:::

**面向程序合成的 LLM** 利用大语言模型做程序合成历来是一项艰巨的任务 [23, 7, 45, 16, 13, 20]。研究者提出了一系列让大语言模型在编码任务上表现更好的提示策略,包括上下文学习(in-context learning)[44, 18, 7]、任务分解 [17, 46] 和自我调试(self-debugging)[8, 36]。除了提示之外,也有专门为代码生成预训练语言模型的工作 [28, 22, 27]。

::: en
However, these strategies focus on prompting large language models or pre-training them for general program synthesis. In our research, in contrast, we focus on a much restricted domain: the synthesis of linear programs using API calls. General program synthesis, not only is complex, but is also hard to verify and evaluate. API calls, on the other hand, function more like tool usage. This allows the LLM to significantly expand its capabilities without grappling with low-level implementation details.
:::

然而,这些策略要么聚焦于提示大语言模型,要么为通用程序合成进行预训练。与之相反,我们的研究聚焦于一个受限得多的领域:用 API 调用合成线性程序。通用程序合成不仅复杂,而且难以验证与评估;API 调用则更像工具使用,这使大语言模型能够显著扩展自身能力,而无需纠缠于底层实现细节。

### 3 方法(Methodology)

::: en
In this section, we describe APIBench, a comprehensive benchmark constructed from TorchHub, TensorHub, and HuggingFace API Model Cards. We begin by outlining the process of collecting the API dataset and how we generated instruction-answer pairs. We then introduce Gorilla, a novel training paradigm with a information–retriever incorporated into the training and inference pipelines. Finally, we present our AST tree matching evaluation metric.
:::

本节介绍 APIBench,一个由 TorchHub、TensorHub 与 HuggingFace 的 API 模型卡(model card)构建的综合基准。我们先概述收集 API 数据集以及生成指令-答案对的过程;然后介绍 Gorilla,一种在训练与推理管线中都融入了信息检索器的新训练范式;最后给出我们的 AST 树匹配评估指标。

### 3.1 数据集收集(Dataset Collection)

::: en
To collect the dataset, we meticulously recorded all online model cards for HuggingFace’s “The Model Hub”, PyTorch Hub, and TensorFlow Hub Models. Throughout the rest of the paper, we call these HuggingFace, Torch Hub, and TensorFlow Hub respectively for brevity.
:::

为收集数据集,我们细致记录了 HuggingFace 的“The Model Hub”、PyTorch Hub 与 TensorFlow Hub Models 的全部在线模型卡。为简洁起见,在本文其余部分,我们分别称它们为 HuggingFace、Torch Hub 与 TensorFlow Hub。

::: en
API Documentation The HuggingFace platform hosts and servers about 203,681 models. However, many of them have poor documentation, lack dependencies, have no information in their model card, etc. To filter these out, we pick the top 20 models from each domain. We consider 7 domains in multimodal data, 8 in CV, 12 in NLP, 5 in Audio, 2 in tabular data, and 2 in reinforcement learning. Post filtering, we got a total of 925 models from HuggingFace. TensorFlow Hub is versioned into v1 and v2. The latest version (v2) has 801 models in total, and we process all of them. Post filtering out models, whose mode cards had little to no information, we are left with 626 models. Similar to TensorFlow Hub, we get 95 models from Torch Hub. We then converted the model cards for each of these 1,645 API calls into a json object with the following fields: {domain, framework, functionality, api_name, api_call, api_arguments, environment_requirements, example_code, performance, and description.}. We provide more information in the Appendix. These fields were chose to generalize beyond the API calls within ML domain, to other domains, includin RESTful API calls.
:::

**API 文档** HuggingFace 平台托管着约 203,681 个模型。然而其中许多文档质量差、缺少依赖、模型卡没有任何信息等。为把这些过滤掉,我们选取每个领域的前 20 个模型:多模态数据 7 个领域、计算机视觉(CV)8 个、自然语言处理(NLP)12 个、音频 5 个、表格数据 2 个、强化学习 2 个。过滤后,我们从 HuggingFace 共得到 925 个模型。TensorFlow Hub 分为 v1 与 v2 两个版本,最新版本(v2)共有 801 个模型,我们全部处理;把模型卡几乎没有信息的模型过滤掉后,剩下 626 个模型。与 TensorFlow Hub 类似,我们从 Torch Hub 得到 95 个模型。随后,我们把这 1,645 个 API 调用各自的模型卡转换成一个 json 对象,包含如下字段:{domain, framework, functionality, api_name, api_call, api_arguments, environment_requirements, example_code, performance, and description.}。我们在附录中提供更多信息。选择这些字段,是为了把适用范围推广到 ML 领域之外的 API 调用,例如 RESTful API 调用。

::: en
Figure 3: Gorilla: A system for enabling LLMs to interact with APIs. The upper half represents the training procedure as described in Sec 3. This is the most exhaustive API data-set for ML to the best of our knowledge. During inference (lower half), Gorilla supports two modes - with retrieval, and zero-shot. In this example, it is able to suggest the right API call for generating the image from the user’s natural language query.
:::

**图 3**:Gorilla——让大语言模型与 API 交互的系统。上半部分表示第 3 节所述的训练流程。据我们所知,这是面向 ML 的最详尽的 API 数据集。推理时(下半部分),Gorilla 支持两种模式——带检索与零样本。在本例中,它能够针对用户的自然语言查询,为生成图像建议正确的 API 调用。

::: en
Instruction Generation Guided by the self-instruct paradigm [42], we employed GPT-4 to generate synthetic instruction data. We provided three in-context examples, along with a reference API documentation, and tasked the model with generating real-world use cases that call upon the API. We specifically instructed the model to refrain from using any API names or hints when creating instructions. We constructed six examples (Instruction-API pairs) for each of the three model hubs. These 18 points, were the only hand-generated or modified data. For each of our 1,645 API datapoints, we sample 3 of 6 corresponding instruction examples to generate a total of 10 instruction-api pairs as demonstrated in Figure 3. We would like to highlight that we only need to employ GPT-4 to generate the instructions and this can be swapped with open-source alternatives such as LLaMA, Alpaca, etc.
:::

**指令生成** 在 self-instruct 范式 [42] 的指导下,我们用 GPT-4 生成合成指令数据。我们提供三个上下文示例和一份参考 API 文档,让模型生成调用该 API 的真实世界用例;我们特意指示模型在创建指令时不要使用任何 API 名称或提示。我们为三个模型 hub 各构建了六个示例(指令- API 对);这 18 个样本是仅有的人工生成或修改的数据。对我们 1,645 个 API 数据点中的每一个,我们从对应的 6 个指令示例中采样 3 个,最终生成共 10 个指令- API 对,如图 3 所示。我们想强调的是,我们只需用 GPT-4 生成指令,这一步可以换成 LLaMA、Alpaca 等开源替代品。

### 3.2 Gorilla 模型(Gorilla)

::: en
Our model Gorilla, is retrieve-aware finetuned LLaMA-7B model, specifically for API calls. As shown in Fig 3, we employ self-instruct to generate {instruction, API} pairs. To fine-tune LLaMA, we convert this to a user-agent chat-style conversation, where each data-point is a conversation with one round each for the user and the agent. We then perform standard instruction finetuning on the base LLaMA-7B model. For our experiments, we train Gorilla with and without the retriever.
:::

我们的模型 Gorilla 是一个检索感知(retrieve-aware)微调的 LLaMA-7B 模型,专门面向 API 调用。如图 3 所示,我们用 self-instruct 生成 {instruction, API} 对。为了微调 LLaMA,我们把它转换成用户-助手的对话形式,每个数据点都是用户与助手各一轮的对话;然后在基座 LLaMA-7B 模型上执行标准的指令微调。在实验中,我们分别训练带检索器与不带检索器的 Gorilla。

::: en
API Call with Constraints API calls often come with inherent constraints. These constraints necessitate that the LLM not only comprehend the functionality of the API call but also categorize the calls according to different constraint parameters. This requirement introduces an additional layer of complexity to the process, demanding a more nuanced understanding from the LLM. Specifically, for machine learning API calls, two common sets of constraints are: parameter size and a lower bound on accuracy. Consider, for instance, the following prompt: “Invoke an image classification model that uses less than 10M parameters, but maintains an ImageNet accuracy of at least 70%”. Such a prompt presents a substantial challenge for the LLM to accurately interpret and respond to. Not only must the LLM understand the user’s functional description, but it also needs to reason about the various constraints embedded within the request. This challenge underlines the intricate demands placed on LLMs in real-world API calls. It is not sufficient for the model to merely comprehend the basic functionality of an API call; it must also be capable of navigating the complex landscape of constraints that accompany such calls. These observations necessitate the need to fine-tune an LLM for APIs.
:::

**带约束的 API 调用** API 调用往往带有固有约束。这些约束要求大语言模型不仅理解 API 调用的功能,还要按不同的约束参数对调用分类。这给流程增加了额外的复杂性,要求大语言模型具备更细致的理解。具体到机器学习 API 调用,两组常见约束是:参数量与准确率下界。例如这样一个提示:“调用一个参数量少于 10M、但在 ImageNet 上保持至少 70% 准确率的图像分类模型”。这样的提示对大语言模型来说,要准确解读并回应是个不小的挑战:它不仅要理解用户的功能描述,还要推理请求中嵌入的各种约束。这一挑战凸显了真实世界 API 调用对大语言模型的复杂要求——仅仅理解 API 调用的基本功能并不够,还必须能够在伴随调用而来的复杂约束版图中穿行。这些观察使得为 API 微调大语言模型成为必要。

::: en
Retriever-Aware training For training with retriever, the instruction-tuned dataset, also has an additional "Use this API documentation for reference: <retrieved_API_doc_JSON>" appended to the user prompt. Through this, we aim to teach the LLM to parse the second half of the question to answer the first half. We demonstrate that this a) makes the LLM adapt to test-time changes in API documentation, and b) improves performance from in-context learning, and finally c) show that it reduces hallucination error.
:::

**检索器感知训练** 用检索器训练时,指令微调数据集的用户提示后还会附加“Use this API documentation for reference: <retrieved_API_doc_JSON>”。我们借此想让大语言模型学会解析问题的后半部分来回答前半部分。我们证明这能:a) 让大语言模型适应测试时 API 文档的变化;b) 提升上下文学习的表现;c) 减少幻觉错误。

::: en
Surprisingly, we find that augmenting a LLM with retrieval, does not always lead to improved performance, and can at-times hurt performance. We share more insights along with details in Sec 4.
:::

出乎意料的是,我们发现给大语言模型加检索并不总能带来提升,有时反而会损害性能。我们将在第 4 节分享更多见解与细节。

::: en
Gorilla Inference During Inference, the user provides the prompt in natural language (Fig: 3). This can be for a simple task (e.g, “I would like to identify the objects in an image”), or they can specify a vague goal, (.e.g, “I am going to the zoo, and would like to track animals”). Gorilla, similar to training, can be used for inference in two modes: zero-shot and with retrieval. In zero-shot, this prompt (with NO further prompt tuning) is fed to the Gorilla LLM model when then returns the API call that will help in accomplishing the task and/or goal. In retrieval mode, the retriever (either of BM25 or GPT-Index) first retrieves the most up-to-date API documentation stored in the API Database. This is then concatenated to the user prompt along with the message Use this API documentation for reference: before feeding it to Gorilla. The output of Gorilla is an API to be invoked. Besides the concatenation as described, we do NO further prompt tuning in our system. While we do have a system to execute these APIs, that is not a focus of this paper.
:::

**Gorilla 推理** 推理时,用户以自然语言给出提示(图 3)。它可以是一个简单任务(例如“我想识别图片中的物体”),也可以是一个模糊的目标(例如“我要去动物园,想追踪动物”)。与训练类似,Gorilla 的推理也支持两种模式:零样本与带检索。零样本模式下,该提示(不做任何进一步的提示工程)被直接送入 Gorilla 大语言模型,模型返回有助于完成任务和/或目标的 API 调用。检索模式下,检索器(BM25 或 GPT-Index)先从 API 数据库中检索最新的 API 文档,然后连同消息“Use this API documentation for reference:”一起拼接进用户提示,再喂给 Gorilla。Gorilla 的输出是一个待调用的 API。除了上述拼接,我们在系统中不做任何进一步的提示工程。虽然我们确有执行这些 API 的系统,但这不是本文的重点。

### 3.3 验证 API(Verifying APIs)

::: en
Inductive program synthesis, where a program is synthesized to satisfy test cases, has found success in several avenues [4, 25]. However, test cases fall short when evaluating API calls, as it is often hard to verify the semantic correctness of the code. For example, consider the task of classifying an image. There are over 40 different models that can be used for the task. Even if we were to narrow down to a single family of Densenet, there are four different configurations possible. Hence, there exist multiple correct answers and it is hard to tell if the API being used is functionally equivalent to the reference API by unit tests. Thus, to evaluate the performance of our model, we compare their functional equivalence using the dataset we collected. To trace which API in the dataset is the LLM calling, we adopt the AST tree-matching strategy. Since we only consider one API call in this paper, checking if the AST of the candidate API call is a sub-tree of the reference API call reveals which API is being used in the dataset.
:::

归纳式程序合成(inductive program synthesis)——即合成满足测试用例的程序——已在多个方向取得成功 [4, 25]。然而,用测试用例评估 API 调用并不合适,因为代码的语义正确性往往难以验证。例如考虑图像分类任务:有超过 40 个不同的模型可用于该任务;即使收窄到 Densenet 一个家族,也有四种可能的配置。因此存在多个正确答案,很难用单元测试判断所用 API 是否与参考 API 功能等价。于是,为评估模型性能,我们用自建数据集比较它们的功能等价性。为了追踪大语言模型调用的是数据集中的哪个 API,我们采用 AST 树匹配策略。由于本文只考虑单个 API 调用,检查候选 API 调用的 AST 是否为参考 API 调用的子树,即可揭示所用的是数据集中的哪个 API。

::: en
Identifying and even defining hallucinations can be challenging. We use the AST matching process to directly identify the hallucinations. We define a hallucination as an API call that is not a sub-tree of any API in the database – invoking an entirely imagined tool. This form of hallucination is distinct from invoking an API incorrectly which we instead define as an error.
:::

识别甚至定义幻觉都可能很有挑战。我们用 AST 匹配过程来直接识别幻觉。我们把幻觉(hallucination)定义为:一个不是数据库中任何 API 之子树的 API 调用——即调用一个完全凭空想象的工具。这种幻觉有别于错误地调用某个 API,后者我们定义为错误(error)。

::: en
AST Sub-Tree Matching We perform AST sub-tree matching to identify which API in our dataset is the LLM calling. Since each API call can have many arguments, we need to match on each of these arguments. Further, since, Python allows for default arguments, for each API, we define which arguments to match in our database. For example, we check repo_or_dir and model arguments in our function call. In this way, we can easily check if the argument matches the reference API or not. Please refer to Fig. 4 for more details. In this example, Gorilla returns a torch API call. We first build the tree, and verify that it matches a subtree in our dataset along nodes torch.hub.load, pytorch/vision, and densenet121. But, we don’t check for match along leaf node pretrained = True since that is an optional python argument.
:::

**AST 子树匹配** 我们执行 AST 子树匹配,来确定大语言模型调用的是数据集中的哪个 API。由于每个 API 调用可以有许多参数,我们需要对每个参数进行匹配;又因为 Python 允许默认参数,我们为每个 API 预先定义数据库中要匹配哪些参数。例如,在函数调用中我们检查 repo_or_dir 与 model 两个参数,这样就能轻松检查参数是否与参考 API 匹配。更多细节请见图 4:示例中 Gorilla 返回一个 torch API 调用,我们先建树,再验证它与数据集中沿 torch.hub.load、pytorch/vision 与 densenet121 节点的某个子树匹配;但我们不检查叶节点 pretrained = True 是否匹配,因为那是可选的 Python 参数。

::: en
Figure 4: AST Sub-Tree Matching to evaluate API calls. On the left is an API call returned by Gorilla. We first build the associated API tree. We then compare this to our dataset, to see if the API dataset has a subtree match. In the above example, the matching subtree is highlighted in brown, signifying that the API call is indeed correct. Pretrained=True is an optional argument.
:::

**图 4**:用 AST 子树匹配评估 API 调用。左边是 Gorilla 返回的一个 API 调用。我们首先构建对应的 API 树,然后与数据集比较,看 API 数据集中是否存在子树匹配。上例中,匹配的子树以棕色高亮,表明该 API 调用确实正确。Pretrained=True 是可选参数。

### 4 评估(Evaluation)

::: en
We carried out an array of experiments on our collected dataset, benchmarking our model Gorilla with other models, and exploring how different retrieval methods may impact the performance of the model in making API calls. We then demonstrate that Gorilla can easily adapt to test-time changes in API documentation. In addition, we assess Gorilla’s ability to reason about API calls under constraints. Lastly, we examined how integrating different retrieval methods during training influences the model’s final performance.
:::

我们在自建数据集上开展了一系列实验:把 Gorilla 与其他模型对标,探索不同检索方法如何影响模型进行 API 调用的性能;随后证明 Gorilla 能轻松适应测试时 API 文档的变化;此外评估 Gorilla 在约束条件下推理 API 调用的能力;最后考察训练时整合不同检索方法对模型最终性能的影响。

::: en
Baselines Primarily, we compare Gorilla with state-of-the-art language models in a zero-shot setting. The models under consideration include: GPT-4 by OpenAI, we use the gpt-4-0314 checkpoint; GPT-3.5-turbo with the gpt-3.5-turbo-0301 checkpoint, both of which are RLHF-tuned model specifically designed for conversation; Claude with claude-v1 checkpoint, a language model by Anthropic, renowned for its lengthy context capabilities; LLaMA-7B, a large language model by Meta and the finest open-source model to date.
:::

**基线** 我们主要把 Gorilla 与最先进的大语言模型在零样本设定下比较。所考察的模型包括:OpenAI 的 GPT-4,使用 gpt-4-0314 检查点;GPT-3.5-turbo,使用 gpt-3.5-turbo-0301 检查点——两者都是专为对话设计、经 RLHF 调优的模型;Claude,使用 claude-v1 检查点,是 Anthropic 的大语言模型,以长上下文能力著称;LLaMA-7B,Meta 的大语言模型,迄今最好的开源模型。

::: en
Retrievers The term Zero-shot (abbreviated as 0-shot in tables) refers to scenarios where no retriever is used. The sole input to the model is the user’s natural language prompt. For BM25, we consider each API as a separate document. During retrieval, we use the user’s query to search the index and fetch the most relevant (top-1) API. This API is concatenated with the user’s prompt to query the LLMs. Similarly, GPT-Index refers to the retrieval model text-davinci-003 from OpenAI. Like BM25, each API call is indexed as an individual document, and the most relevant document, given a user query, is retrieved and appended to the user prompt. Lastly, we include an Oracle retriever, which serves two purposes: first, to identify the potential for performance improvement through more efficient retrievers, and second, to assist users who know which API to use but may need to help invoking it. In all cases, when a retriever is used, it is appended to the user’s prompt as follows: <user_prompt> Use this API documentation for reference: <retrieved_API_doc_JSON>. The dataset for these evaluations is detailed in Sec 3. We emphasize that we have maintained a holdout test set on which we report our findings. The holdout test set was created by dividing the self-instruct dataset’s instruction, API pairs into training and testing sets.
:::

**检索器** 术语 Zero-shot(表中缩写为 0-shot)指不使用检索器的情形,模型的唯一输入是用户的自然语言提示。BM25 把每个 API 视为单独的文档;检索时用用户查询搜索索引,取回最相关(top-1)的 API,再把它与用户提示拼接后查询大语言模型。类似地,GPT-Index 指 OpenAI 的检索模型 text-davinci-003:与 BM25 一样,每个 API 调用被索引为单独的文档,给定用户查询后取回最相关的文档并附加到用户提示。最后,我们纳入 oracle 检索器,它有两个用途:其一,识别通过更高效的检索器可能带来的性能提升空间;其二,帮助那些知道该用哪个 API、但可能需要协助完成调用的用户。所有情形下,使用检索器时都把它按如下形式附加到用户提示:<user_prompt> Use this API documentation for reference: <retrieved_API_doc_JSON>。这些评测所用的数据集详见第 3 节。我们强调,我们维护了一个留出测试集(holdout test set)并在其上报告结果;留出测试集是把 self-instruct 数据集的指令- API 对划分为训练集与测试集而创建的。

### 4.1 API 调用上的 AST 准确率(AST Accuracy on API call)

::: en
We first demonstrate the results for the AST accuracy for different models. We present the results in Tab. 1. We test each model for different retriever settings defined above. We report the overall accuracy, the error by hallucination and the error by selecting wrong API call. Note that for TorchHub and TensorHub, we evaluate all the models using AST tree accuracy score. However, for HuggingFace, since the dataset is not exhaustive, for all the models except Gorilla, we only check if they can provide the correct domain names. So this problem reduces to picking one of the multiple choices. Figure 5: Accuracy with GPT-retriever. Gorilla outperforms on Torch Hub and Hugging-Face while matching performance on Tensorflow Hub for all existing SoTA LLMs - closed source, and open source.
:::

我们首先展示不同模型的 AST 准确率结果,见表 1。我们在上文定义的各种检索器设定下测试每个模型,报告总体准确率、幻觉导致的错误与选错 API 调用导致的错误。注意,对 TorchHub 与 TensorHub,我们用 AST 树准确率评分评估所有模型;但对 HuggingFace,由于数据集并非穷尽,对除 Gorilla 外的所有模型,我们只检查它们能否给出正确的域名(domain),因此这个问题简化为从多个选项中挑一个。**图 5**:使用 GPT 检索器时的准确率。在 Torch Hub 与 HuggingFace 上 Gorilla 更优,在 TensorFlow Hub 上则与所有现有 SoTA 大语言模型(闭源与开源)持平。

::: en
Finetuning without Retrieval In Tab. 1 we show that lightly fine-tuned Gorilla gets the state-of-the-art performance zero-shot over all the models, 20.43% better than GPT-4 and 10.75% better than ChatGPT. When compared to other open-source models LLAMA, the improvement is as big as 83%. his suggests quantitatively, that finetuning is better than retrieval, at-least in our scope.
:::

**不带检索器的微调** 表 1 显示,轻量微调的 Gorilla 在零样本下取得超过所有模型的最先进性能:比 GPT-4 高 20.43%,比 ChatGPT 高 10.75%;与其他开源模型 LLAMA 相比,提升高达 83%。这从数量上表明,至少在我们的范围内,微调优于检索。

::: en
In addition, we found that finetuning without retriever and putting ground truth retriever in evaluation time rarely helps the performance: 0.88% worse in TensorHub and 0.97% better in HuggingFace. If we put BM25 or GPT-Index as retriever, results will be significantly dropped: 21.50% in Torch Hub and 47.57% in HuggingFace. The result illustrates that adding a non-optimal retriever at test time will sometime misguide the model and result in more errors. We will discuss an interesting ablation on how finetuning with the retriever will help the performance in the next paragraph.
:::

此外,我们发现:不带检索器微调、评测时却放入真值(ground truth)检索器,对性能几乎无益——TensorHub 上差 0.88%,HuggingFace 上好 0.97%。如果改用 BM25 或 GPT-Index 作检索器,结果会显著下滑:Torch Hub 上降 21.50%,HuggingFace 上降 47.57%。这一结果表明,测试时加入非最优检索器,有时会误导模型、导致更多错误。我们将在下一段讨论一个有趣的消融实验:带检索器微调如何帮助性能。

::: en
Table 1: Evaluating LLMs on Torch Hub, HuggingFace, and Tensorflow Hub APIs. Finetuning with Retrieval We now discuss an interesting experiment on how finetuning language with retriever incorporated is helping the performance. The settings for this experiment are finetuning the base LLAMA with the prompt (instruction generated), reference API document (from golden-truth oracle), and the example output generated by GPT-4. In Tab. 2, we can see that incorporating ground truth retriever in the finetuning pipeline achieves significantly better results 12.37% better than training without retriever in Torch Hub and 23.46% better in HuggingFace. However, we found that at evaluation time, current retrievers still have a big gap between the ground truth retriever: using GPT-Index at evaluation results in 29.20% accuracy degradation, and using BM25 results in a 52.27% accuracy degradation. Nevertheless, we can still conclude that with a better retriever, finetuning with retriever is still a better method to adopt while in another scenario, when a good retriever is not available, zero-shot finetuning might be the preferred choice. Figure 6: Gorilla’s retriever–aware training enables it to react to changes in the APIs. The second column demonstrates changes in model upgrading FCN’s ResNet–50 backbone to ResNet–101. The third column demonstrate changes in model registry from pytorch/vision to NVIDIA/DeepLearningExamples:torchhub
:::

**表 1**:在 Torch Hub、HuggingFace 与 TensorFlow Hub API 上评估各大语言模型。**带检索器的微调** 我们现在讨论一个有趣的实验:微调中引入检索器如何帮助性能。该实验的设定是:用提示(生成的指令)、参考 API 文档(来自 golden-truth 的 oracle)以及 GPT-4 生成的示例输出来微调基座 LLAMA。从表 2 可以看到,在微调管线中加入真值检索器能取得显著更好的结果:Torch Hub 上比不带检索器训练高 12.37%,HuggingFace 上高 23.46%。但我们发现,评测时当前检索器与真值检索器之间仍有巨大差距:评测时用 GPT-Index 会导致 29.20% 的准确率下降,用 BM25 会导致 52.27% 的下降。尽管如此,我们仍可得出结论:有更好的检索器可用时,带检索器微调仍是更好的方法;而在另一种场景——没有好的检索器可用时——零样本微调可能是更可取的选择。**图 6**:Gorilla 的检索器感知训练使其能应对 API 的变化。第二列展示模型升级——把 FCN 的 ResNet–50 主干升级为 ResNet–101;第三列展示模型注册表的变化——从 pytorch/vision 迁移到 NVIDIA/DeepLearningExamples:torchhub。

::: en
Table 2: Comparison of retrieval techniques. Hallucination with LLM One phenomenon we observe is that zero-shot prompting with LLMs (GPT-4/GPT-3.5) to call APIs results in dire hallucination errors. These errors, while diverse, commonly manifest in erroneous behavior such as the model invoking the "Auto-Model.from_pretrained(dir_name)" command with arbitrary GitHub repository names. Surprisingly, we also found that in TorchHub, HuggingFace and TensorFlow Hub, GPT-3.5 has less hallucination errors than GPT-4. This finding is also consistent for the settings when various retrieving methods are provided: 0-shot, BM25, GPT-Index and the oracle. This might suggest that RLHF plays a central role in turning the model to be truthful. Additional examples and discussion are in Appendix.
:::

**表 2**:检索技术对比。**大语言模型的幻觉** 我们观察到的现象之一是:用零样本提示让大语言模型(GPT-4/GPT-3.5)调用 API,会产生严重的幻觉错误。这些错误多种多样,但常见表现为模型以任意的 GitHub 仓库名调用“Auto-Model.from_pretrained(dir_name)”之类的错误行为。出人意料的是,我们还发现在 TorchHub、HuggingFace 与 TensorFlow Hub 上,GPT-3.5 的幻觉错误比 GPT-4 少;在提供各种检索方法(0-shot、BM25、GPT-Index 与 oracle)的设定下,这一发现同样成立。这可能表明,RLHF 在让模型变得诚实方面起着核心作用。更多示例与讨论见附录。

### 4.2 测试时的文档变更(Test-Time Documentation Change)

::: en
The rapidly evolving nature of API documentation presents a significant challenge for the application of LLMs in this field. These documents are often updated at a frequency that outpaces the retraining or fine-tuning schedule of LLMs, making these models particularly brittle to changes in the information they are designed to process. This mismatch in update frequency can lead to a decline in the utility and reliability of LLMs over time.
:::

API 文档快速演进的特性,给大语言模型在这一领域的应用带来了重大挑战。这些文档的更新频率往往超过大语言模型的再训练或微调周期,使得这些模型对其设计所要处理的信息的变化格外脆弱。这种更新频率的错配,会导致大语言模型的有用性与可靠性随时间下降。

::: en
However, with the introduction of Gorilla’s retriever-aware training, we can readily adapt to changes in API documentation. This novel approach allows the model to remain updated and relevant, even as the API documentation it relies on undergoes modifications. This is a pivotal advancement in the field, as it ensures that the LLM maintains its efficacy and accuracy over time, providing reliable outputs irrespective of changes in the underlying documentation.
:::

然而,凭借 Gorilla 的检索器感知训练,我们能够轻松适应 API 文档的变化。这一新方法让模型即使在其依赖的 API 文档发生修改时,也能保持更新与相关。这是该领域的一个关键进展:无论底层文档如何变化,它都确保大语言模型长期保持有效与准确,提供可靠的输出。

::: en
For instance, consider the scenario illustrated in Figure 6, where the training of Gorilla has allowed it to react effectively to changes in APIs. This includes alterations such as upgrading the FCN’s ResNet-50 backbone to ResNet-101, as demonstrated in the second column of the figure. This capability ensures that the LLM remains relevant and accurate even as the underlying models and systems undergo upgrades and improvements. Furthermore, the third column in Figure 6 shows how Gorilla adapts to changes in the model registry from pytorch/vision to NVIDIA/DeepLearningExamples:torchhub. This reflects the model’s ability to adjust to shifts in API sources, which is vital as organizations may change their preferred model registries over time.
:::

例如,考虑图 6 所示的场景:对 Gorilla 的训练使其能有效应对 API 的变化,包括把 FCN 的 ResNet-50 主干升级为 ResNet-101 这类改动(如图第二列所示)。这种能力确保即便底层模型与系统经历升级与改进,大语言模型仍保持相关与准确。此外,图 6 第三列展示了 Gorilla 如何适应模型注册表从 pytorch/vision 到 NVIDIA/DeepLearningExamples:torchhub 的变化。这反映了模型调整自身以适应 API 来源变更的能力——当组织可能随时间更换其偏好的模型注册表时,这一点至关重要。

::: en
In summary, Gorilla’s ability to adapt to test-time changes in API documentation offers numerous benefits. It maintains its accuracy and relevance over time, adapts to the rapid pace of updates in API documentation, and adjusts to modifications in underlying models and systems. This makes it a robust and reliable tool for API calls, significantly enhancing its practical utility.
:::

总而言之,Gorilla 适应测试时 API 文档变化的能力带来诸多好处:它随时间保持准确与相关,跟得上 API 文档的快速更新,并能适应底层模型与系统的修改。这使它成为进行 API 调用的稳健而可靠的工具,显著增强了它的实用价值。

### 4.3 带约束的 API 调用(API Call with Constraints)

::: en
We now focus on the language model’s capability of understanding constraints. For any given task, which API call to invoke is typically a tradeoff between a multitude of factors. In the case of RESTFul APIs, it could be the cost of each invocation (\$), and the latency of response (ms), among others. Similarly, within the scope of ML APIs, it is desirable for Gorilla to respect constraints such as accuracy, number of learnable parameters in the model, the size on disk, peak memory consumption, FLOPS, etc. We present the underlying ablation study evaluating the ability of different models in zero-shot and with retrievers settings to respect a given accuracy constraint. This setting is best understood with an example. If the user were to ask for an Image classification model that achieves at least 80% top-1 accuracy on the Imagenet dataset, then while both are classification models hosted by Torch Hub, ResNeXt-101 32x16d with a top-1 accuracy of 84.2% would be the right model whose API to call and not, say, MobileNetV2 which has a top-1 accuracy of 71.88%.
:::

我们现在关注大语言模型理解约束的能力。对任何给定任务,调用哪个 API 通常是多种因素之间的权衡。对 RESTful API 来说,可能是每次调用的费用(\$)与响应延迟(ms)等;类似地,在 ML API 的范围内,希望 Gorilla 尊重准确率、模型可学习参数量、磁盘占用、峰值内存消耗、FLOPS 等约束。我们给出相应的消融研究,评估不同模型在零样本与带检索器设定下遵守给定准确率约束的能力。这一设定用例子最容易理解:如果用户要求一个在 Imagenet 数据集上 top-1 准确率至少 80% 的图像分类模型,那么虽然两者都是 Torch Hub 托管的分类模型,应该调用 top-1 准确率为 84.2% 的 ResNeXt-101 32x16d 的 API,而不是比如说 top-1 准确率只有 71.88% 的 MobileNetV2。

::: en
Table 3: Evaluating LLMs on constraint-aware API invocations. For Table 3, we filtered a subset of the Torch Hub dataset that had accuracy defined for at least one-dataset in its model card (65.26% of TorchHub dataset in Table 1). We notice that with constraints, understandably, the accuracy drops across all models, with and without a retriever. Gorilla is able to match performance with the best-performing model GPT-3.5 when using retrievals (BM25, GPT-Index) and has the highest accuracy in the Zero-shot case. This highlights Gorilla’s ability to navigate APIs while considering the trade-offs between different constraints.
:::

**表 3**:在约束感知的 API 调用上评估各大语言模型。对表 3,我们从 Torch Hub 数据集中筛出模型卡上至少对一个数据集定义了准确率的子集(占表 1 中 TorchHub 数据集的 65.26%)。可以理解,加入约束后,所有模型在带与不带检索器时的准确率都下降了。使用检索(BM25、GPT-Index)时,Gorilla 能与表现最好的模型 GPT-3.5 持平;而在零样本情形下,Gorilla 的准确率最高。这凸显了 Gorilla 在权衡不同约束的同时穿行于 API 之间导航的能力。

### 5 结论(Conclusion)

::: en
LLMs are swiftly gaining popularity across diverse domains. In our study, we spotlight techniques designed to enhance the LLM’s ability to accurately identify the appropriate API for a specific task—a significant but often overlooked aspect in the advancement of this technology. Since APIs function as a universal language enabling diverse systems to communicate effectively, their correct usage can boost the ability of LLMs to interact with tools in the wider world. In this paper, we propose Gorilla, a new novel pipeline for finetuning LLMs to call APIs. The finetuned model’s performance surpasses prompting the state-of-the-art LLM (GPT-4) in three massive datasets we collected. Gorilla generates reliable API calls to ML models without hallucination, demonstrates an impressive capability to adapt to test-time API usage changes, and can satisfy constraints while picking APIs.
:::

大语言模型正在各个领域迅速流行。在本研究中,我们聚焦于增强大语言模型为特定任务准确识别合适 API 的能力的技术——这是这项技术进步中重要却常被忽视的方面。既然 API 是让不同系统有效通信的通用语言,正确使用 API 就能提升大语言模型与更广阔世界中工具交互的能力。本文提出 Gorilla,一个用于微调大语言模型调用 API 的全新管线。在我们收集的三个大规模数据集上,微调后的模型性能超过了提示最先进大语言模型(GPT-4)的表现。Gorilla 为 ML 模型生成可靠的 API 调用而不产生幻觉,展现出适应测试时 API 使用变化的出色能力,并能在挑选 API 的同时满足约束。

### 6 局限性与社会影响(Limitations & Social Impacts)

::: en
With the goal of wanting to have a challenging dataset, we chose ML APIs, given their functional similarity. The potential downside to APIs that focus on the ML domain, is their propensity to produce biased predictions if trained on skewed data, potentially disadvantaging certain sub-groups. To counter this concern and foster a deeper understanding of these APIs, we are releasing our extensive dataset, consisting of over 11,000 instruction-API pairs. This resource will serve the wider community as a valuable tool for studying and benchmarking existing APIs, contributing to a more fair and optimized usage of machine learning.
:::

出于想要一个有挑战性数据集的目标,我们选择了 ML API,因为它们在功能上彼此相似。聚焦 ML 领域的 API,其潜在缺点在于:若在偏斜数据上训练,它们可能产生有偏预测,从而不利于某些子群体。为回应这一担忧并促进对这些 API 更深入的理解,我们正在发布我们的大型数据集,其中包含超过 11,000 个指令- API 对。这一资源将成为更广泛社区研究现有 API 并为其建立基准的宝贵工具,助力更公平、更优化的机器学习使用。

### 7 致谢(Acknowledgement)

::: en
This research is supported in part by gifts to UC Berkley Sky Computing Lab from Astronomer, Google, IBM, Intel, Lacework, Microsoft, Nexla, Samsung SDS, Uber, and VMware.
:::

本研究部分得到 Astronomer、Google、IBM、Intel、Lacework、Microsoft、Nexla、Samsung SDS、Uber 与 VMware 向加州大学伯克利分校(UC Berkeley)Sky Computing Lab 捐赠的支持。

## 要点速览

- 动机:GPT-4 写 API 调用也不可靠——输入参数生成不准、幻觉出错误的 API 用法(图 1 中 GPT-4 报出不存在的模型、Claude 选错库);海量、重叠、频繁更新的 API 无法在单个上下文中描述完整,需要新基准与新训练方法。
- APIBench:抓取模型卡构建——TorchHub **94** 个 API 调用(全量)、TensorFlow Hub v2 共 **801** 个、过滤后 **626** 个(全量)、HuggingFace 每个任务类别下载量前 **20**、共 **925** 个,合计 **1,645** 个 API;每个 API 用 Self-Instruct 生成 **10** 条指令- API 对,人工仅构建 **18** 个示例。
- 评测用 AST 子树匹配:把生成代码解析为 AST,只匹配预定义参数(torch.hub.load 的 repo_or_dir 与 model);幻觉 = 调用不是库中任何 API 的子树(凭空想象工具),错用 API 则记为 error。
- 零样本主结果:轻量微调的 Gorilla 比 GPT-4 高 **20.43%**、比 ChatGPT 高 **10.75%**、比开源 LLAMA 高达 **83%**。
- 检索不总是帮忙:不带检索器微调后,测试时加真值检索器几乎无益(TensorHub 差 **0.88%**、HuggingFace 好 **0.97%**);换 BM25/GPT-Index 则准确率大跌 **21.50%**(Torch Hub)/**47.57%**(HuggingFace)——非最优检索器会误导模型。
- 检索器感知训练:用户提示后拼接「Use this API documentation for reference: <文档>」一起微调;带 oracle 文档微调比不带提升 **12.37%**(Torch Hub)/**23.46%**(HuggingFace),但测试时 GPT-Index 仍降 **29.20%**、BM25 降 **52.27%**——检索器质量是瓶颈。
- 幻觉:零样本提示 GPT-4/GPT-3.5 调 API 幻觉严重(如以任意 GitHub 仓库名调用 Auto-Model.from_pretrained);意外的是三个数据集上 GPT-3.5 幻觉都少于 GPT-4,各检索设置(0-shot、BM25、GPT-Index、oracle)下一致——作者推测 RLHF 对模型「诚实」起核心作用。
- 测试时文档变更:Gorilla 能跟上 API 文档更新——FCN 主干从 ResNet-50 升级到 ResNet-101、模型注册表从 pytorch/vision 迁到 NVIDIA/DeepLearningExamples:torchhub,均能给出正确的新调用(图 6)。
- 约束推理:要求 ImageNet top-1 至少 **80%** 时,应选 ResNeXt-101 32x16d(**84.2%**)而非 MobileNetV2(**71.88%**);在准确率有定义的子集(占 TorchHub 集 **65.26%**)上,加约束后各模型准确率普遍下降,Gorilla 零样本最高、带检索时与最佳模型 GPT-3.5 持平。
- 与同讲材料的衔接:Toolformer 靠自监督学会插入少数工具调用,Gorilla 则针对海量变化的 API 给出「数据集构建 + 检索感知微调 + AST 评测」的系统管线,并以检索器跟进文档版本变化——这正是 MCP 这类标准化工具接入协议落地时要解决的「文档与版本漂移」问题。
