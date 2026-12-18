from datetime import date

from collect.discover import discover, missing_order_numbers
from tests.test_ttapi import FIX, Resp


class ProbeSession:
    """Returns the fixture only for the order numbers listed in `have`."""

    def __init__(self, have):
        self.have, self.seen = set(have), []

    def get(self, url, params=None, headers=None, timeout=None):
        on = params["order_number"]
        self.seen.append(on)
        if on in self.have:
            return Resp({**FIX, "meta": {"pagination": {"page": 1, "per_page": 5, "total_count": 1}}})
        return Resp({"data": [], "included": [], "meta": {"pagination": {"page": 1, "per_page": 5, "total_count": 0}}})


def test_missing_order_numbers_reports_gap():
    assert missing_order_numbers({"058600"}, {"058600", "058601"}) == {"058601"}


def test_discover_probes_whole_series_and_keeps_hits():
    s = ProbeSession({"058600", "058673"})
    found = discover(date(2026, 12, 18), s, token=None, prefix="0586", span=100)
    assert sorted(found) == ["058600", "058673"]
    assert len(s.seen) == 100 and "058699" in s.seen
    assert len(found["058600"]) == 1  # one page of results
