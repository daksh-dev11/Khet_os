from fastapi import APIRouter, Depends, Query, Request

from app.deps import Ctx, get_ctx
from app.engine import audit, geo, hydraulics, kvk, soil, subsidy
from app.engine.plan import response_view
from app.gates.submit import required_checks, submit_gate
from app.models.envelope import build_envelope
from app.models.gates import GateSubmitRequest
from app.models.stage2 import KvkNearestRequest
from app.models.stage6 import PlanCompileRequest
from app.presets import build_requests, load_preset
from app.routers.runner import execute_stage, compile_plan_engine

router = APIRouter(prefix="/v1")


@router.get("/presets/{preset_id}")
async def get_preset(preset_id: str, request: Request):
    return load_preset(request.app.state.settings.khet_preset_dir, preset_id)


@router.post("/presets/{preset_id}/apply")
async def apply_preset(
    preset_id: str,
    stage: int = Query(default=6, ge=1, le=6),
    ctx: Ctx = Depends(get_ctx),
):
    preset = load_preset(ctx.settings.khet_preset_dir, preset_id)
    reqs = build_requests(preset, ctx.clock.today_ist())

    async with ctx.store.locked(
        ctx.device_id,
        ctx.session_id,
        create=True,
        reset=True,
        locale=preset["locale"],
        preset_id=preset_id,
    ) as tx:
        stage_reached = 1

        r1 = await execute_stage(tx, stage=1, req=reqs.plot, engine=geo.analyze_plot, data=ctx.data, clock=ctx.clock)
        if not r1.validation_ok:
            stage_reached = 1
        else:
            if stage >= 2:
                gate = tx.session["gates"]["G1"]
                required = required_checks(1, tx.session)
                await submit_gate(
                    tx,
                    "G1",
                    GateSubmitRequest(
                        input_hash=gate["input_hash"],
                        checks={key: True for key in required},
                        evidence={},
                        verification_mode="preset_attested",
                    ),
                    ctx.data,
                    ctx.clock,
                )
            if stage >= 2:
                r2kvk = await execute_stage(
                    tx,
                    stage=2,
                    req=KvkNearestRequest(),
                    engine=kvk.nearest,
                    data=ctx.data,
                    clock=ctx.clock,
                    gated=False,
                )
                nearest = r2kvk.sections["kvk"]["nearest"]
                if nearest:
                    reqs.soil.kvk_selected_id = nearest[0]["kvk_id"]
                req2 = await execute_stage(tx, stage=2, req=reqs.soil, engine=soil.classify, data=ctx.data, clock=ctx.clock)
                if not req2.validation_ok:
                    stage_reached = 2
                elif stage >= 3:
                    gate = tx.session["gates"]["G2"]
                    required = required_checks(2, tx.session)
                    nearest = tx.session["kvk"].get("nearest") or []
                    await submit_gate(
                        tx,
                        "G2",
                        GateSubmitRequest(
                            input_hash=gate["input_hash"],
                            checks={key: True for key in required},
                            evidence={"kvk_selected_id": nearest[0]["kvk_id"] if nearest else None},
                            verification_mode="preset_attested",
                        ),
                        ctx.data,
                        ctx.clock,
                    )

        if stage_reached == 1 and r1.validation_ok and stage >= 2:
            stage_reached = 2
        if stage >= 3 and stage_reached == 2:
            r3 = await execute_stage(tx, stage=3, req=reqs.audit, engine=audit.retrofit, data=ctx.data, clock=ctx.clock)
            if not r3.validation_ok:
                stage_reached = 3
            else:
                stage_reached = 3
                if stage >= 4:
                    gate = tx.session["gates"]["G3"]
                    required = required_checks(3, tx.session)
                    await submit_gate(
                        tx,
                        "G3",
                        GateSubmitRequest(
                            input_hash=gate["input_hash"],
                            checks={key: True for key in required},
                            evidence={},
                            verification_mode="preset_attested",
                        ),
                        ctx.data,
                        ctx.clock,
                    )

        if stage >= 4 and stage_reached == 3:
            r4 = await execute_stage(tx, stage=4, req=reqs.hydraulics, engine=hydraulics.check, data=ctx.data, clock=ctx.clock)
            if not r4.validation_ok:
                stage_reached = 4
            else:
                stage_reached = 4
                if stage >= 5:
                    gate = tx.session["gates"]["G4"]
                    required = required_checks(4, tx.session)
                    await submit_gate(
                        tx,
                        "G4",
                        GateSubmitRequest(
                            input_hash=gate["input_hash"],
                            checks={key: True for key in required},
                            evidence={"bucket_runs_l": tx.session["hydraulics"].get("bucket_runs_l", [])},
                            verification_mode="preset_attested",
                        ),
                        ctx.data,
                        ctx.clock,
                    )

        if stage >= 5 and stage_reached == 4:
            r5 = await execute_stage(tx, stage=5, req=reqs.subsidy, engine=subsidy.match, data=ctx.data, clock=ctx.clock)
            if not r5.validation_ok:
                stage_reached = 5
            else:
                stage_reached = 5
                if stage >= 6:
                    gate = tx.session["gates"]["G5"]
                    required = required_checks(5, tx.session)
                    await submit_gate(
                        tx,
                        "G5",
                        GateSubmitRequest(
                            input_hash=gate["input_hash"],
                            checks={key: True for key in required},
                            evidence={"scheme_mode": tx.session["subsidy"].get("scheme_mode", "informational")},
                            verification_mode="preset_attested",
                        ),
                        ctx.data,
                        ctx.clock,
                    )

        if stage >= 6 and stage_reached == 5:
            r6 = await execute_stage(
                tx,
                stage=6,
                req=PlanCompileRequest(),
                engine=compile_plan_engine,
                data=ctx.data,
                clock=ctx.clock,
            )
            if r6.validation_ok:
                stage_reached = 6
            else:
                stage_reached = 6

        for n in range(1, min(stage, 6)):
            gate = tx.session["gates"][f"G{n}"]
            if gate["status"] != "passed" and gate["status"] in ("awaiting_hitl", "invalidated", "rejected"):
                if gate["status"] == "rejected":
                    break
                evidence = {}
                if n == 2:
                    nearest = tx.session["kvk"].get("nearest") or []
                    evidence = {"kvk_selected_id": nearest[0]["kvk_id"] if nearest else None}
                elif n == 4:
                    evidence = {"bucket_runs_l": tx.session["hydraulics"].get("bucket_runs_l", [])}
                elif n == 5:
                    evidence = {
                        "scheme_mode": tx.session["subsidy"].get("scheme_mode", "informational")
                    }
                required = required_checks(n, tx.session)
                body = GateSubmitRequest(
                    input_hash=gate["input_hash"],
                    checks={key: True for key in required},
                    evidence=evidence,
                    verification_mode="preset_attested",
                )
                await submit_gate(tx, f"G{n}", body, ctx.data, ctx.clock)

        data = {}
        for section in ("plot", "crop", "weather", "kvk", "soil", "resources", "hydraulics", "subsidy", "plan"):
            value = tx.session.get(section)
            if value:
                if section == "plan":
                    value = dict(value)
                    value.pop("simulator_profile", None)
                data[section] = value

        import gzip
        import json
        envelope = build_envelope(tx, data)
        envelope["preset_id"] = preset_id
        envelope["stage_reached"] = stage_reached
        if stage_reached == 6:
            size = len(gzip.compress(json.dumps(envelope, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")))
            if size >= 15360:
                envelope["data"]["plan"] = response_view(envelope["data"]["plan"])

    return envelope
