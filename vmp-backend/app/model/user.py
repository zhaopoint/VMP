"""用户模型"""
import uuid
from typing import TYPE_CHECKING, List

from sqlalchemy import String, Boolean, DateTime
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.model.base import Base
from app.model.enums import UserRole

if TYPE_CHECKING:
    pass  # 后续 sprint 会关联 audit_logs 等


class User(Base):
    __tablename__ = "users"

    # 飞书信息
    feishu_open_id: Mapped[str] = mapped_column(String(64), unique=True, index=True, comment="飞书 Open ID")
    feishu_union_id: Mapped[str | None] = mapped_column(String(64), unique=True, index=True, comment="飞书 Union ID")
    feishu_user_id: Mapped[str | None] = mapped_column(String(64), index=True, comment="飞书 User ID")

    # 基本信息
    name: Mapped[str] = mapped_column(String(128), comment="用户名")
    email: Mapped[str | None] = mapped_column(String(256), comment="邮箱")
    avatar_url: Mapped[str | None] = mapped_column(String(512), comment="头像 URL")
    mobile: Mapped[str | None] = mapped_column(String(32), comment="手机号")
    department: Mapped[str | None] = mapped_column(String(256), comment="部门")

    # 角色与状态
    role: Mapped[UserRole] = mapped_column(default=UserRole.READ_ONLY, comment="角色")
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, comment="是否启用")
    # P10: 修正类型为 DateTime(timezone=True)，原为 String(64)
    last_login_at: Mapped[DateTime | None] = mapped_column(
        DateTime(timezone=True), nullable=True, comment="最后登录时间"
    )
