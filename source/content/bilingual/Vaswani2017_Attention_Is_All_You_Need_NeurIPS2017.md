---
title: "Attention Is All You Need"
title_zh: "Attention Is All You Need:注意力就是你所需要的一切"
authors: Ashish Vaswani, Noam Shazeer, Niki Parmar, Jakob Uszkoreit, Llion Jones, Aidan N. Gomez, Łukasz Kaiser, Illia Polosukhin
venue: "NeurIPS 2017 · Google Brain / Google Research"
kind: paper
tags: Transformer,自注意力,机器翻译,序列建模,并行训练,架构奠基
summary: 提出 Transformer：弃用循环与卷积，仅以多头自注意力建模全局依赖，辅以正弦位置编码；在 WMT 2014 英德/英法翻译上取得 28.4 与 41.0 BLEU 新纪录，big 模型 8 块 P100 仅训 3.5 天。
---

## 导读

2017 年之前，序列建模几乎被循环神经网络（RNN/LSTM/GRU）垄断：计算沿符号位置逐时间步展开，样本内无法并行，序列一长尤甚。NeurIPS 2017 的这篇论文回答干脆——Attention Is All You Need：提出 Transformer，全部移除循环与卷积，只靠注意力建立输入输出的全局依赖，可大规模并行——base 模型 8 块 P100 训 12 小时即刷新翻译最先进水平。

核心构件有三：缩放点积注意力 $\mathrm{softmax}\left(\frac{QK^T}{\sqrt{d_k}}\right)V$——查询与所有键算点积、除以 $\sqrt{d_k}$ 后 softmax 加权；多头注意力——$h = 8$ 个头、每头 $d_k = d_v = 64$（$d_{\text{model}}/h$），让模型在不同子空间关注不同位置，总计算量与全维度单头相当；正弦位置编码——用不同频率的正弦/余弦函数（波长从 $2\pi$ 到 $10000 \cdot 2\pi$ 呈几何级数）注入词序信息，还可外推到更长序列。

结果碾压：WMT 2014 英德翻译 28.4 BLEU，超出此前最佳（含集成）2.0 以上；英法 41.0 BLEU，训练成本不到此前最优的 1/4；big 模型 8 块 P100 只训 3.5 天。换到成分句法分析，不加任务定制也有 91.3/92.7 F1（仅 WSJ/半监督），仅次于 RNNG。

把它放进「给开发者的 LLM」一讲再合适不过：今天所有大模型的骨架都源于此文。同讲的《Transformers are RNNs》将其推广到线性复杂度，Anthropic 的《Effective Context Engineering for AI Agents》教你在这副骨架上管理上下文。

## 全文对照翻译

> **译注**:覆盖第 1–7 节全部正文、图 1 与表 1 表注及致谢；本 PDF 为 NeurIPS 正式版（第 1 页为 Google 版权声明页、无摘要，正文第 2–10 页），第 11–15 页参考文献未收录，表 2/3/4 的表注因串入正文段而随英文修正剔除、四个表格的表体碎片与公式残片以 skip 跳过，表中数字请对照原文 PDF。提取噪声已按 PDF 逐条修正（跨行连字与 URL 断行、分式 $1/\sqrt{d_k}$、公式下标错乱、缺漏的 $P_{\text{drop}} = 0.1$ 与 $PE_{pos}$、串入的图表注），另有一条正文（3.2.1 节注意力函数比较）被提取器误标为脚注、第 5 号脚注（各 GPU 的 TFLOPS 取值）未被提取，请见原文。原文自身笔误（combined with fact、from with、another research goals）按原样保留；正文提到的注意力可视化“附录”在本版本中并不存在。

### 1 引言(Introduction)

::: en
Recurrent neural networks, long short-term memory [13] and gated recurrent [7] neural networks in particular, have been firmly established as state of the art approaches in sequence modeling and transduction problems such as language modeling and machine translation [35, 2, 5]. Numerous efforts have since continued to push the boundaries of recurrent language models and encoder-decoder architectures [38, 24, 15].
:::

循环神经网络（recurrent neural networks），尤其是长短期记忆 [13] 和门控循环 [7] 神经网络，早已被确立为语言建模和机器翻译等序列建模与转换（transduction）问题的最先进方法 [35, 2, 5]。此后的大量工作持续推动着循环语言模型与编码器-解码器（encoder-decoder）架构的边界 [38, 24, 15]。

::: en
Recurrent models typically factor computation along the symbol positions of the input and output sequences. Aligning the positions to steps in computation time, they generate a sequence of hidden states $h_t$, as a function of the previous hidden state $h_{t-1}$ and the input for position $t$. This inherently sequential nature precludes parallelization within training examples, which becomes critical at longer sequence lengths, as memory constraints limit batching across examples. Recent work has achieved significant improvements in computational efficiency through factorization tricks [21] and conditional computation [32], while also improving model performance in case of the latter. The fundamental constraint of sequential computation, however, remains.
:::

循环模型通常沿输入和输出序列的符号位置来分解计算：它们把位置与计算时间中的步骤对齐，将隐藏状态序列 $h_t$ 生成为前一隐藏状态 $h_{t-1}$ 和位置 $t$ 输入的函数。这种内在的顺序性使得训练样本内部无法并行化，而序列越长这一点越是关键，因为内存限制约束了跨样本的批量大小。近期工作通过因式分解技巧 [21] 和条件计算 [32] 在计算效率上取得了显著改进，后者还同时提升了模型性能。然而，顺序计算这一根本约束依然存在。

::: en
Attention mechanisms have become an integral part of compelling sequence modeling and transduction models in various tasks, allowing modeling of dependencies without regard to their distance in the input or output sequences [2, 19]. In all but a few cases [27], however, such attention mechanisms are used in conjunction with a recurrent network.
:::

在各类任务中，注意力机制已成为出色的序列建模与转换模型不可或缺的组成部分，它允许对依赖关系建模而不论其在输入或输出序列中的距离远近 [2, 19]。然而，除少数例外 [27]，这类注意力机制仍是与循环网络配合使用的。

::: en
In this work we propose the Transformer, a model architecture eschewing recurrence and instead relying entirely on an attention mechanism to draw global dependencies between input and output. The Transformer allows for significantly more parallelization and can reach a new state of the art in translation quality after being trained for as little as twelve hours on eight P100 GPUs.
:::

