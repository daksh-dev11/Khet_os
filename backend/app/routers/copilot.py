from __future__ import annotations

import asyncio
import json
import logging

import httpx
from fastapi import APIRouter, Depends

from app.copilot.fallback import fallback_reply
from app.copilot.firewall import allowed_numbers, find_leaks
from app.copilot.llm import ask_llm
from app.copilot.summary import build_verified_summary
from app.deps import Ctx, get_ctx
from app.errors import KhetError
from app.models.copilot import CopilotAnswer, CopilotAsk

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/v1")


@router.post("/copilot/ask", response_model=CopilotAnswer)
async def ask(body: CopilotAsk, ctx: Ctx = Depends(get_ctx)) -> CopilotAnswer:
    session = await ctx.store.read_session(ctx.device_id, ctx.session_id)
    if session is None or (session.get("plan") or {}).get("status") not in (
        "compiled",
        "commissioned",
    ):
        raise KhetError(
            409,
            "COPILOT_NO_VERIFIED_SUMMARY",
            "Compile your plan first.",
            "पहले अपनी योजना तैयार करें।",
        )
    if not await ctx.store.copilot_hit(
        ctx.device_id, ctx.session_id, limit=10
    ):
        raise KhetError(
            429,
            "COPILOT_RATE_LIMITED",
            "10 questions per hour reached.",
            "प्रति घंटा 10 प्रश्न की सीमा पूरी हुई।",
            retryable=True,
        )

    summary = build_verified_summary(session, body.locale)
    summary_hash = summary["summary_hash"]

    def fallback(error: str) -> CopilotAnswer:
        return CopilotAnswer(
            answer=fallback_reply(summary, body.locale),
            source="fallback",
            error=error,
            summary_hash=summary_hash,
        )

    if not ctx.settings.llm_api_key:
        return fallback("COPILOT_OFFLINE_FAQ")

    summary_json = json.dumps(
        summary, ensure_ascii=False, separators=(",", ":")
    )
    try:
        reply = await ask_llm(
            ctx.settings.llm_base_url,
            ctx.settings.llm_api_key,
            ctx.settings.llm_model,
            summary_json,
            body.question,
            body.locale,
        )
    except Exception as exc:
        logger.exception("Co-Pilot provider request failed")
        error = (
            "COPILOT_TIMEOUT"
            if isinstance(exc, (httpx.HTTPError, asyncio.TimeoutError))
            else "COPILOT_NUMERIC_LEAK_BLOCKED"
        )
        return fallback(error)

    if find_leaks(reply, allowed_numbers(summary)):
        return fallback("COPILOT_NUMERIC_LEAK_BLOCKED")
    return CopilotAnswer(
        answer=reply,
        source="llm",
        error=None,
        summary_hash=summary_hash,
    )
