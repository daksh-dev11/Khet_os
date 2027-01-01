from __future__ import annotations

import datetime as dt

from app.models.common import BilingualText


def build_cards(session: dict, bom: dict, data, clock) -> tuple[dict, dict]:
    hyd = session["hydraulics"]
    subsidy = session["subsidy"]
    resources = session["resources"]
    crop_id = session["crop"]["crop_id"]
    crop_row = data.crops[crop_id]

    plan_text_en = data.i18n["en"]["plan_text"]
    plan_text_hi = data.i18n["hi"]["plan_text"]
    docs = []
    if subsidy["subsidy_pursued"]:
        for number in range(1, 5):
            docs.append(BilingualText(
                en=plan_text_en[f"mandi.doc.{number}"],
                hi=plan_text_hi[f"mandi.doc.{number}"],
            ).dump())

    reused = [
        BilingualText(en=item["name_en"], hi=item["name_hi"]).dump()
        for item in bom["reused_items"]
    ]
    area = hyd["planned_area_ha"]
    mandi = {
        "issued_on": clock.today_ist(),
        "crop_id": crop_id,
        "crop_name_en": crop_row["name_en"],
        "crop_name_hi": crop_row["name_hi"],
        "area_ha": area,
        "area_acres": area * 2.471054,
        "zone_count": len(session["plan"]["zones"]),
        "zone_area_ha": hyd["zone_area_ha"],
        "delta_line_count": len(bom["lines"]),
        "gross_inr": bom["gross_inr"],
        "price_basis": subsidy["price_basis"],
        "reused_do_not_sell": reused,
        "docs_required": docs,
        "bis_note": BilingualText(
            en=plan_text_en["mandi.bis_note"],
            hi=plan_text_hi["mandi.bis_note"],
        ).dump(),
        "disclaimer": BilingualText(
            en=plan_text_en["mandi.disclaimer"],
            hi=plan_text_hi["mandi.disclaimer"],
        ).dump(),
    }

    pump = resources["inventory"]["pump"]
    profile = session["plan"]["simulator_profile"]
    steps = []
    for number in range(1, 7):
        steps.append({
            "step": number,
            "text": BilingualText(
                en=plan_text_en[f"wiring.{number}"],
                hi=plan_text_hi[f"wiring.{number}"],
            ).dump(),
        })
    electrician = {
        "pump_type": pump["pump_type"] if pump["present"] else hyd["planned_pump_type"],
        "starter_type": pump["starter_type"] if pump["present"] else "none",
        "electrician_check_flag": False,
        "rated_current_a": profile["rated_current_a"],
        "dry_run_threshold_a": profile["dry_run_threshold_a"],
        "overcurrent_threshold_a": profile["overcurrent_threshold_a"],
        "wiring_steps": steps,
        "safety_line": BilingualText(
            en=plan_text_en["card.safety_line"],
            hi=plan_text_hi["card.safety_line"],
        ).dump(),
    }
    return mandi, electrician
