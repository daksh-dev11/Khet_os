from __future__ import annotations

import datetime as dt
import json
import re
from dataclasses import dataclass
from pathlib import Path

from app.errors import KhetError
from app.models.stage1 import PlotAnalyzeRequest
from app.models.stage2 import SoilClassifyRequest
from app.models.stage3 import AuditRetrofitRequest
from app.models.stage4 import HydraulicsRequest
from app.models.stage5 import SubsidyMatchRequest


@dataclass(frozen=True)
class PresetRequests:
    plot: PlotAnalyzeRequest
    soil: SoilClassifyRequest
    audit: AuditRetrofitRequest
    hydraulics: HydraulicsRequest
    subsidy: SubsidyMatchRequest


def load_preset(preset_dir, preset_id: str) -> dict:
    if not re.fullmatch(r"[a-z0-9_]{1,64}", preset_id):
        raise KhetError(404, "PRESET_NOT_FOUND", "Preset not found.", "प्रीसेट नहीं मिला।")
    path = Path(preset_dir) / f"{preset_id}.json"
    if not path.exists():
        raise KhetError(404, "PRESET_NOT_FOUND", "Preset not found.", "प्रीसेट नहीं मिला।")
    data = json.loads(path.read_text(encoding="utf-8"))
    if data.get("preset_id") != preset_id:
        raise KhetError(404, "PRESET_NOT_FOUND", "Preset not found.", "प्रीसेट नहीं मिला।")
    return data


def build_requests(preset: dict, today: dt.date) -> PresetRequests:
    plot_data = preset["plot"]
    crop_data = preset["crop"]
    soil_data = preset["soil"]
    resources = preset["resources"]
    hydraulic = preset["hydraulics"]
    subsidy_data = preset["subsidy"]

    plot = PlotAnalyzeRequest(
        locale=preset["locale"],
        preset_id=preset["preset_id"],
        pin=plot_data["pin"],
        polygon=plot_data["polygon"],
        state_code=plot_data["state_code"],
        bigha_state_code=plot_data["bigha_state_code"],
        district_code=plot_data["district_code"],
        ha_per_bigha_override=plot_data["ha_per_bigha_override"],
        crop_id=crop_data["crop_id"],
        sowing_date=today + dt.timedelta(days=crop_data["sowing_date_offset_days"]),
    )
    soil = SoilClassifyRequest(
        mode=soil_data["mode"],
        sample_status=soil_data["sample_status"],
        n_kg_ha=soil_data.get("n_kg_ha"),
        p_kg_ha=soil_data.get("p_kg_ha"),
        k_kg_ha=soil_data.get("k_kg_ha"),
        ph=soil_data.get("ph"),
        ec_ds_m=soil_data.get("ec_ds_m"),
        oc_pct=soil_data.get("oc_pct"),
        shc_issue_date=(
            today + dt.timedelta(days=soil_data["shc_issue_date_offset_days"])
            if "shc_issue_date_offset_days" in soil_data else None
        ),
        district_code=plot_data["district_code"],
    )
    audit = AuditRetrofitRequest(
        budget_inr=resources["budget_inr"],
        smartphone_comfort=resources["smartphone_comfort"],
        network_type=resources["network_type"],
        has_spare_android=resources.get("has_spare_android", False),
        spare_android=resources.get("spare_android"),
        inventory=resources["inventory"],
    )
    hydraulics = HydraulicsRequest(
        water_source=hydraulic["water_source"],
        pump_hp=hydraulic.get("pump_hp"),
        planned_pump_hp=hydraulic.get("planned_pump_hp"),
        planned_pump_type=hydraulic.get("planned_pump_type"),
        pipe_diameter_mm=hydraulic["pipe_diameter_mm"],
        pipe_material=hydraulic["pipe_material"],
        distance_m=hydraulic["distance_m"],
        power_source=hydraulic["power_source"],
        power_start_local=hydraulic.get("power_start_local", "06:00"),
        power_hours_per_day=hydraulic.get("power_hours_per_day"),
        container_capacity_l=hydraulic["container_capacity_l"],
        bucket_runs_l=hydraulic.get("bucket_runs_l", []),
        irrigation_method=hydraulic.get("irrigation_method"),
        planned_area_ha=hydraulic.get("planned_area_ha"),
        deficit_resolution=hydraulic.get("deficit_resolution"),
        design_et0_mm_day_seed=hydraulic.get("design_et0_mm_day_seed"),
    )
    subsidy = SubsidyMatchRequest(
        total_landholding_ha=subsidy_data.get("total_landholding_ha"),
        dealer_quote_inr=subsidy_data.get("dealer_quote_inr"),
        subsidy_pursued=subsidy_data.get("subsidy_pursued", True),
        docs_ready=subsidy_data.get("docs_ready", {}),
        bis_marks_verified=subsidy_data.get("bis_marks_verified", False),
        phase_zone_ids=subsidy_data.get("phase_zone_ids", []),
        upsize_mainline=subsidy_data.get("upsize_mainline", False),
    )
    return PresetRequests(plot, soil, audit, hydraulics, subsidy)
