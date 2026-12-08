---
title: "DeepSeekMath: Pushing the Limits of Mathematical Reasoning in Open Language Models"
title_zh: "DeepSeekMath:突破开放语言模型数学推理的极限"
authors: Zhihong Shao, Peiyi Wang, Qihao Zhu, Runxin Xu, Junxiao Song, Xiao Bi, Haowei Zhang, Mingchuan Zhang, Y.K. Li, Y. Wu, Daya Guo
venue: "ICLR 2024 · DeepSeek-AI"
kind: paper
tags: GRPO,数学推理,数学预训练,数据筛选,强化学习,统一范式
summary: 以 fastText 管线挖出 120B 数学词元继续预训练 DeepSeek-Coder,再以 GRPO 强化学习:MATH 51.7%、GSM8K 88.2%,逼近闭源;并把 SFT/RFT/DPO/PPO/GRPO 统一为训练范式。
---

## 导读

数学推理是语言模型的能力高地,前沿长期被 GPT-4、Gemini-Ultra 等闭源模型垄断;本文证明「公开数据+更省的 RL」足以收窄差距:DeepSeekMath 7B 不靠工具与投票,在竞赛级 MATH 拿下 **51.7%**,开源社区首次。

数据侧:以 OpenWebMath 为种子训 fastText 分类器召回数学网页,按域名占比与人工标注 URL 扩充种子,四轮迭代挖得 35.5M 网页、120B 词元,以 10-gram 匹配去污染;模型自代码模型继续预训练 500B 词元,再以 776K 条思维链/程序思维/工具集成推理样本指令微调。RL 核心是 GRPO:去掉与策略同规模的价值网络,同题采一组输出,组内奖励减均值除标准差即得优势(式 3),KL 改加进损失;另有结果/过程监督与迭代式 RL 变体。

DeepSeekMath-Base 7B 在 GSM8K/MATH 上 64.2%/36.2%,与大 77 倍的 Minerva 相当;仅用约 144K 条 GSM8K/MATH 思维链问题做 GRPO,GSM8K 82.9%→88.2%、MATH 46.8%→51.7%,域外 CMATH 84.6%→88.8%。论文把五种训练法统一为「数据源×奖励函数×梯度系数」,并发现 RL 提升 Maj@K 而非 Pass@K——是把正确答案推到分布顶部,而非创造新能力。

放进「优化:测试时计算与提示优化」一讲,是因为 GRPO 及统一范式是推理模型 RL 的直系源头,而「Maj@K 升、Pass@K 不升」正是测试时计算(多采样投票)收益的直接证据;同讲的 GEPA 与 MIPROv2 则从提示优化回答:不改权重榨出已有能力。「优化」的两条路:改输出分布与改提示。

## 全文对照翻译