在这项工作中，我们提出 Transformer，一种摒弃循环、完全依靠注意力机制来建立输入与输出之间全局依赖的模型架构。Transformer 允许显著更高的并行度，只需在 8 块 P100 GPU 上训练短短十二小时，就能在翻译质量上达到新的最先进水平。

### 2 背景(Background)

::: en
The goal of reducing sequential computation also forms the foundation of the Extended Neural GPU [16], ByteNet [18] and ConvS2S [9], all of which use convolutional neural networks as basic building block, computing hidden representations in parallel for all input and output positions. In these models, the number of operations required to relate signals from two arbitrary input or output positions grows in the distance between positions, linearly for ConvS2S and logarithmically for ByteNet. This makes it more difficult to learn dependencies between distant positions [12]. In the Transformer this is reduced to a constant number of operations, albeit at the cost of reduced effective resolution due to averaging attention-weighted positions, an effect we counteract with Multi-Head Attention as described in section 3.2.
:::

减少顺序计算的目标同样是扩展神经 GPU（Extended Neural GPU）[16]、ByteNet [18] 和 ConvS2S [9] 的立身之本，它们都以卷积神经网络为基本构件，为所有输入和输出位置并行计算隐藏表示。在这些模型中，关联两个任意输入或输出位置信号所需的运算次数会随位置间距离增长——对 ConvS2S 是线性增长，对 ByteNet 是对数增长。这使得学习远距离位置之间的依赖更加困难 [12]。在 Transformer 中，这一运算次数被缩减为常数，尽管代价是因对注意力加权位置取平均而降低了有效分辨率——我们用 3.2 节所述的多头注意力（Multi-Head Attention）来抵消这一影响。

::: en
Self-attention, sometimes called intra-attention is an attention mechanism relating different positions of a single sequence in order to compute a representation of the sequence. Self-attention has been used successfully in a variety of tasks including reading comprehension, abstractive summarization, textual entailment and learning task-independent sentence representations [4, 27, 28, 22].
:::

自注意力（self-attention），有时也称内部注意力（intra-attention），是一种把单个序列中不同位置关联起来以计算该序列表示的注意力机制。自注意力已被成功用于多种任务，包括阅读理解、抽象摘要、文本蕴含以及学习与任务无关的句子表示 [4, 27, 28, 22]。

::: en
End-to-end memory networks are based on a recurrent attention mechanism instead of sequence-aligned recurrence and have been shown to perform well on simple-language question answering and language modeling tasks [34].
:::

端到端记忆网络基于循环注意力机制而非序列对齐（sequence-aligned）的循环结构，已被证明在简单语言问答和语言建模任务上表现良好 [34]。

::: en
To the best of our knowledge, however, the Transformer is the first transduction model relying entirely on self-attention to compute representations of its input and output without using sequence-aligned RNNs or convolution. In the following sections, we will describe the Transformer, motivate self-attention and discuss its advantages over models such as [17, 18] and [9].
:::

然而据我们所知，Transformer 是首个完全依赖自注意力来计算其输入和输出表示、而不使用序列对齐的 RNN 或卷积的转换模型。在接下来的章节中，我们将描述 Transformer，阐明自注意力的动机，并讨论它相对于 [17, 18] 和 [9] 等模型的优点。

### 3 模型架构(Model Architecture)

::: en
Most competitive neural sequence transduction models have an encoder-decoder structure [5, 2, 35]. Here, the encoder maps an input sequence of symbol representations $(x_1, \ldots, x_n)$ to a sequence of continuous representations $z = (z_1, \ldots, z_n)$. Given $z$, the decoder then generates an output sequence $(y_1, \ldots, y_m)$ of symbols one element at a time. At each step the model is auto-regressive [10], consuming the previously generated symbols as additional input when generating the next.
:::

大多数有竞争力的神经序列转换模型都具有编码器-解码器结构 [5, 2, 35]。这里，编码器把符号表示的输入序列 $(x_1, \ldots, x_n)$ 映射为连续表示的序列 $z = (z_1, \ldots, z_n)$。给定 $z$，解码器随后一次一个元素地生成符号输出序列 $(y_1, \ldots, y_m)$。在每一步，模型都是自回归（auto-regressive）的 [10]，生成下一个符号时会把已生成的符号作为额外输入。

::: en
Figure 1: The Transformer - model architecture.
:::

**图 1**：Transformer——模型架构。

::: en
The Transformer follows this overall architecture using stacked self-attention and point-wise, fully connected layers for both the encoder and decoder, shown in the left and right halves of Figure 1, respectively.
:::

Transformer 遵循这一总体架构：编码器和解码器都使用堆叠的自注意力层与逐位置、全连接的层，分别如图 1 的左半部分和右半部分所示。

### 3.1 编码器与解码器堆栈(Encoder and Decoder Stacks)

::: en
Encoder: The encoder is composed of a stack of $N = 6$ identical layers. Each layer has two sub-layers. The first is a multi-head self-attention mechanism, and the second is a simple, position-wise fully connected feed-forward network. We employ a residual connection [11] around each of the two sub-layers, followed by layer normalization [1]. That is, the output of each sub-layer is $\mathrm{LayerNorm}(x + \mathrm{Sublayer}(x))$, where $\mathrm{Sublayer}(x)$ is the function implemented by the sub-layer itself. To facilitate these residual connections, all sub-layers in the model, as well as the embedding layers, produce outputs of dimension $d_{\text{model}} = 512$.
:::

编码器：编码器由 $N = 6$ 个相同的层堆叠而成。每层有两个子层。第一个是多头自注意力机制，第二个是简单的逐位置（position-wise）全连接前馈网络。我们在两个子层各自的周围采用残差连接（residual connection）[11]，其后接层归一化（layer normalization）[1]。也就是说，每个子层的输出为 $\mathrm{LayerNorm}(x + \mathrm{Sublayer}(x))$，其中 $\mathrm{Sublayer}(x)$ 是该子层自身实现的函数。为了便于这些残差连接，模型中的所有子层以及嵌入层都产生 $d_{\text{model}} = 512$ 维的输出。

