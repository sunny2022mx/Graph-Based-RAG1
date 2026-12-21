from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
CONFIG = ROOT / "config" / "graphrag_topic.json"
REPORTS = ROOT / "reports"
FETCHER = ROOT / "scripts" / "fetch_graphrag_report.py"
BUILDER = ROOT / "scripts" / "build_graphrag_site.py"


def run(command: list[str]) -> None:
    print("+ " + " ".join(command))
    subprocess.run(command, cwd=ROOT, check=True)


def git_publish(message: str) -> None:
    if not (ROOT / ".git").exists():
        print("skip git commit: this folder is not a Git checkout")
        return
    status = subprocess.run(["git", "status", "--porcelain"], cwd=ROOT, text=True, capture_output=True, check=True)
    if not status.stdout.strip():
        print("no site changes to commit")
        return
    # Stage the GraphRAG site explicitly. Legacy Visual SSL files are kept in
    # the local copied folder but are ignored by .gitignore and never staged.
    tracked_roots = [
        ".github",
        ".gitignore",
        ".nojekyll",
        "README.md",
        "assets/graphrag.css",
        "assets/graphrag.js",
        "config",
        "data/papers.json",
        "index.html",
        "pages",
        "reports",
        "scripts/build_graphrag_site.py",
        "scripts/fetch_graphrag_report.py",
        "scripts/publish_graphrag_site.py",
        "scripts/update_graphrag.ps1",
    ]
    run(["git", "add", "-A", "--", *tracked_roots])
    paper_data = json.loads((ROOT / "data" / "papers.json").read_text(encoding="utf-8"))
    dated_issues = sorted((ROOT / "issues").glob("20??-??-??.html"))
    force_paths = [str(path.relative_to(ROOT)) for path in dated_issues[-1:]]
    force_paths.extend(f"papers/{paper['id']}.html" for paper in paper_data)
    if force_paths:
        run(["git", "add", "-f", "--", *force_paths])
    run(["git", "commit", "-m", message])


def main() -> None:
    parser = argparse.ArgumentParser(description="Fetch and publish the GraphRAG digest.")
    parser.add_argument("--config", type=Path, default=CONFIG)
    parser.add_argument("--date", help="Report date in YYYY-MM-DD format.")
    parser.add_argument("--offline", action="store_true", help="Use seed papers instead of querying arXiv.")
    parser.add_argument("--skip-fetch", action="store_true", help="Build from reports/latest.md already on disk.")
    parser.add_argument("--push", action="store_true", help="Push the commit to the configured Git remote.")
    args = parser.parse_args()

    if not args.skip_fetch:
        command = [sys.executable, str(FETCHER), "--config", str(args.config), "--output-dir", str(REPORTS)]
        if args.date:
            command.extend(["--date", args.date])
        if args.offline:
            command.append("--offline")
        run(command)
    run([sys.executable, str(BUILDER), "--config", str(args.config), "--reports", str(REPORTS)])
    git_publish(f"update GraphRAG digest {args.date or 'latest'}")
    if args.push and (ROOT / ".git").exists():
        run(["git", "push"])


if __name__ == "__main__":
    main()
