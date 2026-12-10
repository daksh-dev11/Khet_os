from __future__ import annotations

import datetime as dt
import httpx

from app.engine import audit, geo, kvk, plan, soil, subsidy, hydraulics
from app.presets import build_requests, load_preset
from app.models.stage2 import KvkNearestRequest


def run_engines(preset_id, through_stage, data, clock, respx_mock) -> dict:
    from app.models.session import new_session

    preset = load_preset(__import__("pathlib").Path(__file__).resolve().parents[2] / "public" / "presets", preset_id)
    req = build_requests(preset, clock.today_ist())
    session = new_session("test-device", "test-session", locale=req.plot.locale, preset_id=preset_id, now_iso=clock.now_iso())

    respx_mock.get(url__regex=r"https://api\.open-meteo\.com/v1/forecast.*").mock(
        return_value=httpx.Response(
            200,
            json={
                "daily": {
                    "precipitation_sum": [0.0] * 7,
                    "et0_fao_evapotranspiration": [3.1] * 7,
                }
            },
        )
    )

    import asyncio
    geo_result = asyncio.run(geo.analyze_plot(req.plot, session, data, clock))
    _merge(session, geo_result.sections)
    if through_stage <= 1:
        return session

    kvk_result = kvk.nearest(KvkNearestRequest(), session=session, data=data, clock=clock)
    _merge(session, kvk_result.sections)
    soil_result = soil.classify(req.soil, session, data, clock)
    _merge(session, soil_result.sections)
    if through_stage <= 2:
        return session

    audit_result = audit.retrofit(req.audit, session, data, clock)
    _merge(session, audit_result.sections)
    if through_stage < 3:
        return session

    hyd_result = hydraulics.check(req.hydraulics, session, data, clock)
    _merge(session, hyd_result.sections)
    if through_stage < 4:
        return session

    sub_result = subsidy.match(req.subsidy, session, data, clock)
    _merge(session, sub_result.sections)
    if through_stage < 5:
        return session

    plan_result = plan.compile_plan(session, data, clock)
    session["plan"] = plan_result

    for gate in session["gates"].values():
        gate["status"] = "passed"
        gate["verification_mode"] = "preset_attested"
    return session


def _merge(session: dict, sections: dict) -> None:
    for name, section in sections.items():
        if isinstance(section, dict) and name in session and isinstance(session[name], dict):
            session[name].update(section)
        else:
            session[name] = section
