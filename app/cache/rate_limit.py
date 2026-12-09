import time
import uuid

from fastapi import HTTPException, Request, status

from app.cache.redis_conn import GetRedisDep


async def rate_limit_login(
    request: Request,
    redis_client: GetRedisDep,
) -> None:
    ip = request.client.host
    time_now = time.perf_counter()
    window = 60
    limit = 5
    key = f"rate_limit:login{ip}"

    member = f"time_now:{uuid.uuid4()}"

    async with redis_client.pipeline() as pipe:
        pipe.zadd(key, {member: time_now})
        pipe.zremrangebyscore(key, 0, time_now - window)
        pipe.zcard(key)
        pipe.expire(key, window)
        result = await pipe.execute()
        count = result[2]

    if count > limit:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="too many attemps"
        )