::: en
Decoder: The decoder is also composed of a stack of $N = 6$ identical layers. In addition to the two sub-layers in each encoder layer, the decoder inserts a third sub-layer, which performs multi-head attention over the output of the encoder stack. Similar to the encoder, we employ residual connections around each of the sub-layers, followed by layer normalization. We also modify the self-attention sub-layer in the decoder stack to prevent positions from attending to subsequent positions. This masking, combined with fact that the output embeddings are offset by one position, ensures that the predictions for position $i$ can depend only on the known outputs at positions less than $i$.
:::

解码器：解码器同样由 $N = 6$ 个相同的层堆叠而成。除了每个编码器层中的两个子层之外，解码器还插入第三个子层，对编码器堆栈的输出执行多头注意力。与编码器类似，我们在每个子层周围采用残差连接，其后接层归一化。我们还修改了解码器堆栈中的自注意力子层，以防止位置关注到其后的位置。这种掩码，再加上输出嵌入偏移一个位置的事实，确保对位置 $i$ 的预测只能依赖位置小于 $i$ 的已知输出。

### 3.2 注意力(Attention)

::: en
An attention function can be described as mapping a query and a set of key-value pairs to an output, where the query, keys, values, and output are all vectors. The output is computed as a weighted sum of the values, where the weight assigned to each value is computed by a compatibility function of the query with the corresponding key.
:::

注意力函数可以描述为把一个查询（query）和一组键-值对（key-value pairs）映射为一个输出，其中查询、键、值和输出都是向量。输出被计算为这些值的加权求和，其中分配给每个值的权重由查询与相应键的兼容性函数计算得到。

### 3.2.1 缩放点积注意力(Scaled Dot-Product Attention)

::: en
We call our particular attention "Scaled Dot-Product Attention" (Figure 2). The input consists of queries and keys of dimension $d_k$, and values of dimension $d_v$. We compute the dot products of the query with all keys, divide each by $\sqrt{d_k}$, and apply a softmax function to obtain the weights on the values.
:::

我们把自己的这种注意力称为“缩放点积注意力”（Scaled Dot-Product Attention）（图 2）。输入由维度为 $d_k$ 的查询和键、以及维度为 $d_v$ 的值组成。我们计算查询与所有键的点积，把每个点积除以 $\sqrt{d_k}$，然后应用 softmax 函数得到这些值的权重。

::: en
In practice, we compute the attention function on a set of queries simultaneously, packed together into a matrix $Q$. The keys and values are also packed together into matrices $K$ and $V$ . We compute the matrix of outputs as: The two most commonly used attention functions are additive attention [2], and dot-product (multiplicative) attention. Dot-product attention is identical to our algorithm, except for the scaling factor of $1/\sqrt{d_k}$. Additive attention computes the compatibility function using a feed-forward network with a single hidden layer. While the two are similar in theoretical complexity, dot-product attention is much faster and more space-efficient in practice, since it can be implemented using highly optimized matrix multiplication code.
:::

实践中，我们同时在一组查询上计算注意力函数，把它们一起打包成矩阵 $Q$。键和值也被一起打包成矩阵 $K$ 和 $V$。我们按下式计算输出矩阵：$$\mathrm{Attention}(Q, K, V) = \mathrm{softmax}\left(\frac{QK^T}{\sqrt{d_k}}\right)V$$ 最常用的两种注意力函数是加性注意力（additive attention）[2] 和点积（乘性）注意力。点积注意力与我们的算法相同，只差一个缩放因子即 $1/\sqrt{d_k}$。加性注意力使用带单个隐藏层的前馈网络计算兼容性函数。虽然二者在理论复杂度上相似，但点积注意力在实践中要快得多、也更节省空间，因为它可以用高度优化的矩阵乘法代码来实现。

::: en
While for small values of $d_k$ the two mechanisms perform similarly, additive attention outperforms dot product attention without scaling for larger values of $d_k$ [3]. We suspect that for large values of $d_k$, the dot products grow large in magnitude, pushing the softmax function into regions where it has extremely small gradients 4. To counteract this effect, we scale the dot products by $1/\sqrt{d_k}$.
:::

当 $d_k$ 较小时，这两种机制表现相近；而当 $d_k$ 较大时，不加缩放的点积注意力会被加性注意力超越 [3]。我们怀疑，对于较大的 $d_k$，点积在数值上会变得很大，把 softmax 推入梯度极小的区域（脚注 4）。为抵消这一影响，我们把点积乘以 $1/\sqrt{d_k}$。

### 3.2.2 多头注意力(Multi-Head Attention)

::: en
Instead of performing a single attention function with $d_{\text{model}}$-dimensional keys, values and queries, we found it beneficial to linearly project the queries, keys and values $h$ times with different, learned linear projections to $d_k$, $d_k$ and $d_v$ dimensions, respectively. On each of these projected versions of queries, keys and values we then perform the attention function in parallel, yielding $d_v$-dimensional output values. These are concatenated and once again projected, resulting in the final values, as depicted in Figure 2.
:::

我们发现，与其用 $d_{\text{model}}$ 维的键、值和查询执行单次注意力函数，不如用不同的、可学习的线性投影把查询、键和值分别线性投影到 $d_k$、$d_k$ 和 $d_v$ 维 $h$ 次，这更有益。然后在这些查询、键和值的投影版本上并行地执行注意力函数，产生 $d_v$ 维的输出值。这些输出被拼接起来，并再次经过投影，得到最终的值，如图 2 所示。

::: en
To illustrate why the dot products get large, assume that the components of $q$ and $k$ are independent random variables with mean 0 and variance 1. Then their dot product, $q \cdot k = \sum_{i=1}^{d_k} q_i k_i$, has mean 0 and variance $d_k$.
:::

**脚注** 为说明点积为何会变大，假设 $q$ 和 $k$ 的分量是相互独立的随机变量，均值 0、方差 1。那么它们的点积 $q \cdot k = \sum_{i=1}^{d_k} q_i k_i$ 均值为 0、方差为 $d_k$。

::: en
Multi-head attention allows the model to jointly attend to information from different representation subspaces at different positions. With a single attention head, averaging inhibits this.
:::

