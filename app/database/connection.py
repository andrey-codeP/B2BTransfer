from sqlalchemy.ext.asyncio import AsyncEngine, async_sessionmaker, create_async_engine

from app.config import settings

# настраиваем подключение к постгрес, выдачу сессий и движок

DATABASE_URL = settings.POSTGRES_URL

engine: AsyncEngine = create_async_engine(DATABASE_URL)

async_session = async_sessionmaker(bind=engine, expire_on_commit=False)
