from sqlalchemy.exc import IntegrityError

from app.database.uow import UnitOfWork
from app.exceptions.wallet_exception import (
    WalletAlreadyExistsError,
    WalletNotEmptyError,
    WalletNotFoundError,
)
from app.schemas.wallet import SWalletResponse


class WalletService:
    """сервис для работы с кошельком"""

    def __init__(self, uow: UnitOfWork) -> None:
        self.uow = uow

    async def create_wallet_by_user_id(self, user_id: int) -> SWalletResponse:
        """создаёт кошелёк для пользователя"""
        try:
            async with self.uow as uow:
                existing = await uow.wallet_rep.get_wallet_by_user_id(user_id)
                if existing is not None:
                    raise WalletAlreadyExistsError()
                wallet_model = await uow.wallet_rep.create_wallet(user_id)
        except IntegrityError as e:
            if "wallets_user_id_key" in str(e.orig):
                raise WalletAlreadyExistsError() from e
            raise
        return SWalletResponse.model_validate(wallet_model)

    async def get_wallet_user_id(self, user_id: int) -> SWalletResponse:
        """получаем кошелек по айди его владельца"""
        async with self.uow as uow:
            wallet_model = await uow.wallet_rep.get_wallet_by_user_id(user_id)

            if wallet_model is None:
                raise WalletNotFoundError()

        return SWalletResponse.model_validate(wallet_model)

    async def delete_wallet(self, user_id: int) -> bool:
        """удаляет кошелек"""
        async with self.uow as uow:
            wallet = await uow.wallet_rep.get_wallet_by_user_id_for_update(user_id)
            if wallet is None:
                raise WalletNotFoundError()
            if wallet.balance > 0:
                raise WalletNotEmptyError()
            await uow.wallet_rep.delete_wallet_by_id(wallet.id)
        return True
