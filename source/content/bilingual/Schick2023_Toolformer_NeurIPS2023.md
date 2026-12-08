---
title: "Toolformer: Language Models Can Teach Themselves to Use Tools"
title_zh: "Toolformer:语言模型可以自学使用工具"
authors: Timo Schick, Jane Dwivedi-Yu, Roberto Dessì, Roberta Raileanu, Maria Lomeli, Luke Zettlemoyer, Nicola Cancedda, Thomas Scialom
venue: "NeurIPS 2023 · Meta AI Research"
kind: paper
tags: Toolformer,工具调用,自监督,API 调用,GPT-J,零样本
summary: Meta AI 提出自监督流程让 GPT-J 学会调用问答、搜索、计算器、翻译、日历五种 API:采样调用、执行、按是否降低后续词元损失过滤后微调;零样本下 LAMA 三个子集提升 11.7 / 5.2 / 18.6 分、数学基准胜过 GPT-3 175B,且不损害语言建模能力。
---

## 导读

大模型能从几个示例里学会新任务,却在算术、事实查询这类基础功能上不如一个小得多的专用模型。Meta AI 的这篇 NeurIPS 2023 论文给出的解法是让模型**自己学会用工具**:每个 API 只需少量人工示例,其余全部自监督。

方法分三步。①**采样**:给 GPT-J 一段文本和几句写好的示例,让它在文本中可能需要外部信息的位置生成 API 调用(位置按 `<API>` 词元的概率筛选)。②**执行**:真正调用 API,把结果填回去。③**过滤**:用加权交叉熵比较「带结果」与「不带结果」两种前缀对后续词元的预测损失,只保留确实降低损失的调用。最后在增强后的数据集上微调——它与原始文本完全相同,只多了有用的 API 调用,所以模型的语言建模能力不受损。

工具五种:问答系统(Atlas)、BM25 Wikipedia 搜索、计算器、NLLB 机器翻译、日历。零样本评测中,Toolformer 以 6.7B 的规模在 LAMA 三个子集上超过最佳基线 **11.7**、**5.2**、**18.6** 分,数学基准上明显优于 OPT(66B)与 GPT-3(175B);问答基准上靠 Wikipedia 搜索(**99.3%** 的样例)超过同规模基线但不及 GPT-3;关闭 API 调用后困惑度没有上升。作者也坦承局限:不能把工具链起来用、不能与工具交互(如翻看多条搜索结果)、对措辞敏感、样本效率低。

把它放在「工具调用与 MCP」一讲看:它代表「让模型自己决定何时、怎么调工具」的路线,与同讲 Gorilla(把工具扩展到上千个 API)和 MCP 规范(把工具接口标准化)正好构成从方法、规模到接口的三个层面。

## 全文对照翻译

> **译注**:译文覆盖摘要、第 1–8 节与致谢(原文第 1–10 页);参考文献与附录 A–D(全部提示词、微调细节、数据集说明、API 调用示例)未收录。图 1–3 的示例框、图 3 的少样本示例、表 1 / 表 10 的示例正文与各表表体未收录(表注均已译出);第 2 节给出的问答 API 插入提示词已译出。提取噪声已对照 PDF 修正并以 en 给出:两栏排版把多处句子切成两半(已合并)、页眉串入、图注混入正文、公式残片等;各表的具体数字请对照原文 PDF。

::: en
Abstract. Language models (LMs) exhibit remarkable abilities to solve new tasks from just a few examples or textual instructions, especially at scale. They also, paradoxically, struggle with basic functionality, such as arithmetic or factual lookup, where much simpler and smaller models excel. In this paper, we show that LMs can teach themselves to use external tools via simple APIs and achieve the best of both worlds. We introduce Toolformer, a model trained to decide which APIs to call, when to call them, what arguments to pass, and how to best incorporate the results into future token prediction. This is done in a self-supervised way, requiring nothing more than a handful of demonstrations for each API. We incorporate a range of tools, including a calculator, a Q&A system, a search engine, a translation system, and a calendar. Toolformer achieves substantially improved zero-shot performance across a variety of downstream tasks, often competitive with much larger models, without sacrificing its core language modeling abilities.
:::

**摘要** 语言模型(language model, LM)仅需少量示例或文字指令便能出色地解决新任务,在规模增大时尤其如此。然而矛盾的是,它们在算术或事实查询等基础功能上反而捉襟见肘,而这些恰是简单得多的小模型所擅长的。本文表明,LM 可以通过简单的 API 自学使用外部工具,从而兼得两者之长。我们提出 Toolformer,一个经过训练、能自行决定调用哪些 API、何时调用、传入什么参数、以及如何把结果最好地融入后续词元预测的模型。这一切以自监督方式完成,每个 API 只需要少量演示。我们纳入了多种工具,包括计算器、问答(Q&A)系统、搜索引擎、翻译系统和日历。Toolformer 在多种下游任务上取得大幅提升的零样本性能,常常可与比它大得多的模型相竞争,同时不牺牲其核心的语言建模能力。

### 1 引言(Introduction)

::: en
Large language models achieve impressive zero- and few-shot results on a variety of natural language processing tasks (Brown et al., 2020; Chowdhery et al., 2022, i.a.) and show several emergent capabilities (Wei et al., 2022). However, all of these models have several inherent limitations that can at best be partially addressed by further scaling. These limitations include an inability to access up-to-date information on recent events (Komeili et al., 2022) and the related tendency to hallucinate facts (Maynez et al., 2020; Ji et al., 2022), difficulties in understanding low-resource languages (Lin et al., 2021), a lack of mathematical skills to perform precise calculations (Patel et al., 2021) and an unawareness of the progression of time (Dhingra et al., 2022).
:::

大型语言模型在各类自然语言处理任务上取得了令人瞩目的零样本与少样本结果(Brown et al., 2020; Chowdhery et al., 2022 等),并展现出若干涌现能力(emergent capabilities)(Wei et al., 2022)。然而,所有这些模型都存在若干固有局限,继续扩大规模至多只能部分解决。这些局限包括:无法获取关于近期事件的最新信息(Komeili et al., 2022),以及由此伴生的幻觉(hallucination)事实的倾向(Maynez et al., 2020; Ji et al., 2022);难以理解低资源语言(Lin et al., 2021);缺乏进行精确计算的数学技能(Patel et al., 2021);以及对时间流逝缺乏感知(Dhingra et al., 2022)。

::: en
Figure 1: Exemplary predictions of Toolformer. The model autonomously decides to call different APIs (from top to bottom: a question answering system, a calculator, a machine translation system, and a Wikipedia search engine) to obtain information that is useful for completing a piece of text.
:::

**图 1**:Toolformer 的示例预测。模型自主决定调用不同的 API(自上而下:问答系统、计算器、机器翻译系统和 Wikipedia 搜索引擎),以获取对完成一段文本有用的信息。

::: en
A simple way to overcome these limitations of today's language models is to give them the ability to use external tools such as search engines, calculators, or calendars. However, existing approaches either rely on large amounts of human annotations (Komeili et al., 2022; Thoppilan et al., 2022) or limit tool use to task-specific settings only (e.g., Gao et al., 2022; Parisi et al., 2022), hindering a more widespread adoption of tool use in LMs. Therefore, we propose Toolformer, a model that learns to use tools in a novel way, which fulfills the following desiderata: • The use of tools should be learned in a self-supervised way without requiring large amounts of human annotations. This is important not only because of the costs associated with such annotations, but also because what humans find useful may be different from what a model finds useful.
:::

克服当今语言模型上述局限的一个简单办法,是赋予它们使用外部工具——如搜索引擎、计算器或日历——的能力。然而,现有做法要么依赖大量人工标注(Komeili et al., 2022; Thoppilan et al., 2022),要么把工具使用仅限于特定任务的场景(如 Gao et al., 2022; Parisi et al., 2022),阻碍了工具使用在 LM 中的更广泛普及。因此,我们提出 Toolformer,一个以全新方式学习使用工具的模型,它满足以下期望特性(desiderata):• 工具的使用应以自监督方式学习,无需大量人工标注。这不仅因为此类标注成本高昂,还因为人类觉得有用的东西,可能与模型觉得有用的东西并不相同。

::: en
• The LM should not lose any of its generality and should be able to decide for itself when and how to use which tool. In contrast to existing approaches, this enables a much more comprehensive use of tools that is not tied to specific tasks.
:::

• LM 不应丧失任何通用性,而应能够自行决定何时、以何种方式使用哪个工具。与现有做法不同,这使得工具的使用不再局限于特定任务,而可以全面得多。

::: en
Our approach for achieving these goals is based on the recent idea of using large LMs with in-context learning (Brown et al., 2020) to generate entire datasets from scratch (Schick and Schütze, 2021b; Honovich et al., 2022; Wang et al., 2022): Given just a handful of human-written examples of how an API can be used, we let a LM annotate a huge language modeling dataset with potential API calls. We then use a self-supervised loss to determine which of these API calls actually help the model in predicting future tokens. Finally, we finetune the LM itself on the API calls that it considers useful. As illustrated in Figure 1, through this simple approach, LMs can learn to control a variety of tools, and to choose for themselves which tool to use when and how. As our approach is agnostic of the dataset being used, we can apply it to the exact same dataset that was used to pretrain a model in the first place. This ensures that the model does not lose any of its generality and language modeling abilities. We conduct experiments on a variety of different downstream tasks, demonstrating that after learning to use tools, Toolformer, which is based on a pretrained GPT-J model (Wang and Komatsuzaki, 2021) with 6.7B parameters, achieves much stronger zero-shot results, clearly outperforming a much larger GPT-3 model (Brown et al., 2020) and several other baselines on various tasks.
:::

