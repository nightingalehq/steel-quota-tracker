"""Order number → category mapping (our own file, see reference/README.md)."""
from __future__ import annotations

import csv
from pathlib import Path

CATEGORIES_CSV = Path(__file__).resolve().parent.parent / "reference" / "categories.csv"


def load_category_map(path: Path = CATEGORIES_CSV) -> dict[str, str]:
    with open(path, newline="", encoding="utf-8") as f:
        return {r["order_number"]: r["category_id"] for r in csv.DictReader(f)}


def load_categories(path: Path = CATEGORIES_CSV) -> list[dict]:
    """Distinct categories in file order, with a 1-based sort_order for report sorting."""
    seen: dict[str, str] = {}
    with open(path, newline="", encoding="utf-8") as f:
        for r in csv.DictReader(f):
            seen.setdefault(r["category_id"], r["category_name"])
    return [
        {"category_id": cid, "category_name": name, "sort_order": i}
        for i, (cid, name) in enumerate(seen.items(), start=1)
    ]
