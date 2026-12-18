import json
from datetime import date
from pathlib import Path

import requests

from collect.ttapi import BASE_URL, fetch_quota_pages, get_token

FIX = json.loads((Path(__file__).parent / "fixtures" / "quotas_7208100000.json").read_text())


class Resp:
    def __init__(self, payload, status=200):
        self._p, self.status_code = payload, status

    def json(self):
        return self._p

    def raise_for_status(self):
        if self.status_code >= 400:
            raise requests.HTTPError(str(self.status_code))


class FakeSession:
    def __init__(self, get_payloads=(), post_status=200):
        self.get_payloads, self.calls, self.post_status = list(get_payloads), [], post_status

    def get(self, url, params=None, headers=None, timeout=None):
        self.calls.append((url, params, headers))
        return Resp(self.get_payloads.pop(0))

    def post(self, url, data=None, timeout=None):
        return Resp({"access_token": "tok"}, self.post_status)


def test_fetch_quota_pages_follows_pagination():
    page2 = json.loads(json.dumps(FIX))
    page2["meta"]["pagination"]["page"] = 2
    s = FakeSession([FIX, page2])
    pages = fetch_quota_pages("7208100000", date(2026, 12, 18), s, token="tok")
    assert len(pages) == 2
    url, params, headers = s.calls[0]
    assert url == f"{BASE_URL}/quotas/search"
    assert params["goods_nomenclature_item_id"] == "7208100000"
    assert (params["day"], params["month"], params["year"]) == (18, 12, 2026)
    assert params["per_page"] == 100 and s.calls[1][1]["page"] == 2
    assert headers["Authorization"] == "Bearer tok"
    assert headers["Accept"] == "application/vnd.uktt.v2"


def test_get_token_returns_none_without_credentials():
    assert get_token(None, None, FakeSession()) is None


def test_get_token_falls_back_on_http_error():
    assert get_token("id", "secret", FakeSession(post_status=500)) is None


def test_get_token_returns_token():
    assert get_token("id", "secret", FakeSession()) == "tok"
