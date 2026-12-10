import re

from fastapi import APIRouter, Depends
from pydantic import StringConstraints
from typing import Annotated

from app.deps import Ctx, get_ctx
from app.gates.submit import submit_gate
from app.models.envelope import build_envelope
from app.models.gates import GateSubmitRequest, GateSubmitData

router = APIRouter(prefix="/v1")
GateId = Annotated[str, StringConstraints(pattern=r"^G[1-6]$")]


@router.post("/gates/{gate_id}/submit")
async def submit_gate_route(gate_id: GateId, body: GateSubmitRequest, ctx: Ctx = Depends(get_ctx)):
    async with ctx.store.locked(ctx.device_id, ctx.session_id, create=False) as tx:
        gate = await submit_gate(tx, gate_id, body, ctx.data, ctx.clock)
        data = GateSubmitData(gate=gate, plan_status=tx.session["plan"].get("status"))
    return build_envelope(tx, data.model_dump(mode="json"))
