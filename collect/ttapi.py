"""Minimal client for the UK Trade Tariff API v2."""
from __future__ import annotations

import logging
from datetime import date

import requests

BASE_URL = "https://www.trade-tariff.service.gov.uk/api/v2"
TOKEN_URL = "https://auth.id.trade-tariff.service.gov.uk/oauth2/token"
ACCEPT = "application/vnd.uktt.v2"
PER_PAGE = 100
TIMEOUT = 60

log = logging.getLogger(__name__)


def get_token(client_id: str | None, client_secret: str | None, session) -> str | None:
    """OAuth client-credentials token, or None (anonymous) if unavailable."""
    if not client_id or not client_secret:
        return None
    try:
        resp = session.post(
            TOKEN_URL,
            data={
                "grant_type": "client_credentials",
                "client_id": client_id,
                "client_secret": client_secret,
            },
            timeout=TIMEOUT,
        )
        resp.raise_for_status()
        return resp.json()["access_token"]
    except (requests.RequestException, KeyError, ValueError) as exc:  # anonymous fallback; never log the secret
        log.warning("token request failed (%s); continuing anonymously", type(exc).__name__)
        return None


def _headers(token: str | None) -> dict:
    h = {"Accept": ACCEPT}
    if token:
        h["Authorization"] = f"Bearer {token}"
    return h


def _fetch_pages(filters: dict, on: date, session, token: str | None) -> list[dict]:
    pages: list[dict] = []
    page = 1
    while True:
        params = {
            **filters,
            "day": on.day,
            "month": on.month,
            "year": on.year,
            "per_page": PER_PAGE,
            "page": page,
        }
        resp = session.get(
            f"{BASE_URL}/quotas/search", params=params, headers=_headers(token), timeout=TIMEOUT
        )
        resp.raise_for_status()
        body = resp.json()
        pages.append(body)
        pg = body.get("meta", {}).get("pagination", {})
        if page * pg.get("per_page", PER_PAGE) >= pg.get("total_count", 0):
            return pages
        page += 1


def fetch_quota_pages(code: str, on: date, session, token: str | None = None) -> list[dict]:
    """All pages of quotas/search for one commodity code on a date."""
    return _fetch_pages({"goods_nomenclature_item_id": code}, on, session, token)


def fetch_order_pages(order_number: str, on: date, session, token: str | None = None) -> list[dict]:
    """All pages of quotas/search for one quota order number on a date."""
    return _fetch_pages({"order_number": order_number}, on, session, token)
