from decimal import Decimal

from pydantic import BaseModel, ConfigDict


class SWalletBase(BaseModel):
    """позволяем обращаться ко
    всем наследникам как к орм модели"""

    model_config = ConfigDict(from_attributes=True)


class SWalletResponse(SWalletBase):
    """валидируем ответ пользователю"""

    id: int
    user_id: int
    balance: Decimal
    is_active: bool
