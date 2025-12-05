from __future__ import annotations

import json
from typing import Any, Iterable, List, Optional


class D1DB:
    """
    Minimal adapter for Cloudflare D1 (Python Workers) matching the subset used by Repo.
    Expects `d1` to expose `prepare(sql)` -> stmt; `stmt.bind(*params)` -> stmt; `stmt.all()` -> { 'results': [dict], 'meta': {...} }.
    """

    def __init__(self, d1):
        self.d1 = d1

    def _run(self, sql: str, params: Iterable[Any] | None = None):
        stmt = self.d1.prepare(sql)
        if params:
            stmt = stmt.bind(*tuple(params))
        return stmt.all()

    def all(self, sql: str, params: Iterable[Any] | None = None) -> List[dict]:
        res = self._run(sql, params)
        results = res.get("results") or res.get("rows") or []
        return results

    def one(self, sql: str, params: Iterable[Any] | None = None) -> Optional[dict]:
        rows = self.all(sql, params)
        return rows[0] if rows else None

    def execute(self, sql: str, params: Iterable[Any] | None = None):
        return self._run(sql, params)

    def insert(self, sql: str, params: Iterable[Any] | None = None) -> int:
        res = self._run(sql, params)
        meta = res.get("meta") or {}
        last_row_id = meta.get("last_row_id") or meta.get("lastRowId") or 0
        try:
            return int(last_row_id)
        except Exception:
            return 0

    def commit(self):
        # D1 auto-commits per statement
        return None


class KVStore:
    """
    Adapter for Cloudflare KV namespace. Expects async methods get/put/delete.
    """

    def __init__(self, kv):
        self.kv = kv

    async def get(self, key: str) -> Optional[str]:
        val = await self.kv.get(key)
        return val

    async def put(self, key: str, value: str, expiration_ttl: Optional[int] = None):
        if expiration_ttl is not None:
            await self.kv.put(key, value, {"expirationTtl": expiration_ttl})
        else:
            await self.kv.put(key, value)

    async def delete(self, key: str):
        await self.kv.delete(key)
