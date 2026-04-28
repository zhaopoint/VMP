"""API Schema 定义 — 用户"""
from datetime import datetime
from typing import Optional

from pydantic import BaseModel, Field

from app.model.enums import UserRole


# ── 请求 ──────────────────────────────────────────────────

class FeishuLoginRequest(BaseModel):
    """飞书 OAuth 回调请求"""

    code: str = Field(..., description="飞书授权码")


class TokenRefreshRequest(BaseModel):
    """刷新 Token 请求"""

    refresh_token: str = Field(..., description="Refresh Token")


class LogoutRequest(BaseModel):
    """注销请求（将 Refresh Token 加入黑名单）"""

    refresh_token: str = Field(..., description="要吊销的 Refresh Token")


class UserUpdateRequest(BaseModel):
    """更新用户信息"""

    name: Optional[str] = None
    email: Optional[str] = None
    mobile: Optional[str] = None
    role: Optional[UserRole] = None
    is_active: Optional[bool] = None


# ── 响应 ──────────────────────────────────────────────────

class TokenResponse(BaseModel):
    """Token 响应"""

    access_token: str
    refresh_token: str
    token_type: str = "Bearer"
    expires_in: int = Field(description="Access Token 有效期（秒）")


class UserBrief(BaseModel):
    """用户简要信息"""

    id: str
    name: str
    role: UserRole
    avatar_url: Optional[str] = None

    model_config = {"from_attributes": True}


class UserDetail(UserBrief):
    """用户详细信息"""

    email: Optional[str] = None
    mobile: Optional[str] = None
    department: Optional[str] = None
    is_active: bool = True
    last_login_at: Optional[datetime] = None  # P10: 与 ORM 字段类型保持一致
    created_at: Optional[datetime] = None

    model_config = {"from_attributes": True}
