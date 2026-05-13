"""Redis cache wrappers.

Used by the orchestrator to skip recomputation if the same business
was searched within the TTL window. 24h is the default; the methodology
page should disclose this.
"""

from __future__ import annotations

import redis.asyncio as redis_async

from app.config import get_settings

_client: redis_async.Redis | None = None


async def init_redis() -> None:
    global _client
    settings = get_settings()
    _client = redis_async.from_url(settings.redis_url, decode_responses=True)


async def close_redis() -> None:
    global _client
    if _client:
        await _client.close()
        _client = None


async def cache_get(key: str) -> str | None:
    if not _client:
        return None
    return await _client.get(key)


async def cache_set(key: str, value: str, ttl: int) -> None:
    if not _client:
        return
    await _client.set(key, value, ex=ttl)
