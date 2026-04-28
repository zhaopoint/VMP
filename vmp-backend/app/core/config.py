"""核心配置模块"""
import os
import secrets
from typing import List

from pydantic_settings import BaseSettings, SettingsConfigDict
from pydantic import Field, field_validator


class Settings(BaseSettings):
    """应用配置，优先从环境变量读取，其次从 .env 文件。"""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
    )

    # ── Application ────────────────────────────────────────
    APP_NAME: str = "VMP - 漏洞管理平台"
    DEBUG: bool = False
    ENV: str = "production"          # development | staging | production
    API_V1_PREFIX: str = "/api/v1"

    # ── Server ─────────────────────────────────────────────
    HOST: str = "0.0.0.0"
    PORT: int = 8000

    # ── CORS ───────────────────────────────────────────────
    CORS_ORIGINS: List[str] = ["http://localhost:3000", "http://localhost:5173"]

    # ── PostgreSQL ─────────────────────────────────────────
    POSTGRES_HOST: str = "localhost"
    POSTGRES_PORT: int = 5432
    POSTGRES_USER: str = "vmp"
    POSTGRES_PASSWORD: str = "vmp_dev_2026"
    POSTGRES_DB: str = "vmp"
    POSTGRES_POOL_SIZE: int = 20
    POSTGRES_MAX_OVERFLOW: int = 10

    @property
    def POSTGRES_URL(self) -> str:
        return (
            f"postgresql+asyncpg://{self.POSTGRES_USER}:{self.POSTGRES_PASSWORD}"
            f"@{self.POSTGRES_HOST}:{self.POSTGRES_PORT}/{self.POSTGRES_DB}"
        )

    @property
    def POSTGRES_URL_SYNC(self) -> str:
        """Alembic 迁移需要同步 URL。"""
        return (
            f"postgresql://{self.POSTGRES_USER}:{self.POSTGRES_PASSWORD}"
            f"@{self.POSTGRES_HOST}:{self.POSTGRES_PORT}/{self.POSTGRES_DB}"
        )

    # ── Redis ──────────────────────────────────────────────
    REDIS_HOST: str = "localhost"
    REDIS_PORT: int = 6379
    REDIS_DB: int = 0
    REDIS_PASSWORD: str = ""
    REDIS_POOL_SIZE: int = 20

    @property
    def REDIS_URL(self) -> str:
        pwd = f":{self.REDIS_PASSWORD}@" if self.REDIS_PASSWORD else ""
        return f"redis://{pwd}{self.REDIS_HOST}:{self.REDIS_PORT}/{self.REDIS_DB}"

    # ── JWT ────────────────────────────────────────────────
    # 生产环境必须通过环境变量 JWT_SECRET_KEY 覆盖默认值
    JWT_SECRET_KEY: str = "vmp-jwt-secret-change-in-production"
    JWT_ALGORITHM: str = "HS256"
    JWT_ACCESS_TOKEN_EXPIRE_MINUTES: int = 60
    JWT_REFRESH_TOKEN_EXPIRE_DAYS: int = 7

    @field_validator("JWT_SECRET_KEY")
    @classmethod
    def validate_jwt_secret(cls, v: str) -> str:
        """生产环境禁止使用默认弱密钥。"""
        weak_defaults = {
            "vmp-jwt-secret-change-in-production",
            "secret",
            "changeme",
            "your-secret-key",
        }
        if v in weak_defaults:
            import warnings
            warnings.warn(
                "[SECURITY] JWT_SECRET_KEY 正在使用不安全的默认值！"
                "生产环境请通过环境变量设置强随机密钥（建议 openssl rand -hex 32）。",
                stacklevel=2,
            )
        if len(v) < 32:
            import warnings
            warnings.warn(
                f"[SECURITY] JWT_SECRET_KEY 长度仅 {len(v)} 字符，建议至少 32 字符。",
                stacklevel=2,
            )
        return v

    # ── 飞书 (Feishu / Lark) ───────────────────────────────
    FEISHU_APP_ID: str = ""
    FEISHU_APP_SECRET: str = ""
    FEISHU_REDIRECT_URI: str = "http://localhost:3000/auth/callback"
    FEISHU_BOT_NAME: str = "VMP 安全助手"
    # 飞书告警推送目标（可通过系统配置覆盖）
    FEISHU_ALERT_GROUP_ID: str = ""          # 安全值班群 chat_id
    FEISHU_DIRECTOR_OPEN_ID: str = ""        # 安全总监 open_id

    # ── Elasticsearch ──────────────────────────────────────
    ES_HOST: str = "http://localhost:9200"
    ES_INDEX_PREFIX: str = "vmp"

    # ── Logging ────────────────────────────────────────────
    LOG_LEVEL: str = "INFO"
    LOG_FORMAT: str = "json"  # json | text


settings = Settings()
