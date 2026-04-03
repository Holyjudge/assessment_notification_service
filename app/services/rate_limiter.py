import redis.asyncio as aioredis
from app.config import settings
from app.utils.logger import get_logger

logger = get_logger(__name__)

redis_client = aioredis.from_url(settings.REDIS_URL, decode_responses=True)


async def is_rate_limited(user_id: str) -> bool:
    key = f"rate_limit:{user_id}"
    try:
        current = await redis_client.get(key)
        if current is None:
            await redis_client.setex(key, settings.RATE_LIMIT_WINDOW_SECONDS, 1)
            return False
        if int(current) >= settings.RATE_LIMIT_MAX:
            logger.warning("rate_limit_exceeded", user_id=user_id, count=current)
            return True
        await redis_client.incr(key)
        return False
    except Exception as e:
        logger.error("rate_limiter_error", error=str(e))
        return False