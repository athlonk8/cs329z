---
title: "Transformers are RNNs: Fast Autoregressive Transformers with Linear Attention"
title_zh: "Transformers are RNNs:基于线性注意力的快速自回归 Transformer"
authors: Angelos Katharopoulos, Apoorv Vyas, Nikolaos Pappas, François Fleuret
venue: "ICML 2020 · Idiap Research Institute / Université de Montréal"
kind: paper
tags: 线性注意力,高效 Transformer,核方法,循环神经网络,长序列建模,自回归生成
summary: 把自注意力写成核特征映射的线性点积，用结合律把复杂度从 O(N²) 降到 O(N)；因果掩码下等价于逐步更新记忆的循环神经网络，训练并行、推断常数内存。线性 Transformer 性能与原版相当，自回归预测最高快 4000 倍。
---

## 导读

Transformer 自注意力要为全部 $N$ 个输入两两算相似度，内存与时间都是 $O(N^2)$：上下文受限、训练慢，自回归生成则每字都要重算全部历史。ICML 2020 的这篇论文给出的答案是：把它做成线性的。

核心思路分三步。其一，softmax 注意力只是“相似度加权平均”的特例：相似度函数非负即可写成核特征映射（kernel feature map）的线性点积。其二，用矩阵乘法结合律把 $(\phi(Q)\phi(K)^{\top})V$ 改写成 $\phi(Q)(\phi(K)^{\top}V)$：先算与 $N$ 无关的汇总矩阵 $\phi(K)^{\top}V$ 再左乘，复杂度降为 $O(N)$。其三，因果掩码下汇总量 $S_i$、$Z_i$ 可逐步递推，于是带掩码的 Transformer 层都等价于维护内部状态的循环神经网络（RNN）：训练并行、推断常数内存。

结果：性能与 softmax 相当——MNIST 图像生成 bits/dim 0.644 对 0.621，吞吐快 **300 多倍**；CIFAR-10 同样单 GPU 训一周，完成 **3 倍** epoch、困惑度更好，生成快 **4,000 余倍**；WSJ 语音识别 PER **8.08** 优于 Bi-LSTM（10.94）、Reformer（9.33）；超长序列自回归预测最高快 **4000 倍**（摘要）。

本篇挂在「给开发者的 LLM」一讲：同讲的《Attention Is All You Need》定义了二次复杂度的注意力，本文是“线性化注意力”的开山路线，FlashAttention 与线性 RNN 复兴皆源于此；它还讲清上下文为何贵——$\phi(K)^{\top}V$ 状态正是最早的“缓存式推断”。

## 全文对照翻译

> **译注**:以下覆盖摘要、第 1–5 节及致谢（原文第 1–9 页）；参考文献与附录（补充材料）未收录。自动提取的英文噪声已对照 PDF 核正并以 en 给出：全部编号公式在提取中丢失（已逐条补回，以 $…$ 表示）、页眉“Transformers are RNNs.”混入多处正文、图 1–图 4 的图注混入相邻段落（已按图注译出）；小节标题 3.3.1、4.1.1 被并入相邻段落、4.1.2 被误标为“脚注”，图 3/4 的吞吐量标注（142.8 (317×)、17.85 (4,462×)）为图内文字已跳过，算法 1 伪代码与图内坐标未收录。原文的个别拼写（artifical、realtively、convincigly、thousands of time、orignal、phone error rate）系原文如此，英文侧保留原样。

::: en
Abstract. Transformers achieve remarkable performance in several tasks but due to their quadratic complexity, with respect to the input's length, they are prohibitively slow for very long sequences. To address this limitation, we express the self-attention as a linear dot-product of kernel feature maps and make use of the associativity property of matrix products to reduce the complexity from $O(N^2)$ to $O(N)$, where $N$ is the sequence length. We show that this formulation permits an iterative implementation that dramatically accelerates autoregressive transformers and reveals their relationship to recurrent neural networks. Our linear transformers achieve similar performance to vanilla transformers and they are up to 4000x faster on autoregressive prediction of very long sequences.
:::

摘要：Transformer 在许多任务上都有卓越表现，但由于其复杂度相对输入长度是平方级的，对很长的序列而言慢得难以接受。为突破这一限制，我们将自注意力表示为核特征映射（kernel feature map）之间的线性点积，并利用矩阵乘法的结合律把复杂度从 $O(N^2)$ 降到 $O(N)$，其中 $N$ 为序列长度。我们证明这种表述允许一种迭代式实现，能极大加速自回归 Transformer，并揭示其与循环神经网络（RNN）的关系。我们的线性 Transformer（linear transformer）性能与原版 Transformer 相当，在超长序列的自回归预测上最高快 4000 倍。

### 1 引言(Introduction)

::: en
Transformer models were originally introduced by Vaswani et al. (2017) in the context of neural machine translation (Sutskever et al., 2014; Bahdanau et al., 2015) and have demonstrated impressive results on a variety of tasks dealing with natural language (Devlin et al., 2019), audio (Sperber et al., 2018), and images (Parmar et al., 2019). Apart from tasks with ample supervision, transformers are also effective in transferring knowledge to tasks with limited or no supervision when they are pretrained with autoregressive (Radford et al., 2018; 2019) or masked language modeling objectives (Devlin et al., 2019; Yang et al., 2019; Song et al., 2019; Liu et al., 2020).
:::

Transformer 模型由 Vaswani et al. (2017) 在神经机器翻译（Sutskever et al., 2014; Bahdanau et al., 2015）的背景下提出，此后在处理自然语言（Devlin et al., 2019）、音频（Sperber et al., 2018）和图像（Parmar et al., 2019）的多种任务上都展示了令人印象深刻的结果。除了有充足监督的任务之外，当用自回归（Radford et al., 2018; 2019）或掩码语言建模（masked language modeling）目标（Devlin et al., 2019; Yang et al., 2019; Song et al., 2019; Liu et al., 2020）进行预训练时，Transformer 还能有效地把知识迁移到监督有限或无监督的任务上。

::: en
However, these benefits often come with a very high computational and memory cost. The bottleneck is mainly caused by the global receptive field of self-attention, which processes contexts of $N$ inputs with a quadratic memory and time complexity $O(N^2)$. As a result, in practice transformers are slow to train and their context is limited. This disrupts temporal coherence and hinders the capturing of long-term dependencies. Dai et al. (2019) addressed the latter by attending to memories from previous contexts albeit at the expense of computational efficiency.
:::

然而，这些好处往往伴随着非常高的计算与内存开销。瓶颈主要来自自注意力的全局感受野（global receptive field）：它以平方级的内存和 $O(N^2)$ 的时间复杂度处理 $N$ 个输入构成的上下文。因此在实践中 Transformer 训练缓慢，其上下文也很受限。这破坏了时间连贯性（temporal coherence），也妨碍了长程依赖的捕捉。Dai et al. (2019) 通过关注此前上下文的记忆来解决后者，但牺牲了计算效率。

::: en
Lately, researchers shifted their attention to approaches that increase the context length without sacrificing efficiency. Towards this end, Child et al. (2019) introduced sparse factorizations of the attention matrix to reduce the self-attention complexity to $O(N\sqrt{N})$. Kitaev et al. (2020) further reduced the complexity to $O(N \log N)$ using locality-sensitive hashing. This made scaling to long sequences possible. Even though the aforementioned models can be efficiently trained on large sequences, they do not speed-up autoregressive inference.
:::

近来，研究者把注意力转向在不牺牲效率的前提下加长上下文的方法。为此，Child et al. (2019) 引入注意力矩阵的稀疏分解，把自注意力的复杂度降到 $O(N\sqrt{N})$；Kitaev et al. (2020) 用局部敏感哈希（locality-sensitive hashing）进一步把复杂度降到 $O(N \log N)$。这使得扩展到长序列成为可能。尽管上述模型能在长序列上高效训练，它们并不能加速自回归推断。

::: en
In this paper, we introduce the linear transformer model that significantly reduces the memory footprint and scales linearly with respect to the context length. We achieve this by using a kernel-based formulation of self-attention and the associative property of matrix products to calculate the self-attention weights (§ 3.2). Using our linear formulation, we also express causal masking with linear complexity and constant memory (§ 3.3). This reveals the relation between transformers and RNNs, which enables us to perform autoregressive inference orders of magnitude faster (§ 3.4).
:::

