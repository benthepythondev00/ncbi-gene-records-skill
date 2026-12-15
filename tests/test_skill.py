"""Offline tests for the NCBI Gene Records agent skill package."""
from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SKILL_DIR = ROOT / "skills" / "ncbi-gene-records"
SKILL_MD = SKILL_DIR / "SKILL.md"
SCRIPT = SKILL_DIR / "scripts" / "query_ncbi_gene.py"
ACTOR_URL = "https://apify.com/benthepythondev/ncbi-gene-records-scraper"

sys.path.insert(0, str(SKILL_DIR / "scripts"))
import query_ncbi_gene as q  # noqa: E402


class FrontmatterTests(unittest.TestCase):
    def setUp(self):
        self.text = SKILL_MD.read_text(encoding="utf-8")
        m = re.match(r"^---\n(.*?)\n---\n(.*)$", self.text, re.S)
        self.assertIsNotNone(m, "SKILL.md must start with YAML frontmatter")
        self.meta = {}
        for line in m.group(1).splitlines():
            key, _, value = line.partition(":")
            self.meta[key.strip()] = value.strip()
        self.body = m.group(2)

    def test_name_format(self):
        self.assertEqual(self.meta.get("name"), "ncbi-gene-records")
        self.assertRegex(self.meta["name"], r"^[a-z0-9]+(-[a-z0-9]+)*$")
        self.assertLessEqual(len(self.meta["name"]), 64)

    def test_description(self):
        desc = self.meta.get("description", "")
        self.assertTrue(20 <= len(desc) <= 1024, len(desc))
        for word in ("NCBI Gene", "gene ID", "E-utilities"):
            self.assertIn(word.lower(), desc.lower())

    def test_progressive_disclosure(self):
        self.assertLess(len(self.text.splitlines()), 220)
        self.assertIn("references/actor-inputs.md", self.body)
        self.assertIn("examples/real-sample-output.json", self.body)

    def test_public_prose_hygiene(self):
        for path in [
            SKILL_MD, ROOT / "README.md", ROOT / "llms.txt",
            SKILL_DIR / "references" / "actor-inputs.md",
            SKILL_DIR / "references" / "output-fields.md",
            SKILL_DIR / "references" / "ncbi-query-syntax.md",
        ]:
            text = path.read_text(encoding="utf-8")
            self.assertNotIn("\u2014", text, f"em dash in {path.name}")
            self.assertNotIn("\u2013", text, f"en dash in {path.name}")
            self.assertNotIn("github.io", text)
            self.assertNotIn("stripe.com", text)
            self.assertNotIn("gumroad", text)
            self.assertNotIn("rapidapi", text.lower())

    def test_attribution_and_cost(self):
        self.assertIn(ACTOR_URL, self.text)
        self.assertIn("0.0025", self.text)
        self.assertIn("maxTotalChargeUsd", self.text)


