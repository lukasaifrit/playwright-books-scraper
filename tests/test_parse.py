import pytest

from scraper.parse import clean_text, parse_int, parse_price, parse_rating, parse_stock


@pytest.mark.parametrize("text, expected", [
    ("£51.77", (51.77, "GBP")),
    ("Â£51.77", (51.77, "GBP")),       # mojibake seen when a page is decoded with the wrong charset
    ("  $ 9.99 ", (9.99, "USD")),
    ("12,50 €", (12.5, "EUR")),
    ("free", (None, None)),
    (None, (None, None)),
])
def test_parse_price(text, expected):
    assert parse_price(text) == expected


@pytest.mark.parametrize("css, expected", [
    ("star-rating Three", 3),
    ("star-rating five", 5),
    ("star-rating", None),
    (None, None),
])
def test_parse_rating(css, expected):
    assert parse_rating(css) == expected


@pytest.mark.parametrize("text, expected", [
    ("In stock (22 available)", (True, 22)),
    ("\n    In stock\n", (True, None)),
    ("Out of stock", (False, 0)),
    ("", (False, None)),
])
def test_parse_stock(text, expected):
    assert parse_stock(text) == expected


def test_clean_text_and_int():
    assert clean_text("  a \n  b\t c ") == "a b c"
    assert parse_int("Reviews: 7") == 7
    assert parse_int(None) is None