为实现这些目标,我们的做法立足于近期的一个思路:利用大 LM 的上下文学习(in-context learning)能力(Brown et al., 2020)从零生成完整数据集(Schick and Schütze, 2021b; Honovich et al., 2022; Wang et al., 2022):只需给出少量人工编写的 API 用法示例,我们就让一个 LM 给庞大的语言建模数据集标注出潜在的 API 调用;随后用一个自监督损失来确定哪些调用真正有助于模型预测未来词元;最后,再让 LM 在它自己认为有用的那些 API 调用上微调。如图 1 所示,通过这一简单方法,LM 能够学会控制多种工具,并自行选择何时、如何使用哪个工具。由于我们的方法与所用数据集无关,可以把它直接应用到当初预训练模型所用的同一个数据集上,从而确保模型不丧失任何通用性与语言建模能力。我们在多种不同的下游任务上开展实验,结果表明:学会使用工具之后,基于 6.7B 参数预训练 GPT-J 模型(Wang and Komatsuzaki, 2021)的 Toolformer 取得了强得多的零样本结果,明显优于大得多的 GPT-3 模型(Brown et al., 2020)以及其他多个基线。

::: en
Figure 2: Key steps in our approach, illustrated for a question answering tool: Given an input text $x$, we first sample a position $i$ and corresponding API call candidates $c_i^1, c_i^2, \ldots, c_i^k$. We then execute these API calls and filter out all calls which do not reduce the loss $L_i$ over the next tokens. All remaining API calls are interleaved with the original text, resulting in a new text $x^*$.
:::

**图 2**:以问答工具为例展示本方法的关键步骤:给定输入文本 $x$,我们首先采样一个位置 $i$ 及相应的 API 调用候选 $c_i^1, c_i^2, \ldots, c_i^k$;随后执行这些调用,并滤除所有未能降低后续词元上损失 $L_i$ 的调用;余下的 API 调用与原始文本交错排列,得到新文本 $x^*$。

### 2 方法(Approach)

::: en
Our aim is to equip a language model $M$ with the ability to use different tools by means of API calls. We require that inputs and outputs for each API can be represented as text sequences. This allows seamless insertion of API calls into any given text, using special tokens to mark the start and end of each such call.
:::

我们的目标是让语言模型 $M$ 通过 API 调用获得使用不同工具的能力。我们要求每个 API 的输入和输出都能表示为文本序列,这使得 API 调用可以被无缝插入任何给定文本,并用特殊词元标记每次调用的开始与结束。

::: en
We represent each API call as a tuple $c = (a_c, i_c)$ where $a_c$ is the name of the API and $i_c$ is the corresponding input. Given an API call $c$ with a corresponding result $r$, we denote the linearized sequences of the API call not including and including its result, respectively, as: $e(c) = \texttt{<API>}\ a_c(i_c)\ \texttt{</API>}, \qquad e(c, r) = \texttt{<API>}\ a_c(i_c) \rightarrow r\ \texttt{</API>}$, where “<API>”, “</API>” and “→” are special tokens.1 Some examples of linearized API calls inserted into text sequences are shown in Figure 1.
:::

我们把每个 API 调用表示为一个元组 $c = (a_c, i_c)$,其中 $a_c$ 是 API 的名称,$i_c$ 是相应的输入。给定一个带相应结果 $r$ 的 API 调用 $c$,我们把它不包含与包含结果的线性化序列分别记为:$$e(c) = \texttt{<API>}\ a_c(i_c)\ \texttt{</API>}, \qquad e(c, r) = \texttt{<API>}\ a_c(i_c) \rightarrow r\ \texttt{</API>}$$ 其中 `<API>`、`</API>` 和 `→` 是特殊词元。¹ 图 1 展示了若干插入文本序列的线性化 API 调用示例。

::: en
Given a dataset $C = \{x_1, \ldots, x_{|C|}\}$ of plain texts, we first convert this dataset into a dataset $C^*$ augmented with API calls. This is done in three steps, illustrated in Figure 2: First, we exploit the in-context learning ability of $M$ to sample a large number of potential API calls. We then execute these API calls and finally check whether the obtained responses are helpful for predicting future tokens; this is used as a filtering criterion. After filtering, we merge API calls for different tools, resulting in the augmented dataset $C^*$, and finetune $M$ itself on this dataset. Each of these steps is described in more detail below.
:::

给定一个纯文本数据集 $C = \{x_1, \ldots, x_{|C|}\}$,我们首先把它转换为增广了 API 调用的数据集 $C^*$。这一过程分三步完成(如图 2 所示):首先,利用 $M$ 的上下文学习能力采样大量潜在 API 调用;接着执行这些调用;最后检查所得响应是否有助于预测未来词元,并以此作为过滤标准。过滤之后,我们把不同工具的 API 调用合并起来,得到增广数据集 $C^*$,并在其上微调 $M$ 本身。下文将更详细地描述其中每一步。

::: en
1In practice, we use the token sequences “ [”, “]” and “->” to represent “<API>”, “</API>” and “→”, respectively. This enables our approach to work without modifying the existing LM’s vocabulary. For reasons of readability, we still refer to them as “<API>”, “</API>” and “→” throughout this section.
:::

**脚注** 1. 实践中,我们用词元序列 `[`、`]` 和 `->` 来分别表示 `<API>`、`</API>` 和 `→`。这使得我们的方法无需修改现有 LM 的词表即可工作。出于可读性考虑,本节中我们仍将其称作 `<API>`、`</API>` 和 `→`。

::: en
Your task is to add calls to a Question Answering API to a piece of text. The questions should help you get information required to complete the text. You can call the API by writing "[QA(question)]" where "question" is the question you want to ask. Here are some examples of API calls: Input: Joe Biden was born in Scranton, Pennsylvania.
:::

你的任务是在一段文本中加入对问答 API 的调用。所提的问题应有助于你获取补全这段文本所需的信息。你可以写 "[QA(question)]" 来调用 API,其中 "question" 是你想问的问题。以下是 API 调用的一些示例:输入:Joe Biden was born in Scranton, Pennsylvania.

::: en
Figure 3: An exemplary prompt $P(x)$ used to generate API calls for the question answering tool.
:::

**图 3**:用于为问答工具生成 API 调用的一个示例提示词 $P(x)$。

::: en
Sampling API Calls. For each API, we write a prompt $P(x)$ that encourages the LM to annotate an example $x = x_1, \ldots, x_n$ with API calls. An example of such a prompt for a question answering tool is shown in Figure 3; all prompts used are shown in Appendix A.2. Let $p_M(z_{n+1} \mid z_1, \ldots, z_n)$ be the probability that $M$ assigns to token $z_{n+1}$ as a continuation for the sequence $z_1, \ldots, z_n$. We first sample up to $k$ candidate positions for doing API calls by computing, for each $i \in \{1, \ldots, n\}$, the probability $p_i = p_M(\texttt{<API>} \mid P(x),\ x_{1:i-1})$ that $M$ assigns to starting an API call at position $i$. Given a sampling threshold $\tau_s$, we keep all positions $I = \{i \mid p_i > \tau_s\}$; if there are more than $k$ such positions, we only keep the top $k$.
:::

**采样 API 调用** 对每个 API,我们编写一个提示词 $P(x)$,鼓励 LM 为样例 $x = x_1, \ldots, x_n$ 标注 API 调用。图 3 给出了问答工具的一个此类提示词示例;所用全部提示词见附录 A.2。设 $p_M(z_{n+1} \mid z_1, \ldots, z_n)$ 为 $M$ 分配给词元 $z_{n+1}$ 作为序列 $z_1, \ldots, z_n$ 之延续的概率。我们首先对每个 $i \in \{1, \ldots, n\}$ 计算 $M$ 分配给“在位置 $i$ 开始一次 API 调用”的概率 $p_i = p_M(\texttt{<API>} \mid P(x),\ x_{1:i-1})$,据此最多采样 $k$ 个候选调用位置。给定采样阈值 $\tau_s$,我们保留全部位置 $I = \{i \mid p_i > \tau_s\}$;若此类位置多于 $k$ 个,则只保留概率最高的前 $k$ 个。

::: en
For each position $i \in I$, we then obtain up to $m$ API calls $c_1^i, \ldots, c_m^i$ by sampling from $M$ given the sequence $[P(x),\ x_1, \ldots, x_{i-1},\ \texttt{<API>}]$ as a prefix and </API> as an end-of-sequence token.2
:::

对每个位置 $i \in I$,我们以序列 $[P(x),\ x_1, \ldots, x_{i-1},\ \texttt{<API>}]$ 为前缀、以 `</API>` 为序列结束符,从 $M$ 采样,得到最多 $m$ 个 API 调用 $c_i^1, \ldots, c_i^m$。²

