from __future__ import annotations

import argparse
import json
import re
import sys
import time
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

from dblp_source import USER_AGENT, fetch_index, search_url, title_key


ATOM = "http://www.w3.org/2005/Atom"


def load_config(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def clean_text(value: str) -> str:
    return re.sub(r"\s+", " ", value or "").strip()


def arxiv_id(value: str) -> str:
    match = re.search(r"arxiv\.org/(?:abs|pdf)/([0-9]{4}\.\d{4,5})(?:v\d+)?", value)
    return match.group(1) if match else value.strip()


def query_arxiv(params: dict) -> list[dict]:
    url = "https://export.arxiv.org/api/query?" + urllib.parse.urlencode(params)
    request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(request, timeout=45) as response:
        return parse_arxiv(response.read())


def parse_arxiv(payload: bytes) -> list[dict]:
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
            for node in entry.findall(f"{{{ATOM}}}category")
        ]
        if re.fullmatch(r"\d{4}\.\d{4,5}", ident) and title and abstract:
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
        if re.search(r"\b" + re.escape(keyword.lower()) + r"\b", blob):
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
    pieces = re.split(r"(?<=[.!?])\s+|(?<=[。！？])", text)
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
    # New records without editorial notes use the authors' actual sentences.
    # Do not infer a result or an experiment from a sentence's position.
    sentences = split_sentences(paper.get("abstract", ""))
    summary = (" ".join(sentences[:2]) + " […] " + " ".join(sentences[-2:])
               if len(sentences) > 4 else " ".join(sentences))
    return {
        "category": category, "priority": priority, "keywords": hits[:8],
        "quick_summary": sentences[0] if sentences else paper["title"],
        "summary": summary, "excerpt": True,
    }


def annotate(paper: dict, config: dict) -> dict:
    score, hits = score_paper(paper, config)
    category = paper.get("category") or infer_category(paper["title"], paper.get("abstract", ""))
    fields = editorial_fields(paper, category, paper.get("priority") or priority_for(score), hits)
    custom = config.get("editorial_overrides", {}).get(paper["id"], {})
    annotated = {**paper, "score": score, "hits": hits, **fields, **custom}
    if custom.get("summary"):
        annotated.pop("excerpt", None)
    annotated["reason"] = annotated["summary"]
    return annotated


def seed_rows(config: dict) -> list[dict]:
    return [annotate(dict(seed, is_seed=True, published=seed["date"], authors=[],
                          categories=[], abstract=seed["reason"]), config)
            for seed in config.get("seed_papers", [])]


def read_json(path: Path, default):
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else default


def focus_ids(config: dict, day: str) -> list[str]:
    """Curated arXiv ids that should be guaranteed a slot on a specific day."""
    return list(config.get("daily_focus", {}).get(day, []))


def history(folder: Path, day: str) -> tuple[set[str], set[str]]:
    ids, titles = set(), set()
    for path in folder.glob("20??-??-??.json"):
        if path.stem < day:
            for item in read_json(path, []):
                ids.add(item["id"])
                titles.add(title_key(item["title"]))
    for path in folder.glob("20??-??-??.md"):
        if path.stem < day and not path.with_suffix(".json").exists():
            ids.update(re.findall(r"arxiv\.org/abs/(\d{4}\.\d{4,5})", path.read_text(encoding="utf-8")))
    return ids, titles


def dblp_candidates(index: dict, config: dict, seen: set[str], day: str) -> list[dict]:
    notes = config.get("editorial_overrides", {})
    entries = [x for x in index["papers"] if x.get("arxiv_id") and x["year"] <= day[:4]]
    # Sort the first batch by editorial choice. Later additions take precedence.
    entries.sort(key=lambda x: (
        x["arxiv_id"] in seen, max(x["first_seen"], x.get("updated_on", "")) != day,
        x["venue"] == "CoRR", x["arxiv_id"] not in notes,
        -int(x["year"]), notes.get(x["arxiv_id"], {}).get("priority", "P2"),
        -int(x["arxiv_id"].replace(".", "")), x["url"],
    ))
    return entries


def choose(papers: list[dict], seeds: list[dict], limit: int, quota: int,
           seen: set[str], past_titles: set[str], focus: list[str] = ()) -> list[dict]:
    result = []
    titles = {title_key(x["title"]) for x in seeds}
    ids = {x["id"] for x in seeds}
    slots = max(0, limit - len(seeds))
    by_id = {paper["id"]: paper for paper in papers}
    for ident in focus:
        if len(result) >= slots:
            break
        paper = by_id.get(ident)
        if not paper or ident in ids or title_key(paper["title"]) in titles:
            continue
        result.append(paper)
        titles.add(title_key(paper["title"]))
        ids.add(ident)
    def select(items, n):
        for paper in items:
            if n <= 0 or len(result) >= slots:
                break
            ident, key = paper["id"], title_key(paper["title"])
            if ident in ids or key in titles:
                continue
            result.append(paper)
            titles.add(key)
            ids.add(ident)
            n -= 1

    fresh = [x for x in papers if x["id"] not in seen and title_key(x["title"]) not in past_titles]
    for batch in (fresh, papers):
        select((x for x in batch if "dblp" in x), max(0, quota - sum("dblp" in x for x in result)))
        select((x for x in batch if "dblp" not in x), slots)
        select(batch, slots)
    return result + seeds[:limit]


