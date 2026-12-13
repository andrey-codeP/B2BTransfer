from collections.abc import AsyncGenerator
from dataclasses import dataclass
from decimal import Decimal

import pytest
import pytest_asyncio
from fastapi import status
from httpx import ASGITransport, AsyncClient
from redis.asyncio import Redis
from sqlalchemy.ext.asyncio import AsyncEngine, async_sessionmaker, create_async_engine

from app.cache.redis_conn import get_redis
from app.database.dependencies.depends import get_session
from app.database.models.base import Base
from app.main import app
from app.repository.wallet import WalletRepository

DATABASE_URL = "postgresql+asyncpg://test:test@127.0.0.1:5433/test"


@pytest_asyncio.fixture(scope="session")
async def engine() -> AsyncGenerator[AsyncEngine, None]:
    """создает пул соединений к бд на протяжение всех тестов"""

    eng = create_async_engine(DATABASE_URL)
    try:
        yield eng
    finally:
        await eng.dispose()  # в конце на всякий удаляем сами соединения


@pytest_asyncio.fixture(scope="session", autouse=True)
async def setup_database(engine):
    """создает таблицы до тестов и удаляет после, при этом
    autouse гарантируется что фикстура начнет выполняться до первого теста"""

    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)  # создаем
    try:
        yield
    finally:
        async with engine.begin() as conn:
            await conn.run_sync(
                Base.metadata.drop_all
            )  # удаляем, при этом даже если произошли исключения


@pytest_asyncio.fixture
async def session_factory(engine, setup_database):
    """создаем фабрику от engine на каждый тест"""

    factory = async_sessionmaker(engine, expire_on_commit=False)
    yield factory
    async with engine.begin() as conn:
        for table in reversed(Base.metadata.sorted_tables):
            await conn.execute(table.delete())


@dataclass
class RegisteredUser:
    """модель юзера для тестов"""

    id: int
    headers: dict


@pytest_asyncio.fixture
async def registered_user(test_client, user_model) -> RegisteredUser:
    """фабрика, которая регистрирует и логинит пользователя, отдает аксес токен с айди"""

    reg = await test_client.post("/auth/registry", json=user_model)
    assert reg.status_code == status.HTTP_201_CREATED
    user_id = reg.json()["id"]

    login = await test_client.post(
        "/auth/login",
        data={"username": user_model["username"], "password": user_model["password"]},
    )
    assert login.status_code == status.HTTP_200_OK
    token = login.json()["access_token"]

    return RegisteredUser(
        id=user_id,
        headers={"Authorization": f"Bearer {token}"},
    )


@dataclass
class TransferActors:
    """модель для отправителя и получателя"""

    sender_id: int
    sender_headers: dict
    recipient_id: int
    recipient_headers: dict


@pytest_asyncio.fixture
async def funded_transfer_actors(
    test_client: AsyncClient, registered_user: RegisteredUser, session_factory
):
    """
    создаёт отправителя с балансом 100 и получателя с балансом 10
    """
    # создаем владельцев и их кошельки
    recipient_data = {
        "username": "recipient_user",
        "password": "password123",
    }  # данные получателя

    reg = await test_client.post("/auth/registry", json=recipient_data)
    assert reg.status_code == status.HTTP_201_CREATED

    recipient_id = reg.json()["id"]

    login = await test_client.post(
        "/auth/login",
        data={
            "username": recipient_data["username"],
            "password": recipient_data["password"],
        },
    )
    recipient_token = login.json()["access_token"]
    recipient_headers = {
        "Authorization": f"Bearer {recipient_token}",
    }
    await test_client.post(
        "/wallet/", headers=recipient_headers
    )  # создает кошелек получателю
    await test_client.post(
        "/wallet/", headers=registered_user.headers
    )  # создает кошелек отправителю

    # начисляем балансы через репозиторий
    async with session_factory() as session:
        repo = WalletRepository(session)

        # отправителю — 100
        sender_wallet = await repo.get_wallet_by_user_id(registered_user.id)
        sender_wallet.balance = Decimal("100.00")

        # получателю — 10
        recipient_wallet = await repo.get_wallet_by_user_id(recipient_id)
        recipient_wallet.balance = Decimal("10.00")

        await session.commit()

    return TransferActors(
        sender_id=registered_user.id,
        sender_headers=registered_user.headers,
        recipient_id=recipient_id,
        recipient_headers=recipient_headers,
    )


@pytest_asyncio.fixture
async def test_redis():
    """фикстура для тестового redis"""
    redis_client = Redis.from_url("redis://localhost:6380", decode_responses=True)
    await redis_client.flushdb()
    try:
        yield redis_client
    finally:
        await redis_client.flushdb()
        await redis_client.aclose()


@pytest_asyncio.fixture
async def test_client(session_factory, test_redis):
    async def override_get_session():
        # я знаю что такой подход при большой параллельности приведет
        # к переполнению пула соединений, но паралелизма у меня будет не много
        # каждая сессия выдается на каждый запрос
        async with session_factory() as s:
            yield s

    async def override_get_redis():
        yield test_redis

    app.dependency_overrides[get_session] = override_get_session
    app.dependency_overrides[get_redis] = override_get_redis

    try:
        async with AsyncClient(
            transport=ASGITransport(app=app), base_url="https://test"
        ) as client:
            yield client
    finally:
        app.dependency_overrides.pop(get_session, None)
        app.dependency_overrides.pop(get_redis, None)
        # можно было воспользоваться и clear, но я там пилил свои оверайды в тестах, перешел на pop
        # для точечного удаления, а теперь те оверайды заменил, но pop оставил


@pytest.fixture
def user_model() -> dict:
    return {"username": "олег228", "password": "228228228"}
