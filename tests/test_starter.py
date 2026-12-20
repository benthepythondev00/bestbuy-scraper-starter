import csv
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "python"))

import fetch_bestbuy  # noqa: E402

SAMPLE_ROWS = json.loads((ROOT / "examples" / "sample-output.json").read_text(encoding="utf-8"))
SAMPLE_ROW = SAMPLE_ROWS[0]
MONITOR_ROW = dict(
    SAMPLE_ROW,
    change_type="price_changed",
    previous_price=699,
    previous_original_price=699,
    price_change_amount=-50,
    price_change_percent=-7.15,
)


def resolve_dot_path(payload, path: str):
    cur = payload
    for part in path.split("."):
        if part.isdigit():
            cur = cur[int(part)]
        else:
            cur = cur[part]
    return cur


class StarterRepoTests(unittest.TestCase):
    def test_python_standby_request_clamps_and_sets_query(self) -> None:
        method, url, body = fetch_bestbuy.build_standby_request(
            mode="search",
            search_query="laptop",
            brands=["Lenovo", "Dell"],
            min_price=500,
            max_price=1000,
            min_rating=4.5,
            open_box_only=True,
            sort_by="priceLow",
            max_products=99,
            include_specifications=True,
        )
        self.assertEqual(method, "GET")
        self.assertIsNone(body)
        self.assertIn("maxProducts=20", url)
        self.assertIn("brands=Lenovo%2CDell", url)
        self.assertIn("maxPrice=1000", url)
        self.assertIn("minRating=4.5", url)
        self.assertIn("openBoxOnly=true", url)
        self.assertIn("includeSpecifications=true", url)

    def test_python_standby_direct_urls_request(self) -> None:
        method, url, body = fetch_bestbuy.build_standby_request(
            mode="direct",
            product_urls=[
                "https://www.bestbuy.com/site/example/6615874.p",
                "https://www.bestbuy.com/site/example/6615875.p",
            ],
        )
        self.assertEqual(method, "GET")
        self.assertIsNone(body)
        self.assertIn("mode=direct_urls", url)
        self.assertIn("productUrls=https%3A%2F%2Fwww.bestbuy.com%2Fsite%2Fexample%2F6615874.p%3Bhttps", url)

    def test_python_batch_monitor_request_sets_changes_and_seed(self) -> None:
        method, url, body = fetch_bestbuy.build_batch_request(
            mode="search",
            search_query="laptop",
            brands=["Lenovo"],
            min_price=400,
            max_price=1500,
            sort_by="priceLow",
            max_products=1500,
            only_changes=True,
            monitor_id="laptop-watch",
            first_run_mode="seedOnly",
            max_charge=0.35,
        )
        self.assertEqual(method, "POST")
        self.assertIn("maxTotalChargeUsd=0.3500", url)
        self.assertEqual(body["maxProducts"], 1000)
        self.assertTrue(body["onlyChanges"])
        self.assertEqual(body["monitorId"], "laptop-watch")
        self.assertEqual(body["firstRunMode"], "seedOnly")
        self.assertNotIn("resetState", body)

    def test_python_rejects_bad_rating_and_missing_direct_urls(self) -> None:
        with self.assertRaises(ValueError):
            fetch_bestbuy.build_standby_request(mode="search", min_rating=7)
        with self.assertRaises(ValueError):
            fetch_bestbuy.build_batch_request(mode="direct", product_urls=[])

    def test_csv_writer_handles_real_and_monitor_rows(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "rows.csv"
            fetch_bestbuy.write_csv([SAMPLE_ROW, MONITOR_ROW], str(path))
            with path.open(encoding="utf-8") as fh:
                rows = list(csv.DictReader(fh))
        self.assertEqual(len(rows), 2)
        self.assertEqual(rows[0]["skuId"], "6615874")
        self.assertEqual(rows[0]["price"], "649")
        self.assertEqual(rows[1]["change_type"], "price_changed")
        self.assertEqual(rows[1]["price_change_amount"], "-50")

    def test_clay_enrichment_template_paths_resolve_against_real_row(self) -> None:
        raw = (ROOT / "clay" / "bestbuy-clay-enrichment.json").read_text(encoding="utf-8")
        self.assertNotIn("apify_api_", raw.casefold())
        self.assertNotIn("listingrail", raw.casefold())
        tpl = json.loads(raw)
        self.assertEqual(tpl["actor"], "benthepythondev/bestbuy-scraper")
        for key, preset in tpl["templates"].items():
            for fp in preset["fieldPaths"]:
                _ = resolve_dot_path([SAMPLE_ROW], fp)
        self.assertEqual(tpl["templates"]["standbyProductSearch"]["method"], "GET")
        self.assertEqual(tpl["templates"]["directProductUrlEnrichment"]["method"], "POST")

    def test_n8n_workflow_payload_and_digest_code(self) -> None:
        wf = json.loads((ROOT / "n8n" / "bestbuy-price-watch.json").read_text(encoding="utf-8"))
        node_names = {node["name"] for node in wf["nodes"]}
        for source, targets in wf["connections"].items():
            self.assertIn(source, node_names)
            for group in targets.values():
                for links in group:
                    for link in links:
                        self.assertIn(link["node"], node_names)
        http = next(n for n in wf["nodes"] if n["name"] == "Run Best Buy Scraper")
        self.assertIn("benthepythondev~bestbuy-scraper/run-sync-get-dataset-items", http["parameters"]["url"])
        body = json.loads(http["parameters"]["body"])
        self.assertTrue(body["onlyChanges"])
        self.assertEqual(body["monitorId"], "bestbuy-laptop-price-watch")
        self.assertEqual(body["firstRunMode"], "seedOnly")

        code = next(n for n in wf["nodes"] if n["name"] == "Build price watch digest")["parameters"]["jsCode"]
        script = (
            "import fs from 'node:fs';"
            "const code = process.argv[1];"
            "const row = JSON.parse(fs.readFileSync('examples/sample-output.json','utf8'))[0];"
            "const monitor = { ...row, change_type: 'price_changed', previous_price: 699, price_change_amount: -50, price_change_percent: -7.15 };"
            "const fn = new Function('$input', code);"
            "const ok = fn({ all: () => [{ json: [monitor] }] });"
            "if (ok.length !== 1 || ok[0].json.dropCount !== 1) throw new Error('bad digest');"
            "if (!ok[0].json.digest.includes('price drop')) throw new Error('missing price drop label');"
            "const empty = fn({ all: () => [{ json: [] }] });"
            "if (empty.length !== 0) throw new Error('empty run should stop');"
        )
        proc = subprocess.run(
            ["node", "--input-type=module", "-e", script, code], cwd=ROOT, capture_output=True, text=True
        )
        self.assertEqual(proc.returncode, 0, proc.stderr or proc.stdout)

    def test_node_starter_builder_and_dry_run(self) -> None:
        node_script = (
            "import assert from 'node:assert/strict';"
            "import { buildRequest, parseArgs } from './node/fetch_bestbuy.mjs';"
            "const s = buildRequest(parseArgs(['--query','laptop','--brands','Lenovo,Dell','--max-products','99','--open-box-only']));"
            "assert.equal(s.method, 'GET');"
            "assert.ok(s.url.includes('maxProducts=20'));"
            "assert.ok(s.url.includes('brands=Lenovo%2CDell'));"
            "assert.ok(s.url.includes('openBoxOnly=true'));"
            "const m = buildRequest(parseArgs(['--transport','batch','--query','laptop','--only-changes','--monitor-id','laptop-watch','--first-run','seedOnly']));"
            "assert.equal(m.method, 'POST');"
            "assert.equal(m.body.onlyChanges, true);"
            "assert.equal(m.body.monitorId, 'laptop-watch');"
            "assert.equal(m.body.firstRunMode, 'seedOnly');"
        )
        proc = subprocess.run(
            ["node", "--input-type=module", "-e", node_script], cwd=ROOT, capture_output=True, text=True
        )
        self.assertEqual(proc.returncode, 0, proc.stderr or proc.stdout)

        py_dry = subprocess.run(
            [sys.executable, "python/fetch_bestbuy.py", "--dry-run", "--query", "laptop", "--max-products", "3"],
            cwd=ROOT,
            capture_output=True,
            text=True,
        )
        self.assertEqual(py_dry.returncode, 0, py_dry.stderr)
        payload = json.loads(py_dry.stdout)
        self.assertTrue(payload["dryRun"])
        self.assertEqual(payload["method"], "GET")

        node_dry = subprocess.run(
            ["node", "node/fetch_bestbuy.mjs", "--dry-run", "--query", "laptop", "--max-products", "3"],
            cwd=ROOT,
            capture_output=True,
            text=True,
        )
        self.assertEqual(node_dry.returncode, 0, node_dry.stderr)
        self.assertTrue(json.loads(node_dry.stdout)["dryRun"])

    def test_readme_links_back_to_actor_and_has_no_off_platform_promos(self) -> None:
        text = (ROOT / "README.md").read_text(encoding="utf-8")
        self.assertIn("https://apify.com/benthepythondev/bestbuy-scraper", text)
        self.assertIn("https://github.com/benthepythondev00/bestbuy-scraper-starter", text)
        self.assertIn("n8n/bestbuy-price-watch.json", text)
        self.assertIn("clay/bestbuy-clay-enrichment.json", text)
        self.assertNotIn("\u2014", text)
        self.assertNotIn("\u2013", text)
        for bad in ("listingrail", "rapidapi.com", "stripe.com", "gumroad.com", "paypal.com", "api.market"):
            self.assertNotIn(bad, text.casefold())

    def test_bundle_has_no_committed_api_keys(self) -> None:
        for rel in ("clay/bestbuy-clay-enrichment.json", "n8n/bestbuy-price-watch.json"):
            raw = (ROOT / rel).read_text(encoding="utf-8")
            self.assertNotIn("apify_api_", raw.casefold())


if __name__ == "__main__":
    unittest.main()
