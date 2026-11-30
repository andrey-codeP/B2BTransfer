from types import TracebackType
from typing import Self

from sqlalchemy.ext.asyncio import AsyncSession

from app.repository.history import HistoryRepository
from app.repository.token import RefreshTokenRepository
from app.repository.transfers import TransferRepository
from app.repository.user import UserRepository
from app.repository.wallet import WalletRepository


class UnitOfWork:
    """manages a database transaction and provides repositories sharing one session"""

    def __init__(self, session: AsyncSession) -> None:
        self.session = session

        # знаю что при большой нагурзке будут проблемы с ними
        # решил бы через property
        self.user_rep = UserRepository(session)
        self.wallet_rep = WalletRepository(session)
        self.transfer_rep = TransferRepository(session)
        self.history_rep = HistoryRepository(session)
        self.token_rep = RefreshTokenRepository(session)

    async def __aenter__(self) -> Self:
        self._transaction = await self.session.begin()
        return self

    async def __aexit__(
        self,
        exc_type: type[BaseException] | None,
        exc_val: BaseException | None,
        exc_tb: TracebackType | None,
    ) -> None:
        if exc_type is None:
            await self._transaction.commit()
        else:
            await self._transaction.rollback()
