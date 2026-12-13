from collections.abc import AsyncGenerator
from typing import Annotated

from fastapi import Depends
from redis.asyncio import Redis, from_url

from app.config import settings

redis_client: Redis = from_url(settings.REDIS_URL, decode_responses=True)


async def get_redis() -> AsyncGenerator[Redis, None]:
    yield redis_client


GetRedisDep = Annotated[Redis, Depends(get_redis)]
