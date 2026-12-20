from __future__ import annotations

import argparse
import json
import re
import sys
import urllib.parse
import urllib.request
import urllib.error
import xml.etree.ElementTree as ET
from datetime import date
from pathlib import Path


ATOM = "http://www.w3.org/2005/Atom"


def load_config(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def arxiv_id(value: str) -> str:
    match = re.search(r"arxiv\.org/(?:abs|pdf)/([0-9]{4}\.\d{4,5})(?:v\d+)?", value)
    return match.group(1) if match else value.strip()


def clean_text(value: str) -> str:
    return re.sub(r"\s+", " ", value or "").strip()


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
    urls = [
        f"https://export.arxiv.org/api/query?{params}",
        # Fallback for Windows Python installations whose certificate store
        # is incomplete. The public arXiv API also accepts this endpoint.
        f"http://export.arxiv.org/api/query?{params}",
    ]
    payload = b""
    last_error: Exception | None = None
    for url in urls:
        request = urllib.request.Request(url, headers={"User-Agent": "graphrag-digest/1.0"})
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
        summary = clean_text(entry.findtext(f"{{{ATOM}}}summary", ""))
        published = entry.findtext(f"{{{ATOM}}}published", "")[:10]
        categories = [node.attrib.get("term", "") for node in entry.findall("{http://arxiv.org/schemas/atom}category")]
        if not ident or not title:
            continue
        papers.append(
            {
                "id": ident,
                "title": title,
                "summary": summary,
                "date": published,
                "categories": categories,
                "url": f"https://arxiv.org/abs/{ident}",
            }
        )
    return papers


def score_paper(paper: dict, config: dict) -> tuple[int, list[str]]:
    blob = f"{paper['title']} {paper['summary']}".lower()
    score = 0
    hits: list[str] = []
    for keyword, weight in config.get("include_keywords", {}).items():
        if keyword.lower() in blob:
            score += int(weight)
            hits.append(keyword)
    for keyword in config.get("exclude_keywords", []):
        if keyword.lower() in blob:
            score -= 8
    category_set = set(paper.get("categories", []))
    if category_set.intersection(config.get("arxiv_categories", [])):
        score += 1
    return score, hits


def seed_rows(config: dict) -> list[dict]:
    rows: list[dict] = []
    for seed in config.get("seed_papers", []):
        rows.append(
            {
                "id": seed["id"],
                "title": seed["title"],
                "summary": seed.get("reason", ""),
                "date": seed.get("date", ""),
                "categories": [],
                "url": seed["url"],
                "score": 100,
                "hits": ["seed paper"],
                "category": seed.get("category", "GraphRAG"),
                "priority": seed.get("priority", "P1"),
                "reason": seed.get("reason", ""),
            }
        )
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

    ranked = sorted(by_id.values(), key=lambda item: (item["score"], item["date"]), reverse=True)
    limit = int(config.get("max_papers_per_report", 12))
    selected = ranked[:limit]
    seeds = seed_rows(config)
    existing = {item["id"] for item in selected}
    for seed in seeds:
        if seed["id"] not in existing:
            selected.append(seed)
    selected.sort(key=lambda item: (item.get("score", 0), item.get("date", "")), reverse=True)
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
    title = config.get("site_title", "GraphRAG 研究速递")
    lines = [
        f"# {title} - {run_date}",
        "",
        f"> 检索日期：{run_date}。主题：{config.get('site_subtitle', 'Graph-Based Retrieval-Augmented Generation')}。",
        "> 检索范围：arXiv cs.AI、cs.IR、cs.CL、cs.LG，按配置中的 GraphRAG 关键词去重和排序。",
        "",
        "## 论文索引",
        "",
        "| 优先级 | 论文 | 来源/类别 | 相关性 | 一句话判断 |",
        "|---|---|---|---|---|",
    ]
    for paper in papers:
        score = int(paper.get("score", 0))
        priority = paper.get("priority") or priority_for(score)
        category = paper.get("category") or ", ".join(paper.get("categories", [])) or "GraphRAG / RAG"
        reason = paper.get("reason") or paper.get("summary", "")
        reason = clean_text(reason).replace("|", " ")[:260]
        lines.append(
            f"| {priority} | [{paper['title']}]({paper['url']}) | {category} | {score} | {reason} |"
        )
    lines.extend(
        [
            "",
            "## 主题说明",
            "",
            f"本期重点覆盖 {', '.join(config.get('include_keywords', {}).keys())}。可以直接编辑 `config/graphrag_topic.json` 的查询词、权重和排除词来调整相关性。",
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
    print(f"wrote {dated} with {len(papers)} papers")


if __name__ == "__main__":
    main()