::: en
2We discard all examples where $M$ does not generate the </API> token.
:::

**脚注** 2. 我们丢弃 $M$ 未生成 `</API>` 词元的所有样例。

::: en
Executing API Calls. As a next step, we execute all API calls generated by $M$ to obtain the corresponding results. How this is done depends entirely on the API itself – for example, it can involve calling another neural network, executing a Python script or using a retrieval system to perform search over a large corpus. The response for each API call $c_i$ needs to be a single text sequence $r_i$.
:::

**执行 API 调用** 下一步,我们执行 $M$ 生成的所有 API 调用,以取得相应的结果。具体如何执行完全取决于 API 本身——例如,可以是调用另一个神经网络、执行一段 Python 脚本,或使用检索系统在大语料上搜索。每个 API 调用 $c_i$ 的响应需要是单个文本序列 $r_i$。

::: en
Filtering API Calls. Let $i$ be the position of the API call $c_i$ in the sequence $x = x_1, \ldots, x_n$, and let $r_i$ be the response from the API. Further, given a sequence $(w_i \mid i \in \mathbb{N})$ of weights, let $L_i(z) = -\sum_{j=i}^{n} w_{j-i} \cdot \log p_M(x_j \mid z,\ x_{1:j-1})$ be the weighted cross entropy loss for $M$ over the tokens $x_i, \ldots, x_n$ if the model is prefixed with z. We compare two different instantiations of this loss: $L^+_i = L_i(e(c_i, r_i)), \qquad L^-_i = \min\bigl(L_i(\varepsilon),\ L_i(e(c_i, \varepsilon))\bigr)$, where $\varepsilon$ denotes an empty sequence. The former is the weighted loss over all tokens $x_i, \ldots, x_n$ if the API call and its result are given to $M$ as a prefix;3 the latter is the minimum of the losses obtained from (i) doing no API call at all and (ii) doing an API call, but not providing the response. Intuitively, an API call is helpful to $M$ if providing it with both the input and the output of this call makes it easier for the model to predict future tokens, compared to not receiving the API call at all, or receiving only its input. Given a filtering threshold $\tau_f$, we thus only keep API calls for which $L^-_i - L^+_i \geq \tau_f$ holds, i.e., adding the API call and its result reduces the loss by at least $\tau_f$, compared to not doing any API call or obtaining no result from it.
:::

**过滤 API 调用** 设 $i$ 为 API 调用 $c_i$ 在序列 $x = x_1, \ldots, x_n$ 中的位置,$r_i$ 为 API 返回的响应。再给定一列权重 $(w_i \mid i \in \mathbb{N})$,令 $$L_i(z) = -\sum_{j=i}^{n} w_{j-i} \cdot \log p_M(x_j \mid z,\ x_{1:j-1})$$ 为模型以 $z$ 为前缀时,$M$ 在词元 $x_i, \ldots, x_n$ 上的加权交叉熵损失。我们比较该损失的两种不同取值:$$L_i^+ = L_i(e(c_i, r_i)), \qquad L_i^- = \min\bigl(L_i(\varepsilon),\ L_i(e(c_i, \varepsilon))\bigr)$$ 其中 $\varepsilon$ 表示空序列。前者是“把 API 调用及其结果作为前缀提供给 $M$”时在全部词元 $x_i, \ldots, x_n$ 上的加权损失;³后者则是两种情形所得损失的较小者:(i)完全不做 API 调用;(ii)做了调用但不提供响应。直观地说,如果同时向 $M$ 提供某次调用的输入和输出之后,与完全收不到该调用或只收到其输入相比,模型预测未来词元变得更容易,那么这次调用对 $M$ 就是有帮助的。于是,给定过滤阈值 $\tau_f$,我们只保留满足 $$L_i^- - L_i^+ \geq \tau_f$$ 的 API 调用;也就是说,与不做任何调用、或从中得不到结果相比,加入该调用及其结果能把损失至少降低 $\tau_f$。

::: en
Model Finetuning. After sampling and filtering calls for all APIs, we finally merge the remaining API calls and interleave them with the original inputs. That is, for an input text $x = x_1, \ldots, x_n$ with a corresponding API call and result $(c_i, r_i)$ at position $i$, we construct the new sequence $x^* = x_{1:i-1},\ e(c_i, r_i),\ x_{i:n}$; we proceed analogously for texts with multiple API calls. Doing this for all $x \in C$ results in the new dataset $C^*$ augmented with API calls. We use this new dataset to finetune $M$, using a standard language modeling objective. Crucially, apart from inserted API calls the augmented dataset $C^*$ contains the exact same texts as $C$, the original dataset. As a consequence, finetuning $M$ on $C^*$ exposes it to the same content as finetuning on C. Moreover, as API calls are inserted in exactly those positions and with exactly those inputs that help $M$ predict future tokens, finetuning on $C^*$ enables the language model to decide when and how to use which tool, based purely on its own feedback.
:::

**模型微调** 在对所有 API 采样并过滤调用之后,我们最终把保留下来的 API 调用合并起来,并与原始输入交错排列。也就是说,对在位置 $i$ 处带有相应 API 调用与结果 $(c_i, r_i)$ 的输入文本 $x = x_1, \ldots, x_n$,我们构造新序列 $$x^* = x_{1:i-1},\ e(c_i, r_i),\ x_{i:n}$$ 对含多个 API 调用的文本亦照此办理。对 $C$ 中的所有 $x$ 都如此处理,便得到增广了 API 调用的新数据集 $C^*$。我们以标准语言建模目标在这个新数据集上微调 $M$。至关重要的是,除插入的 API 调用外,增广数据集 $C^*$ 与原始数据集 $C$ 的文本完全相同;因此,在 $C^*$ 上微调 $M$,模型接触到的内容与在 $C$ 上微调完全一致。此外,由于 API 调用恰好插入在那些能帮助 $M$ 预测未来词元的位置、且输入恰好是那些有用的输入,在 $C^*$ 上微调能让语言模型完全凭借自身反馈,学会决定何时、以何种方式使用哪个工具。

::: en
3We provide $e(c_i, r_i)$ as a prefix instead of inserting it at position $i$ because $M$ is not yet finetuned on any examples containing API calls, so inserting it in the middle of $x$ would interrupt the flow and not align with patterns in the pretraining corpus, thus hurting perplexity.
:::

**脚注** 3. 我们把 $e(c_i, r_i)$ 作为前缀提供、而不是插在位置 $i$ 处,因为 $M$ 尚未在任何包含 API 调用的样例上微调过,若插在 $x$ 中间会打断文流、且与预训练语料中的模式不符,从而损害困惑度。

::: en
Inference. When generating text with $M$ after finetuning with our approach, we perform regular decoding until $M$ produces the “→” token, indicating that it next expects the response for an API call. At this point, we interrupt the decoding process, call the appropriate API to get a response, and continue the decoding process after inserting both the response and the </API> token.
:::

**推理** 用我们的方法微调 $M$ 之后,在用它生成文本时,我们照常解码,直到 $M$ 产出 `→` 词元——这表示它接下来期待一次 API 调用的响应。此时我们中断解码过程,调用相应的 API 获得响应,在插入响应和 `</API>` 词元之后继续解码。

### 3 工具(Tools)

::: en
We explore a variety of tools to address different shortcomings of regular LMs. The only constraints we impose on these tools is that (i) both their inputs and outputs can be represented as text sequences, and (ii) we can obtain a few demonstrations of their intended use. Concretely, we explore the following five tools: a question answering system, a Wikipedia search engine, a calculator, a calendar, and a machine translation system. Some examples of potential calls and return strings for the APIs associated with each of these tools are shown in Table 1. We briefly discuss all tools below; further details can be found in Appendix A.
:::

我们探索了多种工具,以弥补普通 LM 的不同短板。对这些工具,我们施加的约束只有两条:(i)输入和输出都能表示为文本序列;(ii)能获得少量关于其预期用法的演示。具体而言,我们探索了以下五种工具:问答系统、Wikipedia 搜索引擎、计算器、日历和机器翻译系统。与各工具相关 API 的部分潜在调用与返回字符串示例见表 1。下文简要讨论所有工具;更多细节见附录 A。

::: en
Question Answering. Our first tool is a question answering system based on another LM that can answer simple factoid questions. Specifically, we use Atlas (Izacard et al., 2022), a retrieval-augmented LM finetuned on Natural Questions (Kwiatkowski et al., 2019).
:::

**问答** 我们的第一个工具是一个问答系统,它基于另一个 LM,能够回答简单的事实性问题(factoid)。具体地,我们使用 Atlas(Izacard et al., 2022)——一个在 Natural Questions(Kwiatkowski et al., 2019)上微调过的检索增强 LM。

::: en
Calculator. As a second tool, we use a calculator that can perform simple numeric calculations; we only support the four basic arithmetic operations. Results are always rounded to two decimal places.
:::

**计算器** 第二个工具是一个能执行简单数值运算的计算器;我们只支持四种基本算术运算,结果一律四舍五入到小数点后两位。

