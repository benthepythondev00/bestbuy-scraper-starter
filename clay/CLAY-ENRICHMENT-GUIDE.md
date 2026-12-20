# Clay HTTP API Enrichment Guide: Best Buy Scraper

Enrich Clay tables of product keywords or tracked Best Buy URLs with live prices, original prices, savings, ratings, review counts, deal flags and open-box condition codes from the [Best Buy Scraper](https://apify.com/benthepythondev/bestbuy-scraper) Apify Actor.

## Step 1: Add your Apify token as a Clay HTTP API (Headers) connection

1. Copy an Apify API token from [console.apify.com/settings/integrations](https://console.apify.com/settings/integrations).
2. In Clay, open **Settings > Connections > Add Connection** and choose **HTTP API (Headers)**.
3. Add the header `Authorization` with the value `Bearer YOUR_APIFY_TOKEN`.

## Step 2: Enrich a keyword watchlist

1. Import [sample-products.csv](sample-products.csv) or add columns `search_query`, `brands`, `max_price` and `sort_by`.
2. Add **HTTP API > HTTP API enrichment** and copy the `standbyProductSearch` preset from [bestbuy-clay-enrichment.json](bestbuy-clay-enrichment.json).
3. Set the method to `GET` and the endpoint to `https://benthepythondev--bestbuy-scraper.apify.actor/`.
4. Map each query parameter to the matching `@column`, enable **Remove Empty Fields** and run on 5 rows.

The Standby endpoint answers 1 to 20 products per call and charges one result event per returned product, $0.004 per product on the Free plan ($0.0032 on Gold and above) plus the Actor Start fee. Invalid input and 400, 404, 502 or 504 answers are not charged. Leave `brands` empty to search every brand.

## Step 3: Map response fields

| Column | Field path | Example from the 2026-12-20 run |
|---|---|---|
| SKU | `0.skuId` | `6615874` |
| Title | `0.title` | `Apple - MacBook Neo 13-inch Laptop - A18 Pro chip with 6-core CPU and 5-core GPU - 8GB Memory - 256GB SSD - Indigo` |
| Brand | `0.brand` | `Apple` |
| Model | `0.modelNumber` | `MHFF4LL/A` |
| Current price | `0.price` | `649` |
| Original price | `0.originalPrice` | `699` |
| Savings | `0.savings` | `50` |
| Savings percent | `0.savingsPercent` | `7.2` |
| On sale | `0.onSale` | `true` |
| Rating | `0.rating` | `4.9` |
| Reviews | `0.reviewCount` | `1922` |
| Condition | `0.condition` | `new` |
| Open-box condition | `0.openBoxCondition` | `null` |
| Product URL | `0.url` | `https://www.bestbuy.com/product/.../sku/6615874` |
| Fetched at | `0.scrapedAt` | `2026-12-20T15:15:52.477412+00:00` |

## Enriching product URLs and filtering open-box offers

Use `directProductUrlEnrichment` for a table with a `bestbuy_url` column. Add `onSaleOnly=true` or `openBoxOnly=true` to the Standby query string when your table only needs discounts or the lowest-priced open-box offer per SKU. `availability` and `isSponsored` are null because this API path does not verify local stock or paid placement.
