#!/usr/bin/env node
/**
 * Zero-dependency Node.js 18+ starter for Best Buy Scraper (Standby HTTP and batch run-sync).
 *
 * Usage:
 *   export APIFY_TOKEN="apify_api_..."
 *   node node/fetch_bestbuy.mjs --query laptop --max-products 5
 *   node node/fetch_bestbuy.mjs --transport batch --query laptop --brands Lenovo --max-price 1000 --only-changes --monitor-id laptop-watch --first-run seedOnly
 *   node node/fetch_bestbuy.mjs --transport batch --mode direct --urls "https://www.bestbuy.com/site/example/6615874.p"
 */

export const STANDBY_URL = 'https://benthepythondev--bestbuy-scraper.apify.actor/';
export const RUN_SYNC_URL =
	'https://api.apify.com/v2/acts/benthepythondev~bestbuy-scraper/run-sync-get-dataset-items';
export const MAX_STANDBY_ROWS = 20;
export const MAX_BATCH_ROWS = 1000;

export const CSV_COLUMNS = [
	'skuId',
	'title',
	'brand',
	'modelNumber',
	'price',
	'originalPrice',
	'savings',
	'savingsPercent',
	'onSale',
	'rating',
	'reviewCount',
	'condition',
	'openBoxCondition',
	'change_type',
	'previous_price',
	'previous_original_price',
	'price_change_amount',
	'price_change_percent',
	'url',
	'scrapedAt',
];

export function parseArgs(argv) {
	const out = {
		transport: 'standby',
		mode: 'search',
		query: '',
		categoryUrl: '',
		urls: '',
		brands: '',
		minPrice: undefined,
		maxPrice: undefined,
		minRating: undefined,
		onSaleOnly: false,
		openBoxOnly: false,
		sortBy: 'bestMatch',
		maxProducts: 5,
		includeSpecifications: false,
		onlyChanges: false,
		monitorId: 'bestbuy-starter-watch',
		firstRun: 'seedOnly',
		resetState: false,
		memory: 512,
		timeout: 180,
		maxCharge: 0.25,
		csvOut: '',
		dryRun: false,
	};
	for (let i = 0; i < argv.length; i++) {
		const flag = argv[i];
		if (flag === '--transport') out.transport = argv[++i];
		else if (flag === '--mode') out.mode = argv[++i];
		else if (flag === '--query') out.query = argv[++i];
		else if (flag === '--category-url') out.categoryUrl = argv[++i];
		else if (flag === '--urls') out.urls = argv[++i];
		else if (flag === '--brands') out.brands = argv[++i];
		else if (flag === '--min-price') out.minPrice = Number(argv[++i]);
		else if (flag === '--max-price') out.maxPrice = Number(argv[++i]);
		else if (flag === '--min-rating') out.minRating = Number(argv[++i]);
		else if (flag === '--on-sale-only') out.onSaleOnly = true;
		else if (flag === '--open-box-only') out.openBoxOnly = true;
		else if (flag === '--sort-by') out.sortBy = argv[++i];
		else if (flag === '--max-products') out.maxProducts = Number(argv[++i]);
		else if (flag === '--include-specifications') out.includeSpecifications = true;
		else if (flag === '--only-changes') out.onlyChanges = true;
		else if (flag === '--monitor-id') out.monitorId = argv[++i];
		else if (flag === '--first-run') out.firstRun = argv[++i];
		else if (flag === '--reset-state') out.resetState = true;
		else if (flag === '--memory') out.memory = Number(argv[++i]);
		else if (flag === '--timeout') out.timeout = Number(argv[++i]);
		else if (flag === '--max-charge') out.maxCharge = Number(argv[++i]);
		else if (flag === '--csv-out') out.csvOut = argv[++i];
		else if (flag === '--dry-run') out.dryRun = true;
	}
	return out;
}

function splitList(value) {
	return String(value || '')
		.split(',')
		.map((s) => s.trim())
		.filter(Boolean);
}

export function actorModeFor(mode) {
	if (mode === 'direct') return 'direct_urls';
	if (mode === 'search' || mode === 'category') return mode;
	throw new Error(`Unsupported mode: ${mode}`);
}