本文提出线性 Transformer（linear transformer）模型，它显著降低内存占用，并随上下文长度线性扩展。我们的做法是用基于核（kernel-based）的自注意力表述，配合矩阵乘法的结合律来计算自注意力权重（§ 3.2）。基于这一线性表述，我们还以线性复杂度和常数内存表达了因果掩码（causal masking，§ 3.3）。这揭示了 Transformer 与 RNN 之间的联系，使我们能把自回归推断加速若干个数量级（§ 3.4）。

::: en
Our evaluation on image generation and automatic speech recognition demonstrates that linear transformer can reach the performance levels of transformer, while being up to three orders of magnitude faster during inference.
:::

在图像生成与自动语音识别上的评估表明，线性 Transformer 可以达到 Transformer 的性能水平，同时推断阶段最高快三个数量级。

### 2 相关工作(Related Work)

::: en
In this section, we provide an overview of the most relevant works that seek to address the large memory and computational requirements of transformers. Furthermore, we discuss methods that theoretically analyze the core component of the transformer model, namely self-attention. Finally, we present another line of work that seeks to alleviate the softmax bottleneck in the attention computation.
:::

本节我们概述与解决 Transformer 大内存和计算需求这一目标最相关的若干工作。此外，我们讨论从理论上分析 Transformer 模型核心组件（即自注意力）的方法。最后，我们介绍旨在缓解注意力计算中 softmax 瓶颈的另一条研究路线。

### 2.1 高效 Transformer(Efficient Transformers)

::: en
Existing works seek to improve memory efficiency in transformers through weight pruning (Michel et al., 2019), weight factorization (Lan et al., 2020), weight quantization (Zafrir et al., 2019) or knowledge distillation. Clark et al. (2020) proposed a new pretraining objective called replaced token detection that is more sample efficient and reduces the overall computation. Lample et al. (2019) used product-key attention to increase the capacity of any layer with negligible computational overhead.
:::

已有工作通过权重剪枝（Michel et al., 2019）、权重分解（Lan et al., 2020）、权重量化（Zafrir et al., 2019）或知识蒸馏（knowledge distillation）来改进 Transformer 的内存效率。Clark et al. (2020) 提出一种名为替换词检测（replaced token detection）的新预训练目标，样本效率更高并减少了总体计算量。Lample et al. (2019) 使用乘积键注意力（product-key attention）以可忽略的计算开销提升任意层的容量。

::: en
Reducing the memory or computational requirements with these methods leads to training or inference time speedups, but, fundamentally, the time complexity is still quadratic with respect to the sequence length which hinders scaling to long sequences. In contrast, we show that our method reduces both memory and time complexity of transformers both theoretically (§ 3.2) and empirically (§ 4.1).
:::

用这些方法降低内存或计算需求能带来训练或推断时间的加速，但从根本上说，时间复杂度相对序列长度仍是平方级的，这阻碍了向长序列的扩展。相比之下，我们从理论上（§ 3.2）和实验上（§ 4.1）证明我们的方法同时降低了 Transformer 的内存与时间复杂度。

::: en
Another line of research aims at increasing the "context" of self-attention in transformers. Context refers to the maximum part of the sequence that is used for computing self-attention. Dai et al. (2019) introduced Transformer-XL which achieves state-of-the-art in language modeling by learning dependencies beyond a fixed length context without disrupting the temporal coherence. However, maintaining previous contexts in memory introduces significant additional computational cost. In contrast, Sukhbaatar et al. (2019) extended the context length significantly by learning the optimal attention span per attention head, while maintaining control over the memory footprint and computation time. Note that both approaches have the same asymptotic complexity as the vanilla model. In contrast, we improve the asymptotic complexity of the self-attention, which allows us to use significantly larger context.
:::

另一条研究路线旨在扩大 Transformer 中自注意力的“上下文”。上下文指用于计算自注意力的序列的最大部分。Dai et al. (2019) 提出 Transformer-XL，通过学习超出定长上下文的依赖、且不破坏时间连贯性，在语言建模上达到最先进水平；然而，在内存中维护先前的上下文会引入显著的额外计算开销。相比之下，Sukhbaatar et al. (2019) 通过为每个注意力头学习最优注意力跨度，大幅扩展了上下文长度，同时把内存占用与计算时间控制在可控范围。注意，这两种方法的渐近复杂度都与原版模型相同。与之相反，我们改进了自注意力的渐近复杂度，从而能使用大得多的上下文。

::: en
More related to our model are the works of Child et al. (2019) and Kitaev et al. (2020). The former (Child et al., 2019) introduced sparse factorizations of the attention matrix reducing the overall complexity from quadratic to $O(N\sqrt{N})$ for generative modeling of long sequences. More recently, Kitaev et al. (2020) proposed Reformer. This method further reduces complexity to $O(N \log N)$ by using locality-sensitive hashing (LSH) to perform fewer dot products. Note that in order to be able to use LSH, Reformer constrains the keys, for the attention, to be identical to the queries. As a result this method cannot be used for decoding tasks where the keys need to be different from the queries. In comparison, linear transformers impose no constraints on the queries and keys and scale linearly with respect to the sequence length. Furthermore, they can be used to perform inference in autoregressive tasks three orders of magnitude faster, achieving comparable performance in terms of validation perplexity.
:::

与本模型更相关的是 Child et al. (2019) 和 Kitaev et al. (2020) 的工作。前者（Child et al., 2019）引入注意力矩阵的稀疏分解，把长序列生成建模的总体复杂度从平方级降到 $O(N\sqrt{N})$。最近，Kitaev et al. (2020) 提出 Reformer，该方法用局部敏感哈希（locality-sensitive hashing, LSH）减少点积次数，把复杂度进一步降到 $O(N \log N)$。注意，为了能够使用 LSH，Reformer 约束注意力中的键（key）必须与查询（query）相同，因此该方法无法用于键必须不同于查询的解码任务。相比之下，线性 Transformer 对查询和键没有任何约束，且相对序列长度线性扩展。此外，它们可以把自回归任务的推断加速三个数量级，同时在验证困惑度（perplexity）上取得相当的性能。

### 2.2 理解自注意力(Understanding Self-Attention)

::: en
There have been few efforts to better understand self-attention from a theoretical perspective. Tsai et al. (2019) proposed a kernel-based formulation of attention in transformers which considers attention as applying a kernel smoother over the inputs with the kernel scores being the similarity between inputs. This formulation provides a better way to understand attention components and integrate the positional embedding. In contrast, we use the kernel formulation to speed up the calculation of self-attention and lower its computational complexity. Also, we observe that if a kernel with positive similarity scores is applied on the queries and keys, linear attention converges normally.
:::

从理论视角更好地理解自注意力的工作还很少。Tsai et al. (2019) 提出 Transformer 中注意力的基于核的表述，把注意力看作在输入上施加一个核平滑器（kernel smoother），核分数即输入之间的相似度。这一表述为理解注意力组件和整合位置嵌入（positional embedding）提供了更好的途径。与之不同，我们利用核表述来加速自注意力的计算并降低其计算复杂度。此外，我们观察到，若在查询和键上使用相似度分数为正的核，线性注意力可以正常收敛。

::: en
More recently, Cordonnier et al. (2020) provided theoretical proofs and empirical evidence that a multi-head self-attention with sufficient number of heads can express any convolutional layer. Here, we instead show that a self-attention layer trained with an autoregressive objective can be seen as a recurrent neural network and this observation can be used to significantly speed up inference time of autoregressive transformer models.
:::

最近，Cordonnier et al. (2020) 从理论和实证上证明，头数足够多的多头自注意力可以表达任意卷积层。而我们在本文中则证明：用自回归目标训练的自注意力层可以看作一个循环神经网络，并且这一观察可用于大幅加快自回归 Transformer 模型的推断时间。

### 2.3 线性化 softmax(Linearized softmax)

::: en
For many years, softmax has been the bottleneck for training classification models with a large number of categories (Goodman, 2001; Morin & Bengio, 2005; Mnih & Hinton, 2009). Recent works (Blanc & Rendle, 2017; Rawat et al., 2019), have approximated softmax with a linear dot product of feature maps to speed up the training through sampling. Inspired from these works, we linearize the softmax attention in transformers. Concurrently with this work, Shen et al. (2020) explored the use of linearized attention for the task of object detection in images. In comparison, we do not only linearize the attention computation, but also develop an autoregressive transformer model with linear complexity and constant memory for both inference and training. Moreover, we show that through the lens of kernels, every transformer can be seen as a recurrent neural network.
:::

