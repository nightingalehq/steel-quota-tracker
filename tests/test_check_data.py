import json
from datetime import date

from collect.check_data import check_data
from collect.collect import run
from tests.test_collect import Stub


def good(tmp_path):
    run(date(2026, 12, 18), tmp_path, Stub(), None, None)
    return tmp_path


def test_good_data_passes(tmp_path):
    assert check_data(good(tmp_path)) == []


def test_missing_file_reported(tmp_path):
    (good(tmp_path) / "quota_origins.csv").unlink()
    assert any("quota_origins.csv" in e and "missing" in e for e in check_data(tmp_path))


def test_header_drift_reported(tmp_path):
    p = good(tmp_path) / "quota_definitions.csv"
    p.write_text(p.read_text().replace("balance", "bal", 1))
    assert any("quota_definitions.csv" in e and "columns" in e for e in check_data(tmp_path))


def test_failed_last_run_reported(tmp_path):
    p = good(tmp_path) / "run_status.json"
    st = json.loads(p.read_text())
    st["ok"] = False
    p.write_text(json.dumps(st))
    assert any("last run" in e for e in check_data(tmp_path))


def test_secret_like_text_reported(tmp_path):
    p = good(tmp_path) / "run_status.json"
    p.write_text(p.read_text().replace('"ok"', '"client_secret": "x", "ok"', 1))
    assert any("secret" in e for e in check_data(tmp_path))


def test_empty_transfers_file_is_allowed(tmp_path):
    from collect.validate import SCHEMA

    p = good(tmp_path) / "quota_transfers.csv"
    p.write_text(",".join(SCHEMA["quota_transfers"]) + "\n")
    assert check_data(tmp_path) == []