def collect(config: dict, folder: Path, day: str) -> tuple[list[dict], dict]:
    term = config["dblp_query"].strip().rstrip("。")
    if not term:
        raise ValueError("Missing DBLP search term")
    old = read_json(folder / "dblp.json", {})
    try:
        index = fetch_index(term, day, old)
    except (OSError, ValueError, KeyError) as exc:
        if old.get("query") != term or not old.get("papers"):
            raise
        print(f"DBLP unavailable, retaining index from {old['checked']}: {exc}", file=sys.stderr)
        index = old

    seen, past_titles = history(folder, day)
    limit = int(config["max_papers_per_report"])
    quota = min(limit, int(config["dblp_picks"]))
    focus = focus_ids(config, day)
    candidates = dblp_candidates(index, config, seen, day)
    by_id = {row["arxiv_id"]: row for row in candidates}
    by_title = {title_key(row["title"]): row for row in index["papers"] if row["year"] <= day[:4]}
    selected_ids = list(by_id)[:max(quota * 2, 12)]
    requests = []
    fetch_ids = list(dict.fromkeys([*selected_ids, *focus]))
    if fetch_ids:
        requests.append({"id_list": ",".join(fetch_ids), "max_results": len(fetch_ids)})
    for query in config["queries"]:
        requests.append({"search_query": f"({query})", "start": 0,
                         "max_results": int(config["max_results_per_query"]),
                         "sortBy": "submittedDate", "sortOrder": "descending"})

    pool = {}
    for i, params in enumerate(requests):
        if i:
            time.sleep(3.1)
        try:
            results = query_arxiv(params)
        except (OSError, ET.ParseError, ValueError) as exc:
            print(f"arXiv query {i + 1} unavailable: {exc}", file=sys.stderr)
            continue
        for paper in results:
            ident = paper["id"]
            if not paper["published"] or paper["published"] > day:
                continue
            record = by_id.get(ident) or by_title.get(title_key(paper["title"]))
            if record:
                paper["dblp"] = record
            paper = annotate(paper, config)
            if ident in focus or paper["score"] >= int(config["relevance_threshold"]):
                pool[ident] = paper

    seeds = seed_rows(config)
    if not set(pool).difference(x["id"] for x in seeds):
        return [], index
    rank = {ident: i for i, ident in enumerate(by_id)}
    ranked = sorted(pool.values(), key=lambda x: (
        rank.get(x["id"], len(rank)), x.get("excerpt", False),
        -date.fromisoformat(x["published"]).toordinal(), -x["score"], x["id"]
    ))
    papers = choose(ranked, seeds, limit, quota, seen, past_titles, focus)
    if not any("dblp" in x for x in papers):
        print("Warning: no DBLP abstracts available. Full bibliographic index retained.", file=sys.stderr)
    return papers, index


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
        f"> 每日检索 [DBLP]({search_url(config['dblp_query'])}) 和 arXiv。本期 {sum('dblp' in p for p in papers)} 篇附 DBLP 题录。报告日期为选编日期。",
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
        if paper.get("venue_note"):
            category = f"{paper['venue_note']} · {category}"
        quick = clean_text(paper["summary"]).replace("|", " ")
        if record := paper.get("dblp"):
            category = f"[{record['venue']} {record['year']}]({record['url']}) · {category}"
        title = paper["title"].replace("|", " ")
        lines.append(f"| {priority} | [{title}]({paper['url']}) | {category} | {score} | {quick} |")
    lines.extend(
        [
            "",
            "## 主题说明",
            "",
            "会议或期刊信息来自 DBLP，论文内容依据 arXiv 摘要整理。预印本与正式出版版本可能有差异。",
            "",
        ]
    )
    return "\n".join(lines)


def main() -> None:
    parser = argparse.ArgumentParser(description="Fetch GraphRAG papers from DBLP and arXiv.")
    parser.add_argument("--config", type=Path, default=Path(__file__).parents[1] / "config" / "graphrag_topic.json")
    parser.add_argument("--output-dir", type=Path, default=Path(__file__).parents[1] / "reports")
    parser.add_argument("--date", default=datetime.now(timezone(timedelta(hours=8))).date().isoformat())
    parser.add_argument("--offline", action="store_true", help="Check the saved reports without querying or writing.")
    args = parser.parse_args()
    config = load_config(args.config)
    args.date = date.fromisoformat(args.date).isoformat()
    if args.offline:
        print(f"Saved digest: {len(read_json(args.output_dir / 'latest.json', []))} papers")
        return
    papers, index = collect(config, args.output_dir, args.date)
    if not papers:
        if not (args.output_dir / "latest.json").exists() or index["checked"] != args.date:
            raise SystemExit("No usable abstracts or fresh DBLP index. Preserving the last digest.")
        print("::warning::No usable arXiv abstracts. Only the DBLP library will be refreshed.")
    args.output_dir.mkdir(parents=True, exist_ok=True)
    if index:
        (args.output_dir / "dblp.json").write_text(json.dumps(index, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        print(f"DBLP {index['checked']}: {index['records']} records, {len(index['papers'])} unique papers")
    if not papers:
        return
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