::: en
Wikipedia Search. Our third tool is a search engine that, given a search term, returns short text snippets from Wikipedia. Compared to our question answering tool, this search enables a model to get more comprehensive information on a subject, but requires it to extract the relevant parts by itself. As our search engine, we use a BM25 retriever (Robertson et al., 1995; Baeza-Yates et al., 1999) that indexes the Wikipedia dump from KILT (Petroni et al., 2021).
:::

**Wikipedia 搜索** 第三个工具是一个搜索引擎:给定检索词,返回来自 Wikipedia 的简短文本片段。与问答工具相比,这种搜索让模型能获得关于某一主题更全面的信息,但需要它自行提取相关部分。我们使用 BM25 检索器(Robertson et al., 1995; Baeza-Yates et al., 1999)作为搜索引擎,它对 KILT(Petroni et al., 2021)的 Wikipedia 转储建立索引。

::: en
Machine Translation System. Our fourth tool is a machine translation system based on a LM that can translate a phrase from any language into English. More concretely, we use the 600M parameter NLLB (Costa-jussà et al., 2022) as our multilingual machine translation model that works for 200 languages (including low-resource ones). The source language is automatically detected using the fastText classifier (Joulin et al., 2016), while the target language is always set to English.
:::

**机器翻译系统** 第四个工具是一个机器翻译系统,它基于一个能把任意语言的短语翻译成英语的 LM。更具体地,我们使用 600M 参数的 NLLB(Costa-jussà et al., 2022)作为多语言机器翻译模型,它支持 200 种语言(包括低资源语言)。源语言由 fastText 分类器(Joulin et al., 2016)自动检测,目标语言则始终设为英语。

::: en
Calendar. Our final tool is a calendar API that, when queried, returns the current date without taking any input. This provides temporal context for predictions that require some awareness of time.
:::

**日历** 最后一个工具是一个日历 API:查询时不接受任何输入,返回当前日期。这为需要一定时间感知的预测提供时间上下文。

### 4 实验(Experiments)

::: en
We investigate whether our approach enables a model to use tools without any further supervision and to decide for itself when and how to call which of the available tools. To test this, we select a variety of downstream tasks where we assume at least one of the considered tools to be useful, and evaluate performance in zero-shot settings (Section 4.2). Beyond that, we also ensure that our approach does not hurt the model’s core language modeling abilities; we verify this by looking at perplexity on two language modeling datasets (Section 4.3). Finally, we investigate how the ability to learn using tools is affected by model size (Section 4.4).
:::

我们研究我们的方法能否让模型在没有任何进一步监督的情况下使用工具,并自行决定何时、如何调用可用工具中的哪一个。为此,我们选取了多种下游任务——假定其中至少有一种所考察的工具能派上用场——并在零样本设置下评估性能(第 4.2 节)。除此之外,我们还确保本方法不会损害模型的核心语言建模能力;这通过在两个语言建模数据集上考察困惑度来验证(第 4.3 节)。最后,我们研究学习使用工具的能力如何受模型规模影响(第 4.4 节)。

### 4.1 实验设置(Experimental Setup)

::: en
Dataset Generation. Throughout all of our experiments, we use a subset of CCNet (Wenzek et al., 2020) as our language modeling dataset $C$ and GPT-J (Wang and Komatsuzaki, 2021) as our language model $M$. To reduce the computational cost of annotating $C$ with API calls, we define heuristics for some APIs to get a subset of $C$ for which API calls are more likely to be helpful than for an average text. For example, we only consider texts for the calculator tool if they contain at least three numbers. Details of the heuristics used are given in Appendix A. For obtaining $C^*$ from $C$, we perform all steps described in Section 2 and additionally filter out all examples for which all API calls were eliminated in the filtering step.4 For the weighting function, we use $w_t = \tilde{w}_t \big/ \sum_{s \in \mathbb{N}} \tilde{w}_s$ with $\tilde{w}_t = \max(0,\ 1 - 0.2 \cdot t)$ to make sure that API calls happen close to where the information provided by the API is actually helpful for the model. The thresholds $\tau_s$ and $\tau_f$ are chosen individually for each tool to ensure a sufficiently larger number of examples; see Appendix A for details. Table 2 shows relevant statistics of our final dataset augmented with API calls.
:::

**数据集生成** 在全部实验中,我们使用 CCNet(Wenzek et al., 2020)的一个子集作为语言建模数据集 $C$,并使用 GPT-J(Wang and Komatsuzaki, 2021)作为语言模型 $M$。为降低给 $C$ 标注 API 调用的计算成本,我们为部分 API 定义启发式规则,以筛出 API 调用比对普通文本更可能有帮助的 $C$ 子集。例如,对计算器工具,我们只考虑至少含三个数字的文本。所用启发式的细节见附录 A。从 $C$ 得到 $C^*$ 的过程中,我们执行第 2 节描述的全部步骤,并额外滤除所有 API 调用在过滤步骤中全部被淘汰的样例。⁴对于加权函数,我们取 $w_t = \tilde{w}_t \big/ \sum_{s \in \mathbb{N}} \tilde{w}_s$,其中 $\tilde{w}_t = \max(0,\ 1 - 0.2 \cdot t)$,以确保 API 调用发生在 API 所提供信息对模型真正有帮助的位置附近。阈值 $\tau_s$ 与 $\tau_f$ 按工具逐一选取,以保证样例数量足够多;细节见附录 A。表 2 给出了最终增广数据集的相关统计。

::: en
Table 2: Number of examples with API calls in $C^*$ for different values of our filtering threshold $\tau_f$.
:::

**表 2**:过滤阈值 $\tau_f$ 取不同值时,$C^*$ 中含 API 调用的样例数量。

::: en
Model Finetuning. We finetune $M$ on $C^*$ using a batch size of 128 and a learning rate of $1 \cdot 10^{-5}$ with linear warmup for the first 10% of training. Details of our finetuning procedure are given in Appendix B.
:::

**模型微调** 我们在 $C^*$ 上微调 $M$,批量大小为 **128**,学习率为 $1 \cdot 10^{-5}$,并在训练的前 **10%** 采用线性预热。微调流程的细节见附录 B。

::: en
Baseline Models. Throughout the remainder of this section, we mainly compare the following models:
:::

**基线模型** 在本节余下部分,我们主要比较以下模型:

::: en
4While this filtering alters the distribution of training examples, we assume that the remaining examples are close enough to the original distribution so that $M$’s language modeling abilities remain unaffected. This assumption is empirically validated in Section 4.3.
:::

**脚注** 4. 虽然这种过滤改变了训练样例的分布,但我们假设剩余样例与原始分布足够接近,因此 $M$ 的语言建模能力不会受影响。这一假设在第 4.3 节中得到实证验证。

::: en
Table 1: Examples of inputs and outputs for all APIs used.
:::

**表 1**:所用全部 API 的输入与输出示例。

::: en
• GPT-J: A regular GPT-J model without any finetuning.
:::

• **GPT-J**:未经任何微调的常规 GPT-J 模型。

::: en
• GPT-J + CC: GPT-J finetuned on $C$, our subset of CCNet without any API calls.
:::

• **GPT-J + CC**:在 $C$(我们的 CCNet 子集、不含任何 API 调用)上微调的 GPT-J。

::: en
• Toolformer: GPT-J finetuned on $C^*$, our subset of CCNet augmented with API calls.
:::

• **Toolformer**:在 $C^*$(我们的 CCNet 子集、增广了 API 调用)上微调的 GPT-J。

::: en
• Toolformer (disabled): The same model as Toolformer, but API calls are disabled during decoding.5 For most tasks, we additionally compare to OPT (66B) (Zhang et al., 2022) and GPT-36 (175B) (Brown et al., 2020), two models that are about 10 and 25 times larger than our other baseline models, respectively.
:::

• **Toolformer(禁用)**:与 Toolformer 相同的模型,但解码时禁用 API 调用。⁵对大多数任务,我们还额外与 OPT(66B)(Zhang et al., 2022)和 GPT-3⁶(175B)(Brown et al., 2020)比较——这两个模型分别约为我们其他基线模型的 **10 倍**和 **25 倍**大。

### 4.2 下游任务(Downstream Tasks)

::: en
We evaluate all models on a variety of downstream tasks. In all cases, we consider a prompted zeroshot setup – i.e., models are instructed to solve each task in natural language, but we do not provide any in-context examples. This is in contrast to prior work on tool use (e.g., Gao et al., 2022; Parisi et al., 2022), where models are provided with dataset-specific examples of how a tool can be used to solve a concrete task. We choose the more challenging zero-shot setup as we are interested in seeing whether Toolformer works in precisely those cases where a user does not specify in advance which tools should be used in which way for solving a specific problem.
:::

我们在多种下游任务上评估所有模型。所有情形都采用提示式零样本(prompted zero-shot)设置——即模型以自然语言被指示完成每个任务,但我们不提供任何上下文示例。这与此前关于工具使用的工作(如 Gao et al., 2022; Parisi et al., 2022)不同,后者会向模型提供针对具体数据集的示例,展示如何用某个工具解决具体任务。我们选择更具挑战性的零样本设置,是因为我们关心的是:在用户并不预先指定用哪个工具、以何种方式解决某个具体问题的场合,Toolformer 是否同样有效。

