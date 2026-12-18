# UK Steel Quota & Tariff Report — design

Status: draft for approval · 2026-12-18

## Intent and why
A demo-quality, production-shaped Power BI report on UK steel trade measures (tariff-rate quotas and duties), built as a Power BI Project (`.pbip`, TMDL model + PBIR report) under Git. It is the worked example for the Tata Steel workshop "DevOps for Power BI" (Nightingale HQ), so the repo must visibly demonstrate the deck's pipeline: **collect → validate → store → refresh → signals**, plus PR review, themes/templates and bumps (Dependabot). The report content is modelled on Barrett Steel's UK Steel Quota Tracker: category cards with % used and an OPEN / WATCH / CRITICAL / EXHAUSTED status, drill-down by origin country.

Focus is **tariffs and quotas**, not market prices. The deck's placeholder `SteelPrices`/`Prices[Price]`/`Avg HRC Price` is not supported by the API; slides using it are illustrative and the README says so.

## Goals
- Quota status by category and origin, current quarter, with balance, volume, % used, status, last allocation date.
- History/burn-down and predicted exhaustion date from daily snapshots (the API is point-in-time only).
- Tariff view: duty and measure information per steel commodity, queried live.
- "Data health" page: data-as-of date, row counts vs previous run, last run result (deck slide 22 signals).
- Repo demonstrates the DevOps habits: Version, Review, Automate, Monitor.