多头注意力使模型能够共同关注来自不同表示子空间、不同位置的信息。若只有单个注意力头，取平均会抑制这一点。

::: en
$$\mathrm{MultiHead}(Q, K, V) = \mathrm{Concat}(\text{head}_1, \ldots, \text{head}_h)W^O$$ where $\text{head}_i = \mathrm{Attention}(QW_i^Q, KW_i^K, VW_i^V)$. Where the projections are parameter matrices $W_i^Q \in \mathbb{R}^{d_{\text{model}} \times d_k}$, $W_i^K \in \mathbb{R}^{d_{\text{model}} \times d_k}$, $W_i^V \in \mathbb{R}^{d_{\text{model}} \times d_v}$ and $W^O \in \mathbb{R}^{h d_v \times d_{\text{model}}}$. In this work we employ $h = 8$ parallel attention layers, or heads. For each of these we use $d_k = d_v = d_{\text{model}}/h = 64$. Due to the reduced dimension of each head, the total computational cost is similar to that of single-head attention with full dimensionality.
:::

$$\mathrm{MultiHead}(Q, K, V) = \mathrm{Concat}(\text{head}_1, \ldots, \text{head}_h)W^O$$ 其中 $\text{head}_i = \mathrm{Attention}(QW_i^Q, KW_i^K, VW_i^V)$。这里的投影都是参数矩阵 $W_i^Q \in \mathbb{R}^{d_{\text{model}} \times d_k}$、$W_i^K \in \mathbb{R}^{d_{\text{model}} \times d_k}$、$W_i^V \in \mathbb{R}^{d_{\text{model}} \times d_v}$ 以及 $W^O \in \mathbb{R}^{h d_v \times d_{\text{model}}}$。本文采用 $h = 8$ 个并行注意力层，即 8 个头（heads）。对其中每一个，我们使用 $d_k = d_v = d_{\text{model}}/h = 64$。由于每个头的维度有所减小，总计算成本与全维度的单头注意力相近。

### 3.2.3 注意力在我们模型中的应用(Applications of Attention in our Model)

::: en
The Transformer uses multi-head attention in three different ways: • In "encoder-decoder attention" layers, the queries come from the previous decoder layer, and the memory keys and values come from the output of the encoder. This allows every position in the decoder to attend over all positions in the input sequence. This mimics the typical encoder-decoder attention mechanisms in sequence-to-sequence models such as [38, 2, 9].
:::

Transformer 以三种不同的方式使用多头注意力：• 在“编码器-解码器注意力”层中，查询来自前一个解码器层，而记忆键和值来自编码器的输出。这使得解码器中的每个位置都能关注输入序列中的所有位置。这模仿了 [38, 2, 9] 等序列到序列模型中典型的编码器-解码器注意力机制。

::: en
• The encoder contains self-attention layers. In a self-attention layer all of the keys, values and queries come from the same place, in this case, the output of the previous layer in the encoder. Each position in the encoder can attend to all positions in the previous layer of the encoder.
:::

• 编码器包含自注意力层。在自注意力层中，所有的键、值和查询都来自同一处，这里是编码器中上一层的输出。编码器中的每个位置可以关注编码器上一层中的所有位置。

::: en
• Similarly, self-attention layers in the decoder allow each position in the decoder to attend to all positions in the decoder up to and including that position. We need to prevent leftward information flow in the decoder to preserve the auto-regressive property. We implement this inside of scaled dot-product attention by masking out (setting to $-\infty$) all values in the input of the softmax which correspond to illegal connections. See Figure 2.
:::

• 类似地，解码器中的自注意力层让解码器中的每个位置都能关注解码器中直到并包括该位置的所有位置。我们需要阻止解码器中向左的信息流动，以保持自回归特性。我们在缩放点积注意力内部实现这一点：把 softmax 输入中所有对应非法连接的值屏蔽掉（设为 $-\infty$）。见图 2。

### 3.3 逐位置前馈网络(Position-wise Feed-Forward Networks)

::: en
In addition to attention sub-layers, each of the layers in our encoder and decoder contains a fully connected feed-forward network, which is applied to each position separately and identically. This consists of two linear transformations with a ReLU activation in between.
:::

除了注意力子层之外，编码器和解码器中的每一层都还包含一个全连接前馈网络，它对每个位置分别且相同地应用。它由两个线性变换组成，中间夹一个 ReLU 激活。$$\mathrm{FFN}(x) = \max(0,\, xW_1 + b_1)W_2 + b_2$$

::: en
While the linear transformations are the same across different positions, they use different parameters from layer to layer. Another way of describing this is as two convolutions with kernel size 1. The dimensionality of input and output is $d_{\text{model}} = 512$, and the inner-layer has dimensionality $d_{\text{ff}} = 2048$.
:::

虽然这些线性变换在不同位置上是相同的，但它们在各层之间使用不同的参数。另一种描述方式是把它看作两个核大小为 1 的卷积。输入和输出的维度是 $d_{\text{model}} = 512$，内层的维度是 $d_{\text{ff}} = 2048$。

### 3.4 嵌入与 Softmax(Embeddings and Softmax)

::: en
Similarly to other sequence transduction models, we use learned embeddings to convert the input tokens and output tokens to vectors of dimension $d_{\text{model}}$. We also use the usual learned linear transformation and softmax function to convert the decoder output to predicted next-token probabilities. In our model, we share the same weight matrix between the two embedding layers and the pre-softmax linear transformation, similar to [30]. In the embedding layers, we multiply those weights by $\sqrt{d_{\text{model}}}$.
:::

与其他序列转换模型类似，我们使用可学习的嵌入把输入词元（token）和输出词元转换为 $d_{\text{model}}$ 维的向量。我们还使用常规的可学习线性变换和 softmax 函数，把解码器输出转换为对下一词元的预测概率。在我们的模型中，我们在两个嵌入层与 pre-softmax 线性变换之间共享同一个权重矩阵，与 [30] 类似。在嵌入层中，我们把这些权重乘以 $\sqrt{d_{\text{model}}}$。

::: en
Table 1: Maximum path lengths, per-layer complexity and minimum number of sequential operations for different layer types. $n$ is the sequence length, $d$ is the representation dimension, $k$ is the kernel size of convolutions and $r$ the size of the neighborhood in restricted self-attention.
:::