::: en
We use standard greedy decoding, but with one modification for Toolformer: We let the model start an API call not just when <API> is the most likely token, but whenever it is one of the $k$ most likely tokens. For $k = 1$, this corresponds to regular greedy decoding; we instead use $k = 10$ to increase the disposition of our model to make use of the APIs that it has access to. At the same time, we only at most one API call per input to make sure the model does not get stuck in a loop where it constantly calls APIs without producing any actual output. The effect of these modifications is explored in Section 5.
:::

我们使用标准的贪婪解码(greedy decoding),但对 Toolformer 做了一处修改:只要 `<API>` 位于 $k$ 个最可能词元之列,就允许模型开启一次 API 调用,而不只限于它是概率最高的词元时。$k = 1$ 即对应常规贪婪解码;我们改用 $k = 10$,以提高模型动用其可及 API 的倾向。同时,每个输入我们只允许至多一次 API 调用,以确保模型不会陷入不断调用 API 却不产生任何实际输出的循环。这些修改的影响在第 5 节探讨。

::: en
5This is achieved by manually setting the probability of the <API> token to 0. 6We use the original davinci variant that is not finetuned on any instructions.
:::

**脚注** 5. 这是通过手动把 `<API>` 词元的概率设为 0 来实现的。 6. 我们使用未在任何指令上微调过的原始 davinci 变体。

### 4.2.1 LAMA 基准(LAMA)

::: en
We evaluate our models on the SQuAD, Google-RE and T-REx subsets of the LAMA benchmark (Petroni et al., 2019). For each of these subsets, the task is to complete a short statement with a missing fact (e.g., a date or a place). As LAMA was originally designed to evaluate masked language models (e.g., Devlin et al., 2019), we filter out examples where the mask token is not the final token, so that the remaining examples can be processed in a left-to-right fashion. To account for different tokenizations and added complexity from not informing the model that a single word is required, we use a slightly more lenient evaluation criterion than exact match and simply check whether the correct word is within the first five words predicted by the model. As LAMA is based on statements obtained directly from Wikipedia, we prevent Toolformer from using the Wikipedia Search API to avoid giving it an unfair advantage.
:::

我们在 LAMA 基准(Petroni et al., 2019)的 SQuAD、Google-RE 和 T-REx 子集上评估各模型。对这些子集,任务是补全一句缺失事实(如日期或地点)的简短陈述。由于 LAMA 最初是为评估掩码语言模型而设计(如 Devlin et al., 2019),我们滤掉掩码词元不是末位词元的样例,使剩余样例可以按从左到右方式处理。考虑到分词差异以及“不告知模型只需一个词”带来的额外难度,我们采用比精确匹配稍宽松的评测标准:只检查正确的词是否出现在模型预测的前五个词之中。由于 LAMA 的陈述直接取自 Wikipedia,我们禁止 Toolformer 使用 Wikipedia 搜索 API,以避免给予它不公平的优势。

::: en
Results for all models can be seen in Table 3. All GPT-J models without tool use achieve similar performance. Crucially, Toolformer clearly outperforms these baseline models, improving upon the best baseline by 11.7, 5.2 and 18.6 points, respectively. It also clearly outperforms OPT (66B) and GPT-3 (175B), despite both models being much larger. This is achieved because the model independently decides to ask the question answering tool for the required information in almost all cases (98.1%); for only very few examples, it uses a different tool (0.7%) or no tool at all (1.2%).
:::

各模型的结果见表 3。所有不使用工具的 GPT-J 模型表现相近。关键的是,Toolformer 明显优于这些基线,在三个子集上分别把最佳基线提高了 **11.7**、**5.2** 和 **18.6** 分;它也明显优于 OPT(66B)和 GPT-3(175B),尽管两者都大得多。这得益于模型在几乎所有情形(**98.1%**)下都会自主决定向问答工具询问所需信息;只有极少数样例使用其他工具(0.7%)或干脆不用工具(1.2%)。

### 4.2.2 数学数据集(Math Datasets)

::: en
We test mathematical reasoning abilities on ASDiv (Miao et al., 2020), SVAMP (Patel et al., 2021) and the MAWPS benchmark (Koncel-Kedziorski et al., 2016). We again account for the fact that we test all models in a zero-shot setup by using a more lenient evaluation criterion: As the required output is always a number, we simply check for the first number predicted by the model.7 Table 3: Results on subsets of LAMA. Toolformer uses the question answering tool for most examples, clearly outperforming all baselines of the same size and achieving results competitive with GPT-3 (175B).
:::

我们在 ASDiv(Miao et al., 2020)、SVAMP(Patel et al., 2021)和 MAWPS 基准(Koncel-Kedziorski et al., 2016)上测试数学推理能力。鉴于所有模型仍在零样本设置下测试,我们再次采用更宽松的评测标准:由于所需输出总是一个数字,我们只检查模型预测的第一个数字。⁷ **表 3**:LAMA 各子集上的结果。Toolformer 对大多数样例使用问答工具,明显优于同规模的所有基线,并取得与 GPT-3(175B)相当的结果。

::: en
Table 4: Results for various benchmarks requiring mathematical reasoning. Toolformer makes use of the calculator tool for most examples, clearly outperforming even OPT (66B) and GPT-3 (175B).
:::

**表 4**:多个需要数学推理的基准上的结果。Toolformer 对大多数样例使用计算器工具,甚至明显优于 OPT(66B)和 GPT-3(175B)。

::: en
Table 4 shows results for all benchmarks. While GPT-J and GPT-J + CC perform about the same, Toolformer achieves stronger results even when API calls are disabled. We surmise that this is because the model is finetuned on many examples of API calls and their results, improving its own mathematical capabilities. Nonetheless, allowing the model to make API calls more than doubles performance for all tasks, and also clearly outperforms the much larger OPT and GPT-3 models. This is because across all benchmarks, for 97.9% of all examples the model decides to ask the calculator tool for help.
:::

各基准的结果见表 4。GPT-J 与 GPT-J + CC 表现大致相当,而 Toolformer 即使在禁用 API 调用时也取得了更强的结果。我们推测这是因为模型在大量 API 调用及其结果的样例上微调过,从而改善了它自身的数学能力。尽管如此,允许模型发起 API 调用仍让所有任务的性能翻倍以上,并明显优于大得多的 OPT 与 GPT-3 模型。这是因为在所有基准上,模型对 **97.9%** 的样例都决定请计算器工具帮忙。

### 4.2.3 问答(Question Answering)

::: en
We look at Web Questions (Berant et al., 2013), Natural Questions (Kwiatkowski et al., 2019) and TriviaQA (Joshi et al., 2017), the three question answering datasets considered by Brown et al. (2020). For evaluation, we check whether the first 20 words predicted by a model contain the correct answer instead of requiring an exact match. For Toolformer, we disable the question answering tool as this would make solving the tasks trivial, especially given that the underlying QA system was finetuned on Natural Questions.
:::

我们考察 Web Questions(Berant et al., 2013)、Natural Questions(Kwiatkowski et al., 2019)和 TriviaQA(Joshi et al., 2017)——即 Brown et al.(2020)所考虑的三个问答数据集。评测时,我们检查模型预测的前 20 个词是否包含正确答案,而不要求精确匹配。对 Toolformer,我们禁用了问答工具,因为否则完成这些任务就太轻而易举了——何况其底层 QA 系统本来就在 Natural Questions 上微调过。

::: en
7An exception to this is if the model’s prediction contains an equation (e.g., “The correct answer is $5+3=8$”), in which case we consider the first number after the “$=$” sign to be its prediction.
:::

**脚注** 7. 一种例外情形是:若模型的预测中包含一个等式(例如“The correct answer is $5+3=8$”),则我们取“$=$”号之后的第一个数字作为其预测。

::: en
Table 5: Results for various question answering dataset. Using the Wikipedia search tool for most examples, Toolformer clearly outperforms baselines of the same size, but falls short of GPT-3 (175B).
:::

**表 5**:各问答数据集上的结果。Toolformer 对大多数样例使用 Wikipedia 搜索工具,明显优于同规模基线,但仍不及 GPT-3(175B)。

::: en
Results are shown in Table 5. Once again, Toolformer clearly outperforms all other models based on GPT-J, this time mostly relying on the Wikipedia search API (99.3%) to find relevant information. However, Toolformer still lags behind the much larger GPT-3 (175B) model. This is likely due to both the simplicity of our search engine (in many cases, it returns results that are clearly not a good match for a given query) and the inability of Toolformer to interact with it, e.g., by reformulating its query if results are not helpful or by browsing through multiple of the top results. We believe that adding this functionality is an exciting direction for future work.
:::

结果见表 5。Toolformer 再次明显优于所有基于 GPT-J 的模型,这次主要依赖 Wikipedia 搜索 API(**99.3%**)来查找相关信息。然而,Toolformer 仍落后于大得多的 GPT-3(175B)。这很可能既归因于我们搜索引擎的简陋(许多情况下它返回的结果显然与查询并不匹配),也归因于 Toolformer 无法与之交互,例如在结果无用时改写查询,或翻看多条靠前的结果。我们认为,增加这类功能是未来工作的一个令人兴奋的方向。

