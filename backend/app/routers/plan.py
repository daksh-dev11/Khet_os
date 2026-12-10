from __future__ import annotations

import gzip
import json

from fastapi import APIRouter, Depends

from app.deps import Ctx, get_ctx
from app.engine.plan import round_plan_coords
from app.models.stage6 import PlanCompileRequest
from app.routers.runner import compile_plan_engine, run_stage

router = APIRouter(prefix="/v1")


@router.post("/plan/compile")
async def plan_compile(req: PlanCompileRequest, ctx: Ctx = Depends(get_ctx)):
    envelope = await run_stage(ctx, stage=6, req=req, engine=compile_plan_engine)
    plan = envelope["data"].get("plan")
    if plan is not None:
        size = len(gzip.compress(json.dumps(envelope, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")))
        if size > 15360:
            rounded = round_plan_coords(plan, 5)
            envelope["data"]["plan"] = rounded
            flags = rounded.setdefault("flags", [])
            if "PAYLOAD_TOO_LARGE" not in flags:
                flags.append("PAYLOAD_TOO_LARGE")
            async with ctx.store.locked(ctx.device_id, ctx.session_id, create=False) as tx:
                stored = round_plan_coords(tx.session["plan"], 5)
                stored_flags = stored.setdefault("flags", [])
                if "PAYLOAD_TOO_LARGE" not in stored_flags:
                    stored_flags.append("PAYLOAD_TOO_LARGE")
                tx.session["plan"] = stored
                tx.touch(6, ctx.clock.now_iso())
    return envelope