**表 1**：不同层类型的最大路径长度、每层复杂度和最少顺序操作数。$n$ 为序列长度，$d$ 为表示维度，$k$ 为卷积的核大小，$r$ 为受限自注意力（restricted self-attention）中邻域的大小。

### 3.5 位置编码(Positional Encoding)

::: en
Since our model contains no recurrence and no convolution, in order for the model to make use of the order of the sequence, we must inject some information about the relative or absolute position of the tokens in the sequence. To this end, we add "positional encodings" to the input embeddings at the bottoms of the encoder and decoder stacks. The positional encodings have the same dimension $d_{\text{model}}$ as the embeddings, so that the two can be summed. There are many choices of positional encodings, learned and fixed [9].
:::

由于我们的模型既不含循环也不含卷积，为了让模型利用序列的顺序，我们必须向序列中注入关于词元相对或绝对位置的信息。为此，我们在编码器和解码器堆栈的底部给输入嵌入加上“位置编码”（positional encodings）。位置编码与嵌入具有相同的维度 $d_{\text{model}}$，因此二者可以相加。位置编码有多种选择：可学习的和固定的 [9]。

::: en
In this work, we use sine and cosine functions of different frequencies: $PE_{(pos,\,2i)} = \sin(pos/10000^{2i/d_{\text{model}}})$ $PE_{(pos,\,2i+1)} = \cos(pos/10000^{2i/d_{\text{model}}})$ where $pos$ is the position and $i$ is the dimension. That is, each dimension of the positional encoding corresponds to a sinusoid. The wavelengths form a geometric progression from $2\pi$ to $10000 \cdot 2\pi$. We chose this function because we hypothesized it would allow the model to easily learn to attend by relative positions, since for any fixed offset $k$, $PE_{pos+k}$ can be represented as a linear function of $PE_{pos}$. We also experimented with using learned positional embeddings [9] instead, and found that the two versions produced nearly identical results (see Table 3 row (E)). We chose the sinusoidal version because it may allow the model to extrapolate to sequence lengths longer than the ones encountered during training.
:::

本文使用不同频率的正弦和余弦函数：$$PE_{(pos,\,2i)} = \sin(pos/10000^{2i/d_{\text{model}}}),\quad PE_{(pos,\,2i+1)} = \cos(pos/10000^{2i/d_{\text{model}}})$$ 其中 $pos$ 是位置，$i$ 是维度。也就是说，位置编码的每个维度都对应一条正弦曲线。波长构成从 $2\pi$ 到 $10000 \cdot 2\pi$ 的几何级数。我们选择这个函数是因为我们假设它能让模型容易学会按相对位置进行关注：因为对任意固定偏移 $k$，$PE_{pos+k}$ 都可以表示为 $PE_{pos}$ 的线性函数。我们也试验过改用可学习的位置嵌入 [9]，发现两个版本产生了几乎相同的结果（见表 3 行 (E)）。我们选择正弦版本，是因为它可能让模型外推到比训练中遇到的更长的序列长度。

### 4 为什么使用自注意力(Why Self-Attention)

::: en
In this section we compare various aspects of self-attention layers to the recurrent and convolutional layers commonly used for mapping one variable-length sequence of symbol representations $(x_1, \ldots, x_n)$ to another sequence of equal length $(z_1, \ldots, z_n)$, with $x_i, z_i \in \mathbb{R}^d$, such as a hidden layer in a typical sequence transduction encoder or decoder. Motivating our use of self-attention we consider three desiderata.
:::

本节把自注意力层与常用于把一个变长符号表示序列 $(x_1, \ldots, x_n)$ 映射为另一个等长序列 $(z_1, \ldots, z_n)$（其中 $x_i, z_i \in \mathbb{R}^d$，例如典型序列转换编码器或解码器中的隐藏层）的循环层和卷积层在多个方面进行比较。作为使用自注意力的理由，我们考虑三个期望特性（desiderata）。

::: en
One is the total computational complexity per layer. Another is the amount of computation that can be parallelized, as measured by the minimum number of sequential operations required.
:::

其一是每层的总计算复杂度。其二是可并行化的计算量，以所需顺序操作的最少次数来衡量。

::: en
The third is the path length between long-range dependencies in the network. Learning long-range dependencies is a key challenge in many sequence transduction tasks. One key factor affecting the ability to learn such dependencies is the length of the paths forward and backward signals have to traverse in the network. The shorter these paths between any combination of positions in the input and output sequences, the easier it is to learn long-range dependencies [12]. Hence we also compare the maximum path length between any two input and output positions in networks composed of the different layer types.
:::

其三是网络中长程依赖之间的路径长度。学习长程依赖是许多序列转换任务中的关键挑战。影响这种依赖学习能力的一个关键因素，是前向和反向信号在网络中必须穿越的路径长度。输入和输出序列中任意位置组合之间的这些路径越短，学习长程依赖就越容易 [12]。因此，我们还比较了由不同层类型构成的网络中任意两个输入和输出位置之间的最大路径长度。

::: en
As noted in Table 1, a self-attention layer connects all positions with a constant number of sequentially executed operations, whereas a recurrent layer requires $O(n)$ sequential operations. In terms of computational complexity, self-attention layers are faster than recurrent layers when the sequence length $n$ is smaller than the representation dimensionality $d$, which is most often the case with sentence representations used by state-of-the-art models in machine translations, such as word-piece [38] and byte-pair [31] representations. To improve computational performance for tasks involving very long sequences, self-attention could be restricted to considering only a neighborhood of size $r$ in the input sequence centered around the respective output position. This would increase the maximum path length to $O(n/r)$. We plan to investigate this approach further in future work.
:::

如表 1 所示，自注意力层用常数次顺序执行的操作连接所有位置，而循环层需要 $O(n)$ 次顺序操作。就计算复杂度而言，当序列长度 $n$ 小于表示维度 $d$ 时，自注意力层比循环层更快——而这在机器翻译最先进模型所用的句子表示中是最常见的情况，例如词片（word-piece）[38] 和字节对（byte-pair）[31] 表示。为了提升涉及超长序列任务的计算性能，可以把自注意力限制为只考虑输入序列中围绕相应输出位置、大小为 $r$ 的邻域。这会把最大路径长度增加到 $O(n/r)$。我们计划在未来的工作中进一步研究这一方法。

