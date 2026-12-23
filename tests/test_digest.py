import io
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import dblp_source as dblp
import fetch_graphrag_report as fetch
import publish_graphrag_site as publish
from build_graphrag_site import archive, dblp_page, detail_page

DAY = "2026-12-22"
OLD = "2026-12-21"


def binding(path, venue, title="GraphRAG: Example."):
    values = dict(paper="https://dblp.org/rec/" + path, title=title, year="2026",
                  venue=venue, author="Lin Chen 0001", n="1")
    return {key: {"value": value} for key, value in values.items()}


class DigestTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.folder = Path(temp.name)
        self.config = {"dblp_query": "GraphRAG。", "queries": [], "dblp_picks": 1,
                       "max_papers_per_report": 2, "relevance_threshold": 1,
                       "include_keywords": {"graphrag": 8}}
        self.preprint = binding("journals/corr/abs-2601-12345", "CoRR")
        self.conference = binding("conf/acl/Example26", "ACL", "GraphRAG Example")
        with patch.object(dblp, "query_page", return_value=[self.preprint]):
            self.index = dblp.fetch_index("GraphRAG", OLD, {})
        (self.folder / "dblp.json").write_text(json.dumps(self.index), encoding="utf-8")

    def test_versions_and_change_date(self):
        rows = [self.preprint, self.conference, binding("data/item", "Data")]
        with patch.object(dblp, "query_page", return_value=rows):
            index = dblp.fetch_index("GraphRAG", DAY, self.index)
        self.assertEqual((index["records"], index["publications"]), (3, 2))
        paper, = index["papers"]
        self.assertEqual((paper["arxiv_id"], paper["venue"]), ("2601.12345", "ACL"))
        self.assertEqual((paper["first_seen"], paper["updated_on"]), (OLD, DAY))
        self.assertEqual(paper["authors"], ["Lin Chen"])
        self.assertIn('https://dblp.org/search?q=GraphRAG', dblp_page(index, []))

    def test_new_papers_first_and_title_deduplication(self):
        def paper(ident, title, **kwargs):
            return dict(id=ident, title=title, **kwargs)
        older = paper("1", "Earlier work", dblp={})
        current = paper("2", "GraphRAG: New", dblp={})
        duplicate = paper("3", "GraphRAG New.")
        recent = paper("4", "Recent")
        seed = paper("5", "Foundation")
        chosen = fetch.choose([older, current, duplicate, recent], [seed], 3, 1, {"1"}, set())
        self.assertEqual(chosen, [current, recent, seed])

    def test_daily_focus_prefills_slots_and_keeps_seeds(self):
        def paper(ident, title):
            return dict(id=ident, title=title)
        focused = paper("1", "Focused AAAI paper")
        other = paper("2", "Other paper")
        seed = paper("3", "Foundation")
        chosen = fetch.choose([other, focused], [seed], 3, 1, set(), set(), ["1"])
        self.assertEqual(chosen, [focused, other, seed])
        self.assertEqual(fetch.focus_ids({"daily_focus": {DAY: ["1"]}}, DAY), ["1"])
        self.assertEqual(fetch.focus_ids({}, DAY), [])

    def test_venue_note_is_rendered(self):
        row = dict(id="2601.12345", title="GraphRAG Example", published=OLD, authors=[],
                   url="https://arxiv.org/abs/2601.12345", abstract="First. Second.",
                   category="多跳证据检索", priority="P1", summary="Short", quick_summary="Short",
                   venue_note="AAAI 2027 已录用")
        self.assertIn("AAAI 2027 已录用", detail_page(row, DAY))

    def test_dblp_cache_and_author_abstract(self):
        row = dict(id="2601.12345", title="GraphRAG Example", published=OLD, authors=[],
                   url="https://arxiv.org/abs/2601.12345", abstract="First. Second. Third. Fourth. Fifth.")
        with patch.object(sys, "stderr", io.StringIO()), \
             patch.object(fetch, "fetch_index", side_effect=TimeoutError()), \
             patch.object(fetch, "query_arxiv", return_value=[row]):
            items, index = fetch.collect(self.config, self.folder, DAY)
        self.assertEqual(index["checked"], OLD)
        self.assertEqual(items[0]["dblp"]["arxiv_id"], row["id"])
        self.assertTrue(items[0]["excerpt"])
        self.assertIn(row["abstract"], detail_page(items[0], DAY))
        self.assertNotIn("方法怎么做", detail_page(items[0], DAY))

    def test_arxiv_outage_updates_library_without_overwriting_digest(self):
        prior = self.folder / "latest.json"
        prior.write_text('[{"id":"old"}]', encoding="utf-8")
        config = self.folder / "config.json"
        config.write_text(json.dumps(self.config), encoding="utf-8")
        with patch.object(sys, "stdout", io.StringIO()), patch.object(sys, "stderr", io.StringIO()), \
             patch.object(dblp, "query_page", return_value=[self.preprint, self.conference]), \
             patch.object(fetch, "query_arxiv", side_effect=TimeoutError()), \
             patch.object(sys, "argv", ["fetch", "--config", str(config), "--date", DAY,
                                        "--output-dir", str(self.folder)]):
            fetch.main()
        self.assertEqual(fetch.read_json(prior, [])[0]["id"], "old")
        self.assertEqual(fetch.read_json(self.folder / "dblp.json", {})["checked"], DAY)
        self.assertFalse((self.folder / f"{DAY}.json").exists())

    def test_publish_manifest_and_bad_links(self):
        reports = {DAY: [{"id": "2601.12345"}]}
        files = publish.site_files(reports)
        self.assertIn("papers/2601.12345.html", files)
        self.assertNotIn("papers/0000.00000.html", files)
        self.assertNotIn(".gitignore", files)
        checker = publish.LinkCheck(f"issues/{DAY}.html", files)
        checker.feed('<a href="../papers/2601.12345.html">Paper</a>')
        with self.assertRaises(ValueError):
            checker.feed('<a href="papers/2601.12345.html">Broken</a>')
        (self.folder / f"{DAY}.json").write_text('[{"id":"../legacy"}]', encoding="utf-8")
        with self.assertRaises(ValueError):
            archive(self.folder)


if __name__ == "__main__":
    unittest.main()