多年来，softmax 一直是训练类别数很大的分类模型的瓶颈（Goodman, 2001; Morin & Bengio, 2005; Mnih & Hinton, 2009）。近期工作（Blanc & Rendle, 2017; Rawat et al., 2019）用特征映射之间的线性点积近似 softmax，借助采样加速训练。受这些工作启发，我们线性化 Transformer 中的 softmax 注意力。与本工作同时期，Shen et al. (2020) 探索将线性化注意力用于图像中的目标检测任务。相比之下，我们不仅线性化注意力计算，还构建了在推断和训练时都具有线性复杂度和常数内存的自回归 Transformer 模型。此外，我们证明透过核（kernel）的视角，每一个 Transformer 都可以看作循环神经网络。

### 3 线性 Transformer(Linear Transformers)

::: en
In this section, we formalize our proposed linear transformer. We present that changing the attention from the traditional softmax attention to a feature map based dot product attention results in better time and memory complexity as well as a causal model that can perform sequence generation in linear time, similar to a recurrent neural network.
:::

本节我们形式化所提出的线性 Transformer。我们将说明：把注意力从传统的 softmax 注意力改为基于特征映射的点积注意力，不仅带来更好的时间和内存复杂度，还得到一个能像循环神经网络那样以线性时间进行序列生成的因果模型。

::: en
Initially, in § 3.1, we introduce a formulation for the transformer architecture introduced in (Vaswani et al., 2017). Subsequently, in § 3.2 and § 3.3 we present our proposed linear transformer and finally, in § 3.4 we rewrite the transformer as a recurrent neural network.
:::

我们首先在 § 3.1 给出（Vaswani et al., 2017）所引入的 Transformer 架构的一种表述；随后在 § 3.2 和 § 3.3 提出我们提出的线性 Transformer；最后在 § 3.4 把 Transformer 改写为循环神经网络。

::: en
3.1. Transformers Let $x \in \mathbb{R}^{N\times F}$ denote a sequence of $N$ feature vectors of dimensions $F$. A transformer is a function $T : \mathbb{R}^{N\times F} \to \mathbb{R}^{N\times F}$ defined by the composition of $L$ transformer layers $T_1(\cdot), \ldots, T_L(\cdot)$ as follows, $T_l(x) = f_l(A_l(x) + x)$. (1) The function $f_l(\cdot)$ transforms each feature independently of the others and is usually implemented with a small two-layer feedforward network. $A_l(\cdot)$ is the self attention function and is the only part of the transformer that acts across sequences.
:::

3.1 Transformer 令 $x \in \mathbb{R}^{N\times F}$ 表示由 $N$ 个维度为 $F$ 的特征向量构成的序列。Transformer 是一个函数 $T : \mathbb{R}^{N\times F} \to \mathbb{R}^{N\times F}$，由 $L$ 个 Transformer 层 $T_1(\cdot), \ldots, T_L(\cdot)$ 复合而成，如下所示：$T_l(x) = f_l(A_l(x) + x)$（1）。函数 $f_l(\cdot)$ 独立于其他特征地变换每个特征，通常用一个小型两层前馈网络实现；$A_l(\cdot)$ 是自注意力函数，是 Transformer 中唯一跨序列起作用的部分。

::: en
The self attention function $A_l(\cdot)$ computes, for every position, a weighted average of the feature representations of all other positions with a weight proportional to a similarity score between the representations. Formally, the input sequence $x$ is projected by three matrices $W_Q \in \mathbb{R}^{F\times D}$, $W_K \in \mathbb{R}^{F\times D}$ and $W_V \in \mathbb{R}^{F\times M}$ to corresponding representations $Q$, $K$ and $V$. The output for all positions, $A_l(x) = V'$, is computed as follows, $Q = xW_Q, \; K = xW_K, \; V = xW_V, \; A_l(x) = V' = \mathrm{softmax}\left(\frac{QK^\top}{\sqrt{D}}\right)V$. (2) Note that in the previous equation, the softmax function is applied rowwise to $QK^\top$. Following common terminology, the $Q$, $K$ and $V$ are referred to as the \"queries\", \"keys\" and \"values\" respectively.
:::

自注意力函数 $A_l(\cdot)$ 为每个位置计算所有其他位置特征表示的加权平均，权重正比于表示之间的相似度分数。形式化地，输入序列 $x$ 通过三个矩阵 $W_Q \in \mathbb{R}^{F\times D}$、$W_K \in \mathbb{R}^{F\times D}$ 和 $W_V \in \mathbb{R}^{F\times M}$ 投影为对应的表示 $Q$、$K$ 和 $V$。所有位置的输出 $A_l(x) = V'$ 计算如下：$Q = xW_Q$，$K = xW_K$，$V = xW_V$，$A_l(x) = V' = \mathrm{softmax}\left(\frac{QK^\top}{\sqrt{D}}\right)V$（2）。注意上式中 softmax 函数是逐行（rowwise）应用于 $QK^\top$ 的。按照通用术语，$Q$、$K$、$V$ 分别称为“查询”（query）、“键”（key）和“值”（value）。

::: en
Equation 2 implements a specific form of self-attention called softmax attention where the similarity score is the exponential of the dot product between a query and a key. Given that subscripting a matrix with $i$ returns the $i$-th row as a vector, we can write a generalized attention equation for any similarity function as follows, $V'_i = \frac{\sum_{j=1}^{N} \mathrm{sim}(Q_i, K_j) V_j}{\sum_{j=1}^{N} \mathrm{sim}(Q_i, K_j)}$. (3) Equation 3 is equivalent to equation 2 if we substitute the similarity function with $\mathrm{sim}(q, k) = \exp\left(\frac{q^\top k}{\sqrt{D}}\right)$.
:::

式（2）实现了一种特定形式的自注意力，即 softmax 注意力，其相似度分数是查询与键之间点积的指数。若规定以 $i$ 为下标取矩阵即返回第 $i$ 行（作为向量），我们可以对任意相似度函数写出如下的一般化注意力等式：$V'_i = \frac{\sum_{j=1}^{N} \mathrm{sim}(Q_i, K_j) V_j}{\sum_{j=1}^{N} \mathrm{sim}(Q_i, K_j)}$（3）。若把相似度函数取为 $\mathrm{sim}(q, k) = \exp\left(\frac{q^\top k}{\sqrt{D}}\right)$，则式（3）与式（2）等价。

### 3.2 线性化注意力(Linearized Attention)

::: en
The definition of attention in equation 2 is generic and can be used to define several other attention implementations such as polynomial attention or RBF kernel attention (Tsai et al., 2019). Note that the only constraint we need to impose to $\mathrm{sim}(\cdot)$, in order for equation 3 to define an attention function, is to be non-negative. This includes all kernels $k(x, y) : \mathbb{R}^{2\times F} \to \mathbb{R}^+$.
:::

式（2）中注意力的定义是通用的，可用于定义其他多种注意力实现，例如多项式注意力或 RBF 核注意力（Tsai et al., 2019）。注意，为了让式（3）定义一个注意力函数，我们需要对 $\mathrm{sim}(\cdot)$ 施加的唯一约束是非负。这涵盖了所有核 $k(x, y) : \mathbb{R}^{2\times F} \to \mathbb{R}^+$。

::: en
Given such a kernel with a feature representation $\phi (x)$ we can rewrite equation 2 as follows, $V'_i = \frac{\sum_{j=1}^{N} \phi (Q_i)^\top \phi (K_j) V_j}{\sum_{j=1}^{N} \phi (Q_i)^\top \phi (K_j)}$, (4) and then further simplify it by making use of the associative property of matrix multiplication to $V'_i = \frac{\phi (Q_i)^\top \sum_{j=1}^{N} \phi (K_j) V_j^\top}{\phi (Q_i)^\top \sum_{j=1}^{N} \phi (K_j)}$. (5) The above equation is simpler to follow when the numerator is written in vectorized form as follows, $\left(\phi (Q) \phi (K)^\top\right) V = \phi (Q) \left(\phi (K)^\top V\right)$. (6) Note that the feature map $\phi (\cdot)$ is applied rowwise to the matrices $Q$ and $K$.
:::

