from fastapi import FastAPI
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware

from app.config import load_settings
from app.db import MemoryStore
from app.db_postgres import PostgresStore
from app.errors import KhetError, khet_error_handler, validation_error_handler
from app.gates.guard import GateLockMiddleware
from app.routers import copilot, gates, health, plan, presets, simulator, stages, telemetry


def create_app(store=None, settings=None) -> FastAPI:
    settings = settings or load_settings()
    app = FastAPI(title="Khet-OS API", version="1.0.0")
    if store is not None:
        app.state.store = store
    elif settings.database_url:
        app.state.store = PostgresStore(settings.database_url)
    else:
        app.state.store = MemoryStore()
    app.state.settings = settings
    app.add_exception_handler(KhetError, khet_error_handler)
    app.add_exception_handler(RequestValidationError, validation_error_handler)
    app.add_middleware(GateLockMiddleware)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.allowed_origins,
        allow_methods=["GET", "POST", "OPTIONS"],
        allow_headers=["Content-Type", "X-Device-Id", "X-Session-Id"],
    )
    app.include_router(health.router)
    app.include_router(presets.router)
    app.include_router(stages.router)
    app.include_router(plan.router)
    app.include_router(simulator.router)
    app.include_router(telemetry.router)
    app.include_router(gates.router)
    app.include_router(copilot.router)
    return app


app = create_app()
