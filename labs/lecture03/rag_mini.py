#!/usr/bin/env python3
"""第三讲(RAG)配套小实验:零依赖实现 BM25、分块、稠密检索、RRF 融合与检索评价指标。

对应官方讲义 lecture03.pdf 的几块内容:
  - 分块(chunking):固定长度 vs. 重叠 vs. 按结构切        —— 讲义「Chunking」一节
  - BM25:IDF、词频饱和、文档长度归一化                    —— 讲义「BM25」一节
  - 稠密检索 vs. 稀疏检索:两者失败方式不同                 —— 讲义「Different Types of Retrievers」
  - 倒序排名融合 RRF(k = 60):合并两份排名                  —— 讲义「Hybrid Search and RRF」
  - Hit@k / MRR@k / Recall@k:怎么给检索器打分              —— 讲义「Scoring a Retriever」

运行:  python3 rag_mini.py
没有任何第三方依赖;若装了 sentence-transformers,会额外跑一次真正的稠密检索做对比(可选)。
"""
import hashlib
import math
import re
import sys
from collections import Counter

# ───────────────────────── 语料:12 段关于本讲内容的短文 ─────────────────────────
PASSAGES = [
    ("p01", "BM25", "BM25 是最经典的词项匹配检索算法。它用逆文档频率 IDF 衡量词的稀有程度,用带饱和的词频 TF 衡量词在文档中出现的次数,并用文档长度归一化惩罚长文档。它至今仍被广泛使用,尤其擅长匹配错误码、产品编号这类精确词。"),
    ("p02", "DPR", "DPR(稠密段落检索)用两个 BERT 分别编码问题和段落,取 CLS 向量算点积。它用批内负例和 BM25 难负例做对比学习,只需约 1000 个问答对就能超过 BM25。"),
    ("p03", "ColBERT", "ColBERT 采用延迟交互:为每个词元保留一个向量,问题和段落分别编码,只在打分时用 MaxSim 交互。它比双编码器更准,但索引更大、延迟更高,端到端约 458 毫秒。"),
    ("p04", "分块", "分块(chunking)是检索的基本单位。固定长度分块常取 100 到 500 个词元,太小的块缺乏上下文,太大的块把多个主题平均到一个向量里。相邻块通常保留 10% 到 20% 的重叠,避免句子在边界处被切断。"),
    ("p05", "上下文检索", "上下文检索(contextual retrieval)先用 LLM 为每个块生成一段简短的上下文说明,把它拼在块前面再做嵌入。再结合 BM25 做混合检索,能进一步降低检索失败率。"),
    ("p06", "HNSW", "HNSW 是一种分层可导航小世界图,用于近似最近邻搜索。它在多层图上从顶层开始贪心下降,大约 log N 跳就能找到近邻,速度快、召回高。"),
    ("p07", "RRF", "倒序排名融合 RRF 把多个检索器的排名列表合并:对每个文档,把它在各列表中的名次取倒数后求和,常数 k 通常取 60。它不需要调节分数尺度,适合把 BM25 和稠密检索组合起来。"),
    ("p08", "Self-RAG", "自反思 RAG(Self-RAG)让模型自己决定何时检索、检索什么,并对检索到的内容进行批判,从而提高生成的事实性与可验证性。"),
    ("p09", "RAG", "检索增强生成(RAG)把检索器的 top-K 段落和生成器结合起来:RAG-Sequence 用一个段落生成整个答案,RAG-Token 在每个词元处重新选择段落。"),
    ("p10", "RAPTOR", "RAPTOR 自底向上构建层次树:先把块聚类,再用 LLM 为每个簇生成摘要,然后对摘要继续嵌入、聚类。细节问题匹配叶子节点,主题性问题匹配上层节点。"),
    ("p11", "GraphRAG", "GraphRAG 先用 LLM 从文档中抽取实体和关系建图,再检测图中的社区,针对查询对相关社区做摘要,适合回答全局性、总结性的问题。"),
    ("p12", "交叉编码器", "交叉编码器把问题和段落一起送入模型,做完整注意力,精度高但很慢,每一千个段落约需 10.7 秒,通常只用于对少量候选重排序。"),
]
# 问题与标准答案所在的段落(用来算指标)
QUERIES = [
    ("BM25 里词频和文档长度是怎么用的?", "p01"),
    ("稠密段落检索需要多少训练数据?", "p02"),
    ("把 BM25 和向量检索的结果合并起来的方法", "p07"),
    ("怎么回答需要对整份材料做总结的全局性问题?", "p11"),
    ("把文档切成小块的时候,每块的大小应该怎么选", "p04"),
    ("交叉编码器为什么慢", "p12"),
]
DIM = 1024         # 稠密向量维度(特征哈希用;维度太低会碰撞,结果接近随机)
RRF_K = 60         # 讲义里 RRF 的常数 k


