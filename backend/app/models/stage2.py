from __future__ import annotations

import datetime as dt
from typing import Annotated, Any, Literal

from pydantic import Field

from app.models.common import (
    CoordPrecision, DistrictCode, EcClass, EmptyData, KhetModel, PhClass, Position, Rating3,
    ResponseEnvelope, SampleStatus, SoilAdvisoryFlag, SoilConfidence, SoilMode,
)

KvkId = Annotated[str, Field(pattern=r"^[A-Z]{2}-[A-Z]{3}-\d{2}$")]


class KvkNearestRequest(KhetModel):
    kvk_selected_id: KvkId | None = None

    def session_patch(self) -> dict[str, dict[str, Any]]:
        return {"kvk": {"kvk_selected_id": self.kvk_selected_id}} if self.kvk_selected_id else {}


class KvkItem(KhetModel):
    kvk_id: KvkId
    name: str
    host_institution: str | None = None
    district: str
    distance_km: Annotated[float, Field(ge=0)]
    phone: str | None = None
    soil_testing_lab: bool
    coord_precision: CoordPrecision
    tel_uri: str | None = None
    geo_uri: str


class KvkSection(KhetModel):
    nearest: Annotated[list[KvkItem], Field(max_length=3)]
    kvk_selected_id: KvkId | None = None
    flags: list[str] = Field(default_factory=list)


class PointGeometry(KhetModel):
    type: Literal["Point"] = "Point"
    coordinates: Position


class SamplingProperties(KhetModel):
    composite_id: str
    sequence: Annotated[int, Field(ge=1)]


class SamplingFeature(KhetModel):
    type: Literal["Feature"] = "Feature"
    geometry: PointGeometry
    properties: SamplingProperties


class SamplingFeatureCollection(KhetModel):
    type: Literal["FeatureCollection"] = "FeatureCollection"
    features: list[SamplingFeature]


class SamplingPlan(KhetModel):
    composite_samples: Annotated[int, Field(ge=1)]
    points_per_composite: Literal[8, 10]
    depth_cm: int = 15
    points: SamplingFeatureCollection


class SoilSamplingPart(KhetModel):
    sampling_plan: SamplingPlan


class KvkNearestData(KhetModel):
    kvk: KvkSection
    soil: SoilSamplingPart


class SoilClassifyRequest(KhetModel):
    mode: SoilMode
    sample_status: SampleStatus = SampleStatus.NOT_COLLECTED
    n_kg_ha: Annotated[float, Field(ge=50, le=1000)] | None = None
    p_kg_ha: Annotated[float, Field(ge=1, le=200)] | None = None
    k_kg_ha: Annotated[float, Field(ge=20, le=1200)] | None = None
    ph: Annotated[float, Field(ge=3.5, le=10.0)] | None = None
    ec_ds_m: Annotated[float, Field(ge=0.0, le=10.0)] | None = None
    oc_pct: Annotated[float, Field(ge=0.0, le=3.0)] | None = None
    shc_issue_date: dt.date | None = None
    district_code: DistrictCode | None = None
    kvk_selected_id: KvkId | None = None

    def session_patch(self) -> dict[str, dict[str, Any]]:
        d = self.model_dump(mode="json")
        patch: dict[str, dict[str, Any]] = {"soil": {k: d[k] for k in ("mode", "sample_status", "n_kg_ha", "p_kg_ha", "k_kg_ha", "ph", "ec_ds_m", "oc_pct", "shc_issue_date", "district_code")}}
        if self.kvk_selected_id:
            patch["kvk"] = {"kvk_selected_id": self.kvk_selected_id}
        return patch


class SoilClassification(KhetModel):
    mode: SoilMode
    confidence: SoilConfidence
    sample_status: SampleStatus
    district_code: DistrictCode | None = None
    baseline_source: Literal["district", "state"] | None = None
    shc_issue_date: dt.date | None = None
    n_kg_ha: float
    p_kg_ha: float
    k_kg_ha: float
    ph: float
    ec_ds_m: float
    oc_pct: float
    n_class: Rating3
    p_class: Rating3
    k_class: Rating3
    ph_class: PhClass
    ec_class: EcClass
    oc_class: Rating3
    advisory_flags: list[SoilAdvisoryFlag] = Field(default_factory=list)


class SoilSection(SoilClassification):
    sampling_plan: SamplingPlan | None = None


class SoilClassifyData(KhetModel):
    soil: SoilClassification


KvkNearestResponse = ResponseEnvelope[KvkNearestData | EmptyData]
SoilClassifyResponse = ResponseEnvelope[SoilClassifyData | EmptyData]