### 4.2.4 多语言问答(Multilingual Question Answering)

::: en
We evaluate Toolformer and all baseline models on MLQA (Lewis et al., 2019), a multilingual question-answering benchmark. A context paragraph for each question is provided in English, while the question can be in Arabic, German, Spanish, Hindi, Vietnamese, or Simplified Chinese. In order to solve the task, the model needs to be able to understand both the paragraph and the question, so it may benefit from translating the question into English. Our evaluation metric is the percentage of times the model’s generation, capped at 10 words, contains the correct answer.
:::

我们在 MLQA(Lewis et al., 2019)——一个多语言问答基准——上评估 Toolformer 与所有基线模型。每个问题的上下文段落以英语给出,而问题可以用阿拉伯语、德语、西班牙语、印地语、越南语或简体中文提出。要完成该任务,模型需要同时理解段落与问题,因此把问题翻译成英语可能带来帮助。我们的评测指标是:模型生成内容(截断到 10 个词)包含正确答案的次数所占的百分比。

::: en
Results are shown in Table 6. Using API calls consistently improves Toolformer’s performance for all languages, suggesting that it has learned to make use of the machine translation tool. Depending on the language, this tool is used for 63.8% to 94.9% of all examples; the only exception to this is Hindi, for which the machine translation tool is used in only 7.3% of cases. However, Toolformer does not consistently outperform vanilla GPT-J. This is mainly because for some languages, finetuning on CCNet deteriorates performance; this might be due to a distribution shift compared to GPT-J’s original pretraining data.
:::

结果见表 6。使用 API 调用一致地改善了 Toolformer 在所有语言上的表现,表明它已学会利用机器翻译工具。依语言不同,该工具在 **63.8%** 到 **94.9%** 的样例上被使用;唯一例外是印地语,机器翻译工具仅在 **7.3%** 的情形下被用到。然而,Toolformer 并未一致地优于原版 GPT-J。这主要是因为在某些语言上,在 CCNet 上微调反而使性能下降;原因或许是相对 GPT-J 原始预训练数据的分布偏移。

::: en
Table 6: Results on MLQA for Spanish (Es), German (De), Hindi (Hi), Vietnamese (Vi), Chinese (Zh) and Arabic (Ar). While using the machine translation tool to translate questions is helpful across all languages, further pretraining on CCNet deteriorates performance; consequently, Toolformer does not consistently outperform GPT-J. The final two rows correspond to models that are given contexts and questions in English.
:::

**表 6**:MLQA 上针对西班牙语(Es)、德语(De)、印地语(Hi)、越南语(Vi)、中文(Zh)和阿拉伯语(Ar)的结果。虽然用机器翻译工具翻译问题在所有语言上都有帮助,但在 CCNet 上的继续预训练会使性能恶化;因此 Toolformer 并未一致地优于 GPT-J。最后两行对应的是上下文与问题都以英语给出的模型。

::: en
OPT and GPT-3 perform surprisingly weak across all languages, mostly because they fail to provide an answer in English despite being instructed to do so. A potential reason for GPT-J not suffering from this problem is that it was trained on more multilingual data than both OPT and GPT-3, including the EuroParl corpus (Koehn, 2005; Gao et al., 2020). As an upper bound, we also evaluate GPT-J and GPT-3 on a variant of MLQA where both the context and the question are provided in English. In this setup, GPT-3 performs better than all other models, supporting our hypothesis that its subpar performance on MLQA is due to the multilingual aspect of the task.
:::

OPT 和 GPT-3 在所有语言上表现得出奇地弱,主要原因是尽管被明确指示,它们仍无法用英语给出答案。GPT-J 没有这一问题,一个潜在原因是它的训练数据比 OPT 和 GPT-3 都包含更多多语言内容,包括 EuroParl 语料(Koehn, 2005; Gao et al., 2020)。作为上限,我们还在 MLQA 的一个变体上评估了 GPT-J 和 GPT-3,其中上下文与问题都以英语给出。在这个设置下,GPT-3 表现好于所有其他模型,这支持了我们的假设:它在 MLQA 上的欠佳表现源于任务的多语言属性。

### 4.2.5 时序数据集(Temporal Datasets)

::: en
To investigate the calendar API’s utility, we evaluate all models on TEMPLAMA (Dhingra et al., 2022) and a new dataset that we call DATESET. TEMPLAMA is a dataset built from Wikidata that contains cloze queries about facts that change with time (e.g., “Cristiano Ronaldo plays for ___”) as well as the correct answer for the years between 2010 and 2020. DATESET, described in Appendix D, is also generated through a series of templates, but populated using a combination of random dates/durations (e.g., “What day of the week was it 30 days ago?”). Critically, knowing the current date is required to answer these questions.
:::

为考察日历 API 的效用,我们在 TEMPLAMA(Dhingra et al., 2022)和一个我们称之为 DATESET 的新数据集上评估所有模型。TEMPLAMA 基于 Wikidata 构建,包含关于随时间变化的事实的完形填空式查询(如“Cristiano Ronaldo 效力于___”),以及 2010 至 2020 年间各年份的正确答案。DATESET(见附录 D)同样由一系列模板生成,但用随机日期/时长的组合来填充(如“30 天前是星期几?”)。关键在于,回答这些问题必须知道当前日期。

::: en
Table 7: Results for the temporal datasets. Toolformer outperforms all baselines, but does not make use of the calendar tool for TEMPLAMA.
:::

**表 7**:时序数据集上的结果。Toolformer 优于所有基线,但在 TEMPLAMA 上并未使用日历工具。

::: en
For both tasks, we use the same evaluation as for the original LAMA dataset.
:::

对这两个任务,我们都采用与原始 LAMA 数据集相同的评测方式。

::: en
Results shown in Table 7 illustrate that Toolformer outperforms all baselines for both TEMPLAMA and DATESET. However, closer inspection shows that improvements on TEMPLAMA can not be attributed to the calendar tool, which is only used for 0.2% of all examples, but mostly to the Wikipedia search and question answering tools, which Toolformer calls the most. This makes sense given that named entities in TEMPLAMA are often so specific and rare that even knowing the exact date alone would be of little help. The best course of action for this dataset – first querying the calendar API to get the current date, and then querying the question answering system with this date – is not only prohibited by our restriction of using at most one API call per example, but also hard to learn for Toolformer given that all API calls in its training data are sampled independently. For DATESET, on the other hand, the considerable improvement of Toolformer compared to other models can be fully accredited to the calendar tool, which it makes use of for 54.8% of all examples.
:::

表 7 的结果表明,Toolformer 在 TEMPLAMA 和 DATESET 上都优于所有基线。然而细看之下,TEMPLAMA 上的提升并不能归功于日历工具——它仅在 **0.2%** 的样例上被使用——而主要归功于 Toolformer 调用最多的 Wikipedia 搜索与问答工具。这不难理解:TEMPLAMA 中的命名实体往往过于具体、罕见,即便知道确切日期也无济于事。对该数据集而言,最佳行动方案——先查询日历 API 获得当前日期,再用这个日期查询问答系统——不仅被“每个样例至多一次 API 调用”的限制所禁止,而且鉴于其训练数据中所有 API 调用都是独立采样的,Toolformer 也很难学到。相反,在 DATESET 上,Toolformer 相对其他模型的显著提升可以完全归功于日历工具:它在 **54.8%** 的样例上使用了该工具。

### 4.3 语言建模(Language Modeling)

::: en
In addition to verifying improved performance on various downstream tasks, we also want to ensure that language modeling performance of Toolformer does not degrade through our finetuning with API calls. To this end, we evaluate our models on two language modeling datasets: WikiText (Merity et al., 2017) and a subset of 10,000 randomly selected documents from CCNet (Wenzek et al., 2020) that were not used during training. Perplexities of various models are shown in Table 8. As one would expect, finetuning on CCNet leads to slightly improved performance on a different CCNet subset, but it slightly deteriorates performance on WikiText, presumably because the original pretraining data for GPT-J is more similar to WikiText than our randomly selected subset of CCNet. Most importantly, however, training on $C^*$ (our dataset annotated with API calls) does not lead to an increase in perplexity compared to training on $C$ when API calls are disabled at inference time.8 Table 8: Perplexities of different models on WikiText and our validation subset of CCNet. Adding API calls comes without a cost in terms of perplexity for language modeling without any API calls.
:::

除了验证各下游任务上的性能改善之外,我们还希望确保 Toolformer 的语言建模性能不因我们的 API 调用微调而退化。为此,我们在两个语言建模数据集上评估各模型:WikiText(Merity et al., 2017)和从 CCNet(Wenzek et al., 2020)随机抽取的 10,000 篇文档组成的子集(未在训练中使用)。各模型的困惑度见表 8。正如预期,在 CCNet 上微调使模型在另一个 CCNet 子集上略有改善,但在 WikiText 上略有恶化——原因大概是 GPT-J 的原始预训练数据比我们随机抽取的 CCNet 子集更接近 WikiText。然而最重要的是:在推理时禁用 API 调用的条件下,在 $C^*$(我们标注了 API 调用的数据集)上训练,与在 $C$ 上训练相比,困惑度并没有增加。⁸ **表 8**:各模型在 WikiText 与我们的 CCNet 验证子集上的困惑度。就关闭 API 调用的语言建模而言,加入 API 调用并未带来困惑度上的代价。

