import hashlib
import json
from typing import Any, Callable

import redis.asyncio as redis

from app.config import settings

CACHE_TTLS = {
    "zones:ser": 3600,
    "zones:free": 3600,
    "zones:zbedep": 86400,
    "streets:search": 300,
    "route:car": 180,
    "route:transit": 120,
    "route:mixed": 120,
}


def _make_key(category: str, params: dict[str, Any]) -> str:
    param_str = json.dumps(params, sort_keys=True, default=str)
    param_hash = hashlib.md5(param_str.encode()).hexdigest()[:12]
    return f"muxed:{category}:{param_hash}"


class CacheService:
    def __init__(self):
        self._redis: redis.Redis | None = None

    async def _get_redis(self) -> redis.Redis:
        if self._redis is None:
            self._redis = redis.from_url(settings.redis_url, decode_responses=True)
        return self._redis

    async def get_or_set(
        self, category: str, params: dict[str, Any], factory: Callable
    ) -> Any:
        r = await self._get_redis()
        key = _make_key(category, params)

        cached = await r.get(key)
        if cached:
            return json.loads(cached)

        result = await factory()
        ttl = CACHE_TTLS.get(category, 300)
        await r.setex(key, ttl, json.dumps(result, default=str))
        return result

    async def invalidate(self, category: str, params: dict[str, Any]) -> None:
        r = await self._get_redis()
        key = _make_key(category, params)
        await r.delete(key)


cache_service = CacheService()
