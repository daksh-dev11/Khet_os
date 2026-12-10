from __future__ import annotations

import math
from decimal import Decimal, ROUND_CEILING, ROUND_HALF_UP

from app.errors import KhetError


def _pack(qty: float, pack: float) -> float:
    q = Decimal(repr(round(qty, 4)))
    p = Decimal(repr(float(pack)))
    return float((q / p).to_integral_value(rounding=ROUND_CEILING) * p)


def _half_up(value: float) -> float:
    return float(Decimal(str(value)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP))


def _submain_length(axis_extent_m: float) -> int:
    return max(5, 5 * int(axis_extent_m / 5 + 0.5))


def _submain_diameter(q_lph: float, inner_mm: dict[int, float], sizes: list[int]) -> int:
    half_m3s = q_lph / 2 / 1000 / 3600
    for diameter in sorted(sizes):
        area = math.pi * (inner_mm[diameter] / 1000) ** 2 / 4
        if half_m3s / area <= 1.5:
            return diameter
    return max(sizes)


def _pick(table: list[dict], q_lph: float) -> str:
    for row in table:
        if row["max_q_lph"] is None or q_lph <= row["max_q_lph"]:
            return row["sku_id"]
    return table[-1]["sku_id"]


def compile_delta_bom(session: dict, strips: list, data, *, phase_zone_ids, upsize_mainline) -> dict:
    hyd = session["hydraulics"]
    resources = session["resources"]
    inv = resources["inventory"]
    crop_row = data.crops[session["crop"]["crop_id"]]
    rules = data.required_bom_rules
    catalog = {**data.catalog}
    inner_mm = data.pipe_inner_mm

    zone_count = hyd["zone_count"]
    if zone_count < 1:
        raise KhetError(409, "PLAN_ZONE_COUNT_MISMATCH", "No irrigation zones remain.", "कोई सिंचाई ज़ोन नहीं बचा।")
    design_ha = _half_up(hyd["planned_area_ha"])
    phase = set(phase_zone_ids or [])
    zones = [
        {"zone_id": f"Z{strip.zone_index}", "area_m2": design_ha * 10000 / zone_count, "axis_extent_m": strip.axis_extent_m}
        for strip in strips
        if not phase or f"Z{strip.zone_index}" in phase
    ]
    if not zones:
        raise KhetError(409, "PLAN_ZONE_COUNT_MISMATCH", "No irrigation zones remain.", "कोई सिंचाई ज़ोन नहीं बचा।")

    q_lph = hyd["q_lph"]
    sub_sizes = sorted(
        int(sku.rsplit("-", 1)[1])
        for sku in catalog
        if sku.startswith(rules["submain_family"] + "-")
    )
    sub_diameter = _submain_diameter(q_lph, inner_mm, sub_sizes)
    method = hyd["irrigation_method"]
    method_rules = rules["methods"][method]
    lines: dict[str, dict] = {}

    def add(sku: str, qty: float, zone_id: str | None = None, reused: float = 0.0, status: str = "absent"):
        if sku not in lines:
            lines[sku] = {"sku_id": sku, "required_qty": 0.0, "reused_qty": 0.0, "reuse_status": "absent", "zone_ids": []}
        line = lines[sku]
        line["required_qty"] = round(line["required_qty"] + qty, 4)
        line["reused_qty"] = round(line["reused_qty"] + reused, 4)
        if status != "absent":
            line["reuse_status"] = status
        if zone_id and zone_id not in line["zone_ids"]:
            line["zone_ids"].append(zone_id)

    for zone in zones:
        spacing_field = method_rules["lateral"]["spacing_field"]
        spacing = crop_row[spacing_field]
        lateral = zone["area_m2"] / spacing
        add(method_rules["lateral"]["sku_id"], lateral, zone["zone_id"])
        if method_rules["head"]:
            head_field = method_rules["head"]["spacing_field"]
            grid = crop_row[head_field]
            add(method_rules["head"]["sku_id"], math.ceil(round(zone["area_m2"] / (grid * grid), 4)), zone["zone_id"])
        add(f"{rules['submain_family']}-{sub_diameter}", _submain_length(zone["axis_extent_m"]), zone["zone_id"])
        valve_sku = _pick(rules["valve_by_flow"], q_lph)
        add(valve_sku, 1, zone["zone_id"])

    if method == "drip" and inv["existing_drip_ha"] > 0:
        sku = method_rules["lateral"]["sku_id"]
        spacing = crop_row[method_rules["lateral"]["spacing_field"]]
        reuse_qty = min(lines[sku]["required_qty"], inv["existing_drip_ha"] * 10000 / spacing)
        lines[sku]["reused_qty"] = reuse_qty
        lines[sku]["reuse_status"] = "reuse_as_is"

    if method_rules["filter"]:
        filter_sku = _pick(rules["filter_by_flow"], q_lph)
        present = bool(inv["filter"]["present"])
        add(filter_sku, 1, reused=1 if present else 0, status="reuse_as_is" if present else "absent")
    fittings = method_rules["fittings"]
    add(fittings["sku_id"], math.ceil(round(design_ha / fittings["coverage_ha"], 4)))
    for sku in rules["shared"]:
        add(sku, 1)

    friction_high = hyd["friction_class"] == "high"
    required_diameter = hyd["recommended_pipe_diameter_mm"] if (friction_high or upsize_mainline) else hyd["pipe_diameter_mm"]
    main_sku = f"{rules['mainline_family']}-{required_diameter}"
    mainline = inv["mainline"]
    if mainline["present"] and mainline["diameter_mm"] >= required_diameter:
        reused = min(hyd["distance_m"], mainline["length_m"])
        gi = mainline["material"] == "gi"
        add(main_sku, hyd["distance_m"], reused=reused, status="reuse_with_adapter" if gi else "reuse_as_is")
        if gi:
            add(rules["adapter_sku_gi"], 2)
    else:
        add(main_sku, hyd["distance_m"], status="replace" if mainline["present"] else "absent")

    pump = inv["pump"]
    if not pump["present"]:
        hp = hyd["pump_hp"] or hyd["planned_pump_hp"]
        pump_type = hyd["planned_pump_type"] or "electric_3phase"
        pump_sku = f"PMP-{pump_type}-{hp:g}HP"
        if pump_sku not in catalog:
            catalog[pump_sku] = {
                "sku_id": pump_sku,
                "name_en": f"Pump {hp:g} HP ({pump_type})",
                "name_hi": f"पंप {hp:g} HP",
                "unit": "pcs",
                "unit_price_inr": int(rules["pump_price_inr_per_hp"][pump_type] * hp),
                "pack_size": 1,
                "pmksy_eligible": False,
                "bis_required": False,
                "bis_standard_ref": None,
            }
        add(pump_sku, 1)
    elif pump["pump_type"] in rules["starter_sku_by_pump_type"] and pump["starter_type"] in ("none", "unknown"):
        starter_sku = rules["starter_sku_by_pump_type"][pump["pump_type"]]
        add(starter_sku, 1, status="replace")

    if hyd["deficit_resolution"] == "add_storage":
        add(rules["storage_sku"], math.ceil(hyd["required_storage_l"] or hyd["total_demand_l_day"] - hyd["daily_deliverable_l"]))

    delta = []
    reused_items = []
    for sku, line in lines.items():
        cat = catalog[sku]
        required = line["required_qty"]
        reused = line["reused_qty"]
        qty = _pack(max(0.0, required - reused), cat["pack_size"])
        if reused > 0:
            reused_items.append({
                "sku_id": sku,
                "name_en": cat["name_en"],
                "name_hi": cat["name_hi"],
                "reused_qty": int(reused) if float(reused).is_integer() else reused,
                "reuse_status": line["reuse_status"],
            })
        if qty <= 0:
            continue
        delta.append({
            "sku_id": sku,
            "name_en": cat["name_en"],
            "name_hi": cat["name_hi"],
            "unit": cat["unit"],
            "required_qty": int(required) if float(required).is_integer() else required,
            "reused_qty": int(reused) if float(reused).is_integer() else reused,
            "delta_qty": int(qty) if float(qty).is_integer() else qty,
            "reuse_status": line["reuse_status"],
            "unit_price_inr": cat["unit_price_inr"],
            "line_total_inr": int(round(qty * cat["unit_price_inr"])),
            "pmksy_eligible": cat["pmksy_eligible"],
            "bis_required": cat["bis_required"],
            "bis_standard_ref": cat["bis_standard_ref"],
            "zone_ids": line["zone_ids"],
        })

    pump = inv["pump"]
    if pump["present"]:
        reused_items.append({
            "sku_id": "EXIST-PUMP",
            "name_en": data.i18n["en"]["plan_text"]["reused.pump"],
            "name_hi": data.i18n["hi"]["plan_text"]["reused.pump"],
            "reused_qty": 1,
            "reuse_status": pump["reuse_status"],
        })
    if pump["starter_reuse_status"] == "reuse_as_is":
        reused_items.append({
            "sku_id": "EXIST-STARTER",
            "name_en": data.i18n["en"]["plan_text"]["reused.starter"],
            "name_hi": data.i18n["hi"]["plan_text"]["reused.starter"],
            "reused_qty": 1,
            "reuse_status": "reuse_as_is",
        })
    if resources["gateway_qualified"]:
        reused_items.append({
            "sku_id": "EXIST-GATEWAY",
            "name_en": data.i18n["en"]["plan_text"]["reused.gateway"],
            "name_hi": data.i18n["hi"]["plan_text"]["reused.gateway"],
            "reused_qty": 1,
            "reuse_status": "reuse_as_is",
        })

    optional = []
    if not resources["gateway_qualified"]:
        for row in rules["optional"]:
            cat = catalog[row["sku_id"]]
            optional.append({
                "sku_id": row["sku_id"],
                "name_en": cat["name_en"],
                "name_hi": cat["name_hi"],
                "unit_price_inr": cat["unit_price_inr"],
                "counted_in_gross": False,
            })

    return {
        "lines": delta,
        "reused_items": reused_items,
        "optional_lines": optional,
        "gross_inr": sum(line["line_total_inr"] for line in delta),
    }