### 4.4 缩放定律(Scaling Laws)

::: en
We investigate how the ability to ask external tools for help affects performance as we vary the size of our LM. To this end, we apply our approach not just to GPT-J, but also to four smaller models from the GPT-2 family (Radford et al., 2019), with 124M, 355M, 775M and 1.6B parameters, respectively. We do so using only a subset of three tools: the question answering system, the calculator, and the Wikipedia search engine. Apart from this, we follow the experimental setup described in Section 4.1.
:::

我们研究向外部工具求助的能力如何随 LM 规模变化而影响性能。为此,我们不仅把本方法应用于 GPT-J,还应用于 GPT-2 家族(Radford et al., 2019)的四个更小模型,参数量分别为 **124M**、**355M**、**775M** 和 **1.6B**。此时只使用三种工具的子集:问答系统、计算器和 Wikipedia 搜索引擎。除此之外,我们沿用第 4.1 节描述的实验设置。

::: en
Figure 4 shows that the ability to leverage the provided tools only emerges at around 775M parameters: smaller models achieve similar performance both with and without tools. An exception to this is the Wikipedia search engine used mostly for QA benchmarks; we hypothesize that this is because the API is comparably easy to use. While models become better at solving tasks without API calls as they grow in size, their ability to make good use of the provided API improves at the same time. As a consequence, there remains a large gap between predictions with and without API calls even for our biggest model.
:::

图 4 显示,利用所提供工具的能力大约要到 **775M** 参数才出现:更小的模型无论有无工具,表现都相近。一个例外是主要用于问答基准的 Wikipedia 搜索引擎;我们猜测这是因为该 API 相对易用。随着模型规模增大,它们在没有 API 调用时解决任务的能力在提升,与此同时,它们善用所提供 API 的能力也在提升。因此,即便对最大的模型,有与无 API 调用的预测之间仍存在很大差距。

### 5 分析(Analysis)

::: en
Decoding Strategy. We investigate the effect of our modified decoding strategy introduced in Section 4.2, where instead of always generating the most likely token, we generate the <API> token if it is one of the $k$ most likely tokens. Table 9 shows performance on the T-REx subset of LAMA and on WebQS for different values of k. As expected, increasing $k$ leads to the model doing API calls for more examples – from 40.3% and 8.5% with $k = 1$ (i.e., regular greedy decoding) to 98.1% and 100% for $k = 10$. While for T-REx, there is already a clear improvement in performance with greedy decoding, on WebQS our model only starts to make a substantial number of API calls as we slightly increase $k$. Interestingly, for $k = 1$ the model is calibrated to some extent: It decides to call APIs for examples that it would perform particularly badly on without making API calls. This can be seen from the fact that performance on examples where it decides not to make an API call (44.3 and 19.9) is higher than average performance if no API calls are made at all (34.9 and 18.9). However, this calibration is lost for higher values of $k$.
:::

**解码策略** 我们考察第 4.2 节引入的修改版解码策略的影响:不再总是生成概率最高的词元,而是只要 `<API>` 位于 $k$ 个最可能词元之列就生成它。表 9 展示了不同 $k$ 值下在 LAMA 的 T-REx 子集与 WebQS 上的表现。正如预期,增大 $k$ 使模型对更多样例发起 API 调用——$k = 1$(即常规贪婪解码)时为 **40.3%** 和 **8.5%**,$k = 10$ 时达 **98.1%** 和 **100%**。在 T-REx 上,贪婪解码已带来明显改善;而在 WebQS 上,模型只有在略微增大 $k$ 后才开始发起大量 API 调用。有趣的是,$k = 1$ 时模型在某种程度上是有校准的:它会为那些若无 API 调用则表现特别糟糕的样例决定调用 API。证据是:在它决定不发起调用的样例上,成绩(44.3 和 19.9)高于完全不作 API 调用时的平均成绩(34.9 和 18.9)。不过,这种校准在更大的 $k$ 值下便不复存在。

::: en
8We do not evaluate the perplexity of Toolformer with API calls enabled as computing the probability $p_M(x_t \mid x_1, \ldots, x_{t-1})$ of token $x_t$ given $x_1, \ldots, x_{t-1}$ would require marginalizing over all potential API calls that the model could make at position $t$, which is intractable.
:::

**脚注** 8. 我们不评估开启 API 调用时 Toolformer 的困惑度,因为计算词元 $x_t$ 在给定 $x_1, \ldots, x_{t-1}$ 时的概率 $p_M(x_t \mid x_1, \ldots, x_{t-1})$ 需要对模型在位置 $t$ 可能做出的所有潜在 API 调用做边缘化,这是不可行的。

::: en
Data Quality. We qualitatively analyze some API calls generated with our approach for different APIs. Table 10 shows some examples of texts from CCNet augmented with API calls, as well as the corresponding score $L^-_i - L^+_i$ that is used as a filtering criterion, and whether the API calls made by the model are intuitively useful in the given context. As can be seen, high values of $L^-_i - L^+_i$ typically correspond to useful API calls, whereas low values correspond to API calls that do not provide any information that is useful for predicting future tokens. There are some exceptions, e.g., an API call for “Fast train success” in the fourth example that does not give any relevant information but still reduces perplexity. However, some amount of noise in the API calls that are not filtered can actually be useful as it forces the model finetuned on $C^*$ to not always blindly follow the results of each call it makes. Figure 4: Average performance on LAMA, our math benchmarks and our QA benchmarks for GPT-2 models of different sizes and GPT-J finetuned with our approach, both with and without API calls. While API calls are not helpful to the smallest models, larger models learn how to make good use of them. Even for bigger models, the gap between model predictions with and without API calls remains high.
:::

**数据质量** 我们对不同 API 下由本方法生成的部分 API 调用做了定性分析。表 10 给出一些增广了 API 调用的 CCNet 文本示例,以及用作过滤标准的相应分数 $L_i^- - L_i^+$,和模型发起的调用在给定上下文中是否直观有用。可以看出,$L_i^- - L_i^+$ 的高值通常对应有用的调用,低值则对应那些对预测未来词元没有提供任何有用信息的调用。也存在一些例外,例如第四个示例中针对“Fast train success”的 API 调用并未给出任何相关信息,却仍降低了困惑度。不过,未被滤掉的调用中保留一定噪声其实可能有益:它迫使在 $C^*$ 上微调的模型不至于盲目照搬每次调用的结果。 **图 4**:用本方法微调的不同规模 GPT-2 模型与 GPT-J,在有与无 API 调用两种情况下,在 LAMA、数学基准与问答基准上的平均性能。API 调用对最小的模型没有帮助,而较大的模型则学会善用它们。即便是更大的模型,有与无 API 调用的预测之间差距依然很大。

::: en
Table 9: Toolformer results on the T-REx subset of LAMA and on WebQS for different values of $k$ used during decoding. Numbers shown are overall performance (All), performance on the subset where the model decides to make an API call (AC) and all remaining examples (NC), as well as the percentage of examples for which the model decides to call an API (%).
:::

**表 9**:解码中使用不同 $k$ 值时,Toolformer 在 LAMA 的 T-REx 子集与 WebQS 上的结果。数字分别为整体性能(All)、模型决定发起 API 调用的子集上的性能(AC)与其余样例上的性能(NC),以及模型决定调用 API 的样例百分比(%)。

### 6 相关工作(Related Work)

::: en
Language Model Pretraining. There are various approaches that augment language models with some form of additional textual information during pretraining, including various forms of metadata (Keskar et al., 2019), HTML tags (Aghajanyan et al., 2021), Wikipedia markup (Schick et al., 2022), or related texts obtained from an information retrieval system (Guu et al., 2020; Borgeaud et al., 2021; Izacard et al., 2022). For all of these approaches, additional information is always provided, regardless of whether it is helpful or not. In contrast, Toolformer learns for itself to explicitly asks for the right information.
:::

**语言模型预训练** 有多种做法在预训练期间为语言模型增补某种形式的附加文本信息,包括各种元数据(Keskar et al., 2019)、HTML 标签(Aghajanyan et al., 2021)、Wikipedia 标记(Schick et al., 2022),或由信息检索系统取得的相关文本(Guu et al., 2020; Borgeaud et al., 2021; Izacard et al., 2022)。在这些做法中,附加信息总是被提供,不论其是否有帮助。与之相对,Toolformer 学会自己去明确索取正确的信息。

::: en
Tool Use. Several approaches aim to equip LMs with the ability to use external tools such as search engines (Komeili et al., 2022; Thoppilan et al., 2022; Lazaridou et al., 2022; Shuster et al., 2022; Yao et al., 2022), web browsers (Nakano et al., 2021), calculators (Cobbe et al., 2021; Thoppilan et al., 2022), translation systems (Thoppilan et al., 2022) and Python interpreters (Gao et al., 2022). The way these models learn to use tools can roughly be divided into two approaches: Either they rely on large amounts of human supervision (Komeili et al., 2022; Nakano et al., 2021; Thoppilan et al., 2022) or they work by prompting the language model in a few-shot setup tailored towards a specific task where it is known a priori which tools needs to be used (Gao et al., 2022; Lazaridou et al., 2022; Yao et al., 2022). In contrast, the self-supervised nature of Toolformer enables it to learn how and when to use tools without requiring a specific prompt that shows task-specific examples of how a tool could be used. Perhaps most closely related to our work is TALM (Parisi et al., 2022), an approach that uses a similar self-supervised objective for teaching a model to use a calculator and a search engine, but explores this only in settings where a model is finetuned for downstream tasks.
:::