::: en
A single convolutional layer with kernel width $k < n$ does not connect all pairs of input and output positions. Doing so requires a stack of $O(n/k)$ convolutional layers in the case of contiguous kernels, or $O(\log_k(n))$ in the case of dilated convolutions [18], increasing the length of the longest paths between any two positions in the network. Convolutional layers are generally more expensive than recurrent layers, by a factor of $k$. Separable convolutions [6], however, decrease the complexity considerably, to $O(k \cdot n \cdot d + n \cdot d^2)$. Even with $k = n$, however, the complexity of a separable convolution is equal to the combination of a self-attention layer and a point-wise feed-forward layer, the approach we take in our model.
:::

核宽 $k < n$ 的单个卷积层并不连接所有输入和输出位置对。要做到这一点，在连续核的情况下需要堆叠 $O(n/k)$ 个卷积层，在膨胀卷积（dilated convolutions）[18] 的情况下需要 $O(\log_k(n))$，这增加了网络中任意两个位置之间最长路径的长度。卷积层通常比循环层昂贵 $k$ 倍。不过，可分离卷积（separable convolutions）[6] 会把复杂度大幅降低到 $O(k \cdot n \cdot d + n \cdot d^2)$。然而即使 $k = n$，可分离卷积的复杂度也等同于一个自注意力层加一个逐位置前馈层的组合——正是我们模型所采用的方案。

::: en
As side benefit, self-attention could yield more interpretable models. We inspect attention distributions from our models and present and discuss examples in the appendix. Not only do individual attention heads clearly learn to perform different tasks, many appear to exhibit behavior related to the syntactic and semantic structure of the sentences.
:::

作为一个附带的好处，自注意力可以产生更可解释的模型。我们检视了模型中的注意力分布，并在附录中给出和讨论示例。不仅各个注意力头清楚地学会了执行不同的任务，许多注意力头还表现出与句子句法和语义结构相关的行为。

### 5 训练(Training)

::: en
This section describes the training regime for our models.
:::

本节描述我们模型的训练方案。

### 5.1 训练数据与分批(Training Data and Batching)

::: en
We trained on the standard WMT 2014 English-German dataset consisting of about 4.5 million sentence pairs. Sentences were encoded using byte-pair encoding [3], which has a shared source-target vocabulary of about 37000 tokens. For English-French, we used the significantly larger WMT 2014 English-French dataset consisting of 36M sentences and split tokens into a 32000 word-piece vocabulary [38]. Sentence pairs were batched together by approximate sequence length. Each training batch contained a set of sentence pairs containing approximately 25000 source tokens and 25000 target tokens.
:::

我们在标准 WMT 2014 英德数据集上训练，它由约 450 万个句对组成。句子使用字节对编码（byte-pair encoding）[3] 编码，源-目标共享词表约 37000 个词元。对于英法任务，我们使用规模大得多的 WMT 2014 英法数据集，由 3600 万个句子组成，并把词元切分为 32000 的词片词表 [38]。句对按近似序列长度一起分批。每个训练批次包含一组句对，约含 25000 个源词元和 25000 个目标词元。

### 5.2 硬件与训练日程(Hardware and Schedule)

::: en
We trained our models on one machine with 8 NVIDIA P100 GPUs. For our base models using the hyperparameters described throughout the paper, each training step took about 0.4 seconds. We trained the base models for a total of 100,000 steps or 12 hours. For our big models,(described on the bottom line of table 3), step time was 1.0 seconds. The big models were trained for 300,000 steps (3.5 days).
:::

我们在一台装有 8 块 NVIDIA P100 GPU 的机器上训练模型。对于使用本文各处所述超参数的基础模型（base），每个训练步约需 0.4 秒。基础模型共训练了 100000 步，即 12 小时。对于大模型（big）（见表 3 底行所述），每步耗时 1.0 秒。大模型训练了 300000 步（3.5 天）。

### 5.3 优化器(Optimizer)

::: en
We used the Adam optimizer [20] with $\beta_1 = 0.9, \beta_2 = 0.98$ and $\epsilon = 10^{-9}$. We varied the learning rate over the course of training, according to the formula: This corresponds to increasing the learning rate linearly for the first warmup_steps training steps, and decreasing it thereafter proportionally to the inverse square root of the step number. We used warmup_steps = 4000.
:::

我们使用 Adam 优化器 [20]，其中 $\beta_1 = 0.9$、$\beta_2 = 0.98$、$\epsilon = 10^{-9}$。我们在整个训练过程中按如下公式调整学习率：$$\mathrm{lrate} = d_{\text{model}}^{-0.5} \cdot \min(\text{step\_num}^{-0.5},\ \text{step\_num} \cdot \text{warmup\_steps}^{-1.5})$$ 这对应于在前 warmup_steps 个训练步中线性增大学习率，此后按步数的平方根倒数成比例地减小。我们使用 warmup_steps = 4000。

### 5.4 正则化(Regularization)

::: en
We employ three types of regularization during training:
:::

我们在训练期间采用三种类型的正则化：

::: en
Residual Dropout We apply dropout [33] to the output of each sub-layer, before it is added to the sub-layer input and normalized. In addition, we apply dropout to the sums of the embeddings and the positional encodings in both the encoder and decoder stacks. For the base model, we use a rate of $P_{\text{drop}} = 0.1$. Label Smoothing During training, we employed label smoothing of value $\epsilon_{\text{ls}} = 0.1$ [36]. This hurts perplexity, as the model learns to be more unsure, but improves accuracy and BLEU score.
:::

**残差 Dropout** 我们对每个子层的输出应用 dropout [33]，然后再把它加到子层输入上并进行归一化。此外，我们对编码器和解码器堆栈中嵌入与位置编码之和应用 dropout。对于基础模型，我们使用的比率为 $P_{\text{drop}} = 0.1$。**标签平滑** 训练期间，我们采用了取值为 $\epsilon_{\text{ls}} = 0.1$ 的标签平滑（label smoothing）[36]。这会损害困惑度（perplexity），因为模型学会得更加不确定，但能提高准确率和 BLEU 分数。

