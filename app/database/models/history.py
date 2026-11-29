from datetime import datetime
from decimal import Decimal
from typing import TYPE_CHECKING

from sqlalchemy import DECIMAL, DateTime, ForeignKey, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.models.base import Base

if TYPE_CHECKING:
    from app.database.models.transfers import TransferTable
    from app.database.models.wallet import WalletTable


class HistoryTransferTable(Base):
    """неизменяемый журнал движений и событий по переводам"""

    __tablename__ = "history_transfers"

    id: Mapped[int] = mapped_column(primary_key=True)

    transfer_id: Mapped[int] = mapped_column(ForeignKey("transfers.id"))
    wallet_id: Mapped[int] = mapped_column(ForeignKey("wallets.id"), index=True)

    amount_change: Mapped[Decimal] = mapped_column(DECIMAL(15, 2), nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )

    transfer: Mapped["TransferTable"] = relationship(back_populates="history_entries")
    wallet: Mapped["WalletTable"] = relationship(back_populates="history_entries")
