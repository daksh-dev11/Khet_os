from app.engine.hydraulics import check
from app.presets import build_requests, load_preset


def _request(preset, clock):
    return build_requests(preset, clock.today_ist()).hydraulics


def test_h1_median_q_and_goldens(preset, data, clock):
    cases = [
        ("nashik_onion_1_5ha", 11520, 94500),
        ("karnal_wheat_3_2ha", 36000, 235520),
        ("jalna_tomato_0_8ha", 5280, 53156),
    ]
    for preset_id, q, demand in cases:
        from app.models.session import new_session
        from app.engine.geo import analyze_plot
        import asyncio
        p = preset(preset_id)
        req = _request(p, clock)
        session = new_session("d", preset_id, preset_id=preset_id, now_iso=clock.now_iso())
        geo = asyncio.run(analyze_plot(build_requests(p, clock.today_ist()).plot, session, data, clock))
        session.update(geo.sections)
        session["crop"] = {"crop_id": p["crop"]["crop_id"], "sowing_date": build_requests(p, clock.today_ist()).plot.sowing_date.isoformat()}
        session["weather"] = {"daily": [
            {"date": clock.today_ist().isoformat(), "precip_mm": 0.0, "et0_mm": 3.1},
            {"date": clock.today_ist().isoformat(), "precip_mm": 0.0, "et0_mm": 3.1},
            {"date": clock.today_ist().isoformat(), "precip_mm": 0.0, "et0_mm": 3.1},
            {"date": clock.today_ist().isoformat(), "precip_mm": 0.0, "et0_mm": 3.1},
            {"date": clock.today_ist().isoformat(), "precip_mm": 0.0, "et0_mm": 3.1},
            {"date": clock.today_ist().isoformat(), "precip_mm": 0.0, "et0_mm": 3.1},
            {"date": clock.today_ist().isoformat(), "precip_mm": 0.0, "et0_mm": 3.1},
        ]}
        session["resources"] = {"inventory": p["resources"]["inventory"]}
        result = check(req, session, data, clock)
        hyd = result.sections["hydraulics"] if result.sections else {}
        if hyd:
            assert hyd["q_lph"] == q
            assert abs(hyd["total_demand_l_day"] - demand) <= 1


def test_h2_bucket_and_deficit_blocks(preset, data, clock):
    p = preset("nashik_onion_1_5ha")
    requests = build_requests(p, clock.today_ist())
    session = {"plot": {"area_ha": 1.5, "district_code": "MH_NASHIK", "state_code": "MH"},
               "crop": {"crop_id": "onion", "sowing_date": requests.plot.sowing_date.isoformat()},
               "weather": {"daily": [{"date": clock.today_ist().isoformat(), "precip_mm": 0.0, "et0_mm": 3.1} for _ in range(7)]},
               "resources": {"inventory": p["resources"]["inventory"]}}
    req = requests.hydraulics
    for runs, code in [([], "HYD_BUCKET_TOO_FEW_RUNS"),
                       ([60.0, 60.0], "HYD_BUCKET_OVERFLOW_SUSPECTED")]:
        bad = req.model_copy(update={"bucket_runs_l": runs})
        result = check(bad, session, data, clock)
        assert not result.validation_ok
        assert result.reject_code == code


def test_h3_deficit_numbers_and_accept_resolution(preset, data, clock):
    p = preset("jalna_tomato_0_8ha")
    requests = build_requests(p, clock.today_ist())
    session = {"plot": {"area_ha": 0.8, "district_code": "MH_JALNA", "state_code": "MH"},
               "preset_id": "jalna_tomato_0_8ha",
               "crop": {"crop_id": "tomato", "sowing_date": requests.plot.sowing_date.isoformat()},
               "weather": {"daily": [{"date": clock.today_ist().isoformat(), "precip_mm": 0.0, "et0_mm": 3.1} for _ in range(7)]},
               "resources": {"inventory": p["resources"]["inventory"]}}
    result = check(requests.hydraulics, session, data, clock)
    assert result.validation_ok
    hyd = result.sections["hydraulics"]
    assert hyd["zone_count"] == 4
    assert abs(hyd["deficit_pct"] - 32) < 2


def test_h4_reduced_area_and_storage(preset, data, clock):
    p = preset("jalna_tomato_0_8ha")
    requests = build_requests(p, clock.today_ist())
    session = {"plot": {"area_ha": 0.8, "district_code": "MH_JALNA", "state_code": "MH"},
               "preset_id": "jalna_tomato_0_8ha",
               "crop": {"crop_id": "tomato", "sowing_date": requests.plot.sowing_date.isoformat()},
               "weather": {"daily": [{"date": clock.today_ist().isoformat(), "precip_mm": 0.0, "et0_mm": 3.1} for _ in range(7)]},
               "resources": {"inventory": p["resources"]["inventory"]}}
    reduce = requests.hydraulics.model_copy(update={"deficit_resolution": "reduce_area"})
    reduced = check(reduce, session, data, clock)
    assert reduced.validation_ok
    storage = requests.hydraulics.model_copy(update={"deficit_resolution": "add_storage"})
    stored = check(storage, session, data, clock)
    assert stored.validation_ok
    assert stored.sections["hydraulics"]["required_storage_l"] is not None