> **译注**:覆盖 arXiv v3 版 PDF(共 30 页)第 1–22 页:摘要、第 1–6 节全部正文、图 1/2/4/5/6/7 图注、表 1–10 表注、算法 1 与作者脚注;第 23–28 页参考文献与第 29–30 页附录 A.1(式 (6)–(21) 的推导)未收录;表格表体数字与图 2/图 4 内部文字未收录,请对照原 PDF。正文与算法引用的「式 10/14/18/21」编号出自附录 A.1,正文页面并无这些编号的公式。提取噪声已逐条对照 PDF 修正:idx 1 标题与作者块混入正文段,已剔除、仅保留摘要;图 2 流程图文字(idx 21–23)与图 7 纵轴碎片(idx 112)以 skip 跳过;跨页/跨栏/浮动体切断的段落已合并为完整一段,断开的半句以 skip 标注——2.1 节 fastText 超参数(#20+#25,换页切断)、2.2.2 节「高质量」条目(#36+#37,被图 3 图注切断)、4.1.1 节 PPO 段(#62+#64,被换页与表 5 表头切断)、4.1.3 节过程监督段(#72–#74,被公式切断且提取器误标为脚注);混入正文段的表注/图注已剥离并按「表/图 N」译出(#24、#33、#43、#45、#47、#63、#64、#86、#91、#92、#93、#103、#104、#108、#113,其中 #64/#86/#108 是改挂到相邻 idx 的表 5/表 6/图 6 注);式 (1)–(5) 与结果/过程监督公式在提取中被压扁或丢失,已对照 PDF 补排 LaTeX(编号沿用原文);算法 1 伪代码逐行译出;脚注 1–7(fastText 与各模型主页 URL)未被提取,正文中以「脚注 N」标示。原文笔误按原样保留:Towards to a Unified Paradigm、a arXiv-only corpus、incorrectly annotations、applys、v.s.,以及结论节的 DeepSeek-Coder-v1.5 7B(未写 Base,与 2.3 节表述不一)。

::: en
Abstract. Mathematical reasoning poses a significant challenge for language models due to its complex and structured nature. In this paper, we introduce DeepSeekMath 7B, which continues pretraining DeepSeek-Coder-Base-v1.5 7B with 120B math-related tokens sourced from Common Crawl, together with natural language and code data. DeepSeekMath 7B has achieved an impressive score of 51.7% on the competition-level MATH benchmark without relying on external toolkits and voting techniques, approaching the performance level of Gemini-Ultra and GPT-4. Self-consistency over 64 samples from DeepSeekMath 7B achieves 60.9% on MATH. The mathematical reasoning capability of DeepSeekMath is attributed to two key factors: First, we harness the significant potential of publicly available web data through a meticulously engineered data selection pipeline. Second, we introduce Group Relative Policy Optimization (GRPO), a variant of Proximal Policy Optimization (PPO), that enhances mathematical reasoning abilities while concurrently optimizing the memory usage of PPO.
:::

摘要。数学推理因其复杂而结构化的本质,对语言模型构成重大挑战。本文提出 DeepSeekMath 7B,它以源自 Common Crawl 的 120B 个数学相关词元(token),连同自然语言与代码数据,对 DeepSeek-Coder-Base-v1.5 7B 进行继续预训练。在不依赖外部工具包与投票技术的情况下,DeepSeekMath 7B 在竞赛级 MATH 基准上取得了 51.7% 的惊人成绩,逼近 Gemini-Ultra 与 GPT-4 的性能水平。对 DeepSeekMath 7B 的 64 个采样做自一致性(self-consistency)合并,可在 MATH 上达到 60.9%。DeepSeekMath 的数学推理能力归因于两个关键因素:其一,我们通过一条精心设计的数据筛选管线,充分挖掘了公开可得网络数据的巨大潜力;其二,我们提出组相对策略优化(Group Relative Policy Optimization,GRPO)——近端策略优化(Proximal Policy Optimization,PPO)的一个变体,它在增强数学推理能力的同时优化了 PPO 的内存占用。

::: en
Figure 1 | Top1 accuracy of open-source models on the competition-level MATH benchmark (Hendrycks et al., 2021) without the use of external toolkits and voting techniques.
:::

**图 1**:开源模型在竞赛级 MATH 基准(Hendrycks et al., 2021)上不使用外部工具包与投票技术的 Top1 准确率。

::: en
∗Core contributors. † Work done during internship at DeepSeek-AI.
:::

∗核心贡献者。† 该工作完成于作者在 DeepSeek-AI 实习期间。

### 1 引言(Introduction)

::: en
Large language models (LLM) have revolutionized the approach to mathematical reasoning in artificial intelligence, spurring significant advancements in both the quantitative reasoning benchmark (Hendrycks et al., 2021) and the geometry reasoning benchmark (Trinh et al., 2024). Moreover, these models have proven instrumental in assisting humans in solving complex mathematical problems (Tao, 2023). However, cutting-edge models such as GPT-4 (OpenAI, 2023) and Gemini-Ultra (Anil et al., 2023) are not publicly available, and the currently accessible open-source models considerably trail behind in performance.
:::

大语言模型(Large Language Models,LLM)已经彻底变革了人工智能中数学推理的处理方式,推动定量推理基准(Hendrycks et al., 2021)与几何推理基准(Trinh et al., 2024)取得长足进步。此外,这些模型已被证明能有力地协助人类解决复杂数学问题(Tao, 2023)。然而,GPT-4(OpenAI, 2023)、Gemini-Ultra(Anil et al., 2023)等最前沿的模型并未公开,当前可得的开源模型在性能上明显落后。

::: en
In this study, we introduce DeepSeekMath, a domain-specific language model that significantly outperforms the mathematical capabilities of open-source models and approaches the performance level of GPT-4 on academic benchmarks. To achieve this, we create the DeepSeek- Math Corpus, a large-scale high-quality pre-training corpus comprising 120B math tokens. This dataset is extracted from the Common Crawl (CC) using a fastText-based classifier (Joulin et al., 2016). In the initial iteration, the classifier is trained using instances from OpenWebMath (Paster et al., 2023) as positive examples, while incorporating a diverse selection of other web pages to serve as negative examples. Subsequently, we employ the classifier to mine additional positive instances from the CC, which are further refined through human annotation. The classifier is then updated with this enhanced dataset to improve its performance. The evaluation results indicate that the large-scale corpus is of high quality, as our base model DeepSeekMath-Base 7B achieves 64.2% on GSM8K (Cobbe et al., 2021) and 36.2% on the competition-level MATH dataset (Hendrycks et al., 2021), outperforming Minerva 540B (Lewkowycz et al., 2022a). In addition, the DeepSeekMath Corpus is multilingual, so we notice an improvement in Chinese mathematical benchmarks (Wei et al., 2023; Zhong et al., 2023). We believe that our experience in mathematical data processing is a starting point for the research community, and there is significant room for improvement in the future.
:::

在本研究中,我们提出 DeepSeekMath——一个在学术基准上显著超越开源模型数学能力、并逼近 GPT-4 性能水平的领域专用语言模型。为此,我们构建了 DeepSeekMath 语料库(DeepSeekMath Corpus),一个由 120B 个数学词元组成的大规模高质量预训练语料库。该数据集使用基于 fastText 的分类器(Joulin et al., 2016)从 Common Crawl(CC)中抽取。在初始迭代中,分类器以 OpenWebMath(Paster et al., 2023)中的实例作为正例训练,同时纳入多样化的其他网页作为负例。随后,我们用该分类器从 CC 中挖掘更多正例,再通过人工标注加以精炼,并用这一增强后的数据集更新分类器以提升其性能。评测结果表明这一大规模语料库质量很高:我们的基础模型 DeepSeekMath-Base 7B 在 GSM8K(Cobbe et al., 2021)上取得 64.2%、在竞赛级 MATH 数据集(Hendrycks et al., 2021)上取得 36.2%,超越了 Minerva 540B(Lewkowycz et al., 2022a)。此外,DeepSeekMath 语料库是多语言的,因此我们观察到中文数学基准上的提升(Wei et al., 2023; Zhong et al., 2023)。我们相信,我们在数学数据处理上的经验是给研究界的一个起点,未来仍有巨大改进空间。

::: en
DeepSeekMath-Base is initialized with DeepSeek-Coder-Base-v1.5 7B (Guo et al., 2024), as we notice that starting from a code training model is a better choice compared to a general LLM. Furthermore, we observe the math training also improves model capability on MMLU (Hendrycks et al., 2020) and BBH benchmarks (Suzgun et al., 2022), indicating it does not only enhance the model’s mathematical abilities but also amplifies general reasoning capabilities.
:::

DeepSeekMath-Base 以 DeepSeek-Coder-Base-v1.5 7B(Guo et al., 2024)初始化,因为我们注意到,从经过代码训练的模型出发比从通用 LLM 出发是更好的选择。此外,我们观察到数学训练还提升了模型在 MMLU(Hendrycks et al., 2020)与 BBH(Suzgun et al., 2022)基准上的能力,表明它不仅增强模型的数学能力,还放大其通用推理能力。

::: en
After pre-training, we apply mathematical instruction tuning to DeepSeekMath-Base with chain-of-thought (Wei et al., 2022), program-of-thought (Chen et al., 2022; Gao et al., 2023), and tool-integrated reasoning (Gou et al., 2023) data. The resulting model DeepSeekMath-Instruct 7B beats all 7B counterparts and is comparable with 70B open-source instruction-tuned models.
:::

预训练之后,我们用思维链(chain-of-thought)(Wei et al., 2022)、程序思维(program-of-thought)(Chen et al., 2022; Gao et al., 2023)与工具集成推理(tool-integrated reasoning)(Gou et al., 2023)数据对 DeepSeekMath-Base 做数学指令微调。得到的模型 DeepSeekMath-Instruct 7B 击败了所有 7B 同类模型,并与 70B 开源指令微调模型相当。

::: en
Furthermore, we introduce the Group Relative Policy Optimization (GRPO), a variant reinforcement learning (RL) algorithm of Proximal Policy Optimization (PPO) (Schulman et al., 2017). GRPO foregoes the critic model, instead estimating the baseline from group scores, significantly reducing training resources. By solely using a subset of English instruction tuning data, GRPO obtains a substantial improvement over the strong DeepSeekMath-Instruct, including both in-domain (GSM8K: 82.9% →88.2%, MATH: 46.8% →51.7%) and out-of-domain mathematical tasks (e.g., CMATH: 84.6% →88.8%) during the reinforcement learning phase. We also provide a unified paradigm to understand different methods, such as Rejection Sampling Fine-Tuning (RFT) (Yuan et al., 2023a), Direct Preference Optimization (DPO) (Rafailov et al., 2023), PPO and GRPO. Based on such a unified paradigm, we find that all these methods are conceptualized as either direct or simplified RL techniques. We also conduct extensive experiments, e.g., online v.s. offline training, outcome v.s. process supervision, single-turn v.s. iterative RL and so on, to deeply investigate the essential elements of this paradigm. At last, we explain why our RL boosts the performance of instruction-tuned models, and further summarize potential directions to achieve more effective RL based on this unified paradigm.
:::

进一步地,我们提出组相对策略优化(Group Relative Policy Optimization,GRPO),它是近端策略优化(Proximal Policy Optimization,PPO)(Schulman et al., 2017)的强化学习(RL)算法变体。GRPO 舍弃了评论家(critic)模型,改由组分数估计基线(baseline),显著降低训练资源。仅使用英语指令微调数据的一个子集,GRPO 就在强大的 DeepSeekMath-Instruct 之上取得大幅提升:包括域内任务(GSM8K:82.9% →88.2%,MATH:46.8% →51.7%)与域外数学任务(如 CMATH:84.6% →88.8%)。我们还提供了一个统一范式来理解不同方法,如拒绝采样微调(Rejection Sampling Fine-Tuning,RFT)(Yuan et al., 2023a)、直接偏好优化(Direct Preference Optimization,DPO)(Rafailov et al., 2023)、PPO 与 GRPO。基于该统一范式,我们发现所有这些方法在概念上都是直接或简化的 RL 技术。我们还开展大量实验——如在线 v.s. 离线训练、结果 v.s. 过程监督、单轮 v.s. 迭代式 RL 等——深入探究该范式的核心要素。最后,我们解释了为什么我们的 RL 能提升指令微调模型的性能,并基于统一范式总结了实现更有效 RL 的潜在方向。

### 1.1 贡献(Contributions)

::: en
Our contribution includes scalable math pre-training, along with the exploration and analysis of reinforcement learning.
:::

我们的贡献包括可扩展的数学预训练,以及对强化学习的探索与分析。

::: en
Math Pre-Training at Scale. • Our research provides compelling evidence that the publicly accessible Common Crawl data contains valuable information for mathematical purposes. By implementing a meticulously designed data selection pipeline, we successfully construct the DeepSeekMath Corpus, a high-quality dataset of 120B tokens from web pages filtered for mathematical content, which is almost 7 times the size of the math web pages used by Minerva (Lewkowycz et al., 2022a) and 9 times the size of the recently released OpenWebMath (Paster et al., 2023). • Our pre-trained base model DeepSeekMath-Base 7B achieves comparable performance with Minerva 540B (Lewkowycz et al., 2022a), indicating the number of parameters is not the only key factor in mathematical reasoning capability. A smaller model pre-trained on high-quality data could achieve strong performance as well. • We share our findings from math training experiments. Code training prior to math training improves models’ ability to solve mathematical problems both with and without tool use. This offers a partial answer to the long-standing question: does code training improve reasoning abilities? We believe it does, at least for mathematical reasoning. • Although training on arXiv papers is common, especially in many math-related papers, it brings no notable improvements on all mathematical benchmarks adopted in this paper.
:::

**大规模数学预训练** • 我们的研究提供了有力证据:公开可得的 Common Crawl 数据蕴含对数学有价值的信息。通过实施精心设计的数据筛选管线,我们成功构建了 DeepSeekMath 语料库——一个从经数学内容过滤的网页中得到的 120B 词元高质量数据集,规模约为 Minerva(Lewkowycz et al., 2022a)所用数学网页的 7 倍、新近发布的 OpenWebMath(Paster et al., 2023)的 9 倍。 • 我们预训练的基础模型 DeepSeekMath-Base 7B 取得了与 Minerva 540B(Lewkowycz et al., 2022a)相当的性能,表明参数量并非数学推理能力的唯一关键因素;在高质量数据上预训练的较小模型同样能取得强大性能。 • 我们分享了数学训练实验中的发现:在数学训练之前进行代码训练,能同时提升模型带工具与不带工具求解数学问题的能力。这为「代码训练能否提升推理能力?」这一长期问题提供了部分答案——我们认为能,至少对数学推理如此。 • 尽管在 arXiv 论文上训练很常见(尤其在许多数学相关论文中),但它在本文采用的所有数学基准上都没有带来显著改进。

::: en
Exploration and Analysis of Reinforcement Learning. • We introduce Group Relative Policy Optimization (GRPO), an efficient and effective reinforcement learning algorithm. GRPO foregoes the critic model, instead estimating the baseline from group scores, significantly reducing training resources compared to Proximal Policy Optimization (PPO). • We demonstrate that GRPO significantly enhances the performance of our instructiontuned model DeepSeekMath-Instruct, by solely using the instruction-tuning data. Furthermore, we observe enhancements in the out-of-domain performance during the reinforcement learning process. • We provide a unified paradigm to understand different methods, such as RFT, DPO, PPO, and GRPO. We also conduct extensive experiments, e.g., online v.s. offline training, outcome v.s. process supervision, single-turn v.s. iterative reinforcement learning, and so on to deeply investigate the essential elements of this paradigm. • Based on our unified paradigm, we explore the reasons behind the effectiveness of reinforcement learning, and summarize several potential directions to achieve more effective reinforcement learning of LLMs.
:::

**强化学习的探索与分析** • 我们提出组相对策略优化(GRPO),一个高效且有效的强化学习算法。GRPO 舍弃评论家模型,改由组分数估计基线,与近端策略优化(PPO)相比显著减少训练资源。 • 我们证明,仅凭指令微调数据,GRPO 就能显著增强我们的指令微调模型 DeepSeekMath-Instruct 的性能;还观察到强化学习过程中域外性能的提升。 • 我们提供统一范式来理解 RFT、DPO、PPO、GRPO 等不同方法,并开展大量实验——如在线 v.s. 离线训练、结果 v.s. 过程监督、单轮 v.s. 迭代式强化学习等——深入探究该范式的核心要素。 • 基于统一范式,我们探究了强化学习有效的原因,并总结了实现 LLM 更有效强化学习的若干潜在方向。

### 1.2 评测与指标概览(Summary of Evaluations and Metrics)

::: en
• English and Chinese Mathematical Reasoning: We conduct comprehensive assessments of our models on English and Chinese benchmarks, covering mathematical problems from grade-school level to college level. English benchmarks include GSM8K (Cobbe et al., 2021), MATH (Hendrycks et al., 2021), SAT (Azerbayev et al., 2023), OCW Courses (Lewkowycz et al., 2022a), MMLU-STEM (Hendrycks et al., 2020). Chinese benchmarks include MGSM-zh (Shi et al., 2023), CMATH (Wei et al., 2023), Gaokao-MathCloze (Zhong et al., 2023), and Gaokao-MathQA (Zhong et al., 2023). We evaluate models’ ability to generate self-contained text solutions without tool use, and also the ability to solve problems using Python. On English benchmarks, DeepSeekMath-Base is competitive with the closed-source Minerva 540B (Lewkowycz et al., 2022a), and surpasses all open-source base models (e.g., Mistral 7B (Jiang et al., 2023) and Llemma-34B (Azerbayev et al., 2023)), regardless of whether they’ve undergone math pre-training or not, often by a significant margin. Notably, DeepSeekMath-Base is superior on Chinese benchmarks, likely because we don’t follow previous works (Azerbayev et al., 2023; Lewkowycz et al., 2022a) to collect English-only math pre-training data, and also include high-quality non-English ones. With mathematical instruction tuning and reinforcement learning, the resulting DeepSeekMath-Instruct and DeepSeekMath-RL demonstrate strong performance, obtaining an accuracy of over 50% on the competition-level MATH dataset for the first time within the open-source community. • Formal Mathematics: We evaluate DeepSeekMath-Base using the informal-to-formal theorem proving task from (Jiang et al., 2022) on miniF2F (Zheng et al., 2021) with Isabelle (Wenzel et al., 2008) chosen to be the proof assistant. DeepSeekMath-Base demonstrates strong few-shot autoformalization performance.
:::

• **英语与中文数学推理**:我们在英语与中文基准上对模型做全面评估,覆盖从小学到大学水平的数学问题。英语基准包括 GSM8K(Cobbe et al., 2021)、MATH(Hendrycks et al., 2021)、SAT(Azerbayev et al., 2023)、OCW Courses(Lewkowycz et al., 2022a)、MMLU-STEM(Hendrycks et al., 2020)。中文基准包括 MGSM-zh(Shi et al., 2023)、CMATH(Wei et al., 2023)、Gaokao-MathCloze(Zhong et al., 2023)与 Gaokao-MathQA(Zhong et al., 2023)。我们既评测模型不使用工具生成自包含文本解答的能力,也评测其使用 Python 解题的能力。在英语基准上,DeepSeekMath-Base 与闭源的 Minerva 540B(Lewkowycz et al., 2022a)相当,并大幅超越所有开源基础模型(如 Mistral 7B(Jiang et al., 2023)与 Llemma-34B(Azerbayev et al., 2023)),无论后者是否经过数学预训练。值得注意的是,DeepSeekMath-Base 在中文基准上更胜一筹,可能因为我们没有像先前工作(Azerbayev et al., 2023; Lewkowycz et al., 2022a)那样只收集英语数学预训练数据,而是也纳入了高质量的非英语数据。经过数学指令微调与强化学习,得到的 DeepSeekMath-Instruct 与 DeepSeekMath-RL 表现出色,在竞赛级 MATH 数据集上取得超过 50% 的准确率,为开源社区首次。 • **形式化数学**:我们用(Jiang et al., 2022)的非形式化到形式化定理证明任务评测 DeepSeekMath-Base,在 miniF2F(Zheng et al., 2021)上进行,证明助手选用 Isabelle(Wenzel et al., 2008)。DeepSeekMath-Base 展现出强大的 few-shot 自动形式化(autoformalization)性能。

::: en
• Natural Language Understanding, Reasoning, and Code: To build a comprehensive profile of models’ general understanding, reasoning, and coding capabilities, we evaluate DeepSeekMath-Base on the Massive Multitask Language Understanding (MMLU) benchmark (Hendrycks et al., 2020) which encompasses 57 multiple-choice tasks covering diverse subjects, BIG-Bench Hard (BBH) (Suzgun et al., 2022) which consists of 23 challenging tasks that mostly require multi-step reasoning to solve, as well as HumanEval (Chen et al., 2021) and MBPP (Austin et al., 2021) which are widely used to evaluate code language models. Math pre-training benefits both language understanding and reasoning performance.
:::

• **自然语言理解、推理与代码**:为全面刻画模型的通用理解、推理与编码能力,我们在 MMLU(Massive Multitask Language Understanding)基准(Hendrycks et al., 2020,涵盖覆盖多学科的 57 个多选任务)、BIG-Bench Hard(BBH)(Suzgun et al., 2022,由 23 个大多需要多步推理的挑战性任务组成),以及广泛用于评测代码语言模型的 HumanEval(Chen et al., 2021)与 MBPP(Austin et al., 2021)上评测 DeepSeekMath-Base。数学训练对语言理解与推理性能均有益。

### 2 数学预训练(Math Pre-Training)

### 2.1 数据收集与去污染(Data Collection and Decontamination)

::: en
In this section, we will outline the process of constructing the DeepSeekMath Corpus from Common Crawl. As depicted in Figure 2, we present an iterative pipeline that demonstrates how to systematically gather a large-scale mathematical corpus from Common Crawl, starting with a seed corpus (e.g., a small but high-quality collection of math-related dataset). It’s worth noting that this approach is also applicable to other domains, such as coding.
:::

本节概述从 Common Crawl 构建 DeepSeekMath 语料库的过程。如图 2 所示,我们给出一个迭代式管线,展示如何从 Common Crawl 系统性地收集大规模数学语料库,从种子语料库(如一个小而高质量的数学相关数据集合)出发。值得指出,该方法也适用于编码等其他领域。

::: en
First, we choose OpenWebMath (Paster et al., 2023), a collection of high-quality mathematical web texts, as our initial seed corpus. Using this corpus, we train a fastText model (Joulin et al., 2016) to recall more OpenWebMath-like mathematical web pages. Specifically, we randomly select 500,000 data points from the seed corpus as positive training examples and another 500,000 web pages from Common Crawl as negative ones. We employ an open-source library1 for training, configuring the vector dimension to 256, learning rate to 0.1, the maximum length of word n-gram to 3, the minimum number of word occurrences to 3, and the number of training epochs to 3. To reduce the size of the original Common Crawl, we employ URL-based deduplication and near-deduplication techniques, resulting in 40B HTML web pages. We then recall mathematical web pages from deduplicated Common Crawl with the fastText model. To filter out low-quality mathematical content, we rank the collected pages according to their scores predicted by the fastText model, and only preserve the top-ranking ones. The volume of data preserved is assessed through pre-training experiments on the top 40B, 80B, 120B, and 160B tokens. In the first iteration, we choose to keep the top 40B tokens.
:::

首先,我们选择 OpenWebMath(Paster et al., 2023)——一个高质量数学网页文本合集——作为初始种子语料库。用该语料库训练一个 fastText 模型(Joulin et al., 2016),以召回更多类似 OpenWebMath 的数学网页。具体地,我们从种子语料库随机选取 500,000 条数据作为正训练样本,再从 Common Crawl 另取 500,000 个网页作为负例。训练使用一个开源库(脚注 1),配置如下:向量维度 256、学习率 0.1、词 n-gram 最大长度 3、词出现最小次数 3、训练轮数 3。为缩减原始 Common Crawl 的规模,我们采用基于 URL 的去重与近似去重技术,得到 40B 个 HTML 网页;随后用 fastText 模型从去重后的 Common Crawl 中召回数学网页。为过滤低质量数学内容,我们按 fastText 模型预测的分数对收集到的页面排序,只保留排名最高者。保留的数据量通过在排名前 40B、80B、120B、160B 词元上的预训练实验来评估。在第一次迭代中,我们选择保留前 40B 词元。

::: en
Figure 2 | An iterative pipeline that collects mathematical web pages from Common Crawl.
:::

**图 2**:从 Common Crawl 收集数学网页的迭代式流水线。

::: en
After the first iteration of data collection, numerous mathematical web pages remain uncollected, mainly because the fastText model is trained on a set of positive examples that lacks sufficient diversity. We therefore identify additional mathematical web sources to enrich the seed corpus, so that we can optimize the fastText model. Specifically, we first organize the entire Common Crawl into disjoint domains; a domain is defined as web pages sharing the same base URL. For each domain, we calculate the percentage of web pages that are collected in the first iteration. Domains where over 10% of the web pages have been collected are classified as math-related (e.g., mathoverflow.net). Subsequently, we manually annotate the URLs associated with mathematical content within these identified domains (e.g., mathoverflow.net/questions). Web pages linked to these URLs, yet uncollected, will be added to the seed corpus. This approach enables us to gather more positive examples, thereby training an improved fastText model capable of recalling more mathematical data in the subsequent iteration. After four iterations of data collection, we end up with 35.5M mathematical web pages, totaling 120B tokens. In the fourth iteration, we notice that nearly 98% of the data has already been collected in the third iteration, so we decide to cease data collection.
:::

第一轮数据收集完成后,仍有许多数学网页未被收集,主要原因是 fastText 模型的正例集合缺乏足够的多样性。因此我们寻找更多数学网页来源来丰富种子语料库,从而优化 fastText 模型。具体地,我们先把整个 Common Crawl 组织成互不相交的域(domain);域定义为共享同一基础 URL 的网页集合。对每个域,我们计算其在第一轮迭代中被收集网页的百分比;被收集网页超过 10% 的域被归为数学相关域(如 mathoverflow.net)。随后,我们在这些已识别的域中人工标注与数学内容相关的 URL(如 mathoverflow.net/questions)。链接到这些 URL 但尚未收集的网页将被加入种子语料库。这一做法让我们能收集更多正例,从而训练出更好的 fastText 模型,在下一轮迭代中召回更多数学数据。经过四轮数据收集,我们最终得到 35.5M 个数学网页,总计 120B 词元。在第四轮迭代中,我们注意到近 98% 的数据已在第三轮收集过,因此决定停止数据收集。

::: en
To avoid benchmark contamination, we follow Guo et al. (2024) to filter out web pages containing questions or answers from English mathematical benchmarks such as GSM8K (Cobbe et al., 2021) and MATH (Hendrycks et al., 2021) and Chinese benchmarks such as CMATH (Wei et al., 2023) and AGIEval (Zhong et al., 2023). The filtering criteria are as follows: any text segment containing a 10-gram string that matches exactly with any sub-string from the evaluation benchmarks is removed from our math training corpus. For benchmark texts that are shorter than 10 grams but have at least 3 grams, we employ exact matching to filter out contaminated web pages.
:::

为避免基准污染,我们遵循 Guo et al. (2024),过滤掉包含 GSM8K(Cobbe et al., 2021)、MATH(Hendrycks et al., 2021)等英语数学基准和 CMATH(Wei et al., 2023)、AGIEval(Zhong et al., 2023)等中文基准的问题或答案的网页。过滤标准如下:任何文本片段中,若包含与评测基准任一子串完全匹配的 10-gram 字符串,则从我们的数学训练语料库中移除;对于不足 10 gram 但至少有 3 gram 的基准文本,则采用精确匹配来过滤受污染的网页。

### 2.2 验证 DeepSeekMath 语料库的质量(Validating the Quality of the DeepSeekMath Corpus)

::: en
We run pre-training experiments to investigate how the DeepSeekMath Corpus is compared with the recently released math-training corpora: • MathPile (Wang et al., 2023c): a multi-source corpus (8.9B tokens) aggregated from textbooks, Wikipedia, ProofWiki, CommonCrawl, StackExchange, and arXiv, with the majority (over 85%) sourced from arXiv; • OpenWebMath (Paster et al., 2023): CommonCrawl data filtered for mathematical content, totaling 13.6B tokens; • Proof-Pile-2 (Azerbayev et al., 2023): a mathematical corpus consisting of OpenWeb- Math, AlgebraicStack (10.3B tokens of mathematical code), and arXiv papers (28.0B tokens). When experimenting on Proof-Pile-2, we follow Azerbayev et al. (2023) to use an arXiv:Web:Code ratio of 2:4:1.
:::

我们开展预训练实验,考察 DeepSeekMath 语料库与新近发布的各数学训练语料库相比表现如何: • MathPile(Wang et al., 2023c):多来源语料库(8.9B 词元),聚合自教科书、Wikipedia、ProofWiki、CommonCrawl、StackExchange 与 arXiv,其中大部分(超过 85%)来自 arXiv; • OpenWebMath(Paster et al., 2023):经数学内容过滤的 CommonCrawl 数据,总计 13.6B 词元; • Proof-Pile-2(Azerbayev et al., 2023):由 OpenWebMath、AlgebraicStack(10.3B 词元的数学代码)与 arXiv 论文(28.0B 词元)构成的数学语料库。在 Proof-Pile-2 上实验时,我们遵循 Azerbayev et al. (2023) 采用 arXiv:Web:Code = 2:4:1 的比例。

### 2.2.1 训练设置(Training Setting)

::: en
We apply math training to a general pre-trained language model with 1.3B parameters, which shares the same framework as the DeepSeek LLMs (DeepSeek-AI, 2024), denoted as DeepSeek- LLM 1.3B. We separately train a model on each mathematical corpus for 150B tokens. All experiments are conducted using the efficient and light-weight HAI-LLM (High-flyer, 2023) training framework. Following the training practice of DeepSeek LLMs, we use the AdamW optimizer (Loshchilov and Hutter, 2017) with $\beta_1 = 0.9$, $\beta_2 = 0.95$, and weight_decay = 0.1, along with a multi-step learning rate schedule where the learning rate reaches the peak after 2,000 warmup steps, decreases to its 31.6% after 80% of the training process, and further decreases to 10.0% of the peak after 90% of the training process. We set the maximum value of learning rate to 5.3e-4, and use a batch size of 4M tokens with a 4K context length.
:::

我们在一个 1.3B 参数、与 DeepSeek LLM(DeepSeek-AI, 2024)同一框架的通用预训练语言模型上做数学训练,记为 DeepSeek-LLM 1.3B。我们在每个数学语料库上分别训练一个模型,训练量 150B 词元。所有实验均使用高效轻量的 HAI-LLM(High-flyer, 2023)训练框架。遵循 DeepSeek LLM 的训练实践,我们使用 AdamW 优化器(Loshchilov and Hutter, 2017),$\beta_1 = 0.9$、$\beta_2 = 0.95$、weight_decay $= 0.1$,学习率采用多步调度:经 2,000 步 warmup 后达到峰值,训练进行到 80% 时降至峰值的 31.6%,进行到 90% 时进一步降至峰值的 10.0%。学习率最大值设为 5.3e-4,batch size 为 4M 词元,上下文长度 4K。

::: en
Table 1 | Performance of DeepSeek-LLM 1.3B trained on different mathematical corpora, evaluated using few-shot chain-of-thought prompting. Corpus sizes are calculated using our tokenizer with a vocabulary size of 100K.
:::

**表 1**:在不同数学语料库上训练的 DeepSeek-LLM 1.3B 的性能,使用 few-shot 思维链提示评测。语料库规模以我们词表规模为 100K 的分词器计算。

### 2.2.2 评测结果(Evaluation Results)

::: en
The DeepSeekMath Corpus is of high quality, covers multilingual mathematical content, and is the largest in size.
:::

DeepSeekMath 语料库质量高、覆盖多语言数学内容,并且规模最大。

::: en
• High-quality: We evaluate downstream performance on 8 mathematical benchmarks using few-shot chain-of-thought prompting Wei et al. (2022). As shown in Table 1, there is a clear performance lead of the model trained on the DeepSeekMath Corpus. Figure 3 shows that the model trained on the DeepSeekMath Corpus demonstrates better performance than Proof-Pile-2 at 50B tokens (1 full epoch of Proof-Pile-2), indicating the average quality of DeepSeekMath Corpus is higher.
:::

• **高质量**:我们用 few-shot 思维链提示 Wei et al. (2022) 在 8 个数学基准上评测下游性能。如表 1 所示,在 DeepSeekMath 语料库上训练的模型性能明显领先。图 3 显示,在 DeepSeekMath 语料库上训练的模型比训练到 50B 词元(即 Proof-Pile-2 完整 1 个 epoch)时的 Proof-Pile-2 表现更好,说明 DeepSeekMath 语料库的平均质量更高。

::: en
• Multilingual: The DeepSeekMath Corpus encompasses data in multiple languages, predominantly featuring English and Chinese as the two most represented languages. As shown in Table 1, training on the DeepSeekMath Corpus enhances mathematical reasoning performance in both English and Chinese. In contrast, existing mathematical corpora, which are primarily English-centric, show limited improvement and may even hinder performance in Chinese mathematical reasoning. • Large-scale: The DeepSeekMath Corpus is several times larger than existing mathematical corpora. As depicted in Figure 3, DeepSeek-LLM 1.3B, when trained on the DeepSeekMath Corpus, shows a steeper learning curve along with more lasting improvements. In contrast, the baseline corpora are much smaller, and have already been repeated multiple rounds during training, with the resulting model performance quickly reaching a plateau.
:::

• **多语言**:DeepSeekMath 语料库包含多种语言的数据,以英语和中文两种语言为主。如表 1 所示,在 DeepSeekMath 语料库上训练能同时提升英语和中文的数学推理性能;相比之下,现有数学语料库以英语为中心,改进有限,甚至可能妨碍中文数学推理性能。 • **大规模**:DeepSeekMath 语料库比现有数学语料库大数倍。如图 3 所示,在 DeepSeekMath 语料库上训练的 DeepSeek-LLM 1.3B 学习曲线更陡、提升更持久;相比之下,作为基线的语料库小得多,训练中已被重复多轮,所得模型性能很快进入平台期。

### 2.3 训练与评测 DeepSeekMath-Base 7B(Training and Evaluating DeepSeekMath-Base 7B)

::: en
In this section, we introduce DeepSeekMath-Base 7B, a base model with strong reasoning abilities, especially in mathematics. Our model is initialized with DeepSeek-Coder-Base-v1.5 7B (Guo et al., 2024) and trained for 500B tokens. The distribution of the data is as follows: 56% is from the DeepSeekMath Corpus, 4% from AlgebraicStack, 10% from arXiv, 20% is Github code, and the remaining 10% is natural language data from Common Crawl in both English and Chinese. We mainly adopt the training setting specified in Section 2.2.1, except that we set the maximum value of the learning rate to 4.2e-4 and use a batch size of 10M tokens.
:::

本节介绍 DeepSeekMath-Base 7B,一个推理能力很强的基础模型,尤其在数学上。模型以 DeepSeek-Coder-Base-v1.5 7B(Guo et al., 2024)初始化,训练 500B 词元,数据分布如下:56% 来自 DeepSeekMath 语料库,4% 来自 AlgebraicStack,10% 来自 arXiv,20% 为 Github 代码,其余 10% 为来自 Common Crawl 的英语与中文自然语言数据。训练设置主要沿用 2.2.1 节的规定,不同之处是学习率最大值设为 4.2e-4,batch size 为 10M 词元。

::: en
We conduct a comprehensive assessment of the mathematical capabilities of DeepSeekMath- Base 7B, focusing on its ability to produce self-contained mathematical solutions without relying on external tools, solve mathematical problems using tools, and conduct formal theorem proving. Beyond mathematics, we also provide a more general profile of the base model, including its performance of natural language understanding, reasoning, and programming skills.
:::

我们对 DeepSeekMath-Base 7B 的数学能力做全面评估,重点关注:不依赖外部工具产出自包含数学解答的能力、使用工具求解数学问题的能力,以及进行形式化定理证明。除数学之外,我们还给出基础模型更全面的画像,包括其自然语言理解、推理与编程技能的表现。

::: en
Mathematical Problem Solving with Step-by-Step Reasoning We evaluate DeepSeekMath- Base’s performance of solving mathematical problems using few-shot chain-of-thought prompting (Wei et al., 2022), across eight benchmarks in English and Chinese. These benchmarks encompass quantitative reasoning (e.g., GSM8K (Cobbe et al., 2021), MATH (Hendrycks et al., 2021), and CMATH (Wei et al., 2023)) and multiple-choice problems (e.g., MMLU-STEM (Hendrycks et al., 2020) and Gaokao-MathQA (Zhong et al., 2023)), covering diverse fields of mathematics from elementary to college-level complexity.
:::

**逐步推理的数学解题** 我们用 few-shot 思维链提示(Wei et al., 2022)评测 DeepSeekMath-Base 在英语与中文八个基准上的数学解题表现。这些基准既涵盖定量推理(如 GSM8K(Cobbe et al., 2021)、MATH(Hendrycks et al., 2021)、CMATH(Wei et al., 2023)),也涵盖多选题(如 MMLU-STEM(Hendrycks et al., 2020)与 Gaokao-MathQA(Zhong et al., 2023)),覆盖从小学到大学难度的多个数学领域。

::: en
As shown in Table 2, DeepSeekMath-Base 7B leads in performance across all eight benchmarks among the open-source base models (including the widely-used general model Mistral 7B (Jiang et al., 2023) and the recently released Llemma 34B (Azerbayev et al., 2023) which underwent math training on Proof-Pile-2 (Azerbayev et al., 2023)). Notably, on the competitionlevel MATH dataset, DeepSeekMath-Base surpasses existing open-source base models by over 10% absolute, and outperforms Minerva 540B (Lewkowycz et al., 2022a), a closed-source base model 77 times larger which builds on PaLM (Lewkowycz et al., 2022b) and is further trained on mathematical texts.
:::

如表 2 所示,在全部八个基准上,DeepSeekMath-Base 7B 在开源基础模型(包括广泛使用的通用模型 Mistral 7B(Jiang et al., 2023)与新近发布、在 Proof-Pile-2(Azerbayev et al., 2023)上做过数学训练的 Llemma 34B(Azerbayev et al., 2023))中全面领先。值得注意的是,在竞赛级 MATH 数据集上,DeepSeekMath-Base 以超过 10 个百分点的绝对优势超越现有开源基础模型,并优于 Minerva 540B(Lewkowycz et al., 2022a)——一个规模大 77 倍、构建于 PaLM(Lewkowycz et al., 2022b)之上并进一步用数学文本训练的闭源基础模型。

::: en
Table 2 | Comparisons between DeepSeekMath-Base 7B and strong base models on English and Chinese mathematical benchmarks. Models are evaluated with chain-of-thought prompting. Minerva results are quoted from Lewkowycz et al. (2022a).
:::

**表 2**:DeepSeekMath-Base 7B 与强大基础模型在英语与中文数学基准上的比较。模型用思维链提示评测。Minerva 结果引自 Lewkowycz et al. (2022a)。

::: en
Mathematical Problem Solving with Tool Use We evaluate program-aided mathematical reasoning on GSM8K and MATH using few-shot program-of-thought prompting (Chen et al., 2022; Gao et al., 2023). Models are prompted to solve each problem by writing a Python program where libraries such as math and sympy can be utilized for intricate computations. The execution result of the program is evaluated as the answer. As shown in Table 3, DeepSeekMath-Base 7B outperforms the prior state-of-the-art Llemma 34B.
:::

**使用工具的数学解题** 我们用 few-shot 程序思维提示(Chen et al., 2022; Gao et al., 2023)在 GSM8K 与 MATH 上评测程序辅助(program-aided)的数学推理。模型被提示通过编写 Python 程序来求解每个问题,其中 math、sympy 等库可用于复杂计算;程序的执行结果即被当作答案评测。如表 3 所示,DeepSeekMath-Base 7B 超越了此前最先进的 Llemma 34B。

::: en
Table 3 | Few-shot evaluation of base models' ability to solve mathematical problems using tools and the ability to conduct informal-to-formal theorem proving in Isabelle.
:::

**表 3**:基础模型使用工具求解数学问题与在 Isabelle 中进行非形式化到形式化定理证明能力的 few-shot 评测。

::: en
Formal Mathematics Formal proof automation is beneficial to ensure the accuracy and reliability of mathematical proofs and enhance efficiency, with increasing attention in recent years. We evaluate DeepSeekMath-Base 7B on the task of informal-to-formal proving from (Jiang et al., 2022) which is to generate a formal proof based on an informal statement, a formal counterpart of the statement, and an informal proof. We evaluate on miniF2F (Zheng et al., 2021), a benchmark for formal Olympiad-level mathematics, and generate a formal proof in Isabelle for each problem with few-shot prompting. Following Jiang et al. (2022), we leverage models to generate proof sketches, and execute the off-the-shelf automated prover Sledgehammer (Paulson, 2010) to fill in the missing details. As shown in Table 3, DeepSeekMath-Base 7B demonstrates strong performance in proof autoformalization.
:::

**形式化数学** 形式化证明自动化有助于保证数学证明的准确性与可靠性并提升效率,近年受到的关注与日俱增。我们在(Jiang et al., 2022)提出的非形式化到形式化证明任务上评测 DeepSeekMath-Base 7B,该任务要求基于一个非形式化陈述、该陈述的形式化对应以及一个非形式化证明来生成形式化证明。我们在 miniF2F(Zheng et al., 2021)——一个面向奥赛级形式化数学的基准——上评测,用 few-shot 提示为每个问题生成 Isabelle 形式化证明。遵循 Jiang et al. (2022),我们让模型生成证明梗概(proof sketch),再运行现成的自动证明器 Sledgehammer(Paulson, 2010)补全缺失细节。如表 3 所示,DeepSeekMath-Base 7B 在证明自动形式化上表现强劲。

::: en
Table 4 | Evaluation on natural language understanding, reasoning, and code benchmarks. DeepSeek-Coder-Base-v1.5† is the checkpoint right before learning rate decay, which is used to train DeepSeekMath-Base. On MMLU and BBH, we use few-shot chain-of-thought prompting. On HumanEval and MBPP, we evaluate model performance under the zero-shot setting and a few-shot setting, respectively.
:::

**表 4**:自然语言理解、推理与代码基准评测。DeepSeek-Coder-Base-v1.5† 是学习率衰减之前、用于训练 DeepSeekMath-Base 的那个检查点。MMLU 与 BBH 使用 few-shot 思维链提示;HumanEval 与 MBPP 分别在 zero-shot 与 few-shot 设定下评测模型性能。

::: en
Natural Language Understanding, Reasoning, and Code We evaluate model performance of natural language understanding on MMLU (Hendrycks et al., 2020), reasoning on BBH (Suzgun et al., 2022), and coding capabilities on HumanEval (Chen et al., 2021) and MBPP (Austin et al., 2021). As shown in Table 4, DeepSeekMath-Base 7B exhibits significant enhancements in performance on MMLU and BBH over its precursor, DeepSeek-Coder-Base-v1.5 (Guo et al., 2024), illustrating the positive impact of math training on language understanding and reasoning. Additionally, by including code tokens for continual training, DeepSeekMath-Base 7B effectively maintains the performance of DeepSeek-Coder-Base-v1.5 on the two coding benchmarks. Overall, DeepSeekMath-Base 7B significantly outperforms the general model Mistral 7B (Jiang et al., 2023) on the three reasoning and coding benchmarks.
:::

**自然语言理解、推理与代码** 我们在 MMLU(Hendrycks et al., 2020)上评测自然语言理解、在 BBH(Suzgun et al., 2022)上评测推理、在 HumanEval(Chen et al., 2021)与 MBPP(Austin et al., 2021)上评测代码能力。如表 4 所示,DeepSeekMath-Base 7B 在 MMLU 与 BBH 上的性能相比其前身 DeepSeek-Coder-Base-v1.5(Guo et al., 2024)显著提升,说明数学训练对语言理解与推理有积极影响。此外,通过在继续训练中纳入代码词元,DeepSeekMath-Base 7B 有效地保持了 DeepSeek-Coder-Base-v1.5 在两个代码基准上的性能。总体而言,DeepSeekMath-Base 7B 在三个推理与代码基准上显著优于通用模型 Mistral 7B(Jiang et al., 2023)。

### 3 有监督微调(Supervised Fine-Tuning)

### 3.1 SFT 数据整理(SFT Data Curation)

::: en
We construct a mathematical instruction-tuning dataset covering English and Chinese problems from different mathematical fields and of varying complexity levels: problems are paired with solutions in chain-of-thought (CoT) (Wei et al., 2022), program-of-thought (PoT) (Chen et al., 2022; Gao et al., 2023), and tool-integrated reasoning format (Gou et al., 2023). The total number of training examples is 776K.
:::

我们构建了一个数学指令微调数据集,覆盖来自不同数学领域、不同复杂度级别的英语与中文问题:问题配有思维链(CoT)(Wei et al., 2022)、程序思维(PoT)(Chen et al., 2022; Gao et al., 2023)与工具集成推理格式(Gou et al., 2023)的解答。训练样本总数为 776K。

::: en
• English mathematical datasets: We annotate GSM8K and MATH problems with toolintegrated solutions, and adopt a subset of MathInstruct (Yue et al., 2023) along with the training set of Lila-OOD (Mishra et al., 2022) where problems are solved with CoT or PoT. Our English collection covers diverse fields of mathematics, e.g., algebra, probability, number theory, calculus, and geometry. • Chinese mathematical datasets: We collect Chinese K-12 mathematical problems spanning 76 sub-topics such as linear equations, with solutions annotated in both CoT and toolintegrated reasoning format.
:::

• **英语数学数据集**:我们为 GSM8K 与 MATH 问题标注了工具集成解答,并采用 MathInstruct(Yue et al., 2023)的一个子集与 Lila-OOD(Mishra et al., 2022)的训练集,其中问题以 CoT 或 PoT 求解。我们的英语合集覆盖代数、概率、数论、微积分、几何等多样数学领域。 • **中文数学数据集**:我们收集了涵盖线性方程等 76 个子主题的中文 K-12 数学问题,解答同时以 CoT 与工具集成推理格式标注。

### 3.2 训练与评测 DeepSeekMath-Instruct 7B(Training and Evaluating DeepSeekMath-Instruct 7B)

::: en
In this section, we introduce DeepSeekMath-Instruct 7B which undergoes mathematical instruction tuning based on DeepSeekMath-Base. Training examples are randomly concatenated until reaching a maximum context length of 4K tokens. We train the model for 500 steps with a batch size of 256 and a constant learning rate of 5e-5.
:::

本节介绍基于 DeepSeekMath-Base 进行数学指令微调得到的 DeepSeekMath-Instruct 7B。训练样本被随机拼接,直至达到 4K 词元的最大上下文长度。模型训练 500 步,batch size 为 256,恒定学习率 5e-5。

::: en
We evaluate models’ mathematical performance both without and with tool use, on 4 quantitative reasoning benchmarks in English and Chinese. We benchmark our model against the leading models of the time: • Closed-source models include: (1) the GPT family among which GPT-4 (OpenAI, 2023) and GPT-4 Code Interpreter 2 are the most capable ones, (2) Gemini Ultra and Pro (Anil et al., 2023), (3) Inflection-2 (Inflection AI, 2023), (4) Grok-1 3, as well as models recently released by Chinese companies including (5) Baichuan-3 4, (6) the latest GLM-4 5 from the GLM family (Du et al., 2022). These models are for general purposes, most of which have undergone a series of alignment procedures. • Open-source models include: general models like (1) DeepSeek-LLM-Chat 67B (DeepSeek- AI, 2024), (2) Qwen 72B (Bai et al., 2023), (3) SeaLLM-v2 7B (Nguyen et al., 2023), and (4) ChatGLM3 6B (ChatGLM3 Team, 2023), as well as models with enhancements in mathematics including (5) InternLM2-Math 20B 6 which builds on InternLM2 and underwent math training followed by instruction tuning, (6) Math-Shepherd-Mistral 7B which applys PPO training (Schulman et al., 2017) to Mistral 7B (Jiang et al., 2023) with a process-supervised reward model, (7) the WizardMath series (Luo et al., 2023) which improves mathematical reasoning in Mistral 7B and Llama-2 70B (Touvron et al., 2023) using evolve-instruct (i.e., a version of instruction tuning that uses AI-evolved instructions) and PPO training with training problems primarily sourced from GSM8K and MATH, (8) MetaMath 70B (Yu et al., 2023) which is Llama-2 70B fine-tuned on an augmented version of GSM8K and MATH, (9) ToRA 34B Gou et al. (2023) which is CodeLlama 34B fine-tuned to do tool-integrated mathematical reasoning, (10) MAmmoTH 70B (Yue et al., 2023) which is Llama-2 70B instruction-tuned on MathInstruct.
:::

我们在 4 个英语与中文定量推理基准上评测模型不带工具与带工具的数学性能。我们将模型与当时领先的模型对比: • **闭源模型**包括:(1) GPT 家族,其中最强者为 GPT-4(OpenAI, 2023)与 GPT-4 Code Interpreter(脚注 2);(2) Gemini Ultra 与 Pro(Anil et al., 2023);(3) Inflection-2(Inflection AI, 2023);(4) Grok-1(脚注 3);以及中国公司新近发布的模型,包括(5) Baichuan-3(脚注 4);(6) GLM 家族最新的 GLM-4(脚注 5)(Du et al., 2022)。这些模型均为通用用途,大多经过一系列对齐(alignment)流程。 • **开源模型**包括:通用模型,如(1) DeepSeek-LLM-Chat 67B(DeepSeek-AI, 2024);(2) Qwen 72B(Bai et al., 2023);(3) SeaLLM-v2 7B(Nguyen et al., 2023);(4) ChatGLM3 6B(ChatGLM3 Team, 2023);以及数学增强模型,如(5) InternLM2-Math 20B(脚注 6)——基于 InternLM2 构建,经数学训练后再指令微调;(6) Math-Shepherd-Mistral 7B——用过程监督奖励模型对 Mistral 7B(Jiang et al., 2023)做 PPO 训练(Schulman et al., 2017);(7) WizardMath 系列(Luo et al., 2023)——用 evolve-instruct(即使用 AI 演化指令的指令微调版本)与 PPO 训练改进 Mistral 7B 和 Llama-2 70B(Touvron et al., 2023)的数学推理,训练问题主要来自 GSM8K 与 MATH;(8) MetaMath 70B(Yu et al., 2023)——Llama-2 70B 在 GSM8K 与 MATH 增强版本上微调;(9) ToRA 34B(Gou et al., 2023)——CodeLlama 34B 微调后做工具集成数学推理;(10) MAmmoTH 70B(Yue et al., 2023)——Llama-2 70B 在 MathInstruct 上指令微调。

::: en
As shown in Table 5, under the evaluation setting where tool use is disallowed, DeepSeekMath- Instruct 7B demonstrates strong performance of step-by-step reasoning. Notably, on the competition-level MATH dataset, our model surpasses all open-source models and the majority of proprietary models (e.g., Inflection-2 and Gemini Pro) by at least 9% absolute. This is true even for models that are substantially larger (e.g., Qwen 72B) or have been specifically enhanced through math-focused reinforcement learning (e.g., WizardMath-v1.1 7B). While DeepSeekMath-Instruct rivals the Chinese proprietary models GLM-4 and Baichuan-3 on MATH, it still underperforms GPT-4 and Gemini Ultra.
:::

如表 5 所示,在禁止使用工具的评测设定下,DeepSeekMath-Instruct 7B 展现出强劲的逐步推理性能。值得注意的是,在竞赛级 MATH 数据集上,我们的模型以至少 9 个百分点的绝对优势超越所有开源模型与大多数专有模型(如 Inflection-2 与 Gemini Pro)——即便对那些规模大得多的模型(如 Qwen 72B)或经数学强化学习专门增强的模型(如 WizardMath-v1.1 7B)也是如此。DeepSeekMath-Instruct 在 MATH 上可与中文专有模型 GLM-4、Baichuan-3 比肩,但仍不及 GPT-4 与 Gemini Ultra。

::: en
Under the evaluation setting where models are allowed to integrate natural language reasoning and program-based tool use for problem solving, DeepSeekMath-Instruct 7B approaches an accuracy of 60% on MATH, surpassing all existing open-source models. On the other benchmarks, our model is competitive with DeepSeek-LLM-Chat 67B, the prior state-of-the-art that is 10 times larger.
:::

在允许模型整合自然语言推理与基于程序的工具使用来解题的评测设定下,DeepSeekMath-Instruct 7B 在 MATH 上逼近 60% 的准确率,超越所有现有开源模型。在其他基准上,我们的模型与比它大 10 倍的此前最先进模型 DeepSeek-LLM-Chat 67B 相当。

### 4 强化学习(Reinforcement Learning)

### 4.1 组相对策略优化(Group Relative Policy Optimization)

::: en
Reinforcement learning (RL) has been proven to be effective in further improving the mathematical reasoning ability of LLMs after the Supervised Fine-Tuning (SFT) stage (Luo et al., 2023; Wang et al., 2023b). In this section, we introduce our efficient and effective RL algorithm, Group Relative Policy Optimization (GRPO).
:::

强化学习(RL)已被证明能在有监督微调(SFT)阶段之后进一步提升 LLM 的数学推理能力(Luo et al., 2023; Wang et al., 2023b)。本节介绍我们高效且有效的 RL 算法——组相对策略优化(Group Relative Policy Optimization,GRPO)。

### 4.1.1 从 PPO 到 GRPO(From PPO to GRPO)

::: en
Proximal Policy Optimization (PPO) (Schulman et al., 2017) is an actor-critic RL algorithm that is widely used in the RL fine-tuning stage of LLMs (Ouyang et al., 2022). In particular, it optimizes LLMs by maximizing the following surrogate objective: $$J_{PPO}(\theta) = \mathbb{E}[q \sim P(Q),\; o \sim \pi_{\theta_{old}}(O|q)]\; \frac{1}{|o|} \sum_{t=1}^{|o|} \min\left[ \frac{\pi_\theta(o_t|q,\, o_{<t})}{\pi_{\theta_{old}}(o_t|q,\, o_{<t})} A_t,\; \text{clip}\left(\frac{\pi_\theta(o_t|q,\, o_{<t})}{\pi_{\theta_{old}}(o_t|q,\, o_{<t})},\; 1-\varepsilon,\; 1+\varepsilon\right) A_t \right] \qquad (1)$$ where $\pi_\theta$ and $\pi_{\theta_{old}}$ are the current and old policy models, and $q$, $o$ are questions and outputs sampled from the question dataset and the old policy $\pi_{\theta_{old}}$, respectively. $\varepsilon$ is a clipping-related hyper-parameter introduced in PPO for stabilizing training. $A_t$ is the advantage, which is computed by applying Generalized Advantage Estimation (GAE) (Schulman et al., 2015), based on the rewards $\{r_{\ge t}\}$ and a learned value function $V_\psi$. Thus, in PPO, a value function needs to be trained alongside the policy model, and to mitigate over-optimization of the reward model, the standard approach is to add a per-token KL penalty from a reference model in the reward at each token (Ouyang et al., 2022), i.e., $$r_t = r_\varphi(q,\, o_{\le t}) - \beta \log \frac{\pi_\theta(o_t|q,\, o_{<t})}{\pi_{ref}(o_t|q,\, o_{<t})} \qquad (2)$$ where $r_\varphi$ is the reward model, $\pi_{ref}$ is the reference model, which is usually the initial SFT model, and $\beta$ is the coefficient of the KL penalty.
:::

近端策略优化(Proximal Policy Optimization,PPO)(Schulman et al., 2017)是一种 actor-critic 强化学习算法,广泛用于 LLM 的 RL 微调阶段(Ouyang et al., 2022)。具体而言,它通过最大化如下替代(surrogate)目标来优化 LLM:$$J_{PPO}(\theta) = \mathbb{E}[q \sim P(Q),\; o \sim \pi_{\theta_{old}}(O|q)]\; \frac{1}{|o|} \sum_{t=1}^{|o|} \min\left[ \frac{\pi_\theta(o_t|q,\, o_{<t})}{\pi_{\theta_{old}}(o_t|q,\, o_{<t})} A_t,\; \text{clip}\left(\frac{\pi_\theta(o_t|q,\, o_{<t})}{\pi_{\theta_{old}}(o_t|q,\, o_{<t})},\; 1-\varepsilon,\; 1+\varepsilon\right) A_t \right] \qquad (1)$$ 其中 $\pi_\theta$ 与 $\pi_{\theta_{old}}$ 分别是当前与旧的策略模型,$q$、$o$ 分别是从问题数据集和旧策略 $\pi_{\theta_{old}}$ 采样出的问题与输出。$\varepsilon$ 是 PPO 中为稳定训练而引入的与裁剪(clip)相关的超参数。$A_t$ 是优势(advantage),由广义优势估计(Generalized Advantage Estimation,GAE)(Schulman et al., 2015)基于奖励 $\{r_{\ge t}\}$ 和一个学到的价值函数 $V_\psi$ 计算得到。因此在 PPO 中,价值函数需要与策略模型一同训练;而为了缓解奖励模型的过度优化,标准做法是在每个词元处把来自参考模型的逐词元 KL 惩罚加进奖励(Ouyang et al., 2022),即:$$r_t = r_\varphi(q,\, o_{\le t}) - \beta \log \frac{\pi_\theta(o_t|q,\, o_{<t})}{\pi_{ref}(o_t|q,\, o_{<t})} \qquad (2)$$ 其中 $r_\varphi$ 是奖励模型,$\pi_{ref}$ 是参考模型(通常是初始的 SFT 模型),$\beta$ 是 KL 惩罚系数。

::: en
Figure 4 | Demonstration of PPO and our GRPO. GRPO foregoes the value model, instead estimating the baseline from group scores, significantly reducing training resources.
:::

**图 4**:PPO 与我们的 GRPO 的示意图。GRPO 舍弃价值模型,改由组分数估计基线,显著减少训练资源。

::: en
Table 5 | Performance of Open- and Closed-Source models with both Chain-of-Thought and Tool-Integrated Reasoning on English and Chinese Benchmarks. Scores in gray denote majority votes with 32 candidates; The others are Top1 scores. DeepSeekMath-RL 7B beats all open-source models from 7B to 70B, as well as the majority of closed-source models. Although DeepSeekMath-RL 7B is only further trained on chain-of-thought-format instruction tuning data of GSM8K and MATH, it improves over DeepSeekMath-Instruct 7B on all benchmarks.
:::

**表 5**:开源与闭源模型在英语与中文基准上使用思维链与工具集成推理的性能。灰色分数表示 32 个候选的多数投票(majority votes);其余为 Top1 分数。DeepSeekMath-RL 7B 击败了从 7B 到 70B 的所有开源模型以及大多数闭源模型。尽管 DeepSeekMath-RL 7B 仅在 GSM8K 与 MATH 的思维链格式指令微调数据上继续训练,它却在所有基准上都超过了 DeepSeekMath-Instruct 7B。

::: en
As the value function employed in PPO is typically another model of comparable size as the policy model, it brings a substantial memory and computational burden. Additionally, during RL training, the value function is treated as a baseline in the calculation of the advantage for variance reduction. While in the LLM context, usually only the last token is assigned a reward score by the reward model, which may complicate the training of a value function that is accurate at each token. To address this, as shown in Figure 4, we propose Group Relative Policy Optimization (GRPO), which obviates the need for additional value function approximation as in PPO, and instead uses the average reward of multiple sampled outputs, produced in response to the same question, as the baseline. More specifically, for each question $q$, GRPO samples a group of outputs $\{o_1, o_2, \cdots, o_G\}$ from the old policy $\pi_{\theta_{old}}$ and then optimizes the policy model by maximizing the following objective: $$\begin{aligned} \mathbb{J}_{GRPO}(\theta) = {} & \mathbb{E}[q \sim P(Q),\; \{o_i\}_{i=1}^{G} \sim \pi_{\theta_{old}}(O|q)] \\ & \frac{1}{G} \sum_{i=1}^{G} \frac{1}{|o_i|} \sum_{t=1}^{|o_i|} \Big\{ \min\Big[ \frac{\pi_\theta(o_{i,t}|q, o_{i,<t})}{\pi_{\theta_{old}}(o_{i,t}|q,\, o_{i,<t})} \hat{A}_{i,t}, \\ & \qquad \text{clip}\Big( \frac{\pi_\theta(o_{i,t}|q, o_{i,<t})}{\pi_{\theta_{old}}(o_{i,t}|q,\, o_{i,<t})}, 1-\varepsilon, 1+\varepsilon \Big) \hat{A}_{i,t} \Big] - \beta\, \mathbb{D}_{KL}\left[ \pi_\theta \| \pi_{ref} \right] \Big\} \qquad (3) \end{aligned}$$ where $\varepsilon$ and $\beta$ are hyper-parameters, and $\hat{A}_{i,t}$ is the advantage calculated based on relative rewards of the outputs inside each group only, which will be detailed in the following subsections. The group relative way that GRPO leverages to calculate the advantages, aligns well with the comparative nature of rewards models, as reward models are typically trained on datasets of comparisons between outputs on the same question. Also note that, instead of adding KL penalty in the reward, GRPO regularizes by directly adding the KL divergence between the trained policy and the reference policy to the loss, avoiding complicating the calculation of $\hat{A}_{i,t}$.
:::

PPO 中使用的价值函数通常是与策略模型规模相当的另一个模型,这带来可观的内存与计算负担。此外,RL 训练中,价值函数作为基线参与优势计算以降低方差;而在 LLM 场景下,通常只有最后一个词元由奖励模型打分,这使得训练一个在每个词元上都准确的价值函数颇为困难。为解决这一问题,如图 4 所示,我们提出组相对策略优化(GRPO):它免去了 PPO 那样的额外价值函数近似,改用针对同一问题采样的多个输出的平均奖励作为基线。更具体地,对每个问题 $q$,GRPO 从旧策略 $\pi_{\theta_{old}}$ 采样一组输出 $\{o_1, o_2, \cdots, o_G\}$,然后通过最大化如下目标来优化策略模型:$$\begin{aligned} \mathbb{J}_{GRPO}(\theta) = {} & \mathbb{E}[q \sim P(Q),\; \{o_i\}_{i=1}^{G} \sim \pi_{\theta_{old}}(O|q)] \\ & \frac{1}{G} \sum_{i=1}^{G} \frac{1}{|o_i|} \sum_{t=1}^{|o_i|} \Big\{ \min\Big[ \frac{\pi_\theta(o_{i,t}|q, o_{i,<t})}{\pi_{\theta_{old}}(o_{i,t}|q,\, o_{i,<t})} \hat{A}_{i,t}, \\ & \qquad \text{clip}\Big( \frac{\pi_\theta(o_{i,t}|q, o_{i,<t})}{\pi_{\theta_{old}}(o_{i,t}|q,\, o_{i,<t})}, 1-\varepsilon, 1+\varepsilon \Big) \hat{A}_{i,t} \Big] - \beta\, \mathbb{D}_{KL}\left[ \pi_\theta \| \pi_{ref} \right] \Big\} \qquad (3) \end{aligned}$$ 其中 $\varepsilon$、$\beta$ 是超参数,$\hat{A}_{i,t}$ 是仅根据组内输出的相对奖励计算出的优势,具体将在下面小节详述。GRPO 这种按组相对方式计算优势的做法,与奖励模型的成对比较本性高度契合——奖励模型通常就是在同一问题的不同输出之间的比较数据集上训练的。另请注意,GRPO 不再把 KL 惩罚加进奖励,而是直接把训练策略与参考策略之间的 KL 散度加到损失里做正则,避免使 $\hat{A}_{i,t}$ 的计算复杂化。

::: en
Algorithm 1 Iterative Group Relative Policy Optimization. Input: initial policy model $\pi_{\theta_{init}}$; reward models $r_\varphi$; task prompts $\mathcal{D}$; hyperparameters $\varepsilon$, $\beta$, $\mu$. 1: policy model $\pi_\theta \leftarrow \pi_{\theta_{init}}$ 2: for iteration = 1, ..., I do 3: reference model $\pi_{ref} \leftarrow \pi_\theta$ 4: for step = 1, ..., M do 5: Sample a batch $\mathcal{D}_b$ from $\mathcal{D}$ 6: Update the old policy model $\pi_{\theta_{old}} \leftarrow \pi_\theta$ 7: Sample $G$ outputs $\{o_i\}_{i=1}^{G} \sim \pi_{\theta_{old}}(\cdot | q)$ for each question $q \in \mathcal{D}_b$ 8: Compute rewards $\{r_i\}_{i=1}^{G}$ for each sampled output $o_i$ by running $r_\varphi$ 9: Compute $\hat{A}_{i,t}$ for the $t$-th token of $o_i$ through group relative advantage estimation.
:::

**算法 1**:迭代式组相对策略优化。输入:初始策略模型 $\pi_{\theta_{init}}$;奖励模型 $r_\varphi$;任务提示 $\mathcal{D}$;超参数 $\varepsilon$、$\beta$、$\mu$。1:策略模型 $\pi_\theta \leftarrow \pi_{\theta_{init}}$;2:for iteration = 1, ..., I do;3:参考模型 $\pi_{ref} \leftarrow \pi_\theta$;4:for step = 1, ..., M do;5:从 $\mathcal{D}$ 中采样一个批次 $\mathcal{D}_b$;6:更新旧策略模型 $\pi_{\theta_{old}} \leftarrow \pi_\theta$;7:对每个问题 $q \in \mathcal{D}_b$,从 $\pi_{\theta_{old}}(\cdot | q)$ 采样 $G$ 个输出 $\{o_i\}_{i=1}^{G}$;8:运行 $r_\varphi$ 为每个采样输出 $o_i$ 计算奖励 $\{r_i\}_{i=1}^{G}$;9:通过组相对优势估计为 $o_i$ 的第 $t$ 个词元计算 $\hat{A}_{i,t}$。

::: en
10: for GRPO iteration = 1, ..., $\mu$ do 11: Update the policy model $\pi_\theta$ by maximizing the GRPO objective (Equation 21) 12: Update $r_\varphi$ through continuous training using a replay mechanism.
:::

10:for GRPO iteration = 1, ..., $\mu$ do;11:通过最大化 GRPO 目标(式 21)更新策略模型 $\pi_\theta$;12:借助回放机制(replay mechanism)持续训练更新 $r_\varphi$。

::: en
Output $\pi_\theta$. And different from the KL penalty term used in (2), we estimate the KL divergence with the following unbiased estimator (Schulman, 2020): $$\mathbb{D}_{KL}\left[ \pi_\theta \| \pi_{ref} \right] = \frac{\pi_{ref}(o_{i,t}|q,\, o_{i,<t})}{\pi_\theta(o_{i,t}|q,\, o_{i,<t})} - \log \frac{\pi_{ref}(o_{i,t}|q,\, o_{i,<t})}{\pi_\theta(o_{i,t}|q,\, o_{i,<t})} - 1 \qquad (4)$$ which is guaranteed to be positive.
:::

算法输出 $\pi_\theta$。与式 (2) 中使用的 KL 惩罚项不同,我们用如下无偏估计量(Schulman, 2020)估计 KL 散度:$$\mathbb{D}_{KL}\left[ \pi_\theta \| \pi_{ref} \right] = \frac{\pi_{ref}(o_{i,t}|q,\, o_{i,<t})}{\pi_\theta(o_{i,t}|q,\, o_{i,<t})} - \log \frac{\pi_{ref}(o_{i,t}|q,\, o_{i,<t})}{\pi_\theta(o_{i,t}|q,\, o_{i,<t})} - 1 \qquad (4)$$ 该估计量保证为正。

### 4.1.2 基于 GRPO 的结果监督强化学习(Outcome Supervision RL with GRPO)

::: en
Formally, for each question $q$, a group of outputs $\{o_1, o_2, \cdots, o_G\}$ are sampled from the old policy model $\pi_{\theta_{old}}$. A reward model is then used to score the outputs, yielding $G$ rewards $\mathbf{r} = \{r_1, r_2, \cdots, r_G\}$ correspondingly. Subsequently, these rewards are normalized by subtracting the group average and dividing by the group standard deviation. Outcome supervision provides the normalized reward at the end of each output $o_i$ and sets the advantages $\hat{A}_{i,t}$ of all tokens in the output as the normalized reward, i.e., $\hat{A}_{i,t} = \tilde{r}_i = \frac{r_i - \text{mean}(\mathbf{r})}{\text{std}(\mathbf{r})}$, and then optimizes the policy by maximizing the objective defined in equation (3).
:::

形式化地,对每个问题 $q$,从旧策略模型 $\pi_{\theta_{old}}$ 采样一组输出 $\{o_1, o_2, \cdots, o_G\}$;随后用奖励模型为这些输出打分,相应得到 $G$ 个奖励 $\mathbf{r} = \{r_1, r_2, \cdots, r_G\}$。接着,这些奖励通过减去组均值、除以组标准差做归一化。结果监督(outcome supervision)把归一化后的奖励放在每个输出 $o_i$ 的末尾,并把输出中所有词元的优势 $\hat{A}_{i,t}$ 设为该归一化奖励,即 $\hat{A}_{i,t} = \tilde{r}_i = \frac{r_i - \text{mean}(\mathbf{r})}{\text{std}(\mathbf{r})}$,然后通过最大化式 (3) 定义的目标来优化策略。

### 4.1.3 基于 GRPO 的过程监督强化学习(Process Supervision RL with GRPO)

::: en
Outcome supervision only provides a reward at the end of each output, which may not be sufficient and efficient to supervise the policy in complex mathematical tasks. Following Wang et al. (2023b), we also explore process supervision, which provides a reward at the end of each reasoning step. Formally, given the question $q$ and $G$ sampled outputs $\{o_1, o_2, \cdots, o_G\}$, a process reward model is used to score each step of the outputs, yielding corresponding rewards: $$\mathbf{R} = \{\{r_1^{\text{index}(1)}, \cdots, r_1^{\text{index}(K_1)}\}, \cdots, \{r_G^{\text{index}(1)}, \cdots, r_G^{\text{index}(K_G)}\}\},$$ where $\text{index}(j)$ is the end token index of the $j$-th step, and $K_i$ is the total number of steps in the $i$-th output. We also normalize these rewards with the average and the standard deviation, i.e., $\tilde{r}_i^{\text{index}(j)} = \frac{r_i^{\text{index}(j)} - \text{mean}(\mathbf{R})}{\text{std}(\mathbf{R})}$. Subsequently, the process supervision calculates the advantage of each token as the sum of the normalized rewards from the following steps, i.e., $\hat{A}_{i,t} = \sum_{\text{index}(j) \ge t} \tilde{r}_i^{\text{index}(j)}$, and then optimizes the policy by maximizing the objective defined in equation (3).
:::

结果监督只在每个输出的末尾给一个奖励,在复杂数学任务中,这可能不足以高效地监督策略。遵循 Wang et al. (2023b),我们同样探索过程监督(process supervision)——在每个推理步骤的末尾给出奖励。形式化地,给定问题 $q$ 与 $G$ 个采样输出 $\{o_1, o_2, \cdots, o_G\}$,用过程奖励模型为输出的每一步打分,得到相应的奖励:$$\mathbf{R} = \{\{r_1^{\text{index}(1)}, \cdots, r_1^{\text{index}(K_1)}\}, \cdots, \{r_G^{\text{index}(1)}, \cdots, r_G^{\text{index}(K_G)}\}\},$$ 其中 $\text{index}(j)$ 是第 $j$ 步的结束词元下标,$K_i$ 是第 $i$ 个输出中的总步数。我们同样用均值与标准差对这些奖励做归一化,即 $\tilde{r}_i^{\text{index}(j)} = \frac{r_i^{\text{index}(j)} - \text{mean}(\mathbf{R})}{\text{std}(\mathbf{R})}$。随后,过程监督把每个词元的优势计算为其后各步归一化奖励之和,即 $\hat{A}_{i,t} = \sum_{\text{index}(j) \ge t} \tilde{r}_i^{\text{index}(j)}$,然后通过最大化式 (3) 定义的目标来优化策略。

### 4.1.4 基于 GRPO 的迭代式强化学习(Iterative RL with GRPO)

::: en
As the reinforcement learning training process progresses, the old reward model may not be sufficient to supervise the current policy model. Therefore, we also explore the iterative RL with GRPO. As shown in Algorithm 1, in iterative GRPO, we generate new training sets for the reward model based on the sampling results from the policy model and continually train the old reward model using a replay mechanism that incorporates 10% of historical data. Then, we set the reference model as the policy model, and continually train the policy model with the new reward model.
:::

随着强化学习训练过程的推进,旧奖励模型可能不足以监督当前策略模型。因此,我们还探索了基于 GRPO 的迭代式 RL。如算法 1 所示,在迭代式 GRPO 中,我们基于策略模型的采样结果为奖励模型生成新的训练集,并用引入 10% 历史数据的回放机制持续训练旧奖励模型;然后,把参考模型设为策略模型,用新奖励模型继续训练策略模型。

### 4.2 训练与评测 DeepSeekMath-RL(Training and Evaluating DeepSeekMath-RL)

::: en
We conduct RL based on DeepSeekMath-Instruct 7B. The training data of RL are chain-ofthought-format questions related to GSM8K and MATH from the SFT data, which consists of around 144K questions. We exclude other SFT questions to investigate the impact of RL on benchmarks that lack data throughout the RL phase. We construct the training set of reward models following (Wang et al., 2023b). We train our initial reward model based on the DeepSeekMath-Base 7B with a learning rate of 2e-5. For GRPO, we set the learning rate of the policy model as 1e-6. The KL coefficient is 0.04. For each question, we sample 64 outputs. The max length is set to 1024, and the training batch size is 1024. The policy model only has a single update following each exploration stage. We evaluate DeepSeekMath-RL 7B on benchmarks following DeepSeekMath-Instruct 7B. For DeepSeekMath-RL 7B, GSM8K and MATH with chain-of-thought reasoning can be regarded as in-domain tasks and all the other benchmarks can be regarded as out-of-domain tasks.
:::

我们基于 DeepSeekMath-Instruct 7B 进行 RL。RL 的训练数据是 SFT 数据中与 GSM8K 和 MATH 相关的思维链格式问题,共约 144K 个问题。我们排除其他 SFT 问题,以考察 RL 对整个 RL 阶段都缺乏数据的基准有何影响。我们遵循(Wang et al., 2023b)构建奖励模型的训练集。初始奖励模型基于 DeepSeekMath-Base 7B 训练,学习率为 2e-5。对 GRPO,策略模型学习率设为 1e-6,KL 系数为 0.04;对每个问题采样 64 个输出,最大长度设为 1024,训练 batch size 为 1024;每次探索阶段之后策略模型只做一次更新。我们按 DeepSeekMath-Instruct 7B 的方式在基准上评测 DeepSeekMath-RL 7B。对 DeepSeekMath-RL 7B 而言,带思维链推理的 GSM8K 与 MATH 可视为域内任务,其余所有基准可视为域外任务。

::: en
Table 5 demonstrates the performance of open- and closed-source models with both chainof-thought and tool-integrated reasoning on English and Chinese benchmarks. We find that: 1) DeepSeekMath-RL 7B attains accuracies of 88.2% and 51.7% on GSM8K and MATH, respectively, utilizing chain-of-thought reasoning. This performance surpasses that of all open-source models in the 7B to 70B range, as well as the majority of closed-source models. 2) Crucially, DeepSeekMath-RL 7B is only trained on chain-of-thought-format instruction tuning data of GSM8K and MATH, starting from DeepSeekMath-Instruct 7B. Despite the constrained scope of its training data, it outperforms DeepSeekMath-Instruct 7B across all evaluation metrics, showcasing the effectiveness of reinforcement learning.
:::

