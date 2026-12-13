from collections.abc import Sequence

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database.models import WalletTable


class WalletRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def create_wallet(self, user_id: int) -> WalletTable:
        """создаем кошелек по модели SWalletCreate"""

        wallet = WalletTable(user_id=user_id)

        self.session.add(wallet)

        return wallet

    async def get_wallet_by_user_id(self, user_id: int) -> WalletTable | None:
        """получаем кошелек по айди юзера"""
        query = select(WalletTable).where(
            WalletTable.user_id == user_id,
            WalletTable.is_active == True,
        )
        result = await self.session.execute(query)
        wallet_model = result.scalar_one_or_none()

        if wallet_model is None:
            return None

        return wallet_model

    async def delete_wallet_by_id(self, wallet_id: int) -> bool:
        """мягко удаляем кошелек"""
        query = select(WalletTable).where(
            WalletTable.id == wallet_id, WalletTable.is_active == True
        )
        result = await self.session.execute(query)
        wallet_model = result.scalar_one_or_none()

        if wallet_model is None:
            return False

        wallet_model.is_active = False

        return True

    async def get_wallet_by_id_for_update(self, wallet_id: int) -> WalletTable | None:
        """надежно блокируем строку кошелька для проведения транзакции через айди кошелька"""
        query = (
            select(WalletTable)
            .where(WalletTable.id == wallet_id, WalletTable.is_active == True)
            .with_for_update()
        )
        result = await self.session.execute(query)
        return result.scalar_one_or_none()

    async def get_wallet_by_user_id_for_update(
        self, user_id: int
    ) -> WalletTable | None:
        """блокируем строку кошелька через юзер айди"""
        query = (
            select(WalletTable)
            .where(WalletTable.user_id == user_id, WalletTable.is_active == True)
            .with_for_update()
        )
        result = await self.session.execute(query)
        return result.scalar_one_or_none()

    async def get_wallets_by_user_ids_for_update(
        self, user_ids: list[int]
    ) -> Sequence[WalletTable]:
        """лочит кошельки двух юзеров в порядке id (защита от дедлока)"""
        query = (
            select(WalletTable)
            .where(WalletTable.user_id.in_(user_ids), WalletTable.is_active == True)
            .order_by(WalletTable.id)
            .with_for_update()
        )
        result = await self.session.execute(query)
        return result.scalars().all()
