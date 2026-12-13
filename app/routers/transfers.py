from typing import Annotated

from fastapi import APIRouter, BackgroundTasks, Header, HTTPException, status

from app.background_tasks.log_transfer_task import log_transfer_action
from app.database.dependencies.services_dep import TransferServiceDep
from app.logger_manager import transfer_logger
from app.schemas.transfers import STransferCreate
from app.security.login import GetId
from app.services.idempotency import IdempotencyServiceDep

router = APIRouter(
    prefix="/transfers",
    tags=["transfers"],
)


@router.post("/transfer", status_code=status.HTTP_201_CREATED)
async def create_transfer(
    transfer_service: TransferServiceDep,
    sender_user_id: GetId,
    transfer_data: STransferCreate,
    background_tasks: BackgroundTasks,
    idempotency_key: Annotated[str, Header(..., alias="idempotency-key")],
    idempotency_service: IdempotencyServiceDep,
):
    """создаем транзакцию, а так же записываем в логи"""
    existing_result = await idempotency_service.get_result(idempotency_key)

    if existing_result is not None:
        return existing_result

    is_new = await idempotency_service.check_and_lock(idempotency_key)

    if not is_new:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="request with this Idempotency-Key is already in progress",
        )

    transfer_logger.info(
        f"Получен запрос на транзакцию от {sender_user_id} к {transfer_data.recipient_user_id}"
    )

    try:
        transfer = await transfer_service.create_transfer(
            sender_user_id=sender_user_id,
            recipient_user_id=transfer_data.recipient_user_id,
            amount=transfer_data.amount,
        )
        result = {
            "id": transfer.id,
            "amount": str(transfer.amount),  # Decimal не сериализуется в JSON
            "from_wallet_id": transfer.from_wallet_id,
            "to_wallet_id": transfer.to_wallet_id,
            "created_at": transfer.created_at.isoformat(),
        }
        await idempotency_service.save_result(idempotency_key, result)

        background_tasks.add_task(
            log_transfer_action,
            sender_id=sender_user_id,
            recipient_id=transfer_data.recipient_user_id,
            amount=transfer_data.amount,
        )

        return result

    except Exception:
        await idempotency_service.delete(idempotency_key)
        raise