表 5 展示了开源与闭源模型在英语与中文基准上使用思维链与工具集成推理的性能。我们发现:1)DeepSeekMath-RL 7B 利用思维链推理,在 GSM8K 与 MATH 上分别取得 88.2% 与 51.7% 的准确率,超越了 7B 到 70B 范围内的所有开源模型以及大多数闭源模型。2)关键是,DeepSeekMath-RL 7B 从 DeepSeekMath-Instruct 7B 出发,仅在 GSM8K 与 MATH 的思维链格式指令微调数据上训练。尽管训练数据范围受限,它在所有评测指标上都优于 DeepSeekMath-Instruct 7B,彰显了强化学习的有效性。

### 5 讨论(Discussion)

::: en
In this section, we will share our findings in pre-training and RL experiments.
:::

本节将分享我们在预训练与 RL 实验中的发现。

### 5.1 预训练中的经验教训(Lessons Learnt in Pre-Training)

::: en
We first share our experience in pre-training. Unless otherwise specified, we will adhere to the training settings outlined in Section 2.2.1. It is worth noting that, when referring to the DeepSeekMath Corpus in this section, we use an 89B-token dataset from the second iteration of the data collection process.
:::

我们先分享预训练方面的经验。除非特别说明,我们将沿用 2.2.1 节所述的训练设置。值得指出,本节提到 DeepSeekMath 语料库时,使用的是来自数据收集过程第二轮迭代的一个 89B 词元数据集。

