"""Turn raw quotas/search pages into flat, typed rows."""
from __future__ import annotations

KG = "Kilogram (kg)"
UNMAPPED = "Unmapped"
WATCH, CRITICAL = 0.70, 0.90


def status_for(initial: float, balance: float) -> str:
    if balance <= 0:
        return "EXHAUSTED"
    used = (initial - balance) / initial if initial else 0.0
    if used >= CRITICAL:
        return "CRITICAL"
    if used >= WATCH:
        return "WATCH"
    return "OPEN"


def _num(v):
    return float(v) if v is not None else None


def _date(v):
    return v[:10] if v else None


def to_tables(pages: list[dict], category_map: dict[str, str]) -> dict[str, list[dict]]:
    included: dict[tuple, dict] = {}
    defs: dict[int, dict] = {}
    for page in pages:
        for inc in page.get("included", []):
            included[(inc["type"], inc["id"])] = inc
        for d in page.get("data", []):
            defs.setdefault(d["attributes"]["quota_definition_sid"], d)

    def ref(rel, key):
        data = rel.get(key, {}).get("data") if rel else None
        return data

    out = {k: [] for k in ("quota_definitions", "quota_origins", "quota_commodities", "quota_transfers")}
    seen_origin, seen_comm = set(), set()
    for sid, d in sorted(defs.items()):
        a, rel = d["attributes"], d["relationships"]
        order = a["quota_order_number_id"]
        initial, balance = _num(a["initial_volume"]), _num(a["balance"])
        is_kg = a["measurement_unit"] == KG and initial and balance is not None
        out["quota_definitions"].append({
            "sid": sid,
            "order_number": order,
            "category": category_map.get(order, UNMAPPED),
            "initial_volume": initial,
            "balance": balance,
            "used": initial - balance if is_kg else None,
            "pct_used": (initial - balance) / initial if is_kg else None,
            "status": status_for(initial, balance) if is_kg else "N/A",
            "unit": a["measurement_unit"],
            "valid_from": _date(a["validity_start_date"]),
            "valid_to": _date(a["validity_end_date"]),
            "last_allocation_date": _date(a["last_allocation_date"]),
        })

        on_data = ref(rel, "order_number")
        on = included.get(("order_number", on_data["id"])) if on_data else None
        for oo in (on or {}).get("relationships", {}).get("geographical_areas", {}).get("data", []):
            if (order, oo["id"]) in seen_origin:
                continue
            seen_origin.add((order, oo["id"]))
            geo = included.get(("geographical_area", oo["id"]), {}).get("attributes", {})
            excl = []
            for o in rel.get("quota_order_number_origins", {}).get("data", []):
                origin = included.get(("quota_order_number_origin", o["id"]), {})
                orel = origin.get("relationships", {})
                if orel.get("geographical_area", {}).get("data", {}).get("id") != oo["id"]:
                    continue
                for ex in orel.get("quota_order_number_origin_exclusions", {}).get("data", []):
                    item = included.get((ex["type"], ex["id"]), {})
                    excl.append(item["relationships"]["geographical_area"]["data"]["id"])
            out["quota_origins"].append({
                "order_number": order,
                "geo_id": oo["id"],
                "geo_name": geo.get("description", oo["id"]),
                "excluded_geo_ids": "|".join(sorted(excl)),
            })

        for m in rel.get("measures", {}).get("data", []):
            meas = included.get(("measure", m["id"]))
            if not meas:
                continue
            code = meas["attributes"]["goods_nomenclature_item_id"]
            if (order, code) in seen_comm:
                continue
            seen_comm.add((order, code))
            gn = ref(meas.get("relationships", {}), "goods_nomenclature")
            desc = included.get((gn["type"], gn["id"]), {}).get("attributes", {}).get("description") if gn else None
            out["quota_commodities"].append(
                {"order_number": order, "commodity_code": code, "description": desc or ""}
            )

        ev = ref(rel, "incoming_quota_closed_and_transferred_event")
        if ev:
            e = included.get((ev["type"], ev["id"]), {}).get("attributes")
            if e:
                out["quota_transfers"].append({
                    "sid": sid,
                    "closing_date": e["closing_date"],
                    "transferred_amount": e["transferred_amount"],
                })
    return out
