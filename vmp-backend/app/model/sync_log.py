"""扫描器同步日志模型"""
from sqlalchemy import String, Integer, DateTime, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.model.base import Base


class SyncLog(Base):
    """扫描器同步日志"""
    __tablename__ = "sync_logs"

    scanner_id: Mapped[str | None] = mapped_column(
        String(64), index=True, comment="关联扫描器 ID",
    )
    scanner_type: Mapped[str] = mapped_column(
        String(32), comment="扫描器类型",
    )
    sync_type: Mapped[str] = mapped_column(
        String(16), comment="同步方式: api_pull / webhook",
    )
    status: Mapped[str] = mapped_column(
        String(16), index=True, comment="状态: success / partial / failed",
    )
    total_fetched: Mapped[int] = mapped_column(
        Integer, default=0, comment="拉取总数",
    )
    total_created: Mapped[int] = mapped_column(
        Integer, default=0, comment="新增数",
    )
    total_duplicate: Mapped[int] = mapped_column(
        Integer, default=0, comment="去重数（已存在）",
    )
    total_failed: Mapped[int] = mapped_column(
        Integer, default=0, comment="失败数",
    )
    duration_ms: Mapped[int | None] = mapped_column(
        Integer, comment="耗时（毫秒）",
    )
    error_message: Mapped[str | None] = mapped_column(
        Text, comment="错误信息",
    )
    raw_response: Mapped[str | None] = mapped_column(
        Text, comment="原始响应摘要",
    )