**工具使用** 若干工作致力于让 LM 获得使用外部工具的能力,如搜索引擎(Komeili et al., 2022; Thoppilan et al., 2022; Lazaridou et al., 2022; Shuster et al., 2022; Yao et al., 2022)、网页浏览器(Nakano et al., 2021)、计算器(Cobbe et al., 2021; Thoppilan et al., 2022)、翻译系统(Thoppilan et al., 2022)和 Python 解释器(Gao et al., 2022)。这些模型学习使用工具的方式大致分为两类:要么依赖大量人类监督(Komeili et al., 2022; Nakano et al., 2021; Thoppilan et al., 2022),要么在针对特定任务、且先验已知需要用到哪些工具的少样本提示设置下驱动语言模型(Gao et al., 2022; Lazaridou et al., 2022; Yao et al., 2022)。与之相对,Toolformer 的自监督性质使它无需一个展示任务特定工具用法的专用提示,就能学会如何以及何时使用工具。与我们的工作关系最密切的或许是 TALM(Parisi et al., 2022):它用类似的自监督目标教模型使用计算器和搜索引擎,但只在为下游任务微调模型的场景下进行探索。

::: en
Table 10: Examples of API calls for different tools, sorted by the value of $L^-_i - L^+_i$ that is used as a filtering criterion. High values typically correspond to API calls that are intuitively useful for predicting future tokens.
:::

**表 10**:不同工具的 API 调用示例,按用作过滤标准的 $L_i^- - L_i^+$ 值排序。高值通常对应直观上对预测未来词元有用的调用。

::: en
Bootstrapping. The idea of using self-training and bootstrapping techniques to improve models has been investigated in various contexts, ranging from word sense disambiguation (Yarowsky, 1995), relation extraction (Brin, 1999; Agichtein and Gravano, 2000), parsing (McClosky et al., 2006; Reichart and Rappoport, 2007), sequence generation (He et al., 2020), few-shot text classification (Schick and Schütze, 2021a) and retrieval (Izacard and Grave, 2021) to reasoning (Zelikman et al., 2022). In a similar spirit to these approaches, Toolformer is trained on its own predictions after applying a perplexity-based filtering step.
:::

**自举** 利用自训练(self-training)与自举(bootstrapping)技术改进模型的想法已在多种场景得到研究:从词义消歧(Yarowsky, 1995)、关系抽取(Brin, 1999; Agichtein and Gravano, 2000)、句法分析(McClosky et al., 2006; Reichart and Rappoport, 2007)、序列生成(He et al., 2020)、少样本文本分类(Schick and Schütze, 2021a)、检索(Izacard and Grave, 2021),到推理(Zelikman et al., 2022)。与这些做法精神相通,Toolformer 在经过一个基于困惑度的过滤步骤之后,用自己的预测来训练自己。

### 7 局限性(Limitations)

::: en
While our approach enables LMs to learn how to use a variety of tools in a self-supervised way, there are some clear limitations to what can be achieved with our method in its current form. One such limitation is the inability of Toolformer to use tools in a chain (i.e., using the output of one tool as an input for another tool). This is due to the fact that API calls for each tool are generated independently; as a consequence, there are no examples of chained tool use in the finetuning dataset. Our current approach also does not allow the LM to use a tool in an interactive way – especially for tools such as search engines, that could potentially return hundreds of different results, enabling a LM to browse through these results or to refine its search query in a similar spirit to Nakano et al. (2021) can be crucial for certain applications. Beyond this, we found models trained with Toolformer to often be sensitive to the exact wording of their input when deciding whether or not to call an API; this is perhaps unsurprising given that LMs are known to be very sensitive to the prompt they are provided with in both zero- and few-shot settings (Jiang et al., 2020; Schick and Schütze, 2021a). Depending on the tool, our method is also very sample-inefficient; for example, processing more than a million documents results in only a few thousand examples of useful calls to the calculator API. A potential solution to this problem might be to iteratively apply our approach, similar to how this is done in related bootstrapping approaches (Schick and Schütze, 2021a; Izacard and Grave, 2021; Parisi et al., 2022). Finally, when deciding whether or not to make an API call, Toolformer currently does not take into account the tool-dependent, computational cost incurred from making an API call.
:::

虽然我们的方法能让 LM 以自监督方式学会使用多种工具,但就其当前形式而言,仍有一些明确的局限。其一,Toolformer 无法链式(chain)使用工具,即把一个工具的输出作为另一个工具的输入。这是因为每个工具的 API 调用都是独立生成的,微调数据集中因此不存在链式工具使用的样例。我们当前的做法也不允许 LM 以交互方式使用工具——对搜索引擎这类可能返回成百上千条结果的工具而言,让 LM 浏览这些结果、或以类似 Nakano et al.(2021)的方式改进其搜索查询,对某些应用可能至关重要。此外,我们发现用 Toolformer 训练的模型在决定是否调用 API 时,常常对输入的确切措辞很敏感;这或许不足为奇,因为已知 LM 在零样本与少样本设置下都对所给提示非常敏感(Jiang et al., 2020; Schick and Schütze, 2021a)。视工具而定,我们的方法样本效率也可能很低:例如,处理一百多万篇文档,只能得到几千条对计算器 API 的有用调用示例。这个问题的一个潜在解法是迭代地套用本方法,类似相关自举做法中的操作(Schick and Schütze, 2021a; Izacard and Grave, 2021; Parisi et al., 2022)。最后,在决定是否发起 API 调用时,Toolformer 目前并不考虑发起调用所带来的随工具而异的计算成本。

### 8 结论(Conclusion)

::: en
We have introduced Toolformer, a language model that learns in a self-supervised way how to use different tools such as search engines, calculators, and translation systems via simple API calls. This is done by finetuning on a large number of sampled API calls that are filtered based on whether they reduce perplexity on future tokens. Toolformer considerably improves zero-shot performance of a 6.7B parameter GPT-J model, enabling it to even outperform a much larger GPT-3 model on a range of different downstream tasks.
:::

我们提出了 Toolformer——一个以自监督方式学会通过简单 API 调用来使用搜索引擎、计算器、翻译系统等不同工具的语言模型。做法是:在大量采样出的 API 调用上微调,而这些调用依据其能否降低未来词元的困惑度来过滤。Toolformer 大幅改善了 6.7B 参数 GPT-J 模型的零样本性能,使它甚至在一系列不同下游任务上胜过大得多的 GPT-3 模型。

## 要点速览

- 问题:LM 在算术、事实查询、时间感知等基础功能上反而不如更小的专用模型;现有工具使用方案要么依赖大量人工监督,要么绑定具体任务的提示。
- 三步自监督流程:**采样 API 调用**(用少量示例提示 LM 在文本中生成调用)→ **执行** → **过滤**(只保留能降低后续词元损失的调用),再在增强数据集 $C^*$ 上微调。
- 过滤标准:用加权交叉熵比较「提供调用及结果」与「不提供结果」两种前缀,差值 $L_i^- - L_i^+$ 越大调用越有用;保留一定噪声反而让模型不至于盲信工具输出。
- 五种工具:问答(Atlas,在 Natural Questions 上微调)、BM25 Wikipedia 搜索、计算器(四则运算)、NLLB 600M 机器翻译、日历;对工具的唯二要求是输入输出都是文本、且有少量用法演示。
- 解码改动:只要 `<API>` 在前 $k$ 个最可能词元中就发起调用(实验取 $k = 10$),每个输入至多一次调用;$k = 1$ 即普通贪婪解码。
- LAMA 三个子集上分别超过最佳基线 **11.7**、**5.2**、**18.6** 分,**98.1%** 的样例会主动询问问答工具;数学基准上明显优于 OPT(66B)与 GPT-3(175B)——后两者约为其 **10 倍**和 **25 倍**大。
- 问答基准上靠 Wikipedia 搜索(**99.3%** 的样例)胜过同规模基线但不及 GPT-3 175B,原因是检索器简陋、模型也无法改写查询或翻看多条结果。
- 多语言问答 MLQA:机器翻译工具在 **63.8%–94.9%** 的样例上被使用(印地语仅 **7.3%**),但在 CCNet 上继续预训练拖累了部分语言的性能,未一致优于原版 GPT-J。
- 时间感知:DATESET 上日历工具使用率 **54.8%**、优于所有基线;TEMPLAMA 上几乎不用日历(**0.2%**),因为「先查日期再问答案」需要链式调用,而训练数据里没有这种样例。
- 规模与局限:善用工具的能力约在 **775M** 参数处出现;关闭 API 调用后困惑度与在原始数据上微调相当。局限:不能链式调用、不能交互、对提示措辞敏感、样本效率低。
