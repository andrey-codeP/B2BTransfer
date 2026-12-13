from decimal import Decimal

from app.database.models import TransferTable
from app.database.uow import UnitOfWork
from app.exceptions.transfer_exception import InsufficientFundsError, SelfTransferError
from app.exceptions.wallet_exception import WalletNotFoundError


class TransferService:
    """сервис для управления переводов между пользователей"""

    def __init__(self, uow: UnitOfWork) -> None:
        self.uow = uow

    async def create_transfer(
        self, sender_user_id: int, recipient_user_id: int, amount: Decimal
    ) -> TransferTable:
        """отвечает за безопасные переводы между пользователями"""
        if sender_user_id == recipient_user_id:
            raise SelfTransferError()

        async with self.uow as uow:
            wallets = await uow.wallet_rep.get_wallets_by_user_ids_for_update(
                [sender_user_id, recipient_user_id]
            )
            if len(wallets) != 2:
                raise WalletNotFoundError()

            by_user = {w.user_id: w for w in wallets}
            sender, recipient = by_user[sender_user_id], by_user[recipient_user_id]

            if sender.balance < amount:
                raise InsufficientFundsError()

            sender.balance -= amount
            recipient.balance += amount

            transfer = await uow.transfer_rep.create_transfer(
                amount, sender.id, recipient.id
            )
            await uow.history_rep.create_transfer_for_history(
                transfer_id=transfer.id, wallet_id=sender.id, amount_change=-amount
            )
            await uow.history_rep.create_transfer_for_history(
                transfer_id=transfer.id, wallet_id=recipient.id, amount_change=amount
            )

            return transfer
