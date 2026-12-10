import datetime

from app.engine.soil import classify
from app.models.stage2 import SoilClassifyRequest


def test_preset_c_flags(data, clock):
    req = SoilClassifyRequest(
        mode="shc_card", n_kg_ha=230, p_kg_ha=12, k_kg_ha=150,
        ph=8.7, ec_ds_m=1.4, oc_pct=0.42,
    )
    session = {"plot": {"state_code": "MH", "district_code": "MH_JALNA"}, "crop": {"crop_id": "tomato"}}
    result = classify(req, session, data, clock)
    soil = result.sections["soil"]
    assert soil["ph_class"] == "alkaline"
    assert soil["ec_class"] == "marginal"
    assert "LOW_OC_MULCH_ADVISED" in soil["advisory_flags"]
    assert "ALKALINE_FLUSHING_ADVISED" in soil["advisory_flags"]
    assert "HIGH_EC_FOR_CROP" not in soil["advisory_flags"]
