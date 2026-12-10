from __future__ import annotations

import copy
import datetime as dt
import gzip
import json

from app.errors import KhetError
from app.engine import bom, cards, schedule, simulator, zones
from app.engine.result import EngineResult
from app.engine.zones import SplitterError
from app.models.stage6 import PlanSection, PlanCompiled, PlanCompileData


def _round_coords(value, dp: int):
    if isinstance(value, float):
        return round(value, dp)
    return [_round_coords(v, dp) for v in value]


def round_plan_coords(plan: dict, dp: int = 6) -> dict:
    result = copy.deepcopy(plan)
    for zone in result.get("zones", []):
        polygon = zone.get("polygon")
        if isinstance(polygon, dict) and "coordinates" in polygon:
            polygon["coordinates"] = _round_coords(polygon["coordinates"], dp)
    return result


def response_view(plan_section: dict) -> dict:
    result = copy.deepcopy(plan_section)
    result.pop("simulator_profile", None)
    return result


def compile_plan(session: dict, data, clock, coord_dp: int = 6) -> dict:
    hyd = session["hydraulics"]
    subsidy = session["subsidy"]
    try:
        strips = zones.build_strips(session)
    except SplitterError as exc:
        raise KhetError(409, "PLAN_SPLITTER_UNEVEN", str(exc), "प्लॉट को समान ज़ोन में नहीं बाँटा जा सका।")

    if len(strips) != hyd["zone_count"]:
        raise KhetError(500, "PLAN_ZONE_COUNT_MISMATCH", "Zone count mismatch.", "ज़ोन संख्या मेल नहीं खाती।")

    phase_ids = sorted(set(subsidy.get("phase_zone_ids") or []))
    remaining = [s for s in strips if not phase_ids or f"Z{s.zone_index}" in phase_ids]
    if not remaining:
        raise KhetError(409, "PLAN_ZONE_COUNT_MISMATCH", "No zones remain after phasing.", "फेज़िंग के बाद कोई ज़ोन नहीं बचा।")

    initial_zones = []
    for strip in remaining:
        initial_zones.append({
            "zone_id": f"Z{strip.zone_index}",
            "area_ha": strip.area_m2 / 10000,
            "polygon": zones.to_geojson(strip, coord_dp),
            "valve_id": f"V{strip.zone_index}",
            "run_minutes": hyd["zone_run_minutes"],
            "start_time_local": hyd["power_start_local"],
        })
    session["plan"] = {"zones": initial_zones}
    irrigation, schedule_flags = schedule.irrigation_schedule(session)
    slot_by_id = {slot["zone_id"]: slot for slot in irrigation}
    plan_zones = []
    for zone in initial_zones:
        slot = slot_by_id[zone["zone_id"]]
        plan_zones.append({
            **zone,
            "run_minutes": slot["run_minutes"],
            "start_time_local": slot["start_time_local"],
        })
    session["plan"]["zones"] = plan_zones

    bom_result = bom.compile_delta_bom(
        session,
        strips,
        data,
        phase_zone_ids=phase_ids,
        upsize_mainline=subsidy.get("upsize_mainline", False),
    )
    profile = simulator.build_profile(session)
    session["plan"]["simulator_profile"] = profile
    mandi, electrician = cards.build_cards(session, bom_result, data, clock)
    schedule_7d = schedule.schedule_7d(data, clock)

    flags = list(schedule_flags)
    net = session["subsidy"]["net_payable_inr"]
    budget = session["resources"]["budget_inr"]
    if net > budget and not phase_ids:
        flags.append("PLAN_BUDGET_EXCEEDED")
    if phase_ids:
        flags.append("PLAN_PHASE_ONE_ONLY")
    if not bom_result["lines"]:
        flags.append("PLAN_BOM_EMPTY")

    confidence = "normal"
    gate = session["gates"].get("G1", {})
    if gate.get("verification_mode") == "remote_attested":
        confidence = "reduced"

    section = PlanSection(
        status="compiled",
        confidence=confidence,
        design_area_ha=hyd["planned_area_ha"],
        zone_count=len(plan_zones),
        zones=plan_zones,
        delta_bom=bom_result["lines"],
        reused_items=bom_result["reused_items"],
        optional_lines=bom_result["optional_lines"],
        gross_inr=bom_result["gross_inr"],
        price_basis=session["subsidy"]["price_basis"],
        phased=bool(phase_ids),
        phase_zone_ids=phase_ids,
        upsize_mainline=subsidy.get("upsize_mainline", False),
        bom_empty=not bom_result["lines"],
        flags=flags,
        mandi_card=mandi,
        electrician_card=electrician,
        schedule_7d=schedule_7d,
        irrigation_schedule=irrigation,
        compiled_at=clock.now_iso(),
        simulator_profile=profile,
    )
    result = section.dump()
    PlanSection.model_validate(result)
    return result