给定这样一个核及其特征表示 $\phi(x)$，我们可以把式（2）改写为：$V'_i = \frac{\sum_{j=1}^{N} \phi(Q_i)^\top \phi(K_j) V_j}{\sum_{j=1}^{N} \phi(Q_i)^\top \phi(K_j)}$（4），再利用矩阵乘法的结合律进一步简化为：$V'_i = \frac{\phi(Q_i)^\top \sum_{j=1}^{N} \phi(K_j) V_j^\top}{\phi(Q_i)^\top \sum_{j=1}^{N} \phi(K_j)}$（5）。当把分子写成向量化形式时，上式更容易理解：$\left(\phi(Q)\phi(K)^\top\right)V = \phi(Q)\left(\phi(K)^\top V\right)$（6）。注意，特征映射 $\phi(\cdot)$ 是逐行应用于矩阵 $Q$ 和 $K$ 的。

::: en
From equation 2, it is evident that the computational cost of softmax attention scales with $O(N^2)$, where $N$ represents the sequence length. The same is true for the memory requirements because the full attention matrix must be stored to compute the gradients with respect to the queries, keys and values. In contrast, our proposed linear transformer from equation 5 has time and memory complexity $O(N)$ because we can compute $\sum_{j=1}^{N} \phi (K_j) V_j^\top$ and $\sum_{j=1}^{N} \phi (K_j)$ once and reuse them for every query.
:::

从式（2）可以明显看出，softmax 注意力的计算开销按 $O(N^2)$ 增长，其中 $N$ 表示序列长度。内存需求也是如此，因为必须存储完整的注意力矩阵才能计算关于查询、键和值的梯度。相比之下，我们提出的式（5）的线性 Transformer 时间与内存复杂度均为 $O(N)$，因为 $\sum_{j=1}^{N}\phi(K_j)V_j^\top$ 与 $\sum_{j=1}^{N}\phi(K_j)$ 只需计算一次，之后即可对每个查询重复使用。

### 3.2.1 特征映射与计算开销(FEATURE MAPS AND COMPUTATIONAL COST)

::: en
For softmax attention, the total cost in terms of multiplications and additions scales as $O\left(N^2 \max (D, M)\right)$, where $D$ is the dimensionality of the queries and keys and $M$ is the dimensionality of the values. On the contrary, for linear attention, we first compute the feature maps of dimensionality $C$. Subsequently, computing the new values requires $O(NCM)$ additions and multiplications.
:::

对 softmax 注意力而言，以乘法和加法计的总开销为 $O\left(N^2 \max(D, M)\right)$，其中 $D$ 是查询和键的维度，$M$ 是值的维度。相反，对线性注意力，我们先计算维度为 $C$ 的特征映射，随后计算新的值需要 $O(NCM)$ 次加法和乘法。

::: en
The previous analysis does not take into account the choice of kernel and feature function. Note that the feature function that corresponds to the exponential kernel is infinite dimensional, which makes the linearization of exact softmax attention infeasible. On the other hand, the polynomial kernel, for example, has an exact finite dimensional feature map and has been shown to work equally well with the exponential or RBF kernel (Tsai et al., 2019). The computational cost for a linearized polynomial transformer of degree 2 is $O\left(ND^2 M\right)$. This makes the computational complexity favorable when $N > D^2$. Note that this is true in practice since we want to be able to process sequences with tens of thousands of elements.
:::

前述分析没有考虑核与特征函数的选择。注意，指数核对应的特征函数是无穷维的，这使得对精确的 softmax 注意力做线性化不可行。另一方面，例如多项式核具有精确的有限维特征映射，且已被证明与指数核或 RBF 核效果相当（Tsai et al., 2019）。2 次的线性化多项式 Transformer 其计算开销为 $O\left(ND^2 M\right)$，当 $N > D^2$ 时计算复杂度更为有利。注意这一点在实践中成立，因为我们希望能处理具有数万个元素的序列。

::: en
For our experiments, that deal with smaller sequences, we employ a feature map that results in a positive similarity function as defined below, $\phi (x) = \mathrm{elu}(x) + 1$, (7) where elu($\cdot$) denotes the exponential linear unit (Clevert et al., 2015) activation function. We prefer elu($\cdot$) over relu($\cdot$) to avoid setting the gradients to 0 when $x$ is negative. This feature map results in an attention function that requires $O(NDM)$ multiplications and additions. In our experimental section, we show that the feature map of equation 7 performs on par to the full transformer, while significantly reducing the computational and memory requirements.
:::

对于处理较短序列的实验，我们采用如下产生正相似度函数的特征映射：$\phi(x) = \mathrm{elu}(x) + 1$（7），其中 $\mathrm{elu}(\cdot)$ 表示指数线性单元（exponential linear unit，Clevert et al., 2015）激活函数。相较于 $\mathrm{relu}(\cdot)$，我们更偏好 $\mathrm{elu}(\cdot)$，以避免当 $x$ 为负时梯度被置为 0。该特征映射得到的注意力函数需要 $O(NDM)$ 次乘法和加法。在实验部分，我们将证明式（7）的特征映射与完整 Transformer 性能相当，同时显著降低计算与内存需求。

### 3.3 因果掩码(Causal Masking)

::: en
The transformer architecture can be used to efficiently train autoregressive models by masking the attention computation such that the $i$-th position can only be influenced by a position $j$ if and only if $j \le i$, namely a position cannot be influenced by the subsequent positions. Formally, this causal masking changes equation 3 as follows, $V'_i = \frac{\sum_{j=1}^{i} \mathrm{sim}(Q_i, K_j) V_j}{\sum_{j=1}^{i} \mathrm{sim}(Q_i, K_j)}$. (8) Following the reasoning of § 3.2, we linearize the masked attention as described below, $V'_i = \frac{\phi (Q_i)^\top \sum_{j=1}^{i} \phi (K_j) V_j^\top}{\phi (Q_i)^\top \sum_{j=1}^{i} \phi (K_j)}$. (9) By introducing $S_i$ and $Z_i$ as follows, $S_i = \sum_{j=1}^{i} \phi (K_j) V_j^\top$, (10) $\; Z_i = \sum_{j=1}^{i} \phi (K_j)$, (11) we can simplify equation 9 to $V'_i = \frac{\phi (Q_i)^\top S_i}{\phi (Q_i)^\top Z_i}$. (12) Note that, $S_i$ and $Z_i$ can be computed from $S_{i-1}$ and $Z_{i-1}$ in constant time hence making the computational complexity of linear transformers with causal masking linear with respect to the sequence length.
:::

Transformer 架构可以通过掩蔽注意力计算来高效训练自回归模型：第 $i$ 个位置只有在 $j \le i$ 时才能受到位置 $j$ 的影响，即一个位置不能受其后续位置影响。形式化地，这种因果掩码把式（3）改为：$V'_i = \frac{\sum_{j=1}^{i} \mathrm{sim}(Q_i, K_j) V_j}{\sum_{j=1}^{i} \mathrm{sim}(Q_i, K_j)}$（8）。按照 § 3.2 的思路，我们把带掩码的注意力线性化为：$V'_i = \frac{\phi(Q_i)^\top \sum_{j=1}^{i} \phi(K_j) V_j^\top}{\phi(Q_i)^\top \sum_{j=1}^{i} \phi(K_j)}$（9）。引入 $S_i$ 与 $Z_i$：$S_i = \sum_{j=1}^{i} \phi(K_j) V_j^\top$（10），$Z_i = \sum_{j=1}^{i} \phi(K_j)$（11），即可把式（9）简化为：$V'_i = \frac{\phi(Q_i)^\top S_i}{\phi(Q_i)^\top Z_i}$（12）。注意，$S_i$ 与 $Z_i$ 可以在常数时间内由 $S_{i-1}$ 与 $Z_{i-1}$ 计算得到，因此带因果掩码的线性 Transformer 的计算复杂度相对序列长度是线性的。

