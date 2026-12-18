import csv
from datetime import date

from collect.collect import run
from tests.test_collect import Stub


def test_collector_writes_category_dimension(tmp_path):
    run(date(2026, 12, 18), tmp_path, Stub(), None, None)
    with open(tmp_path / "categories.csv", newline="") as f:
        rows = list(csv.DictReader(f))
    assert len(rows) == 20 and set(rows[0]) == {"category_id", "category_name", "sort_order"}
    assert rows[0]["category_id"] == "1" and rows[-1]["category_id"] == "28"
    assert [int(r["sort_order"]) for r in rows] == list(range(1, 21))
