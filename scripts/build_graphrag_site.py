from __future__ import annotations

import argparse
import html
import json
import re
from collections import Counter, defaultdict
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
    pattern = re.compile(r"\[([^\]]+)\]\((https?://arxiv\.org/(?:abs|pdf)/([0-9]{4}\.\d{4,5})(?:v\d+)?)\)", re.I)
    for line in text.splitlines():
        if "|" not in line or "arxiv.org" not in line.lower():
            continue
        links = pattern.findall(line)
        if not links:
            continue
        title, url, ident = links[0]
        if ident in seen:
            continue
        cells = split_row(line)
        priority = strip_markdown(cells[0]) if cells else "P2"
        if priority.lower() in {"优先级", "priority"}:
            continue
        if priority not in {"P0", "P1", "P2", "P3"}:
            priority = "P2"
        category = strip_markdown(cells[2]) if len(cells) > 2 else "GraphRAG / RAG"
        reason = strip_markdown(cells[-1]) if len(cells) > 1 else ""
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
        seen.add(ident)
    return current_date, papers


def seed_papers(config: dict) -> list[dict]:
    papers: list[dict] = []
    for seed in config.get("seed_papers", []):
        paper = dict(seed)
        paper.setdefault("short", paper.get("title", "GraphRAG")[:60])
        paper.setdefault("venue", paper.get("category", "GraphRAG"))
        paper.setdefault("summary", paper.get("reason", ""))
        papers.append(paper)
    return papers


def load_papers(report_dir: Path, config: dict) -> tuple[str, list[dict]]:
    paths = sorted((p for p in report_dir.glob("20??-??-??.md") if p.is_file()), reverse=True)
    latest = report_dir / "latest.md"
    if latest.exists():
        paths.insert(0, latest)
    current_date = date.today().isoformat()
    papers: list[dict] = []
    seen: set[str] = set()
    for path in paths:
        parsed_date, parsed = parse_report(path)
        if path.name == "latest.md":
            current_date = parsed_date
        for paper in parsed:
            if paper["id"] not in seen:
                seen.add(paper["id"])
                papers.append(paper)
    return (current_date, papers) if papers else (current_date, seed_papers(config))


def page_shell(config: dict, title: str, body: str, depth: int = 0) -> str:
    prefix = "../" * depth
    return f'''<!doctype html>
<html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{esc(title)} · {esc(config["site_title"])}</title>
<meta name="description" content="{esc(config.get("site_description", ""))}">
<link rel="stylesheet" href="{prefix}assets/graphrag.css"></head>
<body><header class="masthead"><div class="masthead-inner">
<a class="brand" href="{prefix}index.html">{esc(config["site_title"])}</a>
<span class="brand-subtitle">{esc(config["site_subtitle"])}</span>
<nav><a href="{prefix}index.html">头版</a><a href="{prefix}issues/{esc(CURRENT_DATE)}.html">本期</a><a href="{prefix}pages/catalog.html">论文目录</a><a href="{prefix}pages/timeline.html">时间线</a></nav>
</div></header><main>{body}</main><footer><div>{esc(config.get("site_description", ""))}</div><div>主题和检索词可在 <code>config/graphrag_topic.json</code> 中调整。</div></footer></body></html>'''


def priority_label(priority: str) -> str:
    return {"P0": "核心", "P1": "重点", "P2": "相关", "P3": "延伸"}.get(priority, priority)


def paper_card(paper: dict, depth: int = 0, compact: bool = False) -> str:
    prefix = "../" * depth
    summary = paper.get("summary") or paper.get("reason") or "请打开原文查看摘要。"
    extra = " compact" if compact else ""
    return f'''<article class="paper-card{extra}" data-pid="{esc(paper["id"])}" data-category="{esc(paper.get("category", ""))}" data-priority="{esc(paper.get("priority", "P2"))}" data-title="{esc(paper["title"].lower())}" data-keywords="{esc((paper["title"] + " " + summary).lower())}">
<div class="paper-card-meta"><span class="priority priority-{esc(paper.get("priority", "P2"))}">{esc(paper.get("priority", "P2"))} · {priority_label(paper.get("priority", "P2"))}</span><span>{esc(paper.get("category", "GraphRAG / RAG"))}</span><time>{esc(paper.get("date", ""))}</time></div>
<h3><a href="{prefix}papers/{esc(paper["id"])}.html">{esc(paper["title"])}</a></h3>
<p>{esc(summary)}</p><div class="paper-actions"><a href="{prefix}papers/{esc(paper["id"])}.html">读研究卡</a><a href="{esc(paper["url"])}">arXiv 原文</a></div></article>'''


