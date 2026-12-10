from __future__ import annotations

import datetime as dt
import math

from pyproj import Geod
from shapely.geometry import Point, shape

from app.engine import crop, weather
from app.engine.result import EngineResult
from app.models.stage1 import PlotSection, CropSection, WeatherSection, DailyWeather, Stage1Data

R_KM = 6371.0088


def haversine(lat1: float, lng1: float, lat2: float, lng2: float) -> float:
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp = math.radians(lat2 - lat1)
    dl = math.radians(lng2 - lng1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return R_KM * 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))


async def analyze_plot(req, session, data, clock) -> EngineResult:
    poly_geo = req.polygon.dump()
    poly = shape(poly_geo)
    if not poly.is_valid or not poly.is_simple:
        return EngineResult({}, False, "PLOT_POLYGON_SELF_INTERSECT")

    geod = Geod(ellps="WGS84")
    area_m2, _ = geod.geometry_area_perimeter(poly)
    area_m2 = abs(area_m2)
    area_ha = area_m2 / 10_000
    if area_ha < 0.05:
        return EngineResult({}, False, "PLOT_AREA_TOO_SMALL")
    if area_ha > 10.0:
        return EngineResult({}, False, "PLOT_AREA_TOO_LARGE")

    pin_point = Point(req.pin.lng, req.pin.lat)
    if not poly.contains(pin_point):
        return EngineResult({}, False, "PLOT_PIN_OUTSIDE_POLYGON")

    flags: list[str] = []
    state_code = req.state_code
    if state_code is None:
        distances = [
            (haversine(req.pin.lat, req.pin.lng, c["lat"], c["lng"]), c["state_code"])
            for c in data.state_centroids
        ]
        distances.sort(key=lambda x: x[0])
        if not distances or distances[0][0] > 600:
            return EngineResult({}, False, "PLOT_STATE_UNSUPPORTED")
        state_code = distances[0][1]
        if state_code not in data.kvk:
            return EngineResult({}, False, "PLOT_STATE_UNSUPPORTED")
        if len(distances) > 1 and distances[1][0] - distances[0][0] < 20:
            flags.append("BORDER_STATE_AMBIGUOUS")
    if state_code not in data.kvk:
        return EngineResult({}, False, "PLOT_STATE_UNSUPPORTED")

    district_code = req.district_code
    if district_code is None:
        candidates = data.kvk[state_code]
        if candidates:
            nearest = min(candidates, key=lambda k: haversine(req.pin.lat, req.pin.lng, k["lat"], k["lng"]))
            district_code = nearest["district_code"]
        else:
            district_code = f"STATE_{state_code}"

    override = req.ha_per_bigha_override
    bigha_entry = data.bigha_conversion.get(req.bigha_state_code or state_code)
    if override is not None:
        factor, basis = override, "farmer_override"
    elif bigha_entry is not None:
        factor, basis = bigha_entry["ha_per_bigha"], bigha_entry["basis"]
    else:
        factor, basis = data.bigha_conversion["DEFAULT"]["ha_per_bigha"], "fallback_standard"
    area_acres = area_ha * 2.471054
    area_bigha = area_ha / factor

    centroid = poly.centroid
    centroid_section = {"lat": float(centroid.y), "lng": float(centroid.x)}
    moved = 0.0
    previous = session.get("plot", {}).get("centroid")
    if previous:
        moved = haversine(previous["lat"], previous["lng"], centroid_section["lat"], centroid_section["lng"])

    crop_row = data.crops[str(req.crop_id)]
    today = clock.today_ist()
    das = (today - req.sowing_date).days
    total_days = sum(crop_row["stage_days"])
    if today > req.sowing_date + dt.timedelta(days=total_days):
        return EngineResult({}, False, "CROP_CYCLE_COMPLETED")
    if today + dt.timedelta(days=90) < req.sowing_date:
        return EngineResult({}, False, "CROP_SOWING_TOO_FAR_FUTURE")
    stage, kc = crop.crop_stage(das, crop_row)

    source, rows, fetched_at = await weather.get_daily_weather(
        centroid_section["lat"], centroid_section["lng"], today, district_code, state_code,         {"et0_climatology": data.et0_climatology},
        clock,
    )
    weather_flags = []
    if source == "climatology_fallback":
        weather_flags.append("WEATHER_FETCH_FAILED")
    daily_models = [DailyWeather(date=r["date"], precip_mm=r["precip_mm"], et0_mm=r["et0_mm"]) for r in rows]
    aggregation = crop.weather_aggregation([r.dump() for r in daily_models], kc)

    plot = PlotSection(
        pin=req.pin,
        polygon=req.polygon,
        area_m2=area_m2,
        area_ha=area_ha,
        area_acres=area_acres,
        area_bigha=area_bigha,
        ha_per_bigha_used=factor,
        bigha_basis=basis,
        area_source="pyproj_geod",
        centroid=centroid_section,
        state_code=state_code,
        bigha_state_code=req.bigha_state_code or state_code,
        district_code=district_code,
        ha_per_bigha_override=override,
        validation_flags=flags + weather_flags,
    )
    crop_section = CropSection(
        crop_id=req.crop_id,
        sowing_date=req.sowing_date,
        days_after_sowing=das,
        growth_stage=stage,
        kc_today=kc,
        total_cycle_days=total_days,
        recommended_method=crop_row["recommended_method"],
    )
    weather_section = WeatherSection(
        source=source,
        fetched_at=fetched_at,
        daily=daily_models,
        **aggregation,
    )
    Stage1Data.model_validate({"plot": plot.dump(), "crop": crop_section.dump(), "weather": weather_section.dump()})
    return EngineResult(
        {"plot": plot.dump(), "crop": crop_section.dump(), "weather": weather_section.dump()},
        True,
        centroid_moved_km=moved,
    )
