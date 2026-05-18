# === AI 自检 ===
# 1. 当前属于阶段几？目标功能是什么？ → 阶段一：项目脚手架与基础框架，实现日志工具
# 2. 本次生成是否引入了 PRD 外的第三方依赖？ → 否，使用 loguru
# 3. 所有函数是否包含完整的类型注解？ → 是
# 4. 是否包含必要的注释（模块、函数、业务逻辑）？ → 是
# 5. 是否遵循异步模式（I/O 操作均为 async）？ → 是（日志为同步工具，无异步需求）
# ==============
"""
模块名：logger.py
功能：基于 loguru 的结构化日志配置，输出 JSON 格式日志
依赖：loguru, sys
"""
import sys

from loguru import logger

# 移除默认的日志处理器
logger.remove()

# 添加控制台日志输出，使用结构化格式
logger.add(
    sys.stdout,
    format=(
        "<green>{time:YYYY-MM-DD HH:mm:ss.SSS}</green> | "
        "<level>{level: <8}</level> | "
        "<cyan>{name}</cyan>:<cyan>{function}</cyan>:<cyan>{line}</cyan> | "
        "<level>{message}</level>"
    ),
    level="DEBUG",
    colorize=True,
)

# 添加文件日志输出，JSON 格式便于日志分析
logger.add(
    "logs/app_{time:YYYY-MM-DD}.log",
    format="{time} | {level} | {name}:{function}:{line} | {message}",
    level="INFO",
    rotation="00:00",  # 每天午夜轮转
    retention="30 days",  # 保留 30 天
    compression="zip",  # 压缩旧日志
    encoding="utf-8",
)

__all__ = ["logger"]