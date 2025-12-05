from __future__ import annotations

import json
from typing import Dict, List, Optional


class InMemoryKV:
    def __init__(self):
        self._store: Dict[str, str] = {}

    async def get(self, key: str) -> Optional[str]:
        return self._store.get(key)

    async def put(self, key: str, value: str, expiration_ttl: Optional[int] = None):
        self._store[key] = value

    async def delete(self, key: str):
        self._store.pop(key, None)


class UserPermsCache:
    def __init__(self, kv):
        self.kv = kv

    def key(self, user_id: int) -> str:
        return f"user_perms:{user_id}"

    async def get_permissions(self, user_id: int) -> Optional[List[str]]:
        raw = await self.kv.get(self.key(user_id))
        if not raw:
            return None
        try:
            data = json.loads(raw)
            if isinstance(data, list):
                return [str(x) for x in data]
        except Exception:
            return None
        return None

    async def set_permissions(self, user_id: int, permissions: List[str], ttl: int = 300):
        await self.kv.put(self.key(user_id), json.dumps(permissions), expiration_ttl=ttl)

    async def invalidate(self, user_id: int):
        await self.kv.delete(self.key(user_id))
