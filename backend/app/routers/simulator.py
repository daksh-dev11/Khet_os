from fastapi import APIRouter, Depends

from app.deps import Ctx, get_ctx
from app.engine import simulator
from app.errors import KhetError
from app.models.envelope import build_envelope
from app.models.stage6 import SimulatorProfileRequest

router = APIRouter(prefix="/v1")


@router.post("/simulator/profile")
async def simulator_profile(req: SimulatorProfileRequest, ctx: Ctx = Depends(get_ctx)):
    async with ctx.store.locked(ctx.device_id, ctx.session_id, create=False) as tx:
        if "zones" not in tx.session.get("plan", {}):
            raise KhetError(409, "PLAN_NOT_COMPILED", "The plan is not compiled.", "योजना अभी तैयार नहीं है।")
        profile = tx.session["plan"].get("simulator_profile")
        if profile is None:
            profile = simulator.build_profile(tx.session)
            tx.session["plan"]["simulator_profile"] = profile
        tx.touch(6, ctx.clock.now_iso())
    return build_envelope(tx, {"plan": {"simulator_profile": profile}})
