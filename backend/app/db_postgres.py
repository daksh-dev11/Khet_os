from __future__ import annotations

from contextlib import asynccontextmanager
from typing import AsyncIterator
from uuid import UUID

import psycopg
from psycopg.rows import dict_row
from psycopg.types.json import Jsonb

from app.errors import KhetError
from app.models.session import SessionTx, new_session


class PostgresStore:
    def __init__(self, database_url: str) -> None:
        self.database_url = database_url

    @asynccontextmanager
    async def _connection(self) -> AsyncIterator[psycopg.AsyncConnection]:
        async with await psycopg.AsyncConnection.connect(
            self.database_url,
            prepare_threshold=None,
            row_factory=dict_row,
        ) as connection:
            yield connection

    @staticmethod
    def _forbidden() -> KhetError:
        return KhetError(
            403,
            "SESSION_FORBIDDEN",
            "This session belongs to another device.",
            "यह सत्र किसी अन्य डिवाइस का है।",
        )

    async def read_gate_statuses(
        self, device_id: str, session_id: str
    ) -> dict[str, str] | None:
        async with self._connection() as connection:
            row = await (
                await connection.execute(
                    """
                    SELECT device_id, payload -> 'gates' AS gates
                    FROM khet_sessions
                    WHERE session_id = %s
                    """,
                    (UUID(session_id),),
                )
            ).fetchone()
        if row is None:
            return None
        if row["device_id"] != UUID(device_id):
            raise self._forbidden()
        return {key: value["status"] for key, value in row["gates"].items()}

    async def read_session(self, device_id: str, session_id: str) -> dict | None:
        async with self._connection() as connection:
            row = await (
                await connection.execute(
                    """
                    SELECT device_id, payload
                    FROM khet_sessions
                    WHERE session_id = %s
                    """,
                    (UUID(session_id),),
                )
            ).fetchone()
        if row is None:
            return None
        if row["device_id"] != UUID(device_id):
            raise self._forbidden()
        return row["payload"]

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
        device_uuid = UUID(device_id)
        session_uuid = UUID(session_id)
        async with self._connection() as connection:
            async with connection.transaction():
                await connection.execute(
                    "SELECT pg_advisory_xact_lock(hashtext(%s))",
                    (str(session_uuid),),
                )
                row = await (
                    await connection.execute(
                        """
                        SELECT device_id, payload, stage_updated_at
                        FROM khet_sessions
                        WHERE session_id = %s
                        FOR UPDATE
                        """,
                        (session_uuid,),
                    )
                ).fetchone()

                if row is None and not create:
                    raise KhetError(
                        409,
                        "GATE_UPSTREAM_LOCKED",
                        "Start with Stage 1.",
                        "पहले चरण 1 से शुरू करें।",
                        field="gates.G1",
                    )

                if row is None:
                    initial = new_session(device_id, session_id, locale, preset_id)
                    await connection.execute(
                        """
                        INSERT INTO khet_sessions (session_id, device_id, payload)
                        VALUES (%s, %s, %s)
                        ON CONFLICT (session_id) DO NOTHING
                        """,
                        (session_uuid, device_uuid, Jsonb(initial)),
                    )
                    row = await (
                        await connection.execute(
                            """
                            SELECT device_id, payload, stage_updated_at
                            FROM khet_sessions
                            WHERE session_id = %s
                            FOR UPDATE
                            """,
                            (session_uuid,),
                        )
                    ).fetchone()
                    if row is None:
                        raise RuntimeError("Session row disappeared during creation.")

                if row["device_id"] != device_uuid:
                    raise self._forbidden()

                if reset:
                    tx = SessionTx(
                        new_session(device_id, session_id, locale, preset_id),
                        {},
                    )
                else:
                    tx = SessionTx(row["payload"], row["stage_updated_at"])

                yield tx

                await connection.execute(
                    """
                    UPDATE khet_sessions
                    SET payload = %s, stage_updated_at = %s, updated_at = NOW()
                    WHERE session_id = %s AND device_id = %s
                    """,
                    (
                        Jsonb(tx.session),
                        Jsonb(tx.stage_updated_at),
                        session_uuid,
                        device_uuid,
                    ),
                )

    async def copilot_hit(
        self, device_id: str, session_id: str, limit: int = 10
    ) -> bool:
        device_uuid = UUID(device_id)
        session_uuid = UUID(session_id)
        async with self._connection() as connection:
            async with connection.transaction():
                await connection.execute(
                    """
                    SELECT pg_advisory_xact_lock(hashtext(%s), hashtext(%s))
                    """,
                    (str(device_uuid), str(session_uuid)),
                )
                row = await (
                    await connection.execute(
                        """
                        SELECT COUNT(*) AS hits
                        FROM copilot_hits
                        WHERE device_id = %s
                          AND session_id = %s
                          AND called_at > NOW() - INTERVAL '1 hour'
                        """,
                        (device_uuid, session_uuid),
                    )
                ).fetchone()
                if row["hits"] >= limit:
                    return False
                await connection.execute(
                    """
                    INSERT INTO copilot_hits (device_id, session_id)
                    VALUES (%s, %s)
                    """,
                    (device_uuid, session_uuid),
                )
                return True
