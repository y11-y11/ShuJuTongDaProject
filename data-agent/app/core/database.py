"""异步数据库引擎与会话（meta 库 + dw 只读库）。"""
from collections.abc import AsyncIterator

from sqlalchemy.engine import URL
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from app.core.config import settings


def _make_url(database: str, user: str, password: str, host: str, port: int) -> URL:
    return URL.create("mysql+asyncmy", username=user, password=password, host=host, port=port, database=database)


# meta 库（元数据，可写）
engine = create_async_engine(
    _make_url(settings.db_meta.database, settings.db_meta.user, settings.db_meta.password,
              settings.db_meta.host, settings.db_meta.port),
    echo=settings.debug, pool_pre_ping=True,
)
async_session_factory = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)

# dw 库（数仓，只读，供 SQL 执行）
dw_engine = create_async_engine(
    _make_url(settings.db_dw.database, settings.db_dw.user, settings.db_dw.password,
              settings.db_dw.host, settings.db_dw.port),
    echo=settings.debug, pool_pre_ping=True,
)


async def get_session() -> AsyncIterator[AsyncSession]:
    """FastAPI 依赖：提供请求级异步会话（meta 库），请求结束自动关闭。"""
    async with async_session_factory() as session:
        yield session
