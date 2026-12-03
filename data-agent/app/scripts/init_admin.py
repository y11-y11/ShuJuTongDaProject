"""初始化管理员（对应 TDD §14.2 make init-admin）。

用法：python -m app.scripts.init_admin
用户名来自配置 admin.username，初始口令从环境变量 ADMIN__PASSWORD 注入。
"""
import asyncio

from app.core.config import settings
from app.core.database import async_session_factory
from app.core.security import hash_password
from app.models import User
from app.repositories.user import UserRepository


async def main() -> None:
    if not settings.admin.password:
        raise SystemExit("未配置初始管理员口令：请通过环境变量 ADMIN__PASSWORD 注入")

    async with async_session_factory() as session:
        repo = UserRepository(session)
        if await repo.get_by_username(settings.admin.username) is not None:
            print(f"管理员已存在：{settings.admin.username}（跳过）")
            return

        user = User(
            username=settings.admin.username,
            password_hash=hash_password(settings.admin.password),
            role="admin",
            display_name="管理员",
        )
        await repo.create(user)
        await session.commit()
        print(f"已创建管理员：{settings.admin.username}")


if __name__ == "__main__":
    asyncio.run(main())
