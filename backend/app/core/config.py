# === AI 自检 ===
# 1. 当前属于阶段几？目标功能是什么？ → 阶段一：项目脚手架与基础框架，实现全局配置管理
# 2. 本次生成是否引入了 PRD 外的第三方依赖？ → 否
# 3. 所有函数是否包含完整的类型注解？ → 是
# 4. 是否包含必要的注释（模块、函数、业务逻辑）？ → 是
# 5. 是否遵循异步模式（I/O 操作均为 async）？ → 是（配置类无 I/O 操作）
# ==============
"""
模块名：config.py
功能：基于 pydantic-settings 的全局配置类，支持从 .env 文件读取所有配置项
依赖：pydantic-settings
"""
from typing import List

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """
    全局应用配置类，所有配置项从 .env 文件加载，支持类型校验。
    """

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # ==================== 应用配置 ====================
    APP_NAME: str = "AI测试平台"
    APP_VERSION: str = "0.1.0"
    DEBUG: bool = True
    CORS_ORIGINS: List[str] = ["http://localhost:8000", "http://localhost:3000"]

    # ==================== 数据库配置 ====================
    DATABASE_URL: str = "postgresql+asyncpg://postgres:postgres@localhost:5432/ai_test_platform"
    DATABASE_URL_SYNC: str = "postgresql+psycopg2://postgres:postgres@localhost:5432/ai_test_platform"

    # ==================== Redis 配置 ====================
    REDIS_URL: str = "redis://localhost:6379/0"

    # ==================== JWT 认证配置 ====================
    JWT_SECRET_KEY: str = "change-me-to-a-random-secret-key-in-production"
    JWT_ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 480  # JWT 令牌有效期 8 小时

    # ==================== MinIO 对象存储配置 ====================
    MINIO_ENDPOINT: str = "localhost:9000"
    MINIO_ACCESS_KEY: str = "minioadmin"
    MINIO_SECRET_KEY: str = "minioadmin"
    MINIO_BUCKET: str = "test-platform"

    # ==================== Qdrant 向量数据库配置 ====================
    QDRANT_URL: str = "http://localhost:6333"
    QDRANT_API_KEY: str = ""


# 全局配置单例
settings = Settings()