::: en
3.3.1. GRADIENT COMPUTATION A naive implementation of equation 12, in any deep learning framework, requires storing all intermediate values $S_i$ in order to compute the gradients. This increases the memory consumption by $\max (D, M)$ times; thus hindering the applicability of causal linear attention to longer sequences or deeper models. To address this, we derive the gradients of the numerator in equation 9 as cumulative sums. This allows us to compute both the forward and backward pass of causal linear attention in linear time and constant memory. A detailed derivation is provided in the supplementary material. Given the numerator $\bar{V}_i$ and the gradient of a scalar loss function with respect to the numerator $\nabla_{\bar{V}_i} L$, we derive $\nabla_{\phi(Q_i)} L$, $\nabla_{\phi(K_i)} L$ and $\nabla_{V_i} L$ as follows, $\nabla_{\phi(Q_i)} L = \nabla_{\bar{V}_i} L \left(\sum_{j=1}^{i} \phi (K_j) V_j^\top\right)^\top$, (13) $\; \nabla_{\phi(K_i)} L = \left(\sum_{j=i}^{N} \phi (Q_j) \left(\nabla_{\bar{V}_j} L\right)^\top\right) V_i$, (14) $\; \nabla_{V_i} L = \left(\sum_{j=i}^{N} \phi (Q_j) \left(\nabla_{\bar{V}_j} L\right)^\top\right)^\top \phi (K_i)$. (15) The cumulative sum terms in equations 9, 13-15 are computed in linear time and require constant memory with respect to the sequence length. This results in an algorithm with computational complexity $O(NCM)$ and memory $O\left(N \max (C, M)\right)$ for a given feature map of $C$ dimensions. A pseudocode implementation of the forward and backward pass of the numerator is given in algorithm 1.
:::

3.3.1 梯度计算 在任意深度学习框架中，式（12）的朴素实现都需要存储所有中间值 $S_i$ 才能计算梯度。这会使内存消耗增加 $\max(D, M)$ 倍，从而阻碍因果线性注意力用于更长的序列或更深的模型。为解决这一问题，我们把式（9）分子的梯度推导为累积和（cumulative sum）的形式，使得因果线性注意力的前向与反向传播都能以线性时间和常数内存完成。详细推导见补充材料。给定分子 $\bar{V}_i$ 以及标量损失函数对分子的梯度 $\nabla_{\bar{V}_i} L$，我们如下推导 $\nabla_{\phi(Q_i)} L$、$\nabla_{\phi(K_i)} L$ 与 $\nabla_{V_i} L$：$\nabla_{\phi(Q_i)} L = \nabla_{\bar{V}_i} L\left(\sum_{j=1}^{i} \phi(K_j) V_j^\top\right)^\top$（13），$\nabla_{\phi(K_i)} L = \left(\sum_{j=i}^{N} \phi(Q_j)\left(\nabla_{\bar{V}_j} L\right)^\top\right)V_i$（14），$\nabla_{V_i} L = \left(\sum_{j=i}^{N} \phi(Q_j)\left(\nabla_{\bar{V}_j} L\right)^\top\right)^\top \phi(K_i)$（15）。式（9）、13–15 中的累积和项以线性时间计算，且相对序列长度只需常数内存。这使算法的计算复杂度为 $O(NCM)$、内存为 $O\left(N \max(C, M)\right)$（给定 $C$ 维特征映射）。分子前向与反向传播的伪代码见算法 1。

### 3.3.2 训练与推断(TRAINING AND INFERENCE)

::: en
When training an autoregressive transformer model the full ground truth sequence is available. This makes layerwise parallelism possible both for $f_l(\cdot)$ of equation 1 and the attention computation. As a result, transformers are more efficient to train than recurrent neural networks. On the other hand, during inference the output for timestep $i$ is the input for timestep $i + 1$. This makes autoregressive models impossible to parallelize. Moreover, the cost per timestep for transformers is not constant; instead, it scales with the square of the current sequence length because attention must be computed for all previous timesteps.
:::

训练自回归 Transformer 模型时，完整的真值（ground truth）序列是可得的，这使得式（1）的 $f_l(\cdot)$ 和注意力计算都可以逐层并行，因此 Transformer 的训练比循环神经网络更高效。另一方面，在推断时，时间步 $i$ 的输出是时间步 $i+1$ 的输入，这使自回归模型无法并行化。此外，Transformer 每个时间步的开销不是常数：由于必须对所有先前时间步计算注意力，其开销随当前序列长度的平方增长。

::: en
Our proposed linear transformer model combines the best of both worlds. When it comes to training, the computations can be parallelized and take full advantage of GPUs or other accelerators. When it comes to inference, the cost per time and memory for one prediction is constant for our model. This means we can simply store the $\phi(K_j)V^{\top}_j$ matrix as an internal state and update it at every time step like a recurrent neural network. This results in inference thousands of times faster than other transformer models.
:::

我们提出的线性 Transformer 模型兼具两者之长。训练时，计算可以并行化，充分发挥 GPU 或其他加速器的能力；推断时，对我们模型而言单次预测的时间和内存开销都是常数。这意味着我们可以像循环神经网络那样，把 $\phi(K_j)V_j^\top$ 矩阵作为内部状态存储，并在每个时间步更新它。这使得推断比其他 Transformer 模型快数千倍。

### 3.4 Transformer 就是 RNN(Transformers are RNNs)

::: en
In literature, transformer models are considered to be a fundamentally different approach to recurrent neural networks. However, from the causal masking formulation in § 3.3 and the discussion in the previous section, it becomes evident that any transformer layer with causal masking can be written as a model that, given an input, modifies an internal state and then predicts an output, namely a Recurrent Neural Network (RNN). Note that, in contrast to Universal Transformers (Dehghani et al., 2018), we consider the recurrence with respect to time and not depth.
:::

在文献中，Transformer 模型通常被视为与循环神经网络根本不同的方法。然而，从 § 3.3 的因果掩码表述和上一节的讨论可以明显看出，任何带因果掩码的 Transformer 层都可以写成这样一个模型：给定输入，修改一个内部状态，然后预测一个输出——也就是循环神经网络（Recurrent Neural Network, RNN）。注意，与 Universal Transformer（Dehghani et al., 2018）不同，我们考虑的是关于时间的循环，而非关于深度的循环。

::: en
In the following equations, we formalize the transformer layer of equation 1 as a recurrent neural network. The resulting RNN has two hidden states, namely the attention memory $s$ and the normalizer memory $z$. We use subscripts to denote the timestep in the recurrence. $s_0 = 0$, (16) $\; z_0 = 0$, (17) $\; s_i = s_{i-1} + \phi (x_i W_K) \left(x_i W_V\right)^\top$, (18) $\; z_i = z_{i-1} + \phi (x_i W_K)$, (19) $\; y_i = f_l\left(\frac{\phi (x_i W_Q)^\top s_i}{\phi (x_i W_Q)^\top z_i} + x_i\right)$. (20)
:::

在下面的等式中，我们把式（1）的 Transformer 层形式化为一个循环神经网络。得到的 RNN 有两个隐状态（hidden state），即注意力记忆（attention memory）$s$ 和归一化记忆（normalizer memory）$z$。我们用下标表示循环中的时间步：$s_0 = 0$（16），$z_0 = 0$（17），$s_i = s_{i-1} + \phi(x_i W_K)\left(x_i W_V\right)^\top$（18），$z_i = z_{i-1} + \phi(x_i W_K)$（19），$y_i = f_l\left(\frac{\phi(x_i W_Q)^\top s_i}{\phi(x_i W_Q)^\top z_i} + x_i\right)$（20）。

::: en
In the above equations, $x_i$ denotes the $i-th$ input and $y_i$ the $i-th$ output for a specific transformer layer. Note that our formulation does not impose any constraint on the feature function and it can be used for representing any transformer model, in theory even the ones using softmax attention. This formulation is a first step towards better understanding the relationship between transformers and popular recurrent networks (Hochreiter & Schmidhuber, 1997) and the processes used for storing and retrieving information.
:::

在上面的等式中，$x_i$ 表示第 $i$ 个输入，$y_i$ 表示某个特定 Transformer 层的第 $i$ 个输出。注意，我们的表述对特征函数不施加任何约束，因此可用于表示任何 Transformer 模型——理论上甚至包括使用 softmax 注意力的那些模型。这一表述是更好地理解 Transformer 与流行循环网络（Hochreiter & Schmidhuber, 1997）之间的关系、以及信息存储与提取机制的第一步。

### 4 实验(Experiments)

::: en
In this section, we analyze experimentally the performance of the proposed linear transformer. Initially, in § 4.1, we evaluate the linearized attention in terms of computational cost, memory consumption and convergence on synthetic data. To further showcase the effectiveness of linear transformers, we evaluate our model on two real-world applications, image generation in § 4.2 and automatic speech recognition in § 4.3. We show that our model achieves competitive performance with respect to the state-of-the-art transformer architectures, while requiring significantly less GPU memory and computation.
:::

