"""Async Playwright crawler: paginated listing pages, optional detail pages, retries and polite pacing."""
from __future__ import annotations

import asyncio
import logging
from dataclasses import dataclass
from typing import Optional
from urllib.parse import urljoin

from playwright.async_api import BrowserContext, Error as PlaywrightError, Page, async_playwright

from .models import Book
from .parse import clean_text, parse_int, parse_price, parse_rating, parse_stock

log = logging.getLogger(__name__)

DEFAULT_START_URL = "https://books.toscrape.com/catalogue/page-1.html"

# One round trip per page: the browser returns every card as plain data.
LISTING_JS = """
cards => cards.map(card => ({
  title: card.querySelector('h3 a')?.getAttribute('title') ?? '',
  href: card.querySelector('h3 a')?.getAttribute('href') ?? '',
  price: card.querySelector('.price_color')?.textContent ?? '',
  availability: card.querySelector('.availability')?.textContent ?? '',
  rating: card.querySelector('.star-rating')?.className ?? '',
  image: card.querySelector('img')?.getAttribute('src') ?? ''
}))
"""

DETAIL_JS = """
() => {
  const rows = {};
  document.querySelectorAll('table.table-striped tr').forEach(tr => {
    rows[tr.querySelector('th')?.textContent.trim()] = tr.querySelector('td')?.textContent.trim();
  });
  const crumbs = [...document.querySelectorAll('ul.breadcrumb li')].map(li => li.textContent.trim());
  return {
    rows,
    category: crumbs.length >= 3 ? crumbs[2] : null,
    description: document.querySelector('#product_description + p')?.textContent ?? null
  };
}
"""

BLOCKED_RESOURCES = {"image", "font", "media"}


class PermanentError(Exception):
    """An HTTP 4xx response: retrying will not help."""


@dataclass
class CrawlConfig:
    start_url: str = DEFAULT_START_URL
    max_pages: int = 1
    details: bool = False
    concurrency: int = 3
    delay: float = 1.0
    retries: int = 3
    backoff: float = 1.0
    timeout_ms: int = 20_000
    headless: bool = True
    user_agent: str = "playwright-books-scraper/1.0 (portfolio demo)"


async def goto_with_retry(page: Page, url: str, cfg: CrawlConfig) -> None:
    """Open a URL; retry timeouts and 5xx with exponential backoff, fail fast on 4xx."""
    for attempt in range(1, cfg.retries + 1):
        try:
            response = await page.goto(url, wait_until="domcontentloaded", timeout=cfg.timeout_ms)
            status = response.status if response else 0
            if 400 <= status < 500:
                raise PermanentError(f"HTTP {status} for {url}")
            if status >= 500 or status == 0:
                raise PlaywrightError(f"HTTP {status} for {url}")
            return
        except PermanentError:
            raise
        except PlaywrightError as exc:
            if attempt == cfg.retries:
                raise
            wait = cfg.backoff * 2 ** (attempt - 1)
            log.warning("attempt %d/%d failed (%s); retrying in %.1fs", attempt, cfg.retries, exc, wait)
            await asyncio.sleep(wait)


async def scrape_listing(page: Page) -> tuple[list[Book], Optional[str]]:
    """Read every book card on the current listing page and the URL of the next page."""
    raw_cards = await page.locator("article.product_pod").evaluate_all(LISTING_JS)
    books = []
    for card in raw_cards:
        price, currency = parse_price(card["price"])
        in_stock, _ = parse_stock(card["availability"])
        books.append(Book(
            title=clean_text(card["title"]),
            url=urljoin(page.url, card["href"]),
            price=price,
            currency=currency,
            rating=parse_rating(card["rating"]),
            in_stock=in_stock,
            image_url=urljoin(page.url, card["image"]),
        ))
    next_link = page.locator("li.next > a")
    next_url = urljoin(page.url, await next_link.get_attribute("href")) if await next_link.count() else None
    return books, next_url


async def enrich_with_details(context: BrowserContext, book: Book, cfg: CrawlConfig,
                              semaphore: asyncio.Semaphore) -> None:
    """Open the book's own page and add UPC, category, stock count, reviews and description."""
    async with semaphore:
        page = await context.new_page()
        try:
            await goto_with_retry(page, book.url, cfg)
            data = await page.evaluate(DETAIL_JS)
            rows = data["rows"]
            book.upc = rows.get("UPC")
            book.category = data["category"]
            _, book.stock_count = parse_stock(rows.get("Availability"))
            book.reviews = parse_int(rows.get("Number of reviews"))
            book.description = clean_text(data["description"]) or None
        except (PlaywrightError, PermanentError) as exc:
            book.error = str(exc).splitlines()[0]
            log.error("detail page failed for %r: %s", book.title, book.error)
        finally:
            await page.close()
            await asyncio.sleep(cfg.delay)


async def crawl(cfg: CrawlConfig) -> list[Book]:
    async with async_playwright() as pw:
        browser = await pw.chromium.launch(headless=cfg.headless)
        context = await browser.new_context(user_agent=cfg.user_agent)
        # Skip images and fonts: faster runs and less load on the site.
        await context.route("**/*", lambda route: route.abort()
                            if route.request.resource_type in BLOCKED_RESOURCES else route.continue_())
        page = await context.new_page()

        books: list[Book] = []
        url: Optional[str] = cfg.start_url
        pages_done = 0
        while url and pages_done < cfg.max_pages:
            await goto_with_retry(page, url, cfg)
            page_books, url = await scrape_listing(page)
            books.extend(page_books)
            pages_done += 1
            log.info("listing page %d: %d books (total %d)", pages_done, len(page_books), len(books))
            if url and pages_done < cfg.max_pages:
                await asyncio.sleep(cfg.delay)

        if cfg.details and books:
            semaphore = asyncio.Semaphore(cfg.concurrency)
            await asyncio.gather(*(enrich_with_details(context, b, cfg, semaphore) for b in books))

        await browser.close()
        return books
