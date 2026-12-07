"""Data model for one scraped book."""
from __future__ import annotations

from dataclasses import asdict, dataclass, fields
from typing import Optional


@dataclass
class Book:
    title: str
    url: str
    price: Optional[float]
    currency: Optional[str]
    rating: Optional[int]
    in_stock: bool
    image_url: str
    # Filled from the detail page when --details is used
    category: Optional[str] = None
    upc: Optional[str] = None
    stock_count: Optional[int] = None
    reviews: Optional[int] = None
    description: Optional[str] = None
    error: Optional[str] = None

    def to_dict(self) -> dict:
        return asdict(self)

    @classmethod
    def columns(cls) -> list[str]:
        return [f.name for f in fields(cls)]