本节我们对所提出的线性 Transformer 的性能做实验分析。首先在 § 4.1 于合成数据上从计算开销、内存消耗和收敛性三方面评估线性化注意力。为进一步展示线性 Transformer 的有效性，我们在两个真实应用上评估模型：§ 4.2 的图像生成与 § 4.3 的自动语音识别。我们表明，模型取得了与最先进 Transformer 架构相比有竞争力的性能，同时所需 GPU 内存与计算量显著更少。

::: en
Throughout our experiments, we compare our model with two baselines, the full transformer with softmax attention and the Reformer (Kitaev et al., 2020), the latter being a state-of-the-art accelerated transformer architecture. For the Reformer, we use a PyTorch reimplementation of the published code and for the full transformer we use the default PyTorch implementation. Note that for Reformer, we do not use the reversible layers, however, this does not affect the results as we only measure the memory consumption with respect to the self attention layer. In all experiments, we use softmax (Vaswani et al., 2017) to refer to the standard transformer architecture, linear for our proposed linear transformers and lsh-X for Reformer (Kitaev et al., 2020), where $X$ denotes the hashing rounds.
:::

在整个实验中，我们把模型与两个基线比较：使用 softmax 注意力的完整 Transformer，以及 Reformer（Kitaev et al., 2020）——后者是最先进的加速 Transformer 架构。对 Reformer，我们使用其公开代码的 PyTorch 重实现；对完整 Transformer，我们使用 PyTorch 默认实现。注意，Reformer 我们没有使用可逆层（reversible layers），但这不影响结果，因为我们只针对自注意力层测量内存消耗。在所有实验中，我们用 softmax（Vaswani et al., 2017）指代标准 Transformer 架构，用 linear 指代我们提出的线性 Transformer，用 lsh-X 指代 Reformer（Kitaev et al., 2020），其中 $X$ 表示哈希轮数。

::: en
For training the linear transformers, we use the feature map of equation 7. Our PyTorch (Paszke et al., 2019) code with documentation and examples can be found at https://linear-transformers.com/. The constant memory gradient computation of equations 13-15 is implemented in approximately 200 lines of CUDA code.
:::

训练线性 Transformer 时，我们使用式（7）的特征映射。带文档和示例的 PyTorch（Paszke et al., 2019）代码见 https://linear-transformers.com/。式（13）–（15）的常数内存梯度计算用约 200 行 CUDA 代码实现。

### 4.1 合成任务(Synthetic Tasks)

::: en
4.1.1. CONVERGENCE ANALYSIS To examine the convergence properties of linear transformers we train on an artifical copy task with causal masking. Namely, the transformers have to copy a series of symbols similar to the sequence duplication task of Kitaev et al. (2020). We use a sequence of maximum length 128 with 10 Figure 2: Convergence comparison of softmax, linear and reformer attention on a sequence duplication task. linear converges stably and reaches the same final performance as softmax. The details of the experiment are in § 4.1.
:::

4.1.1 收敛分析 为考察线性 Transformer 的收敛特性，我们在一个带因果掩码的人工复制任务（artifical copy task）上训练。也就是说，Transformer 需要复制一串符号，类似 Kitaev et al. (2020) 的序列复制任务。我们使用的序列最大长度为 128，含 10 **图 2**：softmax、linear 与 reformer 注意力在序列复制任务上的收敛比较。linear 收敛平稳，并达到与 softmax 相同的最终性能。实验细节见 § 4.1。

::: en
different symbols separated by a dedicated separator symbol. For all three methods, we train a 4 layer transformer with 8 attention heads using a batch size of 64 and the RAdam optimizer (Liu et al., 2019) with a learning rate of $10^{-3}$ which is reduced to $10^{-4}$ after 3000 updates. Figure 2 depicts the loss with respect to the number of gradient steps. We observe that linear converges smoothly and reaches a lower loss than lsh due to the lack of noise introduced by hashing. In particular, it reaches the same loss as softmax.
:::

个不同符号，以一个专门的分隔符隔开。对这三种方法，我们都训练一个 4 层、8 注意力头的 Transformer，批大小为 64，使用 RAdam 优化器（Liu et al., 2019），学习率为 $10^{-3}$，在 3000 次更新后降为 $10^{-4}$。图 2 给出了损失随梯度步数的变化。我们观察到 linear 收敛平稳，且由于没有哈希带来的噪声，其损失低于 lsh；特别地，它达到了与 softmax 相同的损失。

### 4.1.2 内存与计算需求(MEMORY AND COMPUTATIONAL REQUIREMENTS)

::: en
In this subsection, we compare transformers with respect to their computational and memory requirements. We compute the attention and the gradients for a synthetic input with varying sequence lengths $N \in \{2^9, 2^{10}, \ldots, 2^{16}\}$ and measure the peak allocated GPU memory and required time for each variation of transformer. We scale the batch size inversely with the sequence length and report the time and memory per sample in the batch.
:::

在本小节，我们比较各 Transformer 的计算与内存需求。我们对不同序列长度 $N \in \left\{2^9, 2^{10}, \ldots, 2^{16}\right\}$ 的合成输入计算注意力及其梯度，并测量每种 Transformer 变体所需的峰值 GPU 显存和时间。我们让批大小与序列长度成反比，并报告批内每个样本的时间和内存。

::: en
Figure 1: Comparison of the computational requirements for a forward/backward pass for Reformer (lsh-X), softmax attention and linear attention. Linear and Reformer models scale linearly with the sequence length unlike softmax which scales with the square of the sequence length both in memory and time. Full details of the experiment can be found in § 4.1.
:::

**图 1**：Reformer（lsh-X）、softmax 注意力与线性注意力做一次前向/反向传播的计算需求比较。linear 与 Reformer 模型随序列长度线性扩展，而 softmax 无论内存还是时间都随序列长度的平方扩展。实验全部细节见 § 4.1。

::: en
Every method is evaluated up to the maximum sequence length that fits the GPU memory. For this benchmark we use an NVidia GTX 1080 Ti with 11GB of memory. This results in a maximum sequence length of 4,096 elements for softmax and 16,384 for lsh-4 and lsh-8. As expected, softmax scales quadratically with respect to the sequence length. Our method is faster and requires less memory than the baselines for every configuration, as seen in figure 1. We observe that both Reformer and linear attention scale linearly with the sequence length. Note that although the asymptotic complexity for Reformer is $O(N \log N)$, $\log N$ is small enough and does not affect the computation time.
:::

每种方法都评估到其能装入 GPU 显存的最大序列长度。该基准使用一块 11GB 显存的 NVidia GTX 1080 Ti。因此 softmax 的最大序列长度为 4,096 个元素，lsh-4 和 lsh-8 为 16,384 个。正如所料，softmax 相对序列长度呈平方级扩展。如图 1 所示，我们的方法在每个配置下都比基线更快、更省内存。我们观察到 Reformer 与线性注意力都随序列长度线性扩展。注意，尽管 Reformer 的渐近复杂度是 $O(N \log N)$，但 $\log N$ 足够小，并不影响计算时间。

### 4.2 图像生成(Image Generation)

::: en
Transformers have shown great results on the task of conditional or unconditional autoregressive generation (Radford et al., 2019; Child et al., 2019), however, sampling from transformers is slow due to the task being inherently sequential and the memory scaling with the square of the sequence length. In this section, we train causally masked transformers to predict images pixel by pixel. Our achieved performance in terms of bits per dimension is on par with softmax attention while being able to generate images more than 1,000 times faster and with constant memory per image from the first to the last pixel. We refer the reader to our supplementary for comparisons in terms of training evolution, quality of generated images and time to generate a single image. In addition, we also compare with a faster softmax transformer that caches the keys and values during inference, in contrast to the PyTorch implementation.
:::

Transformer 在条件或无条件自回归生成任务上表现极佳（Radford et al., 2019; Child et al., 2019），然而由于该任务本质上串行、且内存随序列长度平方增长，从 Transformer 采样很慢。本节我们训练带因果掩码的 Transformer 逐像素预测图像。我们取得的每维比特数（bits per dimension）性能与 softmax 注意力相当，同时从第一个像素到最后一个像素，每张图像都能以快 1,000 多倍的速度、常数内存生成。训练过程、生成图像质量以及单张图像生成时间的对比见我们的补充材料。此外，我们还与一个更快的 softmax Transformer 比较——与 PyTorch 实现不同，它在推断时缓存键和值。

### 4.2.1 MNIST(MNIST)