class ScriptTests(unittest.TestCase):
    def args(self, **over):
        base = dict(
            query="BRCA1[gene] AND human[organism]", max_results=10,
            max_charge_usd=None, enrich=False, timeout=300, token=None,
            dry_run=True, output=None,
        )
        base.update(over)
        return argparse.Namespace(**base)

    def test_payload_and_validation(self):
        payload = q.build_payload(self.args(query="  BRCA1[gene]  "))
        self.assertEqual(payload, {"query": "BRCA1[gene]", "maxResults": 10})
        with self.assertRaises(ValueError):
            q.build_payload(self.args(query="   "))
        with self.assertRaises(ValueError):
            q.build_payload(self.args(max_results=0))
        with self.assertRaises(ValueError):
            q.build_payload(self.args(max_results=1001))
        with self.assertRaises(ValueError):
            q.build_payload(self.args(query="x" * 2001))

    def test_cost_cap(self):
        payload = {"maxResults": 10}
        self.assertEqual(q.cost_cap(payload, None), 0.02505)
        self.assertEqual(q.cost_cap({"maxResults": 1}, None), 0.00255)
        self.assertEqual(q.cost_cap(payload, 0.25), 0.25)
        with self.assertRaises(ValueError):
            q.cost_cap(payload, 0)

    def test_dry_run_cli_and_enrich(self):
        proc = subprocess.run(
            [sys.executable, str(SCRIPT), "--query", "BRCA1[gene] AND human[organism]",
             "--max-results", "5", "--dry-run"],
            capture_output=True, text=True, check=True,
        )
        out = json.loads(proc.stdout)
        self.assertTrue(out["dry_run"])
        self.assertEqual(out["body"], {"query": "BRCA1[gene] AND human[organism]", "maxResults": 5})
        self.assertEqual(out["max_total_charge_usd"], 0.01255)
        self.assertEqual(out["estimated_cost_usd"], 0.01255)
        self.assertFalse(out["enrich"])
        self.assertNotIn("APIFY_TOKEN=", proc.stdout)
        self.assertNotIn("Bearer ey", proc.stdout)

        proc = subprocess.run(
            [sys.executable, str(SCRIPT), "--query", "TP53[gene]", "--max-results", "3",
             "--enrich", "--dry-run"],
            capture_output=True, text=True, check=True,
        )
        out = json.loads(proc.stdout)
        self.assertTrue(out["enrich"])
        self.assertIn("esummary.fcgi", out["enrich_url_template"])

    def test_missing_query_exits_2(self):
        proc = subprocess.run(
            [sys.executable, str(SCRIPT), "--max-results", "5", "--dry-run"],
            capture_output=True, text=True,
        )
        self.assertEqual(proc.returncode, 2)
        self.assertIn("required", proc.stderr)

    def test_enrich_merge_and_fallback(self):
        rows = [{"gene_id": "672", "query": "BRCA1[gene]", "record_url": "https://www.ncbi.nlm.nih.gov/gene/672",
                 "source": "NCBI Gene", "scraped_at": "2026-12-15T00:00:00+00:00"}]
        fixture = {
            "result": {
                "672": {
                    "name": "BRCA1",
                    "description": "BRCA1 DNA repair associated",
                    "organism": {"scientificname": "Homo sapiens"},
                    "chromosome": "17",
                    "maplocation": "17q21.31",
                    "otheraliases": "BRCAI, BRCC1, FANCS",
                }
            }
        }
        seen = {}

        def fake_fetch(url):
            seen["url"] = url
            self.assertIn("id=672", url)
            return fixture

        enriched = q.enrich_rows(rows, fetch=fake_fetch)
        row = enriched[0]
        self.assertEqual(row["symbol"], "BRCA1")
        self.assertEqual(row["organism"], "Homo sapiens")
        self.assertEqual(row["map_location"], "17q21.31")
        self.assertEqual(row["aliases"], ["BRCAI", "BRCC1", "FANCS"])
        self.assertEqual(row["gene_id"], "672")

        def failing_fetch(url):
            raise OSError("offline")

        self.assertEqual(q.enrich_rows(rows, fetch=failing_fetch), rows)


class ContentTests(unittest.TestCase):
    def test_snapshot_matches_actor(self):
        snap = json.loads((ROOT / "data" / "actor.json").read_text(encoding="utf-8"))
        self.assertEqual(snap["actor"], "benthepythondev/ncbi-gene-records-scraper")
        self.assertEqual(snap["actor_id"], "vNdudrDw6jDarf09x")
        self.assertEqual(snap["store_url"], ACTOR_URL)
        self.assertEqual(snap["mcp_url"], "https://mcp.apify.com/?tools=benthepythondev/ncbi-gene-records-scraper")
        prices = [e["price_usd"] for e in snap["pricing_events"]]
        self.assertIn(0.0025, prices)
        self.assertIn(0.00005, prices)

    def test_sample_output_contract(self):
        row = json.loads((SKILL_DIR / "examples" / "real-sample-output.json").read_text(encoding="utf-8"))
        for key in ("gene_id", "query", "record_url", "source", "scraped_at"):
            self.assertIn(key, row)
        self.assertEqual(row["gene_id"], "672")
        self.assertEqual(row["record_url"], "https://www.ncbi.nlm.nih.gov/gene/672")
        self.assertEqual(row["source"], "NCBI Gene")

    def test_example_input_keys(self):
        payload = json.loads((SKILL_DIR / "examples" / "input-brca1.json").read_text(encoding="utf-8"))
        self.assertEqual(payload, {"query": "BRCA1[gene] AND human[organism]", "maxResults": 3})

    def test_llms_and_readme_links(self):
        readme = (ROOT / "README.md").read_text(encoding="utf-8")
        llms = (ROOT / "llms.txt").read_text(encoding="utf-8")
        for text in (readme, llms):
            self.assertIn(ACTOR_URL, text)
            self.assertIn("skills/ncbi-gene-records/SKILL.md", text)
        self.assertIn("npx skills add benthepythondev00/ncbi-gene-records-skill", readme)
        self.assertIn("benthepythondev", llms)


if __name__ == "__main__":
    unittest.main()
