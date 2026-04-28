"""资产模型"""
from typing import TYPE_CHECKING, List

from sqlalchemy import String, Integer, Text, Index
from sqlalchemy.dialects.postgresql import ARRAY
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.model.base import Base
from app.model.enums import VulnSeverity

if TYPE_CHECKING:
    from app.model.vulnerability import Vulnerability


class Asset(Base):
    __tablename__ = "assets"

    # ── 核心标识 ─────────────────────────────────────────────
    ip: Mapped[str | None] = mapped_column(String(45), index=True, comment="IP 地址（IPv4/IPv6）")
    domain: Mapped[str | None] = mapped_column(String(256), index=True, comment="域名")
    hostname: Mapped[str | None] = mapped_column(String(256), comment="主机名")

    # ── 网络信息 ─────────────────────────────────────────────
    port_list: Mapped[List[int] | None] = mapped_column(
        ARRAY(Integer), comment="开放端口列表",
    )
    os: Mapped[str | None] = mapped_column(String(128), comment="操作系统")
    protocol: Mapped[str | None] = mapped_column(String(32), comment="协议（HTTP/HTTPS/SSH 等）")

    # ── 归属信息 ─────────────────────────────────────────────
    team: Mapped[str | None] = mapped_column(String(256), index=True, comment="归属团队/部门")
    owner: Mapped[str | None] = mapped_column(String(128), comment="业务负责人")
    owner_email: Mapped[str | None] = mapped_column(String(256), comment="负责人邮箱")

    # ── 重要性评估 ───────────────────────────────────────────
    importance: Mapped[int] = mapped_column(
        Integer, default=3, comment="重要性等级 1-5（5=核心资产）",
    )
    tags: Mapped[List[str] | None] = mapped_column(
        ARRAY(String(64)), comment="标签",
    )
    description: Mapped[str | None] = mapped_column(Text, comment="资产描述")

    # ── 状态 ────────────────────────────────────────────────
    is_active: Mapped[bool] = mapped_column(default=True, comment="是否活跃")

    # ── 关系 ────────────────────────────────────────────────
    vulnerabilities: Mapped[List["Vulnerability"]] = relationship(
        "Vulnerability", back_populates="asset", lazy="selectin",
    )

    __table_args__ = (
        Index("ix_asset_ip_domain", "ip", "domain"),
    )
