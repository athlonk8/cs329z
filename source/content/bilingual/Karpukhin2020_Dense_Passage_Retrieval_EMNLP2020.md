---
title: "Dense Passage Retrieval for Open-Domain Question Answering"
title_zh: "DPR:面向开放域问答的稠密段落检索"
authors: Vladimir Karpukhin, Barlas Oğuz, Sewon Min, Patrick Lewis, Ledell Wu, Sergey Edunov, Danqi Chen, Wen-tau Yih
venue: "EMNLP 2020 · Facebook AI"
kind: paper
tags: DPR,稠密检索,开放域问答,双编码器,检索增强生成 RAG,负例采样
summary: 提出稠密段落检索器 DPR:双 BERT 分别编码问题与段落、点积相似,批内负例加 BM25 难负例训练,无需额外预训练;top-20 检索准确率比 BM25 高 9%–19%,端到端问答刷新多个开放域基准(NQ 41.5 EM)。
---

## 导读

开放域问答(open-domain QA)由检索器挑候选段落、阅读器抽取答案,瓶颈常在检索:TF-IDF/BM25 词项匹配高效却只认字面,「bad guy」匹配不到「villain」。稠密表示本可互补,但学界认为需海量标注;ORQA 首次让稠密检索超过 BM25,靠的却是昂贵的逆完形填空(ICT)预训练,且上下文编码器不参与微调。

DPR 追问:不做额外预训练,只用问题-段落对微调,能走多远?方案极简:两个 BERT 分别编码问题与段落,取 [CLS] 向量算点积——可分解性让 2100 万段落的向量离线预算,线上 FAISS 做最大内积搜索。关键在负例:batch 内 $B$ 个问题与 $B$ 个金标段落两两算分,对角线外即负例,等效每步 $B^{2}$ 对做对比学习,再补 BM25 难负例;负例怎么选往往起决定作用。

结果:五个数据集中四个刷新端到端 SOTA。NQ top-20 检索准确率 78.4% 对 59.1%(BM25),Top-5 为 65.2% 对 42.9%;端到端在开放 NQ 设定 41.5 EM,比 ORQA 高 8.2 个点。1,000 个样本即可超过 BM25;NQ 模型迁移 WQ/TREC 只掉 3–5 个点。检索 995.0 问题/秒(Lucene 单线程 23.7),代价是建索引 8.8+8.5 小时。

为什么放进「检索增强生成 RAG」一讲?RAG 的生成上限常由检索决定,DPR 给出了检索器的标准做法——Lewis et al. 的 RAG 即以 DPR 为检索组件;同讲的 ColBERT 在 BERT 之上做后期交互(late interaction),被 DPR 点名。三者对照,可见「稀疏→稠密单向量→稠密多向量」的谱系:检索更强,生成才更强。

## 全文对照翻译

