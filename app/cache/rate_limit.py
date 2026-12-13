import time
import uuid

from fastapi import Depends, HTTPException, Request, status

from app.cache.redis_conn import GetRedisDep


async def rate_limit_login(
    request: Request,
    redis_client: GetRedisDep,
) -> None:
    """реализация рейт лимита через редис"""
    ip = request.client.host
    time_now = time.time()
    window = 60
    limit = 5
    key = f"rate_limit:login:{ip}"

    member = (
        f"{time_now}:{uuid.uuid4()}"  # time_now нужен, что бы смотреть время по ключу
    )

    async with redis_client.pipeline(transaction=True) as pipe:
        pipe.zadd(key, {member: time_now})  # score будет по time_now
        pipe.zremrangebyscore(key, 0, time_now - window)  # 0 - от чего начинается рендж
        pipe.zcard(key)  # смотрим количество запросов
        pipe.expire(key, window)
        result = await pipe.execute()
        count = result[2]

    if count > limit:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS, detail="too many attempts"
        )


RateLimitDep = Depends(rate_limit_login)
