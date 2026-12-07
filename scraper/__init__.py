"""Playwright scraper for books.toscrape.com — a portfolio demo by Aji Purnomo."""
from .crawl import CrawlConfig, crawl
from .models import Book

__all__ = ["Book", "CrawlConfig", "crawl"]
__version__ = "1.0.0"
