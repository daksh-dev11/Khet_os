from app.engine.bom import compile_delta_bom
from app.engine.zones import build_strips
from app.errors import KhetError
from app.data.loader import snapshot_hash
from tests.helpers import run_engines


def test_b1_golden_totals_and_lines(preset, data, clock, respx_mock):
    a = run_engines("nashik_onion_1_5ha", 6, data, clock, respx_mock)
    assert a["plan"]["gross_inr"] == 126800
    assert len(a["plan"]["delta_bom"]) == 7
    b = run_engines("karnal_wheat_3_2ha", 6, data, clock, respx_mock)
    assert b["plan"]["gross_inr"] == 100400


def test_reused_items_and_optional_lines(preset, data, clock, respx_mock):
    a = run_engines("nashik_onion_1_5ha", 6, data, clock, respx_mock)
    ids = {item["sku_id"] for item in a["plan"]["reused_items"]}
    assert {"EXIST-PUMP", "EXIST-STARTER", "EXIST-GATEWAY"} <= ids
    b = run_engines("karnal_wheat_3_2ha", 6, data, clock, respx_mock)
    assert b["plan"]["optional_lines"][0]["sku_id"] == "GW-ANDROID-KIT"


def test_gi_adapter_friction_upsize_and_storage(preset, data, clock, respx_mock):
    session = run_engines("nashik_onion_1_5ha", 6, data, clock, respx_mock)
    session["resources"]["inventory"]["mainline"]["material"] = "gi"
    strips = build_strips(session)
    bom = compile_delta_bom(session, strips, data, phase_zone_ids=[], upsize_mainline=False)
    assert "ADP-GI-ADAPTER" in {line["sku_id"] for line in bom["lines"]}
    session["hydraulics"]["friction_class"] = "high"
    session["hydraulics"]["recommended_pipe_diameter_mm"] = 110
    bom = compile_delta_bom(session, build_strips(session), data, phase_zone_ids=[], upsize_mainline=False)
    assert any(line["sku_id"] == "PVC-MAIN-110" for line in bom["lines"])
    session["hydraulics"]["deficit_resolution"] = "add_storage"
    session["hydraulics"]["required_storage_l"] = 1000
    bom = compile_delta_bom(session, build_strips(session), data, phase_zone_ids=[], upsize_mainline=False)
    assert any(line["sku_id"] == "TNK-STOR-1000L" for line in bom["lines"])


def test_no_pump_is_local_catalog_only(preset, data, clock, respx_mock):
    session = run_engines("nashik_onion_1_5ha", 6, data, clock, respx_mock)
    before = snapshot_hash(data)
    session["resources"]["inventory"]["pump"]["present"] = False
    session["hydraulics"]["pump_hp"] = None
    session["hydraulics"]["planned_pump_hp"] = 5
    session["hydraulics"]["planned_pump_type"] = "electric_3phase"
    bom = compile_delta_bom(session, build_strips(session), data, phase_zone_ids=[], upsize_mainline=False)
    assert any(line["sku_id"] == "PMP-electric_3phase-5HP" for line in bom["lines"])
    assert snapshot_hash(data) == before


def test_phasing_and_empty_zone_error(preset, data, clock, respx_mock):
    session = run_engines("nashik_onion_1_5ha", 6, data, clock, respx_mock)
    strips = build_strips(session)
    bom = compile_delta_bom(session, strips, data, phase_zone_ids=["Z1"], upsize_mainline=False)
    assert bom["lines"]
    try:
        compile_delta_bom(session, strips, data, phase_zone_ids=["Z99"], upsize_mainline=False)
        assert False
    except KhetError as exc:
        assert exc.code == "PLAN_ZONE_COUNT_MISMATCH"
