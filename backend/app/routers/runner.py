from __future__ import annotations

import inspect

from app.engine import audit, geo, hydraulics, kvk, plan, soil, subsidy
from app.engine.result import EngineResult
from app.gates.cascade import apply_stage_result
from app.gates.hashing import gate_hash, request_hash
from app.models.envelope import build_envelope
from app.models.stage1 import PlotAnalyzeRequest
from app.models.stage2 import SoilClassifyRequest
from app.models.stage3 import AuditRetrofitRequest
from app.models.stage4 import HydraulicsRequest
from app.models.stage5 import SubsidyMatchRequest
from app.models.stage6 import PlanCompileRequest


async def execute_stage(
    tx,
    *,
    stage: int,
    req,
    engine,
    data,
    clock,
    gated: bool = True,
    new_hash: str | None = None,
):
    tx.assert_unlocked(stage)
    tx.merge(req.session_patch(), keep_existing_on_none=False)
    if gated:
        tx.session["_requests"][str(stage)] = req.model_dump(mode="json")
    result = engine(req, tx.session, data, clock)
    if inspect.isawaitable(result):
        result = await result
    tx.merge(result.sections, keep_existing_on_none=True)
    if gated:
        hash_value = (
            new_hash
            if new_hash is not None
            else (request_hash(req) if stage < 6 else gate_hash(tx.session, 6))
        )
        apply_stage_result(
            tx.session["gates"],
            stage,
            hash_value,
            result.validation_ok,
            result.reject_code,
            result.centroid_moved_km,
        )
    tx.touch(stage, clock.now_iso())
    return result


async def run_stage(ctx, *, stage: int, req, engine, gated: bool = True, creates_session: bool = False) -> dict:
    async with ctx.store.locked(
        ctx.device_id,
        ctx.session_id,
        create=creates_session,
        locale=getattr(req, "locale", "en"),
        preset_id=getattr(req, "preset_id", None),
    ) as tx:
        result = await execute_stage(
            tx,
            stage=stage,
            req=req,
            engine=engine,
            data=ctx.data,
            clock=ctx.clock,
            gated=gated,
        )
    return build_envelope(tx, result.response_sections if result.response_sections is not None else result.sections)


async def rerun_stage(tx, stage: int, data, clock):
    if stage == 1:
        req = PlotAnalyzeRequest.model_validate(tx.session["_requests"]["1"])
        engine = geo.analyze_plot
    elif stage == 2:
        req = SoilClassifyRequest.model_validate(tx.session["_requests"]["2"])
        engine = soil.classify
    elif stage == 3:
        req = AuditRetrofitRequest.model_validate(tx.session["_requests"]["3"])
        engine = audit.retrofit
    elif stage == 4:
        req = HydraulicsRequest.model_validate(tx.session["_requests"]["4"])
        engine = hydraulics.check
    elif stage == 5:
        req = SubsidyMatchRequest.model_validate(tx.session["_requests"]["5"])
        engine = subsidy.match
    else:
        req = PlanCompileRequest()
        engine = compile_plan_engine
    return await execute_stage(
        tx,
        stage=stage,
        req=req,
        engine=engine,
        data=data,
        clock=clock,
        gated=True,
        new_hash=tx.session["gates"][f"G{stage}"]["input_hash"],
    )


async def compile_plan_engine(req, session, data, clock):
    try:
        section = plan.compile_plan(session, data, clock)
    except Exception as exc:
        from app.engine.zones import SplitterError
        if isinstance(exc, SplitterError):
            return EngineResult({}, False, "PLAN_SPLITTER_UNEVEN")
        from app.errors import KhetError
        if isinstance(exc, KhetError) and exc.code == "PLAN_SPLITTER_UNEVEN":
            return EngineResult({}, False, "PLAN_SPLITTER_UNEVEN")
        raise
    full = {"plan": section}
    return EngineResult(full, True, response_sections={"plan": plan.response_view(section)})
