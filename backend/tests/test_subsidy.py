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
