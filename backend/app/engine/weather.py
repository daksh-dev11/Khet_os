from __future__ import annotations

import asyncio
import datetime as dt
import time

import httpx

from app.errors import KhetError

_cache: dict[tuple[float, float], tuple[float, str, list[dict], str | None]] = {}


def reset_cache() -> None:
    _cache.clear()


def _url(lat: float, lng: float, today: dt.date) -> str:
    return (
        "https://api.open-meteo.com/v1/forecast"
        f"?latitude={lat}&longitude={lng}"
        "&daily=precipitation_sum,et0_fao_evapotranspiration"
        "&forecast_days=7&timezone=Asia%2FKolkata"
    )


async def get_daily_weather(
    lat: float,
    lng: float,
    today: dt.date,
    district_code: str,
    state_code: str,
    crops: dict,
    clock,
    now_s: float | None = None,
) -> tuple[str, list[dict], str | None]:
    key = (round(lat, 1), round(lng, 1))
    now = now_s if now_s is not None else time.time()
    cached = _cache.get(key)
    if cached and now - cached[0] < 3 * 3600:
        return "cache", cached[2], cached[3]

    try:
        async with httpx.AsyncClient(timeout=3.0) as client:
            response = await asyncio.wait_for(client.get(_url(lat, lng, today)), timeout=3.0)
            response.raise_for_status()
            data = response.json()
            daily = data["daily"]
            precip = daily["precipitation_sum"]
            et0 = daily["et0_fao_evapotranspiration"]
            if len(precip) < 7 or len(et0) < 7:
                raise ValueError("insufficient weather")
            if any(v is None for v in precip[:7]) or any(v is None for v in et0[:7]):
                raise ValueError("missing weather")
            rows = [
                {"date": today + dt.timedelta(days=i), "precip_mm": float(precip[i]), "et0_mm": float(et0[i])}
                for i in range(7)
            ]
            fetched = clock.now_iso()
            _cache[key] = (now, "open_meteo", rows, fetched)
            return "open_meteo", rows, fetched
    except (httpx.HTTPError, asyncio.TimeoutError, KeyError, ValueError, TypeError):
        climatology = crops["et0_climatology"]
        entry = climatology["districts"].get(district_code)
        if entry is None:
            entry = climatology["states"].get(f"STATE_{state_code}")
        if entry is None:
            raise KhetError(422, "PLOT_STATE_UNSUPPORTED", "This state is not supported.", "यह राज्य समर्थित नहीं है।")
        monthly = entry["monthly_et0_mm_day"]
        rows = [
            {"date": today + dt.timedelta(days=i), "precip_mm": 0.0, "et0_mm": float(monthly[(today + dt.timedelta(days=i)).month - 1])}
            for i in range(7)
        ]
        _cache[key] = (now, "climatology_fallback", rows, None)
        return "climatology_fallback", rows, None