> **译注**:覆盖 arXiv v3 版 PDF(2020-09-30,共 13 页)第 1–9 页:摘要、第 1–8 节全部正文、脚注 1–10 与作者贡献说明、表 1–4 的表注、图 1 图注及致谢;参考文献(第 9–11 页)与附录 A–D(第 12–13 页:Distant Supervision、Alternative Similarity Functions & Triplet Loss、Qualitative Analysis、Joint Training of Retriever and Reader)未收录;四个表格的表体数字与图内文字未收录,仅译出表注,引用表中数字请对照原 PDF。提取噪声已逐条对照 PDF 修正:第 1 页标题/作者块串入正文段,已剔除;式 (1)–(5) 在提取中整段丢失或压扁(残留的「1 k」碎片为式 (5) where 从句的下标),已按原式补排为 LaTeX,编号沿用原文;提取文本中「We optimize the loss function (1)」的「(1)」为提取器误插,PDF 中并无;6.2 节一段正文中串入表 4 的行名(Training Model. BM25+BERT…REALMNews),已剔除。跨栏/换页/浮动体切断的段落已合并为完整一段,断开的半句以 skip 标注:4.2 节 CuratedTREC(表 1 切断,#27+#30)、第 5 节首段(表 2 切断,#33+#35)、5.1 节(换页断词 mul-/tiple,#38+#42)、5.2 节 Impact of gold passages(表 3 切断,#48+#50)、6.1 节(脚注 10 与换页,#61+#63)、6.2 节(表 4 切断,#69+#70 重组,该段前半句在 PDF 版面上位于表注之前,英文侧已并入后文)。跨行连字丢失已修复:dualencoder、Lucene- BM25、highdimensional、opendomain、ddimensional、multidataset、crossattention、nondecomposable、stateof-the-art、loglikelihood;「Similarity and loss.」的句点系对齐提取器对其他行内粗体小标题(Sample efficiency. 等)的处理——PDF 中此类标题后并无句点。原文笔误按原样保留:never be shown、The middle bock(应为 block)、individial(表 2 表注)、when the matching is failed、a d-dimensional real-valued vectors、several, much complicated systems 等。

::: en
Abstract. Open-domain question answering relies on efficient passage retrieval to select candidate contexts, where traditional sparse vector space models, such as TF-IDF or BM25, are the de facto method. In this work, we show that retrieval can be practically implemented using dense representations alone, where embeddings are learned from a small number of questions and passages by a simple dual-encoder framework. When evaluated on a wide range of open-domain QA datasets, our dense retriever outperforms a strong Lucene-BM25 system greatly by 9%-19% absolute in terms of top-20 passage retrieval accuracy, and helps our end-to-end QA system establish new state-of-the-art on multiple open-domain QA benchmarks.1
:::

摘要:开放域问答依赖高效的段落检索来挑选候选上下文,传统的稀疏向量空间模型(如 TF-IDF 或 BM25)是事实上的标准方法。这项工作表明,检索可以仅用稠密表示来实现:嵌入通过一个简单的双编码器(dual-encoder)框架,从少量问题和段落中学习得到。在广泛的开放域问答数据集上评测,我们的稠密检索器在 top-20 段落检索准确率上大幅超过强 Lucene-BM25 系统 9%–19%(绝对值),并帮助我们的端到端问答系统在多个开放域问答基准上建立新的最先进水平。1

### 1 引言(Introduction)

::: en
Open-domain question answering (QA) (Voorhees, 1999) is a task that answers factoid questions using a large collection of documents. While early QA systems are often complicated and consist of multiple components (Ferrucci (2012); Moldovan et al. (2003), inter alia), the advances of reading comprehension models suggest a much simplified two-stage framework: (1) a context retriever first selects a small subset of passages where some of them contain the answer to the question, and then (2) a machine reader can thoroughly examine the retrieved contexts and identify the correct answer (Chen et al., 2017). Although reducing open-domain QA to machine reading is a very reasonable strategy, a huge performance degradation is often observed in practice2, indicating the needs of improving retrieval.
:::

开放域问答(open-domain question answering,QA)(Voorhees, 1999)是利用大规模文档集合回答事实型问题(factoid questions)的任务。早期问答系统往往复杂且由多个组件构成(Ferrucci (2012); Moldovan et al. (2003) 等),而阅读理解模型的进展提示了一个大大简化的两阶段框架:(1)上下文检索器(context retriever)先选出一小部分段落,其中某些段落包含问题的答案;(2)然后机器阅读器(machine reader)仔细审查检索到的上下文并找出正确答案(Chen et al., 2017)。尽管把开放域问答归约为机器阅读是非常合理的策略,实践中却常观察到巨大的性能下降2,这表明需要改进检索。

::: en
∗Equal contribution 1The code and trained models have been released at https://github.com/facebookresearch/DPR. 2For instance, the exact match score on SQuAD v1.1 drops from above 80% to less than 40% (Yang et al., 2019a).
:::

**脚注** ∗ 同等贡献。脚注 1:代码与训练好的模型已发布于 https://github.com/facebookresearch/DPR。脚注 2:例如,SQuAD v1.1 上的精确匹配分数会从 80% 以上跌到不足 40%(Yang et al., 2019a)。

::: en
Retrieval in open-domain QA is usually implemented using TF-IDF or BM25 (Robertson and Zaragoza, 2009), which matches keywords efficiently with an inverted index and can be seen as representing the question and context in high-dimensional, sparse vectors (with weighting). Conversely, the dense, latent semantic encoding is complementary to sparse representations by design. For example, synonyms or paraphrases that consist of completely different tokens may still be mapped to vectors close to each other. Consider the question “Who is the bad guy in lord of the rings?”, which can be answered from the context “Sala Baker is best known for portraying the villain Sauron in the Lord of the Rings trilogy.” A term-based system would have difficulty retrieving such a context, while a dense retrieval system would be able to better match “bad guy” with “villain” and fetch the correct context. Dense encodings are also learnable by adjusting the embedding functions, which provides additional flexibility to have a task-specific representation. With special in-memory data structures and indexing schemes, retrieval can be done efficiently using maximum inner product search (MIPS) algorithms (e.g., Shrivastava and Li (2014); Guo et al. (2016)). However, it is generally believed that learning a good dense vector representation needs a large number of labeled pairs of question and contexts. Dense retrieval methods have thus never be shown to outperform TF-IDF/BM25 for open-domain QA before ORQA (Lee et al., 2019), which proposes a sophisticated inverse cloze task (ICT) objective, predicting the blocks that contain the masked sentence, for additional pretraining. The question encoder and the reader model are then finetuned using pairs of questions and answers jointly. Although ORQA successfully demonstrates that dense retrieval can outperform BM25, setting new state-of-the-art results on multiple open-domain QA datasets, it also suffers from two weaknesses. First, ICT pretraining is computationally intensive and it is not completely clear that regular sentences are good surrogates of questions in the objective function. Second, because the context encoder is not fine-tuned using pairs of questions and answers, the corresponding representations could be suboptimal.
:::

在开放域问答中,检索通常用 TF-IDF 或 BM25(Robertson and Zaragoza, 2009)实现:它们借助倒排索引高效匹配关键词,可视为把问题和上下文表示成(加权后的)高维稀疏向量。相反,稠密的潜在语义编码在设计上与稀疏表示互补——由完全不同词项构成的同义词或改述,仍可能被映射到彼此接近的向量。考虑问题「Who is the bad guy in lord of the rings?」,它可由上下文「Sala Baker is best known for portraying the villain Sauron in the Lord of the Rings trilogy.」回答。基于词项的系统很难检索到这样的上下文,而稠密检索系统能更好地把「bad guy」与「villain」匹配起来、取回正确上下文。稠密编码还可通过调整嵌入函数来学习,这为获得任务特定的表示提供了额外灵活性。借助特殊的内存数据结构与索引方案,检索可用最大内积搜索(MIPS)算法高效完成(如 Shrivastava and Li (2014); Guo et al. (2016))。然而人们普遍认为,学出好的稠密向量表示需要大量带标注的问题-上下文对,因此在 ORQA(Lee et al., 2019)之前,稠密检索方法从未被证明能在开放域问答上超过 TF-IDF/BM25。ORQA 提出精巧的逆完形填空任务(inverse cloze task,ICT)目标——预测包含被遮蔽句子的文本块——用于额外预训练,随后用问题-答案对联合微调问题编码器与阅读器模型。尽管 ORQA 成功证明稠密检索可以超过 BM25、在多个开放域问答数据集上创下新的最先进结果,它也有两个弱点:其一,ICT 预训练计算量大,而且用普通句子代替问题是否是目标函数中的好替身并不完全清楚;其二,上下文编码器没有用问题-答案对微调,其表示可能欠佳。

::: en
In this paper, we address the question: can we train a better dense embedding model using only pairs of questions and passages (or answers), without additional pretraining? By leveraging the now standard BERT pretrained model (Devlin et al., 2019) and a dual-encoder architecture (Bromley et al., 1994), we focus on developing the right training scheme using a relatively small number of question and passage pairs. Through a series of careful ablation studies, our final solution is surprisingly simple: the embedding is optimized for maximizing inner products of the question and relevant passage vectors, with an objective comparing all pairs of questions and passages in a batch. Our Dense Passage Retriever (DPR) is exceptionally strong. It not only outperforms BM25 by a large margin (65.2% vs. 42.9% in Top-5 accuracy), but also results in a substantial improvement on the end-to-end QA accuracy compared to ORQA (41.5% vs. 33.3%) in the open Natural Questions setting (Lee et al., 2019; Kwiatkowski et al., 2019). Our contributions are twofold. First, we demonstrate that with the proper training setup, simply fine-tuning the question and passage encoders on existing question-passage pairs is sufficient to greatly outperform BM25. Our empirical results also suggest that additional pretraining may not be needed. Second, we verify that, in the context of open-domain question answering, a higher retrieval precision indeed translates to a higher end-to-end QA accuracy. By applying a modern reader model to the top retrieved passages, we achieve comparable or better results on multiple QA datasets in the open-retrieval setting, compared to several, much complicated systems.
:::

本文回答的问题是:能否只用问题-段落(或答案)对、不做额外预训练,就训练出更好的稠密嵌入模型?借助如今已是标准的 BERT 预训练模型(Devlin et al., 2019)和双编码器架构(Bromley et al., 1994),我们专注于用相对少量的问题-段落对设计合适的训练方案。经过一系列细致的消融研究,最终方案出人意料地简单:以在一个 batch 内比较所有问题-段落对的目标函数,优化嵌入使问题向量与相关段落向量的内积最大化。我们的稠密段落检索器(Dense Passage Retriever,DPR)异常强大:不仅大幅超过 BM25(Top-5 准确率 65.2% 对 42.9%),还在开放 Natural Questions 设定下让端到端问答准确率相比 ORQA 大幅提升(41.5% 对 33.3%)(Lee et al., 2019; Kwiatkowski et al., 2019)。我们的贡献有二:第一,我们证明只要训练设置得当,仅用现有问题-段落对微调问题与段落编码器,就足以大幅超过 BM25;实证结果还表明额外预训练可能并非必需。第二,我们验证了在开放域问答语境下,更高的检索精度确实转化为更高的端到端问答准确率。把现代阅读器模型应用到检索出的 top 段落上,我们在多个问答数据集的开放检索设定下,取得了与多个复杂得多的系统相当或更好的结果。

### 2 背景(Background)

::: en
The problem of open-domain QA studied in this paper can be described as follows. Given a factoid question, such as “Who first voiced Meg on Family Guy?” or “Where was the 8th Dalai Lama born?”, a system is required to answer it using a large corpus of diversified topics. More specifically, we assume the extractive QA setting, in which the answer is restricted to a span appearing in one or more passages in the corpus. Assume that our collection contains $D$ documents, $d_1, d_2, \cdots, d_D$. We first split each of the documents into text passages of equal lengths as the basic retrieval units3 and get $M$ total passages in our corpus $C = \{p_1, p_2, \ldots, p_M\}$, where each passage $p_i$ can be viewed as a sequence of tokens $w^{(i)}_1, w^{(i)}_2, \cdots, w^{(i)}_{|p_i|}$. Given a question $q$, the task is to find a span $w^{(i)}_s, w^{(i)}_{s+1}, \cdots, w^{(i)}_e$ from one of the passages $p_i$ that can answer the question. Notice that to cover a wide variety of domains, the corpus size can easily range from millions of documents (e.g., Wikipedia) to billions (e.g., the Web). As a result, any open-domain QA system needs to include an efficient retriever component that can select a small set of relevant texts, before applying the reader to extract the answer (Chen et al., 2017).4 Formally speaking, a retriever $R : (q, C) \to C_F$ is a function that takes as input a question $q$ and a corpus $C$ and returns a much smaller filter set of texts $C_F \subset C$, where $|C_F| = k \ll |C|$. For a fixed $k$, a retriever can be evaluated in isolation on top-k retrieval accuracy, which is the fraction of questions for which $C_F$ contains a span that answers the question.
:::

本文研究的开放域问答问题可描述如下:给定一个事实型问题,如「Who first voiced Meg on Family Guy?」或「Where was the 8th Dalai Lama born?」,系统需要用话题多样的大规模语料库来回答。更具体地,我们假设抽取式问答(extractive QA)设定,即答案被限定为语料库中一个或多个段落里出现的片段(span)。设集合包含 $D$ 篇文档 $d_1, d_2, \cdots, d_D$。我们先把每篇文档切成等长文本段落作为基本检索单元3,得到语料库 $C = \{p_1, p_2, \ldots, p_M\}$ 共 $M$ 个段落,其中每个段落 $p_i$ 可视为词元(token)序列 $w^{(i)}_1, w^{(i)}_2, \cdots, w^{(i)}_{|p_i|}$。给定问题 $q$,任务是从某个能回答该问题的段落 $p_i$ 中找出片段 $w^{(i)}_s, w^{(i)}_{s+1}, \cdots, w^{(i)}_e$。注意,为覆盖多样领域,语料库规模很容易从数百万篇文档(如 Wikipedia)到数十亿(如 Web),因此任何开放域问答系统都需要一个高效的检索器组件,先选出一小部分相关文本,再由阅读器抽取答案(Chen et al., 2017)。4 形式化地说,检索器 $R:(q, C) \to C_F$ 是一个函数:输入问题 $q$ 和语料库 $C$,返回一个小得多的文本过滤集 $C_F \subset C$,其中 $|C_F| = k \ll |C|$。对固定的 $k$,检索器可单独用 top-k 检索准确率评估,即 $C_F$ 包含能回答问题的片段的问题所占比例。

### 3 稠密段落检索器(Dense Passage Retriever (DPR))

::: en
We focus our research in this work on improving the retrieval component in open-domain QA. Given a collection of $M$ text passages, the goal of our dense passage retriever (DPR) is to index all the passages in a low-dimensional and continuous space, such that it can retrieve efficiently the top $k$ passages relevant to the input question for the reader at run-time. Note that $M$ can be very large (e.g., 21 million passages in our experiments, described in Section 4.1) and $k$ is usually small, such as 20–100.
:::

这项工作聚焦于改进开放域问答中的检索组件。给定 $M$ 个文本段落,稠密段落检索器(DPR)的目标是把所有段落索引到低维连续空间中,从而在运行时高效地为阅读器检索出与输入问题最相关的 top $k$ 个段落。注意 $M$ 可以非常大(例如我们实验中有 2100 万(21 million)个段落,见 4.1 节),而 $k$ 通常很小,如 20–100。

### 3.1 概述(Overview)

::: en
Our dense passage retriever (DPR) uses a dense encoder $E_P(\cdot)$ which maps any text passage to a $d$-dimensional real-valued vectors and builds an index for all the $M$ passages that we will use for retrieval.
:::

我们的稠密段落检索器(DPR)使用稠密编码器 $E_P(\cdot)$,把任意文本段落映射为 $d$ 维实值向量,并为检索时要用到的全部 $M$ 个段落建立索引。

::: en
3The ideal size and boundary of a text passage are functions of both the retriever and reader. We also experimented with natural paragraphs in our preliminary trials and found that using fixed-length passages performs better in both retrieval and final QA accuracy, as observed by Wang et al. (2019). 4Exceptions include (Seo et al., 2019) and (Roberts et al., 2020), which retrieves and generates the answers, respectively.
:::

**脚注** 脚注 3:文本段落的理想大小和边界同时取决于检索器与阅读器。我们在初步试验中也试过自然段落,发现使用定长段落在检索和最终问答准确率上都更好,与 Wang et al. (2019) 的观察一致。脚注 4:例外包括(Seo et al., 2019)与(Roberts et al., 2020),二者分别检索和生成答案。

::: en
At run-time, DPR applies a different encoder $E_Q(\cdot)$ that maps the input question to a $d$-dimensional vector, and retrieves $k$ passages of which vectors are the closest to the question vector. We define the similarity between the question and the passage using the dot product of their vectors: $$sim(q, p) = E_Q(q)^{\intercal} E_P(p). \qquad (1)$$ Although more expressive model forms for measuring the similarity between a question and a passage do exist, such as networks consisting of multiple layers of cross attentions, the similarity function needs to be decomposable so that the representations of the collection of passages can be precomputed. Most decomposable similarity functions are some transformations of Euclidean distance ($L_2$). For instance, cosine is equivalent to inner product for unit vectors and the Mahalanobis distance is equivalent to $L_2$ distance in a transformed space. Inner product search has been widely used and studied, as well as its connection to cosine similarity and $L_2$ distance (Mussmann and Ermon, 2016; Ram and Gray, 2012). As our ablation study finds other similarity functions perform comparably (Section 5.2; Appendix B), we thus choose the simpler inner product function and improve the dense passage retriever by learning better encoders.
:::

运行时,DPR 使用另一个编码器 $E_Q(\cdot)$ 把输入问题映射为 $d$ 维向量,并检索出向量与问题向量最接近的 $k$ 个段落。我们用向量点积定义问题与段落的相似度:$$sim(q, p) = E_Q(q)^{\intercal} E_P(p). \qquad (1)$$ 尽管确实存在更具表现力的模型形式来度量问题与段落的相似度,例如由多层交叉注意力构成的网络,但相似度函数必须可分解(decomposable),段落集合的表示才能预先计算。大多数可分解的相似度函数都是欧氏距离($L_2$)的某种变换:例如对单位向量,余弦等价于内积;马氏距离等价于变换空间中的 $L_2$ 距离。内积搜索已被广泛使用和研究,它与余弦相似度及 $L_2$ 距离的联系也是如此(Mussmann and Ermon, 2016; Ram and Gray, 2012)。由于我们的消融研究发现其他相似度函数表现相当(5.2 节;附录 B),我们于是选择更简单的内积函数,通过学习更好的编码器来改进稠密段落检索器。

::: en
Encoders. Although in principle the question and passage encoders can be implemented by any neural networks, in this work we use two independent BERT (Devlin et al., 2019) networks (base, uncased) and take the representation at the [CLS] token as the output, so $d = 768$.
:::

编码器:虽然原则上问题与段落编码器可用任意神经网络实现,本文使用两个独立的 BERT(Devlin et al., 2019)网络(base、uncased),取 [CLS] 词元处的表示作为输出,因此 $d = 768$。

::: en
Inference. During inference time, we apply the passage encoder $E_P$ to all the passages and index them using FAISS (Johnson et al., 2017) offline. FAISS is an extremely efficient, open-source library for similarity search and clustering of dense vectors, which can easily be applied to billions of vectors. Given a question $q$ at run-time, we derive its embedding $v_q = E_Q(q)$ and retrieve the top $k$ passages with embeddings closest to $v_q$.
:::

推理:推理阶段,我们用段落编码器 $E_P$ 处理所有段落,并离线用 FAISS(Johnson et al., 2017)建立索引。FAISS 是极其高效的开源库,用于稠密向量的相似度搜索和聚类,可轻松应用于数十亿规模的向量。运行时给定问题 $q$,我们计算其嵌入 $v_q = E_Q(q)$,检索出嵌入与 $v_q$ 最接近的 top $k$ 个段落。

### 3.2 训练(Training)

::: en
Training the encoders so that the dot-product similarity (Eq. (1)) becomes a good ranking function for retrieval is essentially a metric learning problem (Kulis, 2013). The goal is to create a vector space such that relevant pairs of questions and passages will have smaller distance (i.e., higher similarity) than the irrelevant ones, by learning a better embedding function.
:::

训练编码器使点积相似度(式 (1))成为检索的好排序函数,本质上是一个度量学习(metric learning)问题(Kulis, 2013):目标是通过学习更好的嵌入函数,构造一个向量空间,使相关的问题-段落对距离更小(即相似度更高),不相关的对距离更大。

::: en
Let $D = \{\langle q_i, p_i^+, p_{i,1}^-, \cdots, p_{i,n}^- \rangle\}_{i=1}^m$ be the training data that consists of $m$ instances. Each instance contains one question $q_i$ and one relevant (positive) passage $p_i^+$, along with $n$ irrelevant (negative) passages $p_{i,j}^-$. We optimize the loss function as the negative log likelihood of the positive passage: $$L(q_i, p_i^+, p_{i,1}^-, \cdots, p_{i,n}^-) = -\log \frac{e^{sim(q_i,\, p_i^+)}}{e^{sim(q_i,\, p_i^+)} + \sum_{j=1}^{n} e^{sim(q_i,\, p_{i,j}^-)}} \qquad (2)$$ Positive and negative passages. For retrieval problems, it is often the case that positive examples are available explicitly, while negative examples need to be selected from an extremely large pool. For instance, passages relevant to a question may be given in a QA dataset, or can be found using the answer. All other passages in the collection, while not specified explicitly, can be viewed as irrelevant by default. In practice, how to select negative examples is often overlooked but could be decisive for learning a high-quality encoder. We consider three different types of negatives: (1) Random: any random passage from the corpus; (2) BM25: top passages returned by BM25 which don’t contain the answer but match most question tokens; (3) Gold: positive passages paired with other questions which appear in the training set. We will discuss the impact of different types of negative passages and training schemes in Section 5.2. Our best model uses gold passages from the same mini-batch and one BM25 negative passage. In particular, re-using gold passages from the same batch as negatives can make the computation efficient while achieving great performance. We discuss this approach below.
:::

设训练数据 $D = \{\langle q_i, p_i^+, p_{i,1}^-, \cdots, p_{i,n}^- \rangle\}_{i=1}^m$ 由 $m$ 个实例组成。每个实例包含一个问题 $q_i$、一个相关(正例)段落 $p_i^+$,以及 $n$ 个不相关(负例)段落 $p_{i,j}^-$。我们把损失函数优化为正例段落的负对数似然:$$L(q_i, p_i^+, p_{i,1}^-, \cdots, p_{i,n}^-) = -\log \frac{e^{sim(q_i,\, p_i^+)}}{e^{sim(q_i,\, p_i^+)} + \sum_{j=1}^{n} e^{sim(q_i,\, p_{i,j}^-)}} \qquad (2)$$ 正例与负例段落:对检索问题,正例通常显式可得,而负例需要从极其庞大的候选池中挑选。比如,与问题相关的段落可能直接由问答数据集给出,或可用答案找到;集合中其余段落虽未显式指定,默认都可视为不相关。实践中,如何挑选负例常被忽视,却可能对学到高质量编码器起决定性作用。我们考虑三类负例:(1)Random:语料库中任意随机段落;(2)BM25:BM25 返回的不含答案、但匹配了大部分问题词项的 top 段落;(3)Gold:训练集中与其他问题配对出现的正例段落。我们将在 5.2 节讨论不同类型负例段落与训练方案的影响。我们最好的模型使用来自同一 mini-batch 的 gold 段落和一个 BM25 负例段落。特别地,把同一 batch 中的 gold 段落复用为负例,可在计算高效的同时取得很好的性能,下文讨论这一做法。

::: en
In-batch negatives. Assume that we have $B$ questions in a mini-batch and each one is associated with a relevant passage. Let $Q$ and $P$ be the $(B \times d)$ matrix of question and passage embeddings in a batch of size B. $S = QP^{\intercal}$ is a $(B \times B)$ matrix of similarity scores, where each row of which corresponds to a question, paired with $B$ passages. In this way, we reuse computation and effectively train on $B^2$ $(q_i, p_j)$ question/passage pairs in each batch. Any $(q_i, p_j)$ pair is a positive example when $i = j$, and negative otherwise. This creates $B$ training instances in each batch, where there are $B-1$ negative passages for each question. The trick of in-batch negatives has been used in the full batch setting (Yih et al., 2011) and more recently for mini-batch (Henderson et al., 2017; Gillick et al., 2019). It has been shown to be an effective strategy for learning a dual-encoder model that boosts the number of training examples.
:::

批内负例(in-batch negatives):设一个 mini-batch 里有 $B$ 个问题,每个问题都关联一个相关段落。设 $Q$ 与 $P$ 分别是 batch 大小为 $B$ 的问题与段落嵌入构成的 $(B \times d)$ 矩阵,$S = QP^{\intercal}$ 是 $(B \times B)$ 的相似度得分矩阵,其中每行对应一个问题,与 $B$ 个段落配对。这样我们复用了计算,实际上在每个 batch 里对 $B^2$ 个 $(q_i, p_j)$ 问题/段落对进行训练:当 $i = j$ 时 $(q_i, p_j)$ 是正例,否则为负例。这在每个 batch 中构造出 $B$ 个训练实例,每个问题有 $B-1$ 个负例段落。批内负例的技巧在全量 batch 设定(Yih et al., 2011)中已被使用,近期也被用于 mini-batch(Henderson et al., 2017; Gillick et al., 2019);它已被证明是学习双编码器模型、增加训练样本数量的有效策略。

### 4 实验设置(Experimental Setup)

::: en
In this section, we describe the data we used for experiments and the basic setup.
:::

本节描述实验所用数据与基本设置。

### 4.1 维基百科数据预处理(Wikipedia Data Pre-processing)

::: en
Following (Lee et al., 2019), we use the English Wikipedia dump from Dec. 20, 2018 as the source documents for answering questions. We first apply the pre-processing code released in DrQA (Chen et al., 2017) to extract the clean, text-portion of articles from the Wikipedia dump. This step removes semi-structured data, such as tables, infoboxes, lists, as well as the disambiguation pages. We then split each article into multiple, disjoint text blocks of 100 words as passages, serving as our basic retrieval units, following (Wang et al., 2019), which results in 21,015,324 passages in the end.5 Each passage is also prepended with the title of the Wikipedia article where the passage is from, along with an [SEP] token.
:::

遵循(Lee et al., 2019),我们使用 2018 年 12 月 20 日的英文 Wikipedia dump 作为回答问题的源文档。先用 DrQA(Chen et al., 2017)发布的预处理代码从 Wikipedia dump 中抽取文章干净的正文部分;这一步会去掉表格、信息框(infobox)、列表等半结构化数据以及消歧义页面。然后按照(Wang et al., 2019),把每篇文章切成互不重叠的 100 词文本块作为段落、作为基本检索单元,最终得到 21,015,324 个段落。5 每个段落还会在开头加上其来源 Wikipedia 文章的标题和一个 [SEP] 词元。

### 4.2 问答数据集(Question Answering Datasets)

::: en
We use the same five QA datasets and training/dev/testing splitting method as in previous work (Lee et al., 2019). Below we briefly describe each dataset and refer readers to their paper for the details of data preparation. Natural Questions (NQ) (Kwiatkowski et al., 2019) was designed for end-to-end question answering. The questions were mined from real Google search queries and the answers were spans in Wikipedia articles identified by annotators. TriviaQA (Joshi et al., 2017) contains a set of trivia questions with answers that were originally scraped from the Web.
:::

我们沿用与先前工作(Lee et al., 2019)相同的五个问答数据集和训练/开发/测试划分方法,下文简要介绍每个数据集,数据准备细节参见其论文。Natural Questions(NQ)(Kwiatkowski et al., 2019)为端到端问答而设计:问题挖掘自真实的 Google 搜索查询,答案是标注者在 Wikipedia 文章中圈出的片段。TriviaQA(Joshi et al., 2017)包含一组 trivia 问题,答案最初从 Web 抓取。

::: en
WebQuestions (WQ) (Berant et al., 2013) consists of questions selected using Google Suggest API, where the answers are entities in Freebase. CuratedTREC (TREC) (Baudiˇs and ˇSediv`y, 2015) sources questions from TREC QA tracks as well as various Web sources and is intended for open-domain QA from unstructured corpora.
:::

WebQuestions(WQ)(Berant et al., 2013)的问题通过 Google Suggest API 挑选,答案是 Freebase 中的实体。CuratedTREC(TREC)(Baudiš and Šedivý, 2015)的问题来自 TREC 问答跟踪任务以及各种 Web 来源,面向从非结构化语料的开放域问答。

::: en
5However, Wang et al. (2019) also propose splitting documents into overlapping passages, which we do not find advantageous compared to the non-overlapping version.
:::

**脚注** 脚注 5:不过,Wang et al. (2019) 也提出把文档切成相互重叠的段落,我们发现它与不重叠版本相比并无优势。

::: en
Table 1: Number of questions in each QA dataset. The two columns of Train denote the original training examples in the dataset and the actual questions used for training DPR after filtering. See text for more details.
:::

表 1:各问答数据集的问题数量。Train 的两列分别表示数据集中原始训练样本,以及过滤后实际用于训练 DPR 的问题。更多细节见正文。

::: en
SQuAD v1.1 (Rajpurkar et al., 2016) is a popular benchmark dataset for reading comprehension. Annotators were presented with a Wikipedia paragraph, and asked to write questions that could be answered from the given text. Although SQuAD has been used previously for open-domain QA research, it is not ideal because many questions lack context in absence of the provided paragraph. We still include it in our experiments for providing a fair comparison to previous work and we will discuss more in Section 5.1.
:::

SQuAD v1.1(Rajpurkar et al., 2016)是流行的阅读理解基准数据集:标注者看到一段 Wikipedia 段落后,写出能从给定文本回答的问题。尽管 SQuAD 此前已被用于开放域问答研究,它并不理想,因为脱离所给段落后,许多问题缺乏上下文。为了与先前工作公平比较,我们仍将其纳入实验,并在 5.1 节进一步讨论。

::: en
Selection of positive passages. Because only pairs of questions and answers are provided in TREC, WebQuestions and TriviaQA6, we use the highest-ranked passage from BM25 that contains the answer as the positive passage. If none of the top 100 retrieved passages has the answer, the question will be discarded. For SQuAD and Natural Questions, since the original passages have been split and processed differently than our pool of candidate passages, we match and replace each gold passage with the corresponding passage in the candidate pool.7 We discard the questions when the matching is failed due to different Wikipedia versions or pre-processing. Table 1 shows the number of questions in training/dev/test sets for all the datasets and the actual questions used for training the retriever.
:::

正例段落的挑选:由于 TREC、WebQuestions 和 TriviaQA6 只提供问题-答案对,我们用 BM25 检索结果中排名最高且包含答案的段落作为正例段落;若 top 100 检索段落都不含答案,该问题将被丢弃。对 SQuAD 和 Natural Questions,由于其原始段落的切分与处理方式不同于我们的候选段落池,我们把每个 gold 段落匹配并替换为候选池中对应的段落。7 当因 Wikipedia 版本或预处理不同而匹配失败时,相应问题会被丢弃。表 1 给出所有数据集训练/开发/测试集的问题数量,以及实际用于训练检索器的问题数量。

### 5 实验:段落检索(Experiments: Passage Retrieval)

::: en
In this section, we evaluate the retrieval performance of our Dense Passage Retriever (DPR), along with analysis on how its output differs from traditional retrieval methods, the effects of different training schemes and the run-time efficiency.
:::

本节评测稠密段落检索器(DPR)的检索性能,并分析其输出与传统检索方法的差异、不同训练方案的影响以及运行时效率。

::: en
6We use the unfiltered TriviaQA version and discard the noisy evidence documents mined from Bing. 7The improvement of using gold contexts over passages that contain answers is small. See Section 5.2 and Appendix A.
:::

**脚注** 脚注 6:我们使用未过滤的 TriviaQA 版本,并丢弃从 Bing 挖掘的含噪证据文档。脚注 7:使用 gold 上下文相比使用包含答案的段落,提升很小,见 5.2 节与附录 A。

::: en
The DPR model used in our main experiments is trained using the in-batch negative setting (Section 3.2) with a batch size of 128 and one additional BM25 negative passage per question. We trained the question and passage encoders for up to 40 epochs for large datasets (NQ, TriviaQA, SQuAD) and 100 epochs for small datasets (TREC, WQ), with a learning rate of $10^{-5}$ using Adam, linear scheduling with warm-up and dropout rate 0.1. While it is good to have the flexibility to adapt the retriever to each dataset, it would also be desirable to obtain a single retriever that works well across the board. To this end, we train a multi-dataset encoder by combining training data from all datasets excluding SQuAD.8 In addition to DPR, we also present the results of BM25, the traditional retrieval method9 and BM25+DPR, using a linear combination of their scores as the new ranking function. Specifically, we obtain two initial sets of top-2000 passages based on BM25 and DPR, respectively, and rerank the union of them using $\text{BM25}(q, p) + \lambda \cdot \text{sim}(q, p)$ as the ranking function. We used $\lambda = 1.1$ based on the retrieval accuracy in the development set.
:::

我们主实验使用的 DPR 模型以批内负例设定(3.2 节)训练,batch size 为 128,每个问题额外加一个 BM25 负例段落。问题与段落编码器的训练:大数据集(NQ、TriviaQA、SQuAD)最多 40 个 epoch,小数据集(TREC、WQ)100 个 epoch;学习率 $10^{-5}$,使用 Adam、带预热的线性调度(warm-up),dropout 率 0.1。虽然让检索器适配每个数据集很好,但若能有一个在所有数据集上都好用的单一检索器则更理想。为此,我们合并除 SQuAD 外所有数据集的训练数据,训练一个多数据集(multi-dataset)编码器。8 除 DPR 外,我们还给出 BM25 这一传统检索方法9 以及 BM25+DPR 的结果,后者用两者得分的线性组合作为新的排序函数:分别基于 BM25 和 DPR 各取一组 top-2000 段落,再以 $\text{BM25}(q, p) + \lambda \cdot \text{sim}(q, p)$ 为排序函数对其并集重排;$\lambda = 1.1$,依据开发集上的检索准确率选定。

### 5.1 主要结果(Main Results)

::: en
Table 2 compares different passage retrieval systems on five QA datasets, using the top-k accuracy ($k \in \{20, 100\}$). With the exception of SQuAD, DPR performs consistently better than BM25 on all datasets. The gap is especially large when $k$ is small (e.g., 78.4% vs. 59.1% for top-20 accuracy on Natural Questions). When training with multiple datasets, TREC, the smallest dataset of the five, benefits greatly from more training examples. In contrast, Natural Questions and WebQuestions improve modestly and TriviaQA degrades slightly. Results can be improved further in some cases by combining DPR with BM25 in both single- and multi-dataset settings.
:::

表 2 用 top-k 准确率($k \in \{20, 100\}$)在五个问答数据集上比较不同段落检索系统。除 SQuAD 外,DPR 在所有数据集上都稳定优于 BM25;当 $k$ 较小时差距尤其大(例如 Natural Questions 的 top-20 准确率为 78.4% 对 59.1%)。用多个数据集训练时,五个数据集中最小的 TREC 从更多训练样本中获益最大;相比之下,Natural Questions 与 WebQuestions 改善有限,TriviaQA 略有下降。在单数据集与多数据集两种设定下,把 DPR 与 BM25 结合,在某些情况下还能进一步提升结果。

::: en
8SQuAD is limited to a small set of Wikipedia documents and thus introduces unwanted bias. We will discuss this issue more in Section 5.1. 9Lucene implementation. BM25 parameters $b = 0.4$ (document length normalization) and $k_1 = 0.9$ (term frequency scaling) are tuned using development sets.
:::

**脚注** 脚注 8:SQuAD 仅限于少量 Wikipedia 文档,因此会引入多余的偏差,我们将在 5.1 节进一步讨论。脚注 9:Lucene 实现。BM25 参数 $b = 0.4$(文档长度归一化)与 $k_1 = 0.9$(词频缩放)用开发集调得。

::: en
Table 2: Top-20 & Top-100 retrieval accuracy on test sets, measured as the percentage of top 20/100 retrieved passages that contain the answer. Single and Multi denote that our Dense Passage Retriever (DPR) was trained using individial or combined training datasets (all the datasets excluding SQuAD). See text for more details.
:::

表 2:测试集上的 Top-20 与 Top-100 检索准确率,以 top 20/100 检索段落中包含答案的比例衡量。Single 与 Multi 表示我们的稠密段落检索器(DPR)分别用单个或合并的训练数据集(除 SQuAD 外的全部数据集)训练。更多细节见正文。

::: en
Figure 1: Retriever top-k accuracy with different numbers of training examples used in our dense passage retriever vs BM25. The results are measured on the development set of Natural Questions. Our DPR trained using 1,000 examples already outperforms BM25.
:::

图 1:稠密段落检索器使用不同数量训练样本时,检索器 top-k 准确率与 BM25 的对比。结果在 Natural Questions 开发集上测量。只用 1,000 个样本训练的 DPR 已超过 BM25。

::: en
We conjecture that the lower performance on SQuAD is due to two reasons. First, the annotators wrote questions after seeing the passage. As a result, there is a high lexical overlap between passages and questions, which gives BM25 a clear advantage. Second, the data was collected from only 500+ Wikipedia articles and thus the distribution of training examples is extremely biased, as argued previously by Lee et al. (2019).
:::

我们猜测 SQuAD 上成绩偏低有两个原因。其一,标注者是先看到段落再写问题,因此段落与问题词汇重叠很高,这给了 BM25 明显优势;其二,数据只采集自 500 多篇 Wikipedia 文章,训练样本分布极度偏斜,正如 Lee et al. (2019) 此前所论证的。

### 5.2 模型训练的消融研究(Ablation Study on Model Training)

::: en
To understand further how different model training options affect the results, we conduct several additional experiments and discuss our findings below.
:::

为了进一步理解不同模型训练选项如何影响结果,我们做了若干额外实验,并在下文讨论发现。

::: en
Sample efficiency. We explore how many training examples are needed to achieve good passage retrieval performance. Figure 1 illustrates the top-k retrieval accuracy with respect to different numbers of training examples, measured on the development set of Natural Questions. As is shown, a dense passage retriever trained using only 1,000 examples already outperforms BM25. This suggests that with a general pretrained language model, it is possible to train a high-quality dense retriever with a small number of question–passage pairs. Adding more training examples (from 1k to 59k) further improves the retrieval accuracy consistently.
:::

样本效率:我们探究需要多少训练样本才能取得好的段落检索性能。图 1 展示了在 Natural Questions 开发集上,不同训练样本数量对应的 top-k 检索准确率。如图所示,仅用 1,000 个样本训练的稠密段落检索器就已超过 BM25。这表明,有了通用预训练语言模型,用少量问题-段落对就能训练出高质量的稠密检索器;继续增加训练样本(从 1k 到 59k)还能持续提升检索准确率。

::: en
In-batch negative training. We test different training schemes on the development set of Natural Questions and summarize the results in Table 3. The top block is the standard 1-of-$N$ training setting, where each question in the batch is paired with a positive passage and its own set of $n$ negative passages (Eq. (2)). We find that the choice of negatives — random, BM25 or gold passages (positive passages from other questions) — does not impact the top-k accuracy much in this setting when $k \ge 20$. The middle bock is the in-batch negative training (Section 3.2) setting. We find that using a similar configuration (7 gold negative passages), in-batch negative training improves the results substantially. The key difference between the two is whether the gold negative passages come from the same batch or from the whole training set. Effectively, in-batch negative training is an easy and memory-efficient way to reuse the negative examples already in the batch rather than creating new ones. It produces more pairs and thus increases the number of training examples, which might contribute to the good model performance. As a result, accuracy consistently improves as the batch size grows. Finally, we explore in-batch negative training with additional “hard” negative passages that have high BM25 scores given the question, but do not contain the answer string (the bottom block). These additional passages are used as negative passages for all questions in the same batch. We find that adding a single BM25 negative passage improves the result substantially while adding two does not help further.
:::

批内负例训练:我们在 Natural Questions 开发集上测试不同训练方案,结果汇总于表 3。顶部块是标准的 1-of-$N$ 训练设定:batch 中每个问题配一个正例段落及其自己的一组 $n$ 个负例段落(式 (2))。我们发现,当 $k \geq 20$ 时,负例的选择——random、BM25 或 gold 段落(来自其他问题的正例段落)——在该设定下对 top-k 准确率影响不大。中间块是批内负例训练(3.2 节)设定:在类似配置(7 个 gold 负例段落)下,批内负例训练大幅提升结果。两者的关键差异在于 gold 负例段落来自同一 batch 还是整个训练集。实际上,批内负例训练是一种简单且省内存的方式,复用 batch 中已有的负例而不必新建;它产出更多配对、从而增加训练样本数量,这可能是模型性能好的原因之一。因此,随着 batch size 增大,准确率持续提升。最后,我们探索在批内负例训练基础上加入「难」负例段落(底部块):这些段落给定问题后 BM25 得分很高,但不包含答案字符串,被用作同一 batch 中所有问题的负例段落。我们发现,加入一个 BM25 负例段落即可大幅改善结果,加两个则不再有帮助。

::: en
Impact of gold passages. We use passages that match the gold contexts in the original datasets (when available) as positive examples (Section 4.2). Our experiments on Natural Questions show that switching to distantly-supervised passages (using the highest-ranked BM25 passage that contains the answer), has only a small impact: 1 point lower top-k accuracy for retrieval. Appendix A contains more details.
:::

金标段落的影响:我们使用与原数据集中 gold 上下文相匹配的段落(如有)作为正例(4.2 节)。在 Natural Questions 上的实验表明,改用远程监督(distantly-supervised)段落(用包含答案的 BM25 最高排名段落)影响很小:检索 top-k 准确率只低 1 个点。附录 A 包含更多细节。

::: en
Table 3: Comparison of different training schemes, measured as top-k retrieval accuracy on Natural Questions (development set). #N: number of negative examples, IB: in-batch training. G.+BM25(1) and G.+BM25(2) denote in-batch training with 1 or 2 additional BM25 negatives, which serve as negative passages for all questions in the batch.
:::

表 3:不同训练方案的比较,以 Natural Questions(开发集)上的 top-k 检索准确率衡量。#N:负例数量;IB:批内训练。G.+BM25(1) 与 G.+BM25(2) 表示批内训练分别额外加 1 或 2 个 BM25 负例,它们充当 batch 中所有问题的负例段落。

::: en
Similarity and loss. Besides dot product, cosine and Euclidean $L_2$ distance are also commonly used as decomposable similarity functions. We test these alternatives and find that $L_2$ performs comparable to dot product, and both of them are superior to cosine. Similarly, in addition to negative log-likelihood, a popular option for ranking is triplet loss, which compares a positive passage and a negative one directly with respect to a question (Burges et al., 2005). Our experiments show that using triplet loss does not affect the results much. More details can be found in Appendix B.
:::

相似度与损失:除点积外,余弦和欧氏 $L_2$ 距离也是常用的可分解相似度函数。我们测试了这些替代方案,发现 $L_2$ 与点积表现相当,且都优于余弦。类似地,除负对数似然外,排序的一个常用选项是三元组损失(triplet loss),它直接针对问题比较一个正例段落与一个负例段落(Burges et al., 2005)。实验表明使用三元组损失对结果影响不大,更多细节见附录 B。

::: en
Cross-dataset generalization. One interesting question regarding DPR’s discriminative training is how much performance degradation it may suffer from a non-iid setting. In other words, can it still generalize well when directly applied to a different dataset without additional fine-tuning? To test the cross-dataset generalization, we train DPR on Natural Questions only and test it directly on the smaller WebQuestions and CuratedTREC datasets. We find that DPR generalizes well, with 3-5 points loss from the best performing fine-tuned model in top-20 retrieval accuracy (69.9/86.3 vs. 75.0/89.1 for WebQuestions and TREC, respectively), while still greatly outperforming the BM25 baseline (55.0/70.9).
:::

跨数据集泛化:关于 DPR 的判别式训练,一个有趣的问题是它在非独立同分布(non-iid)设定下会有多大性能损失。换言之,直接应用到另一个数据集而不做额外微调,它还能泛化得好吗?为检验跨数据集泛化,我们只在 Natural Questions 上训练 DPR,再直接在更小的 WebQuestions 和 CuratedTREC 数据集上测试。我们发现 DPR 泛化良好:top-20 检索准确率比各自微调后的最佳模型低 3–5 个点(WebQuestions 与 TREC 分别为 69.9/86.3 对 75.0/89.1),同时仍大幅超过 BM25 基线(55.0/70.9)。

### 5.3 定性分析(Qualitative Analysis)

::: en
Although DPR performs better than BM25 in general, passages retrieved by these two methods differ qualitatively. Term-matching methods like BM25 are sensitive to highly selective keywords and phrases, while DPR captures lexical variations or semantic relationships better. See Appendix C for examples and more discussion.
:::

虽然 DPR 总体上优于 BM25,两种方法检索出的段落存在质性差异。BM25 这类词项匹配方法对高选择性的关键词和短语敏感,而 DPR 能更好地捕捉词汇变化或语义关系。例子与更多讨论见附录 C。

### 5.4 运行时效率(Run-time Efficiency)

::: en
The main reason that we require a retrieval component for open-domain QA is to reduce the number of candidate passages that the reader needs to consider, which is crucial for answering user’s questions in real-time. We profiled the passage retrieval speed on a server with Intel Xeon CPU E5-2698 v4 @ 2.20GHz and 512GB memory. With the help of FAISS in-memory index for real-valued vectors10, DPR can be made incredibly efficient, processing 995.0 questions per second, returning top 100 passages per question. In contrast, BM25/Lucene (implemented in Java, using file index) processes 23.7 questions per second per CPU thread.
:::

开放域问答需要检索组件,主要是为了减少阅读器需要考虑的候选段落数量,这对实时回答用户问题至关重要。我们在一台配备 Intel Xeon CPU E5-2698 v4 @ 2.20GHz、512GB 内存的服务器上测量了段落检索速度。借助 FAISS 的实值向量内存索引10,DPR 可以做到极其高效:每秒处理 995.0 个问题,每个问题返回 top 100 段落。相比之下,BM25/Lucene(用 Java 实现、使用文件索引)每个 CPU 线程每秒处理 23.7 个问题。

::: en
On the other hand, the time required for building an index for dense vectors is much longer. Computing dense embeddings on 21-million passages is resource intensive, but can be easily parallelized, taking roughly 8.8 hours on 8 GPUs. However, building the FAISS index on 21-million vectors on a single server takes 8.5 hours. In comparison, building an inverted index using Lucene is much cheaper and takes only about 30 minutes in total.
:::

另一方面,为稠密向量建立索引所需的时间长得多。对 2100 万段落计算稠密嵌入很耗资源,但很容易并行,在 8 块 GPU 上约需 8.8 小时;而在单台服务器上对 2100 万向量构建 FAISS 索引需要 8.5 小时。相比之下,用 Lucene 建倒排索引便宜得多,总共只需约 30 分钟。

### 6 实验:问答(Experiments: Question Answering)

::: en
In this section, we experiment with how different passage retrievers affect the final QA accuracy.
:::

本节实验不同的段落检索器如何影响最终问答准确率。

### 6.1 端到端问答系统(End-to-end QA System)

::: en
We implement an end-to-end question answering system in which we can plug different retriever systems directly. Besides the retriever, our QA system consists of a neural reader that outputs the answer to the question. Given the top $k$ retrieved passages (up to 100 in our experiments), the reader assigns a passage selection score to each passage. In addition, it extracts an answer span from each passage and assigns a span score. The best span from the passage with the highest passage selection score is chosen as the final answer. The passage selection model serves as a reranker through cross-attention between the question and the passage. Although cross-attention is not feasible for retrieving relevant passages in a large corpus due to its non-decomposable nature, it has more capacity than the dual-encoder model $\text{sim}(q, p)$ as in Eq. (1). Applying it to selecting the passage from a small number of retrieved candidates has been shown to work well (Wang et al., 2019, 2018; Lin et al., 2018).
:::

我们实现了一个可即插即用不同检索器的端到端问答系统。除检索器外,系统还包含一个输出答案的神经阅读器。给定检索到的 top $k$ 段落(实验中最多 100 个),阅读器为每个段落打一个段落选择分(passage selection score);此外,它从每个段落抽取一个答案片段并赋予片段分(span score)。段落选择分最高段落中的最佳片段被选为最终答案。段落选择模型通过问题与段落间的交叉注意力(cross-attention)充当重排序器(reranker):虽然交叉注意力因其不可分解性无法用于在大语料中检索相关段落,但它比式 (1) 中双编码器模型 $\text{sim}(q, p)$ 容量更大。已有工作表明,把它用于从少量候选段落中挑选段落效果很好(Wang et al., 2019, 2018; Lin et al., 2018)。

::: en
10FAISS configuration: we used HNSW index type on CPU, neighbors to store per node = 512, construction time search depth = 200, search depth = 128.
:::

**脚注** 脚注 10:FAISS 配置:CPU 上使用 HNSW 索引类型,每个节点存储的邻居数 = 512,构建时搜索深度 = 200,搜索深度 = 128。

::: en
Specifically, let $P_i \in \mathbb{R}^{L \times h}$ ($1 \leq i \leq k$) be a BERT (base, uncased in our experiments) representation for the $i$-th passage, where $L$ is the maximum length of the passage and $h$ the hidden dimension. The probabilities of a token being the starting/ending positions of an answer span and a passage being selected are defined as: $$P_{\text{start},i}(s) = \text{softmax}\left(P_i w_{\text{start}}\right)_s, \qquad (3)$$ $$P_{\text{end},i}(t) = \text{softmax}\left(P_i w_{\text{end}}\right)_t, \qquad (4)$$ $$P_{\text{selected}}(i) = \text{softmax}\left(\hat{P}^{\intercal} w_{\text{selected}}\right)_i, \qquad (5)$$
:::

具体地,设 $P_i \in \mathbb{R}^{L \times h}$($1 \leq i \leq k$)为第 $i$ 个段落的 BERT(实验中为 base、uncased)表示,其中 $L$ 是段落最大长度,$h$ 是隐藏维度。词元成为答案片段起点/终点的概率,以及段落被选中的概率,定义为:$$P_{\text{start},i}(s) = \text{softmax}\left(P_i w_{\text{start}}\right)_s, \qquad (3)$$ $$P_{\text{end},i}(t) = \text{softmax}\left(P_i w_{\text{end}}\right)_t, \qquad (4)$$ $$P_{\text{selected}}(i) = \text{softmax}\left(\hat{P}^{\intercal} w_{\text{selected}}\right)_i, \qquad (5)$$

::: en
where $\hat{P} = [P_1^{[\text{CLS}]}, \ldots, P_k^{[\text{CLS}]}] \in \mathbb{R}^{h \times k}$ and $w_{\text{start}}, w_{\text{end}}, w_{\text{selected}} \in \mathbb{R}^h$ are learnable vectors. We compute a span score of the $s$-th to $t$-th words from the $i$-th passage as $P_{\text{start},i}(s) \times P_{\text{end},i}(t)$, and a passage selection score of the $i$-th passage as $P_{\text{selected}}(i)$. During training, we sample one positive and $\tilde{m}-1$ negative passages from the top 100 passages returned by the retrieval system (BM25 or DPR) for each question. $\tilde{m}$ is a hyper-parameter and we use $\tilde{m} = 24$ in all the experiments. The training objective is to maximize the marginal log-likelihood of all the correct answer spans in the positive passage (the answer string may appear multiple times in one passage), combined with the log-likelihood of the positive passage being selected. We use the batch size of 16 for large (NQ, TriviaQA, SQuAD) and 4 for small (TREC, WQ) datasets, and tune $k$ on the development set. For experiments on small datasets under the Multi setting, in which using other datasets is allowed, we fine-tune the reader trained on Natural Questions to the target dataset. All experiments were done on eight 32GB GPUs.
:::

其中 $\hat{P} = [P_1^{\text{[CLS]}}, \ldots, P_k^{\text{[CLS]}}] \in \mathbb{R}^{h \times k}$,而 $w_{\text{start}}, w_{\text{end}}, w_{\text{selected}} \in \mathbb{R}^h$ 是可学习向量。第 $i$ 个段落中第 $s$ 到第 $t$ 个词的片段分记为 $P_{\text{start},i}(s) \times P_{\text{end},i}(t)$,第 $i$ 个段落的段落选择分记为 $P_{\text{selected}}(i)$。训练时,对每个问题,我们从检索系统(BM25 或 DPR)返回的 top 100 段落中采样 1 个正例和 $\tilde{m}-1$ 个负例段落。$\tilde{m}$ 是超参数,所有实验中取 $\tilde{m} = 24$。训练目标是最大化正例段落中所有正确答案片段的边际对数似然(答案字符串可能在同一段落中出现多次),并结合正例段落被选中的对数似然。大数据集(NQ、TriviaQA、SQuAD)使用 batch size 16,小数据集(TREC、WQ)使用 4,$k$ 在开发集上调整。对允许使用其他数据集的 Multi 设定下的小数据集实验,我们把在 Natural Questions 上训练的阅读器微调到目标数据集。所有实验都在 8 块 32GB GPU 上完成。

### 6.2 结果(Results)

::: en
Table 4 summarizes our final end-to-end QA results, measured by exact match with the reference answer after minor normalization as in (Chen et al., 2017; Lee et al., 2019). From the table, we can see that higher retriever accuracy typically leads to better final QA results: in all cases except SQuAD, answers extracted from the passages retrieved by DPR are more likely to be correct, compared to those from BM25. For large datasets like NQ and TriviaQA, models trained using multiple datasets (Multi) perform comparably to those trained using the individual training set (Single). Conversely, on smaller datasets like WQ and TREC, the multi-dataset setting has a clear advantage. Overall, our DPR-based models outperform the previous state-of-the-art results on four out of the five datasets, with 1% to 12% absolute differences in exact match accuracy. It is interesting to contrast our results to those of ORQA (Lee et al., 2019) and also the concurrently developed approach, REALM (Guu et al., 2020). While both methods include additional pretraining tasks and employ an expensive end-to-end training regime, DPR manages to outperform them on both NQ and TriviaQA, simply by focusing on learning a strong passage retrieval model using pairs of questions and answers. The additional pretraining tasks are likely more useful only when the target training sets are small. Although the results of DPR on WQ and TREC in the single-dataset setting are less competitive, adding more question–answer pairs helps boost the performance, achieving the new state of the art.
:::

表 4 汇总了最终端到端问答结果,以轻微归一化后与参考答案的精确匹配(exact match)衡量(如 (Chen et al., 2017; Lee et al., 2019))。从表中可以看到,更高的检索器准确率通常带来更好的最终问答结果:除 SQuAD 外的所有情形下,从 DPR 检索段落中抽取的答案比从 BM25 段落中抽取的更可能正确。对 NQ、TriviaQA 这类大数据集,多数据集训练(Multi)与单数据集训练(Single)表现相当;相反,在 WQ、TREC 这类小数据集上,多数据集设定优势明显。总体而言,基于 DPR 的模型在五个数据集中的四个上超过此前最先进结果,精确匹配准确率绝对提升 1% 到 12%。把我们的结果与 ORQA(Lee et al., 2019)以及同期开展的 REALM(Guu et al., 2020)对比很有意思:两种方法都包含额外预训练任务并采用昂贵的端到端训练流程,而 DPR 仅靠专注于用问题-答案对学习一个强段落检索模型,就在 NQ 和 TriviaQA 上都超过了它们;额外预训练任务可能只有当目标训练集很小时才更有用。尽管单数据集设定下 DPR 在 WQ 和 TREC 上竞争力稍弱,但加入更多问题-答案对能提升性能,达到新的最先进水平。

::: en
Table 4: End-to-end QA (Exact Match) Accuracy. The first block of results are copied from their cited papers. REALMWiki and REALMNews are the same model but pretrained on Wikipedia and CC-News, respectively. Single and Multi denote that our Dense Passage Retriever (DPR) is trained using individual or combined training datasets (all except SQuAD). For WQ and TREC in the Multi setting, we fine-tune the reader trained on NQ.
:::

表 4:端到端问答(精确匹配)准确率。第一块结果复制自其引用论文。REALMWiki 与 REALMNews 是同一模型,分别预训练于 Wikipedia 与 CC-News。Single 与 Multi 表示我们的稠密段落检索器(DPR)分别用单个或合并的训练数据集(除 SQuAD 外全部)训练;对 Multi 设定下的 WQ 与 TREC,我们微调在 NQ 上训练的阅读器。

::: en
To compare our pipeline training approach with joint learning, we run an ablation on Natural Questions where the retriever and reader are jointly trained, following Lee et al. (2019). This approach obtains a score of 39.8 EM, which suggests that our strategy of training a strong retriever and reader in isolation can leverage effectively available supervision, while outperforming a comparable joint training approach with a simpler design (Appendix D). One thing worth noticing is that our reader does consider more passages compared to ORQA, although it is not completely clear how much more time it takes for inference. While DPR processes up to 100 passages for each question, the reader is able to fit all of them into one batch on a single 32GB GPU, thus the latency remains almost identical to the single passage case (around 20ms). The exact impact on throughput is harder to measure: ORQA uses 2-3x longer passages compared to DPR (288 word pieces compared to our 100 tokens) and the computational complexity is superlinear in passage length. We also note that we found $k = 50$ to be optimal for NQ, and $k = 10$ leads to only marginal loss in exact match accuracy (40.8 vs. 41.5 EM on NQ), which should be roughly comparable to ORQA’s 5-passage setup.
:::

为了把我们的流水线式训练方法与联合学习比较,我们在 Natural Questions 上做了消融实验,按照 Lee et al. (2019) 联合训练检索器与阅读器。该方法得到 39.8 EM,说明我们分别训练强检索器与强阅读器的策略能有效利用现有监督信号,同时以更简单的设计超过可类比的联合训练方法(附录 D)。值得注意的是,我们的阅读器考虑的段落数确实比 ORQA 多,尽管推理要多花多少时间并不完全清楚:DPR 每个问题最多处理 100 个段落,但阅读器能把它们全部放进单块 32GB GPU 的一个 batch,因此延迟与单段落情形几乎相同(约 20ms)。对吞吐量的确切影响更难衡量:ORQA 使用的段落比 DPR 长 2-3 倍(288 个 word piece 对我们的 100 个词元),且计算复杂度随段落长度超线性增长。我们还注意到,$k = 50$ 对 NQ 最优,$k = 10$ 只造成很小的精确匹配损失(NQ 上 40.8 对 41.5 EM),应大致可与 ORQA 的 5 段落设定相比。

### 7 相关工作(Related Work)

::: en
Passage retrieval has been an important component for open-domain QA (Voorhees, 1999). It not only effectively reduces the search space for answer extraction, but also identifies the support context for users to verify the answer. Strong sparse vector space models like TF-IDF or BM25 have been used as the standard method applied broadly to various QA tasks (e.g., Chen et al., 2017; Yang et al., 2019a,b; Nie et al., 2019; Min et al., 2019a; Wolfson et al., 2020). Augmenting text-based retrieval with external structured information, such as knowledge graph and Wikipedia hyperlinks, has also been explored recently (Min et al., 2019b; Asai et al., 2020).
:::

段落检索一直是开放域问答的重要组件(Voorhees, 1999):它不仅有效缩小答案抽取的搜索空间,还为用户验证答案提供支持上下文。TF-IDF 或 BM25 这类强稀疏向量空间模型被当作标准方法,广泛应用于各种问答任务(如 Chen et al., 2017; Yang et al., 2019a,b; Nie et al., 2019; Min et al., 2019a; Wolfson et al., 2020)。用知识图谱、Wikipedia 超链接等外部结构化信息增强基于文本的检索,近期也有探索(Min et al., 2019b; Asai et al., 2020)。

::: en
The use of dense vector representations for retrieval has a long history since Latent Semantic Analysis (Deerwester et al., 1990). Using labeled pairs of queries and documents, discriminatively trained dense encoders have become popular recently (Yih et al., 2011; Huang et al., 2013; Gillick et al., 2019), with applications to cross-lingual document retrieval, ad relevance prediction, Web search and entity retrieval. Such approaches complement the sparse vector methods as they can potentially give high similarity scores to semantically relevant text pairs, even without exact token matching. The dense representation alone, however, is typically inferior to the sparse one. While not the focus of this work, dense representations from pretrained models, along with cross-attention mechanisms, have also been shown effective in passage or dialogue re-ranking tasks (Nogueira and Cho, 2019; Humeau et al., 2020). Finally, a concurrent work (Khattab and Zaharia, 2020) demonstrates the feasibility of full dense retrieval in IR tasks. Instead of employing the dual-encoder framework, they introduced a late-interaction operator on top of the BERT encoders.
:::

自潜在语义分析(Latent Semantic Analysis)(Deerwester et al., 1990)以来,用稠密向量表示做检索有很长的历史。利用带标注的查询-文档对,判别式训练的稠密编码器近来流行起来(Yih et al., 2011; Huang et al., 2013; Gillick et al., 2019),应用于跨语言文档检索、广告相关性预测、Web 搜索和实体检索。这类方法与稀疏向量方法互补:即使没有精确词项匹配,也可能给语义相关的文本对打出高相似度分。然而单独使用稠密表示通常不如稀疏表示。虽然不是本文重点,来自预训练模型的稠密表示配合交叉注意力机制,也已被证明在段落或对话重排序任务中有效(Nogueira and Cho, 2019; Humeau et al., 2020)。最后,同期工作(Khattab and Zaharia, 2020)证明了在 IR 任务中完全稠密检索的可行性:他们没有采用双编码器框架,而是在 BERT 编码器之上引入了后期交互(late-interaction)算子。

::: en
Dense retrieval for open-domain QA has been explored by Das et al. (2019), who propose to retrieve relevant passages iteratively using reformulated question vectors. As an alternative approach that skips passage retrieval, Seo et al. (2019) propose to encode candidate answer phrases as vectors and directly retrieve the answers to the input questions efficiently. Using additional pretraining with the objective that matches surrogates of questions and relevant passages, Lee et al. (2019) jointly train the question encoder and reader. Their approach outperforms the BM25 plus reader paradigm on multiple open-domain QA datasets in QA accuracy, and is further extended by REALM (Guu et al., 2020), which includes tuning the passage encoder asynchronously by re-indexing the passages during training. The pretraining objective has also recently been improved by Xiong et al. (2020b). In contrast, our model provides a simple and yet effective solution that shows stronger empirical performance, without relying on additional pretraining or complex joint training schemes.
:::

Das et al. (2019) 探索了面向开放域问答的稠密检索,提出用改写后的问题向量迭代检索相关段落。作为跳过段落检索的另一种思路,Seo et al. (2019) 提出把候选答案短语编码为向量,直接高效检索输入问题的答案。Lee et al. (2019) 用匹配问题替身与相关段落的预训练目标做额外预训练,并联合训练问题编码器与阅读器;该方法在多个开放域问答数据集的问答准确率上超过「BM25+阅读器」范式,随后被 REALM(Guu et al., 2020)进一步扩展——后者在训练中通过重排段落索引来异步微调段落编码器。预训练目标近来也被 Xiong et al. (2020b) 改进。相比之下,我们的模型提供了一个简单而有效的方案,实证性能更强,且不依赖额外预训练或复杂的联合训练方案。

::: en
DPR has also been used as an important module in very recent work. For instance, extending the idea of leveraging hard negatives, Xiong et al. (2020a) use the retrieval model trained in the previous iteration to discover new negatives and construct a different set of examples in each training iteration. Starting from our trained DPR model, they show that the retrieval performance can be further improved. Recent work (Izacard and Grave, 2020; Lewis et al., 2020b) have also shown that DPR can be combined with generation models such as BART (Lewis et al., 2020a) and T5 (Raffel et al., 2019), achieving good performance on open-domain QA and other knowledge-intensive tasks.
:::

DPR 还被最新工作用作重要模块。例如,Xiong et al. (2020a) 扩展了利用难负例的思想:用上一轮迭代训练出的检索模型来发现新的负例,在每轮训练迭代中构造不同的样本集;从我们训练好的 DPR 模型出发,他们证明检索性能还能进一步提升。近期工作(Izacard and Grave, 2020; Lewis et al., 2020b)还表明,DPR 可以与 BART(Lewis et al., 2020a)、T5(Raffel et al., 2019)等生成模型结合,在开放域问答和其他知识密集型任务上取得好成绩。

### 8 结论(Conclusion)

::: en
In this work, we demonstrated that dense retrieval can outperform and potentially replace the traditional sparse retrieval component in open-domain question answering. While a simple dual-encoder approach can be made to work surprisingly well, we showed that there are some critical ingredients to training a dense retriever successfully. Moreover, our empirical analysis and ablation studies indicate that more complex model frameworks or similarity functions do not necessarily provide additional values. As a result of improved retrieval performance, we obtained new state-of-the-art results on multiple open-domain question answering benchmarks.
:::

这项工作证明,稠密检索可以超过、并有望取代开放域问答中传统的稀疏检索组件。简单的双编码器方法就能出奇地好用,但我们表明,成功训练稠密检索器仍有一些关键要素。此外,我们的实证分析与消融研究表明,更复杂的模型框架或相似度函数未必带来额外价值。凭借检索性能的改进,我们在多个开放域问答基准上取得了新的最先进结果。

::: en
Acknowledgments. We thank the anonymous reviewers for their helpful comments and suggestions.
:::

致谢:我们感谢匿名审稿人提出的有益意见与建议。

## 要点速览

- 两阶段开放域问答(检索器+阅读器)的瓶颈常在检索:BM25 只认字面匹配,「bad guy」检索不到只说「villain」的段落;本文证明稠密检索可以实际取代稀疏检索。
- 方案极简:两个独立 BERT(base、uncased)分别编码问题与段落,取 [CLS] 向量($d$=**768**),点积为相似度(式 1);可分解性让 **2100 万**段落的嵌入可离线预算,线上用 FAISS 做最大内积搜索(MIPS)。
- 训练即负例工程:random/BM25/gold 三种负例在标准 1-of-$N$ 设定下对 top-k 影响不大($k \ge 20$),但换成批内负例——batch 内 **B²** 个问题-段落对共享计算、对角线为正例——结果大幅提升,且 batch 越大越好。
- 最佳配方:batch size **128** 的批内负例 + 每问题 **1 个** BM25 难负例(表 3:Top-20 从 73.0 升到 78.0);加两个负例不再有帮助。
- 检索主结果:NQ top-20 **78.4%** 对 BM25 **59.1%**,Top-5 **65.2%** 对 **42.9%**;五个数据集上除 SQuAD 外全面领先,摘要口径为 top-20 绝对高出 **9%–19%**。
- 样本效率:仅 **1,000** 个问题-段落对训练即超过 BM25,从 1k 到 59k 持续提升;多数据集联合训练让最小的 TREC top-20 从 79.8 升到 **89.1**。
- 端到端问答:开放 NQ **41.5 EM** 对 ORQA **33.3**;五个数据集中 **4 个**刷新当时最先进,EM 绝对提升 **1%–12%**;小数据集靠 Multi 设定受益最大(TREC 25.9→49.4)。
- 跨数据集泛化:只在 NQ 上训练的 DPR 直接测 WQ/TREC,top-20 为 **69.9/86.3**(距各自微调最佳仅 3–5 点),仍大幅高于 BM25 的 **55.0/70.9**。
- 运行时:FAISS 内存索引每秒处理 **995.0** 个问题(返回 top-100),单线程 Lucene-BM25 仅 **23.7**;代价是建索引——**2100 万**段落编码 **8.8** 小时(8 GPU)、FAISS 建索引 **8.5** 小时,而 Lucene 倒排仅约 **30** 分钟。
- 在「检索增强生成 RAG」中的位置:用「微调双编码器」这个最简单方案反驳了「稠密检索需要大规模预训练」的成见,成为 RAG(Lewis et al., 2020b)等方法的默认检索器;同讲的 ColBERT 以后期交互走出单向量之外的另一条路。
