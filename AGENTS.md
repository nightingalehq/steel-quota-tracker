# Instructions for coding agents

UK steel quota & tariff report: a Power BI Project (`.pbip`, TMDL model + PBIR report) fed by a
validated Python collector. Source: UK Trade Tariff API v2. Spec and plan: `docs/superpowers/`.

## Commands (run before saying anything is done)
- `make check` — ruff, pytest, PBIP structure check, committed-data check. Same as CI.
- `make collect` — fetch data into `data/` (needs `.env`, optional; the API also works anonymously).
- Run tests once (`pytest -q`), never in watch mode.

## Working in this repo
- Python in `collect/`, `publish/`, `tools/`; tests in `tests/` (write the failing test first).
- The model is `SteelQuotas.SemanticModel/definition/*.tmdl` (tabs, not spaces); the report is
  `SteelQuotas.Report/definition/**` (PBIR JSON). Edit them as text; `tools/check_pbip.py` validates them
  against the vendored Microsoft schemas in `tools/schemas/`.
- Data sources go through the `DataPath` parameter and `GetCsv`/`GetBinary`. No hard-coded URLs in tables.
- Quota categories come from `reference/categories.csv`, which is our own mapping; keep it honest.
- Brand: bg `#32333D`, primary `#FFBA49`, secondary `#DB6607`, white text, Roboto. Status colours are
  separate from the brand palette and always shown with a text label.
- Photos only of metal and manufacturing, no crowds; record each in `ATTRIBUTION.md`.

## Never
- Commit secrets, `.env`, `cache.abf` or `localSettings.json`. Never use `--no-verify`.
- Weaken a check (`tools/check_pbip.py`, `collect/validate.py`, CI) to make a change pass; fix the cause.
- Edit `data/` by hand; it is written by the collector workflow.
- Report a check as passed without the command and its output. A result you did not see counts as not run.

## Reviews and decisions
- Review against `docs/review-checklist.md`. Add an entry when a review finds something it missed.
- Record non-obvious decisions as short ADRs in `docs/adr/`; record gotchas in `docs/lessons-log.md`.
- Conventional commits (`feat:`, `fix:`, `ci:`, `docs:`, `data:`).
- Power BI Desktop is not available to agents here: say so when a change needs opening in Desktop to verify.