### 5.1.1 代码训练有益于数学推理(Code Training Benefits Mathematical Reasoning)

::: en
A popular yet unverified hypothesis suggests that code training improves reasoning. We attempt to offer a partial response to this, particularly within the mathematical domain: code training improves models' ability to do mathematical reasoning both with and without tool use.
:::

一个流行但未经证实的假设认为,代码训练能提升推理能力。我们尝试对此给出部分回答,特别是在数学领域:代码训练提升了模型带工具与不带工具做数学推理的能力。

::: en
Table 6 | Investigation of how code affects mathematical reasoning under different training settings. We experiment with DeepSeek-LLM 1.3B, and evaluate its mathematical reasoning performance without and with tool use via few-shot chain-of-thought prompting and few-shot program-of-thought prompting, respectively.
:::

**表 6**:不同训练设置下代码对数学推理影响的考察。实验对象为 DeepSeek-LLM 1.3B,分别用 few-shot 思维链提示与 few-shot 程序思维提示评测其不带工具与带工具的数学推理性能。

::: en
To study how code training affects mathematical reasoning, we experimented with the following two-stage training and one-stage training settings: Two-Stage Training. • Code Training for 400B Tokens →Math Training for 150B Tokens: We train DeepSeek- LLM 1.3B for 400B code tokens followed by 150B math tokens; • General Training for 400B Tokens →Math Training for 150B Tokens: As a control experiment, we also experiment with general tokens (sampled from a large-scale general corpus created by DeepSeek-AI) instead of code tokens in the first stage of training, in an attempt to investigate the advantages of code tokens over general tokens in improving mathematical reasoning.
:::