# ───────────────────────── 分词 ─────────────────────────
def tokenize(text):
    """英文/数字按词;中文按滑动的二字组(演示够用;真实系统会用分词器或子词)"""
    out = []
    for run in re.findall(r"[a-z0-9]+|[\u4e00-\u9fff]+", text.lower()):
        if run[0].isascii():
            out.append(run)
        else:
            out += [run[i:i + 2] for i in range(len(run) - 1)] or [run]
    return out


# ───────────────────────── BM25 ─────────────────────────
class BM25:
    """score(D, Q) = Σ IDF(q) · f(q, D)·(k1+1) / (f(q, D) + k1·(1 − b + b·|D|/avgdl))"""

    def __init__(self, docs, k1=1.5, b=0.75):
        self.k1, self.b = k1, b
        self.docs = [tokenize(d) for d in docs]
        self.N = len(self.docs)
        self.avgdl = sum(len(d) for d in self.docs) / max(self.N, 1)
        self.tf = [Counter(d) for d in self.docs]
        self.df = Counter(t for d in self.docs for t in set(d))

    def idf(self, q):
        # 讲义里的写法:ln((N − n(q) + 0.5) / (n(q) + 0.5));语料很小时用 +1 平滑避免负数
        n = self.df.get(q, 0)
        return math.log(1 + (self.N - n + 0.5) / (n + 0.5))

    def score(self, q, i):
        f = self.tf[i].get(q, 0)
        if f == 0:
            return 0.0
        norm = 1 - self.b + self.b * len(self.docs[i]) / self.avgdl      # 文档长度 vs. 平均长度
        return self.idf(q) * f * (self.k1 + 1) / (f + self.k1 * norm)       # 词频随 f 饱和,不再线性增长

    def search(self, query, k=5):
        q = tokenize(query)
        scored = [(sum(self.score(t, i) for t in q), pid) for i, (pid, _, _) in enumerate(PASSAGES)]
        return sorted(scored, reverse=True)[:k]


# ───────────────────────── 特征哈希「稠密」检索器 ─────────────────────────
def hashed_vector(text, idf=None):
    """把每个词哈希到 DIM 维空间中的一个坐标(带正负号),加权求和。
    这只是一个 *可运行* 的向量检索替身:它和 BM25 一样只看字面,真正的稠密检索
    (DPR / E5 等)用一个学出来的编码器代替这里的哈希,因此能匹配「意思」而非「字面」。"""
    v = [0.0] * DIM
    for t in tokenize(text):
        h = hashlib.blake2b(t.encode("utf-8"), digest_size=8).digest()
        idx = int.from_bytes(h[:4], "big") % DIM
        sign = 1.0 if h[4] % 2 == 0 else -1.0
        v[idx] += sign * (idf(t) if idf else 1.0)
    return v


def cosine(a, b):
    num = sum(x * y for x, y in zip(a, b))
    den = math.sqrt(sum(x * x for x in a)) * math.sqrt(sum(y * y for y in b))
    return num / den if den else 0.0


class HashedDense:
    def __init__(self, docs, bm25):
        self.vecs = [hashed_vector(d, bm25.idf) for d in docs]

    def search(self, query, k=5):
        qv = hashed_vector(query)
        scored = [(cosine(qv, v), pid) for v, (pid, _, _) in zip(self.vecs, PASSAGES)]
        return sorted(scored, reverse=True)[:k]


# ───────────────────────── RRF:倒序排名融合 ─────────────────────────
def rrf(rankings, k=RRF_K, top=5):
    """RRF(d) = Σ_r 1 / (k + rank_r(d));rank 从 1 开始,只看名次不看分数"""
    score = Counter()
    for ranking in rankings:
        for rank, (_, pid) in enumerate(ranking, start=1):
            score[pid] += 1.0 / (k + rank)
    return sorted(((s, pid) for pid, s in score.items()), reverse=True)[:top]


# ───────────────────────── 评价指标 ─────────────────────────
def evaluate(name, search_fn, k=3):
    hits, rr, recall = 0, 0.0, 0.0
    for q, gold in QUERIES:
        top = [pid for _, pid in search_fn(q, k)]
        if gold in top:
            hits += 1                      # Hit@k:前 k 里有正确段落即得 1,不计名次
            rr += 1.0 / (top.index(gold) + 1)   # MRR@k:第一个正确段落的名次取倒数
        recall += (1.0 if gold in top else 0.0)  # 每题只有一个正确段落,Recall@k 在这里等于 Hit@k
    n = len(QUERIES)
    print(f"  {name:<22} Hit@{k}={hits / n:.2f}  MRR@{k}={rr / n:.2f}  Recall@{k}={recall / n:.2f}")


