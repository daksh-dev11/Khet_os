from fastapi import APIRouter, Request

router = APIRouter(prefix="/v1")


@router.get("/health")
async def health(request: Request):
    settings = request.app.state.settings
    data = request.app.state.data if hasattr(request.app.state, "data") else None
    if data is None:
        from app.data.loader import get_bundle
        data = get_bundle()
    from app.clock import Clock
    clock = Clock(settings.khet_today)
    return {
        "status": "ok",
        "data_version": data.data_version,
        "schema_version": "1.0.0",
        "server_time": clock.now_iso(),
    }
