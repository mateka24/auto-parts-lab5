import json
import logging
from typing import Any, Optional

from redis.asyncio import Redis
from redis.exceptions import RedisError

from app.config import settings

logger = logging.getLogger(__name__)


class CacheService:
    def __init__(self) -> None:
        self._client: Optional[Redis] = None
        self._disabled = False

    async def _get_client(self) -> Optional[Redis]:
        if self._disabled:
            return None

        if self._client is None:
            try:
                self._client = Redis(
                    host=settings.REDIS_HOST,
                    port=settings.REDIS_PORT,
                    password=settings.REDIS_PASSWORD or None,
                    db=settings.REDIS_DB,
                    decode_responses=True,
                    socket_connect_timeout=1,
                    socket_timeout=1,
                )
                await self._client.ping()
            except RedisError as exc:
                logger.warning("Redis is unavailable, cache disabled: %s", exc)
                self._disabled = True
                self._client = None
                return None

        return self._client

    async def get(self, key: str) -> Any:
        client = await self._get_client()
        if not client:
            return None

        try:
            raw = await client.get(key)
            if raw is None:
                return None
            return json.loads(raw)
        except (RedisError, json.JSONDecodeError):
            return None

    async def set(self, key: str, value: Any, ttl: Optional[int] = None) -> bool:
        client = await self._get_client()
        if not client:
            return False

        try:
            effective_ttl = ttl if ttl is not None else settings.CACHE_TTL_DEFAULT
            await client.set(key, json.dumps(value, default=str), ex=effective_ttl)
            return True
        except (RedisError, TypeError, ValueError):
            return False

    async def delete(self, key: str) -> int:
        client = await self._get_client()
        if not client:
            return 0
        try:
            return await client.delete(key)
        except RedisError:
            return 0

    async def del_by_pattern(self, pattern: str) -> int:
        client = await self._get_client()
        if not client:
            return 0

        total = 0
        try:
            async for key in client.scan_iter(match=pattern, count=200):
                total += await client.delete(key)
            return total
        except RedisError:
            return total

    async def exists(self, key: str) -> bool:
        client = await self._get_client()
        if not client:
            return False
        try:
            return (await client.exists(key)) == 1
        except RedisError:
            return False

    async def is_available(self) -> bool:
        client = await self._get_client()
        return client is not None

    async def close(self) -> None:
        if self._client:
            await self._client.aclose()
            self._client = None


cache_service = CacheService()
