# UK Steel Quota Tracker

A Power BI report on UK steel trade-measure quotas and tariffs, built as a **Power BI Project** (PBIP:
TMDL semantic model + PBIR report) with a validated daily data collector and CI. It is the worked example for
the workshop *DevOps for Power BI*.

- **Quotas:** a Python collector reads the [UK Trade Tariff API](https://docs.trade-tariff.service.gov.uk/),
  validates it, and commits CSV snapshots to `data/` every day. Snapshots give burn-down history.
- **Tariffs:** duty and quota measures per commodity are queried live from the same API in Power Query.
- **Report pages:** Overview (status by category), Origins, Tariffs, Data health.
- Not advice: figures may lag HMRC by up to 24 hours. Contains public sector information under the
  [Open Government Licence v3.0](https://www.nationalarchives.gov.uk/doc/open-government-licence/version/3/).

## Quick start
1. Open `SteelQuotas.pbip` in Power BI Desktop (Windows). The `DataPath` parameter points at this repo's raw
   `data/` URL. To work offline set it to a local folder ending in `\`, for example `C:\code\steel-quota-tracker\data\`.
2. To refresh data yourself: `python -m venv .venv && .venv/bin/pip install -r requirements-dev.txt`,
   copy `.env.example` to `.env` (credentials are optional; the public API works anonymously), then `make collect`.
3. Before a pull request run `make check` (ruff, pytest, PBIP structure check, committed-data check).

## How it maps to the workshop
| Deck topic | Where |
|---|---|
| PBIP, PBIR, TMDL (slides 7–9) | `SteelQuotas.SemanticModel/`, `SteelQuotas.Report/`, `tools/check_pbip.py` |
| Shared theme (slide 11) | `SteelQuotas.Report/StaticResources/RegisteredResources/NightingaleSteel.json` |
| Branches, PRs, checks (14) | `.github/workflows/ci.yml`, `.github/pull_request_template.md`, `CODEOWNERS` |
| Collect, validate, store (20–21) | `collect/`, `.github/workflows/collect.yml`, `data/` |
| Learning signals (22) | `data/run_status.json`, the *Data health* page, validator rules in `collect/validate.py` |
| Bumps (23) | `.github/dependabot.yml` |
| Guardrails (24) | identified user agent, secrets only in GitHub secrets, gitleaks in CI |
| Refresh and publish | `publish/refresh.py`, `.github/workflows/refresh.yml` (switched off by default) |

The deck's `SteelPrices` / `Avg HRC Price` examples are illustrative: the Trade Tariff API has tariffs and
quotas, not market prices.

## Setup in GitHub
- Secrets for collection (optional): `TT_CLIENT_ID`, `TT_CLIENT_SECRET`.
- To enable refresh: set repo variable `ENABLE_REFRESH=true` and secrets `PBI_TENANT_ID`, `PBI_CLIENT_ID`,
  `PBI_CLIENT_SECRET`, `PBI_WORKSPACE_ID`, `PBI_DATASET_ID` (a service principal with access to the workspace).
- Publishing to the Power BI service is not set up here. Publish to web must be enabled by a tenant admin.

## Known limits
- Authored without Power BI Desktop. The model and report validate against Microsoft's JSON schemas and the
  repo's own checks, but open the project in Desktop to confirm it loads and the visuals look right.
- `reference/categories.csv` is our own mapping of order numbers to categories and needs owner review.
- Roboto must be installed on the viewing machine; the Power BI service falls back to a default font.
- Live tariff refresh makes about 180 anonymous API calls. The `TariffMeasure` query reads codes from the data
  repo and calls gov.uk, so Power BI may ask you to set both data sources to the *Public* privacy level (or ignore
  privacy levels for this file). A 404 or 429 for one code gives no rows for that code rather than failing the refresh.

See `docs/superpowers/specs/` for the design, `docs/adr/` for decisions and `AGENTS.md` for working with AI agents.