为研究代码训练如何影响数学推理,我们实验了以下两阶段训练与一阶段训练设置:**两阶段训练** • 400B 词元代码训练 →150B 词元数学训练:我们先以 400B 代码词元训练 DeepSeek-LLM 1.3B,再以 150B 数学词元训练; • 400B 词元通用训练 →150B 词元数学训练:作为对照实验,我们在训练第一阶段用通用词元(采样自 DeepSeek-AI 创建的大规模通用语料库)代替代码词元,试图考察代码词元相对通用词元在提升数学推理上的优势。

::: en
One-Stage Training. • Math Training for 150B Tokens: We train DeepSeek-LLM 1.3B for 150B math tokens; • Training on a mixture of 400B Code Tokens and 150B Math Tokens: Math training following code training degrades coding performance. We investigate whether code tokens, when mixed with math tokens for one-stage training, would still improve mathematical reasoning and also alleviate the problem of catastrophic forgetting.
:::

**一阶段训练** • 150B 词元数学训练:我们以 150B 数学词元训练 DeepSeek-LLM 1.3B; • 400B 代码词元与 150B 数学词元的混合训练:先代码训练再数学训练会损害代码性能,我们考察代码词元与数学词元混合做一阶段训练时,是否仍能提升数学推理,并缓解灾难性遗忘(catastrophic forgetting)问题。

