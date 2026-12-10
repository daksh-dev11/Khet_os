from fastapi import APIRouter, Depends

from app.deps import Ctx, get_ctx
from app.engine import audit, geo, hydraulics, kvk, soil, subsidy
from app.models.stage1 import PlotAnalyzeRequest
from app.models.stage2 import KvkNearestRequest, SoilClassifyRequest
from app.models.stage3 import AuditRetrofitRequest
from app.models.stage4 import HydraulicsRequest
from app.models.stage5 import SubsidyMatchRequest
from app.routers.runner import run_stage

router = APIRouter(prefix="/v1")


@router.post("/plot/analyze")
async def plot_analyze(req: PlotAnalyzeRequest, ctx: Ctx = Depends(get_ctx)):
    return await run_stage(ctx, stage=1, req=req, engine=geo.analyze_plot, creates_session=True)


@router.post("/kvk/nearest")
async def kvk_nearest(req: KvkNearestRequest, ctx: Ctx = Depends(get_ctx)):
    return await run_stage(ctx, stage=2, req=req, engine=kvk.nearest, gated=False)


@router.post("/soil/classify")
async def soil_classify(req: SoilClassifyRequest, ctx: Ctx = Depends(get_ctx)):
    return await run_stage(ctx, stage=2, req=req, engine=soil.classify)


@router.post("/audit/retrofit")
async def audit_retrofit(req: AuditRetrofitRequest, ctx: Ctx = Depends(get_ctx)):
    return await run_stage(ctx, stage=3, req=req, engine=audit.retrofit)


@router.post("/hydraulics/check")
async def hydraulics_check(req: HydraulicsRequest, ctx: Ctx = Depends(get_ctx)):
    return await run_stage(ctx, stage=4, req=req, engine=hydraulics.check)


@router.post("/subsidy/match")
async def subsidy_match(req: SubsidyMatchRequest, ctx: Ctx = Depends(get_ctx)):
    return await run_stage(ctx, stage=5, req=req, engine=subsidy.match)
