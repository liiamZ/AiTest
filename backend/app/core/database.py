# === AI 自检 ===
# 1. 当前属于阶段几？目标功能是什么？ → 阶段一：项目脚手架与基础框架，实现异步数据库引擎
# 2. 本次生成是否引入了 PRD 外的第三方依赖？ → 否
# 3. 所有函数是否包含完整的类型注解？ → 是
# 4. 是否包含必要的注释（模块、函数、业务逻辑）？ → 是
# 5. 是否遵循异步模式（I/O 操作均为 async）？ → 是
# ==============
"""
模块名：database.py
功能：SQLAlchemy 2.0 异步引擎初始化，提供 get_db 依赖注入函数
依赖：app.core.config, sqlalchemy
"""
from typing import AsyncGenerator

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.orm import DeclarativeBase

from app.core.config import settings

# 创建异步数据库引擎，echo 在 DEBUG 模式下打印 SQL 语句
engine = create_async_engine(
    settings.DATABASE_URL,
    echo=settings.DEBUG,
    pool_size=20,  # 连接池大小
    max_overflow=10,  # 最大溢出连接数
    pool_pre_ping=True,  # 连接前检查可用性
)

# 异步会话工厂，用于创建数据库会话
async_session_factory = async_sessionmaker(
    engine,
    class_=AsyncSession,
    expire_on_commit=False,  # 提交后不过期对象，避免懒加载问题
)


class Base(DeclarativeBase):
    """
    SQLAlchemy ORM 声明式基类，所有模型类继承自此基类。
    """

    pass


async def get_db() -> AsyncGenerator[AsyncSession, None]:
    """
    FastAPI 依赖注入函数：为每个请求创建独立的数据库会话，请求结束后自动关闭。

    Yields:
        AsyncSession: 异步数据库会话实例。
    """
    async with async_session_factory() as session:
        try:
            yield session
            await session.commit()  # 请求正常结束时提交事务
        except Exception:
            await session.rollback()  # 异常时回滚事务
            raise
        finally:
            await session.close()  # 确保会话关闭