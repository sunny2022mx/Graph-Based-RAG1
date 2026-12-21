"""Fetch bibliographic metadata from the public dblp knowledge graph."""
from __future__ import annotations

import json
import re
import time
import unicodedata
import urllib.parse
import urllib.request
from collections import defaultdict
from urllib.error import URLError

ENDPOINT = "https://sparql.dblp.org/sparql"
USER_AGENT = "GraphRAG-Digest/3.0 (+https://github.com/sunny2022mx/Graph-Based-RAG1)"
PAGE_SIZE = 1000


def title_key(title: str) -> str:
    text = unicodedata.normalize("NFKC", title).casefold().replace(r"\&", "&")
    return re.sub(r"[\W_]+", "", text)


def search_url(query: str) -> str:
    return "https://dblp.org/search?" + urllib.parse.urlencode({"q": query})


def query_page(term: str, offset: int) -> list[dict]:
    # Page the publications before joining signatures so all authors stay together.
    query = f"""PREFIX dblp: <https://dblp.org/rdf/schema#>
SELECT ?paper ?title ?year ?venue ?doi ?author ?n WHERE {{
  {{ SELECT ?paper ?title ?year WHERE {{
      ?paper dblp:title ?title ; dblp:yearOfPublication ?year .
      FILTER(CONTAINS(LCASE(STR(?title)), {json.dumps(term.casefold())}))
    }} ORDER BY DESC(?year) ?paper LIMIT {PAGE_SIZE} OFFSET {offset} }}
  OPTIONAL {{ ?paper dblp:publishedIn ?venue }}
  OPTIONAL {{ ?paper dblp:doi ?doi }}
  OPTIONAL {{ ?paper dblp:hasSignature ?sig . ?sig dblp:signatureDblpName ?author ; dblp:signatureOrdinal ?n }}
}}"""
    url = ENDPOINT + "?" + urllib.parse.urlencode({"query": query, "format": "json"})
    request = urllib.request.Request(url, headers={
        "User-Agent": USER_AGENT, "Accept": "application/sparql-results+json"
    })
    for attempt in range(3):
        try:
            with urllib.request.urlopen(request, timeout=90) as response:
                return json.load(response)["results"]["bindings"]
        except (URLError, TimeoutError, ConnectionError, ValueError, KeyError):
            if attempt == 2:
                raise
            time.sleep(5 * (attempt + 1))


def records(bindings: list[dict]) -> list[dict]:
    entries = {}
    authors = defaultdict(dict)
    for row in bindings:
        fields = {key: val["value"] for key, val in row.items()}
        url = fields["paper"]
        if not url.startswith(("https://dblp.org/rec/conf/", "https://dblp.org/rec/journals/")):
            continue
        entry = entries.setdefault(url, {
            "url": url, "title": fields["title"].removesuffix("."),
            "year": fields["year"], "venue": fields.get("venue", ""),
        })
        if "author" in fields:
            authors[url][int(fields["n"])] = re.sub(r" \d{4}$", "", fields["author"])
        if fields.get("doi", "").startswith("https://doi.org/"):
            entry["doi"] = fields["doi"]
        arxiv = re.search(r"/journals/corr/abs-(\d{4})-(\d{4,5})$", url)
        if arxiv:
            entry["arxiv_id"] = ".".join(arxiv.groups())
    for url, entry in entries.items():
        entry["authors"] = [name for _, name in sorted(authors[url].items())]
    return list(entries.values())


def merge_versions(entries: list[dict]) -> list[dict]:
    groups = defaultdict(list)
    for entry in entries:
        groups[title_key(entry["title"])].append(entry)
    result = []
    for group in groups.values():
        # Prefer the conference/journal record. Keep the e-print identifier
        # for abstract lookup, deduplication and persistent reading progress.
        group.sort(key=lambda x: ("arxiv_id" in x, -int(x["year"]), x["url"]))
        item = group[0].copy()
        for other in group[1:]:
            if "arxiv_id" in other:
                item["arxiv_id"] = other["arxiv_id"]
        result.append(item)
    return sorted(result, key=lambda x: (-int(x["year"]), x["venue"], x["title"]))


def fetch_index(term: str, day: str, previous: dict) -> dict:
    entries = []
    count = offset = 0
    while True:
        rows = query_page(term, offset)
        size = len({x["paper"]["value"] for x in rows})
        count += size
        entries.extend(records(rows))
        if size < PAGE_SIZE:
            break
        offset += PAGE_SIZE
        time.sleep(3)
    if not entries:
        raise ValueError("No DBLP publications returned")
    known = {title_key(x["title"]): x for x in previous.get("papers", [])}
    papers = merge_versions(entries)
    for item in papers:
        old = known.get(title_key(item["title"]))
        item["first_seen"] = old["first_seen"] if old else day
        if old and old["url"] != item["url"]:
            item["updated_on"] = day
        elif old and "updated_on" in old:
            item["updated_on"] = old["updated_on"]
    return {"query": term, "checked": day, "records": count,
            "publications": len(entries), "papers": papers}