def write_css() -> None:
    css = r'''
:root{--ink:#1d2730;--ink-soft:#44515a;--muted:#77848c;--paper:#f8f7f3;--paper-deep:#efeee9;--card:#fff;--rule:#d8d9d4;--hair:#e8e8e3;--accent:#a44831;--accent-line:#d89a83;--blue:#295d76;--gold:#a97925;--sans:Arial,"Microsoft YaHei",sans-serif;--serif:Georgia,"Songti SC","Noto Serif CJK SC",serif}
*{box-sizing:border-box}html{background:var(--paper)}body{margin:0;background:var(--paper);color:var(--ink);font-family:var(--serif);font-size:17px;line-height:1.72}a{color:inherit;text-decoration:none}a:hover{text-decoration:underline;text-decoration-color:var(--accent-line);text-underline-offset:3px}.masthead{border-bottom:1px solid var(--ink);background:rgba(248,247,243,.96)}.masthead-inner{max-width:1180px;margin:auto;padding:24px 26px 17px;display:flex;align-items:baseline;gap:18px;flex-wrap:wrap}.brand{font-size:29px;font-weight:700;letter-spacing:-.03em}.brand-subtitle{font-family:var(--sans);font-size:12px;letter-spacing:.06em;color:var(--muted)}nav{margin-left:auto;display:flex;gap:18px;font-family:var(--sans);font-size:13px;color:var(--ink-soft)}nav a:first-child{color:var(--accent);font-weight:700}main{max-width:1180px;margin:auto;padding:0 26px 70px}footer{max-width:1180px;margin:auto;border-top:1px solid var(--rule);padding:20px 26px 40px;color:var(--muted);font-family:var(--sans);font-size:12px;display:flex;justify-content:space-between;gap:20px;flex-wrap:wrap}.kicker,.meta,.paper-card-meta,.paper-actions,.stat-label,.filter-label,.side-label{font-family:var(--sans);font-size:12px;letter-spacing:.03em;color:var(--muted)}.hero{display:grid;grid-template-columns:minmax(0,1.4fr) minmax(270px,.6fr);gap:42px;padding:42px 0 34px;border-bottom:1px solid var(--rule)}.hero h1{font-size:clamp(38px,6vw,68px);line-height:1.05;letter-spacing:-.045em;margin:9px 0 14px}.hero .dek{max-width:760px;font-size:20px;color:var(--ink-soft);margin:0}.hero-side{border-left:1px solid var(--rule);padding-left:25px}.hero-side h2{font-size:18px;margin:0 0 12px}.hero-side p{font-size:15px;color:var(--ink-soft);margin:8px 0}.hero-side ol{padding-left:22px;margin:9px 0;font-size:15px}.hero-side li{padding:3px 0}.lead-story{margin-top:28px;padding:22px 24px;background:var(--card);border-top:4px solid var(--accent);box-shadow:0 2px 11px rgba(30,40,45,.06)}.lead-story h2{font-size:27px;line-height:1.25;margin:8px 0}.lead-story p{color:var(--ink-soft);margin:7px 0}.lead-story .paper-card-meta{display:flex;gap:13px;align-items:center}.stats{display:grid;grid-template-columns:repeat(3,1fr);gap:1px;background:var(--rule);border:1px solid var(--rule);margin:28px 0 38px}.stat{background:var(--paper);padding:17px 20px}.stat strong{display:block;font-size:29px;line-height:1.1}.stat-label{margin-top:5px}.section-heading{display:flex;justify-content:space-between;align-items:baseline;border-bottom:2px solid var(--ink);padding-bottom:7px;margin:34px 0 4px}.section-heading h2{margin:0;font-size:24px}.section-heading a{font-family:var(--sans);font-size:12px;color:var(--accent)}.paper-list{display:flex;flex-direction:column}.paper-card{position:relative;padding:20px 0;border-top:1px solid var(--hair)}.paper-card-meta{display:flex;gap:13px;align-items:center}.paper-card-meta time{margin-left:auto}.priority{display:inline-block;border-radius:2px;padding:1px 7px;font-weight:700;color:var(--ink);background:#e6e6e1}.priority-P0{color:#8d321f;background:#f3d8cf}.priority-P1{color:#24526b;background:#dcebf0}.priority-P2{color:#6c551f;background:#eee5ca}.priority-P3{color:#687078;background:#e5e7e7}.paper-card h3{font-size:22px;line-height:1.3;margin:7px 0}.paper-card p{max-width:850px;margin:5px 0;color:var(--ink-soft)}.paper-card.compact{padding:14px 0}.paper-card.compact h3{font-size:18px}.paper-card.compact p{font-size:15px}.paper-actions{display:flex;gap:15px;margin-top:9px}.paper-actions a{color:var(--accent)}.topic-grid{display:grid;grid-template-columns:repeat(3,1fr);gap:16px;margin-top:14px}.topic-box{background:var(--paper-deep);padding:17px}.topic-box h3{font-size:17px;margin:0 0 7px}.topic-box p{font-size:14px;color:var(--ink-soft);margin:0}.catalog-header{padding:40px 0 22px;border-bottom:1px solid var(--rule)}.catalog-header h1,.timeline-header h1{font-size:42px;line-height:1.1;margin:7px 0}.filters{display:flex;gap:10px;flex-wrap:wrap;align-items:center;margin:20px 0;padding:13px 15px;background:var(--paper-deep);font-family:var(--sans)}.filters input,.filters select{border:1px solid var(--rule);background:var(--card);padding:8px 10px;font:inherit;color:var(--ink)}.filters input{min-width:250px;flex:1}.catalog-count{font-family:var(--sans);font-size:12px;color:var(--muted);margin-left:auto}.timeline-header{padding:40px 0 18px;border-bottom:1px solid var(--rule)}.timeline-day{display:grid;grid-template-columns:150px minmax(0,1fr);gap:28px;padding:26px 0;border-bottom:1px solid var(--hair)}.timeline-day h2{font-size:22px;margin:0}.timeline-day ul{list-style:none;margin:0;padding:0}.timeline-day li{padding:4px 0;font-size:16px}.timeline-day li:before{content:"•";color:var(--accent);margin-right:9px}.detail-wrap{display:grid;grid-template-columns:minmax(0,1fr) 280px;gap:45px;padding:42px 0}.detail h1{font-size:clamp(34px,5vw,58px);line-height:1.1;letter-spacing:-.04em;margin:8px 0 16px}.detail .reason{font-size:19px;color:var(--ink-soft);border-left:4px solid var(--accent);padding:13px 18px;background:var(--paper-deep)}.detail h2{font-size:23px;margin-top:33px;border-bottom:1px solid var(--rule);padding-bottom:6px}.detail p{color:var(--ink-soft)}.detail-side{border-left:1px solid var(--rule);padding-left:23px;font-family:var(--sans);font-size:13px;color:var(--ink-soft)}.detail-side dl{margin:0}.detail-side dt{color:var(--muted);margin-top:14px}.detail-side dd{margin:2px 0}.detail-side .side-link{display:block;color:var(--accent);margin-top:18px}
@media(max-width:760px){.masthead-inner{padding:18px 17px}.brand{font-size:24px}nav{width:100%;margin:4px 0 0;gap:13px}main{padding:0 17px 50px}.hero{display:block;padding:30px 0 25px}.hero-side{border-left:0;border-top:1px solid var(--rule);padding:18px 0 0;margin-top:25px}.hero .dek{font-size:18px}.stats{grid-template-columns:1fr}.topic-grid{grid-template-columns:1fr}.timeline-day{display:block}.timeline-day ul{margin-top:10px}.detail-wrap{display:block}.detail-side{border-left:0;border-top:1px solid var(--rule);padding:20px 0 0;margin-top:25px}.paper-card h3{font-size:20px}}
'''
    (ROOT / "assets" / "graphrag.css").write_text(css.strip() + "\n", encoding="utf-8")


