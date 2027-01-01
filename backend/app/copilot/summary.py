from __future__ import annotations

import json

from app.copilot.firewall import canonical
from app.errors import KhetError

MAX_SUMMARY_BYTES = 4096


def _size(summary: dict) -> int:
    return len(
        json.dumps(summary, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    )


def build_verified_summary(session: dict, locale: str) -> dict:
    plot = session["plot"]
    crop = session["crop"]
    hydraulics = session["hydraulics"]
    subsidy = session["subsidy"]
    plan = session["plan"]
    simulator = plan["simulator_profile"]
    name_key = "name_hi" if locale == "hi" else "name_en"

    summary = {
        "locale": locale,
        "plot": {
            "area_ha": round(plot["area_ha"], 2),
            "area_acres": round(plot["area_acres"], 2),
            "state_code": plot["state_code"],
        },
        "crop": {
            "crop_id": crop["crop_id"],
            "growth_stage": crop["growth_stage"],
        },
        "hydraulics": {
            "q_lph": round(hydraulics["q_lph"]),
            "zone_count": plan.get("zone_count", hydraulics["zone_count"]),
            "zone_area_ha": round(hydraulics["zone_area_ha"], 2),
            "zone_run_minutes": round(hydraulics["zone_run_minutes"]),
            "total_run_minutes": round(hydraulics["total_run_minutes"]),
            "friction_class": hydraulics["friction_class"],
            "velocity_class": hydraulics["velocity_class"],
            "water_sufficiency": hydraulics["water_sufficiency"],
        },
        "bom": [
            {
                "sku_id": line["sku_id"],
                "name": line[name_key],
                "delta_qty": line["delta_qty"],
                "unit": line["unit"],
            }
            for line in plan["delta_bom"]
        ],
        "reused": [item[name_key] for item in plan["reused_items"]],
        "subsidy": {
            key: subsidy[key]
            for key in (
                "gross_inr",
                "pmksy_subsidy_inr",
                "net_payable_inr",
                "subsidy_rate_pct",
                "affordable",
            )
        },
        "gates": {
            gate_id: gate["status"] for gate_id, gate in session["gates"].items()
        },
        "simulator": {
            key: simulator[key]
            for key in (
                "rated_current_a",
                "dry_run_threshold_a",
                "dry_run_confirm_s",
            )
        },
        "schedule_days": 7,
        "summary_hash": "sha256:" + "0" * 64,
    }

    for shrink in (_drop_sku_ids, _drop_reused, _shorten_names):
        if _size(summary) <= MAX_SUMMARY_BYTES:
            break
        shrink(summary)
    if _size(summary) > MAX_SUMMARY_BYTES:
        raise KhetError(
            500,
            "COPILOT_SUMMARY_TOO_LARGE",
            "Summary exceeds 4 KB.",
            "सारांश 4 KB से बड़ा है।",
        )

    summary["summary_hash"] = "sha256:" + canonical(summary)
    return summary


def _drop_sku_ids(summary: dict) -> None:
    for line in summary["bom"]:
        line.pop("sku_id", None)


def _drop_reused(summary: dict) -> None:
    summary["reused"] = []


def _shorten_names(summary: dict) -> None:
    for line in summary["bom"]:
        line["name"] = line["name"][:40]
