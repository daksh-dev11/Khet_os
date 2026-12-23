from fastapi import APIRouter, Depends

from app.deps import Ctx, get_ctx
from app.models.telemetry import TelemetryIngestRequest, TelemetryLatestResponse

router = APIRouter(prefix="/v1")


@router.post("/telemetry/ingest", response_model=TelemetryLatestResponse)
async def telemetry_ingest(
    req: TelemetryIngestRequest, ctx: Ctx = Depends(get_ctx)
) -> dict:
    async with ctx.store.locked(ctx.device_id, ctx.session_id, create=False) as tx:
        plan = tx.session.get("plan", {})
        profile = plan.get("simulator_profile")
        fault = None
        if profile is not None and plan.get("status") in {"compiled", "commissioned"}:
            if req.current_a < profile["dry_run_threshold_a"]:
                fault = "dry_run"
            elif req.current_a > profile["overcurrent_threshold_a"]:
                fault = "overcurrent"

        latest = TelemetryLatestResponse(
            **req.dump(),
            fault=fault,
            received_at=ctx.clock.now_iso(),
        )
        tx.session["telemetry"] = latest.dump()
    return latest.dump()


@router.get("/telemetry/latest", response_model=TelemetryLatestResponse | None)
async def telemetry_latest(ctx: Ctx = Depends(get_ctx)) -> dict | None:
    session = await ctx.store.read_session(ctx.device_id, ctx.session_id)
    if session is None or session.get("telemetry") is None:
        return None
    return TelemetryLatestResponse.model_validate(session["telemetry"]).dump()
