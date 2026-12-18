# UK Steel Quota & Tariff Report Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** A public `nightingalehq/steel-quota-tracker` repo holding a PBIP (TMDL + PBIR) report on UK steel quotas and tariffs, fed by a validated daily Python collector and live tariff queries, with CI/CD validation workflows.

**Architecture:** `collect/` (Python, stdlib + `requests`) pulls the UK Trade Tariff API v2, normalises to CSVs in `data/`, validates, and appends daily snapshots. The semantic model imports those CSVs through a `DataPath` parameter and calls `commodities/{code}` live for tariff measures. GitHub Actions run collection, PR checks and (disabled) refresh.

**Tech Stack:** Python 3.12, requests, pytest, ruff; TMDL/PBIR (PBIP); GitHub Actions; gitleaks; Dependabot.

**Spec:** `docs/superpowers/specs/2026-12-18-uk-steel-quota-report-design.md` (incl. Addendum: org repo, branding, CI).

## Global Constraints
- API base `https://www.trade-tariff.service.gov.uk/api/v2`, header `Accept: application/vnd.uktt.v2`; token URL `https://auth.id.trade-tariff.service.gov.uk/oauth2/token` (client_credentials). Token optional; fall back to anonymous and log it.
- `quotas/search` needs `goods_nomenclature_item_id` + `day`/`month`/`year`; page with `per_page=100` and `page` until `meta.pagination` is exhausted.
- Status thresholds: OPEN < 70% used, WATCH ≥ 70%, CRITICAL ≥ 90%, EXHAUSTED balance ≤ 0. Used = initial_volume − balance. Days to Exhaustion blank with < 7 snapshots in period.
- Validator: fail if row count drops > 20% vs previous run; fail on schema change; unmapped categories warn only. On failure keep last good data.
- Brand: bg `#32333D`, primary/headers `#FFBA49`, text `#FFFFFF`, secondary `#DB6607`, Roboto headers and body.
- Secrets only in gitignored `.env` and GitHub secrets. No secret value in any committed file, log or workflow. `cache.abf` and `.env` gitignored.
- Repo public, org `nightingalehq`, name `steel-quota-tracker`. Publish to Power BI service is out of scope; refresh workflow ships disabled.
- Cannot run Power BI Desktop here: TMDL/PBIR checked structurally by `tools/check_pbip.py`.

## Review Focus
- Balance above initial volume after a carry-over transfer (Barrett shows "−18.3% used"): % Used may be negative; status OPEN; validator allows it only when a transfer event exists.
- Same definition returned for several commodity codes: collector dedupes on `quota_definition_sid`.
- Token endpoint down or secret invalid: collector falls back to anonymous and exits 0 with a warning in `run_status.json`.
- Quota in a non-kg unit or with null balance: kept, flagged `unit != kg`; excluded from % Used with a visible "n/a".
- Quarter rollover: new definition sids start on the 1st; snapshots keyed by sid so burn-down resets cleanly; empty API result for a code is normal, but zero rows overall fails validation.

---

