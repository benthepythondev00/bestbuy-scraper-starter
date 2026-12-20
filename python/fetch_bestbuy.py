#!/usr/bin/env python3
"""Zero-dependency Python starter for Best Buy Scraper (Standby HTTP and batch run-sync).

Usage:
    export APIFY_TOKEN="apify_api_..."
    python3 python/fetch_bestbuy.py --query laptop --max-products 5
    python3 python/fetch_bestbuy.py --transport batch --query laptop --brands Lenovo --max-price 1000 --only-changes --monitor-id laptop-watch --first-run seedOnly
    python3 python/fetch_bestbuy.py --transport batch --mode direct --urls "https://www.bestbuy.com/site/example/6615874.p"
"""

from __future__ import annotations

import argparse
import csv
import json
import os
import sys
import time
from typing import Any, Dict, List, Optional, Tuple
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

STANDBY_URL = "https://benthepythondev--bestbuy-scraper.apify.actor/"
RUN_SYNC_URL = "https://api.apify.com/v2/acts/benthepythondev~bestbuy-scraper/run-sync-get-dataset-items"
MAX_STANDBY_ROWS = 20
MAX_BATCH_ROWS = 1000

CSV_COLUMNS = [
    "skuId",
    "title",
    "brand",
    "modelNumber",
    "price",
    "originalPrice",
    "savings",
    "savingsPercent",
    "onSale",
    "rating",
    "reviewCount",
    "condition",
    "openBoxCondition",
    "change_type",
    "previous_price",
    "previous_original_price",
    "price_change_amount",
    "price_change_percent",
    "url",
    "scrapedAt",
]


def parse_csv_arg(value: str) -> List[str]:
    return [part.strip() for part in (value or "").split(",") if part.strip()]


def actor_mode_for(mode: str) -> str:
    if mode == "direct":
        return "direct_urls"
    if mode in ("search", "category"):
        return mode
    raise ValueError(f"Unsupported mode: {mode}")


def build_standby_request(
    mode: str = "search",
    search_query: str = "laptop",
    category_url: Optional[str] = None,
    product_urls: Optional[List[str]] = None,
    brands: Optional[List[str]] = None,
    min_price: Optional[int] = None,
    max_price: Optional[int] = None,
    min_rating: Optional[float] = None,
    on_sale_only: bool = False,
    open_box_only: bool = False,
    sort_by: str = "bestMatch",
    max_products: int = 5,
    include_specifications: bool = False,
) -> Tuple[str, str, Optional[Dict[str, Any]]]:
    actor_mode = actor_mode_for(mode)
    params: Dict[str, Any] = {"mode": actor_mode}
    if actor_mode == "search":
        params["searchQuery"] = search_query or "laptop"
    elif actor_mode == "category":
        if not category_url:
            raise ValueError("--category-url is required in category mode")
        params["categoryUrl"] = category_url
    else:
        targets = product_urls or []
        if not targets:
            raise ValueError("--urls is required in direct mode")
        params["productUrls"] = ";".join(targets)
    if brands:
        params["brands"] = ",".join(brands)
    if min_price is not None:
        params["minPrice"] = max(0, int(min_price))
    if max_price is not None:
        params["maxPrice"] = max(0, int(max_price))
    if min_rating is not None:
        clamped = float(min_rating)
        if not 1 <= clamped <= 5:
            raise ValueError("--min-rating must be between 1 and 5")
        params["minRating"] = clamped
    if on_sale_only:
        params["onSaleOnly"] = "true"
    if open_box_only:
        params["openBoxOnly"] = "true"
    params["sortBy"] = sort_by
    params["maxProducts"] = max(1, min(MAX_STANDBY_ROWS, int(max_products)))
    if include_specifications:
        params["includeSpecifications"] = "true"
    return "GET", f"{STANDBY_URL}?{urlencode(params)}", None


def build_batch_request(
    mode: str = "search",
    search_query: str = "laptop",
    category_url: Optional[str] = None,
    product_urls: Optional[List[str]] = None,
    brands: Optional[List[str]] = None,
    min_price: Optional[int] = None,
    max_price: Optional[int] = None,
    min_rating: Optional[float] = None,
    on_sale_only: bool = False,
    open_box_only: bool = False,
    sort_by: str = "bestMatch",
    max_products: int = 5,
    include_specifications: bool = False,
    only_changes: bool = False,
    monitor_id: Optional[str] = None,
    first_run_mode: str = "seedOnly",
    reset_state: bool = False,
    memory: int = 512,
    timeout: int = 180,
    max_charge: float = 0.25,
) -> Tuple[str, str, Dict[str, Any]]:
    actor_mode = actor_mode_for(mode)
    qs = urlencode(
        {
            "memory": int(memory),
            "timeout": int(timeout),
            "maxTotalChargeUsd": f"{max(0.01, float(max_charge)):.4f}",
        }
    )
    payload: Dict[str, Any] = {"mode": actor_mode}
    if actor_mode == "search":
        payload["searchQuery"] = search_query or "laptop"
    elif actor_mode == "category":
        if not category_url:
            raise ValueError("--category-url is required in category mode")
        payload["categoryUrl"] = category_url
    else:
        targets = product_urls or []
        if not targets:
            raise ValueError("--urls is required in direct mode")
        payload["productUrls"] = targets
    if brands:
        payload["brands"] = brands
    if min_price is not None:
        payload["minPrice"] = max(0, int(min_price))
    if max_price is not None:
        payload["maxPrice"] = max(0, int(max_price))
    if min_rating is not None:
        clamped = float(min_rating)
        if not 1 <= clamped <= 5:
            raise ValueError("--min-rating must be between 1 and 5")
        payload["minRating"] = clamped
    payload.update(
        {
            "onSaleOnly": bool(on_sale_only),
            "openBoxOnly": bool(open_box_only),
            "sortBy": sort_by,
            "maxProducts": max(1, min(MAX_BATCH_ROWS, int(max_products))),
            "includeSpecifications": bool(include_specifications),
        }
    )
    if only_changes:
        payload["onlyChanges"] = True
        payload["monitorId"] = monitor_id or "bestbuy-starter-watch"
        payload["firstRunMode"] = first_run_mode if first_run_mode in ("emitAll", "seedOnly") else "seedOnly"
    if reset_state:
        payload["resetState"] = True
    return "POST", f"{RUN_SYNC_URL}?{qs}", payload


