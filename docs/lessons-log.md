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

## CI
- `gitleaks-action` needs a licence for org repos; we run the pinned CLI instead.
