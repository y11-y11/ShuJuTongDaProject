"""会话状态 checkpointer（TDD ADR-006：LangGraph checkpointer 持久化会话状态）。

TDD 指定 Redis，但本地 Redis 是普通版（缺 langgraph-checkpoint-redis 强依赖的
RediSearch 模块），故此处用同接口的 AsyncSqliteSaver（SQLite 文件持久化，重启可续）。
换 Redis Stack 时，仅需把 init_checkpointer 换成 AsyncRedisSaver 即可，其余不变。
"""
import aiosqlite
from langgraph.checkpoint.sqlite.aio import AsyncSqliteSaver
from loguru import logger

from app.core.config import BASE_DIR

CHECKPOINT_DB = str(BASE_DIR / "checkpoints.sqlite")

checkpointer = None


async def init_checkpointer() -> None:
    """lifespan 中初始化；失败降级为无 checkpointer（单轮模式）。"""
    global checkpointer
    try:
        conn = await aiosqlite.connect(CHECKPOINT_DB)
        checkpointer = AsyncSqliteSaver(conn)
        await checkpointer.setup()
        logger.info(f"会话 checkpointer 就绪（SQLite：{CHECKPOINT_DB}）")
    except Exception as e:  # noqa: BLE001
        checkpointer = None
        logger.warning(f"会话 checkpointer 初始化失败，降级为单轮模式：{e}")
