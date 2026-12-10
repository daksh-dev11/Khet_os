from __future__ import annotations

import asyncio
import copy
import time
from contextlib import asynccontextmanager
from typing import AsyncIterator

from app.errors import KhetError
from app.models.session import SessionTx, new_session


class MemoryStore:
    def __init__(self) -> None:
        self._rows: dict[str, dict] = {}
        self._stage_updated: dict[str, dict[str, str]] = {}
        self._lock = asyncio.Lock()
        self._copilot_calls: dict[tuple[str, str], list[float]] = {}

    async def read_gate_statuses(self, device_id: str, session_id: str) -> dict[str, str] | None:
        async with self._lock:
            row = self._rows.get(session_id)
            if row is None:
                return None
            if row["device_id"] != device_id:
                raise KhetError(403, "SESSION_FORBIDDEN", "This session belongs to another device.", "यह सत्र किसी अन्य डिवाइस का है।")
            return {k: v["status"] for k, v in row["gates"].items()}

    async def read_session(self, device_id: str, session_id: str) -> dict | None:
        async with self._lock:
            row = self._rows.get(session_id)
            if row is None:
                return None
            if row["device_id"] != device_id:
                raise KhetError(403, "SESSION_FORBIDDEN", "This session belongs to another device.", "यह सत्र किसी अन्य डिवाइस का है।")
            return copy.deepcopy(row)

    @asynccontextmanager
    async def locked(
        self,
        device_id: str,
        session_id: str,
        *,
        create: bool,
        reset: bool = False,
        locale: str = "en",
        preset_id: str | None = None,
    ) -> AsyncIterator[SessionTx]:
        async with self._lock:
            existing = self._rows.get(session_id)
            if existing is not None and existing["device_id"] != device_id:
                raise KhetError(403, "SESSION_FORBIDDEN", "This session belongs to another device.", "यह सत्र किसी अन्य डिवाइस का है।")
            if existing is None and not create:
                raise KhetError(409, "GATE_UPSTREAM_LOCKED", "Start with Stage 1.", "पहले चरण 1 से शुरू करें।", field="gates.G1")

            if reset or existing is None:
                tx = SessionTx(new_session(device_id, session_id, locale, preset_id), {})
            else:
                tx = SessionTx(copy.deepcopy(existing), copy.deepcopy(self._stage_updated.get(session_id, {})))

            try:
                yield tx
            except BaseException:
                raise
            else:
                self._rows[session_id] = copy.deepcopy(tx.session)
                self._stage_updated[session_id] = copy.deepcopy(tx.stage_updated_at)

    async def copilot_hit(self, device_id: str, session_id: str, limit: int = 10) -> bool:
        async with self._lock:
            key = (device_id, session_id)
            now = time.time()
            calls = [called_at for called_at in self._copilot_calls.get(key, []) if now - called_at < 3600]
            if len(calls) >= limit:
                self._copilot_calls[key] = calls
                return False
            calls.append(now)
            self._copilot_calls[key] = calls
            return True
