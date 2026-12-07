"""Write results to CSV, JSON and Excel, and print a short summary."""
from __future__ import annotations

import csv
import json
from collections import Counter
from pathlib import Path

from openpyxl import Workbook
from openpyxl.styles import Font
from openpyxl.utils import get_column_letter

from .models import Book


def write_csv(books: list[Book], path: Path) -> Path:
    with path.open("w", newline="", encoding="utf-8-sig") as f:  # utf-8-sig opens cleanly in Excel
        writer = csv.DictWriter(f, fieldnames=Book.columns())
        writer.writeheader()
        writer.writerows(b.to_dict() for b in books)
    return path


def write_json(books: list[Book], path: Path) -> Path:
    path.write_text(json.dumps([b.to_dict() for b in books], ensure_ascii=False, indent=2), encoding="utf-8")
    return path


def write_xlsx(books: list[Book], path: Path) -> Path:
    wb = Workbook()
    ws = wb.active
    ws.title = "Books"
    columns = Book.columns()
    ws.append(columns)
    for cell in ws[1]:
        cell.font = Font(bold=True)
    for book in books:
        ws.append([book.to_dict()[c] for c in columns])
    ws.freeze_panes = "A2"
    ws.auto_filter.ref = ws.dimensions
    price_col = columns.index("price") + 1
    for row in ws.iter_rows(min_row=2, min_col=price_col, max_col=price_col):
        row[0].number_format = "0.00"
    for i, name in enumerate(columns, start=1):
        longest = max([len(name)] + [len(str(ws.cell(r, i).value or "")) for r in range(2, ws.max_row + 1)])
        ws.column_dimensions[get_column_letter(i)].width = min(longest + 2, 60)
    wb.save(path)
    return path


WRITERS = {"csv": write_csv, "json": write_json, "xlsx": write_xlsx}


def export(books: list[Book], out_stem: Path, formats: list[str]) -> list[Path]:
    out_stem.parent.mkdir(parents=True, exist_ok=True)
    return [WRITERS[fmt](books, out_stem.with_suffix(f".{fmt}")) for fmt in formats]


def summary(books: list[Book]) -> str:
    if not books:
        return "No books scraped."
    prices = [b.price for b in books if b.price is not None]
    ratings = Counter(b.rating for b in books if b.rating)
    stars = ", ".join(f"{r}★: {ratings[r]}" for r in sorted(ratings))
    errors = sum(1 for b in books if b.error)
    lines = [
        f"Books scraped : {len(books)}",
        f"Average price : {sum(prices) / len(prices):.2f} {books[0].currency or ''}".rstrip() if prices else "Average price : n/a",
        f"Ratings       : {stars or 'n/a'}",
        f"In stock      : {sum(b.in_stock for b in books)}",
    ]
    if errors:
        lines.append(f"Detail errors : {errors} (see the 'error' column)")
    return "\n".join(lines)
