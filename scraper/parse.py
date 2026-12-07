"""Pure helpers that turn raw page text into clean values (no browser needed, easy to test)."""
from __future__ import annotations

import re
from typing import Optional

CURRENCIES = {"£": "GBP", "$": "USD", "€": "EUR"}
RATING_WORDS = {"one": 1, "two": 2, "three": 3, "four": 4, "five": 5}


def clean_text(value: Optional[str]) -> str:
    """Collapse whitespace and strip; None becomes an empty string."""
    return re.sub(r"\s+", " ", value or "").strip()


def parse_price(text: Optional[str]) -> tuple[Optional[float], Optional[str]]:
    """'£51.77' -> (51.77, 'GBP'). Tolerates mojibake such as 'Â£51.77'."""
    text = clean_text(text)
    match = re.search(r"(\d+(?:[.,]\d+)?)", text)
    if not match:
        return None, None
    amount = float(match.group(1).replace(",", "."))
    currency = next((code for symbol, code in CURRENCIES.items() if symbol in text), None)
    return amount, currency


def parse_rating(css_class: Optional[str]) -> Optional[int]:
    """'star-rating Three' -> 3."""
    for word in clean_text(css_class).lower().split():
        if word in RATING_WORDS:
            return RATING_WORDS[word]
    return None


def parse_stock(text: Optional[str]) -> tuple[bool, Optional[int]]:
    """'In stock (22 available)' -> (True, 22); 'In stock' -> (True, None); 'Out of stock' -> (False, 0)."""
    text = clean_text(text).lower()
    if not text or "out of stock" in text:
        return False, 0 if text else None
    match = re.search(r"(\d+)\s+available", text)
    return "in stock" in text, int(match.group(1)) if match else None


def parse_int(text: Optional[str]) -> Optional[int]:
    match = re.search(r"\d+", clean_text(text))
    return int(match.group()) if match else None
