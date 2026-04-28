"""认证相关 API"""
from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.deps import get_current_user, require_roles
from app.model.enums import UserRole
from app.schema.common import ResponseOK
from app.schema.user import (
    FeishuLoginRequest,
    TokenRefreshRequest,
    TokenResponse,
    UserDetail,
    LogoutRequest,
)
from app.service.auth_service import AuthService

router = APIRouter(prefix="/auth", tags=["认证"])


@router.post("/feishu-login", response_model=ResponseOK[TokenResponse])
async def feishu_login(
    body: FeishuLoginRequest,
    db: AsyncSession = Depends(get_db),
):
    """飞书扫码登录，返回 JWT Token。"""
    service = AuthService(db)
    tokens = await service.feishu_login(body.code)
    return ResponseOK(data=tokens, message="登录成功")


@router.post("/refresh", response_model=ResponseOK[TokenResponse])
async def refresh_token(
    body: TokenRefreshRequest,
    db: AsyncSession = Depends(get_db),
):
    """刷新 Access Token。旧 Refresh Token 立即失效（Token Rotation）。"""
    service = AuthService(db)
    tokens = await service.refresh_token(body.refresh_token)
    return ResponseOK(data=tokens, message="Token 刷新成功")


@router.post("/logout", response_model=ResponseOK)
async def logout(
    body: LogoutRequest,
    db: AsyncSession = Depends(get_db),
    _current_user: dict = Depends(get_current_user),
):
    """
    用户注销：将 Refresh Token 加入 Redis 黑名单。
    注销后即使 Token 未过期也无法刷新，确保登出安全。
    """
    service = AuthService(db)
    await service.logout(body.refresh_token)
    return ResponseOK(message="已成功注销")


@router.get("/me", response_model=ResponseOK[UserDetail])
async def get_me(
    current_user: dict = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """获取当前登录用户信息。"""
    service = AuthService(db)
    user = await service.get_current_user(current_user["sub"])
    return ResponseOK(data=user)


@router.get("/users", response_model=ResponseOK[list[UserDetail]])
async def list_users(
    current_user: dict = Depends(require_roles(UserRole.ADMIN, UserRole.SECURITY_DIRECTOR)),
    db: AsyncSession = Depends(get_db),
):
    """获取用户列表（仅管理员/安全总监可访问）。"""
    from sqlalchemy import select
    from app.model.user import User

    stmt = select(User).where(User.is_active.is_(True)).order_by(User.created_at)
    result = await db.execute(stmt)
    users = result.scalars().all()
    return ResponseOK(data=[UserDetail.model_validate(u) for u in users])
