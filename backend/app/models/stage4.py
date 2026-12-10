from __future__ import annotations

from typing import Annotated, Any

from pydantic import Field, field_validator

from app.models.common import (
    ContainerLitres, DeficitResolution, EmptyData, FrictionClass, IrrigationMethod, KhetModel, LocalClock,
    PipeDiameter, PipeMaterial, PlannedPumpType, PowerSource, ResponseEnvelope, VelocityClass,
    WaterSource, WaterSufficiency,
)

BucketReading = Annotated[float, Field(ge=0.5)]


def _hp_ok(v: float | None) -> float | None:
    if v is None:
        return v
    if not (0.5 <= v <= 15) or round(v * 2) != v * 2:
        raise ValueError("HYD_PUMP_HP_INVALID")
    return v


class HydraulicsRequest(KhetModel):
    water_source: WaterSource
    pump_hp: float | None = None
    planned_pump_hp: float | None = None
    planned_pump_type: PlannedPumpType | None = None
    pipe_diameter_mm: PipeDiameter
    pipe_material: PipeMaterial
    distance_m: Annotated[float, Field(ge=1, le=2000)]
    power_source: PowerSource
    power_start_local: LocalClock = "06:00"
    power_hours_per_day: Annotated[float, Field(ge=0.5, le=24)] | None = None
    container_capacity_l: ContainerLitres
    bucket_runs_l: Annotated[list[BucketReading], Field(max_length=3)] = Field(default_factory=list)
    irrigation_method: IrrigationMethod | None = None
    planned_area_ha: Annotated[float, Field(gt=0, le=10)] | None = None
    deficit_resolution: DeficitResolution | None = None
    design_et0_mm_day_seed: Annotated[float, Field(ge=1, le=12)] | None = None

    _v_pump_hp = field_validator("pump_hp", "planned_pump_hp")(_hp_ok)

    def session_patch(self) -> dict[str, dict[str, Any]]:
        return {"hydraulics": self.model_dump(mode="json")}


class HydraulicsSection(KhetModel):
    water_source: WaterSource
    pump_hp: float | None = None
    planned_pump_hp: float | None = None
    planned_pump_type: PlannedPumpType | None = None
    pipe_diameter_mm: PipeDiameter
    pipe_material: PipeMaterial
    distance_m: float
    power_source: PowerSource
    power_start_local: LocalClock = "06:00"
    power_hours_per_day: float
    power_hours_defaulted: bool = False
    container_capacity_l: ContainerLitres
    bucket_runs_l: list[float]
    irrigation_method: IrrigationMethod
    design_et0_mm_day_seed: float | None = None
    q_lph: float
    run_spread_pct: float
    inner_diameter_mm: float
    velocity_m_s: float
    velocity_class: VelocityClass
    friction_loss_m: float
    hf_per_100m: float
    friction_class: FrictionClass
    recommended_pipe_diameter_mm: PipeDiameter
    design_et0_mm_day: float
    etc_peak_mm_day: float
    gross_demand_l_ha_day: float
    total_demand_l_day: float
    effective_run_hours: float
    daily_deliverable_l: float
    irrigable_area_ha_per_day: float
    water_sufficiency: WaterSufficiency
    deficit_pct: float
    zone_count: Annotated[int, Field(ge=1)]
    zone_area_ha: float
    zone_run_minutes: float
    total_run_minutes: float
    schedule_fits: bool
    planned_area_ha: float
    deficit_resolution: DeficitResolution | None = None
    required_storage_l: int | None = None
    flags: list[str] = Field(default_factory=list)


class HydraulicsData(KhetModel):
    hydraulics: HydraulicsSection


HydraulicsResponse = ResponseEnvelope[HydraulicsData | EmptyData]
