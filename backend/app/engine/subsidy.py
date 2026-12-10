from __future__ import annotations

from app.engine import zones
from app.engine.bom import compile_delta_bom
from app.engine.result import EngineResult
from app.models.stage5 import SubsidySection, KusumSection, SubsidyMatchData


def match(req, session, data, clock) -> EngineResult:
    hyd = session["hydraulics"]
    plot = session["plot"]
    resources = session["resources"]
    planned = hyd["planned_area_ha"]
    total_landholding = req.total_landholding_ha if req.total_landholding_ha is not None else plot["area_ha"]
    if req.total_landholding_ha is None:
        landholding_flag = "SUB_LANDHOLDING_MISSING"
    else:
        landholding_flag = None

    strips = zones.build_strips(session)
    bom = compile_delta_bom(
        session,
        strips,
        data,
        phase_zone_ids=req.phase_zone_ids,
        upsize_mainline=req.upsize_mainline,
    )
    gross = bom["gross_inr"]

    zone_count = hyd["zone_count"]
    phase = bool(req.phase_zone_ids)
    k = len(set(req.phase_zone_ids)) if phase else zone_count
    effective_area = planned * k / zone_count if phase else planned
    subsidy_area = min(effective_area, 5.0)

    method = hyd["irrigation_method"]
    normative = {
        method: row["normative_cost_inr_per_ha"]
        for method, row in data.pmksy_normative_costs.items()
    }
    normative_cap = int(round(normative[method] * subsidy_area))

    f = subsidy_area / effective_area
    if phase:
        f *= k / zone_count
    if req.dealer_quote_inr is not None:
        eligible_actual = round(req.dealer_quote_inr * f)
        price_basis = "dealer_quote"
    else:
        eligible_actual = round(sum(
            line["line_total_inr"] for line in bom["lines"] if line["pmksy_eligible"]
        ) * f)
        price_basis = "catalog_estimate"
    eligible_cost = min(eligible_actual, normative_cap)
    not_subsidised = eligible_actual - eligible_cost

    rate = 55 if total_landholding <= data.pmksy_rates["small_marginal_max_ha"] else 45
    subsidy = round(eligible_cost * rate / 100)
    net = max(0, gross - subsidy)
    affordable = net <= resources["budget_inr"]

    pump = resources["inventory"]["pump"]
    pump_type = pump["pump_type"] if pump["present"] else hyd["planned_pump_type"]
    hp = pump["hp"] if pump["present"] else (hyd["pump_hp"] or hyd["planned_pump_hp"])
    power_source = hyd["power_source"]
    if pump_type in ("electric_3phase", "electric_1phase") and pump["present"]:
        component = "C"
    elif pump_type == "diesel" or not pump["present"] or power_source in ("diesel", "solar_standalone"):
        component = "B"
    else:
        component = None

    if hp is not None:
        eligible_hp = min(float(hp), data.kusum_rules["cfa_hp_cap"])
        cfa = int(round(data.kusum_rules["benchmark_inr_per_hp"] * eligible_hp * data.kusum_rules["cfa_central_pct"] / 100))
        eligible = True
        reason = None
    else:
        eligible_hp = None
        cfa = None
        eligible = False
        reason = "SUB_KUSUM_NOT_ELIGIBLE"

    kusum = KusumSection(
        component=component,
        eligible=eligible,
        eligible_hp_for_cfa=eligible_hp,
        indicative_cfa_inr=cfa,
        reason=reason,
        note=data.kusum_rules["note_en"],
        note_hi=data.kusum_rules["note_hi"],
    )

    flags = []
    if landholding_flag:
        flags.append(landholding_flag)
    if planned > 5:
        flags.append("SUB_AREA_OVER_CAP")
    if req.dealer_quote_inr is not None:
        if req.dealer_quote_inr > normative_cap:
            flags.append("SUB_QUOTE_ABOVE_CAP")
        elif req.dealer_quote_inr < normative_cap:
            flags.append("SUB_QUOTE_BELOW_CAP")
    if not affordable:
        flags.append("SUB_NOT_AFFORDABLE")
    if gross - subsidy < 0:
        flags.append("SUB_NEGATIVE_NET")

    validation_ok = True
    reject_code = None
    if req.subsidy_pursued and not req.bis_marks_verified:
        validation_ok = False
        reject_code = "SUB_BIS_NOT_VERIFIED"
        flags.append(reject_code)
    elif req.subsidy_pursued and not all((
        req.docs_ready.land_record,
        req.docs_ready.id_proof,
        req.docs_ready.bank_passbook,
        req.docs_ready.dealer_quote,
    )):
        validation_ok = False
        reject_code = "SUB_DOCS_INCOMPLETE"
        flags.append(reject_code)

    section = SubsidySection(
        price_basis=price_basis,
        scheme_mode="pmksy" if req.subsidy_pursued else "informational",
        subsidy_pursued=req.subsidy_pursued,
        total_landholding_ha=total_landholding,
        dealer_quote_inr=req.dealer_quote_inr,
        docs_ready=req.docs_ready,
        bis_marks_verified=req.bis_marks_verified,
        subsidy_rate_pct=rate,
        subsidy_area_ha=subsidy_area,
        normative_cap_inr=normative_cap,
        eligible_actual_inr=eligible_actual,
        eligible_cost_inr=eligible_cost,
        not_subsidised_inr=not_subsidised,
        gross_inr=gross,
        pmksy_subsidy_inr=subsidy,
        net_payable_inr=net,
        affordable=affordable,
        kusum=kusum,
        flags=flags,
        phase_zone_ids=sorted(set(req.phase_zone_ids)),
        upsize_mainline=req.upsize_mainline,
    )
    SubsidyMatchData.model_validate({"subsidy": section.dump()})
    if not validation_ok:
        return EngineResult({"subsidy": section.dump()}, False, reject_code)
    return EngineResult({"subsidy": section.dump()})
