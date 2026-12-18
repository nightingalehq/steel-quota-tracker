"""Order number → category mapping (our own file, see reference/README.md)."""
from __future__ import annotations

import csv
from pathlib import Path

CATEGORIES_CSV = Path(__file__).resolve().parent.parent / "reference" / "categories.csv"


def load_category_map(path: Path = CATEGORIES_CSV) -> dict[str, str]:
    with open(path, newline="", encoding="utf-8") as f:
        return {r["order_number"]: r["category_id"] for r in csv.DictReader(f)}
