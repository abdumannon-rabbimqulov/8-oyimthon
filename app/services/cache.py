"""Redis cache — mavjud bo'lmasa ilova cache'siz ishlashda davom etadi."""

import json
import logging
from typing import Any

from redis.asyncio import Redis

from app.core.config import settings

logger = logging.getLogger(__name__)

_client: Redis | None = None
_available = True


def get_client() -> Redis | None:
    global _client
    if not _available:
        return None
    if _client is None:
        _client = Redis.from_url(settings.REDIS_URL, decode_responses=True)
    return _client


async def get_json(key: str) -> Any | None:
    client = get_client()
    if client is None:
        return None
    try:
        raw = await client.get(key)
    except Exception as exc:
        _disable(exc)
        return None
    return json.loads(raw) if raw else None


async def set_json(key: str, value: Any, ttl: int | None = None) -> None:
    client = get_client()
    if client is None:
        return
    try:
        await client.set(key, json.dumps(value, default=str), ex=ttl or settings.CACHE_TTL)
    except Exception as exc:
        _disable(exc)


async def invalidate(prefix: str) -> None:
    """Berilgan prefiksdagi barcha kalitlarni o'chiradi."""
    client = get_client()
    if client is None:
        return
    try:
        async for key in client.scan_iter(match=f"{prefix}*", count=200):
            await client.delete(key)
    except Exception as exc:
        _disable(exc)


async def close() -> None:
    global _client
    if _client is not None:
        await _client.aclose()
        _client = None


def _disable(exc: Exception) -> None:
    """Redis ishlamasa — bir marta ogohlantirib, cache'ni butunlay o'chiramiz."""
    global _available
    if _available:
        logger.warning("Redis mavjud emas, cache o'chirildi: %s", exc)
    _available = False
