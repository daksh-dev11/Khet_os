from __future__ import annotations

import datetime as dt
from typing import Annotated, Any

from pydantic import Field

from app.models.common import (
    AreaSource, BighaBasis, CropId, DistrictCode, EmptyData, GrowthStage, IndiaPin, IrrigationMethod,
    KhetModel, LatLng, Locale, PlotPolygon, ResponseEnvelope, StateCode, UtcTimestamp, WeatherSource,
)


class PlotAnalyzeRequest(KhetModel):
    locale: Locale = Locale.EN
    preset_id: Annotated[str, Field(pattern=r"^[a-z0-9_]{1,64}$")] | None = None
    pin: IndiaPin
    polygon: PlotPolygon
    state_code: StateCode | None = None
    bigha_state_code: StateCode | None = None
    district_code: DistrictCode | None = None
    ha_per_bigha_override: Annotated[float, Field(ge=0.01, le=1.0)] | None = None
    crop_id: CropId
    sowing_date: dt.date

    def session_patch(self) -> dict[str, dict[str, Any]]:
        d = self.model_dump(mode="json")
        return {
            "plot": {k: d[k] for k in ("pin", "polygon", "state_code", "bigha_state_code", "district_code", "ha_per_bigha_override")},
            "crop": {"crop_id": d["crop_id"], "sowing_date": d["sowing_date"]},
        }


class PlotSection(KhetModel):
    pin: IndiaPin
    polygon: PlotPolygon
    area_m2: float
    area_ha: float
    area_acres: float
    area_bigha: float
    ha_per_bigha_used: float
    bigha_basis: BighaBasis
    area_source: AreaSource
    centroid: LatLng
    state_code: StateCode
    bigha_state_code: StateCode
    district_code: DistrictCode
    ha_per_bigha_override: float | None = None
    validation_flags: list[str] = Field(default_factory=list)


class CropSection(KhetModel):
    crop_id: CropId
    sowing_date: dt.date
    days_after_sowing: int
    growth_stage: GrowthStage
    kc_today: float
    total_cycle_days: int
    recommended_method: IrrigationMethod


class DailyWeather(KhetModel):
    date: dt.date
    precip_mm: Annotated[float, Field(ge=0)]
    et0_mm: Annotated[float, Field(ge=0)]


class WeatherSection(KhetModel):
    source: WeatherSource
    fetched_at: UtcTimestamp | None = None
    daily: Annotated[list[DailyWeather], Field(min_length=7, max_length=7)]
    rain_7d_mm: float
    effective_rain_7d_mm: float
    et0_7d_mm: float
    net_irrigation_need_7d_mm: float


class Stage1Data(KhetModel):
    plot: PlotSection
    crop: CropSection
    weather: WeatherSection


Stage1Response = ResponseEnvelope[Stage1Data | EmptyData]
