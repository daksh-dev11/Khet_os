from __future__ import annotations

import datetime as dt

from app.errors import KhetError
from app.engine.result import EngineResult
from app.models.stage2 import SoilClassification


def _rating(value: float, low: float, medium_high: float) -> str:
    if value < low:
        return "low"
    if value <= medium_high:
        return "medium"
    return "high"


def classify(req, session, data, clock) -> EngineResult:
    district = req.district_code or session.get("plot", {}).get("district_code")
    state = session.get("plot", {}).get("state_code")
    today = clock.today_ist()

    if req.mode == "shc_card":
        values = (req.n_kg_ha, req.p_kg_ha, req.k_kg_ha, req.ph, req.ec_ds_m, req.oc_pct)
        if any(value is None for value in values):
            raise KhetError(422, "SOIL_SHC_INCOMPLETE", "SHC card values are incomplete.", "मृदा स्वास्थ्य कार्ड के मान अधूरे हैं।")
        if req.shc_issue_date is not None and req.shc_issue_date > today:
            return EngineResult({}, False, "SOIL_SHC_FUTURE_DATE")
        confidence = "verified"
        baseline_source = None
        n, p, k, ph, ec, oc = values
        shc_issue_date = req.shc_issue_date
    else:
        baseline = data.district_soil_baseline["districts"].get(district)
        if baseline is None:
            baseline = data.district_soil_baseline["states"].get(f"STATE_{state}")
            baseline_source = "state"
        else:
            baseline_source = "district"
        if baseline is None:
            return EngineResult({}, False, "SOIL_BASELINE_NOT_FOUND")
        n = baseline["n_kg_ha"]
        p = baseline["p_kg_ha"]
        k = baseline["k_kg_ha"]
        ph = baseline["ph"]
        ec = baseline["ec_ds_m"]
        oc = baseline["oc_pct"]
        confidence = baseline.get("confidence", "provisional")
        shc_issue_date = None

    n_class = _rating(n, 280, 560)
    p_class = _rating(p, 10, 25)
    k_class = _rating(k, 108, 280)
    oc_class = _rating(oc, 0.50, 0.75)
    ph_class = "acidic" if ph < 6.0 else ("acceptable" if ph <= 8.5 else "alkaline")
    ec_class = "normal" if ec <= 1.0 else ("marginal" if ec <= 2.0 else "high")

    flags = []
    crop_id = session.get("crop", {}).get("crop_id")
    crop_row = data.crops.get(crop_id)
    ec_threshold = crop_row["ec_threshold_ds_m"] if crop_row else 2.0
    if ec > ec_threshold:
        flags.append("HIGH_EC_FOR_CROP")
    if ph > 8.5:
        flags.append("ALKALINE_FLUSHING_ADVISED")
    if oc < 0.50:
        flags.append("LOW_OC_MULCH_ADVISED")
    if req.mode == "shc_card" and shc_issue_date is not None:
        years = (today - shc_issue_date).days / 365.25
        if years > 3:
            flags.append("STALE_SHC")

    classification = SoilClassification(
        mode=req.mode,
        confidence=confidence,
        sample_status=req.sample_status,
        district_code=district,
        baseline_source=baseline_source,
        shc_issue_date=shc_issue_date,
        n_kg_ha=n,
        p_kg_ha=p,
        k_kg_ha=k,
        ph=ph,
        ec_ds_m=ec,
        oc_pct=oc,
        n_class=n_class,
        p_class=p_class,
        k_class=k_class,
        ph_class=ph_class,
        ec_class=ec_class,
        oc_class=oc_class,
        advisory_flags=flags,
    )
    return EngineResult({"soil": classification.dump()})
