"""Re-validate the committed data/ folder (run in CI). Usage: python -m collect.check_data [dir]"""
from __future__ import annotations

import csv
import json
import re
import sys
from pathlib import Path

from collect.validate import SCHEMA

EXTRA = {
    "categories.csv": ["category_id", "category_name", "sort_order"],
    "history/quota_snapshots.csv": ["date", "sid", "balance"],
}
SECRET_PATTERN = re.compile(r"client_secret|access_token|Bearer\s+ey|BEGIN (?:RSA )?PRIVATE KEY", re.IGNORECASE)


def check_data(data_dir: Path) -> list[str]:
    data_dir = Path(data_dir)
    errors: list[str] = []
    expected = {f"{t}.csv": cols for t, cols in SCHEMA.items()} | EXTRA
    for name, cols in expected.items():
        path = data_dir / name
        if not path.exists():
            errors.append(f"{name}: file missing")
            continue
        with open(path, newline="", encoding="utf-8") as f:
            reader = csv.reader(f)
            header = next(reader, [])
            rows = sum(1 for _ in reader)
        if header != cols:
            errors.append(f"{name}: columns {header} != expected {cols}")
        if rows == 0 and name != "quota_transfers.csv":
            errors.append(f"{name}: no data rows")
    status = data_dir / "run_status.json"
    if not status.exists():
        errors.append("run_status.json: file missing")
    elif json.loads(status.read_text(encoding="utf-8")).get("ok") is not True:
        errors.append("run_status.json: last run did not pass validation")
    for path in data_dir.rglob("*"):
        if path.is_file() and SECRET_PATTERN.search(path.read_text(encoding="utf-8", errors="ignore")):
            errors.append(f"{path.relative_to(data_dir)}: contains secret-like text")
    return errors


if __name__ == "__main__":
    problems = check_data(Path(sys.argv[1]) if len(sys.argv) > 1 else Path("data"))
    print("\n".join(problems) or "data checks passed")
    sys.exit(1 if problems else 0)
