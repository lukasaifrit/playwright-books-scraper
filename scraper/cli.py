"""Command-line entry point: python -m scraper --pages 3 --details --format csv xlsx"""
from __future__ import annotations

import argparse
import asyncio
import logging
import time
from pathlib import Path

from .crawl import DEFAULT_START_URL, CrawlConfig, crawl
from .export import WRITERS, export, summary


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="python -m scraper", description="Scrape books.toscrape.com with Playwright.")
    p.add_argument("--start-url", default=DEFAULT_START_URL, help="first listing page")
    p.add_argument("--pages", type=int, default=1, help="number of listing pages to follow (default 1, site has 50)")
    p.add_argument("--details", action="store_true", help="also open each book page for UPC, category, stock, reviews")
    p.add_argument("--concurrency", type=int, default=3, help="detail pages open at the same time (default 3)")
    p.add_argument("--delay", type=float, default=1.0, help="seconds to wait between requests (default 1.0)")
    p.add_argument("--retries", type=int, default=3, help="attempts per page on timeouts and 5xx (default 3)")
    p.add_argument("--out", type=Path, default=Path("output/books"), help="output path without extension")
    p.add_argument("--format", nargs="+", choices=sorted(WRITERS), default=["csv"], help="one or more output formats")
    p.add_argument("--headful", action="store_true", help="show the browser window while scraping")
    p.add_argument("-v", "--verbose", action="store_true", help="debug logging")
    return p


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    logging.basicConfig(level=logging.DEBUG if args.verbose else logging.INFO,
                        format="%(asctime)s %(levelname)-7s %(message)s", datefmt="%H:%M:%S")
    cfg = CrawlConfig(start_url=args.start_url, max_pages=args.pages, details=args.details,
                      concurrency=args.concurrency, delay=args.delay, retries=args.retries,
                      headless=not args.headful)
    started = time.perf_counter()
    books = asyncio.run(crawl(cfg))
    paths = export(books, args.out, args.format)
    print(summary(books))
    print(f"Saved         : {', '.join(str(p) for p in paths)}")
    print(f"Took          : {time.perf_counter() - started:.1f}s")
    return 0
