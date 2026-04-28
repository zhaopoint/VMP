"""扫描器配置模型"""
from sqlalchemy import String, Boolean, DateTime, Text, Index
from sqlalchemy.orm import Mapped, mapped_column

from app.model.base import Base


class ScannerConfig(Base):
    """扫描器配置"""
    __tablename__ = "scanner_configs"

    name: Mapped[str] = mapped_column(
        String(128), comment="扫描器名称/别名",
    )
    scanner_type: Mapped[str] = mapped_column(
        String(32), index=True, comment="扫描器类型: xray / (预留) nessus / nsfocus_ess / tenable_sc",
    )
    base_url: Mapped[str] = mapped_column(
        String(512), comment="API 地址",
    )
    api_token: Mapped[str] = mapped_column(
        String(512), comment="API Token（加密存储）",
    )
    enabled: Mapped[bool] = mapped_column(
        Boolean, default=True, comment="是否启用",
    )
    webhook_secret: Mapped[str | None] = mapped_column(
        String(256), comment="Webhook 签名密钥",
    )
    last_sync_at: Mapped[str | None] = mapped_column(
        DateTime(timezone=True), comment="上次同步时间",
    )
    last_sync_status: Mapped[str | None] = mapped_column(
        String(16), comment="上次同步状态: success / failed",
    )
    extra_config: Mapped[dict | None] = mapped_column(
        Text, comment="额外配置（JSON 格式，如代理设置等）",
    )
    remark: Mapped[str | None] = mapped_column(
        Text, comment="备注",
    )

    __table_args__ = (
        Index("ix_scanner_type_enabled", "scanner_type", "enabled"),
    )