::: en
First, we evaluate our model on image generation with autoregressive transformers on the widely used MNIST dataset (LeCun et al., 2010). The architecture for this experiment comprises 8 attention layers with 8 attention heads each. We
:::

首先，我们在广泛使用的 MNIST 数据集（LeCun et al., 2010）上用自回归 Transformer 评估图像生成。该实验的架构包含 8 个注意力层，每层 8 个注意力头。我们

::: en
Table 1: Comparison of autoregressive image generation of MNIST images. Our linear transformers achieve almost the same bits/dim as the full softmax attention but more than 300 times higher throughput in image generation. The full details of the experiment are in § 4.2.1.
:::

**表 1**：MNIST 图像自回归生成的比较。我们的线性 Transformer 取得的 bits/dim 与完整 softmax 注意力几乎相同，但图像生成吞吐高 300 多倍。实验全部细节见 § 4.2.1。

::: en
set the embedding size to 256 which is 32 dimensions per head. Our feed forward dimensions are 4 times larger than our embedding size. We model the output with a mixture of 10 logistics as introduced by Salimans et al. (2017). We use the RAdam optimizer with a learning rate of $10^{-4}$ and train all models for 250 epochs. For the reformer baseline, we use 1 and 4 hashing rounds. Furthermore, as suggested in Kitaev et al. (2020), we use 64 buckets and chunks with approximately 32 elements. In particular, we divide the 783 long input sequence to 27 chunks of 29 elements each. Since the sequence length is realtively small, namely only 784 pixels, to remove differences due to different batch sizes we use a batch size of 10 for all methods.
:::

把嵌入维度（embedding size）设为 256，即每个头 32 维。前馈层维度是嵌入维度的 4 倍。我们按照 Salimans et al. (2017) 的做法，用 10 个逻辑斯蒂分布的混合（mixture of logistics）对输出建模。使用 RAdam 优化器，学习率 $10^{-4}$，所有模型训练 250 个 epoch。Reformer 基线使用 1 轮和 4 轮哈希；并且按 Kitaev et al. (2020) 的建议使用 64 个桶（bucket）和每块约 32 个元素的块（chunk）——具体地，我们把 783 长的输入序列分成 27 块、每块 29 个元素。由于序列长度相对较小（只有 784 个像素），为消除批大小不同带来的差异，所有方法都用 10 的批大小。

::: en
Table 1 summarizes the results. We observe that linear transformers achieve almost the same performance, in terms of final perplexity, as softmax transformers while being able to generate images more than 300 times faster. This is achieved due to the low memory requirements of our model, which is able to simultaneously generate 10,000 MNIST images with a single GPU. In particular, the memory is constant with respect to the sequence length because the only thing that needs to be stored between pixels are the $s_i$ and $z_i$ values as described in equations 18 and 19. On the other hand, both softmax and Reformer require memory that increases with the length of the sequence.
:::

表 1 汇总了结果。我们观察到，线性 Transformer 在最终困惑度上取得与 softmax Transformer 几乎相同的性能，同时生成图像的速度快 300 多倍。这得益于我们模型的低内存需求：它能在单块 GPU 上同时生成 10,000 张 MNIST 图像。特别地，其内存相对序列长度是常数，因为像素之间需要存储的只有式（18）和式（19）所述的 $s_i$ 与 $z_i$。另一方面，softmax 和 Reformer 的内存都随序列长度增长。

::: en
Image completions and unconditional samples from our MNIST model can be seen in figure 3. We observe that our linear transformer generates very convincing samples with sharp boundaries and no noise. In the case of image completion, we also observe that the transformer learns to use the same stroke style and width as the original image effectively attending over long temporal distances. Note that as the achieved perplexity is more or less the same for all models, we do not observe qualitative differences between the generated samples from different models.
:::

我们 MNIST 模型的图像补全（image completion）与无条件样本见图 3。我们观察到线性 Transformer 生成的样本非常逼真，边界清晰、没有噪声。在图像补全中，我们还观察到 Transformer 学会使用与原图相同的笔画风格和粗细，实际上是在长时程距离上做注意力。注意，由于所有模型达到的困惑度大致相同，我们在不同模型生成的样本之间没有观察到质量上的差异。

### 4.2.2 CIFAR-10(CIFAR-10)

::: en
The benefits of our linear formulation increase as the sequence length increases. To showcase that, we train 16 layer
:::

我们线性表述的好处随序列长度增加而增大。为展示这一点，我们训练 16 层

::: en
Table 2: We train autoregressive transformers for 1 week on a single GPU to generate CIFAR-10 images. Our linear transformer completes 3 times more epochs than softmax, which results in better perplexity. Our model generates images 4,000× faster than the baselines. The full details of the experiment are in § 4.2.2.
:::

**表 2**：我们在单块 GPU 上训练自回归 Transformer 一周以生成 CIFAR-10 图像。我们的线性 Transformer 完成的 epoch 数是 softmax 的 3 倍，从而获得更好的困惑度。我们的模型生成图像比基线快 4,000 倍。实验全部细节见 § 4.2.2。

::: en
transformers to generate CIFAR-10 images (Krizhevsky et al., 2009). For each layer we use the same configuration as in the previous experiment. For Reformer, we use again 64 buckets and 83 chunks of 37 elements, which is approximately 32, as suggested in the paper. Since the sequence length is almost 4 times larger than for the previous experiment, the full transformer can only be used with a batch size of 1 in the largest GPU that is available to us, namely an NVidia P40 with 24GB of memory. For both the linear transformer and reformer, we use a batch size of 4. All models are trained for 7 days. We report results in terms of bits per dimension and image generation throughput in table 2. Note that although the main point of this experiment is not the final perplexity, it is evident that as the sequence length grows, the fast transformer models become increasingly more efficient per GPU hour, achieving better scores than their slower counterparts.
:::

的 Transformer 来生成 CIFAR-10 图像（Krizhevsky et al., 2009）。每层配置与上一实验相同。Reformer 再次使用 64 个桶和 83 块、每块 37 个元素（约等于论文建议的 32）。由于序列长度几乎是上一实验的 4 倍，完整 Transformer 在我们可用的最大 GPU（24GB 显存的 NVidia P40）上只能以 1 的批大小使用；线性 Transformer 和 Reformer 用 4 的批大小。所有模型训练 7 天。我们在表 2 中报告每维比特数和图像生成吞吐量。注意，虽然本实验的重点不在最终困惑度，但显然随着序列长度增长，快速的 Transformer 模型每 GPU 小时的效率越来越高，得分超过较慢的同类模型。

::: en
As the memory and time to generate a single pixel scales quadratically with the number of pixels for both Reformer and softmax attention, the increase in throughput for our linear transformer is even more pronounced. In particular, for every image generated by the softmax transformer, our method can generate 4,460 images. Image completions and unconditional samples from our model can be seen in figure 4. We observe that our model generates images with spatial consistency and can complete images convincigly without significantly hindering the recognition of the image category. For instance, in figure 4b, all images have successfully completed the dog’s nose (first row) or the windshield of the truck (last row).
:::

由于 Reformer 和 softmax 注意力生成单个像素的内存与时间都随像素数平方增长，我们线性 Transformer 的吞吐量提升更加显著：softmax Transformer 每生成一张图像，我们的方法能生成 4,460 张。我们模型的图像补全与无条件样本见图 4。我们观察到模型生成的图像具有空间一致性，能令人信服地补全图像，且不会显著妨碍图像类别的识别。例如在图 4b 中，所有图像都成功补全了狗的鼻子（第一行）或卡车的挡风玻璃（最后一行）。

### 4.3 自动语音识别(Automatic Speech Recognition)

::: en
To show that our method can also be used for nonautoregressive tasks, we evaluate the performance of linear transformers in end-to-end automatic speech recognition using Connectionist Temporal Classification (CTC) loss (Graves et al., 2006). In this setup, we predict a distribution over phonemes for each input frame in a non autore- Figure 3: Unconditional samples and image completions generated by our method for MNIST. (a) depicts the occluded orignal images, (b) the completions and (c) the original. Our model achieves comparable bits/dimension to softmax, while having more than 300 times higher throughput, generating 142 images/second. For details see § 4.2.1.
:::

