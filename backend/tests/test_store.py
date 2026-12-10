import asyncio
import pytest

from app.db import MemoryStore
from app.errors import KhetError


def test_store_rolls_back_and_reset():
    async def run():
        store = MemoryStore()
        async with store.locked("d1", "s1", create=True) as tx:
            tx.session["plot"] = {"a": 1}
        async with store.locked("d1", "s1", create=False) as tx:
            tx.session["plot"] = {"a": 2}
        try:
            async with store.locked("d1", "s1", create=False) as tx:
                tx.session["plot"] = {"a": 2}
                raise RuntimeError("boom")
        except RuntimeError:
            pass
        row = await store.read_session("d1", "s1")
        assert row["plot"] == {"a": 2}
        async with store.locked("d1", "s1", create=True, reset=True) as tx:
            assert tx.session["plot"] == {}
    asyncio.run(run())


def test_foreign_device():
    async def run():
        store = MemoryStore()
        async with store.locked("d1", "s1", create=True):
            pass
        with pytest.raises(KhetError) as exc:
            async with store.locked("d2", "s1", create=False):
                pass
        assert exc.value.code == "SESSION_FORBIDDEN"
    asyncio.run(run())
