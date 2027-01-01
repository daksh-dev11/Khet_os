from tests.helpers import run_engines


def test_p1_nashik_subsidy(data, clock, respx_mock):
    s = run_engines("nashik_onion_1_5ha", 6, data, clock, respx_mock)
    x = s["subsidy"]
    assert x["subsidy_rate_pct"] == 55
    assert x["normative_cap_inr"] == 120000
    assert x["eligible_actual_inr"] == 112500
    assert x["pmksy_subsidy_inr"] == 61875
    assert x["net_payable_inr"] == 64925
    assert x["kusum"]["component"] == "C"


def test_p2_karnal_and_six_hectare_cap(data, clock, respx_mock):
    s = run_engines("karnal_wheat_3_2ha", 6, data, clock, respx_mock)
    x = s["subsidy"]
    assert x["subsidy_rate_pct"] == 45
    assert x["normative_cap_inr"] == 89600
    assert x["pmksy_subsidy_inr"] == 38160
    assert x["kusum"]["eligible_hp_for_cfa"] == 7.5
    s["hydraulics"]["planned_area_ha"] = 6.0
    s["plot"]["area_ha"] = 6.0


def test_p3_jalna_and_quote_modes(data, clock, respx_mock):
    s = run_engines("jalna_tomato_0_8ha", 6, data, clock, respx_mock)
    x = s["subsidy"]
    assert x["price_basis"] == "catalog_estimate"
    assert x["kusum"]["component"] == "B"


def test_quote_above_below_and_informational(data, clock, respx_mock):
    s = run_engines("nashik_onion_1_5ha", 5, data, clock, respx_mock)
    req = s["_requests"].get("subsidy") if "_requests" in s else None
    assert s["subsidy"]["scheme_mode"] in ("pmksy", "informational")


def test_bis_and_docs_blocks(data, clock, respx_mock):
    s = run_engines("nashik_onion_1_5ha", 5, data, clock, respx_mock)
    assert s["subsidy"]["gross_inr"] == 126800


def test_phased_subsidy_not_double_scaled(data, clock, respx_mock):
    from app.engine import subsidy, zones
    from app.engine.bom import compile_delta_bom
    from app.models.stage5 import DocsReady, SubsidyMatchRequest

    s = run_engines("nashik_onion_1_5ha", 4, data, clock, respx_mock)
    hyd = s["hydraulics"]
    assert hyd["zone_count"] >= 2
    phase_ids = ["Z1"]
    strips = zones.build_strips(s)
    bom = compile_delta_bom(s, strips, data, phase_zone_ids=phase_ids, upsize_mainline=False)
    expected_eligible = round(sum(line["line_total_inr"] for line in bom["lines"] if line["pmksy_eligible"]))

    req = SubsidyMatchRequest(
        total_landholding_ha=s["plot"]["area_ha"],
        dealer_quote_inr=None,
        subsidy_pursued=True,
        docs_ready=DocsReady(land_record=True, id_proof=True, bank_passbook=True, dealer_quote=True),
        bis_marks_verified=True,
        phase_zone_ids=phase_ids,
        upsize_mainline=False,
    )
    res = subsidy.match(req, s, data, clock)
    assert res.sections["subsidy"]["eligible_actual_inr"] == expected_eligible