## Non-goals / anti-goals
- No market prices (HRC indices etc.). No customs/legal advice; footer carries Barrett-style disclaimer and Open Government Licence v3.0 attribution.
- Not a failure-if-pretty: a report that cannot be diffed, rebuilt or refreshed from the repo is a failure even if it looks good.
- No secrets in the repo, ever. No deployment to a Power BI/Fabric workspace in this scope.
- No scraping (the API is the source; Barrett's page is design reference only).

## Constraints
- Source: UK Trade Tariff API v2 (`https://www.trade-tariff.service.gov.uk/api/v2`, header `Accept: application/vnd.uktt.v2`). Public endpoints answered without a token; an OAuth client-credentials token (auth.id.trade-tariff.service.gov.uk) was obtained successfully. Collector uses the token if `TT_CLIENT_ID`/`TT_CLIENT_SECRET` are set, else falls back to anonymous (call it out in logs).
- `GET /quotas/search?goods_nomenclature_item_id=…&day=&month=&year=&per_page=` returns quota definitions (order number `0586xx`, initial_volume, balance, status, validity, last_allocation_date) with included order numbers, origins/geographical areas (+exclusions), commodities and closed-and-transferred events. Page size defaults to 5; collector must page and set `per_page`. Unauthenticated `order_number=` and `year=` only queries returned nothing; date params are required.
- Steel quotas are quarterly since July 2026 (current: 2026-10-01 to 2026-12-31).
- The API has no "Cat 1…28" categories. A hand-maintained `reference/categories.csv` maps order number → category, built from Barrett's 21+ category names and the API's commodity codes, flagged as our own mapping that needs owner review.
- Authoring is on Linux/WSL; Power BI Desktop (Windows) can't be run here. TMDL/PBIR are hand-written and checked structurally (JSON schema, parse, relationship/name consistency); the user confirms by opening in Desktop.
- Client secret was pasted in chat: treat as exposed, recommend rotation. Stored only in gitignored `.env` locally and GitHub secrets in CI.

## Approaches considered
1. Python collector writing CSV snapshots to the repo, PBIP imports files. Gives history, validation, signals; matches deck.
2. Power Query calls the API directly. Simple but no history, validation or signals; paging/auth in M.
3. **Hybrid (chosen by the user):** option 1 for quotas, plus live Power Query for tariff/duty measures per commodity. Trade-off: one more source and a Web.Contents refresh path to keep working, in exchange for showing both patterns side by side in the workshop.

## Design (decisions made with the user)
- **Quota data (collector):** `collect/collect.py` pages `quotas/search` for each steel commodity code in `reference/steel_commodities.csv` (chapters 72/73 codes used by quotas, derived from the API), de-duplicates definitions, and writes `data/quota_definitions.csv`, `quota_origins.csv`, `quota_commodities.csv`, `quota_transfers.csv`, plus appends `data/history/quota_snapshots.csv` (date, definition id, balance). `collect/validate.py` checks schema, row-count drop >20% vs previous run, value ranges (balance ≤ volume, etc.) and writes `data/run_status.json`; failure keeps last good data.
- **Tariff data (live):** a Power Query function in the model calls `commodities/{code}` and measures for the codes in the commodity table, anonymous web source. Exact measure fields to be settled in the plan.
- **Model (TMDL):** star schema — `Quota` (fact: definition), `QuotaSnapshot` (fact: daily balance), `Origin`/`Geography`, `Commodity`, `Category`, `Date`, `RunStatus`, `Measure` (tariff). Parameter `DataPath` (local folder in dev, raw GitHub URL in prod). Measures: Volume, Balance, Used, % Used, Status (OPEN <70%, WATCH ≥70%, CRITICAL ≥90% or exhaustion imminent, EXHAUSTED at zero), Days to Exhaustion, Data As Of. Thresholds as in Barrett's legend, held in a parameter table.
- **Report (PBIR):** pages — Category overview (cards, search), Origin drill-through, Tariff measures, Data health. Theme in `StaticResources` (Barrett-like dark header and green accent but our own branding; no Barrett logo).
- **Repo:** `SteelQuotas.pbip`, `.Report/`, `.SemanticModel/`, `collect/`, `data/`, `reference/`, `.github/workflows/{collect,validate-pr}.yml`, `refresh` workflow present but disabled until secrets exist, `dependabot.yml`, `.gitignore` (cache.abf, `.env`), `.env.example`, README mapping each part to deck slides, theme versioned.
- **Tests:** pytest for collector parsing and validator against saved API fixtures.

## Left to the builder
Exact CSV columns, DAX details, visual layout/sizing, Python packaging, fixture selection, status for the "exhaustion imminent" rule, naming of categories beyond the 21 shown, workflow YAML specifics.

## Calls made after the builder check (assistant's decisions, open to correction)
- **Live tariff query must refresh in the Service, not just Desktop.** Use `Web.Contents` with a static base URL plus `RelativePath`, one call per distinct commodity code, anonymous, `Query` for dates. The code list is limited to commodity codes that appear in quotas (read from the collector CSV), so the call count equals that list, not all of chapters 72/73. Publishing to the Service is out of scope, so the Service path is built to the documented pattern but untested.
- **Tariff measure scope:** UK-wide only (no Northern Ireland). Show third-country (MFN) duty, safeguard/quota measures and anti-dumping/countervailing duties, as a flat commodity × origin table. Preferential rates are out unless trivial to add.
- **Quota discovery:** the collector first enumerates steel commodity codes under chapters 72/73 via the commodities endpoints, queries `quotas/search` for each, and unions the results into `reference/steel_commodities.csv` plus a completeness check (known order numbers `0586xx` must all appear). Done as an explicit plan task.
- **Categories:** the Cat 1–28 numbering is the government's own scheme, so we use it, with our own wording of the names. Order numbers with no category show as "Unmapped" and raise a validator warning (not a failure).
- **Used and burn-down:** `Used = initial_volume − balance`; `% Used = Used / initial_volume`. Days to Exhaustion is blank until a quota has at least 7 snapshots in its current period.
- **Collect cadence and commits:** daily at 05:00 UTC, the workflow commits `data/` to `main` using `GITHUB_TOKEN`; PR validation ignores changes that touch only `data/`. History CSV grows ~one row per definition per day, which is small; it's rolled into a yearly file if needed.

## Decided by the user
- The GitHub repo is **public**. Prod `DataPath` is the raw GitHub URL of `data/`. Because the repo is public, the committed data must contain only public tariff data, and no secret may ever be committed.

## Addendum (user, after approval)
- Repo lives in the **nightingalehq** GitHub organisation, public. Name: `steel-quota-tracker`. The assistant creates it, stores the API client id/secret as GitHub Actions secrets `TT_CLIENT_ID` / `TT_CLIENT_SECRET`, and pushes when the build is verified.
- CI/CD validation workflows wanted: tests, PBIP structure checks, data validation, secret scanning, Dependabot.
- **Branding:** background rgb(50,51,61) `#32333D`; primary and headers rgb(255,186,73) `#FFBA49`; text white; secondary rgb(219,102,7) `#DB6607`. Roboto for headers and body. Practical, friendly, minimalist. Photos of metals and manufacturing, avoiding large groups of people; each image's licence and source recorded in `ATTRIBUTION.md`. This replaces the Barrett-like colours in the design above; Barrett's logo is never used.
- Status colours must stay distinguishable on the dark background, so they are chosen separately from the brand palette (open/watch/critical/exhausted) and also differ by label, not colour alone.
