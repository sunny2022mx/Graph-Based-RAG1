"""Build and validate a digest. Publish only files derived from dated GraphRAG reports."""
from __future__ import annotations

import argparse
import posixpath
import shutil
import subprocess
import sys
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urlsplit

from build_graphrag_site import DEFAULT_CONFIG, DEFAULT_REPORTS, ROOT, archive, load_json, write_site

SITE = ROOT / "_site"
FIXED_FILES = {
    ".nojekyll", "assets/graphrag.css", "assets/graphrag.js", "index.html", "data/papers.json",
    "pages/catalog.html", "pages/dblp.html", "pages/timeline.html",
}


def site_files(issues: dict) -> set[str]:
    files = FIXED_FILES.copy()
    for day, papers in issues.items():
        files.add(f"issues/{day}.html")
        files.update(f'papers/{p["id"]}.html' for p in papers)
    return files


class LinkCheck(HTMLParser):
    def __init__(self, filename: str, files: set[str]):
        super().__init__()
        self.filename = filename
        self.files = files

    def handle_starttag(self, tag, attrs):
        for name, value in attrs:
            if name not in {"href", "src"} or not value:
                continue
            url = urlsplit(value)
            if url.scheme == "https" or value.startswith("#"):
                continue
            target = posixpath.normpath(posixpath.join(posixpath.dirname(self.filename), url.path))
            if url.scheme or url.netloc or target not in self.files:
                raise ValueError(f"{self.filename}: broken link {value}")


def prepare_site(files: set[str], destination: Path = SITE) -> None:
    # Never copy a whole directory from the mixed local checkout into Pages.
    if destination.is_symlink():
        raise ValueError(f"Unexpected symlink: {destination}")
    for path in destination.rglob("*"):
        if path.is_symlink() or (path.is_file() and path.relative_to(destination).as_posix() not in files):
            raise ValueError(f"Unexpected file in publish directory: {path}")
    for name in sorted(files):
        source = ROOT / name
        if source.is_symlink() or not source.is_file():
            raise ValueError(f"Missing or invalid site file: {name}")
        if name.endswith(".html"):
            content = source.read_text(encoding="utf-8")
            if "GraphRAG" not in content or "Visual SSL Digest" in content:
                raise ValueError(f"Unexpected digest page: {name}")
            check = LinkCheck(name, files)
            check.feed(content)
            check.close()
        target = destination / name
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(source, target)
    print(f"Validated all internal links and prepared {len(files)} files for Pages.")


def git_publish(issues: dict, files: set[str]) -> None:
    # Source code and settings are committed separately by the maintainer.
    generated = files - {".nojekyll", "assets/graphrag.css", "assets/graphrag.js"}
    generated.update({"reports/dblp.json", "reports/latest.md", "reports/latest.json"})
    for day in issues:
        generated.update({f"reports/{day}.md", f"reports/{day}.json"})
    pending = subprocess.check_output(["git", "diff", "--cached", "--name-only", "-z"], cwd=ROOT)
    if pending:
        raise ValueError("There are already staged changes. Keep them separate from the daily update.")
    paths = sorted(generated)
    for offset in range(0, len(paths), 150):
        subprocess.run(["git", "add", "-f", "--", *paths[offset:offset + 150]], cwd=ROOT, check=True)
    diff = subprocess.run(["git", "diff", "--cached", "--quiet"], cwd=ROOT)
    if diff.returncode == 0:
        print("No digest changes to commit.")
        return
    if diff.returncode != 1:
        diff.check_returncode()
    subprocess.run(["git", "commit", "-m", f"Update GraphRAG digest {next(iter(issues))}"], cwd=ROOT, check=True)
    subprocess.run(["git", "push", "origin", "HEAD:main"], cwd=ROOT, check=True)


def main() -> None:
    parser = argparse.ArgumentParser(description="Fetch DBLP and arXiv papers, build and validate Pages.")
    parser.add_argument("--config", type=Path, default=DEFAULT_CONFIG)
    parser.add_argument("--date", help="Report date in YYYY-MM-DD format.")
    parser.add_argument("--skip-fetch", "--offline", action="store_true", help="Rebuild from saved reports.")
    parser.add_argument("--push", action="store_true", help="Commit and push generated digest files to main.")
    args = parser.parse_args()
    if not args.skip_fetch:
        command = [sys.executable, str(ROOT / "scripts/fetch_graphrag_report.py"),
                   "--config", str(args.config), "--output-dir", str(DEFAULT_REPORTS)]
        if args.date:
            command.extend(["--date", args.date])
        subprocess.run(command, cwd=ROOT, check=True)
    write_site(load_json(args.config), DEFAULT_REPORTS)
    issues = archive(DEFAULT_REPORTS)
    files = site_files(issues)
    prepare_site(files)
    if args.push:
        git_publish(issues, files)


if __name__ == "__main__":
    main()
