# GraphRAG 研究速递 - 2026-12-21

> 检索日期：2026-12-21。主题：Graph-Based Retrieval-Augmented Generation。
> 检索范围：arXiv cs.AI、cs.IR、cs.CL、cs.LG，按配置中的 GraphRAG 关键词去重和排序。

## 论文索引

| 优先级 | 论文 | 来源/类别 | 相关性 | 一句话判断 |
|---|---|---|---|---|
| P0 | [LightRAG: Simple and Fast Retrieval-Augmented Generation](https://arxiv.org/abs/2410.05779) | Graph indexing / efficient RAG | 100 | 代表轻量图索引路线，兼顾低层实体检索与高层关系检索。 |
| P0 | [HippoRAG: Neurobiologically Inspired Long-Term Memory for Large Language Models](https://arxiv.org/abs/2405.14831) | Graph memory / multi-hop retrieval | 100 | 把知识图谱和检索结合成长期记忆，适合跟踪多跳关联与增量知识。 |
| P0 | [From Local to Global: A Graph RAG Approach to Query-Focused Summarization](https://arxiv.org/abs/2404.16130) | GraphRAG / global summarization | 100 | GraphRAG 的基础工作，使用社区层级摘要支持跨文档的全局问题。 |
| P1 | [Advancing the Physical Internet with GraphRAG: A New Way to Review and Integrate Existing Research](https://arxiv.org/abs/2609.29083) | GraphRAG / RAG | 23 | Physical Internet (PI) is an emerging concept that applies the digital internet as a design metaphor for the development of sustainable, interoperable, and collaborative freight transportation. It is considered a way to bring logistics into the next generation |
| P1 | [EvLink: Source-Grounded Evidence Linking for Graph RAG](https://arxiv.org/abs/2609.29695) | GraphRAG / RAG | 22 | Graph-based Retrieval-Augmented Generation (GraphRAG) supports multi-hop reasoning by organizing corpora into structured graphs. However, graph reachability often captures semantic association rather than evidence support, so a reachable passage may still fail |
| P1 | [Structure Over Scale: Schema-Constrained Causal Graphs for RAG](https://arxiv.org/abs/2607.22592) | GraphRAG / RAG | 22 | Graph-based retrieval-augmented generation (GraphRAG) grounds answers in structured knowledge, but current systems extract entities and relationships exhaustively, producing graphs whose size and construction cost scale with corpus length rather than with the  |
| P1 | [MuR2: Mutually Guided Retrieval and Reasoning in GraphRAG for Knowledge Graph Question Answering](https://arxiv.org/abs/2612.10481) | GraphRAG / RAG | 20 | Graph-based Retrieval-Augmented Generation (GraphRAG) supports Knowledge Graph Question Answering (KGQA) by retrieving relational evidence with a Graph Neural Network (GNN) for Large Language Model (LLM) reasoning. However, in most GraphRAG frameworks, retriev |
| P1 | [post-graph-rag: A PostgreSQL-Native Bi-Temporal Graph RAG Engine with Temporal Grounding at Synthesis](https://arxiv.org/abs/2608.24921) | GraphRAG / RAG | 20 | Graph RAG connects facts no single passage states, but deployments pay three costs: in infrastructure, keeping vector, graph and document stores in sync; in quality, when pipelines store unvalidated edges asserting nothing; and over time, when accumulative gra |
| P1 | [Conversation-as-Data RAG: Comparing Graph-Based Retrieval Architectures for Cross-Meeting Question Answering](https://arxiv.org/abs/2611.41208) | GraphRAG / RAG | 18 | Modern project-based organizations record what happened but rarely capture "why": the rationale behind decisions is often lost when the people involved leave. This "Contextual Blind Spot" motivates the need for retrieval systems that preserve decision-making r |
| P1 | [ArcRAG: Agentic Compositional Retrieval over Knowledge Graphs](https://arxiv.org/abs/2611.06481) | GraphRAG / RAG | 18 | Graph-based retrieval-augmented generation (GraphRAG) answers questions by retrieving over a knowledge graph built from a corpus. Yet retrieval strategies are designed around the structure their own construction pipeline produces, and whether they survive a ch |
| P1 | [Read the Route: Attention-Steered Hypergraph Retrieval for Multi-hop RAG](https://arxiv.org/abs/2610.35412) | GraphRAG / RAG | 18 | Graph-based retrieval-augmented generation (GraphRAG) answers multi-hop questions by organizing a corpus into a graph and retrieving along its structure. Existing retrieval methods face two limitations. Diffusion- and similarity-based methods expand retrieval  |
| P1 | [Corpus-Guided Dual-Path Propagation for Graph Retrieval-Augmented Generation](https://arxiv.org/abs/2609.37661) | GraphRAG / RAG | 18 | Graph-based retrieval-augmented generation supports multi-hop retrieval by organizing corpus information into graphs. However, existing relation-free graph retrieval methods rely primarily on query-sentence similarity to search for evidence. This can exclude u |

## 主题说明

本期重点覆盖 graph rag, graphrag, graph retrieval augmented generation, knowledge graph, graph-based retrieval, graph based retrieval, graph neural, multi-hop retrieval, multi hop retrieval, entity graph, reasoning graph, long-term memory, long term memory, retrieval augmented, rag。可以直接编辑 `config/graphrag_topic.json` 的查询词、权重和排除词来调整相关性。