def write_js() -> None:
    js = r'''(function(){
const search=document.querySelector('[data-catalog-search]');
const category=document.querySelector('[data-catalog-category]');
const priority=document.querySelector('[data-catalog-priority]');
const cards=[...document.querySelectorAll('[data-catalog-card]')];
const count=document.querySelector('[data-catalog-count]');
function render(){const q=(search?.value||'').toLowerCase().trim();const c=category?.value||'all';const p=priority?.value||'all';let visible=0;cards.forEach(card=>{const ok=(!q||card.dataset.keywords.includes(q))&&(c==='all'||card.dataset.category===c)&&(p==='all'||card.dataset.priority===p);card.hidden=!ok;if(ok)visible++;});if(count)count.textContent=visible+' 篇论文';}
[search,category,priority].forEach(el=>el&&el.addEventListener('input',render));render();
})();
'''
    (ROOT / "assets" / "graphrag.js").write_text(js, encoding="utf-8")


def write_site(config: dict, current_date: str, papers: list[dict]) -> None:
    global CURRENT_DATE
    CURRENT_DATE = current_date
    for folder in (ROOT / "assets", ROOT / "data", ROOT / "issues", ROOT / "pages", ROOT / "papers"):
        folder.mkdir(parents=True, exist_ok=True)
    write_css()
    write_js()
    (ROOT / "data" / "papers.json").write_text(json.dumps(papers, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    counts = Counter(p.get("priority", "P2") for p in papers)
    categories = Counter(p.get("category", "GraphRAG / RAG") for p in papers)
    lead = papers[0]
    lead_summary = lead.get("summary") or lead.get("reason") or ""
    reading_order = "、".join(p.get("short", p["title"]) for p in papers[:4])
    category_boxes = "".join(
        f'<div class="topic-box"><h3>{esc(category)}</h3><p>{number} 篇论文，覆盖本期 GraphRAG 检索和生成路线。</p></div>'
        for category, number in categories.most_common(3)
    )
    cards = "\n".join(paper_card(p) for p in papers)
    index_body = f'''<section class="hero"><div><div class="kicker">Graph-Based Retrieval-Augmented Generation · {esc(current_date)}</div><h1>让图结构成为检索的上下文。</h1><p class="dek">{esc(config.get("site_description", ""))} 每期从 arXiv 候选中筛选 GraphRAG、知识图谱、多跳检索和长期记忆论文。</p><div class="lead-story"><div class="paper-card-meta"><span class="priority priority-{esc(lead.get("priority", "P0"))}">{esc(lead.get("priority", "P0"))} · {priority_label(lead.get("priority", "P0"))}</span><span>{esc(lead.get("category", "GraphRAG"))}</span></div><h2><a href="papers/{esc(lead["id"])}.html">{esc(lead["title"])}</a></h2><p>{esc(lead_summary)}</p><div class="paper-actions"><a href="papers/{esc(lead["id"])}.html">打开主文研究卡</a><a href="{esc(lead["url"])}">阅读原文</a></div></div></div><aside class="hero-side"><h2>本期阅读建议</h2><p><b>先读主线</b> {esc(lead.get("short", lead["title"]))}</p><p><b>再看顺序</b></p><ol>{''.join(f'<li>{esc(p.get("short", p["title"]))}</li>' for p in papers[:4])}</ol><p class="meta">检索范围 · cs.AI / cs.IR / cs.CL / cs.LG</p></aside></section>
<section class="stats"><div class="stat"><strong>{len(papers)}</strong><span class="stat-label">本期收录</span></div><div class="stat"><strong>{counts.get("P0", 0) + counts.get("P1", 0)}</strong><span class="stat-label">核心与重点</span></div><div class="stat"><strong>{esc(config.get("update_every_days", 3))}</strong><span class="stat-label">天更新一次</span></div></section>
<div class="section-heading"><h2>本期重点论文</h2><a href="pages/catalog.html">查看全部目录 →</a></div><div class="paper-list">{cards}</div>
<div class="section-heading"><h2>研究路线</h2><a href="pages/timeline.html">查看时间线 →</a></div><div class="topic-grid">{category_boxes}</div>'''
    (ROOT / "index.html").write_text(page_shell(config, "头版", index_body), encoding="utf-8")

    issue_body = f'''<section class="catalog-header"><div class="kicker">{esc(current_date)} · GraphRAG 研究速递</div><h1>本期论文速递</h1><p class="hero .dek">围绕图索引、知识图谱、多跳检索、证据链接和长期记忆的最新候选论文。</p></section><div class="paper-list">{cards}</div>'''
    (ROOT / "issues" / f"{current_date}.html").write_text(page_shell(config, f"{current_date} 速递", issue_body), encoding="utf-8")

    categories_sorted = sorted({p.get("category", "GraphRAG / RAG") for p in papers})
    category_options = "".join(f'<option value="{esc(category)}">{esc(category)}</option>' for category in categories_sorted)
    catalog_cards = "\n".join(paper_card(p, compact=True) for p in papers)
    catalog_body = f'''<section class="catalog-header"><div class="kicker">GraphRAG paper index</div><h1>论文目录</h1><p>按关键词、主题和优先级查找本地收录的论文研究卡。</p></section><div class="filters"><span class="filter-label">筛选</span><input data-catalog-search type="search" placeholder="搜索标题或摘要"><select data-catalog-category><option value="all">全部主题</option>{category_options}</select><select data-catalog-priority><option value="all">全部优先级</option><option value="P0">P0 核心</option><option value="P1">P1 重点</option><option value="P2">P2 相关</option><option value="P3">P3 延伸</option></select><span class="catalog-count" data-catalog-count></span></div><div class="paper-list">{catalog_cards}</div><script src="../assets/graphrag.js"></script>'''
    catalog_html = page_shell(config, "论文目录", catalog_body, 1).replace('data-pid="', 'data-catalog-card data-pid="')
    (ROOT / "pages" / "catalog.html").write_text(catalog_html, encoding="utf-8")

    groups: dict[str, list[dict]] = defaultdict(list)
    for paper in papers:
        groups[paper.get("date", current_date)].append(paper)
    timeline = "\n".join(
        f'<section class="timeline-day"><h2>{esc(day)}</h2><ul>' + "".join(f'<li><a href="../papers/{esc(p["id"])}.html">{esc(p["title"])}</a> <span class="meta">· {esc(p.get("category", "GraphRAG"))}</span></li>' for p in day_papers) + "</ul></section>"
        for day, day_papers in sorted(groups.items(), reverse=True)
    )
    timeline_body = f'<section class="timeline-header"><div class="kicker">GraphRAG archive</div><h1>研究时间线</h1><p>按报告日期回看收录论文和主题变化。</p></section>{timeline}'
    (ROOT / "pages" / "timeline.html").write_text(page_shell(config, "时间线", timeline_body, 1), encoding="utf-8")

    for paper in papers:
        reason = paper.get("summary") or paper.get("reason") or "暂无摘要判断。"
        detail = f'''<article class="detail-wrap"><div class="detail"><div class="kicker">{esc(paper.get("category", "GraphRAG / RAG"))} · {esc(paper.get("priority", "P2"))} · {esc(paper.get("date", ""))}</div><h1>{esc(paper["title"])}</h1><p class="meta">arXiv:{esc(paper["id"])}</p><p class="reason">{esc(reason)}</p><h2>为什么纳入本期</h2><p>这篇论文命中了 GraphRAG 主题配置中的图结构检索、知识图谱、证据组织、多跳推理或长期记忆关键词。研究卡用于快速定位贡献和阅读顺序，实验设置和结论请以原文为准。</p><h2>建议怎么读</h2><p>先看方法总览和检索流程，再看证据选择、图构建或记忆模块的消融。最后核对数据集、检索预算和生成评测，判断收益来自图结构本身还是额外的模型和数据规模。</p><p class="paper-actions"><a href="{esc(paper["url"])}">打开 arXiv 原文</a></p></div><aside class="detail-side"><dl><dt>优先级</dt><dd>{esc(paper.get("priority", "P2"))} · {priority_label(paper.get("priority", "P2"))}</dd><dt>主题</dt><dd>{esc(paper.get("category", "GraphRAG / RAG"))}</dd><dt>报告日期</dt><dd>{esc(paper.get("date", ""))}</dd><dt>论文编号</dt><dd>{esc(paper.get("id", ""))}</dd></dl><a class="side-link" href="../pages/catalog.html">返回论文目录 →</a></aside></article>'''
        (ROOT / "papers" / f"{paper["id"]}.html").write_text(page_shell(config, paper["title"], detail, 1), encoding="utf-8")


CURRENT_DATE = date.today().isoformat()


def main() -> None:
    parser = argparse.ArgumentParser(description="Build the GraphRAG research digest site.")
    parser.add_argument("--config", type=Path, default=DEFAULT_CONFIG)
    parser.add_argument("--reports", type=Path, default=DEFAULT_REPORTS)
    args = parser.parse_args()
    config = load_config(args.config)
    current_date, papers = load_papers(args.reports, config)
    write_site(config, current_date, papers)
    print(f"built GraphRAG site at {ROOT} with {len(papers)} papers for {current_date}")


if __name__ == "__main__":
    main()
