from __future__ import annotations

import argparse
import html
import json
import re
from collections import Counter, defaultdict
from datetime import date, datetime
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
DEFAULT_CONFIG = ROOT / "config" / "graphrag_topic.json"
DEFAULT_REPORTS = ROOT / "reports"
CURRENT_DATE = date.today().isoformat()


def esc(value: object) -> str:
    return html.escape(str(value or ""), quote=True)


def load_config(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def strip_markdown(value: str) -> str:
    value = re.sub(r"!\[[^\]]*\]\([^)]*\)", "", value)
    value = re.sub(r"\[([^\]]+)\]\([^)]*\)", r"\1", value)
    return value.replace("**", "").replace("`", "").strip()


def report_date(path: Path, text: str = "") -> str:
    match = re.search(r"20\d{2}-\d{2}-\d{2}", text[:500]) or re.search(r"20\d{2}-\d{2}-\d{2}", path.name)
    return match.group(0) if match else date.today().isoformat()


def split_row(line: str) -> list[str]:
    return [part.strip() for part in line.strip().strip("|").split("|")]


def parse_report(path: Path) -> tuple[str, list[dict]]:
    text = path.read_text(encoding="utf-8", errors="replace")
    current = report_date(path, text)
    papers: list[dict] = []
    seen: set[str] = set()
    pattern = re.compile(r"\[([^\]]+)\]\((https?://arxiv\.org/(?:abs|pdf)/([0-9]{4}\.\d{4,5})(?:v\d+)?)\)", re.I)
    for line in text.splitlines():
        links = pattern.findall(line)
        if not links or "|" not in line:
            continue
        title, url, ident = links[0]
        if ident in seen:
            continue
        cells = split_row(line)
        priority = strip_markdown(cells[0]) if cells else "P2"
        if priority not in {"P0", "P1", "P2", "P3"}:
            priority = "P2"
        category = strip_markdown(cells[2]) if len(cells) > 2 else "GraphRAG / RAG"
        summary = strip_markdown(cells[-1]) if len(cells) > 1 else ""
        papers.append(
            {
                "id": ident,
                "title": strip_markdown(title),
                "short": strip_markdown(title).split(":")[0][:64],
                "category": category or "GraphRAG / RAG",
                "priority": priority,
                "date": current,
                "published": current,
                "venue": category or "arXiv",
                "url": url,
                "abstract": summary,
                "quick_summary": summary,
                "summary": summary,
                "problem": summary,
                "method": "请结合原文方法图核对检索和图构建流程。",
                "contribution": summary,
                "evidence": "请结合原文实验表格核对。",
                "limitations": "请核对数据集、检索预算和图构建成本。",
                "reading_order": "先看方法总图，再看消融和端到端指标。",
                "keywords": [],
            }
        )
        seen.add(ident)
    return current, papers


def load_papers(report_dir: Path, config: dict) -> tuple[str, list[dict]]:
    latest_json = report_dir / "latest.json"
    latest_md = report_dir / "latest.md"
    if latest_json.exists():
        try:
            papers = json.loads(latest_json.read_text(encoding="utf-8"))
            if isinstance(papers, list) and papers:
                current = report_date(latest_md, latest_md.read_text(encoding="utf-8") if latest_md.exists() else "")
                return current, papers
        except (json.JSONDecodeError, OSError):
            pass
    if latest_md.exists():
        current, papers = parse_report(latest_md)
        if papers:
            return current, papers
    dated = sorted(report_dir.glob("20??-??-??.md"), reverse=True)
    if dated:
        current, papers = parse_report(dated[0])
        if papers:
            return current, papers
    seed: list[dict] = []
    for item in config.get("seed_papers", []):
        paper = dict(item)
        paper.setdefault("quick_summary", paper.get("reason", ""))
        paper.setdefault("summary", paper.get("reason", ""))
        seed.append(paper)
    return date.today().isoformat(), seed


def page_shell(config: dict, title: str, body: str, depth: int = 0) -> str:
    prefix = "../" * depth
    return f'''<!doctype html>
<html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{esc(title)} · {esc(config["site_title"])}</title>
<meta name="description" content="{esc(config.get("site_description", ""))}">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Source+Serif+4:opsz,wght@8..60,400;8..60,500;8..60,600&family=JetBrains+Mono:wght@400;500&display=swap" rel="stylesheet">
<link rel="stylesheet" href="{prefix}assets/graphrag.css"></head>
<body data-paper-data-url="{prefix}data/papers.json"><header class="masthead">
<div class="masthead-kicker">A research digest for Graph-Based Retrieval-Augmented Generation</div>
<div class="masthead-row"><a class="brand" href="{prefix}index.html">{esc(config["site_title"])}</a><div class="masthead-meta"><span>{esc(CURRENT_DATE)}</span><span>图检索 · 知识图谱 · 多跳推理</span></div></div>
</header><nav class="site-nav" aria-label="主导航"><a class="nav-link active" href="{prefix}index.html">头版</a><a class="nav-link" href="{prefix}issues/{esc(CURRENT_DATE)}.html">今日速递</a><a class="nav-link" href="{prefix}pages/catalog.html">论文目录</a><a class="nav-link" href="{prefix}pages/timeline.html">时间线</a><span class="nav-streak">◆ 连续追踪 <b data-streak>0</b> 天</span></nav>
<main>{body}</main><footer class="footer"><div>{esc(config.get("site_description", ""))}</div><div class="muted">Issue {esc(CURRENT_DATE)} · 本地进度保存在当前浏览器</div></footer>
<script src="{prefix}assets/graphrag.js"></script></body></html>'''


def priority_label(priority: str) -> str:
    return {"P0": "核心", "P1": "重点", "P2": "相关", "P3": "延伸"}.get(priority, priority)


def paper_card(paper: dict, depth: int = 0, compact: bool = False, number: int = 0) -> str:
    prefix = "../" * depth
    summary = paper.get("quick_summary") or paper.get("summary") or "打开论文卡查看摘要解读。"
    summary = str(summary)
    extra = " compact" if compact else ""
    foundation = '<span class="seed-mark">基础论文</span>' if paper.get("is_seed") else ""
    return f'''<article class="paper-card{extra}" data-pid="{esc(paper.get("id", ""))}" data-catalog-card data-category="{esc(paper.get("category", ""))}" data-priority="{esc(paper.get("priority", "P2"))}" data-title="{esc(str(paper.get("title", "")).lower())}" data-keywords="{esc((str(paper.get("title", "")) + " " + summary + " " + " ".join(paper.get("keywords", []))).lower())}">
<div class="paper-card-index">{number:02d}</div><div class="paper-card-main"><div class="paper-meta"><span class="priority priority-{esc(paper.get("priority", "P2"))}">{esc(paper.get("priority", "P2"))} · {priority_label(paper.get("priority", "P2"))}</span>{foundation}<span>{esc(paper.get("category", "GraphRAG / RAG"))}</span><time>{esc(paper.get("published", paper.get("date", "")))}</time></div>
<h3><a href="{prefix}papers/{esc(paper.get("id", ""))}.html">{esc(paper.get("title", ""))}</a></h3><p class="quick"><b>快速摘要</b> {esc(summary)}</p><p class="card-tech"><b>阅读提示</b> {esc(paper.get("reading_order", "先看方法总图，再核对实验边界。"))}</p>
<div class="paper-actions"><a href="{prefix}papers/{esc(paper.get("id", ""))}.html">读论文卡</a><a href="{esc(paper.get("url", "#"))}">arXiv 原文</a></div></div>
<div class="paper-card-tools"><button class="readbtn" type="button" data-read-toggle="{esc(paper.get("id", ""))}" title="标记已读" aria-label="标记已读">✓</button><div class="prefbar"><button class="prefbtn" type="button" data-pref-toggle="like" data-pref-id="{esc(paper.get("id", ""))}">关注</button><button class="prefbtn" type="button" data-pref-toggle="dismiss" data-pref-id="{esc(paper.get("id", ""))}">略过</button></div></div></article>'''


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
        days = ""
        if deadline:
            try:
                delta = (datetime.strptime(deadline, "%Y-%m-%d").date() - datetime.strptime(current_date, "%Y-%m-%d").date()).days
                days = f"data-days='{delta}'"
            except ValueError:
                days = ""
        date_text = deadline or "日期待公布"
        rows.append(f'''<a class="deadline-item" href="{esc(item.get("url", "#"))}" target="_blank" rel="noreferrer" data-deadline="{esc(deadline or "")}" {days}><span><b>{esc(item.get("name", ""))}</b><small>{esc(item.get("rank", ""))} · {esc(item.get("phase", ""))}</small></span><strong>{esc(date_text)}</strong><em data-countdown></em></a>''')
    return "".join(rows)


def progress_widget(papers: list[dict]) -> str:
    ids = ",".join(str(p.get("id", "")) for p in papers)
    return f'''<section class="progress-widget"><div class="widget-title">我的进度</div><div class="progress-top"><div class="ring" data-ring data-ids="{esc(ids)}" data-total="{len(papers)}"></div><div><div class="progress-name">今日精读进度</div><div class="progress-sub">累计已读 <b data-readcount>0</b> 篇</div><div class="streak-mini">◆ 连续追踪 <b data-streak>0</b> 天</div></div></div><div class="heat" data-heat data-weeks="16"></div><div class="heat-cap"><span>最近 16 周签到</span><span>今天 →</span></div><div class="progress-note">点击每篇卡片右侧的 ✓，进度会保存在当前浏览器。</div></section>'''


def quick_summary(papers: list[dict], config: dict) -> str:
    lead = papers[0] if papers else {}
    order = "、".join(str(p.get("title", "")).split(":")[0][:28] for p in papers[:4])
    categories = Counter(p.get("category", "GraphRAG / RAG") for p in papers)
    main_line = lead.get("quick_summary", "本期暂无主线判断。")
    judgment = "、".join(name for name, _ in categories.most_common(3))
    return f'''<section class="quick-summary"><h2>快速摘要</h2><ul><li><b>今日最值得看</b><span>{esc(main_line)}</span></li><li><b>建议精读顺序</b><span>{esc(order)}。先看方法总图，再看图构建与检索消融，最后核对端到端生成指标。</span></li><li><b>本期收录 / 核心</b><span>本期收录 {len(papers)} 篇，其中核心与重点 {sum(1 for p in papers if p.get("priority") in {"P0", "P1"})} 篇，按 {esc(config.get("update_every_days", 3))} 天的节奏更新。</span></li><li><b>主要判断</b><span>本期主要集中在 {esc(judgment)}，值得比较图结构带来的真实收益，以及图构建误差和检索成本。</span></li></ul></section>'''


def write_css() -> None:
    css = r'''
:root{--paper:#fcfbf8;--paper2:#f4f1ea;--card:#fff;--ink:#1b1a17;--soft:#49443d;--muted:#746e64;--hair:#e7e2d8;--rule:#cfc7ba;--accent:#355d86;--accent-deep:#274964;--accent-soft:#e6edf4;--gold:#a4732d;--gold-soft:#f4ead7;--alert:#a8462f;--serif:"Source Serif 4","Songti SC","Noto Serif SC",Georgia,serif;--sans:-apple-system,BlinkMacSystemFont,"Segoe UI","PingFang SC","Microsoft YaHei",sans-serif;--mono:"JetBrains Mono",Consolas,monospace;--page:min(94vw,1480px)}
*{box-sizing:border-box}html{background:var(--paper);-webkit-font-smoothing:antialiased}body{margin:0;background:var(--paper);color:var(--ink);font:18px/1.72 var(--serif)}a{color:var(--accent-deep);text-decoration:none}a:hover{text-decoration:underline;text-underline-offset:3px}img{max-width:100%;display:block}.masthead{max-width:var(--page);margin:auto;padding:30px 28px 0}.masthead-kicker,.kicker,.paper-meta,.paper-actions,.widget-title,.quick-summary h2,.stat-label,.filters,.footer,.detail-side,.section-heading a,.deadline-panel,.readbtn,.prefbtn{font-family:var(--sans)}.masthead-kicker{color:#999185;font-size:11px;letter-spacing:.13em;text-transform:uppercase;margin-bottom:5px}.masthead-row{display:flex;align-items:flex-end;justify-content:space-between;gap:16px;flex-wrap:wrap}.brand{font-size:clamp(24px,2.6vw,32px);font-weight:600;letter-spacing:-.02em}.masthead-meta{display:flex;flex-direction:column;text-align:right;color:#999185;font:11.5px/1.5 var(--sans)}.site-nav{max-width:var(--page);margin:16px auto 0;padding:0 28px;border-bottom:1px solid var(--hair);display:flex;gap:25px;align-items:center;flex-wrap:wrap;font:14px var(--sans)}.nav-link{padding:11px 0;color:var(--muted);border-bottom:2px solid transparent;margin-bottom:-1px}.nav-link.active{color:var(--ink);border-bottom-color:var(--accent)}.nav-streak{margin-left:auto;color:#8a5d24;background:var(--gold-soft);border:1px solid #e7d3ad;border-radius:30px;padding:4px 11px;font-size:12px}.nav-streak b{font-variant-numeric:tabular-nums}main{display:block}.hero-grid{display:grid;grid-template-columns:minmax(0,1fr) 340px;gap:clamp(40px,5vw,75px);align-items:start;max-width:var(--page);margin:36px auto 8px;padding:0 28px}.lead-story h1{font-size:clamp(34px,4vw,52px);line-height:1.1;letter-spacing:-.025em;margin:0 0 16px}.kicker{font-weight:600;font-size:11.5px;letter-spacing:.13em;text-transform:uppercase;color:var(--accent);margin-bottom:12px}.dek{font-size:20px;line-height:1.55;color:var(--soft);max-width:60ch;margin:0 0 22px}.hero-figure{border:1px solid var(--hair);background:var(--card);padding:22px;margin:24px 0 18px}.abstract-figure{font-size:21px;line-height:1.7;color:var(--soft);margin:0}.hero-figure figcaption{font:13px/1.6 var(--sans);color:var(--muted);padding-top:13px;border-top:1px solid var(--hair);margin-top:16px}.paper-actions{display:flex;gap:10px;flex-wrap:wrap;margin-top:15px}.paper-actions a{font-size:13px;border:1px solid var(--rule);border-radius:7px;padding:7px 13px;color:var(--ink);white-space:nowrap}.paper-actions a:first-child{background:var(--ink);border-color:var(--ink);color:var(--paper)}.issue-brief{font-family:var(--sans);position:sticky;top:18px}.progress-widget{background:var(--paper2);border:1px solid var(--hair);padding:18px 18px 14px;margin-bottom:22px}.widget-title,.quick-summary h2{color:var(--accent);font-size:11px;letter-spacing:.12em;text-transform:uppercase;font-weight:600;margin-bottom:12px}.progress-top{display:flex;align-items:center;gap:15px}.ring{width:86px;height:86px;flex:0 0 auto;border-radius:50%;display:grid;place-items:center;background:conic-gradient(var(--accent) 0deg,var(--hair) 0deg);position:relative}.ring:after{content:"";width:67px;height:67px;border-radius:50%;background:var(--paper2);position:absolute}.ring span{z-index:1;font:600 17px var(--mono)}.progress-name{font-size:15px;font-weight:600}.progress-sub,.streak-mini{font-size:12px;color:var(--muted)}.streak-mini{color:var(--gold-deep);margin-top:5px}.heat{display:grid;grid-template-columns:repeat(16,1fr);grid-template-rows:repeat(7,8px);grid-auto-flow:column;gap:3px;margin-top:19px}.heat i{background:#e4e0d7;border-radius:2px}.heat i.on1{background:#c8d6e3}.heat i.on2{background:#89a9c3}.heat i.on3{background:var(--accent)}.heat-cap{display:flex;justify-content:space-between;color:var(--muted);font-size:10px;margin-top:6px}.progress-note{font-size:11px;color:var(--muted);margin-top:12px}.quick-summary h2{margin-bottom:12px}.quick-summary ul{list-style:none;margin:0;padding:0}.quick-summary li{padding:0 0 12px;margin-bottom:12px;border-bottom:1px solid var(--hair);font-size:13px;line-height:1.55}.quick-summary b{display:block;color:var(--ink);font-size:12px;margin-bottom:3px}.quick-summary span{color:var(--soft)}.deadline-panel{border-top:1px solid var(--rule);margin-top:20px;padding-top:17px}.deadline-panel h2{color:var(--accent);font-size:11px;letter-spacing:.12em;text-transform:uppercase;margin:0 0 10px}.deadline-note{font-size:11px;color:var(--muted);margin:0 0 10px}.deadline-item{display:flex;justify-content:space-between;gap:8px;padding:10px 0;border-bottom:1px solid var(--hair);font-size:12px}.deadline-item span{display:flex;flex-direction:column}.deadline-item small{color:var(--muted);font-size:10px}.deadline-item strong{font:11px var(--mono);white-space:nowrap}.deadline-item em{display:block;color:var(--alert);font-style:normal;font-size:10px;text-align:right}.deadline-item.past strong{color:var(--muted);text-decoration:line-through}.section-block,.catalog-wrap,.timeline-wrap{max-width:var(--page);margin:0 auto;padding:0 28px}.section-heading{display:flex;justify-content:space-between;align-items:baseline;border-bottom:1px solid var(--ink);padding-bottom:8px;margin:35px 0 0}.section-heading h2{font-size:25px;margin:0}.section-heading a{font-size:12px;color:var(--accent)}.paper-list{display:flex;flex-direction:column}.paper-card{position:relative;display:grid;grid-template-columns:42px minmax(0,1fr) 82px;gap:15px;padding:22px 0;border-bottom:1px solid var(--hair);transition:opacity .2s}.paper-card.is-read{opacity:.6}.paper-card.is-dismissed{display:none}.paper-card-index{font:14px var(--mono);color:#aaa196;padding-top:3px}.paper-card-main{min-width:0}.paper-meta{display:flex;align-items:center;gap:12px;color:var(--muted);font-size:11px;line-height:1.4}.paper-meta time{margin-left:auto;font-family:var(--mono)}.priority{padding:2px 7px;border-radius:3px;font-weight:600}.priority-P0{color:#8e3522;background:#f3d8cf}.priority-P1{color:#24526b;background:#dcebf0}.priority-P2{color:#6c551f;background:#eee5ca}.priority-P3{color:#687078;background:#e5e7e7}.paper-card h3{font-size:24px;line-height:1.25;margin:7px 0 8px;overflow-wrap:anywhere}.paper-card p{color:var(--soft);margin:5px 0;font-size:16px}.paper-card p.quick{font-size:17px}.paper-card p b{color:var(--ink);font:600 11px var(--sans);letter-spacing:.05em}.card-tech{font-size:14px!important;color:var(--muted)!important}.paper-card-tools{display:flex;flex-direction:column;align-items:flex-end;gap:11px}.readbtn{border:1px solid var(--rule);background:var(--card);color:var(--muted);border-radius:50%;width:34px;height:34px;font-size:17px;cursor:pointer}.readbtn.on{background:var(--accent);border-color:var(--accent);color:white}.prefbar{display:flex;gap:4px}.prefbtn{font-size:10px;border:0;background:none;color:var(--muted);cursor:pointer;padding:3px}.prefbtn.on{color:var(--accent);font-weight:700}.stats{max-width:var(--page);margin:25px auto 4px;padding:0 28px;display:grid;grid-template-columns:repeat(3,1fr);gap:1px}.stat{background:var(--paper2);padding:15px 18px;border-top:1px solid var(--rule)}.stat strong{display:block;font-size:29px;line-height:1.1}.stat-label{display:block;color:var(--muted);font-size:11px;margin-top:4px}.topic-grid{max-width:var(--page);margin:16px auto 40px;padding:0 28px;display:grid;grid-template-columns:repeat(3,1fr);gap:14px}.topic-box{background:var(--paper2);padding:16px}.topic-box h3{font-size:17px;margin:0 0 5px}.topic-box p{font-size:13px;color:var(--soft);margin:0}.page-header{max-width:var(--page);margin:38px auto 0;padding:0 28px 22px;border-bottom:1px solid var(--rule)}.page-header h1{font-size:44px;line-height:1.1;margin:5px 0 10px}.page-header p{color:var(--soft);max-width:65ch}.filters{max-width:var(--page);margin:18px auto 0;padding:13px 28px;display:flex;gap:9px;align-items:center;flex-wrap:wrap}.filters input,.filters select{background:var(--card);border:1px solid var(--rule);padding:8px 10px;font:13px var(--sans);color:var(--ink)}.filters input{min-width:260px;flex:1}.catalog-count{color:var(--muted);font-size:12px;margin-left:auto}.detail-wrap{max-width:var(--page);margin:0 auto;padding:40px 28px 55px;display:grid;grid-template-columns:minmax(0,1fr) 290px;gap:58px}.detail h1{font-size:clamp(34px,4vw,58px);line-height:1.08;letter-spacing:-.025em;margin:7px 0 14px}.detail .meta{color:var(--muted);font-size:12px}.detail-lead{font-size:20px;color:var(--soft);border-left:4px solid var(--accent);background:var(--paper2);padding:15px 18px;margin:23px 0}.detail h2{font-size:24px;border-bottom:1px solid var(--rule);padding-bottom:6px;margin:32px 0 7px}.detail p{color:var(--soft);margin:8px 0}.detail-side{border-left:1px solid var(--rule);padding-left:24px;font-size:13px;color:var(--soft)}.detail-side dl{margin:0}.detail-side dt{color:var(--muted);margin-top:14px}.detail-side dd{margin:2px 0}.detail-side a{display:block;margin-top:17px;color:var(--accent)}.timeline-day{max-width:var(--page);margin:0 auto;padding:25px 28px;display:grid;grid-template-columns:150px minmax(0,1fr);gap:27px;border-bottom:1px solid var(--hair)}.timeline-day h2{margin:0;font-size:22px}.timeline-day ul{list-style:none;margin:0;padding:0}.timeline-day li{padding:4px 0}.timeline-day li:before{content:"•";color:var(--accent);margin-right:9px}.muted{color:var(--muted)}.footer{max-width:var(--page);margin:auto;border-top:1px solid var(--rule);padding:20px 28px 40px;display:flex;justify-content:space-between;gap:20px;flex-wrap:wrap;font-size:12px;color:var(--muted)}
@media(max-width:900px){.hero-grid{grid-template-columns:1fr}.issue-brief{position:static}.detail-wrap{grid-template-columns:1fr}.detail-side{border-left:0;border-top:1px solid var(--rule);padding:20px 0 0}.paper-card{grid-template-columns:30px minmax(0,1fr) 52px}.paper-card-tools{gap:7px}.prefbar{flex-direction:column;align-items:flex-end}.topic-grid{grid-template-columns:1fr}}
@media(max-width:620px){body{font-size:17px}.masthead,.site-nav,.hero-grid,.section-block,.stats,.topic-grid,.page-header,.filters,.detail-wrap,.timeline-day,.footer{padding-left:17px;padding-right:17px}.masthead{padding-top:20px}.masthead-meta{font-size:10px}.site-nav{gap:14px}.nav-streak{margin-left:0}.hero-grid{margin-top:27px}.lead-story h1{font-size:35px}.dek{font-size:18px}.paper-card{grid-template-columns:1fr 42px;gap:8px}.paper-card-index{display:none}.paper-card-tools{grid-column:2;grid-row:1;align-items:flex-end}.paper-meta{display:block}.paper-meta span{margin-right:8px}.paper-meta time{display:block;margin-top:4px}.paper-card h3{font-size:21px}.paper-card p.quick{font-size:16px}.stats{grid-template-columns:1fr}.page-header h1{font-size:36px}.timeline-day{display:block}.timeline-day ul{margin-top:11px}}
'''
    css += '\n.seed-mark{color:var(--gold);font-size:10px;border:1px solid #e7d3ad;border-radius:3px;padding:1px 5px}\n'
    (ROOT / "assets" / "graphrag.css").write_text(css.strip() + "\n", encoding="utf-8")


def write_js() -> None:
    js = r'''(() => {
  const readKey = 'graphrag:read:v1';
  const likeKey = 'graphrag:like:v1';
  const dismissKey = 'graphrag:dismiss:v1';
  const datesStorageKey = 'graphrag:dates:v1';
  const get = (key) => { try { return JSON.parse(localStorage.getItem(key) || '[]'); } catch (_) { return []; } };
  const put = (key, value) => { try { localStorage.setItem(key, JSON.stringify([...new Set(value)])); } catch (_) {} };
  const dateKey = (value) => `${value.getFullYear()}-${String(value.getMonth() + 1).padStart(2, '0')}-${String(value.getDate()).padStart(2, '0')}`;
  const today = dateKey(new Date());
  function updateProgress() {
    const reads = get(readKey), dates = get(datesStorageKey), likes = get(likeKey), dismissed = get(dismissKey);
    document.querySelectorAll('[data-readcount]').forEach((el) => { el.textContent = reads.length; });
    document.querySelectorAll('[data-streak]').forEach((el) => {
      let streak = 0;
      const cursor = new Date(); cursor.setHours(0, 0, 0, 0);
      while (dates.includes(dateKey(cursor))) { streak += 1; cursor.setDate(cursor.getDate() - 1); }
      el.textContent = streak;
    });
    document.querySelectorAll('[data-ring]').forEach((ring) => {
      const ids = (ring.dataset.ids || '').split(',').filter(Boolean);
      const done = ids.filter((id) => reads.includes(id)).length;
      const total = Number(ring.dataset.total || ids.length || 1);
      ring.style.background = `conic-gradient(var(--accent) ${Math.round(done / total * 360)}deg, var(--hair) 0deg)`;
      ring.innerHTML = `<span>${done}/${total}</span>`;
    });
    document.querySelectorAll('[data-pid]').forEach((card) => {
      const id = card.dataset.pid;
      card.classList.toggle('is-read', reads.includes(id));
      card.classList.toggle('is-liked', likes.includes(id));
      card.classList.toggle('is-dismissed', dismissed.includes(id));
      const readButton = card.querySelector('[data-read-toggle]');
      if (readButton) readButton.classList.toggle('on', reads.includes(id));
      card.querySelectorAll('[data-pref-toggle]').forEach((button) => {
        const set = button.dataset.prefToggle === 'like' ? likes : dismissed;
        button.classList.toggle('on', set.includes(id));
        button.setAttribute('aria-pressed', set.includes(id) ? 'true' : 'false');
      });
    });
    document.querySelectorAll('[data-heat]').forEach((heat) => {
      heat.innerHTML = '';
      const days = new Set(dates);
      for (let i = 111; i >= 0; i -= 1) {
        const d = new Date(); d.setHours(0, 0, 0, 0); d.setDate(d.getDate() - i);
        const key = dateKey(d);
        const cell = document.createElement('i');
        cell.title = key;
        if (days.has(key)) cell.className = 'on2';
        heat.appendChild(cell);
      }
    });
  }
  function countdown() {
    const now = new Date(`${today}T00:00:00`);
    document.querySelectorAll('[data-deadline]').forEach((item) => {
      const value = item.dataset.deadline, output = item.querySelector('[data-countdown]');
      if (!value || !output) return;
      const days = Math.ceil((new Date(`${value}T23:59:59`) - now) / 86400000);
      item.classList.toggle('past', days < 0);
      output.textContent = days < 0 ? '已截止' : days === 0 ? '今天截止' : `${days} 天内`;
    });
  }
  document.addEventListener('click', (event) => {
    const read = event.target.closest('[data-read-toggle]');
    if (read) {
      const id = read.dataset.readToggle, values = get(readKey);
      const next = values.includes(id) ? values.filter((x) => x !== id) : [...values, id];
      put(readKey, next);
      const dates = get(datesStorageKey); if (!dates.includes(today)) dates.push(today); put(datesStorageKey, dates);
      updateProgress(); return;
    }
    const pref = event.target.closest('[data-pref-toggle]');
    if (pref) {
      const id = pref.dataset.prefId, key = pref.dataset.prefToggle === 'like' ? likeKey : dismissKey;
      const otherKey = key === likeKey ? dismissKey : likeKey;
      const values = get(key), other = get(otherKey);
      put(key, values.includes(id) ? values.filter((x) => x !== id) : [...values, id]);
      put(otherKey, other.filter((x) => x !== id)); updateProgress();
    }
  });
  const search = document.querySelector('[data-catalog-search]');
  const category = document.querySelector('[data-catalog-category]');
  const priority = document.querySelector('[data-catalog-priority]');
  const cards = [...document.querySelectorAll('[data-catalog-card]')];
  function filter() {
    const q = (search?.value || '').toLowerCase().trim(), c = category?.value || 'all', p = priority?.value || 'all';
    let visible = 0;
    cards.forEach((card) => { const ok = (!q || card.dataset.keywords.includes(q)) && (c === 'all' || card.dataset.category === c) && (p === 'all' || card.dataset.priority === p); card.hidden = !ok; if (ok) visible += 1; });
    const count = document.querySelector('[data-catalog-count]'); if (count) count.textContent = `${visible} 篇论文`;
  }
  [search, category, priority].forEach((el) => el && el.addEventListener('input', filter));
  updateProgress(); countdown(); filter();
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
    lead = papers[0] if papers else {}
    lead_summary = lead.get("summary") or lead.get("quick_summary") or "本期暂无论文。"
    cards = "\n".join(paper_card(p, number=i + 1) for i, p in enumerate(papers))
    topic_boxes = "".join(f'<div class="topic-box"><h3>{esc(name)}</h3><p>{number} 篇论文，适合沿着本期研究路线继续阅读。</p></div>' for name, number in categories.most_common(3))
    order = "、".join(str(p.get("title", "")).split(":")[0][:30] for p in papers[:4])
    index_body = f'''<section class="hero-grid"><article class="lead-story"><div class="kicker">今日主线 · {esc(current_date)} · GraphRAG</div><h1>让图结构成为检索的上下文</h1><p class="dek">{esc(config.get("site_description", ""))} 每期从 arXiv 候选中筛出 GraphRAG、知识图谱、多跳检索和长期记忆论文，并给出可执行的阅读路径。</p><figure class="hero-figure"><p class="abstract-figure">{esc(lead.get("quick_summary", "本期暂无主线摘要。"))}</p><figcaption>主文 {esc(lead.get("title", ""))} 的编辑摘要。详情页会展开问题、方法、贡献、证据与边界。</figcaption></figure><div class="paper-actions"><a href="issues/{esc(current_date)}.html">阅读今日速递</a><a href="papers/{esc(lead.get("id", ""))}.html">打开主文页</a></div></article><aside class="issue-brief">{progress_widget(papers)}{quick_summary(papers, config)}<section class="deadline-panel"><h2>顶会截止时间</h2><p class="deadline-note">日期来自配置中的官方页面或 CCF DDL，提交前请再次核对。</p>{deadline_items(config, current_date)}</section></aside></section>
<section class="stats"><div class="stat"><strong>{len(papers)}</strong><span class="stat-label">本期收录</span></div><div class="stat"><strong>{counts.get("P0", 0) + counts.get("P1", 0)}</strong><span class="stat-label">核心与重点</span></div><div class="stat"><strong>{esc(config.get("update_every_days", 3))}</strong><span class="stat-label">天更新一次</span></div></section>
<section class="section-block"><div class="section-heading"><h2>今日推荐论文</h2><a href="pages/catalog.html">全目录 →</a></div><div class="paper-list">{cards}</div></section>
<div class="section-heading section-block"><h2>研究路线</h2><a href="pages/timeline.html">时间线 →</a></div><div class="topic-grid">{topic_boxes}</div>'''
    (ROOT / "index.html").write_text(page_shell(config, "头版", index_body), encoding="utf-8")

    issue_body = f'''<section class="page-header"><div class="kicker">{esc(current_date)} · GraphRAG research brief</div><h1>今日速递</h1><p>本期收录 {len(papers)} 篇论文。先看快速摘要，再按卡片里的阅读提示检查方法和实验边界。</p></section><section class="section-block"><div class="issue-columns"><div>{quick_summary(papers, config)}</div><div class="deadline-panel"><h2>顶会截止时间</h2>{deadline_items(config, current_date)}</div></div><div class="section-heading"><h2>论文列表</h2></div><div class="paper-list">{cards}</div></section>'''
    (ROOT / "issues" / f"{current_date}.html").write_text(page_shell(config, f"{current_date} 今日速递", issue_body), encoding="utf-8")

    categories_sorted = sorted({p.get("category", "GraphRAG / RAG") for p in papers})
    category_options = "".join(f'<option value="{esc(category)}">{esc(category)}</option>' for category in categories_sorted)
    catalog_cards = "\n".join(paper_card(p, depth=1, compact=True, number=i + 1) for i, p in enumerate(papers))
    catalog_body = f'''<section class="page-header"><div class="kicker">GraphRAG paper index</div><h1>论文目录</h1><p>搜索标题、摘要和关键词，按主题或优先级筛选。每张卡片都保留快速摘要和阅读提示。</p></section><div class="filters"><span>筛选</span><input data-catalog-search type="search" placeholder="搜索标题、摘要或关键词"><select data-catalog-category><option value="all">全部主题</option>{category_options}</select><select data-catalog-priority><option value="all">全部优先级</option><option value="P0">P0 核心</option><option value="P1">P1 重点</option><option value="P2">P2 相关</option><option value="P3">P3 延伸</option></select><span class="catalog-count" data-catalog-count></span></div><section class="section-block"><div class="paper-list">{catalog_cards}</div></section>'''
    (ROOT / "pages" / "catalog.html").write_text(page_shell(config, "论文目录", catalog_body, 1), encoding="utf-8")

    groups: dict[str, list[dict]] = defaultdict(list)
    for paper in papers:
        groups[paper.get("published", paper.get("date", current_date)) or current_date].append(paper)
    timeline = "".join(f'<section class="timeline-day"><h2>{esc(day)}</h2><ul>' + "".join(f'<li><a href="../papers/{esc(p.get("id", ""))}.html">{esc(p.get("title", ""))}</a> <span class="muted">· {esc(p.get("category", "GraphRAG"))}</span></li>' for p in items) + "</ul></section>" for day, items in sorted(groups.items(), reverse=True))
    timeline_body = f'''<section class="page-header"><div class="kicker">GraphRAG archive</div><h1>研究时间线</h1><p>按论文发布日期回看当前报告收录的研究，点击标题进入详细阅读卡。</p></section>{timeline}'''
    (ROOT / "pages" / "timeline.html").write_text(page_shell(config, "时间线", timeline_body, 1), encoding="utf-8")

    for paper in papers:
        detail = f'''<article class="detail-wrap"><div class="detail"><div class="kicker">{esc(paper.get("category", "GraphRAG / RAG"))} · {esc(paper.get("priority", "P2"))} · {esc(paper.get("published", paper.get("date", "")))}</div><h1>{esc(paper.get("title", ""))}</h1><p class="meta">arXiv:{esc(paper.get("id", ""))} · {esc(", ".join(paper.get("authors", [])[:5]))}</p><p class="detail-lead">{esc(paper.get("summary") or paper.get("quick_summary") or "暂无摘要")}</p><h2>核心问题</h2><p>{esc(paper.get("problem", "摘要没有拆出问题描述，请查看原文引言。"))}</p><h2>方法怎么做</h2><p>{esc(paper.get("method", "请结合原文方法图核对图构建和检索流程。"))}</p><h2>主要贡献</h2><p>{esc(paper.get("contribution", "请结合原文贡献列表核对。"))}</p><h2>证据和实验</h2><p>{esc(paper.get("evidence", "请查看原文实验表格、消融和成本分析。"))}</p><h2>边界与风险</h2><p>{esc(paper.get("limitations", "请核对数据集、检索预算和图构建成本。"))}</p><h2>建议阅读顺序</h2><p>{esc(paper.get("reading_order", "先看方法总图，再看消融，最后核对端到端指标。"))}</p><div class="paper-actions"><a href="{esc(paper.get("url", "#"))}">打开 arXiv 原文</a><a href="../issues/{esc(current_date)}.html">返回今日速递</a></div></div><aside class="detail-side"><dl><dt>快速摘要</dt><dd>{esc(paper.get("quick_summary", ""))}</dd><dt>优先级</dt><dd>{esc(paper.get("priority", "P2"))} · {priority_label(paper.get("priority", "P2"))}</dd><dt>主题</dt><dd>{esc(paper.get("category", "GraphRAG / RAG"))}</dd><dt>发布日期</dt><dd>{esc(paper.get("published", paper.get("date", "")))}</dd><dt>关键词</dt><dd>{esc(", ".join(paper.get("keywords", [])) or "GraphRAG")}</dd></dl><a href="../pages/catalog.html">返回论文目录 →</a></aside></article>'''
        (ROOT / "papers" / f"{paper.get('id', '')}.html").write_text(page_shell(config, paper.get("title", "论文"), detail, 1), encoding="utf-8")


def main() -> None:
    parser = argparse.ArgumentParser(description="Build the GraphRAG research digest site.")
    parser.add_argument("--config", type=Path, default=DEFAULT_CONFIG)
    parser.add_argument("--reports", type=Path, default=DEFAULT_REPORTS)
    args = parser.parse_args()
    config = load_config(args.config)
    current, papers = load_papers(args.reports, config)
    write_site(config, current, papers)
    print(f"built GraphRAG site at {ROOT} with {len(papers)} papers for {current}")


if __name__ == "__main__":
    main()
