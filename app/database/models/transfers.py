from datetime import datetime
from decimal import Decimal
from typing import TYPE_CHECKING

from sqlalchemy import DateTime, ForeignKey, Numeric, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.models.base import Base

if TYPE_CHECKING:
    from app.database.models.history import HistoryTransferTable
    from app.database.models.wallet import WalletTable


class TransferTable(Base):
    """храним в таблице кто кому сколкьо переводил"""

    __tablename__ = "transfers"

    id: Mapped[int] = mapped_column(primary_key=True)

    to_wallet_id: Mapped[int] = mapped_column(
        ForeignKey("wallets.id", ondelete="RESTRICT"), index=True
    )
    from_wallet_id: Mapped[int] = mapped_column(
        ForeignKey("wallets.id", ondelete="RESTRICT"), index=True
    )

    amount: Mapped[Decimal] = mapped_column(Numeric(15, 2), nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )

    from_wallet: Mapped["WalletTable"] = relationship(
        "WalletTable", foreign_keys=[from_wallet_id], back_populates="sent_transfer"
    )
    to_wallet: Mapped["WalletTable"] = relationship(
        "WalletTable", foreign_keys=[to_wallet_id], back_populates="recieve_transfer"
    )

    history_entries: Mapped[list["HistoryTransferTable"]] = relationship(
        back_populates="transfer"
    )
