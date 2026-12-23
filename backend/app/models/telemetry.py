from __future__ import annotations

from app.models.common import KhetModel, UtcTimestamp


class TelemetryIngestRequest(KhetModel):
    current_a: float
    flow_lph: float
    voltage_v: float
    soil_moisture_pct: float
    valve_id: str | None = None
    source: str = "esp32"


class TelemetryLatestResponse(TelemetryIngestRequest):
    fault: str | None
    received_at: UtcTimestamp