::: en
Results Table 6 and Table 7 demonstrate the downstream performance under different training settings.
:::

**结果** 表 6 与表 7 展示了不同训练设置下的下游性能。

::: en
Code training benefits program-aided mathematical reasoning, both under the two-stage training and one-stage training settings. As shown in Table 6, under the two-stage training setting, code training alone already significantly enhances the ability to solve GSM8K and MATH problems using Python. Math training in the second stage yields further improvements. Interestingly, under the one-stage training setting, mixing code tokens and math tokens effectively mitigates the issue of catastrophic forgetting that arises from two-stage training, and also synergizes coding (Table 7) and program-aided mathematical reasoning (Table 6).
:::

无论在两阶段还是一阶段训练设置下,代码训练都有益于程序辅助的数学推理。如表 6 所示,在两阶段训练设置下,仅代码训练就已显著增强用 Python 求解 GSM8K 与 MATH 问题的能力;第二阶段的数学训练带来进一步提升。有趣的是,在一阶段训练设置下,混合代码词元与数学词元有效缓解了两阶段训练产生的灾难性遗忘问题,还让编码(表 7)与程序辅助数学推理(表 6)产生协同。

::: en
Table 7 | Investigation of how different settings of code and math training affect model performance of language understanding, reasoning, and coding. We experiment with DeepSeek-LLM 1.3B. We evaluate the models on MMLU and BBH using few-shot chain-of-thought prompting. On HumanEval and MBPP, we conduct zero-shot and few-shot evaluations, respectively.
:::

