# Reference data

`categories.csv` maps each UK steel quota order number (`0586xx` series) to a product
category (1, 4, 5 … 28). **This mapping is ours.** The Trade Tariff API has no category field.
It was built by grouping order numbers that share the same set of commodity codes, which gives
20 groups; the groups are numbered with the government's safeguard category scheme in
ascending order-number order and cross-checked against the number of origins shown on public
trackers. Category names are our own wording.

Needs review by a domain owner before it is relied on. Any order number missing from this file
shows as "Unmapped" in the report and raises a validator warning.