为表明我们的方法也可用于非自回归任务，我们使用联结主义时序分类（Connectionist Temporal Classification, CTC）损失（Graves et al., 2006）评估线性 Transformer 在端到端自动语音识别中的性能。在该设置中，我们为每个输入帧预测音素上的分布，采用非自回 **图 3**：我们的方法在 MNIST 上生成的无条件样本与图像补全。(a) 为被遮挡的原始图像（occluded orignal images），(b) 为补全结果，(c) 为原图。我们的模型取得了与 softmax 相当的 bits/dimension，同时吞吐量高 300 多倍，每秒生成 142 张图像。详情见 § 4.2.1。

::: en
Table 3: Performance comparison in automatic speech recognition on the WSJ dataset. The results are given in the form of phoneme error rate (PER) and training time per epoch. Our model outperforms the LSTM and Reformer while being faster to train and evaluate. Details of the experiment can be found in § 4.3.
:::

**表 3**：WSJ 数据集上自动语音识别的性能比较。结果以音素错误率（phoneme error rate, PER）和每 epoch 训练时间给出。我们的模型优于 LSTM 和 Reformer，同时训练与评估更快。实验细节见 § 4.3。

::: en
gressive fashion. We use the 80 hour WSJ dataset (Paul & Baker, 1992) with 40-dimensional mel-scale filterbanks without temporal differences as features. The dataset contains sequences with 800 frames on average and a maximum sequence length of 2,400 frames. For this task, we also compare with a bidirectional LSTM (Hochreiter & Schmidhuber, 1997) with 3 layers of hidden size 320. We use the Adam optimizer (Kingma & Ba, 2014) with a learning rate of $10^{-3}$ which is reduced when the validation error stops decreasing. For the transformer models, we use 9 layers with 6 heads with the same embedding dimensions as for the image experiments. As an optimizer, we use RAdam with an initial learning rate of $10^{-4}$ that is divided by 2 when the validation error stops decreasing.
:::

归方式。我们使用 80 小时的 WSJ 数据集（Paul & Baker, 1992），特征为不带时间差的 40 维梅尔刻度滤波器组（mel-scale filterbank）。数据集中序列平均 800 帧，最大序列长度为 2,400 帧。该任务我们还与一个 3 层、隐层大小 320 的双向 LSTM（Hochreiter & Schmidhuber, 1997）比较。我们使用 Adam 优化器（Kingma & Ba, 2014），学习率 $10^{-3}$，当验证误差不再下降时将其降低。对 Transformer 模型，我们使用 9 层、6 个头，嵌入维度与图像实验相同。优化器使用 RAdam，初始学习率 $10^{-4}$，当验证误差不再下降时除以 2。

::: en
All models are evaluated in terms of phoneme error rate (PER) and training time per epoch. We observe that linear Figure 4: Unconditional samples and image completions generated by our method for CIFAR-10. (a) depicts the occluded orignal images, (b) the completions and (c) the original. As the sequence length grows linear transformers become more efficient compared to softmax attention. Our model achieves more than 4,000 times higher throughput and generates 17.85 images/second. For details see § 4.2.2.
:::

所有模型都以音素错误率（PER）和每 epoch 训练时间评估。我们观察到 linear **图 4**：我们的方法在 CIFAR-10 上生成的无条件样本与图像补全。(a) 为被遮挡的原始图像，(b) 为补全结果，(c) 为原图。随着序列长度增长，线性 Transformer 相比 softmax 注意力变得更高效。我们的模型取得 4,000 多倍的吞吐量提升，每秒生成 17.85 张图像。详情见 § 4.2.2。

::: en
outperforms the recurrent network baseline and Reformer both in terms of performance and speed by a large margin, as seen in table 3. Note that the softmax transformer, achieves lower phone error rate in comparison to all baselines, but is significantly slower. In particular, linear transformer is more than 3× faster per epoch. We provide training evolution plots in the supplementary.
:::

在性能和速度上都大幅优于循环网络基线和 Reformer，见表 3。注意，softmax Transformer 的音素错误率低于所有基线，但明显更慢。特别地，linear Transformer 每 epoch 快 3 倍以上。训练过程曲线见补充材料。

### 5 结论(Conclusions)

::: en
In this work, we presented linear transformer, a model that significantly reduces the memory and computational cost of the original transformers. In particular, by exploiting the associativity property of matrix products we are able to compute the self-attention in time and memory that scales linearly with respect to the sequence length. We show that our model can be used with causal masking and still retain its linear asymptotic complexities. Finally, we express the transformer model as a recurrent neural network, which allows us to perform inference on autoregressive tasks thousands of time faster.
:::

本文提出了线性 Transformer，一个显著降低原版 Transformer 内存与计算成本的模型。特别地，通过利用矩阵乘法的结合律，我们能够以相对序列长度线性扩展的时间和内存计算自注意力。我们证明模型可以配合因果掩码使用，同时保持其线性渐近复杂度。最后，我们把 Transformer 模型表示为循环神经网络，从而能把自回归任务的推断加速数千倍。

::: en
This property opens a multitude of directions for future research regarding the storage and retrieval of information in both RNNs and transformers. Another line of research to be explored is related to the choice of feature map for linear attention. For instance, approximating the RBF kernel with random Fourier features could allow us to use models pretrained with softmax attention.
:::

这一性质为 RNN 与 Transformer 中信息的存储与提取开辟了众多研究方向。另一条值得探索的路线与线性注意力特征映射的选择有关。例如，用随机傅里叶特征（random Fourier features）近似 RBF 核，可以让我们使用以 softmax 注意力预训练的模型。

::: en
Acknowledgements. Angelos Katharopoulos was supported by the Swiss National Science Foundation under grant numbers FNS-30209 ”ISUL” and FNS-30224 ”CORTI”. Apoorv Vyas was supported by the Swiss National Science Foundation under grant number FNS-30213 ”SHISSM”. Nikolaos Pappas was supported by the Swiss National Science Foundation under grant number P400P2 183911 ”UNISON”.
:::

致谢：Angelos Katharopoulos 受瑞士国家科学基金会资助（资助号 FNS-30209 ”ISUL” 与 FNS-30224 ”CORTI”）。Apoorv Vyas 受瑞士国家科学基金会资助（资助号 FNS-30213 ”SHISSM”）。Nikolaos Pappas 受瑞士国家科学基金会资助（资助号 P400P2 183911 ”UNISON”）。

## 要点速览

- 自注意力只要相似度函数非负，就能写成核特征映射的线性点积 $\mathrm{sim}(q,k)=\phi(q)^\top\phi(k)$；softmax 只是 $\exp(q^\top k/\sqrt{D})$ 这一特例。
- 结合律是降复杂度的关键：把 $(\phi(Q)\phi(K)^\top)V$ 改写为 $\phi(Q)(\phi(K)^\top V)$，先算汇总矩阵再左乘查询，复杂度从 **$O(N^2)$** 降到 **$O(N)$**，内存同样线性。
- 实验用特征映射 $\phi(x)=\mathrm{elu}(x)+1$；指数核的特征映射无穷维、精确 softmax 无法线性化，2 次多项式核复杂度 $O(ND^2M)$，在 $N>D^2$ 时占优。
- 因果掩码下累积和 $S_i$、$Z_i$ 由 $S_{i-1}$、$Z_{i-1}$ 常数时间递推，**训练并行、推断常数内存**；梯度也写成累积和，前向/反向共 $O(NCM)$ 时间，用约 **200 行** CUDA 实现。
- **任何带因果掩码的 Transformer 层都是一个 RNN**：隐状态即注意力记忆 $s$ 与归一化记忆 $z$ 两个矩阵；这是关于时间的循环，与 Universal Transformer 的深度循环不同。
- MNIST 自回归图像生成：bits/dim 0.644（softmax 0.621），吞吐 **142.8 张/秒（317×）**，单 GPU 可同时生成 **10,000** 张。
- CIFAR-10：同样一周单 GPU，linear 完成 **3 倍** epoch、困惑度更好（3.40 对 3.47），生成 **4,462×** 快（17.85 张/秒）——序列越长线性化优势越大。
- WSJ 语音识别（CTC）：linear 音素错误率 **8.08**，优于 Bi-LSTM（10.94）与 Reformer（9.33）；softmax 最低（5.12）但每 epoch 慢 **3 倍以上**。
- 对比 Reformer：LSH 要求键与查询相同，无法用于键须异于查询的解码任务；线性 Transformer 对查询和键无约束，且相对序列长度线性扩展。
- 作者展望：用随机傅里叶特征近似 RBF 核，或可复用 softmax 预训练模型；“Transformer 即 RNN”的视角为信息存储与检索的统一研究开路。