**表 7**:代码与数学训练的不同设置对模型语言理解、推理与编码性能影响的考察。实验对象为 DeepSeek-LLM 1.3B。MMLU 与 BBH 用 few-shot 思维链提示评测;HumanEval 与 MBPP 分别做 zero-shot 与 few-shot 评测。

::: en
Table 8 | Effect of math training on different arXiv datasets. Model performance is evaluated with few-shot chain-of-thought prompting.
:::

**表 8**:数学训练对不同 arXiv 数据集的影响。模型性能用 few-shot 思维链提示评测。

::: en
Table 9 | Effect of math training on different arXiv corpora, the base model being DeepSeek-Coder-Base-v1.5 7B. We evaluate informal-to-formal proving in Isabelle.
:::

**表 9**:数学训练对不同 arXiv 语料库的影响,基础模型为 DeepSeek-Coder-Base-v1.5 7B。我们在 Isabelle 中评测非形式化到形式化的证明。

::: en
Code training also improves mathematical reasoning without tool use. Under the two-stage training setting, the initial stage of code training already results in moderate enhancements. It also boosts the efficiency of the subsequent math training, eventually leading to the best performance. However, combining code tokens and math tokens for one-stage training compromises mathematical reasoning without tool use. One conjecture is that DeepSeek-LLM 1.3B, due to its limited scale, lacks the capacity to fully assimilate both code and mathematical data simultaneously.
:::

代码训练也提升不带工具的数学推理。在两阶段训练设置下,初始阶段的代码训练已带来中等程度的提升,还提高了后续数学训练的效率,最终取得最佳性能。然而,把代码词元与数学词元合并做一阶段训练会损害不带工具的数学推理。一个猜想是:DeepSeek-LLM 1.3B 受限于规模,没有足够能力同时充分吸收代码与数学两种数据。

### 5.1.2 arXiv 论文似乎无助于改进数学推理(ArXiv Papers Seem Ineffective in Improving Mathematical Reasoning)

::: en
ArXiv papers are commonly included as a component of math pre-training data (Azerbayev et al., 2023; Lewkowycz et al., 2022a; Polu and Sutskever, 2020; Wang et al., 2023c). However, detailed analysis regarding their impact on mathematical reasoning has not been extensively conducted. Perhaps counter-intuitively, according to our experiments, arXiv papers seem ineffective in improving mathematical reasoning. We experiment with models of different sizes, including DeepSeek-LLM 1.3B and DeepSeek-Coder-Base-v1.5 7B (Guo et al., 2024), using arXiv corpora that underwent varied processing pipelines: • MathPile (Wang et al., 2023c): an 8.9B-token corpus developed with cleaning and filtering heuristic rules, over 85% of which are scientific arXiv papers; • ArXiv-RedPajama (Computer, 2023): the entirety of arXiv LaTeX files with preambles, comments, macros, and bibliographies removed, totaling 28.0B tokens.
:::

arXiv 论文常被作为数学预训练数据的组成部分(Azerbayev et al., 2023; Lewkowycz et al., 2022a; Polu and Sutskever, 2020; Wang et al., 2023c)。然而,关于其对数学推理影响的细致分析尚未充分开展。也许有违直觉:根据我们的实验,arXiv 论文似乎无助于改进数学推理。我们用不同规模的模型做了实验,包括 DeepSeek-LLM 1.3B 与 DeepSeek-Coder-Base-v1.5 7B(Guo et al., 2024),使用经不同处理管线处理的 arXiv 语料库: • MathPile(Wang et al., 2023c):用清洗与过滤启发式规则构建的 8.9B 词元语料库,其中超过 85% 是科学 arXiv 论文; • ArXiv-RedPajama(Computer, 2023):全部 arXiv LaTeX 文件去除前言、注释、宏与参考文献后的语料,总计 28.0B 词元。

::: en
In our experiments, we separately train DeepSeek-LLM 1.3B for 150B tokens and DeepSeek- Coder-Base-v1.5 7B for 40B tokens on each arXiv corpus. It seems that arXiv papers are ineffective in improving mathematical reasoning. When trained on a arXiv-only corpus, both models display no notable improvements or even deterioration across various mathematical benchmarks of different complexities employed in this study. These benchmarks include quantitative reasoning datasets like GSM8K and MATH (Table 8), multiple-choice challenges like MMLU-STEM (Table 8), and formal mathematics like miniF2F (Table 9).
:::

实验中,我们在每个 arXiv 语料库上分别训练 DeepSeek-LLM 1.3B 150B 词元、DeepSeek-Coder-Base-v1.5 7B 40B 词元。看起来 arXiv 论文对改进数学推理无效:仅在 arXiv 语料库上训练时,两个模型在本文采用的各类复杂度的数学基准上都没有显著改进,甚至出现退化。这些基准包括定量推理数据集(如 GSM8K 与 MATH,表 8)、多选题挑战(如 MMLU-STEM,表 8)以及形式化数学(如 miniF2F,表 9)。

::: en
However, this conclusion has its limitations and should be taken with a grain of salt. We have not yet studied: • The impact of arXiv tokens on specific math-related tasks not included in this research, such as informalization of theorems which is to convert formal statements or proofs to their informal versions; • The effect of arXiv tokens when combined with other types of data; • Whether the benefits of arXiv papers would manifest themselves at a larger model scale.
:::

不过,这一结论有其局限,应持保留态度。我们尚未研究: • arXiv 词元对本研究未纳入的特定数学相关任务的影响,如定理的非形式化(informalization,把形式化陈述或证明转为其非形式化版本); • arXiv 词元与其他类型数据结合使用的效果; • arXiv 论文的收益是否会在更大的模型规模上显现。

::: en
Thus, further exploration is required, which we leave for future studies.
:::

因此,还需要进一步探索,我们将其留待后续研究。

### 5.2 强化学习的洞见(Insights of Reinforcement Learning)

### 5.2.1 迈向统一范式(Towards to a Unified Paradigm)

::: en
In this section, we provide a unified paradigm to analyze different training methods, such as SFT, RFT, DPO, PPO, GRPO, and further conduct experiments to explore the factors of the unified paradigm. Generally, the gradient with respect to the parameter $\theta$ of a training method can be written as: $$\nabla_\theta \mathbb{J}_A(\theta) = \mathbb{E}\left[ \underbrace{(q, o) \sim \mathcal{D}}_{\text{Data Source}} \right] \left( \frac{1}{|o|} \sum_{t=1}^{|o|} \underbrace{GC_A(q, o, t, \pi_{rf})}_{\text{Gradient Coefficient}} \nabla_\theta \log \pi_\theta(o_t|q,\, o_{<t}) \right) \qquad (5)$$ There exist three key components: 1) Data Source $\mathcal{D}$, which determines the training data; 2) Reward Function $\pi_{rf}$, which is the source of the training reward signal; 3) Algorithm A: which processes the training data and the reward signal to the gradient coefficient $GC$ that determines the magnitude of the penalty or reinforcement for the data. We analyze several representative methods based on such a unified paradigm: • Supervised Fine-tuning (SFT): SFT fine-tunes pretrained model on human selected SFT data.
:::

本节提供一个统一范式来分析不同的训练方法(如 SFT、RFT、DPO、PPO、GRPO),并进一步通过实验探究统一范式的各要素。一般地,训练方法关于参数 $\theta$ 的梯度可写为:$$\nabla_\theta \mathbb{J}_A(\theta) = \mathbb{E}\left[ \underbrace{(q, o) \sim \mathcal{D}}_{\text{数据源}} \right] \left( \frac{1}{|o|} \sum_{t=1}^{|o|} \underbrace{GC_A(q, o, t, \pi_{rf})}_{\text{梯度系数}} \nabla_\theta \log \pi_\theta(o_t|q,\, o_{<t}) \right) \qquad (5)$$ 存在三个关键组件:1)数据源(Data Source)$\mathcal{D}$,决定训练数据;2)奖励函数(Reward Function)$\pi_{rf}$,训练奖励信号的来源;3)算法(Algorithm)A:把训练数据与奖励信号加工为梯度系数 $GC$,后者决定对数据的惩罚或强化的幅度。我们基于该统一范式分析几种代表性方法: • **有监督微调(SFT)**:SFT 在人工挑选的 SFT 数据上微调预训练模型。

::: en
Table 10 | The data source and gradient coefficient of different methods. $P_{sft}$ denotes the data distribution of supervised fine-tuning datasets. $\pi_{\theta_{sft}}$ and $\pi_\theta$ denote the supervised fine-tuned model and the real-time policy model during the online training process, respectively.
:::

**表 10**:各方法的数据源与梯度系数。$P_{sft}$ 表示有监督微调数据集的数据分布;$\pi_{\theta_{sft}}$ 与 $\pi_\theta$ 分别表示有监督微调后的模型与在线训练过程中的实时策略模型。

::: en
Figure 5 | Performance of the DeepSeekMath-Instruct 1.3B model, which was further trained using various methods, on two benchmarks.
:::

**图 5**:用多种方法继续训练的 DeepSeekMath-Instruct 1.3B 模型在两个基准上的性能。

::: en
• Rejection Sampling Fine-tuning (RFT): RFT further fine-tunes the SFT model on the filtered outputs sampled from the SFT model based on SFT questions. RFT filters the outputs based on the correctness of their answers. • Direct Preference Optimization (DPO): DPO further refines the SFT model by fine-tuning it on augmented outputs sampled from the SFT model, using pair-wise DPO loss. • Online Rejection Sampling Fine-tuning (Online RFT): Different from RFT, Online RFT initiates the policy model using the SFT model and refines it by fine-tuning with the augmented outputs sampled from the real-time policy model. • PPO/GRPO: PPO/GRPO initializes the policy model using the SFT model and reinforces it with the outputs sampled from the real-time policy model.
:::

• **拒绝采样微调(RFT)**:RFT 基于 SFT 问题从 SFT 模型采样输出,经过滤后再对 SFT 模型做进一步微调;RFT 按答案是否正确来过滤输出。 • **直接偏好优化(DPO)**:DPO 用成对 DPO 损失,在从 SFT 模型采样得到的增广输出上进一步精调 SFT 模型。 • **在线拒绝采样微调(Online RFT)**:与 RFT 不同,Online RFT 用 SFT 模型初始化策略模型,再用从实时策略模型采样的增广输出对其微调。 • **PPO/GRPO**:PPO/GRPO 用 SFT 模型初始化策略模型,再用实时策略模型采样的输出对其做强化。

::: en
We summarize the components of these methods in Table 10. Please refer to Appendix A.1 for a more detailed derivation process.
:::

我们在表 10 中总结了这些方法的组件。更详细的推导过程请参见附录 A.1。

::: en
Observation about Data Source We divide the data source into two categories, online sampling, and offline sampling. Online sampling denotes that the training data is from the exploration results of the real-time training policy model, while offline sampling denotes that the training data is from the sampling results of the initial SFT model. RFT and DPO follow the offline style, while Online RFT and GRPO follow the online style.
:::

**关于数据源的观察** 我们把数据源分为两类:在线采样与离线采样。在线采样指训练数据来自实时训练策略模型的探索结果,而离线采样指训练数据来自初始 SFT 模型的采样结果。RFT 与 DPO 属离线方式,Online RFT 与 GRPO 属在线方式。

::: en
Figure 6 | Performance of iterative reinforcement learning with DeepSeekMath-Instruct 7B on two benchmarks.
:::

**图 6**:DeepSeekMath-Instruct 7B 迭代式强化学习在两个基准上的性能。

::: en
As shown in Figure 5, we find that the Online RFT significantly outperforms RFT on two benchmarks. Specifically, Online RFT is comparable to RFT in the early stage of training but gains an absolute advantage in the later stage, demonstrating the superiority of online training. This is intuitive, as in the initial stage, the actor and the SFT model exhibit close resemblance, with the sampled data revealing only minor differences. In the later stage, however, the data sampled from the actor will exhibit more significant differences, and real-time data sampling will offer greater advantages.
:::

如图 5 所示,我们发现 Online RFT 在两个基准上都显著优于 RFT。具体来说,训练早期 Online RFT 与 RFT 相当,但在后期取得绝对优势,体现了在线训练的优越性。这很直观:初期 actor 与 SFT 模型十分接近,采样数据差异甚微;而在后期,从 actor 采样的数据会呈现出更显著的差异,实时数据采样将带来更大优势。

::: en
Observation about Gradient Coefficient The algorithm processes the reward signal to the gradient coefficient to update the model parameter. We divide the reward function as ‘Rule’ and ‘Model’ in our experiments. Rule refers to judging the quality of a response based on the correctness of the answer, and Model denotes that we train a reward model to score each response. The training data of the reward model is based on the rule judgment. Equations 10 and 21 highlight a key difference between GRPO and Online RFT: GRPO uniquely adjusts its gradient coefficient based on the reward value provided by the reward model. This allows for differential reinforcement and penalization of responses according to their varying magnitudes. In contrast, Online RFT lacks this feature; it does not penalize incorrect responses and uniformly reinforces all responses with correct answers at the same level of intensity.
:::

