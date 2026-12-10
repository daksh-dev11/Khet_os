from __future__ import annotations

import re
from typing import Any

from fastapi import Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

_CODE_IN_MSG = re.compile(r"\b((?:PLOT|CROP|SOIL|AUDIT|HYD|SUB|GATE|PLAN|COPILOT|REQUEST|KVK)_[A-Z0-9]+(?:_[A-Z0-9]+)*)\b")

FIELD_CODES: dict[str, str] = {
    "n_kg_ha": "SOIL_VALUE_OUT_OF_RANGE",
    "p_kg_ha": "SOIL_VALUE_OUT_OF_RANGE",
    "k_kg_ha": "SOIL_VALUE_OUT_OF_RANGE",
    "ph": "SOIL_VALUE_OUT_OF_RANGE",
    "ec_ds_m": "SOIL_VALUE_OUT_OF_RANGE",
    "oc_pct": "SOIL_VALUE_OUT_OF_RANGE",
    "budget_inr": "AUDIT_BUDGET_ZERO",
    "diameter_mm": "AUDIT_PIPE_DIAMETER_NONSTANDARD",
    "pipe_diameter_mm": "AUDIT_PIPE_DIAMETER_NONSTANDARD",
    "power_hours_per_day": "HYD_POWER_HOURS_INVALID",
    "coordinates": "PLOT_POLYGON_TOO_FEW_POINTS",
    "power_start_local": "REQUEST_VALIDATION_FAILED",
}


class KhetError(Exception):
    def __init__(
        self,
        status: int,
        code: str,
        message_en: str,
        message_hi: str,
        field: str | None = None,
        retryable: bool = False,
        details: dict[str, Any] | None = None,
    ) -> None:
        super().__init__(code)
        self.status = status
        self.code = code
        self.message_en = message_en
        self.message_hi = message_hi
        self.field = field
        self.retryable = retryable
        self.details = details

    def body(self) -> dict[str, Any]:
        err: dict[str, Any] = {
            "code": self.code,
            "message_en": self.message_en,
            "message_hi": self.message_hi,
            "field": self.field,
            "retryable": self.retryable,
        }
        if self.details is not None:
            err["details"] = self.details
        return {"error": err}


def error_response(
    status: int,
    code: str,
    message_en: str,
    message_hi: str,
    field: str | None = None,
    retryable: bool = False,
    details: dict[str, Any] | None = None,
) -> JSONResponse:
    return JSONResponse(
        status_code=status,
        content=KhetError(status, code, message_en, message_hi, field, retryable, details).body(),
    )


async def khet_error_handler(_: Request, exc: KhetError) -> JSONResponse:
    return JSONResponse(status_code=exc.status, content=exc.body())


async def validation_error_handler(_: Request, exc: RequestValidationError) -> JSONResponse:
    errs = exc.errors()
    first = errs[0] if errs else {"loc": (), "msg": ""}
    loc = [str(p) for p in first["loc"] if p not in ("body", "query", "path", "header")]
    field = ".".join(loc) or None
    match = _CODE_IN_MSG.search(str(first.get("msg", "")))
    code = match.group(1) if match else FIELD_CODES.get(loc[-1] if loc else "", "REQUEST_VALIDATION_FAILED")
    return error_response(
        422,
        code,
        "One or more fields are invalid. Check the highlighted value.",
        "एक या अधिक जानकारी गलत है। चिह्नित मान जाँचें।",
        field=field,
        retryable=False,
        details={"error_count": len(errs)},
    )
