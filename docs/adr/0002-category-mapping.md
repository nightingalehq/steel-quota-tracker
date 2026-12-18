# 0002 — Quota categories are our own mapping

Status: accepted (2026-12-18), needs owner review

Context: the API has no category field. Public trackers show categories 1–28.

Decision: group `0586xx` order numbers by identical commodity sets (20 groups) and number them in order-number
order using the government scheme. Names are our wording. Stored in `reference/categories.csv`.

Consequences: a new order number shows as "Unmapped" and raises a validator warning until mapped.