**关于梯度系数的观察** 算法把奖励信号加工为梯度系数以更新模型参数。实验中我们把奖励函数分为「规则(Rule)」与「模型(Model)」两种:Rule 指依据答案正确性判断回复质量,Model 指训练一个奖励模型为每个回复打分,而奖励模型的训练数据基于规则判断。式 10 与式 21凸显了 GRPO 与 Online RFT 的一个关键区别:GRPO 独特地根据奖励模型给出的奖励值调整其梯度系数,从而可以按回复的不同量级给予有差别的强化与惩罚;相比之下,Online RFT 缺少这一特性——它不惩罚错误回复,而是以相同强度均匀强化所有答案正确的回复。

::: en
As demonstrated in Figure 5, GRPO surpasses online RFT, thereby highlighting the efficiency of altering positive and negative gradient coefficients. In addition, GRPO+PS shows superior performance compared to GRPO+OS, indicating the benefits of using fine-grained, step-aware gradient coefficients. Furthermore, we explore the iterative RL, in our experiments, we conduct two rounds of iteration. As shown in Figure 6, we notice that the iterative RL significantly improves the performance, especially at the first iteration.
:::

如图 5 所示,GRPO 超过 Online RFT,凸显了调整正负梯度系数的效率。此外,GRPO+PS 优于 GRPO+OS,表明使用细粒度、步骤感知的梯度系数的收益。我们还探索了迭代式 RL,实验中进行了两轮迭代。如图 6 所示,我们注意到迭代式 RL 显著提升性能,尤其是第一轮迭代。

::: en
Figure 7 | The Maj@K and Pass@K of SFT and RL DeepSeekMath 7B on GSM8K and MATH (temperature 0.7). It was noted that RL enhances Maj@K but not Pass@K.
:::

**图 7**:SFT 与 RL 版 DeepSeekMath 7B 在 GSM8K 与 MATH 上的 Maj@K 与 Pass@K(温度 0.7)。可以看到,RL 提升 Maj@K 但不提升 Pass@K。(图中横轴 K 为候选数,即 The number of candidates。)

### 5.2.2 强化学习为何有效?(Why RL Works?)

::: en
In this paper, we conduct reinforcement learning based on a subset of instruction tuning data, and it achieves significant performance enhancement upon the instruction tuning model. To further explain why reinforcement learning works. We evaluate the Pass@K and Maj@K accuracy of the Instruct and RL models on two benchmarks. As shown in Figure 7, RL enhances Maj@K’s performance but not Pass@K. These findings indicate that RL enhances the model’s overall performance by rendering the output distribution more robust, in other words, it seems that the improvement is attributed to boosting the correct response from TopK rather than the enhancement of fundamental capabilities. Similarly, (Wang et al., 2023a) identified a misalignment problem in reasoning tasks within the SFT model, showing that the reasoning performance of SFT models can be improved through a series of preference alignment strategies (Song et al., 2023; Wang et al., 2023a; Yuan et al., 2023b).
:::

本文基于指令微调数据的一个子集进行强化学习,在指令微调模型之上取得了显著的性能提升。为进一步解释强化学习为何有效,我们评测了 Instruct 与 RL 模型在两个基准上的 Pass@K 与 Maj@K 准确率。如图 7 所示,RL 提升 Maj@K 的表现,但不提升 Pass@K。这些发现表明,RL 是通过让输出分布更稳健来提升模型的整体性能;换言之,提升似乎来自把正确回答从 TopK 中推上来,而非基础能力的增强。类似地,(Wang et al., 2023a)发现了 SFT 模型在推理任务中的错位(misalignment)问题,表明可以通过一系列偏好对齐策略改进 SFT 模型的推理性能(Song et al., 2023; Wang et al., 2023a; Yuan et al., 2023b)。

### 5.2.3 如何实现更有效的强化学习?(How to Achieve More Effective RL?)

::: en
We demonstrate RL works pretty well in mathematical reasoning tasks. We also provide a unified paradigm to understand different representative training methods. Within this paradigm, all methods are conceptualized as either direct or simplified RL techniques. As summarized in Equation 5, there exist three key components: Data Source, Algorithm, and Reward Function. We provide some potential future directions about the three components.
:::

我们证明了 RL 在数学推理任务上效果很好,也提供了理解各代表性训练方法的统一范式——在此范式中,所有方法在概念上都是直接或简化的 RL 技术。如式 5 所概括,存在三个关键组件:数据源、算法与奖励函数。下面给出关于这三个组件的一些潜在未来方向。

::: en
Data Source Data source is the raw material of all training methods. In the context of RL, we specifically refer to the data source as the unlabeled questions with the outputs sampled from the policy model. In this paper, we only use the questions from the instruction tuning stage and a naive nucleus sampling to sample outputs. We think this is a potential reason that our RL pipeline only improves the Maj@K performance. In the future, we will explore our RL pipeline on out-of-distribution question prompts, in conjunction with advanced sampling (decoding) strategies, like those based on tree-search methods (Yao et al., 2023). Also, the efficient inference techniques (Kwon et al., 2023; Leviathan et al., 2023; Xia et al., 2023, 2024), which determines the exploration efficiency of policy models, also play an exceedingly important role.
:::

**数据源** 数据源是一切训练方法的原料。在 RL 语境下,我们把数据源具体理解为未标注问题加上从策略模型采样的输出。本文只使用指令微调阶段的问题和朴素的核采样(nucleus sampling)来采样输出。我们认为这是我们的 RL 管线只提升 Maj@K 性能的一个潜在原因。未来,我们将在分布外问题提示上探索我们的 RL 管线,并结合高级采样(解码)策略,如基于树搜索的方法(Yao et al., 2023)。此外,决定策略模型探索效率的高效推理技术(Kwon et al., 2023; Leviathan et al., 2023; Xia et al., 2023, 2024)也扮演着极其重要的角色。

::: en
Algorithms Algorithms process the data and reward signal to the gradient coefficient to update the model parameter. Based on Equation 5, to some extent, all methods now fully TRUST the signal of the reward function to increase or decrease the conditional probability of a certain token. However, it is impossible to ensure the reward signal is always reliable, especially in extremely complex tasks. For example, even the PRM800K datasets (Lightman et al., 2023), which have been carefully annotated by well-trained annotators, still contain approximately 20% of incorrectly annotations7. To this end, we will explore the reinforcement learning algorithm that is robust against noisy reward signals. We believe such WEAK-TO-STRONG (Burns et al., 2023) alignment methods will bring a fundamental change to the learning algorithms.
:::

**算法** 算法把数据与奖励信号加工为梯度系数以更新模型参数。基于式 5,在某种程度上,现有方法都完全「信任」(TRUST)奖励函数的信号去提高或降低某个词元的条件概率。然而,我们无法保证奖励信号总是可靠,在极其复杂的任务中尤甚。例如,即使是由训练有素的标注者仔细标注的 PRM800K 数据集(Lightman et al., 2023),仍包含约 20% 的错误标注(脚注 7)。为此,我们将探索对噪声奖励信号鲁棒的强化学习算法。我们相信,这类弱到强(WEAK-TO-STRONG)(Burns et al., 2023)对齐方法将给学习算法带来根本性变革。

::: en
Reward Function Reward function is the source of the training signal. In RL, the reward function is usually the neural reward model. We think there exist three important directions for reward models: 1) How to enhance the generalization ability of the reward model. The reward model must be effectively generalized to handle out-of-distribution questions and advanced decoding outputs; otherwise, reinforcement learning may merely stabilize the distribution of LLMs rather than improve their fundamental capabilities; 2) How to reflect the uncertainty of reward model. The uncertainty could potentially act as a linking bridge between the weak reward model and the weak-to-strong learning algorithms; 3) How to efficiently build highquality process reward models that can provide fine-grained training signals for the reasoning process (Lightman et al., 2023; Wang et al., 2023b).
:::

**奖励函数** 奖励函数是训练信号的来源。RL 中,奖励函数通常是神经奖励模型。我们认为奖励模型存在三个重要方向:1)如何增强奖励模型的泛化能力。奖励模型必须能有效泛化,以应对分布外问题与高级解码输出;否则,强化学习可能只是稳住了 LLM 的输出分布,而非改进其基础能力;2)如何反映奖励模型的不确定性。这种不确定性有望充当弱奖励模型与弱到强学习算法之间的连接桥梁;3)如何高效构建高质量的过程奖励模型,为推理过程提供细粒度训练信号(Lightman et al., 2023; Wang et al., 2023b)。

### 6 结论、局限与未来工作(Conclusion, Limitation, and Future Work)

::: en
We present DeepSeekMath, which outperforms all open-source models on the competitionlevel MATH benchmark and approaches the performance of closed models. DeepSeekMath is initialized with DeepSeek-Coder-v1.5 7B and undergoes continual training for 500B tokens, with a significant component of the training data being 120B math tokens sourced from Common Crawl. Our extensive ablation study shows web pages offer significant potential for high-quality mathematical data, while arXiv may not as beneficial as we expected. We introduce Group Relative Policy Optimization (GRPO), a variant of Proximal Policy Optimization (PPO), which can notably improve mathematical reasoning capabilities with less memory consumption. The experiment results show that GRPO is effective even if DeepSeekMath-Instruct 7B has reached a high score on benchmarks. We also provide a unified paradigm to understand a series of methods and summarize several potential directions for more effective reinforcement learning.
:::

我们提出了 DeepSeekMath,它在竞赛级 MATH 基准上超越所有开源模型,并逼近闭源模型的性能。DeepSeekMath 以 DeepSeek-Coder-v1.5 7B 初始化,继续训练 500B 词元,其中训练数据的重要组成部分是源自 Common Crawl 的 120B 数学词元。我们广泛的消融研究表明,网页为高质量数学数据提供了巨大潜力,而 arXiv 可能不如我们预期的那样有益。我们提出组相对策略优化(GRPO)——近端策略优化(PPO)的变体,它能以更少的内存消耗显著提升数学推理能力。实验结果表明,即使 DeepSeekMath-Instruct 7B 已在基准上取得高分,GRPO 仍然有效。我们还提供了理解一系列方法的统一范式,并总结了实现更有效强化学习的若干潜在方向。

::: en
Although DeepSeekMath achieves impressive scores on quantitative reasoning benchmarks, its capability on geometry and theorem-proof are relatively weaker than closed models. For instance, in our dry run, the model cannot handle problems related to triangles and ellipses, which may indicate data selection bias in pre-training and fine-tuning. In addition, restricted by the model scale, DeepSeekMath is worse than GPT-4 on few-shot capability. GPT-4 could improve its performance with few-shot inputs, while DeepSeekMath shows similar performance in zero-shot and few-shot evaluation. In the future, we will further improve our engineered data selection pipeline to construct more high-quality pre-trained corpus. In addition, we will explore the potential directions (Section 5.2.3) for more effective reinforcement learning of LLMs.
:::

虽然 DeepSeekMath 在定量推理基准上取得了亮眼分数,但其在几何与定理证明上的能力仍相对弱于闭源模型。例如,在我们的试运行中,模型无法处理与三角形和椭圆相关的问题,这可能表明预训练与微调中存在数据选择偏差。此外,受模型规模所限,DeepSeekMath 的 few-shot 能力不如 GPT-4:GPT-4 能借助 few-shot 输入提升性能,而 DeepSeekMath 在 zero-shot 与 few-shot 评测下表现相近。未来,我们将进一步改进工程化的数据选择管线,构建更多高质量预训练语料库;此外,我们将探索(5.2.3 节的)潜在方向,以实现 LLM 更有效的强化学习。

## 要点速览

- 公开网页是富矿:四轮「fastText 召回 + 域名/URL 人工标注」迭代,从 Common Crawl 挖出 **35.5M** 网页、**120B** 词元的 DeepSeekMath 语料库,约为 Minerva 数学网页的 **7 倍**、OpenWebMath 的 **9 倍**。
- 数据质量可验证:1.3B 模型对照实验中,DeepSeekMath 语料全面优于 MathPile/OpenWebMath/Proof-Pile-2(GSM8K **23.8%** 对 Proof-Pile-2 的 **14.3%**),且中英双语、规模最大。
- 起点与次序:从代码模型出发优于通用 LLM;**先 400B 代码、后 150B 数学**的两阶段训练最佳——代码训练对带/不带工具的数学推理都有增益,部分回答了「代码训练能否提升推理」。
- arXiv 悖论:MathPile(**8.9B**)、ArXiv-RedPajama(**28.0B** 词元)单独训练在 GSM8K/MATH/MMLU-STEM/miniF2F 上无提升甚至退化;更大规模、与其他数据混用等情形尚未验证。
- Base 主结果:DeepSeekMath-Base 7B(500B 词元,56% 数学语料)GSM8K **64.2%**、MATH **36.2%**,与大 **77 倍** 的闭源 Minerva 540B 相当;数学训练还顺带提升 MMLU/BBH。
- GRPO 机制:去掉与策略同规模的价值网络,对同一问题采样 $G$ 个输出,组内奖励减均值、除标准差即为优势(式 3);KL 散度改加进损失并用无偏估计(式 4);训练资源显著低于 PPO。
- RL 主结果:仅用约 **144K** 条 GSM8K/MATH 思维链问题做 GRPO,GSM8K **82.9%→88.2%**、MATH **46.8%→51.7%**,域外 CMATH **84.6%→88.8%**;DeepSeekMath-RL 7B 超越 7B–70B 全部开源模型与多数闭源模型。
- 统一范式:SFT/RFT/DPO/PPO/GRPO 都可写成「数据源 × 奖励函数 × 梯度系数」(式 5);在线优于离线(Online RFT > RFT),按奖励量级调梯度系数有效(GRPO > Online RFT),过程监督优于结果监督(GRPO+PS > GRPO+OS),迭代式 RL 首轮收益最大。
- RL 提升了什么:Maj@K 升、Pass@K 不升(图 7,温度 **0.7**)——RL 让输出分布更稳健、把正确回答推到 TopK 中更易采到的位置,而非增强基础能力。
- 局限与方向:几何/定理证明弱于闭源、few-shot 不涨(规模所限);未来方向是分布外问题加树搜索采样、抗噪声奖励的弱到强对齐(标注精良的 PRM800K 仍有约 **20%** 错误标注)、可反映不确定性的过程奖励模型。
