# Lessons log

Short entries by area: what went wrong, how to spot it, the fix.

## API
- `quotas/search` ignores `per_page` (page size stays 5) and returns nothing without `day/month/year`. Page with `page` until `total_count`; always send the date.
- Searching by `order_number` + date is the cheap way to enumerate the `0586xx` series (100 probes), not walking chapters.
- Public v2 endpoints work anonymously; the OAuth token is optional.
- Balance can exceed initial volume after a carry-over transfer, so `% Used` can be negative. That is real data, not a bug.

## PBIP / TMDL / PBIR
- TMDL needs consistent indentation (we use tabs). A multi-line expression must sit one level deeper than its owner.
- PBIR `$schema` URLs pin versions; the checker uses the copies in `tools/schemas/`. Refresh them with `tools/fetch_schemas.py` when Microsoft ships new versions.
- `themeCollection.customTheme.reportVersionAtImport` is an object (`visual`, `page`, `report`) in report schema 3.x, not a string.
- Desktop could not be run while authoring. Anything not covered by `tools/check_pbip.py` still needs opening in Desktop.

- A partition may reference other queries or touch a data source, not both (Formula.Firewall). `QuotaSnapshot` and `TariffMeasure` therefore read what they need inline with `GetCsv`.
- Power BI names are case-insensitive: a measure `Balance` cannot share a table with a column `balance`. Microsoft's TMDL parser accepts it; Desktop fails to load with `PFE_XL_MEASURE_COLUMN_ALREADY_EXIST`. `tools/check_pbip.py` now catches it. Measures carry a unit or role suffix (`Balance (kg)`, `Quota Status`).
- Desktop only reports model errors it meets while loading; fix one, reopen, and expect the next. Send the Desktop error text (Copy details) rather than a description.
- Do not use `MAX` on a boolean column in DAX; use `SELECTEDVALUE`.
- A relationship that must filter the "one" side from the "many" side needs `crossFilteringBehavior: bothDirections` (Origin to Quota).
- `quota_transfers` is empty at each quarter start; validation must not treat that as a drop.
- `Web.Contents` with `ManualStatusHandling = {404, 429}` stops one bad code failing the whole refresh, at the cost of silently missing rows on a 429.

## CI
- `gitleaks-action` needs a licence for org repos; we run the pinned CLI instead.
