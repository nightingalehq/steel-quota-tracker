"""Collect UK steel quota data, validate it, and write CSV snapshots.

Usage: python -m collect.collect [--date YYYY-MM-DD] [--out data]
Reads TT_CLIENT_ID / TT_CLIENT_SECRET from the environment or a local .env (optional).
Exit code 0 = data replaced, 1 = validation failed (previous data kept).
"""
from __future__ import annotations

import argparse
import csv
import json
import logging
import os
import sys
from datetime import UTC, date, datetime
from pathlib import Path

import requests

from collect.categories import load_categories, load_category_map
from collect.discover import discover, missing_order_numbers
from collect.normalise import to_tables
from collect.ttapi import get_token
from collect.validate import SCHEMA, validate

log = logging.getLogger("collect")


def _read_csv(path: Path) -> list[dict]:
    if not path.exists():
        return []
    with open(path, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def _write_csv(path: Path, columns: list[str], rows: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=columns, lineterminator="\n")
        w.writeheader()
        for r in rows:
            w.writerow({c: ("" if r[c] is None else r[c]) for c in columns})


def _append_history(out: Path, on: date, definitions: list[dict]) -> None:
    path = out / "history" / "quota_snapshots.csv"
    kept = [r for r in _read_csv(path) if r["date"] != on.isoformat()]
    kept += [{"date": on.isoformat(), "sid": d["sid"], "balance": d["balance"]} for d in definitions]
    _write_csv(path, ["date", "sid", "balance"], kept)


def run(
    on: date, out: Path, session, client_id: str | None, client_secret: str | None,
    category_map: dict[str, str] | None = None,
) -> int:
    out = Path(out)
    previous = {t: _read_csv(out / f"{t}.csv") for t in SCHEMA}
    token = get_token(client_id, client_secret, session)
    warnings: list[str] = []
    if client_id and client_secret and token is None:
        warnings.append("token request failed; collected anonymously")

    found = discover(on, session, token)
    pages = [p for ps in found.values() for p in ps]
    tables = to_tables(pages, category_map if category_map is not None else load_category_map())
    result = validate(tables, previous)
    gone = missing_order_numbers(
        {d["order_number"] for d in tables["quota_definitions"]},
        {r["order_number"] for r in previous["quota_definitions"]},
    )
    warnings += [f"{n}: order number missing from this run (was present last run)" for n in sorted(gone)]

    status = {
        "run_at": datetime.now(UTC).isoformat(timespec="seconds"),
        "as_of": on.isoformat(),
        "ok": result.ok,
        "auth_mode": "token" if token else "anonymous",
        "order_numbers": len(found),
        "row_counts": {t: len(r) for t, r in tables.items()},
        "previous_row_counts": {t: len(r) for t, r in previous.items() if r},
        "warnings": warnings + result.warnings,
        "errors": result.errors,
    }
    out.mkdir(parents=True, exist_ok=True)
    if result.ok:
        for table, cols in SCHEMA.items():
            _write_csv(out / f"{table}.csv", cols, tables[table])
        _write_csv(out / "categories.csv", ["category_id", "category_name", "sort_order"], load_categories())
        _append_history(out, on, tables["quota_definitions"])
    (out / "run_status.json").write_text(json.dumps(status, indent=2) + "\n", encoding="utf-8")
    for msg in status["warnings"]:
        log.warning(msg)
    for msg in status["errors"]:
        log.error(msg)
    return 0 if result.ok else 1


def _load_dotenv(path: Path = Path(".env")) -> None:
    if path.exists():
        for line in path.read_text().splitlines():
            if "=" in line and not line.lstrip().startswith("#"):
                k, v = line.split("=", 1)
                os.environ.setdefault(k.strip(), v.strip())


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--date", type=date.fromisoformat, default=date.today())
    ap.add_argument("--out", type=Path, default=Path("data"))
    args = ap.parse_args(argv)
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    _load_dotenv()
    session = requests.Session()
    session.headers["User-Agent"] = "steel-quota-tracker (github.com/nightingalehq/steel-quota-tracker)"
    return run(
        args.date, args.out, session,
        os.environ.get("TT_CLIENT_ID"), os.environ.get("TT_CLIENT_SECRET"),
    )


if __name__ == "__main__":
    sys.exit(main())
