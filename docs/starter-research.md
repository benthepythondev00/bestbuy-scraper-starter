# Best Buy Scraper Starter research and live verification (2026-12-20)

## Product

- Live Actor: https://apify.com/benthepythondev/bestbuy-scraper (Apify actor id `pbUZ4z2ORsyKhZshL`, username `benthepythondev`, public).
- OpenAPI definition: https://apify.com/benthepythondev/bestbuy-scraper/api/openapi (HTTP 200 checked 2026-12-20).
- Live pricing from the Apify Store API (pricing entry started 2026-12-14): result event Free $0.004 per row ($4.00 per 1,000), Bronze $0.0036, Silver $0.0034, Gold/Platinum/Diamond $0.0032 ($3.20 per 1,000); Actor Start Free $0.00005 / Bronze $0.000045 / Silver $0.0000425 / Gold+ $0.00004 per GB (minimum one event). Note: the Store README in the repo still carries the old $0.0025 copy, so this starter uses the live pricing API values and does not repeat the stale number.
- Live Store stats read 2026-12-20: 10,189 total runs, 161 total users; 30-day public run stats: 5,026 SUCCEEDED, 22 FAILED, 2 TIMED-OUT, 1 ABORTED of 5,051 runs; 0 reviews; 0 bookmarks. These are Store API figures, not uptime guarantees.
- Standby endpoint: GET `https://benthepythondev--bestbuy-scraper.apify.actor/` with 1 to 20 products per call. Invalid inputs and HTTP 400, 404, 502 and 504 answers are not charged. Standby reads `mode`, `searchQuery`, `categoryUrl`, `productUrls`, `brands`, price bounds, `minRating`, `onSaleOnly`, `openBoxOnly`, `sortBy`, `maxProducts` (1 to 20) and `includeSpecifications`.
- Batch mode: POST `run-sync-get-dataset-items`, `maxProducts` 1 to 1,000, optional `includeSpecifications`, `onlyChanges`, `monitorId`, `firstRunMode` (`emitAll` or `seedOnly`) and `resetState`.
- Monitor state: `onlyChanges` keeps up to 5,000 SKUs for 90 days and returns only `new`, `price_changed` or `details_changed` rows with `previous_price`, `previous_original_price`, `price_change_amount` and `price_change_percent`.

## Live run (2026-12-20)

- `POST run-sync-get-dataset-items` with `{"mode":"search","searchQuery":"laptop","maxProducts":2,"includeSpecifications":false}` returned HTTP 201, 2 rows, run `pzXbobltBqoj59Aag`, dataset `VnIFasYvR4XVUcHmb`.
- Row 0: SKU `6615874`, Apple MacBook Neo 13-inch laptop, price $649, originalPrice $699, savings $50 (7.2%), rating 4.9, 1,922 reviews, condition new, `openBoxCondition` null, `availability` null, `isSponsored` null. Saved in `examples/sample-output.json`.
- Standby probe: `GET ?mode=search&searchQuery=headphones&maxProducts=2&sortBy=priceLow` returned HTTP 200 with 2 rows in 2.82 seconds.
- Run usage on the account was $0.00026, under the $0.05 `maxTotalChargeUsd` cap.

## Apify Store search ranks (read 2026-12-20)

| Query | Rank of this Actor | Results in window |
|---|---|---:|
| `best buy scraper` | 1 | 100 |
| `best buy api` | 1 | 100 |
| `best buy open box` | 1 | 100 |
| `best buy price tracker` | 5 | 100 |
| `best buy api alternative` | 8 | 100 |
| `bby api` | 4 | 100 |

## Keyword and positioning choices

- Primary phrases: `best buy scraper`, `best buy api`, `best buy api alternative`, `best buy price tracker`, `best buy open box`, `bby api`.
- Integration phrases: `best buy n8n workflow`, `best buy Clay enrichment`, `best buy scraper Python`, `best buy scraper Node.js`.
- The starter leads with the three features the Store listing names: keyword, category and direct URL lookup; price, brand, rating and open-box filters; and stateful `onlyChanges` monitoring with unchanged rows uncharged.
- The Actor has a Standby endpoint, so the CLI and Clay templates use Standby GET for 1 to 20 row lookups and run-sync POST when monitor state or specifications are needed.

## Files and verification

- Python CLI: `python/fetch_bestbuy.py` (Python 3.9+, standard library only).
- Node CLI: `node/fetch_bestbuy.mjs` (Node 18+ ESM, built-in `fetch`, no packages).
- n8n: `n8n/bestbuy-price-watch.json`, validated as JSON; its Code node was executed with Node against a real row turned into a `price_changed` event and against an empty array (empty array stops the chain).
- Clay: `clay/bestbuy-clay-enrichment.json`, every declared field path resolved against the real sample row; sample table in `clay/sample-products.csv`.
- Offline suite: `python3 -m unittest discover -s tests -p 'test_*.py'` passed 10 tests on 2026-12-20.
- No API tokens, no off-platform payment or marketplace links, and no secrets are stored in this repository.

## Sources

- https://apify.com/benthepythondev/bestbuy-scraper
- https://apify.com/benthepythondev/bestbuy-scraper/api/openapi
- https://docs.apify.com/actors/promote/seo
- https://docs.apify.com/api/v2
- Live Apify API reads, run-sync sample and Standby probe on 2026-12-20
