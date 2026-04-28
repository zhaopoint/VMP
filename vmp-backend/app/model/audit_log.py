"""审计日志模型"""
from typing import TYPE_CHECKING, Any, Dict, Optional

from sqlalchemy import String, Text, DateTime, ForeignKey, Index
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.model.base import Base

if TYPE_CHECKING:
    from app.model.vulnerability import Vulnerability


class AuditLog(Base):
    __tablename__ = "audit_logs"

    # ── 关联 ────────────────────────────────────────────────
    vuln_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("vulnerabilities.id", ondelete="SET NULL"),
        index=True, comment="关联漏洞 ID",
    )
    asset_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("assets.id", ondelete="SET NULL"),
        index=True, nullable=True, comment="关联资产 ID（可选）",
    )

    # ── 操作信息 ─────────────────────────────────────────────
    action: Mapped[str] = mapped_column(
        String(64), index=True, comment="操作类型（create/update/transition/assign/delete 等）",
    )
    old_value: Mapped[Dict[str, Any] | None] = mapped_column(
        JSONB, comment="变更前值",
    )
    new_value: Mapped[Dict[str, Any] | None] = mapped_column(
        JSONB, comment="变更后值",
    )

    # ── 操作人 ──────────────────────────────────────────────
    operator_id: Mapped[str | None] = mapped_column(
        String(64), index=True, comment="操作人 ID",
    )
    operator_name: Mapped[str | None] = mapped_column(
        String(128), comment="操作人姓名",
    )

    # ── 备注 ────────────────────────────────────────────────
    remark: Mapped[str | None] = mapped_column(Text, comment="备注/原因说明")

    # ── 关系 ────────────────────────────────────────────────
    vulnerability: Mapped[Optional["Vulnerability"]] = relationship(
        "Vulnerability", back_populates="audit_logs",
    )

    __table_args__ = (
        Index("ix_audit_vuln_action", "vuln_id", "action"),
    )
