"""Find the steel quota order numbers that exist on a date."""
from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
from datetime import date

from collect.ttapi import fetch_order_pages

DEFAULT_PREFIX = "0586"  # UK steel trade measures series, from July 2026


def missing_order_numbers(found: set[str], known: set[str]) -> set[str]:
    """Order numbers we expected (seen before) that are absent now."""
    return known - found


def discover(
    on: date, session, token: str | None, prefix: str = DEFAULT_PREFIX, span: int = 100,
    workers: int = 4,
) -> dict[str, list[dict]]:
    """Probe prefix00..prefix(span-1); return {order_number: pages} for those with data."""
    width = 6 - len(prefix)
    numbers = [f"{prefix}{i:0{width}d}" for i in range(span)]

    def probe(n: str):
        return n, fetch_order_pages(n, on, session, token)

    with ThreadPoolExecutor(workers) as ex:
        results = list(ex.map(probe, numbers))
    return {n: pages for n, pages in results if any(p.get("data") for p in pages)}
