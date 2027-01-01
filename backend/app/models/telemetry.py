from __future__ import annotations

from pydantic import Field

from app.models.common import KhetModel, UtcTimestamp


class TelemetryIngestRequest(KhetModel):
    current_a: float = Field(ge=0)
    flow_lph: float = Field(ge=0)
    voltage_v: float = Field(ge=0)
    soil_moisture_pct: float = Field(ge=0, le=100)
    valve_id: str | None = None
    source: str = "esp32"


class TelemetryLatestResponse(TelemetryIngestRequest):
    fault: str | None
    received_at: UtcTimestamp
