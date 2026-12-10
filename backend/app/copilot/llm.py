from __future__ import annotations

import re
from typing import Any

import httpx

SYSTEM_PROMPT = (
    "You are the Khet-OS Co-Pilot. You explain and translate a farmer's irrigation plan. "
    "Use ONLY the JSON supplied by the user message. Never calculate, estimate, round, convert or invent any number. "
    "If the answer is not in the JSON, reply exactly: \"I don't have that in your plan.\" "
    "(in Hindi when locale is hi). Use Latin digits only. Do not write numbers as words. "
    "Do not use numbered lists. Reply in the requested locale in at most 120 words. "
    "Do not give legal, financial or electrical-safety advice beyond the JSON."
)
_PHONE_LIKE = re.compile(r"(?:\d[\s.\-]?){9,}\d")


def scrub(question: str) -> str:
    return _PHONE_LIKE.sub("[removed]", question)[:400]


async def ask_llm(
    base_url: str,
    api_key: str,
    model: str,
    summary_json: str,
    question: str,
    locale: str,
) -> str:
    payload: dict[str, Any] = {
        "model": model,
        "temperature": 0.2,
        "max_tokens": 260,
        "messages": [
            {"role": "system", "content": SYSTEM_PROMPT},
            {
                "role": "user",
                "content": (
                    f"locale={locale}\nPLAN_JSON={summary_json}\n"
                    f"QUESTION={scrub(question)}"
                ),
            },
        ],
    }
    async with httpx.AsyncClient(timeout=8.0) as client:
        response = await client.post(
            f"{base_url.rstrip('/')}/chat/completions",
            json=payload,
            headers={"Authorization": f"Bearer {api_key}"},
        )
    response.raise_for_status()
    try:
        provider_payload = response.json()
        content = provider_payload["choices"][0]["message"]["content"]
    except (ValueError, KeyError, IndexError, TypeError) as exc:
        raise ValueError("bad provider payload") from exc
    if not isinstance(content, str):
        raise ValueError("bad provider payload")
    return content.strip()
