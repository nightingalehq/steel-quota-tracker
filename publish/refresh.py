"""Trigger a Power BI semantic model refresh as a service principal.

Needs PBI_TENANT_ID, PBI_CLIENT_ID, PBI_CLIENT_SECRET, PBI_WORKSPACE_ID, PBI_DATASET_ID.
"""
from __future__ import annotations

import os
import sys

import requests

REQUIRED = ("PBI_TENANT_ID", "PBI_CLIENT_ID", "PBI_CLIENT_SECRET", "PBI_WORKSPACE_ID", "PBI_DATASET_ID")
SCOPE = "https://analysis.windows.net/powerbi/api/.default"


def refresh_dataset(env, session) -> None:
    missing = [k for k in REQUIRED if not env.get(k)]
    if missing:
        raise SystemExit(f"missing settings: {', '.join(missing)}")
    tok = session.post(
        f"https://login.microsoftonline.com/{env['PBI_TENANT_ID']}/oauth2/v2.0/token",
        data={"grant_type": "client_credentials", "client_id": env["PBI_CLIENT_ID"],
              "client_secret": env["PBI_CLIENT_SECRET"], "scope": SCOPE},
        timeout=60,
    )
    tok.raise_for_status()
    resp = session.post(
        f"https://api.powerbi.com/v1.0/myorg/groups/{env['PBI_WORKSPACE_ID']}"
        f"/datasets/{env['PBI_DATASET_ID']}/refreshes",
        json={"notifyOption": "NoNotification"},
        headers={"Authorization": f"Bearer {tok.json()['access_token']}"},
        timeout=60,
    )
    resp.raise_for_status()


if __name__ == "__main__":
    refresh_dataset(os.environ, requests.Session())
    print("refresh requested")
    sys.exit(0)