### 6 结果(Results)

### 6.1 机器翻译(Machine Translation)

::: en
On the WMT 2014 English-to-German translation task, the big transformer model (Transformer (big) in Table 2) outperforms the best previously reported models (including ensembles) by more than 2.0 BLEU, establishing a new state-of-the-art BLEU score of 28.4. The configuration of this model is listed in the bottom line of Table 3. Training took 3.5 days on 8 P100 GPUs. Even our base model surpasses all previously published models and ensembles, at a fraction of the training cost of any of the competitive models.
:::

在 WMT 2014 英译德任务上，大 Transformer 模型（表 2 中的 Transformer (big)）比此前报道的最好模型（包括集成模型）高出 2.0 BLEU 以上，确立了 28.4 的新最先进 BLEU 分数。该模型的配置列于表 3 底行。训练在 8 块 P100 GPU 上花了 3.5 天。即便是我们的基础模型，也以远低于任何有竞争力模型的训练成本超越了所有此前发表过的模型和集成模型。

::: en
On the WMT 2014 English-to-French translation task, our big model achieves a BLEU score of 41.0, outperforming all of the previously published single models, at less than 1/4 the training cost of the previous state-of-the-art model. The Transformer (big) model trained for English-to-French used dropout rate $P_{\text{drop}} = 0.1$, instead of 0.3. For the base models, we used a single model obtained by averaging the last 5 checkpoints, which were written at 10-minute intervals. For the big models, we averaged the last 20 checkpoints. We used beam search with a beam size of 4 and length penalty $\alpha = 0.6$ [38]. These hyperparameters were chosen after experimentation on the development set. We set the maximum output length during inference to input length + 50, but terminate early when possible [38].
:::

在 WMT 2014 英译法任务上，我们的大模型取得了 41.0 的 BLEU 分数，超过所有此前发表的单模型，训练成本不到此前最先进模型的 1/4。为英译法训练的 Transformer (big) 模型使用的 dropout 率为 $P_{\text{drop}} = 0.1$，而不是 0.3。对于基础模型，我们使用由最后 5 个检查点（checkpoint）平均得到的单个模型，这些检查点以 10 分钟的间隔写入。对于大模型，我们对最后 20 个检查点取平均。我们使用束大小为 4、长度惩罚 $\alpha = 0.6$ 的束搜索（beam search）[38]。这些超参数是在开发集上实验后选定的。我们把推理时的最大输出长度设为输入长度 + 50，但尽可能提前终止 [38]。

::: en
Table 2 summarizes our results and compares our translation quality and training costs to other model architectures from the literature. We estimate the number of floating point operations used to train a model by multiplying the training time, the number of GPUs used, and an estimate of the sustained single-precision floating-point capacity of each GPU 5.
:::

表 2 总结了我们的结果，并把我们的翻译质量和训练成本与文献中的其他模型架构进行了比较。我们把训练一个模型所用的浮点运算次数估计为训练时间、所用 GPU 数量与每块 GPU 单精度浮点持续运算能力估计值三者的乘积 5。

### 6.2 模型变体(Model Variations)

::: en
To evaluate the importance of different components of the Transformer, we varied our base model in different ways, measuring the change in performance on English-to-German translation on the development set, newstest2013. We used beam search as described in the previous section, but no checkpoint averaging. We present these results in Table 3.
:::

为了评估 Transformer 各个组件的重要性，我们从多个方面改动基础模型，测量英译德翻译性能在开发集 newstest2013 上的变化。我们按上一节所述使用束搜索，但不做检查点平均。我们把这些结果呈现在表 3 中。

::: en
In Table 3 rows (A), we vary the number of attention heads and the attention key and value dimensions, keeping the amount of computation constant, as described in Section 3.2.2. While single-head attention is 0.9 BLEU worse than the best setting, quality also drops off with too many heads.
:::

在表 3 的行 (A) 中，我们改变注意力头的数量以及注意力的键和值维度，同时保持计算量不变（如 3.2.2 节所述）。单头注意力比最佳设置差 0.9 BLEU，但头数太多质量同样会下降。

::: en
In Table 3 rows (B), we observe that reducing the attention key size $d_k$ hurts model quality. This suggests that determining compatibility is not easy and that a more sophisticated compatibility function than dot product may be beneficial. We further observe in rows (C) and (D) that, as expected, bigger models are better, and dropout is very helpful in avoiding over-fitting. In row (E) we replace our sinusoidal positional encoding with learned positional embeddings [9], and observe nearly identical results to the base model.
:::

在表 3 的行 (B) 中，我们观察到减小注意力键的大小 $d_k$ 会损害模型质量。这表明确定兼容性并非易事，一个比点积更精巧的兼容性函数可能是有益的。我们在行 (C) 和 (D) 中进一步观察到，正如预期，模型越大越好，且 dropout 对避免过拟合非常有帮助。在行 (E) 中，我们用可学习的位置嵌入 [9] 替换正弦位置编码，观察到与基础模型几乎相同的结果。

### 6.3 英语成分句法分析(English Constituency Parsing)

::: en
To evaluate if the Transformer can generalize to other tasks we performed experiments on English constituency parsing. This task presents specific challenges: the output is subject to strong structural constraints and is significantly longer than the input. Furthermore, RNN sequence-to-sequence models have not been able to attain state-of-the-art results in small-data regimes [37].
:::

为了评估 Transformer 能否泛化到其他任务，我们在英语成分句法分析（constituency parsing）上做了实验。这一任务带来特定的挑战：输出受强结构约束，且明显长于输入。此外，RNN 序列到序列模型尚未能在小数据情形下取得最先进的结果 [37]。

::: en
We trained a 4-layer transformer with $d_{\text{model}} = 1024$ on the Wall Street Journal (WSJ) portion of the Penn Treebank [25], about 40K training sentences. We also trained it in a semi-supervised setting, using the larger high-confidence and BerkleyParser corpora from with approximately 17M sentences [37]. We used a vocabulary of 16K tokens for the WSJ only setting and a vocabulary of 32K tokens for the semi-supervised setting.
:::

