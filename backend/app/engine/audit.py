from __future__ import annotations

from decimal import Decimal, ROUND_HALF_UP

from app.engine.result import EngineResult
from app.models.stage3 import (
    PumpAsset, MainlineAsset, FilterAsset, InventorySection, ResourcesSection, AuditRetrofitData,
)


def _half_up(value: float, places: int = 2) -> float:
    quantum = Decimal(1).scaleb(-places)
    return float(Decimal(str(value)).quantize(quantum, rounding=ROUND_HALF_UP))


def retrofit(req, session, data, clock) -> EngineResult:
    rules = data.reuse_rules
    inv = req.inventory
    pump = inv.pump
    mainline = inv.mainline
    filter_asset = inv.filter

    if pump.present:
        pump_reuse = "reuse_as_is"
        starter_reuse = rules["starter_reuse"].get(str(pump.starter_type), "replace")
    else:
        pump_reuse = "absent"
        starter_reuse = "absent"
    pump_asset = PumpAsset(
        present=pump.present,
        pump_type=pump.pump_type,
        hp=pump.hp,
        starter_type=pump.starter_type,
        age_years=pump.age_years,
        reuse_status=pump_reuse,
        starter_reuse_status=starter_reuse,
    )

    if mainline.present:
        mainline_reuse = rules["mainline_material_reuse"].get(str(mainline.material), "reuse_as_is")
    else:
        mainline_reuse = "absent"
    mainline_asset = MainlineAsset(
        present=mainline.present,
        diameter_mm=mainline.diameter_mm,
        length_m=mainline.length_m,
        material=mainline.material,
        reuse_status=mainline_reuse,
    )
    filter_reuse = "reuse_as_is" if filter_asset.present else "absent"
    filter = FilterAsset(present=filter_asset.present, reuse_status=filter_reuse)

    existing_drip = inv.existing_drip_ha
    existing_sprinkler = inv.existing_sprinkler_ha
    plot_area = session.get("plot", {}).get("area_ha", 0.0)
    existing_drip = min(existing_drip, plot_area)
    existing_sprinkler = min(existing_sprinkler, plot_area)

    inventory_section = InventorySection(
        pump=pump_asset,
        mainline=mainline_asset,
        filter=filter,
        sump_tank_l=inv.sump_tank_l,
        existing_drip_ha=existing_drip,
        existing_sprinkler_ha=existing_sprinkler,
    )

    gateway = False
    if req.has_spare_android and req.spare_android is not None:
        gateway_rule = rules["gateway"]
        gateway = (
            req.spare_android.android_version >= gateway_rule["min_android_version"]
            and req.spare_android.ram_gb >= gateway_rule["min_ram_gb"]
        )

    rounded_area = _half_up(plot_area, 2)
    budget_per_ha = int(round(Decimal(str(req.budget_inr)) / Decimal(str(rounded_area)), 0))
    bands = rules["budget_bands_inr_per_ha"]
    if budget_per_ha < bands["constrained_below"]:
        budget_band = "constrained"
    elif budget_per_ha > bands["comfortable_above"]:
        budget_band = "comfortable"
    else:
        budget_band = "standard"
    ui_mode = "guided" if req.smartphone_comfort == "low" else "standard"

    flags = []
    if pump.present and pump.age_years > rules["pump_age_flag_years"]:
        flags.append(rules["pump_age_flag"])
    if pump.present and pump.pump_type == "electric_3phase" and pump.starter_type in ("unknown", None):
        flags.append(rules["starter_unknown_flag"])
    if pump.present and pump.starter_type == "unknown":
        flags.append(rules["starter_unknown_flag"])
    if budget_band == "constrained":
        flags.append(rules["budget_very_low_flag"])
    if req.has_spare_android and req.spare_android is not None:
        if req.spare_android.android_version < rules["gateway"]["min_android_version"]:
            flags.append("AUDIT_SPARE_PHONE_TOO_OLD")
    if pump.present and pump.pump_type == "diesel":
        flags.append(rules["diesel_flag"])
    if not pump.present:
        flags.append("AUDIT_NO_PUMP")
    if inv.existing_drip_ha > plot_area or inv.existing_sprinkler_ha > plot_area:
        flags.append("AUDIT_EXISTING_SYSTEM_CONFLICT")

    resources = ResourcesSection(
        budget_inr=req.budget_inr,
        budget_inr_per_ha=budget_per_ha,
        budget_band=budget_band,
        smartphone_comfort=req.smartphone_comfort,
        ui_mode=ui_mode,
        network_type=req.network_type,
        has_spare_android=req.has_spare_android,
        spare_android=req.spare_android,
        gateway_qualified=gateway,
        inventory=inventory_section,
        retrofit_flags=flags,
    )
    sections = {"resources": resources.dump()}
    AuditRetrofitData.model_validate(sections)
    return EngineResult(sections)
