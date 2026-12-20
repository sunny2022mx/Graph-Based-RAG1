from __future__ import annotations

import argparse
import html
import json
import re
from datetime import date
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
DEFAULT_CONFIG = ROOT / "config" / "graphrag_topic.json"
DEFAULT_REPORTS = ROOT / "reports"


def esc(value: object) -> str:
    return html.escape(str(value or ""), quote=True)


def load_config(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def strip_markdown(value: str) -> str:
    value = re.sub(r"!\[[^\]]*\]\([^)]*\)", "", value)
    value = re.sub(r"\[([^\]]+)\]\([^)]*\)", r"\1", value)
    return value.replace("**", "").replace("`", "").strip()


def report_date(path: Path, text: str) -> str:
    match = re.search(r"20\d{2}-\d{2}-\d{2}", text[:500]) or re.search(r"20\d{2}-\d{2}-\d{2}", path.name)
    return match.group(0) if match else date.today().isoformat()


def split_row(line: str) -> list[str]:
    return [part.strip() for part in line.strip().strip("|").split("|")]


def parse_report(path: Path) -> tuple[str, list[dict]]:
    text = path.read_text(encoding="utf-8", errors="replace")
    current_date = report_date(path, text)
    papers: list[dict] = []
    seen: set[str] = set()
    for line in text.splitlines():
        if "|" not in line or "arxiv.org" not in line.lower():
            continue
        cells = split_row(line)
        links = re.findall(r"\[([^\]]+)\]\((https?://arxiv\.org/(?:abs|pdf)/([0-9]{4}\.\d{4,5})(?:v\d+)?)\)", line, re.I)
        if not links:
            continue
        title, url, ident = links[0]
        if ident in seen:
            continue
        seen.add(ident)
        priority = strip_markdown(cells[0]) if cells else "P2"
        category = strip_markdown(cells[2]) if len(cells) > 2 else "GraphRAG / RAG"
        reason = strip_markdown(cells[-1]) if len(cells) > 1 else ""
        if priority.lower() in {"优先级", "priority"}:
            continue
        if priority not in {"P0", "P1", "P2", "P3"}:
            priority = "P2"
        clean_title = strip_markdown(title)
        papers.append(
            {
                "id": ident,
                "title": clean_title,
                "short": clean_title.split(":")[0].strip()[:60],
                "category": category or "GraphRAG / RAG",
                "priority": priority,
                "date": current_date,
                "venue": category or "arXiv",
                "url": url,
                "reason": reason,
                "summary": reason,
            }
        )
    return current_date, papers


def seed_papers(config: dict) -> list[dict]:
    output: list[dict] = []
    for seed in config.get("seed_papers", []):
        item = dict(seed)
        item.setdefault("short", item.get("title", "GraphRAG")[:60])
        item.setdefault("venue", item.get("category", "GraphRAG"))
        item.setdefault("summary", item.get("reason", ""))
        output.append(item)
    return output


def load_papers(report_dir: Path, config: dict) -> tuple[str, list[dict]]:
    candidates = [p for p in report_dir.glob("20??-??-??.md") if p.is_file()]
    latest = report_dir / "latest.md"
    if latest.exists():
        candidates.insert(0, latest)
    merged: list[dict] = []
    seen: set[str] = set()
    current_date = date.today().isoformat()
    for path in candidates:
        try:
            parsed_date, papers = parse_report(path)
        except OSError:
            continue
        if path.name == "latest.md":
            current_date = parsed_date
        for paper in papers:
            if paper["id"] not in seen:
                seen.add(paper["id"])
                merged.append(paper)
    if not merged:
        merged = seed_papers(config)
        current_date = date.today().isoformat()
    return current_date, merged


def page_shell(config: dict, title: str, body: str, depth: int = 0) -> str:
    prefix = "../" * depth
    css = f"{prefix}assets/graphrag.css"
    home = f"{prefix}index.html"
    return f"""<!doctype html>
<html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{esc(title)} · {esc(config['site_title'])}</title><link rel="stylesheet" href="{css}"></head>
<body><header class="masthead"><a href="{home}" class="brand">{esc(config['site_title'])}</a>
<span class="subtitle">{esc(config['site_subtitle'])}</span><nav><a href="{home}">首页</a><a href="{prefix}pages/catalog.html">论文目录</a><a href="{prefix}pages/timeline.html">时间线</a></nav></header>
<main>{body}</main><footer>{esc(config.get('site_description', ''))} · 配置文件 config/graphrag_topic.json</footer></body></html>"""


def paper_card(paper: dict, depth: int = 0) -> str:
    prefix = "../" * depth
    return f"""<article class="paper-card"><div class="paper-top"><span class="priority {esc(paper.get('priority', 'P2'))}">{esc(paper.get('priority', 'P2'))}</span><span>{esc(paper.get('category', 'GraphRAG / RAG'))}</span><time>{esc(paper.get('date', ''))}</time></div>
<h2><a href="{prefix}papers/{esc(paper['id'])}.html">{esc(paper['title'])}</a></h2><p>{esc(paper.get('summary') or paper.get('reason') or '详见原文。')}</p>
<p class="links"><a href="{prefix}papers/{esc(paper['id'])}.html">阅读摘要</a><a href="{esc(paper['url'])}">arXiv 原文</a></p></article>"""


def write_css(root: Path) -> None:
    css = """
:root{--ink:#17212b;--muted:#61707d;--line:#d9e0e5;--paper:#f7f9fb;--card:#fff;--accent:#145da0;--accent2:#0d3b66}
*{box-sizing:border-box}body{margin:0;background:var(--paper);color:var(--ink);font:16px/1.7 system-ui,-apple-system,"Segoe UI","Microsoft YaHei",sans-serif}
a{color:var(--accent);text-decoration:none}a:hover{text-decoration:underline}.masthead{max-width:1100px;margin:auto;padding:28px 22px 20px;border-bottom:1px solid var(--line);display:flex;align-items:baseline;gap:18px;flex-wrap:wrap}.brand{font-size:28px;font-weight:750;color:var(--ink)}.subtitle{color:var(--muted);font-size:14px}.masthead nav{margin-left:auto;display:flex;gap:16px;font-size:14px}main{max-width:1100px;margin:0 auto;padding:30px 22px 60px}footer{max-width:1100px;margin:auto;padding:20px 22px 40px;color:var(--muted);font-size:13px}.hero{padding:28px 0 12px}.hero h1{font-size:clamp(30px,5vw,54px);line-height:1.1;margin:0 0 12px}.hero p{max-width:760px;color:var(--muted);font-size:18px}.paper-list{display:grid;gap:14px}.paper-card{background:var(--card);border:1px solid var(--line);border-radius:12px;padding:20px 22px;box-shadow:0 2px 8px #1231}.paper-card h2{font-size:21px;line-height:1.35;margin:8px 0}.paper-card p{margin:5px 0;color:#40505c}.paper-top{display:flex;gap:12px;align-items:center;color:var(--muted);font-size:13px}.paper-top time{margin-left:auto}.priority{border-radius:4px;padding:1px 7px;background:#e9eef3;font-weight:700;color:var(--accent2)}.priority.P0{background:#ffe1d7;color:#a33a18}.priority.P1{background:#e4edff;color:#1d4e89}.links{display:flex;gap:16px;font-size:14px}.section-title{margin-top:34px;border-bottom:2px solid var(--ink);padding-bottom:6px}.stats{display:flex;gap:20px;flex-wrap:wrap;margin:22px 0;color:var(--muted)}.stat strong{display:block;color:var(--ink);font-size:26px}.table-wrap{overflow:auto;background:var(--card);border:1px solid var(--line);border-radius:10px}table{border-collapse:collapse;width:100%;min-width:760px}th,td{text-align:left;padding:11px 13px;border-bottom:1px solid var(--line);vertical-align:top}th{background:#edf2f6}.detail{max-width:820px}.detail h1{font-size:clamp(28px,4vw,46px);line-height:1.2}.detail .meta{color:var(--muted)}.detail .reason{font-size:19px;background:#edf5fc;border-left:4px solid var(--accent);padding:16px 18px}.timeline-day{border-left:3px solid var(--line);padding:0 0 24px 20px;margin:26px 0}.timeline-day h2{margin:0 0 10px}.timeline-day ul{margin:0;padding-left:20px}
"""
    (root / "assets" / "graphrag.css").write_text(css.strip() + "\n", encoding="utf-8")


def write_site(config: dict, current_date: str, papers: list[dict]) -> None:
    for folder in (ROOT / "assets", ROOT / "data", ROOT / "issues", ROOT / "pages", ROOT / "papers"):
        folder.mkdir(parents=True, exist_ok=True)
    write_css(ROOT)
    (ROOT / "data" / "papers.json").write_text(json.dumps(papers, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    by_priority = {level: sum(1 for p in papers if p.get("priority") == level) for level in ("P0", "P1", "P2", "P3")}
    cards = "\n".join(paper_card(p) for p in papers[:12])
    body = f"""<section class="hero"><p class="meta">{esc(current_date)} · {esc(config['site_subtitle'])}</p><h1>GraphRAG 论文追踪</h1><p>{esc(config.get('site_description', ''))} 论文由配置中的关键词从 arXiv 候选中筛选，每次运行都会生成新的报告和站点。</p></section>
<section class="stats"><div class="stat"><strong>{len(papers)}</strong>篇收录</div><div class="stat"><strong>{by_priority['P0'] + by_priority['P1']}</strong>篇重点</div><div class="stat"><strong>{esc(config.get('update_every_days', 3))}</strong>天更新一次</div></section>
<h2 class="section-title">本期论文</h2><div class="paper-list">{cards}</div>"""
    (ROOT / "index.html").write_text(page_shell(config, "首页", body), encoding="utf-8")

    issue_cards = "\n".join(paper_card(p) for p in papers[:12])
    issue_body = f'''<p class="meta">{esc(current_date)} · {esc(config['site_subtitle'])}</p><h1>GraphRAG 研究速递</h1><p>本期共收录 {len(papers)} 篇论文，按配置关键词排序。</p><div class="paper-list">{issue_cards}</div>'''
    (ROOT / "issues" / f"{current_date}.html").write_text(page_shell(config, f"{current_date} 速递", issue_body), encoding="utf-8")

    rows = "\n".join(
        f"<tr><td>{esc(p.get('priority'))}</td><td><a href=\"../papers/{esc(p['id'])}.html\">{esc(p['title'])}</a></td><td>{esc(p.get('category'))}</td><td>{esc(p.get('date'))}</td><td>{esc(p.get('summary') or p.get('reason'))}</td></tr>"
        for p in papers
    )
    catalog_body = f'''<h1>论文目录</h1><p class="meta">共 {len(papers)} 篇 · 可用浏览器搜索查找关键词</p><div class="table-wrap"><table><thead><tr><th>优先级</th><th>论文</th><th>类别</th><th>日期</th><th>判断</th></tr></thead><tbody>{rows}</tbody></table></div>'''
    (ROOT / "pages" / "catalog.html").write_text(page_shell(config, "论文目录", catalog_body, 1), encoding="utf-8")

    groups: dict[str, list[dict]] = {}
    for paper in papers:
        groups.setdefault(paper.get("date", current_date), []).append(paper)
    timeline = "\n".join(
        f'''<section class="timeline-day"><h2>{esc(day)}</h2><ul>''' + "".join(f'''<li><a href="../papers/{esc(p['id'])}.html">{esc(p['title'])}</a> · {esc(p.get('category'))}</li>''' for p in day_papers) + "</ul></section>"
        for day, day_papers in sorted(groups.items(), reverse=True)
    )
    (ROOT / "pages" / "timeline.html").write_text(page_shell(config, "时间线", f"<h1>时间线</h1>{timeline}", 1), encoding="utf-8")

    for paper in papers:
        reason = paper.get("summary") or paper.get("reason") or "暂无摘要判断。"
        detail = f"""<article class="detail"><p class="meta">{esc(paper.get('date'))} · {esc(paper.get('category'))} · {esc(paper.get('priority'))}</p><h1>{esc(paper['title'])}</h1><p class="meta">arXiv: {esc(paper['id'])}</p><p class="reason">{esc(reason)}</p><h2>为什么纳入</h2><p>这篇论文命中了 GraphRAG 主题配置中的检索、图结构、知识图谱或多跳推理关键词。请以原文为准核对实验设置和结论。</p><p class="links"><a href="{esc(paper['url'])}">打开 arXiv 原文</a></p></article>"""
        (ROOT / "papers" / f"{paper['id']}.html").write_text(page_shell(config, paper["title"], detail, 1), encoding="utf-8")


def main() -> None:
    parser = argparse.ArgumentParser(description="Build the GraphRAG static digest site.")
    parser.add_argument("--config", type=Path, default=DEFAULT_CONFIG)
    parser.add_argument("--reports", type=Path, default=DEFAULT_REPORTS)
    args = parser.parse_args()
    config = load_config(args.config)
    current_date, papers = load_papers(args.reports, config)
    write_site(config, current_date, papers)
    print(f"built {ROOT} with {len(papers)} GraphRAG papers for {current_date}")


if __name__ == "__main__":
    main()
