# GraphRAG 研究速递 - 2026-12-22

> 检索日期：2026-12-22。主题：Graph-Based Retrieval-Augmented Generation。
> 每日检索 [DBLP](https://dblp.org/search?q=GraphRAG) 和 arXiv。本期 6 篇附 DBLP 题录。报告日期为选编日期。

## 论文索引

| 优先级 | 论文 | 来源/类别 | 相关性 | 快速摘要 |
|---|---|---|---|---|
| P1 | [LEGO: Synergizing Expert GraphRAG and Expert Chain-of-Thought for Legal Reasoning](https://arxiv.org/abs/2609.27009) | [EMNLP (Findings) 2026](https://dblp.org/rec/conf/emnlp/ChenZWDZYZRLS26) · 法律推理 | 10 | 按词义找出的相似法条可能缺少适用条件或例外条款。LEGO 在专家标注的民法典图中按规范覆盖率贪心选取子图，再把条文、事实和结论组织成推理链。使用 Qwen3-8B 时，作者在 LawExamQA_Civil 上报告 40.53% 的精确匹配率，超过所测的 RAG 和思维链基线。 |
| P1 | [RAGU: A Multi-Step GraphRAG Engine with a Compact Domain-Adapted LLM](https://arxiv.org/abs/2607.11683) | [EMNLP (System Demonstrations) 2026](https://dblp.org/rec/conf/emnlp/KomarovBSSSDSN26) · 图构建与消歧 | 9 | 单次抽取容易产生重复实体，破坏跨文档检索。RAGU 做两阶段类型化抽取，用 DBSCAN 去重，再由语言模型汇总，最后以 Leiden 算法划分社区。作者报告 7B 抽取器在建图指标的调和均值上相对 Qwen2.5-32B 提升 12.5%，医学基准的证据召回率最高为 0.84。 |
| P1 | [MemGraphRAG: Memory-based Multi-Agent System for Graph Retrieval-Augmented Generation](https://arxiv.org/abs/2606.00610) | [KDD (2) 2026](https://dblp.org/rec/conf/kdd/WuXTCZS26) · 图构建与记忆 | 10 | 独立处理每个文本块会让同一语料中的图结构断裂，甚至出现相互冲突的关系。MemGraphRAG 让多个智能体在抽取阶段读写共享记忆，利用全局上下文解决冲突，再用记忆引导分层检索。作者在多个基准上报告优于所比较系统的结果，效率相近，摘要未列出具体耗时。 |
| P1 | [LegalGraphRAG: Multi-Agent Graph Retrieval-Augmented Generation for Reliable Legal Reasoning](https://arxiv.org/abs/2605.28120) | [ACL (1) 2026](https://dblp.org/rec/conf/acl/ChenZXWGHZS26) · 法律推理 | 22 | 案件事实、法条和司法解释处于不同抽象层次，混合检索容易把相似案例误当作适用规则。LegalGraphRAG 按层次组织法律来源，先找候选证据，再回到原文核验，最后汇总获准使用的证据。作者报告该方法在所测法律分析任务中超过既有 GraphRAG 基线，摘要未列出具体分数。 |
| P2 | [KGiRAG: An Iterative GraphRAG Approach for Responding Sensemaking Queries](https://arxiv.org/abs/2604.20859) | [ICAART (3) 2026](https://dblp.org/rec/conf/icaart/IacobMS26) · 迭代检索 | 10 | 复杂问题的证据难以一次放入上下文，模型可能在信息不足时给出无依据的回答。KGiRAG 把回答质量评估接入 GraphRAG 迭代流程，以每轮反馈指导后续修正。作者在 HotPotQA 的问题上报告，相比单轮基线，迭代方案改善了语义质量和相关性。 |
| P1 | [FAIR GraphRAG: A Retrieval-Augmented Generation Approach for Semantic Data Analysis](https://arxiv.org/abs/2607.11464) | [ICKG 2025](https://dblp.org/rec/conf/icbk/FluhKSG25) · GraphRAG application / FAIR biomedical data | 15 | FAIR GraphRAG 面向医学等专业数据资源缺乏结构化 FAIR 支持的问题，提出以 FAIR 数字对象作为图检索的基本单元。每个节点承载数据、元信息、持久标识符和语义链接，并结合语言模型辅助模式构建和内容抽取。胃肠病学 RNA 测序数据上的应用显示，系统可提升问答准确率、覆盖度和可解释性，尤其针对元数据与本体链接问题；这些结果仍需结合单一领域设置来判断。 |
| P2 | [Hierarchical Sim-GraphRAG for LLM-Assisted Conceptual Design of a Dual-Arm Space Robot Capturing Tumbling Targets](https://arxiv.org/abs/2612.22023) | 仿真数据检索 | 9 | 机器人仿真的汇总指标省略了接触顺序和关节饱和过程，难以解释一次抓取为何失败。Sim-GraphRAG 将双臂构型、性能指标和分阶段接触历史连接起来，利用组摘要、成对比较和接触姿态关系检索。作者报告，回查已有案例时该方法比稠密文本检索更准确且消耗更少 token，在新设计点上的捕获概率估计精度与高斯过程模型相近。 |
| P1 | [LiteRAG: Cost-Efficient Graph-Based Retrieval-Augmented Generation](https://arxiv.org/abs/2609.10239) | GraphRAG / cost-efficient multi-hop retrieval | 18 | LiteRAG 针对图检索在查询阶段成本高、上下文过大且内容分散的问题，改用查询条件驱动的算法探索来组织推理链证据。它还结合自适应阈值与社区感知的 hub 惩罚，控制检索范围和 token 数。论文在 DistComp 上报告 0.798 的总体质量，相对 GraphRAG Global 与 DRIFT 将延迟降低超过 100 倍、成本降低超过 99%；在 UltraDomain 上则以约 14 倍更少 token 达到相近质量。 |
| P1 | [LivingRAG: Augmenting Graph RAG with Experience](https://arxiv.org/abs/2608.25960) | GraphRAG / reusable reasoning memory | 19 | LivingRAG 指出现有系统通常把每个问题独立处理，推理结束后丢弃可复用的信息。它在图检索骨干上增加可写入的经验库，保存经过验证的检索信号与推理摘要，分别帮助后续问题定位证据和组织答案。多跳问答实验显示，复用相关经验时准确率提高且生成 token 减少；关键风险在于经验验证、过期和错误累积。 |
| P0 | [From Local to Global: A Graph RAG Approach to Query-Focused Summarization](https://arxiv.org/abs/2404.16130) | 全局摘要 | 17 | 问一批文档共同讨论了什么，少数相似段落很难覆盖分散的主题。作者先抽取实体关系图，预生成社区摘要，再让各社区分别回答问题，最后汇总成完整回答。在百万 token 量级的语料上，作者发现全局问题的答案覆盖度与多样性均有改善。 |
| P0 | [HippoRAG: Neurobiologically Inspired Long-Term Memory for Large Language Models](https://arxiv.org/abs/2405.14831) | 多跳证据检索 | 2 | 面对需要多段证据的问题，逐轮调用语言模型检索会增加时延与成本。HippoRAG 结合语言模型、知识图谱和个性化 PageRank，用查询实体引导图上的关联传播。作者报告单步检索在多跳问答中可达到或超过 IRCoT 的表现，速度提高到原来的 6 至 13 倍。 |
| P0 | [LightRAG: Simple and Fast Retrieval-Augmented Generation](https://arxiv.org/abs/2410.05779) | 图索引与效率 | 8 | 平铺的文本块很容易把实体细节与跨文档的关系拆散。LightRAG 把向量表示和图结构结合起来，分别检索低层实体与高层关系，并支持增量纳入新文档。作者报告该设计改善了检索准确性和效率，提供了开源实现。 |

## 主题说明

会议或期刊信息来自 DBLP，论文内容依据 arXiv 摘要整理。预印本与正式出版版本可能有差异。
