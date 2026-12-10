from __future__ import annotations

import uuid
from dataclasses import dataclass

from fastapi import Request

from app.clock import Clock
from app.data.loader import get_bundle
from app.errors import KhetError


@dataclass
class Ctx:
    device_id: str
    session_id: str
    store: object
    data: object
    clock: Clock
    settings: object


def get_ctx(request: Request) -> Ctx:
    try:
        device_id = str(uuid.UUID(request.headers["x-device-id"]))
        session_id = str(uuid.UUID(request.headers["x-session-id"]))
    except (KeyError, TypeError, ValueError, AttributeError):
        raise KhetError(
            400,
            "SESSION_HEADERS_MISSING",
            "Valid X-Device-Id and X-Session-Id headers are required.",
            "वैध X-Device-Id और X-Session-Id हेडर ज़रूरी हैं।",
            field="headers",
        )
    settings = request.app.state.settings
    return Ctx(
        device_id=device_id,
        session_id=session_id,
        store=request.app.state.store,
        data=get_bundle(),
        clock=Clock(settings.khet_today),
        settings=settings,
    )
