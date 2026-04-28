"""结构化日志配置模块"""
import logging
import sys

import structlog

from app.core.config import settings


def setup_logging() -> None:
    """初始化结构化日志，支持 JSON 和 Text 两种格式。"""

    log_level = getattr(logging, settings.LOG_LEVEL.upper(), logging.INFO)

    # shared processors
    shared_processors = [
        structlog.contextvars.merge_contextvars,
        structlog.stdlib.add_logger_name,
        structlog.stdlib.add_log_level,
        structlog.processors.TimeStamper(fmt="iso"),
        structlog.processors.StackInfoRenderer(),
        structlog.processors.UnicodeDecoder(),
    ]

    if settings.LOG_FORMAT == "json":
        # JSON 格式，便于 ELK 接入
        renderer = structlog.processors.JSONRenderer(ensure_ascii=False)
    else:
        # 开发环境用彩色文本
        renderer = structlog.dev.ConsoleRenderer(colors=True)

    structlog.configure(
        processors=[
            *shared_processors,
            structlog.stdlib.ProcessorFormatter.wrap_for_formatter,
        ],
        wrapper_class=structlog.stdlib.BoundLogger,
        context_class=dict,
        logger_factory=structlog.stdlib.LoggerFactory(),
        cache_logger_on_first_use=True,
    )

    formatter = structlog.stdlib.ProcessorFormatter(
        processors=[
            structlog.stdlib.ProcessorFormatter.remove_processors_meta,
            renderer,
        ],
    )

    handler = logging.StreamHandler(sys.stdout)
    handler.setFormatter(formatter)

    root_logger = logging.getLogger()
    root_logger.handlers.clear()
    root_logger.addHandler(handler)
    root_logger.setLevel(log_level)

    # 抑制第三方库的噪音日志
    for noisy in ["uvicorn.access", "sqlalchemy.engine"]:
        logging.getLogger(noisy).setLevel(logging.WARNING)

    structlog.get_logger().info(
        "logging_initialized",
        level=settings.LOG_LEVEL,
        format=settings.LOG_FORMAT,
    )


def get_logger(name: str | None = None) -> structlog.stdlib.BoundLogger:
    """获取一个 structlog logger 实例。"""
    return structlog.get_logger(name)