export function buildRequest(opts) {
	const actorMode = actorModeFor(opts.mode);
	const query = opts.query || (actorMode === 'search' ? 'laptop' : '');
	const productUrls = splitList(opts.urls);
	const brands = splitList(opts.brands);

	if (opts.transport === 'standby') {
		if (opts.onlyChanges || opts.resetState) {
			throw new Error('--only-changes and --reset-state need --transport batch.');
		}
		const url = new URL(STANDBY_URL);
		url.searchParams.set('mode', actorMode);
		if (actorMode === 'search') url.searchParams.set('searchQuery', query || 'laptop');
		if (actorMode === 'category') {
			if (!opts.categoryUrl) throw new Error('--category-url is required in category mode');
			url.searchParams.set('categoryUrl', opts.categoryUrl);
		}
		if (actorMode === 'direct_urls') {
			if (productUrls.length === 0) throw new Error('--urls is required in direct mode');
			url.searchParams.set('productUrls', productUrls.join(';'));
		}
		if (brands.length > 0) url.searchParams.set('brands', brands.join(','));
		if (Number.isFinite(opts.minPrice)) url.searchParams.set('minPrice', String(Math.trunc(opts.minPrice)));
		if (Number.isFinite(opts.maxPrice)) url.searchParams.set('maxPrice', String(Math.trunc(opts.maxPrice)));
		if (Number.isFinite(opts.minRating)) url.searchParams.set('minRating', String(opts.minRating));
		if (opts.onSaleOnly) url.searchParams.set('onSaleOnly', 'true');
		if (opts.openBoxOnly) url.searchParams.set('openBoxOnly', 'true');
		url.searchParams.set('sortBy', opts.sortBy || 'bestMatch');
		url.searchParams.set('maxProducts', String(Math.max(1, Math.min(MAX_STANDBY_ROWS, Math.trunc(opts.maxProducts || 5)))));
		if (opts.includeSpecifications) url.searchParams.set('includeSpecifications', 'true');
		return { method: 'GET', url: url.toString(), body: undefined };
	}

	if (opts.transport !== 'batch') throw new Error(`Unsupported transport: ${opts.transport}`);
	const url = new URL(RUN_SYNC_URL);
	url.searchParams.set('memory', String(Math.trunc(opts.memory || 512)));
	url.searchParams.set('timeout', String(Math.trunc(opts.timeout || 180)));
	url.searchParams.set('maxTotalChargeUsd', Math.max(0.01, Number(opts.maxCharge || 0.25)).toFixed(4));
	const body = { mode: actorMode };
	if (actorMode === 'search') body.searchQuery = query || 'laptop';
	if (actorMode === 'category') {
		if (!opts.categoryUrl) throw new Error('--category-url is required in category mode');
		body.categoryUrl = opts.categoryUrl;
	}
	if (actorMode === 'direct_urls') {
		if (productUrls.length === 0) throw new Error('--urls is required in direct mode');
		body.productUrls = productUrls;
	}
	if (brands.length > 0) body.brands = brands;
	if (Number.isFinite(opts.minPrice)) body.minPrice = Math.max(0, Math.trunc(opts.minPrice));
	if (Number.isFinite(opts.maxPrice)) body.maxPrice = Math.max(0, Math.trunc(opts.maxPrice));
	if (Number.isFinite(opts.minRating)) body.minRating = Number(opts.minRating);
	body.onSaleOnly = Boolean(opts.onSaleOnly);
	body.openBoxOnly = Boolean(opts.openBoxOnly);
	body.sortBy = opts.sortBy || 'bestMatch';
	body.maxProducts = Math.max(1, Math.min(MAX_BATCH_ROWS, Math.trunc(opts.maxProducts || 5)));
	body.includeSpecifications = Boolean(opts.includeSpecifications);
	if (opts.onlyChanges) {
		body.onlyChanges = true;
		body.monitorId = opts.monitorId || 'bestbuy-starter-watch';
		body.firstRunMode = opts.firstRun === 'emitAll' ? 'emitAll' : 'seedOnly';
	}
	if (opts.resetState) body.resetState = true;
	return { method: 'POST', url: url.toString(), body };
}

function csvCell(value) {
	if (value === null || value === undefined) return '';
	if (typeof value === 'object') value = JSON.stringify(value);
	const text = String(value);
	return /[",\n\r]/.test(text) ? `"${text.replace(/"/g, '""')}"` : text;
}

export function toCsv(rows) {
	const lines = [CSV_COLUMNS.join(',')];
	for (const row of rows) {
		lines.push(CSV_COLUMNS.map((key) => csvCell(row?.[key])).join(','));
	}
	return `${lines.join('\n')}\n`;
}

async function main() {
	const opts = parseArgs(process.argv.slice(2));
	const req = buildRequest(opts);
	if (opts.dryRun) {
		console.log(
			JSON.stringify(
				{
					dryRun: true,
					method: req.method,
					url: req.url,
					headers: { Authorization: 'Bearer $APIFY_TOKEN', Accept: 'application/json' },
					body: req.body ?? null,
				},
				null,
				2,
			),
		);
		return;
	}
	const token = (process.env.APIFY_TOKEN || '').trim();
	if (!token) {
		console.error('Error: set APIFY_TOKEN in your environment first.');
		process.exit(2);
	}
	const headers = { Authorization: `Bearer ${token}`, Accept: 'application/json' };
	if (req.body) headers['Content-Type'] = 'application/json';
	const t0 = performance.now();
	const res = await fetch(req.url, {
		method: req.method,
		headers,
		body: req.body ? JSON.stringify(req.body) : undefined,
	});
	const elapsed = ((performance.now() - t0) / 1000).toFixed(2);
	if (!res.ok) {
		console.error(`HTTP ${res.status}: ${(await res.text()).slice(0, 400)}`);
		process.exit(1);
	}
	const raw = await res.json();
	const rows = Array.isArray(raw) ? raw : [raw];
	console.error(`# HTTP ${res.status} | ${rows.length} rows | ${elapsed}s`);
	if (opts.csvOut) {
		const { writeFile } = await import('node:fs/promises');
		await writeFile(opts.csvOut, toCsv(rows), 'utf8');
		console.error(`# Wrote CSV to ${opts.csvOut}`);
	}
	console.log(JSON.stringify(rows, null, 2));
}

if (import.meta.url === `file://${process.argv[1]}`) {
	main().catch((err) => {
		console.error(err.message);
		process.exit(1);
	});
}