# ───────────────────────── 分块演示 ─────────────────────────
def chunking_demo():
    print("\n【1】分块:同一篇文档,三种切法")
    doc = "\n\n".join(f"## {title}\n{body}" for _, title, body in PASSAGES[3:6])   # 3 个带标题的小节拼成一篇
    # 演示分块用「字符」当词元,边界落在哪两个字符之间一目了然
    tokens = re.findall(r"[a-z0-9]+|[\u4e00-\u9fff]", doc.lower())
    size = 60
    fixed = [tokens[i:i + size] for i in range(0, len(tokens), size)]
    overlap = [tokens[i:i + size] for i in range(0, len(tokens), int(size * 0.8))]  # 20% 重叠
    by_heading = [tokenize(s) for s in doc.split("## ")[1:]]
    # 找一个正好跨在「无重叠」块边界上的相邻词对:前一个在块尾、后一个在下一块开头
    def split_pairs(chunks):
        ends = {tuple(c[-2:]) for c in chunks[:-1]}
        return [(a, b) for a, b in zip(tokens, tokens[1:]) if (a, b) in ends]
    bad = split_pairs(fixed)
    print(f"  文档共 {len(tokens)} 个词元")
    def show(pairs):
        return "、".join(f"{a}|{b}" for a, b in pairs) or "无"
    print(f"  固定 60 词元、无重叠:{len(fixed)} 块  —— 被切在边界上的相邻字符:{show(bad)}")
    print(f"  固定 60 词元、20% 重叠:{len(overlap)} 块  —— 同一位置仍被切断:{show([p for p in bad if p in split_pairs(overlap)])}")
    print(f"  按标题切(结构分块):{len(by_heading)} 块  —— 同一位置仍被切断:{show([p for p in bad if p in split_pairs(by_heading)])}")
    if bad:
        print("  结论:无重叠时上面这些词被切成两半,两个块里都搜不到完整的它;")
        print("        加重叠只是把切口挪了位置(仍可能切到别的词),按结构切在这里一个都没切到。")


# ───────────────────────── 主程序 ─────────────────────────
def main():
    docs = [body for _, _, body in PASSAGES]
    bm25 = BM25(docs)
    dense = HashedDense(docs, bm25)

    chunking_demo()

    print("\n【2】BM25:IDF 与词频饱和")
    print(f"  '检索' 的 IDF = {bm25.idf('检索'):.3f}(很多段都有 → 不太能区分)")
    print(f"  'rrf' 的 IDF = {bm25.idf('rrf'):.3f}(只在一段出现 → 很能区分)")
    d = bm25.docs[0]
    for tf in (1, 5, 20):
        print(f"  词频 {tf:>2}:TF 饱和项 f·(k1+1)/(f+k1) = {tf * 2.5 / (tf + 1.5):.3f}(不会再线性增长)")

    print("\n【3】稀疏检索 vs. 向量检索:同一问题,排名不一样")
    q = QUERIES[0][0]
    print(f"  问题:{q}")
    print(f"  BM25 top-3:      {bm25.search(q, 3)}")
    print(f"  哈希向量 top-3:  {dense.search(q, 3)}")

    print("\n【4】RRF 融合(k = 60)")
    fused = rrf([bm25.search(q, 5), dense.search(q, 5)])
    print(f"  融合后 top-3:    {fused}")

    print(f"\n【5】在 {len(QUERIES)} 个问题上打分(第 5 题故意换了说法:「把文档切成小块…大小怎么选」,原文写的是「分块…太小的块…太大的块」)")
    evaluate("BM25", bm25.search)
    evaluate("哈希向量(字面)", dense.search)
    evaluate("RRF 融合", lambda q, k: rrf([bm25.search(q, 5), dense.search(q, 5)], top=k))
    try:
        import sentence_transformers  # noqa: F401
    except ImportError:
        print("\n(可选)安装 sentence-transformers 可以再跑一次真正的稠密检索: pip install sentence-transformers")
    else:
        st = dense_model(docs)
        evaluate("sentence-transformers", st)
        evaluate("RRF(BM25 + ST)", lambda q, k: rrf([bm25.search(q, 5), st(q, 5)], top=k))
    print("\n注:上面「哈希向量(字面)」一列用特征哈希代替神经编码器,本质上仍是 TF-IDF 余弦,只看字面;")
    print("    所以换了说法的问题它和 BM25 一样会漏——真正的稠密检索器(DPR / E5 等)用学出来的编码器,才能匹配意思。")


def dense_model(docs):
    """可选:用真正的双编码器跑一遍。DPR 的思想——段落向量和问题向量分别算,再用余弦/点积检索。"""
    from sentence_transformers import SentenceTransformer
    model = SentenceTransformer("paraphrase-multilingual-MiniLM-L12-v2")
    pv = model.encode(docs, normalize_embeddings=True)
    def search(query, k=5):
        qv = model.encode([query], normalize_embeddings=True)[0]
        scored = [(float(qv @ v), pid) for v, (pid, _, _) in zip(pv, PASSAGES)]
        return sorted(scored, reverse=True)[:k]
    return search


if __name__ == "__main__":
    sys.exit(main())
