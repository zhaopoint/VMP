"""用户认证服务：飞书登录 + JWT 签发 + 用户同步"""
import structlog
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.exceptions import BizError, ErrorCode
from app.core.security import create_access_token, create_refresh_token
from app.model.enums import UserRole
from app.model.user import User
from app.schema.user import TokenResponse, UserDetail
from app.service.feishu_client import feishu_client

logger = structlog.get_logger(__name__)

# Redis Key 前缀：已吊销的 Refresh Token
_REVOKED_TOKEN_PREFIX = "vmp:revoked_rt:"


def _revoked_key(jti: str) -> str:
    return f"{_REVOKED_TOKEN_PREFIX}{jti}"


async def _is_token_revoked(jti: str) -> bool:
    """检查 Refresh Token 是否已被吊销（在 Redis 黑名单中）。"""
    try:
        from app.core.redis import get_redis
        redis = get_redis()
        return await redis.exists(_revoked_key(jti)) == 1
    except Exception as e:
        logger.warning("refresh_token_revoke_check_failed", error=str(e))
        # Redis 不可用时降级：放行（可根据安全策略调整为拒绝）
        return False


async def _revoke_token(jti: str, ttl_seconds: int) -> None:
    """将 Refresh Token 加入 Redis 黑名单，TTL 与 Token 过期时间保持一致。"""
    try:
        from app.core.redis import get_redis
        redis = get_redis()
        await redis.setex(_revoked_key(jti), ttl_seconds, "1")
    except Exception as e:
        logger.warning("refresh_token_revoke_failed", jti=jti, error=str(e))


class AuthService:
    """用户认证服务"""

    def __init__(self, db: AsyncSession):
        self.db = db

    async def feishu_login(self, code: str) -> TokenResponse:
        """
        飞书 OAuth2 登录流程:
        1. 用 code 换取用户信息
        2. 查找/创建本地用户
        3. 签发 JWT Token
        """
        # 1. 从飞书获取用户信息
        feishu_user = await feishu_client.get_user_info_by_code(code)
        open_id = feishu_user.get("open_id")
        union_id = feishu_user.get("union_id")
        name = feishu_user.get("name", "未知用户")
        avatar_url = feishu_user.get("avatar_url") or feishu_user.get("avatar_thumb")
        email = feishu_user.get("email")

        if not open_id:
            raise BizError(ErrorCode.AUTH_FEISHU_FAILED, "飞书返回用户信息缺少 open_id")

        logger.info("feishu_login", open_id=open_id, name=name)

        # 2. 查找或创建本地用户
        stmt = select(User).where(User.feishu_open_id == open_id)
        result = await self.db.execute(stmt)
        user = result.scalar_one_or_none()

        if user is None:
            # 尝试从通讯录获取更多信息
            try:
                contact = await feishu_client.get_user_by_open_id(open_id)
                name = contact.get("name", name)
                email = contact.get("email", email)
                mobile = contact.get("mobile")
                department = ",".join(
                    dept.get("name", "")
                    for dept in contact.get("department_ids", [])
                ) if contact.get("department_ids") else None
            except Exception as e:
                logger.warning("feishu_contact_fetch_failed", error=str(e))
                mobile = None
                department = None

            user = User(
                feishu_open_id=open_id,
                feishu_union_id=union_id,
                name=name,
                email=email,
                avatar_url=avatar_url,
                mobile=mobile,
                department=department,
                role=UserRole.READ_ONLY,  # 新用户默认只读
            )
            self.db.add(user)
            await self.db.flush()
            logger.info("user_created", user_id=str(user.id), name=name)
        else:
            # 更新用户信息
            user.name = name
            if avatar_url:
                user.avatar_url = avatar_url
            if email:
                user.email = email
            await self.db.flush()

        # 3. 签发 Token
        token_data = {
            "sub": str(user.id),
            "open_id": open_id,
            "role": user.role.value,
        }
        access_token = create_access_token(token_data)
        refresh_token = create_refresh_token(token_data)

        return TokenResponse(
            access_token=access_token,
            refresh_token=refresh_token,
            expires_in=settings.JWT_ACCESS_TOKEN_EXPIRE_MINUTES * 60,
        )

    async def refresh_token(self, refresh_token_str: str) -> TokenResponse:
        """
        使用 refresh_token 刷新 access_token。
        已注销/吊销的 Token（在 Redis 黑名单中）将被拒绝。
        刷新成功后旧 Token 立即加入黑名单（Token Rotation）。
        """
        from app.core.security import decode_token

        payload = decode_token(refresh_token_str)
        if payload.get("type") != "refresh":
            raise BizError(ErrorCode.AUTH_INVALID_TOKEN, "无效的 Refresh Token")

        user_id = payload.get("sub")
        if not user_id:
            raise BizError(ErrorCode.AUTH_INVALID_TOKEN, "Token 中缺少用户标识")

        # P9: 检查 Token 是否已被吊销（黑名单）
        jti = payload.get("jti", "")
        if jti and await _is_token_revoked(jti):
            raise BizError(ErrorCode.AUTH_INVALID_TOKEN, "Refresh Token 已失效，请重新登录")

        stmt = select(User).where(User.id == user_id)
        result = await self.db.execute(stmt)
        user = result.scalar_one_or_none()

        if not user or not user.is_active:
            raise BizError(ErrorCode.USER_NOT_FOUND, "用户不存在或已禁用")

        token_data = {
            "sub": str(user.id),
            "open_id": user.feishu_open_id,
            "role": user.role.value,
        }
        new_access = create_access_token(token_data)
        new_refresh = create_refresh_token(token_data)

        # P9: Token Rotation —— 旧 Refresh Token 立即吊销
        if jti:
            import time
            exp = payload.get("exp", 0)
            ttl = max(int(exp - time.time()), 1)  # 剩余有效期
            await _revoke_token(jti, ttl)

        return TokenResponse(
            access_token=new_access,
            refresh_token=new_refresh,
            expires_in=settings.JWT_ACCESS_TOKEN_EXPIRE_MINUTES * 60,
        )

    async def logout(self, refresh_token_str: str) -> None:
        """
        用户注销：将 Refresh Token 加入黑名单。
        调用此接口后，即使 Token 未过期也无法再刷新。
        """
        from app.core.security import decode_token
        import time

        try:
            payload = decode_token(refresh_token_str)
            jti = payload.get("jti", "")
            if jti:
                exp = payload.get("exp", 0)
                ttl = max(int(exp - time.time()), 1)
                await _revoke_token(jti, ttl)
        except Exception as e:
            logger.warning("logout_token_revoke_failed", error=str(e))
            # 注销时即使 Token 解析失败也不抛出，保持幂等

    async def get_current_user(self, user_id: str) -> UserDetail:
        """根据 ID 获取用户详情。"""
        stmt = select(User).where(User.id == user_id)
        result = await self.db.execute(stmt)
        user = result.scalar_one_or_none()
        if not user:
            raise BizError(ErrorCode.USER_NOT_FOUND, "用户不存在")
        return UserDetail.model_validate(user)
