"""
初始化脚本：创建数据库表并插入默认超级管理员账号。
运行方式：python init_db.py
"""
from app.core.patch_asyncio import apply_patch

apply_patch()

import asyncio

from app.core.database import async_session_factory, engine, Base
from app.core.security import hash_password
from app.models.user import User  # noqa: F401 确保模型注册
from app.models.role import Role  # noqa: F401
from app.models.organization import Organization  # noqa: F401
from app.models.api_key import ApiKey  # noqa: F401


async def init_db() -> None:
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    print("✅ 数据库表创建完成")

    async with async_session_factory() as db:
        from sqlalchemy import select

        existing = await db.execute(
            select(User).where(User.username == "admin")
        )
        if existing.scalar_one_or_none() is None:
            admin = User(
                username="admin",
                email="admin@example.com",
                hashed_password=hash_password("admin123"),
                is_active=True,
                is_superuser=True,
            )
            db.add(admin)
            await db.commit()
            print("✅ 默认管理员账号创建完成")
        else:
            print("ℹ️  管理员账号已存在，跳过创建")

    await engine.dispose()
    print("=" * 50)
    print("  登录地址: http://localhost:3000")
    print("  用户名:   admin")
    print("  密码:     admin123")
    print("=" * 50)


if __name__ == "__main__":
    asyncio.run(init_db())
