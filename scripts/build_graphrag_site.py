from __future__ import annotations

import argparse
import html
import json
import re
from collections import Counter
from datetime import date, datetime
from pathlib import Path

from dblp_source import search_url, title_key

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_CONFIG = ROOT / "config" / "graphrag_topic.json"
DEFAULT_REPORTS = ROOT / "reports"


def esc(value: object) -> str:
    return html.escape(str(value or ""), quote=True)


def load_json(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def archive(reports: Path) -> dict[str, list[dict]]:
    """Only dated structured reports may supply paths for issues and papers."""
    issues = {}
    for path in sorted(reports.glob("20??-??-??.json"), reverse=True):
        day = date.fromisoformat(path.stem).isoformat()
        papers = load_json(path)
        if not papers or not isinstance(papers, list):
            raise ValueError(f"Invalid report: {path}")
        for paper in papers:
            ident = paper["id"]
            if not re.fullmatch(r"[0-9]{4}\.[0-9]{4,5}", ident) or paper["url"] != f"https://arxiv.org/abs/{ident}":
                raise ValueError(f"Invalid paper in {path}: {ident}")
        issues[day] = papers
    if not issues or next(iter(issues.values())) != load_json(reports / "latest.json"):
        raise ValueError("Latest digest does not match the most recent dated report")
    return issues


def page_shell(config: dict, day: str, title: str, body: str, active: str = "", depth: int = 1) -> str:
    prefix = "../" * depth
    links = [("头版", "index.html"), ("本期速递" if active in ("论文", "本期速递") else "今日速递", f"issues/{day}.html"),
             ("论文目录", "pages/catalog.html"), ("DBLP 论文库", "pages/dblp.html"), ("时间线", "pages/timeline.html")]
    nav = []
    for label, path in links:
        attr = 'class="nav-link active" aria-current="page"' if label == active else 'class="nav-link"'
        nav.append(f'<a {attr} href="{prefix}{path}">{label}</a>')
    return f'''<!doctype html>
<html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{esc(title)} · {esc(config["site_title"])}</title>
<meta name="description" content="{esc(config["site_description"])}">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Source+Serif+4:opsz,wght@8..60,400;8..60,500;8..60,600&amp;family=JetBrains+Mono:wght@400;500&amp;display=swap" rel="stylesheet">
<link rel="stylesheet" href="{prefix}assets/graphrag.css"></head>
<body><header class="masthead">
<div class="masthead-kicker">A research digest for Graph-Based Retrieval-Augmented Generation</div>
<div class="masthead-row"><a class="brand" href="{prefix}index.html">{esc(config["site_title"])}</a>
<div class="masthead-meta"><span>第 {day} 期</span><span>每日更新 · 北京时间 09:00 启动检索</span></div></div>
</header><nav class="site-nav" aria-label="主导航">{"".join(nav)}<span class="nav-streak">◆ 连续追踪 <b data-streak>0</b> 天</span></nav>
<main>{body}</main><footer class="footer"><div>{esc(config["site_description"])}</div><div>阅读进度保存在当前浏览器</div></footer>
<script src="{prefix}assets/graphrag.js"></script></body></html>'''


def priority_label(priority: str) -> str:
    return {"P0": "核心", "P1": "重点", "P2": "相关", "P3": "延伸"}.get(priority, priority)


def record_links(record: dict) -> str:
    if not record:
        return ""
    links = f'<a href="{esc(record["url"])}">DBLP · {esc(record["venue"])} {esc(record["year"])}</a>'
    if record.get("doi"):
        links += f' <a href="{esc(record["doi"])}">DOI ↗</a>'
    return links


def read_button(ident: str) -> str:
    return f'<button class="readbtn" type="button" data-read-toggle="{ident}" title="标记已读" aria-label="标记已读">✓</button>'


def paper_card(paper: dict, prefix: str, number: int) -> str:
    ident = paper["id"]
    summary = paper["summary"]
    label = "作者摘要节选" if paper.get("excerpt") else "快速摘要"
    record = paper.get("dblp", {})
    priority = paper["priority"]
    keywords = " ".join([paper["title"], summary, record.get("venue", ""), paper["category"],
                         *([paper["venue_note"]] if paper.get("venue_note") else []),
                         *paper.get("authors", []), *paper.get("keywords", [])]).lower()
    foundation = '<span class="seed-mark">基础论文</span>' if paper.get("is_seed") else ""
    venue = f'<span class="venue-note">{esc(paper["venue_note"])}</span>' if paper.get("venue_note") else ""
    hint = f'<p class="card-tech"><b>阅读提示</b> {esc(paper["reading_order"])}</p>' if paper.get("reading_order") else ""
    return f'''<article class="paper-card" data-pid="{ident}" data-catalog-card data-category="{esc(paper["category"])}" data-priority="{esc(priority)}" data-keywords="{esc(keywords)}">
<div class="paper-card-index">{number:02d}</div><div class="paper-card-main">
<div class="paper-meta"><span class="priority priority-{esc(priority)}">{esc(priority)} · {priority_label(priority)}</span>{foundation}{venue}<span>{esc(paper["category"])}</span>
<time>arXiv · {esc(paper["published"])}</time></div>
<h3><a href="{prefix}papers/{ident}.html">{esc(paper["title"])}</a></h3>
<p class="quick"><b>{label}</b> {esc(summary)}</p>{hint}
<div class="paper-actions"><a href="{prefix}papers/{ident}.html">读论文卡</a><a href="{esc(paper["url"])}">arXiv 原文</a>{record_links(record)}</div></div>
<div class="paper-card-tools">{read_button(ident)}<div class="prefbar">
<button class="prefbtn" type="button" data-pref-toggle="like" data-pref-id="{ident}">关注</button>
<button class="prefbtn" type="button" data-pref-toggle="dismiss" data-pref-id="{ident}">略过</button></div></div></article>'''


def paper_list(papers: list[dict], prefix: str = "../") -> str:
    return '<div class="paper-list">' + "\n".join(paper_card(p, prefix, i) for i, p in enumerate(papers, 1)) + "</div>"


def deadline_items(config: dict, current_date: str) -> str:
    rows: list[str] = []
    current = datetime.strptime(current_date, "%Y-%m-%d").date()
    def order(item: dict) -> tuple[int, str]:
        value = item.get("date")
        if not value:
            return (1, "")
        try:
            parsed = datetime.strptime(value, "%Y-%m-%d").date()
        except ValueError:
            return (1, "")
        if parsed >= current:
            return (0, parsed.isoformat())
        return (2, parsed.isoformat())

    for item in sorted(config.get("conference_deadlines", []), key=order):
        deadline = item.get("date")
        date_text = deadline or "日期待公布"
        rows.append(f'''<a class="deadline-item" href="{esc(item.get("url", "#"))}" target="_blank" rel="noreferrer" data-deadline="{esc(deadline or "")}" data-timezone="{esc(item.get("timezone", ""))}"><span><b>{esc(item.get("name", ""))}</b><small>{esc(item.get("rank", ""))} · {esc(item.get("phase", ""))} {esc(item.get("timezone", ""))}</small></span><strong>{esc(date_text)}</strong><em data-countdown></em></a>''')
    return "".join(rows)


def progress_widget(papers: list[dict]) -> str:
    ids = ",".join(str(p.get("id", "")) for p in papers)
    return f'''<section class="progress-widget"><div class="widget-title">我的进度</div><div class="progress-top"><div class="ring" data-ring data-ids="{esc(ids)}" data-total="{len(papers)}"></div><div><div class="progress-name">今日精读进度</div><div class="progress-sub">累计已读 <b data-readcount>0</b> 篇</div><div class="streak-mini">◆ 连续追踪 <b data-streak>0</b> 天</div></div></div><div class="heat" data-heat data-weeks="16"></div><div class="heat-cap"><span>最近 16 周签到</span><span>今天 →</span></div><div class="progress-note">点击每篇卡片右侧的 ✓，进度会保存在当前浏览器。</div></section>'''



def quick_summary(papers: list[dict], prefix: str = "../") -> str:
    lead = papers[0]
    counts = Counter(p["category"] for p in papers)
    topics = "、".join(f"{name} {n} 篇" for name, n in counts.most_common(3))
    order = "".join(f'<li><a href="{prefix}papers/{p["id"]}.html">{esc(p.get("short") or p["title"])}</a></li>'
                    for p in papers[:3])
    dblp = sum("dblp" in p for p in papers)
    seeds = sum(p.get("is_seed", False) for p in papers)
    return f'''<section class="quick-summary"><h2>快速摘要</h2><ul>
<li><b>主文选读</b><span>{esc(lead["quick_summary"])}</span></li>
<li><b>建议精读顺序</b><ol>{order}</ol></li>
<li><b>本期收录 {len(papers)} 篇</b><span>DBLP 选读 {dblp} 篇，arXiv 补充 {len(papers) - dblp - seeds} 篇，基础论文 {seeds} 篇。</span></li>
<li><b>主要方向</b><span>{esc(topics)}</span></li></ul></section>'''


def filters(rows: list[dict], first: tuple, second: tuple, placeholder: str, progress: bool = False) -> str:
    selects = []
    for (field, label), attr in zip((first, second), ("category", "priority")):
        values = sorted({row[field] for row in rows}, reverse=field == "year")
        options = "".join(f'<option value="{esc(value)}">{esc(value)}</option>' for value in values)
        selects.append(f'<select aria-label="{label}" data-catalog-{attr}><option value="all">全部{label}</option>{options}</select>')
    status = '''<select data-status aria-label="阅读状态"><option value="all">阅读状态</option>
<option value="unread">未读</option><option value="read">已读</option><option value="liked">已关注</option>
<option value="dismissed">已略过</option></select>''' if progress else ""
    return f'''<div class="filters"><input data-catalog-search type="search" aria-label="{placeholder}" placeholder="{placeholder}">
{"".join(selects)}{status}<span class="catalog-count" data-catalog-count aria-live="polite">{len(rows)} 篇论文</span></div>
<p class="section-block empty" data-empty hidden>未找到匹配的论文，请调整搜索词或筛选条件。</p>'''


def dblp_page(index: dict, catalog: list[dict]) -> str:
    rows = index["papers"]
    ids = {p["id"] for p in catalog}
    titles = {title_key(p["title"]): p["id"] for p in catalog}
    cards = []
    # When a new record or venue first appears, put it before the older entries.
    for row in sorted(rows, key=lambda r: max(r["first_seen"], r.get("updated_on", "")), reverse=True):
        authors = ", ".join(row["authors"])
        venue, year = row["venue"], row["year"]
        keywords = f'{row["title"]} {authors} {venue} {year} {row.get("doi", "")} {row.get("arxiv_id", "")}'.lower()
        ident = row.get("arxiv_id") or titles.get(title_key(row["title"]))
        links = record_links(row)
        if ident:
            links += f' <a href="https://arxiv.org/abs/{ident}">arXiv ↗</a>'
        if ident in ids:
            links += f' <a class="has-note" href="../papers/{ident}.html">读论文卡 →</a>'
        stamp = f'本站首次收录 {esc(row["first_seen"])}'
        if row.get("updated_on"):
            stamp += f' · 题录变更 {esc(row["updated_on"])}'
        cards.append(f'''<article class="bib-row" data-catalog-card data-category="{esc(year)}" data-priority="{esc(venue)}" data-keywords="{esc(keywords)}">
<div class="bib-source"><strong>{esc(year)}</strong><span>{esc(venue)}</span></div>
<div><h2><a href="{esc(row["url"])}">{esc(row["title"])}</a></h2>
<p>{esc(authors)}</p><div class="bib-links">{links}<small>{stamp}</small></div></div></article>''')
    return f'''<section class="page-header"><div class="kicker">DBLP · {esc(index["query"])} · 最近同步 {esc(index["checked"])}</div>
<h1>DBLP 论文库</h1><p>在 DBLP 中检索标题含 <a href="{esc(search_url(index["query"]))}">{esc(index["query"])} ↗</a> 的论文。
{index["publications"]} 条会议、期刊和预印本记录合并同名版本后，共 {len(rows)} 篇。年份取自 DBLP，可能包含提前编目的卷期。</p>
</section>{filters(rows, ("year", "年份"), ("venue", "会议与期刊"), "搜索标题、作者、会议、DOI 或 arXiv 编号")}
<section class="section-block">{"".join(cards)}</section>'''


def detail_page(paper: dict, day: str) -> str:
    ident = paper["id"]
    venue = f' · {esc(paper["venue_note"])}' if paper.get("venue_note") else ""
    if paper.get("excerpt"):
        notes = f'<h2>作者摘要原文</h2><p lang="en">{esc(paper["abstract"])}</p>'
    else:
        fields = [("summary", "快速摘要"), ("problem", "核心问题"), ("method", "方法怎么做"),
                  ("contribution", "主要贡献"), ("evidence", "证据和实验"), ("limitations", "边界与风险"),
                  ("reading_order", "建议阅读顺序")]
        notes = "".join(f'<h2>{name}</h2><p>{esc(paper[key])}</p>' for key, name in fields if paper.get(key))
        if paper.get("abstract") and not paper.get("is_seed"):
            notes += f'<details><summary>查看作者摘要原文</summary><p lang="en">{esc(paper["abstract"])}</p></details>'
    return f'''<article class="detail-wrap" data-pid="{ident}"><div class="detail">
<div class="kicker">{esc(paper["category"])}{venue} · {esc(paper["priority"])} · arXiv {esc(paper["published"])}</div>
<h1>{esc(paper["title"])}</h1><p class="meta">{esc(", ".join(paper["authors"]))}</p>
<div class="paper-actions"><a href="{esc(paper["url"])}">arXiv 原文</a>{record_links(paper.get("dblp", {}))}</div>
{notes}<div class="paper-actions"><a href="../issues/{day}.html">返回 {day} 速递</a><a href="../pages/catalog.html">论文目录 →</a></div>
</div><aside class="detail-side">{read_button(ident)} 标记已读<dl>
<dt>{"作者摘要节选" if paper.get("excerpt") else "一句话导读"}</dt><dd>{esc(paper["quick_summary"])}</dd>
<dt>选编日期</dt><dd>{day}</dd><dt>关键词</dt><dd>{esc(", ".join(paper.get("keywords", [])) or "GraphRAG")}</dd></dl>
<a href="../pages/dblp.html">浏览 DBLP 论文库 →</a></aside></article>'''


def deadlines(config: dict, day: str) -> str:
    return f'''<section class="deadline-panel"><h2>顶会截止时间</h2>
<p class="deadline-note">按会议公布的时区计日。点击会议名称核对投稿要求。</p>{deadline_items(config, day)}</section>'''


def front_page(config: dict, day: str, papers: list[dict], index: dict, catalog: list[dict]) -> str:
    lead = papers[0]
    records = index["papers"]
    note = "作者摘要节选" if lead.get("excerpt") else "主文导读"
    # Include works without e-prints in the daily browsing list as well.
    extra = [r for r in records if not r.get("arxiv_id") and r["year"] <= day[:4]]
    extra.sort(key=lambda r: max(r["first_seen"], r.get("updated_on", "")), reverse=True)
    added = [r for r in extra if r["first_seen"] == day or r.get("updated_on") == day]
    start = (date.fromisoformat(day).toordinal() * 4) % max(1, len(extra))
    picks = list({r["url"]: r for r in added + extra[start:] + extra[:start]}.values())[:4]
    listing = "".join(f'''<li><span>{esc(r["venue"])} · {esc(r["year"])}</span>
<a href="{esc(r["url"])}">{esc(r["title"])}</a></li>''' for r in picks)
    return f'''<section class="hero-grid"><article class="lead-story">
<div class="kicker">{day} · {note} · {esc(lead["category"])}</div>
<h1><a href="papers/{lead["id"]}.html">{esc(lead["title"])}</a></h1>
<p class="dek">{esc(lead["summary"])}</p>
<div class="paper-actions"><a href="papers/{lead["id"]}.html">阅读全文卡 →</a>{record_links(lead.get("dblp", {}))}<a href="issues/{day}.html">本期速递</a></div>
<section class="stats">
<a href="#today" class="stat"><strong>{len(papers)}</strong><span class="stat-label">本期选编 ↓</span></a>
<a href="pages/catalog.html" class="stat"><strong>{len(catalog)}</strong><span class="stat-label">累计精读卡 →</span></a>
<a href="pages/dblp.html" class="stat"><strong>{len(records)}</strong><span class="stat-label">DBLP 论文库 →</span></a></section>
<div class="section-heading"><h2>DBLP 会议与期刊选读</h2><a href="pages/dblp.html">检索全部 →</a></div>
<p class="source-note">上次同步 {esc(index["checked"])} · 这组题录暂未关联 arXiv 版本，点击标题查看出版信息。</p>
<ul class="source-list">{listing}</ul></article>
<aside class="issue-brief">{progress_widget(papers)}{quick_summary(papers, "")}{deadlines(config, day)}</aside></section>
<section class="section-block" id="today"><div class="section-heading"><h2>本期推荐论文</h2>
<a href="pages/catalog.html">历期论文目录 →</a></div>
<p class="source-note">按选编日归档。卡片中的日期为 arXiv 首次提交日期，会议与期刊年份来自 DBLP。</p>
{paper_list(papers, "")}</section>'''


def write_site(config: dict, reports: Path) -> None:
    issues = archive(reports)
    current = next(iter(issues))
    papers = issues[current]
    index = load_json(reports / "dblp.json")
    for folder in ("data", "issues", "pages", "papers"):
        (ROOT / folder).mkdir(exist_ok=True)
    (ROOT / "data/papers.json").write_text(json.dumps(papers, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    def page(path, title, body, active, day=current):
        target = ROOT / path
        content = page_shell(config, day, title, body, active, path.count("/"))
        if not target.exists() or target.read_text(encoding="utf-8") != content:
            target.write_text(content, encoding="utf-8")

    timeline = []
    unique = {}
    for day, edition in issues.items():
        issue = f'''<section class="page-header"><div class="kicker">{day} · GraphRAG research brief</div>
<h1>本期速递</h1><p>本期选编 {len(edition)} 篇。论文日期为 arXiv 首次提交日期。</p></section>
<section class="section-block"><div class="issue-columns">{quick_summary(edition)}{deadlines(config, day)}</div>
<div class="section-heading"><h2>论文列表</h2></div>{paper_list(edition)}</section>'''
        page(f"issues/{day}.html", f"{day} 速递", issue, "本期速递", day)
        links = []
        for p in edition:
            ident = p["id"]
            if ident not in unique:
                unique[ident] = p
                page(f"papers/{ident}.html", p["title"], detail_page(p, day), "论文", day)
            links.append(f'<li><a href="../papers/{ident}.html">{esc(p["title"])}</a></li>')
        timeline.append(f'<section class="timeline-day"><h2><a href="../issues/{day}.html">{day} ↗</a></h2><ul>{"".join(links)}</ul></section>')

    catalog = list(unique.values())
    page("index.html", "头版", front_page(config, current, papers, index, catalog), "头版")
    page("pages/dblp.html", "DBLP 论文库", dblp_page(index, catalog), "DBLP 论文库")
    page("pages/catalog.html", "论文目录", f'''<section class="page-header"><div class="kicker">GraphRAG paper index</div>
<h1>论文目录</h1><p>历期精读卡按最近选编日期排列。同一篇论文只列一次。
也可以在 <a href="dblp.html">DBLP 论文库</a> 查找更多出版记录。</p></section>
{filters(catalog, ("category", "主题"), ("priority", "优先级"), "搜索标题、摘要、作者或会议", True)}
<section class="section-block">{paper_list(catalog)}</section>''', "论文目录")
    page("pages/timeline.html", "时间线", f'''<section class="page-header"><div class="kicker">GraphRAG archive</div>
<h1>研究时间线</h1><p>共 {len(issues)} 期，按选编日期排列。点击日期查看当期速递，点击标题打开论文卡。</p></section>
{"".join(timeline)}''', "时间线")
    print(f"{current}: {len(papers)} selected, {len(catalog)} reading cards, {len(index['papers'])} DBLP papers")


def main() -> None:
    parser = argparse.ArgumentParser(description="Build the GraphRAG research digest site.")
    parser.add_argument("--config", type=Path, default=DEFAULT_CONFIG)
    parser.add_argument("--reports", type=Path, default=DEFAULT_REPORTS)
    args = parser.parse_args()
    write_site(load_json(args.config), args.reports)


if __name__ == "__main__":
    main()
