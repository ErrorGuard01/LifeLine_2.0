import logging
import json
import asyncio
from typing import Any, Optional, Dict

logger = logging.getLogger("lifeline.redis")

class InMemoryRedisFallback:
    """Thread-safe in-memory cache and queue fallback when Redis server is unreachable."""
    def __init__(self):
        self._store: Dict[str, Any] = {}
        self._queues: Dict[str, asyncio.Queue] = {}
        logger.info("Initialized InMemoryRedisFallback (Redis server optional)")

    async def get(self, key: str) -> Optional[str]:
        return self._store.get(key)

    async def set(self, key: str, value: Any, ex: Optional[int] = None) -> bool:
        self._store[key] = str(value)
        return True

    async def delete(self, key: str) -> bool:
        if key in self._store:
            del self._store[key]
            return True
        return False

    async def lpush(self, queue_name: str, item: str):
        if queue_name not in self._queues:
            self._queues[queue_name] = asyncio.Queue()
        await self._queues[queue_name].put(item)

    async def rpop(self, queue_name: str) -> Optional[str]:
        if queue_name not in self._queues or self._queues[queue_name].empty():
            return None
        return await self._queues[queue_name].get()

    async def ping(self) -> bool:
        return True

# Initialize client
redis_instance = None

async def get_redis_client():
    global redis_instance
    if redis_instance is not None:
        return redis_instance
    
    try:
        import redis.asyncio as aioredis
        client = aioredis.from_url("redis://localhost:6379/0", decode_responses=True)
        await asyncio.wait_for(client.ping(), timeout=1.0)
        logger.info("Connected to real Redis service at localhost:6379")
        redis_instance = client
        return redis_instance
    except Exception as e:
        logger.warning(f"Real Redis connection unavailable ({e}); using InMemoryRedisFallback")
        redis_instance = InMemoryRedisFallback()
        return redis_instance
