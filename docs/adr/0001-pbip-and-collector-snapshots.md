# 0001 — PBIP project, with a Python collector writing CSV snapshots

Status: accepted (2026-12-18)

Context: the workshop shows DevOps for Power BI: version, review, automate, monitor. The Trade Tariff
API is point-in-time only, so burn-down needs stored history.

Decision: save the report as PBIP (TMDL + PBIR). A scheduled GitHub Action runs `collect/`, validates, and
commits CSV snapshots to `data/`. The model reads them via `DataPath` (raw GitHub URL in prod, local folder in
dev). Tariff duties are queried live from the API instead, to show both patterns.

Consequences: history lives in Git (diffable, free). A public repo means data must be public tariff data only.
Live tariff refresh makes one API call per distinct commodity code (about 180).
