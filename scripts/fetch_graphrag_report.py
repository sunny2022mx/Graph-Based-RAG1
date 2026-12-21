from __future__ import annotations

import argparse
import json
import re
import sys
import urllib.error
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from datetime import date
from pathlib import Path


ATOM = "http://www.w3.org/2005/Atom"


def load_config(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def clean_text(value: str) -> str:
    return re.sub(r"\s+", " ", value or "").strip()


def arxiv_id(value: str) -> str:
    match = re.search(r"arxiv\.org/(?:abs|pdf)/([0-9]{4}\.\d{4,5})(?:v\d+)?", value)
    return match.group(1) if match else value.strip()


def query_arxiv(query: str, max_results: int) -> list[dict]:
    params = urllib.parse.urlencode(
        {
            "search_query": f"({query})",
            "start": 0,
            "max_results": max_results,
            "sortBy": "submittedDate",
            "sortOrder": "descending",
        }
    )
    payload = b""
    last_error: Exception | None = None
    for scheme in ("https", "http"):
        url = f"{scheme}://export.arxiv.org/api/query?{params}"
        request = urllib.request.Request(url, headers={"User-Agent": "graphrag-digest/2.0"})
        try:
            with urllib.request.urlopen(request, timeout=45) as response:
                payload = response.read()
            break
        except (urllib.error.URLError, TimeoutError) as exc:
            last_error = exc
    if not payload:
        raise last_error or RuntimeError("arXiv API returned no data")

    root = ET.fromstring(payload)
    papers: list[dict] = []
    for entry in root.findall(f"{{{ATOM}}}entry"):
        ident = arxiv_id(entry.findtext(f"{{{ATOM}}}id", ""))
        title = clean_text(entry.findtext(f"{{{ATOM}}}title", ""))
        abstract = clean_text(entry.findtext(f"{{{ATOM}}}summary", ""))
        published = entry.findtext(f"{{{ATOM}}}published", "")[:10]
        updated = entry.findtext(f"{{{ATOM}}}updated", "")[:10]
        authors = [
            clean_text(node.findtext(f"{{{ATOM}}}name", ""))
            for node in entry.findall(f"{{{ATOM}}}author")
        ]
        categories = [
            node.attrib.get("term", "")
            for node in entry.findall("{http://arxiv.org/schemas/atom}category")
        ]
        if ident and title:
            papers.append(
                {
                    "id": ident,
                    "title": title,
                    "abstract": abstract,
                    "summary": abstract,
                    "date": published,
                    "published": published,
                    "updated": updated,
                    "authors": authors,
                    "categories": categories,
                    "url": f"https://arxiv.org/abs/{ident}",
                }
            )
    return papers


def score_paper(paper: dict, config: dict) -> tuple[int, list[str]]:
    blob = f"{paper['title']} {paper.get('abstract', paper.get('summary', ''))}".lower()
    score = 0
    hits: list[str] = []
    for keyword, weight in config.get("include_keywords", {}).items():
        if keyword.lower() in blob:
            score += int(weight)
            hits.append(keyword)
    for keyword in config.get("exclude_keywords", []):
        if keyword.lower() in blob:
            score -= 8
    if set(paper.get("categories", [])).intersection(config.get("arxiv_categories", [])):
        score += 1
    return score, hits


def split_sentences(text: str) -> list[str]:
    text = clean_text(text)
    if not text:
        return []
    pieces = re.split(r"(?<=[.!?。！？])\s+", text)
    return [piece.strip() for piece in pieces if piece.strip()]


def infer_category(title: str, abstract: str) -> str:
    blob = f"{title} {abstract}".lower()
    if "long-term memory" in blob or "long term memory" in blob or "hipporag" in blob:
        return "Graph memory / multi-hop retrieval"
    if "global" in blob and ("summarization" in blob or "graphrag" in blob):
        return "GraphRAG / global summarization"
    if "efficient" in blob or "lightweight" in blob or "index" in blob:
        return "Graph indexing / efficient RAG"
    if "knowledge graph" in blob or "graph rag" in blob or "graphrag" in blob:
        return "GraphRAG / RAG"
    return "Graph retrieval / RAG"


def editorial_fields(paper: dict, category: str, priority: str, hits: list[str]) -> dict:
    title = paper.get("title", "这篇论文")
    abstract = clean_text(paper.get("abstract", paper.get("summary", "")))
    sentences = split_sentences(abstract)
    first = sentences[0] if sentences else "摘要没有提供可直接拆分的研究问题描述。"
    second = sentences[1] if len(sentences) > 1 else "摘要没有展开方法细节，需结合原文方法图和算法段落核对。"
    third = sentences[2] if len(sentences) > 2 else "摘要没有给出足够的实验细节，建议直接查看原文表格。"
    fourth = sentences[3] if len(sentences) > 3 else ""
    blob = f"{title} {abstract}".lower()

    if "global" in blob and "summar" in blob:
        quick = "用图上的社区层级摘要回答跨文档的全局问题。"
    elif "memory" in blob or "hipporag" in blob:
        quick = "把图结构当作可更新的长期记忆，重点解决多跳关联的保存与检索。"
    elif "hypergraph" in blob or "multi-hop" in blob or "multi hop" in blob:
        quick = "围绕多跳问题设计图上的路径检索，让证据链比单段相似度更完整。"
    elif "evidence" in blob or "ground" in blob:
        quick = "把图上的可达性和可验证证据分开，关注答案是否真的有来源支撑。"
    elif "index" in blob or "efficient" in blob or "light" in blob:
        quick = "用更轻量的图索引降低 GraphRAG 的构建或查询成本。"
    else:
        quick = "从图结构、知识组织或检索路径切入改进 RAG。"

    method_hint = "摘要中的方法描述需要结合原文核对。"
    if any(word in blob for word in ("community", "cluster", "hierarch")):
        method_hint = "重点看社区发现、层级摘要和查询路由如何串起来。"
    elif any(word in blob for word in ("pagerank", "diffusion", "propagation", "gnn")):
        method_hint = "重点看图传播或图神经网络如何把问题扩展到相关节点。"
    elif any(word in blob for word in ("agent", "planner", "decompose")):
        method_hint = "重点看问题分解、检索动作和最终证据合并是否形成闭环。"
    elif any(word in blob for word in ("temporal", "time", "bi-temporal")):
        method_hint = "重点看时间约束如何进入图检索和最终答案合成。"

    evidence = fourth or "摘要未列出具体指标，需在原文中核对数据集、基线、消融和成本。"
    limitation = "建议核对图构建误差、检索预算、数据集覆盖范围，以及收益是否来自额外的模型或更长上下文。"
    summary = (
        f"{quick} 论文要解决的问题是：{first} "
        f"方法上，摘要描述：{second} "
        f"实验或分析结果包括：{third} "
        f"从 GraphRAG 视角，{method_hint} 阅读时优先检查证据链、图构建成本和对比基线。"
    )
    return {
        "category": category,
        "priority": priority,
        "quick_summary": quick,
        "summary": summary,
        "problem": f"论文要解决的问题是：{first}",
        "method": f"方法摘要：{second} {method_hint}",
        "contribution": f"摘要给出的贡献或结果：{third}",
        "evidence": f"证据摘要：{evidence}",
        "limitations": limitation,
        "reading_order": "先看问题定义和方法总图，再看检索/图构建消融，最后核对端到端生成指标。",
        "keywords": hits[:8],
    }


def seed_rows(config: dict) -> list[dict]:
    rows: list[dict] = []
    for seed in config.get("seed_papers", []):
        paper = dict(seed)
        paper.setdefault("abstract", seed.get("reason", ""))
        paper.setdefault("summary", seed.get("reason", ""))
        paper.setdefault("authors", [])
        paper.setdefault("categories", [])
        paper.setdefault("score", 100)
        paper.setdefault("hits", ["seed paper"])
        paper["is_seed"] = True
        fields = editorial_fields(paper, seed.get("category", "GraphRAG / RAG"), seed.get("priority", "P1"), ["seed paper"])
        paper.update(fields)
        paper["reason"] = paper["summary"]
        rows.append(paper)
    return rows


def collect(config: dict) -> list[dict]:
    by_id: dict[str, dict] = {}
    errors: list[str] = []
    for query in config.get("queries", []):
        try:
            results = query_arxiv(query, int(config.get("max_results_per_query", 25)))
        except Exception as exc:
            errors.append(f"{query}: {exc}")
            continue
        for paper in results:
            score, hits = score_paper(paper, config)
            if score < int(config.get("relevance_threshold", 2)):
                continue
            current = by_id.get(paper["id"])
            if current is None or score > current["score"]:
                paper.update(score=score, hits=hits)
                by_id[paper["id"]] = paper

    ranked = sorted(by_id.values(), key=lambda item: (item["score"], item.get("date", "")), reverse=True)
    limit = int(config.get("max_papers_per_report", 12))
    seeds = seed_rows(config)
    seed_by_id = {item["id"]: item for item in seeds}
    # Keep a stable foundations shelf while giving the current issue's new
    # work the lead positions. A seed that also appears in arXiv results uses
    # its curated local entry so it is not duplicated.
    fresh = [paper for paper in ranked if paper["id"] not in seed_by_id]
    selected = fresh[: max(0, limit - len(seeds))] + seeds
    for paper in selected:
        if "summary" not in paper or not paper.get("summary"):
            paper["summary"] = paper.get("abstract", "")
        category = paper.get("category") or infer_category(paper.get("title", ""), paper.get("abstract", ""))
        priority = paper.get("priority") or priority_for(int(paper.get("score", 0)))
        paper.update(editorial_fields(paper, category, priority, paper.get("hits", [])))
        paper.update(config.get("editorial_overrides", {}).get(paper["id"], {}))
        paper["reason"] = paper["summary"]
    priority_order = {"P0": 0, "P1": 1, "P2": 2, "P3": 3}
    selected.sort(
        key=lambda item: (
            bool(item.get("is_seed")),
            priority_order.get(item.get("priority", "P2"), 2),
            -int(item.get("score", 0)),
            item.get("date", ""),
        )
    )
    if errors:
        print("arXiv query warnings:", file=sys.stderr)
        for error in errors:
            print(f"- {error}", file=sys.stderr)
    return selected[: max(limit, len(seeds))]


def priority_for(score: int) -> str:
    if score >= 25:
        return "P0"
    if score >= 12:
        return "P1"
    if score >= 6:
        return "P2"
    return "P3"


def report_markdown(papers: list[dict], config: dict, run_date: str) -> str:
    lines = [
        f"# {config.get('site_title', 'GraphRAG 研究速递')} - {run_date}",
        "",
        f"> 检索日期：{run_date}。主题：{config.get('site_subtitle', 'Graph-Based Retrieval-Augmented Generation')}。",
        "> 检索范围：arXiv cs.AI、cs.IR、cs.CL、cs.LG，按配置中的 GraphRAG 关键词去重和排序。",
        "",
        "## 论文索引",
        "",
        "| 优先级 | 论文 | 来源/类别 | 相关性 | 快速摘要 |",
        "|---|---|---|---|---|",
    ]
    for paper in papers:
        score = int(paper.get("score", 0))
        priority = paper.get("priority") or priority_for(score)
        category = paper.get("category") or infer_category(paper.get("title", ""), paper.get("abstract", ""))
        quick = clean_text(paper.get("quick_summary", paper.get("summary", ""))).replace("|", " ")[:240]
        lines.append(f"| {priority} | [{paper['title']}]({paper['url']}) | {category} | {score} | {quick} |")
    lines.extend(
        [
            "",
            "## 主题说明",
            "",
            f"本期重点覆盖 {', '.join(config.get('include_keywords', {}).keys())}。每篇论文的详细卡片由摘要自动拆成问题、方法、贡献、证据和边界五个部分，精读结论请以原文为准。",
            "",
        ]
    )
    return "\n".join(lines)


def main() -> None:
    parser = argparse.ArgumentParser(description="Fetch GraphRAG papers from arXiv and write a Markdown report.")
    parser.add_argument("--config", type=Path, default=Path(__file__).parents[1] / "config" / "graphrag_topic.json")
    parser.add_argument("--output-dir", type=Path, default=Path(__file__).parents[1] / "reports")
    parser.add_argument("--date", default=date.today().isoformat())
    parser.add_argument("--offline", action="store_true", help="Use configured seed papers without querying arXiv.")
    args = parser.parse_args()
    config = load_config(args.config)
    papers = seed_rows(config) if args.offline else collect(config)
    if not papers:
        raise SystemExit("No papers matched. Edit include_keywords or lower relevance_threshold in the config.")
    args.output_dir.mkdir(parents=True, exist_ok=True)
    report = report_markdown(papers, config, args.date)
    dated = args.output_dir / f"{args.date}.md"
    latest = args.output_dir / "latest.md"
    dated.write_text(report, encoding="utf-8")
    latest.write_text(report, encoding="utf-8")
    payload = json.dumps(papers, ensure_ascii=False, indent=2) + "\n"
    (args.output_dir / f"{args.date}.json").write_text(payload, encoding="utf-8")
    (args.output_dir / "latest.json").write_text(payload, encoding="utf-8")
    print(f"wrote {dated} with {len(papers)} papers")


if __name__ == "__main__":
    main()
