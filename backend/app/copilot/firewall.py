"""The firewall bounds the set of numbers in a reply, not their meaning."""

from __future__ import annotations

import hashlib
import json
import re
import unicodedata
from decimal import Decimal, InvalidOperation
from typing import Any

_NUMBER = re.compile(r"\d+(?:,\d{2,3})*(?:\.\d+)?")


def canonical(summary: dict[str, Any]) -> str:
    body = {key: value for key, value in summary.items() if key != "summary_hash"}
    encoded = json.dumps(
        body, sort_keys=True, separators=(",", ":"), ensure_ascii=False
    ).encode("utf-8")
    return hashlib.sha256(encoded).hexdigest()


def _normalise(token: str) -> Decimal:
    return Decimal(token.replace(",", "")).normalize()


def _numbers(text: str) -> set[Decimal]:
    result: set[Decimal] = set()
    for token in _NUMBER.findall(text):
        try:
            result.add(_normalise(token))
        except InvalidOperation:
            continue
    return result


def allowed_numbers(summary: dict[str, Any]) -> set[Decimal]:
    allowed: set[Decimal] = set()

    def visit(value: Any) -> None:
        if value is None or isinstance(value, bool):
            return
        if isinstance(value, (int, float, Decimal)):
            allowed.update(_numbers(str(value)))
        elif isinstance(value, str):
            allowed.update(_numbers(value))
        elif isinstance(value, dict):
            for key, child in value.items():
                allowed.update(_numbers(str(key)))
                if key not in ("summary_hash", "schedule_days"):
                    visit(child)
        elif isinstance(value, (list, tuple)):
            for child in value:
                visit(child)

    visit(summary)
    return allowed


def find_leaks(reply: str, allowed: set[Decimal]) -> list[str]:
    if any(
        unicodedata.category(character) == "Nd" and not character.isascii()
        for character in reply
    ):
        return ["non_latin_digit"]

    leaks = []
    for token in _NUMBER.findall(reply):
        try:
            if _normalise(token) not in allowed:
                leaks.append(token)
        except InvalidOperation:
            leaks.append(token)
    return leaks
