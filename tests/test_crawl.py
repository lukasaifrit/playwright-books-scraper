"""End-to-end tests against a local copy of the site structure: no internet needed."""
import asyncio
import csv
import json
import threading
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import pytest
from openpyxl import load_workbook

from scraper.crawl import CrawlConfig, crawl
from scraper.export import export, summary

FIXTURES = Path(__file__).parent / "fixtures"


class FlakyHandler(SimpleHTTPRequestHandler):
    """Serves the fixtures; page-2 answers 503 once to exercise the retry logic."""
    hits: dict = {}

    def do_GET(self):
        FlakyHandler.hits[self.path] = FlakyHandler.hits.get(self.path, 0) + 1
        if self.path.endswith("page-2.html") and FlakyHandler.hits[self.path] == 1:
            self.send_error(503, "Service Unavailable")
            return
        super().do_GET()

    def log_message(self, *args):
        pass


@pytest.fixture(scope="module")
def site():
    FlakyHandler.hits = {}
    server = ThreadingHTTPServer(("127.0.0.1", 0), partial(FlakyHandler, directory=str(FIXTURES)))
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    yield f"http://127.0.0.1:{server.server_port}"
    server.shutdown()


def run(cfg):
    return asyncio.run(crawl(cfg))


def test_follows_pagination_and_parses_cards(site):
    books = run(CrawlConfig(start_url=f"{site}/catalogue/page-1.html", max_pages=5, delay=0, backoff=0.1))
    assert [b.title for b in books] == ["The Quiet Signal", "Notes on Room Acoustics: A Field Guide", "Midnight Cables"]
    first = books[0]
    assert (first.price, first.currency, first.rating, first.in_stock) == (12.5, "GBP", 3, True)
    assert first.url == f"{site}/catalogue/the-quiet-signal_3/index.html"
    assert books[2].in_stock is False
    assert FlakyHandler.hits["/catalogue/page-2.html"] == 2  # first try got 503, retry succeeded


def test_max_pages_limit(site):
    books = run(CrawlConfig(start_url=f"{site}/catalogue/page-1.html", max_pages=1, delay=0))
    assert len(books) == 2


def test_details_enrich_and_errors_are_recorded(site):
    books = run(CrawlConfig(start_url=f"{site}/catalogue/page-1.html", max_pages=5, details=True,
                            delay=0, backoff=0.1, concurrency=2))
    by_title = {b.title: b for b in books}
    acoustics = by_title["Notes on Room Acoustics: A Field Guide"]
    assert (acoustics.upc, acoustics.category, acoustics.stock_count, acoustics.reviews) == \
           ("a1b2c3d4e5f60002", "Science", 3, 2)
    assert by_title["The Quiet Signal"].description == "A short novel about a radio operator."
    missing = by_title["Midnight Cables"]  # its detail page does not exist
    assert missing.error and "404" in missing.error
    assert acoustics.error is None


def test_export_all_formats(site, tmp_path):
    books = run(CrawlConfig(start_url=f"{site}/catalogue/page-1.html", max_pages=1, delay=0))
    paths = export(books, tmp_path / "books", ["csv", "json", "xlsx"])
    assert [p.suffix for p in paths] == [".csv", ".json", ".xlsx"]
    rows = list(csv.DictReader(paths[0].open(encoding="utf-8-sig")))
    assert rows[1]["title"] == "Notes on Room Acoustics: A Field Guide" and rows[1]["price"] == "48.99"
    assert json.loads(paths[1].read_text(encoding="utf-8"))[0]["rating"] == 3
    sheet = load_workbook(paths[2]).active
    assert sheet["A1"].value == "title" and sheet.max_row == 3
    assert "Books scraped : 2" in summary(books)
