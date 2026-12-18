import copy

import pytest

from collect.normalise import status_for, to_tables
from tests.test_ttapi import FIX


def rows(tables, name, **where):
    return [r for r in tables[name] if all(r[k] == v for k, v in where.items())]


def test_definitions_deduped_by_sid():
    t = to_tables([FIX, FIX], {})
    assert len(t["quota_definitions"]) == 5
    assert len({r["sid"] for r in t["quota_definitions"]}) == 5


@pytest.mark.parametrize(
    "balance,expected",
    [(30.1, "OPEN"), (30, "WATCH"), (10.1, "WATCH"), (10, "CRITICAL"), (0, "EXHAUSTED"), (-5, "EXHAUSTED")],
)
def test_status_thresholds(balance, expected):
    assert status_for(100.0, balance) == expected


def test_definition_row_values():
    r = rows(to_tables([FIX], {}), "quota_definitions", order_number="058600")[0]
    assert r["initial_volume"] == 93750000.0 and r["balance"] == 47618776.243
    assert r["used"] == pytest.approx(46131223.757)
    assert r["pct_used"] == pytest.approx(0.49207, abs=1e-4)
    assert r["status"] == "OPEN" and r["unit"] == "Kilogram (kg)"
    assert (r["valid_from"], r["valid_to"]) == ("2026-10-01", "2026-12-31")
    assert r["last_allocation_date"] == "2026-12-16"


def test_negative_pct_used_when_balance_exceeds_initial():
    r = rows(to_tables([FIX], {}), "quota_definitions", order_number="058602")[0]
    assert r["pct_used"] < 0 and r["status"] == "OPEN"


def test_category_mapped_and_unmapped():
    t = to_tables([FIX], {"058600": "1"})
    assert rows(t, "quota_definitions", order_number="058600")[0]["category"] == "1"
    assert rows(t, "quota_definitions", order_number="058601")[0]["category"] == "Unmapped"


def test_non_kg_unit_gets_null_pct():
    page = copy.deepcopy(FIX)
    page["data"][0]["attributes"]["measurement_unit"] = "Item"
    r = rows(to_tables([page], {}), "quota_definitions", order_number="058600")[0]
    assert r["pct_used"] is None and r["status"] == "N/A"


def test_origins_have_names_and_exclusions():
    t = to_tables([FIX], {})
    eu = rows(t, "quota_origins", order_number="058600")[0]
    assert (eu["geo_id"], eu["geo_name"], eu["excluded_geo_ids"]) == ("1013", "European Union", "")
    other = rows(t, "quota_origins", order_number="058603")[0]
    assert other["geo_id"] == "1100" and other["excluded_geo_ids"] == "IN|KR"
    assert other["geo_name"] == "Countries other than Member States of the European Union"


def test_commodities_and_transfers():
    t = to_tables([FIX], {})
    assert all(len(r["commodity_code"]) == 10 for r in t["quota_commodities"])
    assert {r["order_number"] for r in t["quota_commodities"]} == {
        "058600", "058601", "058602", "058603", "058673"}
    tr = t["quota_transfers"][0]
    assert tr["sid"] == 33232 and tr["transferred_amount"] == pytest.approx(35154140.633)
    assert tr["closing_date"] == "2026-10-28"
