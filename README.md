# Playwright Books Scraper

A production-style web scraper built with **Python + Playwright** that collects book data from
[books.toscrape.com](https://books.toscrape.com), a public sandbox site made for scraping practice,
and exports clean results to **CSV, JSON and Excel**.

> Portfolio demo by Aji Purnomo. The same structure works for real client sites: product catalogues,
> listings, directories, price monitoring — always within the site's terms of service and robots.txt.

## What it shows

| Feature | How |
| --- | --- |
| JavaScript-ready scraping | Real Chromium browser via Playwright (async API) |
| Pagination | Follows the "next" link up to `--pages` pages |
| Detail pages | `--details` opens each book page concurrently (UPC, category, stock count, reviews, description) |
| Reliability | Retries timeouts and 5xx errors with exponential backoff; fails fast on 4xx |
| Error handling | A broken detail page is logged and recorded in an `error` column instead of stopping the run |
| Polite crawling | Delay between requests, capped concurrency, images and fonts blocked to save bandwidth |
| Clean data | Prices as numbers + currency code, ratings as 1–5, stock as boolean + count |
| Output | CSV (Excel-friendly UTF-8), JSON, XLSX with bold header, filters, frozen header row |
| Tested offline | 19 tests run against a local copy of the site structure, including a simulated 503 and 404 |
| CI | GitHub Actions installs Chromium and runs the tests on every push |

## Quick start

```bash
git clone https://github.com/<your-username>/playwright-books-scraper.git
cd playwright-books-scraper
python -m venv .venv && source .venv/bin/activate      # Windows: .venv\Scripts\activate
pip install -r requirements.txt
python -m playwright install chromium

# 3 listing pages (60 books) with details, saved as CSV and Excel
python -m scraper --pages 3 --details --format csv xlsx
```

Example summary printed at the end of a run:

```
Books scraped : 60
Average price : 35.12 GBP
Ratings       : 1★: 14, 2★: 10, 3★: 12, 4★: 11, 5★: 13
In stock      : 60
Saved         : output/books.csv, output/books.xlsx
```
(The numbers above illustrate the format; your run prints the real figures.)

## Options

| Option | Default | Meaning |
| --- | --- | --- |
| `--pages N` | 1 | Listing pages to follow (the site has 50, 20 books each) |
| `--details` | off | Open every book page for extra fields |
| `--concurrency N` | 3 | Detail pages open at the same time |
| `--delay S` | 1.0 | Seconds to wait between requests |
| `--retries N` | 3 | Attempts per page on timeouts and server errors |
| `--format ...` | csv | One or more of `csv`, `json`, `xlsx` |
| `--out PATH` | output/books | Output path without extension |
| `--headful` | off | Show the browser window |
| `--start-url URL` | page 1 | Start from another listing page or category |

## Output columns

`title, url, price, currency, rating, in_stock, image_url, category, upc, stock_count, reviews, description, error`

## Project layout

```
scraper/
  crawl.py    Playwright crawler: pagination, retries, detail pages
  parse.py    pure text-cleaning helpers (price, rating, stock)
  export.py   CSV / JSON / XLSX writers and run summary
  models.py   Book dataclass
  cli.py      command-line interface
tests/
  fixtures/   local copy of the page structure (no internet needed)
  test_parse.py, test_crawl.py
```

## Run the tests

```bash
pip install pytest
python -m pytest -q
```

## Need a scraper or automation?

I build scrapers, browser automations and data pipelines with Python and Playwright:
clean data delivered as CSV, Excel, Google Sheets or an API, with documentation and tests.

## License

MIT
