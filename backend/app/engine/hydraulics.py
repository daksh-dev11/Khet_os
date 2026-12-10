from __future__ import annotations

import math
import statistics
from decimal import Decimal, ROUND_FLOOR, ROUND_HALF_UP

from app.engine import crop
from app.engine.result import EngineResult
from app.models.stage4 import HydraulicsSection, HydraulicsData


def _half_up(value: float, places: int = 2) -> float:
    quantum = Decimal(1).scaleb(-places)
    return float(Decimal(str(value)).quantize(quantum, rounding=ROUND_HALF_UP))


def check(req, session, data, clock) -> EngineResult:
    plot = session["plot"]
    crop_row = data.crops[session["crop"]["crop_id"]]
    resources = session.get("resources", {})
    inventory = resources.get("inventory", {})
    pump = inventory.get("pump") or {}

    pump_hp = req.pump_hp
    if pump_hp is None and pump.get("present"):
        pump_hp = pump.get("hp")
    if pump_hp is None:
        pump_hp = req.planned_pump_hp
    if pump_hp is None:
        return EngineResult({}, False, "HYD_PUMP_ABSENT_NO_PLAN")

    runs = list(req.bucket_runs_l)
    if len(runs) < 2:
        return EngineResult({}, False, "HYD_BUCKET_TOO_FEW_RUNS")
    if any(v >= req.container_capacity_l for v in runs):
        return EngineResult({}, False, "HYD_BUCKET_OVERFLOW_SUSPECTED")
    median = statistics.median(runs)
    spread = (max(runs) - min(runs)) / median * 100 if median else 0.0
    if spread > data.hc["run_spread_max_pct"]:
        return EngineResult({}, False, "HYD_BUCKET_INCONSISTENT")
    q_lph = median * 240
    if q_lph < data.hc["min_q_lph"]:
        return EngineResult({}, False, "HYD_FLOW_TOO_LOW")

    method = req.irrigation_method or crop_row["recommended_method"]
    power_hours = req.power_hours_per_day
    power_defaulted = False
    flags: list[str] = []
    if power_hours is None:
        if req.power_source in ("diesel", "solar_standalone"):
            power_hours = data.hc["diesel_default_hours"]
            power_defaulted = True
            flags.append("HYD_DIESEL_HOURS_MISSING")
        else:
            return EngineResult({}, False, "HYD_POWER_HOURS_INVALID")

    planned_area = _half_up(req.planned_area_ha or plot["area_ha"], 2)

    def compute(area: float):
        inner = data.pipe_inner_mm[req.pipe_diameter_mm]
        q_m3s = q_lph / 1000 / 3600
        area_pipe = math.pi * (inner / 1000) ** 2 / 4
        velocity = q_m3s / area_pipe
        if velocity <= data.hc["velocity_limits_m_s"]["ok_max"]:
            velocity_class = "ok"
        elif velocity <= data.hc["velocity_limits_m_s"]["high_max"]:
            velocity_class = "high"
        else:
            velocity_class = "excessive"

        c = data.hc["hw_c_by_material"][req.pipe_material]
        length_eq = req.distance_m * data.hc["fittings_allowance"]
        diameter_m = inner / 1000
        friction = 10.67 * length_eq * q_m3s ** 1.852 / (c ** 1.852 * diameter_m ** 4.87)
        hf = friction / length_eq * 100
        if hf <= data.hc["friction_limits_m_per_100m"]["ok_max"]:
            friction_class = "ok"
        elif hf <= data.hc["friction_limits_m_per_100m"]["marginal_max"]:
            friction_class = "marginal"
        else:
            friction_class = "high"

        recommended = req.pipe_diameter_mm
        if friction_class != "ok" or velocity_class == "excessive":
            recommended = 110
            for diameter in (32, 40, 50, 63, 75, 90, 110):
                if diameter < req.pipe_diameter_mm:
                    continue
                candidate_inner = data.pipe_inner_mm[diameter]
                candidate_area = math.pi * (candidate_inner / 1000) ** 2 / 4
                candidate_velocity = q_m3s / candidate_area
                c2 = c
                candidate_hf = (
                    10.67 * length_eq * q_m3s ** 1.852
                    / (c2 ** 1.852 * (candidate_inner / 1000) ** 4.87)
                    / length_eq * 100
                )
                if candidate_hf <= 3.0 and candidate_velocity <= 2.0:
                    recommended = diameter
                    break

        if session.get("preset_id") is not None and req.design_et0_mm_day_seed is not None:
            design_et0 = float(req.design_et0_mm_day_seed)
        else:
            climatology = data.et0_climatology["districts"].get(plot["district_code"])
            if climatology is None:
                climatology = data.et0_climatology["states"].get(f"STATE_{plot['state_code']}")
            if climatology is None:
                raise ValueError("HYD_ET0_CLIMATOLOGY_MISSING")
            sowing = session["crop"]["sowing_date"]
            if isinstance(sowing, str):
                import datetime as dt
                sowing = dt.date.fromisoformat(sowing)
            design_et0 = crop.design_et0_mm_day(
                [row.dump() if hasattr(row, "dump") else dict(row) for row in session["weather"]["daily"]],
                climatology,
                sowing,
                crop_row,
            )

        etc = design_et0 * crop_row["kc_mid"]
        efficiency = data.hc["efficiency_by_method"][method]
        gross = etc * 10000 / efficiency
        total = gross * area
        effective = power_hours * data.hc["availability_factor"]
        deliverable = q_lph * effective
        irrigable = deliverable / gross
        sufficient = "sufficient" if irrigable >= area else "deficit"
        deficit_pct = max(0.0, 1 - deliverable / total) * 100 if total else 0.0
        max_zone = q_lph / data.hc["system_flow_lph_per_ha"][method]
        zone_count = max(1, math.ceil(area / max_zone))
        zone_area = area / zone_count
        zone_minutes = zone_area * gross / q_lph * 60
        total_minutes = zone_count * zone_minutes
        schedule_fits = total_minutes <= effective * 60
        return {
            "q_lph": q_lph,
            "run_spread_pct": spread,
            "inner_diameter_mm": inner,
            "velocity_m_s": velocity,
            "velocity_class": velocity_class,
            "friction_loss_m": friction,
            "hf_per_100m": hf,
            "friction_class": friction_class,
            "recommended_pipe_diameter_mm": recommended,
            "design_et0_mm_day": design_et0,
            "etc_peak_mm_day": etc,
            "gross_demand_l_ha_day": gross,
            "total_demand_l_day": total,
            "effective_run_hours": effective,
            "daily_deliverable_l": deliverable,
            "irrigable_area_ha_per_day": irrigable,
            "water_sufficiency": sufficient,
            "deficit_pct": deficit_pct,
            "zone_count": zone_count,
            "zone_area_ha": zone_area,
            "zone_run_minutes": zone_minutes,
            "total_run_minutes": total_minutes,
            "schedule_fits": schedule_fits,
        }

    result = compute(planned_area)
    resolution = req.deficit_resolution
    required_storage = None
    if result["water_sufficiency"] == "deficit" or not result["schedule_fits"]:
        if resolution == "reduce_area":
            irrigable = result["irrigable_area_ha_per_day"]
            planned_area = max(0.05, math.floor(irrigable / 0.05) * 0.05)
            planned_area = _half_up(planned_area, 2)
            result = compute(planned_area)
        elif resolution == "add_storage":
            required_storage = math.ceil(result["total_demand_l_day"] - result["daily_deliverable_l"])

    section_flags = list(flags)
    if result["velocity_class"] == "excessive":
        section_flags.append("HYD_VELOCITY_EXCESSIVE")
    if result["friction_class"] == "high":
        section_flags.append("HYD_FRICTION_HIGH")
    elif result["friction_class"] == "marginal":
        section_flags.append("HYD_FRICTION_MARGINAL")
    if result["water_sufficiency"] == "deficit" or not result["schedule_fits"]:
        section_flags.append("HYD_WATER_DEFICIT")
    if result["zone_count"] > data.hc["zone_count_warn_above"]:
        section_flags.append("HYD_ZONES_EXCESSIVE")

    section = HydraulicsSection(
        water_source=req.water_source,
        pump_hp=pump_hp,
        planned_pump_hp=req.planned_pump_hp,
        planned_pump_type=req.planned_pump_type,
        pipe_diameter_mm=req.pipe_diameter_mm,
        pipe_material=req.pipe_material,
        distance_m=req.distance_m,
        power_source=req.power_source,
        power_start_local=req.power_start_local,
        power_hours_per_day=power_hours,
        power_hours_defaulted=power_defaulted,
        container_capacity_l=req.container_capacity_l,
        bucket_runs_l=runs,
        irrigation_method=method,
        design_et0_mm_day_seed=req.design_et0_mm_day_seed,
        planned_area_ha=planned_area,
        deficit_resolution=resolution,
        required_storage_l=required_storage,
        flags=section_flags,
        **result,
    )
    HydraulicsData.model_validate({"hydraulics": section.dump()})
    blocked = (result["water_sufficiency"] == "deficit" or not result["schedule_fits"]) and resolution is None
    if blocked:
        return EngineResult({"hydraulics": section.dump()}, False, "HYD_WATER_DEFICIT")
    return EngineResult({"hydraulics": section.dump()})
