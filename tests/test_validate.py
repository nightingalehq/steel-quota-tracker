import copy
import json
from pathlib import Path

from collect.normalise import to_tables
from collect.validate import validate

FIX = json.loads((Path(__file__).parent / "fixtures" / "quotas_7208100000.json").read_text())
MAP = {o: "1" for o in ("058600", "058601", "058602", "058603", "058673")}


def tables():
    return to_tables([FIX], MAP)


def test_first_run_without_previous_passes():
    r = validate(tables(), None)
    assert r.ok and r.errors == []


def test_fails_on_row_drop_over_20_percent():
    prev = tables()
    new = tables()
    new["quota_definitions"] = new["quota_definitions"][:3]  # 5 -> 3 = -40%
    r = validate(new, prev)
    assert not r.ok and any("quota_definitions" in e and "drop" in e for e in r.errors)


def test_drop_of_exactly_20_percent_is_allowed():
    prev, new = tables(), tables()
    new["quota_definitions"] = new["quota_definitions"][:4]  # 5 -> 4 = -20%
    assert validate(new, prev).ok


def test_fails_on_missing_column():
    new = tables()
    del new["quota_definitions"][0]["balance"]
    r = validate(new, None)
    assert not r.ok and any("balance" in e for e in r.errors)


def test_fails_when_zero_definitions():
    new = tables()
    new["quota_definitions"] = []
    assert not validate(new, None).ok


def test_balance_over_initial_ok_only_with_transfer():
    new = tables()
    row = next(r for r in new["quota_definitions"] if r["order_number"] == "058602")
    new["quota_transfers"] = [t for t in new["quota_transfers"] if t["sid"] != row["sid"]]
    assert any("058602" in w for w in validate(new, None).warnings)
    new["quota_transfers"].append({"sid": row["sid"], "closing_date": "2026-10-28", "transferred_amount": 1.0})
    assert not any("058602" in w for w in validate(new, None).warnings)


def test_unmapped_category_warns_not_fails():
    new = to_tables([copy.deepcopy(FIX)], {})
    r = validate(new, None)
    assert r.ok and any("Unmapped" in w for w in r.warnings)


def test_duplicate_sid_fails():
    new = tables()
    new["quota_definitions"].append(dict(new["quota_definitions"][0]))
    assert not validate(new, None).ok


def test_quarter_rollover_with_no_transfers_is_not_a_failure():
    prev, new = tables(), tables()
    new["quota_transfers"] = []  # transfers only arrive ~4 weeks into a quarter
    assert prev["quota_transfers"] and validate(new, prev).ok
