from collections.abc import AsyncGenerator
from typing import Annotated

from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.database.connection import async_session
from app.database.uow import UnitOfWork


async def get_session() -> AsyncGenerator[AsyncSession, None]:
    """зависимость - генератор выдающий сессии"""
    async with async_session() as session:
        yield session


SessionDep = Annotated[AsyncSession, Depends(get_session)]


def get_uow(session: SessionDep) -> UnitOfWork:
    """зависимость выдающая uow"""
    return UnitOfWork(session)


UOWDep = Annotated[UnitOfWork, Depends(get_uow)]
