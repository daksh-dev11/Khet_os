from __future__ import annotations

import datetime as dt
from typing import Any


def crop_stage(das: int, crop_row: dict[str, Any]) -> tuple[str, float]:
    ini, dev, mid, late = crop_row["stage_days"]
    if das < 0:
        return "initial", float(crop_row["kc_ini"])
    if das > ini + dev + mid + late - 1:
        das = ini + dev + mid + late - 1
    if das < ini:
        return "initial", float(crop_row["kc_ini"])
    if das < ini + dev:
        progress = (das - ini) / dev
        kc = crop_row["kc_ini"] + (crop_row["kc_mid"] - crop_row["kc_ini"]) * progress
        return "development", float(kc)
    if das < ini + dev + mid:
        return "mid", float(crop_row["kc_mid"])
    progress = (das - ini - dev - mid) / late
    kc = crop_row["kc_mid"] + (crop_row["kc_end"] - crop_row["kc_mid"]) * progress
    return "late", float(kc)


def weather_aggregation(daily: list[dict], kc_today: float | None = None) -> dict[str, float]:
    rain = sum(float(row["precip_mm"]) for row in daily)
    effective = sum(0.8 * float(row["precip_mm"]) if float(row["precip_mm"]) >= 5 else 0.0 for row in daily)
    et0 = sum(float(row["et0_mm"]) for row in daily)
    net = max(0.0, (et0 * kc_today if kc_today is not None else et0) - effective)
    return {
        "rain_7d_mm": float(rain),
        "effective_rain_7d_mm": float(effective),
        "et0_7d_mm": float(et0),
        "net_irrigation_need_7d_mm": float(net),
    }


def design_et0_mm_day(daily: list[dict], climatology_monthly: dict, sowing_date: dt.date, crop_row: dict) -> float:
    ini, dev, mid, _late = crop_row["stage_days"]
    start = sowing_date + dt.timedelta(days=ini + dev)
    end = sowing_date + dt.timedelta(days=ini + dev + mid - 1)
    months: set[int] = set()
    current = start
    while current <= end:
        months.add(current.month)
        current += dt.timedelta(days=1)
    monthly = climatology_monthly["monthly_et0_mm_day"]
    return float(max(max(float(row["et0_mm"]) for row in daily), max(monthly[m - 1] for m in months)))