### Task 1: Scaffold, repo hygiene and API client
**Files:** Create `.gitignore`, `.env.example`, `requirements.txt`, `requirements-dev.txt`, `pyproject.toml`, `collect/__init__.py`, `collect/ttapi.py`, `tests/test_ttapi.py`, `tests/fixtures/quotas_7208100000.json` (the saved response from the recon call).
**Interfaces:** Produces `get_token(client_id: str|None, client_secret: str|None, session) -> str|None`; `fetch_quota_pages(code: str, on: date, session, token: str|None) -> list[dict]` (each dict is one page's JSON); `BASE_URL`.
- [ ] `git init -b main`; `.gitignore` covers `.env`, `*.abf`, `.pbi/cache.abf`, `localSettings.json`, `__pycache__`.
- [ ] Test `test_fetch_quota_pages_follows_pagination`: stub session returns the fixture with `total_count=7, per_page=5` then page 2; assert 2 pages returned and `per_page=100` and date params sent.
- [ ] Test `test_get_token_returns_none_without_credentials` and `test_get_token_falls_back_on_http_error` (assert None, no raise).
- [ ] Run `pytest tests/test_ttapi.py` → FAIL; implement; → PASS. Commit.

### Task 2: Discovery of steel commodity codes
**Files:** Create `collect/discover.py`, `reference/steel_commodities.csv`, `tests/test_discover.py`.
**Interfaces:** Consumes Task 1 client. Produces `discover_codes(session, token) -> list[str]` (10-digit codes under chapters 72 and 73 with ≥1 quota) and `missing_order_numbers(found: set[str], known: set[str]) -> set[str]`.
- [ ] Test `test_missing_order_numbers_reports_gap` with `known={"058600","058601"}`, `found={"058600"}` → `{"058601"}`.
- [ ] Implement by walking `chapters/72` and `chapters/73` → headings → commodities, then probing `quotas/search`; keep codes with data. Run once for real, write the CSV, record in the run which `0586xx` order numbers were seen. Commit.

### Task 3: Normalise to tables
**Files:** Create `collect/normalise.py`, `tests/test_normalise.py`.
**Interfaces:** Produces `to_tables(pages: list[dict], category_map: dict[str,str]) -> dict[str, list[dict]]` with keys `quota_definitions` (sid, order_number, category, initial_volume, balance, used, pct_used, status, unit, valid_from, valid_to, last_allocation_date), `quota_origins` (order_number, geo_id, geo_name, excluded_geo_ids), `quota_commodities` (order_number, commodity_code, description), `quota_transfers` (sid, closing_date, transferred_amount).
- [ ] Tests using the fixture: `test_definitions_deduped_by_sid`; `test_status_thresholds` parametrised at 69.9/70/89.9/90 % and balance 0 → EXHAUSTED; `test_negative_pct_used_when_balance_exceeds_initial`; `test_unmapped_category_is_labelled_Unmapped`; `test_non_kg_unit_gets_null_pct`.
- [ ] Implement; PASS; commit.

### Task 4: Category reference
**Files:** Create `reference/categories.csv` (order_number, category_id, category_name), `reference/README.md`.
- [ ] Build from the 0586xx order numbers found in Task 2 and the government Cat 1–28 scheme; name categories in our own words (list in Barrett screenshot: 1, 4, 5, 6, 7, 12A, 12B, 13, 14, 15, 16, 17, 19, 20, 21, 25A, 25B, 26, 27, 28). Anything unmappable stays absent (shows "Unmapped"). README states this is our mapping, needs owner review. Commit.

### Task 5: Validator
**Files:** Create `collect/validate.py`, `tests/test_validate.py`.
**Interfaces:** Produces `validate(new: dict[str,list[dict]], previous: dict[str,list[dict]]|None) -> ValidationResult` with `.ok: bool`, `.errors: list[str]`, `.warnings: list[str]`.
- [ ] Tests: `test_fails_on_row_drop_over_20_percent`, `test_fails_on_missing_column`, `test_fails_when_zero_definitions`, `test_balance_over_initial_ok_only_with_transfer`, `test_unmapped_category_warns_not_fails`, `test_first_run_without_previous_passes`.
- [ ] Implement; PASS; commit.

### Task 6: Collector CLI, history and run status
**Files:** Create `collect/collect.py`, `tests/test_collect.py`, `data/` (generated).
**Interfaces:** Consumes Tasks 1–5. Produces `python -m collect.collect [--date YYYY-MM-DD] [--out data]`; writes CSVs, `data/history/quota_snapshots.csv` (date, sid, balance — append, idempotent per date) and `data/run_status.json` (run_at, as_of, ok, row_counts, previous_row_counts, warnings, errors, auth_mode). Exit code 1 on validation failure, leaving prior CSVs untouched.
- [ ] Tests with a stubbed API: `test_failed_validation_leaves_previous_data`, `test_history_append_is_idempotent_per_date`, `test_anonymous_fallback_recorded_in_status`.
- [ ] Implement; run for real with `.env` creds to produce first `data/`; commit data. Check no secret appears in `data/` (grep).

### Task 7: Semantic model (TMDL)
**Files:** Create `SteelQuotas.pbip`, `SteelQuotas.SemanticModel/{definition.pbism,definition/model.tmdl,relationships.tmdl,expressions.tmdl,tables/*.tmdl}`.
**Interfaces:** Tables `Quota`, `QuotaSnapshot`, `Origin`, `Commodity`, `Category`, `Date`, `RunStatus`, `Threshold`; parameter `DataPath` (default raw URL `https://raw.githubusercontent.com/nightingalehq/steel-quota-tracker/main/data/`); measures `Volume`, `Balance`, `Used`, `% Used`, `Status`, `Days to Exhaustion`, `Data As Of`, `Rows Last Run` as in the spec.
- [ ] Hand-write TMDL; star schema relationships; `Status` and `Days to Exhaustion` per Global Constraints; Roboto not needed here.
- [ ] Failing then passing `tools/check_pbip.py` (Task 10) on TMDL. Commit.

### Task 8: Live tariff query
**Files:** Create `SteelQuotas.SemanticModel/definition/tables/TariffMeasure.tmdl` + function in `expressions.tmdl`.
- [ ] M function `GetMeasures(code)` using `Web.Contents("https://www.trade-tariff.service.gov.uk", [RelativePath="api/v2/commodities/"&code, Headers=[Accept="application/vnd.uktt.v2"]])`, anonymous, UK-wide, keeping third-country duty, safeguard/quota and anti-dumping measure types. Codes from `Commodity`. Verify the JSON shape against a real response and pin fields in a fixture. Commit.

### Task 9: Report (PBIR), theme and imagery
**Files:** Create `SteelQuotas.Report/{definition.pbir,definition/report.json,pages/*/page.json,pages/*/visuals/*/visual.json,StaticResources/SharedResources/BaseThemes/NightingaleSteel.json,StaticResources/RegisteredResources/*.jpg}`, `ATTRIBUTION.md`.
- [ ] Theme JSON with brand colours and Roboto; separate status colours with labels.
- [ ] Pages: Category overview (card per category with % used, status, origins-at-risk; search slicer), Origin drill-through, Tariff measures, Data health (as-of, rows vs last run, run result, auth mode). Footer disclaimer and Open Government Licence v3.0 text.
- [ ] Source 2–3 photos of metals/manufacturing from Wikimedia Commons or Unsplash with permissive licences, no crowds; record URL, author, licence in `ATTRIBUTION.md`. If none can be fetched, ship without photos and say so.
- [ ] `tools/check_pbip.py` passes on the report. Commit.

### Task 10: PBIP structure checker
**Files:** Create `tools/check_pbip.py`, `tests/test_check_pbip.py`.
**Interfaces:** Produces `check(root: Path) -> list[str]` (empty = OK): all JSON parses and has `$schema`; `.pbip` and `.pbir` point to existing folders; every visual's field refs name an existing table/column/measure in the TMDL; relationships reference existing columns; no `cache.abf` tracked.
- [ ] Tests build tiny broken trees in `tmp_path` and assert the exact error text for each rule. Implement; PASS; commit. (Written before Tasks 7–9 are finished; used by them.)

### Task 11: Workflows and automation
**Files:** Create `.github/workflows/{ci.yml,collect.yml,refresh.yml}`, `.github/dependabot.yml`, `.github/CODEOWNERS`, `.github/pull_request_template.md`.
- [ ] `ci.yml` on PR/push: ruff, pytest, `python tools/check_pbip.py .`, gitleaks, plus a job that re-validates committed `data/`. Ignore PRs touching only `data/` for the heavy jobs.
- [ ] `collect.yml`: cron `0 5 * * *` + `workflow_dispatch`; runs collector with `TT_CLIENT_ID`/`TT_CLIENT_SECRET`; commits `data/` to main with `GITHUB_TOKEN`; on failure opens/updates an issue labelled `data-validation`.
- [ ] `refresh.yml`: `workflow_dispatch` only, guarded by `if: vars.ENABLE_REFRESH == 'true'`, calls Power BI REST refresh using `PBI_*` secrets. Dependabot for pip and github-actions weekly. Validate YAML with `actionlint`. Commit.

### Task 12: Documentation
**Files:** Create `README.md`.
- [ ] README: what it is, data sources and licence, quick start (`.env`, `python -m collect.collect`, open `SteelQuotas.pbip`), map of repo parts to deck slides, notes that "SteelPrices" slides are illustrative, known limits (not opened in Desktop by the author; category mapping needs review). Commit.

### Task 13: Verify, publish and push
- [ ] Run full `pytest`, `ruff`, `check_pbip.py`, `actionlint`, secret grep over the tree; show output.
- [ ] `gh auth status`; if not authenticated, stop and ask the user to run `! gh auth login`.
- [ ] `gh repo create nightingalehq/steel-quota-tracker --public --source . --push` (create, then confirm visibility and org).
- [ ] Set secrets from `.env` without echoing: `gh secret set TT_CLIENT_ID` and `TT_CLIENT_SECRET` (`--repo nightingalehq/steel-quota-tracker`), stdin from file.
- [ ] Trigger `collect.yml` manually; confirm it passes and that the log shows no secret. Enable branch protection on `main` (PR + CI required) if permitted.
- [ ] Tell the user the repo URL and the rotation recommendation for the pasted secret.
