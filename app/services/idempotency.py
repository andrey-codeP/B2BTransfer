import json
from typing import Annotated

from fastapi import Depends
from redis.asyncio import Redis

from app.cache.redis_conn import GetRedisDep


class IdempotencyService:
    def __init__(self, redis_client: Redis) -> None:
        self.redis_client = redis_client

    async def save_result(self, key: str, result: dict) -> None:
        """создаем запись в редис по ключу"""
        redis_key = f"idempotency:{key}"
        await self.redis_client.set(
            redis_key, json.dumps(result, default=str), ex=86400
        )

    async def check_and_lock(self, key: str) -> bool:
        """блокируем строку в редисе: если есть ключ, то метод вернет None
        если нет то заблокирует поставив in_progress"""
        redis_key = f"idempotency:{key}"
        is_new = await self.redis_client.set(redis_key, "in_progress", nx=True, ex=60)
        return bool(is_new)

    async def get_result(self, key: str) -> dict | None:
        """получаем результат по ключу если строка не залочена и вообще есть"""
        redis_key = f"idempotency:{key}"
        result = await self.redis_client.get(redis_key)
        if result and result != "in_progress":
            return json.loads(result)
        return None

    async def delete(self, key: str) -> None:
        """удаляем по уже готовому ключу-шаблону что бы не возиться в ендпоинте с этим"""
        await self.redis_client.delete(f"idempotency:{key}")


async def get_idempotency_service(redis_client: GetRedisDep) -> IdempotencyService:
    return IdempotencyService(redis_client)


IdempotencyServiceDep = Annotated[IdempotencyService, Depends(get_idempotency_service)]
