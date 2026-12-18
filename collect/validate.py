"""Checks run on every collection before data is replaced."""
from __future__ import annotations

from dataclasses import dataclass, field

MAX_DROP = 0.20
# Transfer events only appear weeks into each quarter, so a quarterly reset legitimately empties them.
SEASONAL = {"quota_transfers"}

SCHEMA = {
    "quota_definitions": [
        "sid", "order_number", "category", "initial_volume", "balance", "used", "pct_used",
        "status", "unit", "valid_from", "valid_to", "last_allocation_date",
    ],
    "quota_origins": ["order_number", "geo_id", "geo_name", "excluded_geo_ids"],
    "quota_commodities": ["order_number", "commodity_code", "description"],
    "quota_transfers": ["sid", "closing_date", "transferred_amount"],
}


@dataclass
class ValidationResult:
    errors: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)

    @property
    def ok(self) -> bool:
        return not self.errors


def validate(new: dict[str, list[dict]], previous: dict[str, list[dict]] | None) -> ValidationResult:
    res = ValidationResult()
    for table, cols in SCHEMA.items():
        rows = new.get(table, [])
        for col in cols:
            if rows and any(col not in r for r in rows):
                res.errors.append(f"{table}: missing column '{col}'")
        if previous and previous.get(table) and table not in SEASONAL:
            before, after = len(previous[table]), len(rows)
            if (before - after) / before > MAX_DROP:
                res.errors.append(f"{table}: row count drop {before} -> {after} exceeds 20%")

    if res.errors:  # semantic checks need a sound schema
        return res
    defs = new.get("quota_definitions", [])
    if not defs:
        res.errors.append("quota_definitions: no rows collected")
        return res
    sids = [d["sid"] for d in defs]
    if len(sids) != len(set(sids)):
        res.errors.append("quota_definitions: duplicate sid")

    with_transfer = {t["sid"] for t in new.get("quota_transfers", [])}
    for d in defs:
        if d["category"] == "Unmapped":
            res.warnings.append(f"{d['order_number']}: category Unmapped")
        if d["initial_volume"] and d["balance"] is not None and d["balance"] > d["initial_volume"] \
                and d["sid"] not in with_transfer:
            res.warnings.append(f"{d['order_number']}: balance exceeds initial volume without a transfer event")
    return res
