# GraphRAG 研究速递 - 2026-12-23

> 检索日期：2026-12-23。主题：Graph-Based Retrieval-Augmented Generation。
> 每日检索 [DBLP](https://dblp.org/search?q=GraphRAG) 和 arXiv。本期 2 篇附 DBLP 题录。报告日期为选编日期。

## 论文索引

| 优先级 | 论文 | 来源/类别 | 相关性 | 快速摘要 |
|---|---|---|---|---|
| P0 | [HyperGNN-RAG: Learning Hypergraph Retrieval via Higher-Order Message Passing](https://arxiv.org/abs/2612.34002) | AAAI 2027 已录用 · 超图检索 | 19 | 超图 RAG 常把超图当成静态结构，无关节点也会随证据一起传播。HyperGNN-RAG 把实体和文档放进统一超图空间，以 HyperGNN 作为检索器，把查询、实体、超边语义和超图拓扑一起纳入多视角高阶消息传递，学习区分相关证据与检索噪声。作者在多个多跳问答基准上报告检索与问答均优于所比较的最优基线。 |
| P0 | [GraphWrite-RL: Writable Graph Control with Source-Admissible Reinforcement Learning](https://arxiv.org/abs/2612.23703) | AAAI 2027 已录用 · 图写入控制 | 9 | GraphWrite-RL 不再把图当作固定索引：每道题从空图开始，策略边读段落边选择加入哪些候选关系，新写入的边可以引导下一跳检索。为避免模型靠引用自己写的图拿分，Evidence Ledger 把答案证据限制在答题前读过的原始段落，奖励同时要求答案 token 重叠与引用段落通过支持性检查。在 2WikiMultiHopQA、HotpotQA 和 MuSiQue 上，7B 策略平均达到 45.33 EM、54.13 F1，优于所比较的 GraphRAG-R1、Search-R1 与 KGEIR；单跳 PopQA 上 F1 比 Search-R1 低 1.58 点。 |
| P1 | [ROPE: Relational Orchestration of Parallel Evidence for Multi-Hop RAG](https://arxiv.org/abs/2612.15038) | AAAI 2027 已录用 · 关系驱动检索 | 6 | KG-RAG 常用实体—关系图连接跨文档证据，但关系信号往往只出现在个别阶段，排序时又被压成节点或文档分数，导致证据虽相关却不遵循问题的关系结构。ROPE 把关系作为多跳检索的组织结构：在句级隐式图中保留并锚定语料关系，把问题编译成依赖感知的关系查询，并行检索候选句子，再用受控装配拼成紧凑证据组。作者在 HotpotQA、2WikiMultihopQA 和 MuSiQue 上报告，在相同编码器与回答模型下平均准确率高 4.7%。 |
| P1 | [BadCarrier: Exploiting GraphRAG Retrieval Interfaces for Prompt Injection](https://arxiv.org/abs/2612.14246) | AAAI 2027 已录用 · 图检索安全 | 10 | GraphRAG 会把图上获得检索相关性的对象再投影成文本送入 LLM，但这两个环节并不相同。BadCarrier 把 GraphRAG 检索形式化为查询—图映射、图传播、图到文本投影三个环节，发现结构性提示投递漏洞：文档中的查询对齐路由块可以先取得图入口并传播相关性，投影再把同一文档的提示块送到生成器。作为黑盒文档注入攻击，它在 Microsoft GraphRAG、HippoRAG 2 和 PropRAG 上，用 HotpotQA 与 2WikiMultiHopQA，让 GPT-4o-mini 在 52.1–92.9% 的回答中输出一个无害标记，比最强基线高 3.8–45.8 个百分点。 |
| P1 | [Beyond Chunk-Local Extraction: Cross-Chunk Graph Augmentation for GraphRAG](https://arxiv.org/abs/2605.28004) | [CoRR 2026](https://dblp.org/rec/journals/corr/abs-2605-28004) · ICLR 2027 在审 · 跨块图补全 | 14 | GraphRAG 的实体和关系通常在单个 chunk 内抽取，证据横跨多个 chunk 的跨块关系因此系统性缺席。把所有块组合都交给 LLM 穷举并不现实。CrossAug 是一个离线图增强步骤：用自监督的图损坏构造训练对，训练拓扑感知 GNN 给子图打分以发现缺失连接，只对高分区域调用 LLM 做有证据依据的补全。作者在三个基于 LLM 的 GraphRAG 框架、四个多跳与长文档 QA 基准上报告一致提升。 |
| P1 | [KNIT: Recovering the Passage That Top-k Truncation Cuts](https://arxiv.org/abs/2612.30020) | ICLR 2027 在审 · 证据链选集 | 2 | RAG 把每条 passage 单独与问题打分的 top-k 送给 LLM，但补全证据链的段落可能只通过问题未提及的桥接实体与其他段落相连，分数低而被截掉。KNIT 是免训练层：保留原相关性分数，利用一次性构建的语料图中共享实体的链接，以一个图阶段选出能共同覆盖问题的 2k 段，再让 LLM 一次调用从中保留 k 段。作者把在 MuSiQue 上确定的单一配置用到 5 个检索管线 × 5 个语料上，全部 25 个组合都提高了 top-5 完整证据链比例（23 个显著）；三个 Wikipedia 语料上平均提升 10.6–13.7 个点。 |
| P2 | [TACO-Graph: Automated Construction of Text-Atributed Graphs](https://arxiv.org/abs/2610.36650) | ICLR 2027 在审 · 图构建方法 | 9 | 图式文本表示已很常见，但怎么选实体作节点、关系作边、节点带什么文本，常靠专家经验或试错。TACO-Graph 面向多属性表格数据构造的 text-attributed graph：枚举合法的 TAG 表示，在小规模代表子集上快速打分，再用这些分数训练可解释决策树来预测构图质量。作者在五个引用网络、商品评论和书目关系数据集上报告，预测节点分类构图质量的 Spearman ρ 均值高于 0.9，预测 GraphRAG 检索构图质量高于 0.8；完整流水线已开源。 |
| P1 | [Lost in Conversation or Lost in Translation? Diagnosing Multi-Turn Degradation in RAG](https://arxiv.org/abs/2609.36700) | ICLR 2027 在审 · 多轮检索评测 | 10 | RAG 与 GraphRAG 几乎只在单轮、问题完整的情况下评估，但用户往往通过多轮追问逐步提出多跳问题。论文把多跳 QA 基准中的问题转成信息不完整的对话，用 10 个 LLM 助手 × 8 个检索系统、共 150 万次模拟对话作大规模评测。作者报告多轮交互带来最高 21% 的相对性能下降，并使不可靠性上升 47%；退化分为两类：对话改写扭曲检索查询（lost in translation），或检索成功但模型无法综合跨轮证据（lost in conversation）。 |
| P1 | [EHRAG: Bridging Semantic Gaps in Lightweight GraphRAG via Hybrid Hypergraph Construction and Retrieval](https://arxiv.org/abs/2604.17458) | [ACL (Findings) 2026](https://dblp.org/rec/conf/acl/SongTYLT26) · 超图检索 | 15 | 轻量 GraphRAG 常用 NER 只按结构共现建图，无法捕捉不相交实体之间的潜在语义联系。EHRAG 构建同时包含结构与语义关系的超图：结构超边来自句子级共现，语义超边来自对实体文本嵌入的聚类。检索时做结构—语义混合扩散，结合主题感知打分与个性化 PageRank 精炼，取 top-k 相关文档。作者在四个数据集上报告优于所比较的最优基线，索引保持线性复杂度且构图零 token 消耗。 |
| P0 | [From Local to Global: A Graph RAG Approach to Query-Focused Summarization](https://arxiv.org/abs/2404.16130) | 全局摘要 | 17 | 问一批文档共同讨论了什么，少数相似段落很难覆盖分散的主题。作者先抽取实体关系图，预生成社区摘要，再让各社区分别回答问题，最后汇总成完整回答。在百万 token 量级的语料上，作者发现全局问题的答案覆盖度与多样性均有改善。 |
| P0 | [HippoRAG: Neurobiologically Inspired Long-Term Memory for Large Language Models](https://arxiv.org/abs/2405.14831) | 多跳证据检索 | 2 | 面对需要多段证据的问题，逐轮调用语言模型检索会增加时延与成本。HippoRAG 结合语言模型、知识图谱和个性化 PageRank，用查询实体引导图上的关联传播。作者报告单步检索在多跳问答中可达到或超过 IRCoT 的表现，速度提高到原来的 6 至 13 倍。 |
| P0 | [LightRAG: Simple and Fast Retrieval-Augmented Generation](https://arxiv.org/abs/2410.05779) | 图索引与效率 | 8 | 平铺的文本块很容易把实体细节与跨文档的关系拆散。LightRAG 把向量表示和图结构结合起来，分别检索低层实体与高层关系，并支持增量纳入新文档。作者报告该设计改善了检索准确性和效率，提供了开源实现。 |

## 主题说明

会议或期刊信息来自 DBLP，论文内容依据 arXiv 摘要整理。预印本与正式出版版本可能有差异。
