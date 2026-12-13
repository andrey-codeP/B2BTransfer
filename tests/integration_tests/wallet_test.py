import asyncio

import pytest
import pytest_asyncio
from fastapi import status
from httpx import AsyncClient

from tests.conftest import RegisteredUser


@pytest_asyncio.fixture
async def created_wallet(test_client: AsyncClient, registered_user: RegisteredUser):
    """создаёт фикстуру, которая создает кошелёк"""

    response = await test_client.post("/wallet/", headers=registered_user.headers)
    assert response.status_code == status.HTTP_201_CREATED
    return response.json()


@pytest.mark.asyncio
async def test_create_wallet(test_client: AsyncClient, registered_user: RegisteredUser):
    """тестируем создание кошелька"""

    response = await test_client.post("/wallet/", headers=registered_user.headers)
    assert response.status_code == status.HTTP_201_CREATED
    assert response.json()["balance"] == "0.00"


@pytest.mark.asyncio
async def test_create_wallet_duplicate(
    test_client: AsyncClient, registered_user: RegisteredUser, created_wallet
):
    """тестируем создание кошелька если уже есть"""

    response = await test_client.post("/wallet/", headers=registered_user.headers)
    assert response.status_code == status.HTTP_409_CONFLICT
    assert response.json()["error_code"] == "wallet_already_exists"


@pytest.mark.asyncio
async def test_check_balance(
    test_client: AsyncClient, registered_user: RegisteredUser, created_wallet
):
    """тестируем проверку баланса"""

    response = await test_client.get("/wallet/", headers=registered_user.headers)
    assert response.status_code == status.HTTP_200_OK
    assert response.json() == "0.00"


@pytest.mark.asyncio
async def test_check_balance_if_not_found(
    test_client: AsyncClient, registered_user: RegisteredUser
):
    """тестируем проверку баланса кошелька если кошелек не найден"""

    response = await test_client.get("/wallet/", headers=registered_user.headers)
    assert response.status_code == status.HTTP_404_NOT_FOUND
    assert response.json()["error_code"] == "wallet_not_found"


@pytest.mark.asyncio
async def test_delete_wallet(
    test_client: AsyncClient, registered_user: RegisteredUser, created_wallet
):
    """тестируем удаление кошелька, и убеждаемся то что API его не видит"""

    response = await test_client.delete("/wallet/", headers=registered_user.headers)
    assert response.status_code == status.HTTP_204_NO_CONTENT

    get = await test_client.get("/wallet/", headers=registered_user.headers)

    assert get.status_code == status.HTTP_404_NOT_FOUND
    assert get.json()["error_code"] == "wallet_not_found"


@pytest.mark.asyncio
async def test_delete_wallet_if_not_found(
    test_client: AsyncClient, registered_user: RegisteredUser
):
    """тестируем удаление кошелька если его нет"""

    response = await test_client.delete("/wallet/", headers=registered_user.headers)
    assert response.status_code == status.HTTP_404_NOT_FOUND
    assert response.json()["error_code"] == "wallet_not_found"


@pytest.mark.asyncio
async def test_delete_wallet_with_balance(test_client, funded_transfer_actors):
    a = funded_transfer_actors
    res = await test_client.delete("/wallet/", headers=a.sender_headers)
    assert res.status_code == 409
    assert res.json()["error_code"] == "wallet_not_empty"


@pytest.mark.asyncio
async def test_create_wallet_race_condition(
    test_client: AsyncClient, registered_user: RegisteredUser, session_factory
):
    """два параллельных POST /wallet/ → один 201, один 409 (не 500)"""
    # Удаляем кошелёк, если уже создан фикстурой
    # (registered_user не создаёт кошелёк, но на всякий)

    responses = await asyncio.gather(
        test_client.post("/wallet/", headers=registered_user.headers),
        test_client.post("/wallet/", headers=registered_user.headers),
    )

    statuses = [r.status_code for r in responses]
    assert statuses.count(201) == 1, f"expected one 201, got {statuses}"
    assert statuses.count(409) == 1, f"expected one 409, got {statuses}"

    # Убеждаемся, что кошелёк ровно один
    from sqlalchemy import func, select

    from app.database.models import WalletTable

    async with session_factory() as s:
        count = await s.scalar(
            select(func.count())
            .select_from(WalletTable)
            .where(WalletTable.user_id == registered_user.id)
        )
        assert count == 1, f"expected 1 wallet, got {count}"
