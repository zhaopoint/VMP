"""依赖注入：认证与权限校验"""
from typing import List

from fastapi import Depends, Request
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.database import get_db
from app.core.exceptions import BizError, ErrorCode
from app.core.security import decode_token
from app.model.enums import UserRole

security_scheme = HTTPBearer(auto_error=False)


async def get_current_user(
    request: Request,
    credentials: HTTPAuthorizationCredentials | None = Depends(security_scheme),
) -> dict:
    """
    从 JWT Token 中提取当前用户信息。
    返回 {"sub": user_id, "open_id": ..., "role": ...}
    """
    if not credentials:
        raise BizError(
            ErrorCode.UNAUTHORIZED,
            "缺少认证信息",
            status_code=401,
        )

    try:
        payload = decode_token(credentials.credentials)
    except ValueError as e:
        raise BizError(
            ErrorCode.AUTH_INVALID_TOKEN,
            str(e),
            status_code=401,
        ) from e

    if payload.get("type") != "access":
        raise BizError(
            ErrorCode.AUTH_INVALID_TOKEN,
            "Token 类型错误，请使用 Access Token",
            status_code=401,
        )

    request.state.user = payload
    return payload


def require_roles(*roles: UserRole):
    """
    角色权限校验依赖。
    用法: @router.get("/admin", dependencies=[Depends(require_roles(UserRole.ADMIN))])
    """

    async def role_checker(
        current_user: dict = Depends(get_current_user),
    ) -> dict:
        user_role = current_user.get("role")
        if user_role not in [r.value for r in roles]:
            raise BizError(
                ErrorCode.FORBIDDEN,
                f"权限不足，需要以下角色之一: {[r.value for r in roles]}",
                status_code=403,
            )
        return current_user

    return role_checker


def require_min_role(min_role: UserRole):
    """
    最低角色等级校验。
    角色等级: ADMIN > SECURITY_DIRECTOR > SECURITY_EXPERT > BIZ_OWNER > READ_ONLY
    """
    ROLE_LEVELS = {
        UserRole.ADMIN: 100,
        UserRole.SECURITY_DIRECTOR: 80,
        UserRole.SECURITY_EXPERT: 60,
        UserRole.BIZ_OWNER: 40,
        UserRole.READ_ONLY: 20,
    }
    min_level = ROLE_LEVELS[min_role]

    async def level_checker(
        current_user: dict = Depends(get_current_user),
    ) -> dict:
        user_role = current_user.get("role")
        user_level = ROLE_LEVELS.get(UserRole(user_role), 0)
        if user_level < min_level:
            raise BizError(
                ErrorCode.FORBIDDEN,
                f"权限不足，最低需要 {min_role.value} 角色",
                status_code=403,
            )
        return current_user

    return level_checker
