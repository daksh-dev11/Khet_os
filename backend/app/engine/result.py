from __future__ import annotations

from dataclasses import dataclass


@dataclass
class EngineResult:
    sections: dict
    validation_ok: bool = True
    reject_code: str | None = None
    centroid_moved_km: float = 0.0
    response_sections: dict | None = None
