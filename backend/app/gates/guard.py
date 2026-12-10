from __future__ import annotations

import re
import uuid

from starlette.middleware.base import BaseHTTPMiddleware

from app.errors import error_response

PATH_STAGE = {
    "/v1/kvk/nearest": 2,
    "/v1/soil/classify": 2,
    "/v1/audit/retrofit": 3,
    "/v1/hydraulics/check": 4,
    "/v1/subsidy/match": 5,
    "/v1/plan/compile": 6,
    "/v1/simulator/profile": 6,
}
GATE_SUBMIT = re.compile(r"^/v1/gates/G([1-6])/submit$")


class GateLockMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request, call_next):
        if request.method != "POST":
            return await call_next(request)
        path = request.url.path
        stage = PATH_STAGE.get(path)
        if stage is None:
            match = GATE_SUBMIT.match(path)
            if match:
                stage = int(match.group(1))
        if stage is None:
            return await call_next(request)

        try:
            device_id = str(uuid.UUID(request.headers["x-device-id"]))
            session_id = str(uuid.UUID(request.headers["x-session-id"]))
        except (KeyError, TypeError, ValueError, AttributeError):
            return error_response(
                400,
                "SESSION_HEADERS_MISSING",
                "Valid X-Device-Id and X-Session-Id headers are required.",
                "वैध X-Device-Id और X-Session-Id हेडर ज़रूरी हैं।",
                field="headers",
            )
        gates = await request.app.state.store.read_gate_statuses(device_id, session_id) or {}
        for k in range(1, stage):
            if gates.get(f"G{k}", "locked") != "passed":
                code = "PLAN_UPSTREAM_INVALIDATED" if stage == 6 else "GATE_UPSTREAM_LOCKED"
                return error_response(
                    409,
                    code,
                    f"Gate G{k} must be passed before this step.",
                    f"इस चरण से पहले G{k} की पुष्टि ज़रूरी हैं।",
                    field=f"gates.G{k}",
                )
        return await call_next(request)
