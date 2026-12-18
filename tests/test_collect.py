import csv
import json
from datetime import date

from collect.collect import run
from tests.test_ttapi import FIX, Resp

EMPTY = {"data": [], "included": [], "meta": {"pagination": {"page": 1, "per_page": 5, "total_count": 0}}}
ONE = {**FIX, "meta": {"pagination": {"page": 1, "per_page": 5, "total_count": 1}}}


class Stub:
    def __init__(self, have=("058600",), token_status=200):
        self.have, self.token_status, self.auth_headers = set(have), token_status, []

    def get(self, url, params=None, headers=None, timeout=None):
        self.auth_headers.append(headers.get("Authorization"))
        return Resp(ONE if params["order_number"] in self.have else EMPTY)

    def post(self, url, data=None, timeout=None):
        return Resp({"access_token": "tok"}, self.token_status)


def read(path):
    with open(path, newline="") as f:
        return list(csv.DictReader(f))


def status(out):
    return json.loads((out / "run_status.json").read_text())


def test_failed_validation_leaves_previous_data(tmp_path):
    assert run(date(2026, 12, 17), tmp_path, Stub(), None, None) == 0
    before = (tmp_path / "quota_definitions.csv").read_text()
    assert run(date(2026, 12, 18), tmp_path, Stub(have=()), None, None) == 1
    assert (tmp_path / "quota_definitions.csv").read_text() == before
    assert status(tmp_path)["ok"] is False and status(tmp_path)["errors"]


def test_history_append_is_idempotent_per_date(tmp_path):
    for d in (date(2026, 12, 17), date(2026, 12, 17)):
        run(d, tmp_path, Stub(), None, None)
    hist = tmp_path / "history" / "quota_snapshots.csv"
    assert len(read(hist)) == 5
    run(date(2026, 12, 18), tmp_path, Stub(), None, None)
    rows = read(hist)
    assert len(rows) == 10 and set(rows[0]) == {"date", "sid", "balance"}


def test_anonymous_fallback_recorded_in_status(tmp_path):
    run(date(2026, 12, 18), tmp_path, Stub(token_status=500), "id", "secret")
    assert status(tmp_path)["auth_mode"] == "anonymous"
    s = Stub()
    run(date(2026, 12, 18), tmp_path, s, "id", "secret")
    assert status(tmp_path)["auth_mode"] == "token" and "Bearer tok" in s.auth_headers
    assert "secret" not in (tmp_path / "run_status.json").read_text()


def test_run_status_records_counts_and_as_of(tmp_path):
    run(date(2026, 12, 18), tmp_path, Stub(), None, None)
    st = status(tmp_path)
    assert st["as_of"] == "2026-12-18" and st["row_counts"]["quota_definitions"] == 5
    assert st["ok"] is True and st["previous_row_counts"] == {}


class DropStub(Stub):
    """Like Stub but hides some order numbers' definitions from the response."""

    def __init__(self, drop, **kw):
        super().__init__(**kw)
        self.drop = set(drop)

    def get(self, url, params=None, headers=None, timeout=None):
        body = super().get(url, params, headers, timeout).json()
        body = {**body, "data": [d for d in body["data"] if d["attributes"]["quota_order_number_id"] not in self.drop]}
        return Resp(body)


def test_vanished_order_number_is_warned_about(tmp_path):
    run(date(2026, 12, 17), tmp_path, Stub(), None, None)
    assert run(date(2026, 12, 18), tmp_path, DropStub(["058673"]), None, None) == 0
    assert any("058673" in w and "missing" in w for w in status(tmp_path)["warnings"])
