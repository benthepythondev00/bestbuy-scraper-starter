# Best Buy Scraper Starter: Prices, Deals, Open-Box, n8n and Clay

This starter calls the [Best Buy Scraper Apify Actor](https://apify.com/benthepythondev/bestbuy-scraper) from Python, Node.js, n8n or Clay with zero third-party dependencies. It returns verified Best Buy products by keyword, category URL or product URL, with SKU, current price, original price, savings, savings percent, sale flag, rating, review count, condition and open-box condition. Turn on `onlyChanges` for a stateful price and deal monitor that emits only new products or changed rows.

No Best Buy login or developer API key is needed. The Actor reads Best Buy's public product API path, so a free Apify API token is the only credential. Pricing on the Free plan is $0.004 per saved product ($4.00 per 1,000), down to $0.0032 per product on Gold and above.

## What is included

| Component | Path | Purpose |
|---|---|---|
| Python CLI | `python/fetch_bestbuy.py` | Python 3.9+ client for Standby GET and batch run-sync POST, JSON output, CSV export and `--dry-run` |
| Node.js CLI | `node/fetch_bestbuy.mjs` | Node 18+ ESM client with the same flags and output |
| n8n workflow | `n8n/bestbuy-price-watch.json` | Importable monitor that runs every 6 hours with `onlyChanges` and emails a price-drop digest |
| Clay HTTP enrichment | `clay/bestbuy-clay-enrichment.json` | Presets for keyword product search and tracked product URL enrichment |
| Clay guide | `clay/CLAY-ENRICHMENT-GUIDE.md` | Connection setup and field mapping with December 20 values |
| Sample data | `examples/` | Real two-product search returned by the live Actor on December 20, 2026 |
| Tests | `tests/test_starter.py` | Offline tests for request builders, Clay paths, n8n code and both CLIs |
| Agent map | `llms.txt` | Short machine-readable summary for coding agents |

## Quick start

Get a free Apify API token at [console.apify.com/settings/integrations](https://console.apify.com/settings/integrations). The Free plan includes $5 of monthly platform usage.

```bash
export APIFY_TOKEN="apify_api_..."
```

### Fast Standby query (1 to 20 products)

```bash
curl -s "https://benthepythondev--bestbuy-scraper.apify.actor/?mode=search&searchQuery=laptop&brands=Lenovo&maxPrice=1000&maxProducts=5&sortBy=priceLow" \
  -H "Authorization: Bearer $APIFY_TOKEN"
```

The Standby endpoint returns HTTP 200 with a JSON array of 1 to 20 rows, or HTTP 400, 404, 502 or 504 without charging an item event. Use batch mode for up to 1,000 products, `includeSpecifications` or the `onlyChanges` monitor.

### Python

```bash
# Keyword search with a brand and price ceiling
python3 python/fetch_bestbuy.py --query laptop --brands Lenovo --min-price 500 --max-price 1000 \
  --sort-by priceLow --max-products 10 --csv-out laptops.csv

# Batch mode: stateful price drop monitor
python3 python/fetch_bestbuy.py --transport batch --query laptop --brands Lenovo,Dell,HP \
  --min-price 400 --max-price 1500 --max-products 100 --only-changes \
  --monitor-id laptop-price-watch --first-run seedOnly

# Batch mode: open-box or direct product URL
python3 python/fetch_bestbuy.py --transport batch --query headphones --open-box-only --max-products 25
python3 python/fetch_bestbuy.py --transport batch --mode direct \
  --urls "https://www.bestbuy.com/site/example/6615874.p" --include-specifications
```

### Node.js 18+

```bash
node node/fetch_bestbuy.mjs --query laptop --brands Lenovo --max-price 1000 --max-products 10
node node/fetch_bestbuy.mjs --transport batch --query laptop --only-changes --monitor-id laptop-price-watch
```

Both CLIs print the raw JSON array to stdout and one HTTP and row line to stderr. Pass `--dry-run` to print the request method, URL, headers placeholder and JSON body without reading `APIFY_TOKEN` or calling Apify.

## CLI options

| Option | Default | Description |
|---|---|---|
| `--transport standby\|batch` | `standby` | `standby` uses the GET endpoint (1 to 20 rows). `batch` uses `run-sync-get-dataset-items` (1 to 1,000 rows) |
| `--mode search\|category\|direct` | `search` | Keyword search, category URL or product URL list |
| `--query` | `laptop` in search mode | Search terms such as `laptop`, `headphones` or `air fryer` |
| `--category-url`, `--urls` | none | Public Best Buy category URL ending in `.c`, or comma-separated product URLs |
| `--brands` | none | Comma-separated brand names such as `Lenovo,Dell,HP` |
| `--min-price`, `--max-price`, `--min-rating` | none | USD price bounds and minimum rating from 1 to 5 |
| `--on-sale-only`, `--open-box-only` | off | Require a source-reported saving, or return the lowest-priced open-box offer per SKU |
| `--sort-by` | `bestMatch` | `bestMatch`, `priceLow`, `priceHigh`, `rating`, `bestSelling` or `newest` |
| `--max-products` | `5` | Clamped to 20 on Standby and 1,000 on batch |
| `--include-specifications` | off | Adds `specifications`, `features`, `description` and `images` |
| `--only-changes`, `--monitor-id`, `--first-run` | off, `bestbuy-starter-watch`, `seedOnly` | Batch monitor mode with `new`, `price_changed` and `details_changed` rows |
| `--reset-state` | off | Batch mode: clears the saved monitor state once |
| `--max-charge` | `0.25` | Sent as `maxTotalChargeUsd` on batch requests |
| `--timeout`, `--memory` | `180`, `512` | Apify run timeout and memory |
| `--csv-out` | off | Writes a flat CSV with product and monitor columns |
| `--dry-run` | off | Prints the request without calling Apify |

## Real output

The live Actor returned these values on December 20, 2026 for `{"mode":"search","searchQuery":"laptop","maxProducts":2,"includeSpecifications":false}`. The full two-row response is in `examples/sample-output.json`.

```json
{
  "skuId": "6615874",
  "title": "Apple - MacBook Neo 13-inch Laptop - A18 Pro chip with 6‑core CPU and 5‑core GPU - 8GB Memory - 256GB SSD - Indigo",
  "brand": "Apple",
  "modelNumber": "MHFF4LL/A",
  "price": 649,
  "originalPrice": 699,
  "savings": 50,
  "savingsPercent": 7.2,
  "onSale": true,
  "rating": 4.9,
  "reviewCount": 1922,
  "url": "https://www.bestbuy.com/product/apple-macbook-neo-13-inch-laptop-a18-pro-chip-with-6core-cpu-and-5core-gpu-8gb-memory-256gb-ssd-indigo/JJGCQYXRYZ/sku/6615874",
  "imageUrl": "https://pisces.bbystatic.com/image2/BestBuy_US/images/products/4a7b5078-44aa-4bec-91d1-a2d3b0ad6b86.jpg",
  "availability": null,
  "isSponsored": null,
  "condition": "new",
  "openBoxCondition": null,
  "source": "bestbuy",
  "scrapedAt": "2026-12-20T15:15:52.477412+00:00"
}
```

Monitor rows also include `change_type` (`new`, `price_changed` or `details_changed`), `monitor_id`, `first_seen_at`, `detected_at`, `previous_price`, `previous_original_price`, `price_change_amount` and `price_change_percent`. Unchanged products stay out of the dataset and are not charged.

## n8n workflow

Import `n8n/bestbuy-price-watch.json` in n8n (**Import from File**). The workflow runs every 6 hours with five nodes:

1. **Every 6 hours** starts the chain.
2. **Run Best Buy Scraper** posts a laptop search with `onlyChanges: true`, `monitorId: "bestbuy-laptop-price-watch"`, `firstRunMode: "seedOnly"`, brands Lenovo, Dell and HP, price bounds 400 to 1500 and a $0.35 cap.
3. **Build price watch digest** validates `change_type`, puts price cuts first, formats savings and open-box codes and returns an empty array on a quiet run so no email is sent.
4. **Email price watch digest** sends the digest through Apify's `apify~send-mail` Actor.
5. **Check email run** fails loudly if the email run did not succeed.

Create one n8n **Header Auth** credential named `Authorization` with value `Bearer YOUR_APIFY_TOKEN` and attach it to both HTTP Request nodes. Edit the JSON body in **Run Best Buy Scraper** for your product and price target, and change `you@example.com` in the email node. A quiet run emits no rows and costs $0 in item fees.

## Clay HTTP enrichment

Use `clay/bestbuy-clay-enrichment.json` with a Clay **HTTP API (Headers)** connection (`Authorization: Bearer YOUR_APIFY_TOKEN`):

- `standbyProductSearch` sends a GET to the Standby endpoint with `search_query`, `brands`, `max_price` and `sort_by` columns and returns up to 5 products with price, savings, rating and condition.
- `directProductUrlEnrichment` posts a `bestbuy_url` row to `run-sync-get-dataset-items` and returns the current product row with `skuId`, `price`, `originalPrice`, `openBoxCondition` and `scrapedAt`.

Import `clay/sample-products.csv` for five ready keyword rows. See `clay/CLAY-ENRICHMENT-GUIDE.md` for the full field table with December 20 values.

## Pricing and limits (checked December 20, 2026)

| Plan | Price per saved product | Per 1,000 products | Actor Start per GB |
|---|---|---|---|
| Free | $0.004 | $4.00 | $0.00005 |
| Bronze | $0.0036 | $3.60 | $0.000045 |
| Silver | $0.0034 | $3.40 | $0.0000425 |
| Gold, Platinum, Diamond | $0.0032 | $3.20 | $0.00004 |

At 512 MB the nominal Free-plan Actor fee is $0.02005 for 5 products, $0.10005 for 25 products and $4.00005 for 1,000 products. Specifications have no extra surcharge.

- Standby GET accepts `maxProducts` from 1 to 20 and bills only returned products. Invalid input and HTTP 400, 404, 502 and 504 answers are not charged.
- Batch `maxProducts` accepts 1 to 1,000. `onlyChanges` keeps up to 5,000 SKUs of state for 90 days. `firstRunMode: "seedOnly"` stores the baseline on the first run without emitting or billing item rows.
- `openBoxOnly` keeps one lowest-priced matching open-box offer per SKU and keeps the source's `openBoxCondition` code. It does not mix open-box prices into new-product rows.
- `availability` and `isSponsored` are null because this API path does not verify local inventory or paid placement. Local store stock, delivery promises and individual reviews are outside this Actor.

## FAQ

### Is there a Best Buy API alternative without a developer key?

Yes. This Actor reads Best Buy's public product API path with no Best Buy developer key, login or browser. You only need an Apify token. The Free plan charges $0.004 per saved product ($4.00 per 1,000) plus a $0.00005 start event per GB, with lower rates on paid Apify plans.

### How do I track Best Buy prices and get notified about drops?

Run batch mode with `onlyChanges: true`, a stable `monitorId` and `firstRunMode: "seedOnly"` on the first run. Later runs return only `new`, `price_changed` and `details_changed` rows with `previous_price` and `price_change_amount`. The included n8n workflow does this every 6 hours and emails the digest.

### How do I find Best Buy open-box deals in bulk?

Set `openBoxOnly: true` (or `--open-box-only`) with a keyword, category or product URL list. The Actor selects the lowest-priced matching open-box offer per SKU and keeps Best Buy's `openBoxCondition` value as text. Prices and reviews can change between reads, so confirm on the product page before buying.

### What is the difference between Standby and batch mode?

Standby is a GET request that returns 1 to 20 products in a single call with no run queue. Batch mode uses `run-sync-get-dataset-items`, returns up to 1,000 products, supports specifications, direct URL lists and the stateful `onlyChanges` monitor, and accepts a `maxTotalChargeUsd` spending cap.

### How do I match the same product between runs?

Use `skuId` together with `condition` and `openBoxCondition`. The same SKU can appear twice, once as a new product and once as an open-box offer, with different prices and review counts. `url` is the canonical product page for that SKU and condition.

### Can I use this Actor from n8n, Clay or an MCP client?

Yes. Import the included n8n workflow or copy the Clay HTTP templates. For MCP clients, connect `https://mcp.apify.com/?tools=benthepythondev/bestbuy-scraper` with a Bearer token and ask for a product search, open-box check or price watch.

## Related links

- [Best Buy Scraper on Apify Store](https://apify.com/benthepythondev/bestbuy-scraper)
- [Actor OpenAPI definition](https://apify.com/benthepythondev/bestbuy-scraper/api/openapi)
- [Apify API token and integrations](https://console.apify.com/settings/integrations)
- [Apify run-sync-get-dataset-items API](https://docs.apify.com/api/v2)
- [Starter repository](https://github.com/benthepythondev00/bestbuy-scraper-starter)

## Development

```bash
python3 -m unittest discover -s tests -p 'test_*.py'
```

The tests call no external API. Live checks use `APIFY_TOKEN`, and `--dry-run` never reads it. MIT licensed.