def execute_request(
    token: str,
    method: str,
    url: str,
    body: Optional[Dict[str, Any]] = None,
    timeout: int = 180,
) -> Tuple[int, float, List[Dict[str, Any]]]:
    headers = {"Authorization": f"Bearer {token}", "Accept": "application/json"}
    data = None
    if body is not None:
        headers["Content-Type"] = "application/json"
        data = json.dumps(body).encode("utf-8")
    req = Request(url, data=data, headers=headers, method=method)
    started = time.monotonic()
    try:
        with urlopen(req, timeout=timeout) as resp:
            status = resp.status
            raw = resp.read().decode("utf-8")
    except HTTPError as exc:
        detail = exc.read().decode("utf-8", errors="replace")[:400]
        raise RuntimeError(f"HTTP {exc.code} from Best Buy Scraper: {detail}") from None
    except URLError as exc:
        raise RuntimeError(f"Network error contacting Best Buy Scraper: {exc}") from None
    elapsed = round(time.monotonic() - started, 2)
    parsed = json.loads(raw)
    rows = parsed if isinstance(parsed, list) else [parsed]
    return status, elapsed, rows


def write_csv(rows: List[Dict[str, Any]], output_path: str) -> None:
    with open(output_path, "w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=CSV_COLUMNS, extrasaction="ignore")
        writer.writeheader()
        for row in rows:
            writer.writerow(row)


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(description="Fetch Best Buy products, deals and price changes through the Apify Actor.")
    parser.add_argument("--transport", choices=["standby", "batch"], default="standby")
    parser.add_argument("--mode", choices=["search", "category", "direct"], default="search")
    parser.add_argument("--query", default="")
    parser.add_argument("--category-url", default=None)
    parser.add_argument("--urls", default="")
    parser.add_argument("--brands", default="")
    parser.add_argument("--min-price", type=int, default=None)
    parser.add_argument("--max-price", type=int, default=None)
    parser.add_argument("--min-rating", type=float, default=None)
    parser.add_argument("--on-sale-only", action="store_true")
    parser.add_argument("--open-box-only", action="store_true")
    parser.add_argument("--sort-by", choices=["bestMatch", "priceLow", "priceHigh", "rating", "bestSelling", "newest"], default="bestMatch")
    parser.add_argument("--max-products", type=int, default=5)
    parser.add_argument("--include-specifications", action="store_true")
    parser.add_argument("--only-changes", action="store_true")
    parser.add_argument("--monitor-id", default="bestbuy-starter-watch")
    parser.add_argument("--first-run", choices=["emitAll", "seedOnly"], default="seedOnly")
    parser.add_argument("--reset-state", action="store_true")
    parser.add_argument("--memory", type=int, default=512)
    parser.add_argument("--timeout", type=int, default=180)
    parser.add_argument("--max-charge", type=float, default=0.25)
    parser.add_argument("--csv-out", default="")
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args(argv)

    if args.transport == "standby" and (args.only_changes or args.reset_state):
        print("Error: --only-changes and --reset-state need --transport batch.", file=sys.stderr)
        return 2
    query = args.query or ("laptop" if args.mode == "search" else "")
    common = {
        "mode": args.mode,
        "search_query": query,
        "category_url": args.category_url,
        "product_urls": parse_csv_arg(args.urls),
        "brands": parse_csv_arg(args.brands),
        "min_price": args.min_price,
        "max_price": args.max_price,
        "min_rating": args.min_rating,
        "on_sale_only": args.on_sale_only,
        "open_box_only": args.open_box_only,
        "sort_by": args.sort_by,
        "max_products": args.max_products,
        "include_specifications": args.include_specifications,
    }
    if args.transport == "standby":
        method, url, body = build_standby_request(**common)
    else:
        method, url, body = build_batch_request(
            **common,
            only_changes=args.only_changes,
            monitor_id=args.monitor_id,
            first_run_mode=args.first_run,
            reset_state=args.reset_state,
            memory=args.memory,
            timeout=args.timeout,
            max_charge=args.max_charge,
        )

    if args.dry_run:
        print(
            json.dumps(
                {
                    "dryRun": True,
                    "method": method,
                    "url": url,
                    "headers": {"Authorization": "Bearer $APIFY_TOKEN", "Accept": "application/json"},
                    "body": body,
                },
                indent=2,
            )
        )
        return 0

    token = os.environ.get("APIFY_TOKEN", "").strip()
    if not token:
        print("Error: set APIFY_TOKEN in your environment first.", file=sys.stderr)
        return 2
    status, elapsed, rows = execute_request(token, method, url, body, timeout=max(60, args.timeout))
    print(f"# HTTP {status} | {len(rows)} rows | {elapsed}s", file=sys.stderr)
    if args.csv_out:
        write_csv(rows, args.csv_out)
        print(f"# Wrote CSV to {args.csv_out}", file=sys.stderr)
    print(json.dumps(rows, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