我们在 Penn Treebank [25] 的华尔街日报（WSJ）部分（约 4 万个训练句子）上训练了一个 $d_{\text{model}} = 1024$ 的 4 层 transformer。我们还以半监督设置训练它，使用规模更大的高置信度语料库与 BerkleyParser 语料库，约 1700 万个句子 [37]。仅用 WSJ 的设置使用 16K 词元的词表，半监督设置使用 32K 词元的词表。

::: en
We performed only a small number of experiments to select the dropout, both attention and residual (section 5.4), learning rates and beam size on the Section 22 development set, all other parameters remained unchanged from the English-to-German base translation model. During inference, we increased the maximum output length to input length + 300. We used a beam size of 21 and $\alpha = 0.3$ for both WSJ only and the semi-supervised setting.
:::

我们只做了少量实验，在第 22 节开发集上选择 dropout（注意力和残差两者，见 5.4 节）、学习率和束大小，其余所有参数与英译德基础翻译模型保持不变。推理期间，我们把最大输出长度增加到输入长度 + 300。对仅 WSJ 和半监督两种设置，我们都使用束大小 21 和 $\alpha = 0.3$。

::: en
Our results in Table 4 show that despite the lack of task-specific tuning our model performs surprisingly well, yielding better results than all previously reported models with the exception of the Recurrent Neural Network Grammar [8].
:::

表 4 中的结果表明，尽管缺少任务特定的调参，我们的模型仍表现出人意料地好，除循环神经网络文法（Recurrent Neural Network Grammar）[8] 之外，结果优于所有此前报道的模型。

::: en
In contrast to RNN sequence-to-sequence models [37], the Transformer outperforms the Berkeley- Parser [29] even when training only on the WSJ training set of 40K sentences.
:::

与 RNN 序列到序列模型 [37] 不同，即使只在 4 万个句子的 WSJ 训练集上训练，Transformer 也优于 Berkeley-Parser [29]。

### 7 结论(Conclusion)

::: en
In this work, we presented the Transformer, the first sequence transduction model based entirely on attention, replacing the recurrent layers most commonly used in encoder-decoder architectures with multi-headed self-attention.
:::

在这项工作中，我们提出了 Transformer——首个完全基于注意力的序列转换模型，用多头自注意力取代了编码器-解码器架构中最常使用的循环层。

::: en
For translation tasks, the Transformer can be trained significantly faster than architectures based on recurrent or convolutional layers. On both WMT 2014 English-to-German and WMT 2014 English-to-French translation tasks, we achieve a new state of the art. In the former task our best model outperforms even all previously reported ensembles.
:::

对于翻译任务，Transformer 可以比基于循环层或卷积层的架构训练得快得多。在 WMT 2014 英译德和 WMT 2014 英译法两个任务上，我们都取得了新的最先进结果。在前一个任务上，我们最好的模型甚至超过了所有此前报道的集成模型。

::: en
We are excited about the future of attention-based models and plan to apply them to other tasks. We plan to extend the Transformer to problems involving input and output modalities other than text and to investigate local, restricted attention mechanisms to efficiently handle large inputs and outputs such as images, audio and video. Making generation less sequential is another research goals of ours.
:::

我们对基于注意力的模型的未来感到兴奋，并计划把它们应用于其他任务。我们计划把 Transformer 扩展到涉及文本之外输入输出模态的问题，并研究局部、受限的注意力机制，以高效处理如图像、音频和视频这样的大型输入和输出。让生成不那么序列化是我们的另一个研究目标。

::: en
The code we used to train and evaluate our models is available at https://github.com/tensorflow/tensor2tensor.
:::

我们用于训练和评估模型的代码可在 https://github.com/tensorflow/tensor2tensor 获取。

::: en
Acknowledgements We are grateful to Nal Kalchbrenner and Stephan Gouws for their fruitful comments, corrections and inspiration.
:::

致谢 我们感谢 Nal Kalchbrenner 和 Stephan Gouws 富有成果的意见、更正与启发。

## 要点速览

- 一句话动机：RNN 的顺序计算无法在样本内并行，Transformer 把循环与卷积全部移除，仅靠注意力建模全局依赖，训练完全并行。
- 缩放点积注意力 $= \mathrm{softmax}\left(\frac{QK^T}{\sqrt{d_k}}\right)V$：除以 $\sqrt{d_k}$ 是为了抵消大 $d_k$ 下点积过大、softmax 梯度极小的问题。
- 多头注意力：**8** 个头、每头 **$d_k = d_v = 64$**（$d_{\text{model}}/h$），在不同表示子空间联合关注，总成本与全维度单头相当；单头比最佳设置差 **0.9 BLEU**，头太多也会掉点。
- 位置编码用不同频率的正弦/余弦函数，波长从 **$2\pi$** 到 **$10000 \cdot 2\pi$** 几何级数；比可学习位置嵌入更可外推到更长序列（表 3 行 E：两者结果几乎相同）。
- 主结果：WMT 2014 英德 **28.4 BLEU**（超此前最佳逾 **2.0 BLEU**，含集成），英法 **41.0 BLEU**、训练成本不足此前最优的 **1/4**。
- 训练成本：8 块 P100 上 base 仅 **12 小时**（**10 万**步）即超英德所有已发表模型与集成，big **3.5 天**（**30 万**步）；表 2 中 big 的英德/英法为 28.4/41.8。
- 复杂度优势：自注意力层每层 **$O(n^2 \cdot d)$**，但顺序操作 **$O(1)$**、任意两位置最大路径 **$O(1)$**，长程依赖更易学习。
- 训练配方：Adam（$\beta_1 = 0.9$、$\beta_2 = 0.98$），warmup **4000** 步内线性升温、之后按步数平方根倒数衰减；残差 dropout + 标签平滑 **$\epsilon_{\text{ls}} = 0.1$**（损困惑度、升 BLEU）。
- 迁移能力：不加任务特定调参，4 层 Transformer 在 WSJ 成分句法分析上达 **91.3**（仅 WSJ）/**92.7**（半监督）F1，除 RNNG 外超过所有此前报告的模型。
- 为什么对开发者重要：GPT/Claude/Gemini 等一切 LLM 的架构骨架都出自此文；自注意力让“上下文”成为一等公民，这也是理解本讲后续上下文工程讨论的前提。
