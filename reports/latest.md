# GraphRAG 研究速递 - 2026-12-21

> 检索日期：2026-12-21。主题：Graph-Based Retrieval-Augmented Generation。
> 每日检索 [DBLP](https://dblp.org/search?q=GraphRAG) 和 arXiv。本期 6 篇附 DBLP 题录。报告日期为选编日期。

## 论文索引

| 优先级 | 论文 | 来源/类别 | 相关性 | 快速摘要 |
|---|---|---|---|---|
| P0 | [WildGraphBench: Benchmarking GraphRAG with Wild-Source Corpora](https://arxiv.org/abs/2602.02053) | [ACL (Findings) 2026](https://dblp.org/rec/conf/acl/WangXZWDZM26) · 评测与基准 | 14 | 短而整洁的证据段落掩盖了长文档中找证据的难度。WildGraphBench 从维基百科 12 个主题中抽样，用外部参考文献作检索库，以带引文的陈述为依据构造 1,100 个问题。来源数量适中时，图检索有利于聚合多个事实，但高层概括容易漏掉章节摘要所需的细节。 |
| P0 | [Relink: Constructing Query-Driven Evidence Graph On-the-Fly for GraphRAG](https://arxiv.org/abs/2601.07192) | [AAAI 2026](https://dblp.org/rec/conf/aaai/HuangBHZW26) · 多跳证据检索 | 18 | 静态知识图中，漏掉一条关系就可能切断推理链，已有的相似事实也可能误导模型。Relink 从原始文本保留候选关系，在收到问题后按需补边，再把这些候选与图中已有的事实一起排序。在五个开放域问答基准上，作者报告精确匹配率和 F1 相比所选基线平均提升 5.4% 和 5.2%。 |
| P0 | [RAG vs. GraphRAG: A Systematic Evaluation and Key Insights](https://arxiv.org/abs/2502.11371) | [KDD (2) 2026](https://dblp.org/rec/conf/kdd/HanMWSGLQHLLAT26) · 评测与基准 | 10 | 同一批文档，换成图检索后回答更好，原因也可能是分块、检索预算或生成器变了。作者统一预处理、检索配置和生成设置，在问答与面向查询的摘要任务上比较两类系统。在作者的实验中，两类方法各有优势，选择或融合策略能进一步改善结果。 |
| P1 | [GraphRAG-Router: Learning Cost-Efficient Routing over GraphRAGs and LLMs with Reinforcement Learning](https://arxiv.org/abs/2604.16401) | [EMNLP 2026](https://dblp.org/rec/conf/emnlp/FanJWCT26) · 图索引与效率 | 14 | 用同一套图检索和大模型回答所有问题，简单查询也要承担高昂的推理成本。GraphRAG-Router 分层选择检索器与生成模型，先用监督数据预热，再通过两阶段强化学习逐步引入成本约束。作者在六个问答基准上报告，大模型的过度使用减少近 30%，整体表现优于所比较的基线。 |
| P1 | [Core-based Hierarchies for Efficient GraphRAG](https://arxiv.org/abs/2603.05207) | [KDD (2) 2026](https://dblp.org/rec/conf/kdd/HossainS26) · 图索引与效率 | 14 | 在稀疏知识图上，许多社区划分的模块度很接近，同一批文档可能得到不同的摘要层级。作者用线性时间的 k-core 分解确定节点的密度层级，再生成规模受限、保持连通的社区，并按 token 预算取样。在财报电话会、新闻和播客数据上，作者报告回答覆盖度和多样性提高，同时 token 用量下降。 |
| P1 | [Beyond Static Retrieval: Opportunities and Pitfalls of Iterative Retrieval in GraphRAG](https://arxiv.org/abs/2509.25530) | [EMNLP 2026](https://dblp.org/rec/conf/emnlp/GuoDZSHWL26) · 多跳证据检索 | 10 | 图检索即使找回了连接两个实体的文档，也可能因为排名太低而无法利用它。作者比较多种迭代策略，并提出 BDTR，用两条互补的思路生成推理链，再据此重排检索结果。复杂多跳题从迭代中获益更多，简单比较与单跳题提升有限，盲目扩展还可能引入噪声。 |
| P1 | [Policy-Gated Verifiable Inference for GraphRAG](https://arxiv.org/abs/2612.20492) | 证据与溯源 | 10 | 普通引用只能指出文本出处，很难还原回答时用过的子图和当时生效的审核规则。作者给回答附上带签名的记录，保存查询、片段摘要值、遍历子图、主张对应实体以及策略判断。实验涵盖六套监管语料和两个模型，每个模型做了 4,080 次分层消融；作者报告加入记录后评测表现变化很小。 |
| P1 | [CompassRAG: Navigating Multi-Turn GraphRAG with Dynamic Evidence Memory and Retrieval](https://arxiv.org/abs/2612.14996) | 多跳证据检索 | 10 | 多轮问答把早先证据埋在长对话中，后续检索很难判断还有哪些关系缺失。CompassRAG 把带来源的三元组写入动态证据图，并依据当前问题重新计算语料关系图的边权。作者在三个多跳问答基准上观察到，证据记忆可压缩历史信息，动态检索能改善后续证据获取。 |
| P1 | [GRACE: Controlled Evidence Interventions for Diagnosing and Improving Knowledge Integration in GraphRAG](https://arxiv.org/abs/2611.27350) | 评测与基准 | 9 | 总准确率很难区分缺少关键路径和受到无关节点干扰这两种错误。GRACE 对同一问题构造原始图和四种受控变体，得到 4,028 个问题及 20,140 个问题与图的配对。加入图证据支持度判断等机制后，作者报告整体准确率从 57.17% 升至 62.78%，断链场景从 55.41% 升至 67.85%。 |
| P0 | [From Local to Global: A Graph RAG Approach to Query-Focused Summarization](https://arxiv.org/abs/2404.16130) | 全局摘要 | 17 | 问一批文档共同讨论了什么，少数相似段落很难覆盖分散的主题。作者先抽取实体关系图，预生成社区摘要，再让各社区分别回答问题，最后汇总成完整回答。在百万 token 量级的语料上，作者发现全局问题的答案覆盖度与多样性均有改善。 |
| P0 | [HippoRAG: Neurobiologically Inspired Long-Term Memory for Large Language Models](https://arxiv.org/abs/2405.14831) | 多跳证据检索 | 2 | 面对需要多段证据的问题，逐轮调用语言模型检索会增加时延与成本。HippoRAG 结合语言模型、知识图谱和个性化 PageRank，用查询实体引导图上的关联传播。作者报告单步检索在多跳问答中可达到或超过 IRCoT 的表现，速度提高到原来的 6 至 13 倍。 |
| P0 | [LightRAG: Simple and Fast Retrieval-Augmented Generation](https://arxiv.org/abs/2410.05779) | 图索引与效率 | 8 | 平铺的文本块很容易把实体细节与跨文档的关系拆散。LightRAG 把向量表示和图结构结合起来，分别检索低层实体与高层关系，并支持增量纳入新文档。作者报告该设计改善了检索准确性和效率，提供了开源实现。 |

## 主题说明

会议或期刊信息来自 DBLP，论文内容依据 arXiv 摘要整理。预印本与正式出版版本可能有差异。
