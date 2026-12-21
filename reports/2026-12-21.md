# GraphRAG 研究速递 - 2026-12-21

> 检索日期：2026-12-21。主题：Graph-Based Retrieval-Augmented Generation。
> 检索范围：arXiv cs.AI、cs.IR、cs.CL、cs.LG，按配置中的 GraphRAG 关键词去重和排序。

## 论文索引

| 优先级 | 论文 | 来源/类别 | 相关性 | 快速摘要 |
|---|---|---|---|---|
| P1 | [Structure Over Scale: Schema-Constrained Causal Graphs for RAG](https://arxiv.org/abs/2607.22592) | GraphRAG / schema-constrained causal graphs | 22 | 用受约束的层级因果图代替穷举实体抽取，降低建图成本并保留可审计性。 |
| P1 | [EvLink: Source-Grounded Evidence Linking for Graph RAG](https://arxiv.org/abs/2609.29695) | GraphRAG / evidence-grounded retrieval | 22 | 把图上的可达路径改成有来源依据的证据链接，减少语义相关却无法支撑推理的段落。 |
| P1 | [post-graph-rag: A PostgreSQL-Native Bi-Temporal Graph RAG Engine with Temporal Grounding at Synthesis](https://arxiv.org/abs/2608.24921) | GraphRAG / temporal knowledge and systems | 20 | 把向量、实体图和摘要放进 PostgreSQL，并用双时态记录处理知识更新与过期事实。 |
| P1 | [MuR2: Mutually Guided Retrieval and Reasoning in GraphRAG for Knowledge Graph Question Answering](https://arxiv.org/abs/2612.10481) | GraphRAG / KGQA retrieval and reasoning | 20 | 让图神经网络检索和语言模型问题分解互相提供信号，减少证据与推理目标错位。 |
| P1 | [Corpus-Guided Dual-Path Propagation for Graph Retrieval-Augmented Generation](https://arxiv.org/abs/2609.37661) | GraphRAG / graph propagation and multi-hop retrieval | 18 | 先沿句子识别相关实体前沿，再在实体邻域扩展结构相关节点，补回低相似度的桥接证据。 |
| P1 | [Read the Route: Attention-Steered Hypergraph Retrieval for Multi-hop RAG](https://arxiv.org/abs/2610.35412) | Graph indexing / hypergraph multi-hop retrieval | 18 | 用注意力信号引导超图路径检索，避免扩散检索把无关节点和段落一起带入上下文。 |
| P1 | [ArcRAG: Agentic Compositional Retrieval over Knowledge Graphs](https://arxiv.org/abs/2611.06481) | GraphRAG / agentic compositional retrieval | 18 | 让代理根据知识图谱结构组合多次检索动作，适合需要拆解和合并证据的复杂问题。 |
| P1 | [Conversation-as-Data RAG: Comparing Graph-Based Retrieval Architectures for Cross-Meeting Question Answering](https://arxiv.org/abs/2611.41208) | Graph memory / conversation retrieval | 18 | 把会议对话中的人物、决定和理由组织成图，用于跨会议问题回答和决策上下文恢复。 |
| P2 | [Advancing the Physical Internet with GraphRAG: A New Way to Review and Integrate Existing Research](https://arxiv.org/abs/2609.29083) | GraphRAG application / literature synthesis | 23 | 把 GraphRAG 用于 Physical Internet 领域的文献整合，属于领域应用案例。 |
| P0 | [From Local to Global: A Graph RAG Approach to Query-Focused Summarization](https://arxiv.org/abs/2404.16130) | GraphRAG / global summarization | 100 | 用图上的社区层级摘要回答跨文档的全局问题。 |
| P0 | [HippoRAG: Neurobiologically Inspired Long-Term Memory for Large Language Models](https://arxiv.org/abs/2405.14831) | Graph memory / multi-hop retrieval | 100 | 把图结构当作可更新的长期记忆，重点解决多跳关联的保存与检索。 |
| P0 | [LightRAG: Simple and Fast Retrieval-Augmented Generation](https://arxiv.org/abs/2410.05779) | Graph indexing / efficient RAG | 100 | 用更轻量的图索引降低 GraphRAG 的构建或查询成本。 |

## 主题说明

本期重点覆盖 graph rag, graphrag, graph retrieval augmented generation, knowledge graph, graph-based retrieval, graph based retrieval, graph neural, multi-hop retrieval, multi hop retrieval, entity graph, reasoning graph, long-term memory, long term memory, retrieval augmented, rag。每篇论文的详细卡片由摘要自动拆成问题、方法、贡献、证据和边界五个部分，精读结论请以原文为准。
