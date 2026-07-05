import json
from typing import Optional, Any, Callable
from functools import wraps
import redis.asyncio as aioredis
from app.core.config import settings

redis_client = aioredis.from_url(settings.REDIS_URL, decode_responses=True)


async def get_cache(key: str) -> Optional[str]:
    return await redis_client.get(key)


async def set_cache(key: str, value: str, expire: int = 300) -> None:
    await redis_client.set(key, value, ex=expire)


async def delete_cache(key: str) -> None:
    await redis_client.delete(key)


async def delete_cache_pattern(pattern: str) -> None:
    async for key in redis_client.scan_iter(match=pattern):
        await redis_client.delete(key)


def cached(prefix: str, expire: int = 300):
    def decorator(func: Callable):
        @wraps(func)
        async def wrapper(*args, **kwargs):
            cache_key = f"{prefix}:{hash(str(args) + str(sorted(kwargs.items())))}"
            cached_value = await get_cache(cache_key)
            if cached_value:
                return json.loads(cached_value)
            result = await func(*args, **kwargs)
            await set_cache(cache_key, json.dumps(result, default=str), expire)
            return result
        return wrapper
    return decorator


async def check_redis_health() -> bool:
    try:
        await redis_client.ping()
        return True
    except Exception:
        return False
