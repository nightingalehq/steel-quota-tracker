# Review checklist

IDs are stable. "Scripted" items run in `make check`/CI; the rest are judgement. When a review finds
something this list missed, add an entry (and script it if a script can decide it).

| ID | Check | How |
|---|---|---|
| RC-01 | No secrets, `.env`, `cache.abf`, `localSettings.json` committed | scripted: gitleaks (CI), `tools/check_pbip.py` |
| RC-02 | Every visual field and relationship column exists in the model | scripted: `tools/check_pbip.py` |
| RC-03 | PBIR/PBIP files validate against Microsoft's JSON schemas | scripted: `tools/check_pbip.py` |
| RC-04 | No hard-coded URLs in table definitions (use `DataPath`) | scripted: `tools/check_pbip.py` |
| RC-05 | Committed `data/` has the expected columns, rows, and last run `ok` | scripted: `collect/check_data.py` |
| RC-06 | `Web.Contents` uses `RelativePath` so service refresh works | judgement |
| RC-07 | Validation rules were not loosened to get data through | judgement |
| RC-08 | Status is always shown with a text label, not colour alone | judgement |
| RC-09 | Category mapping changes explained; unmapped order numbers still warn | judgement |
| RC-10 | New images have an attribution entry and show no large groups of people | judgement |
