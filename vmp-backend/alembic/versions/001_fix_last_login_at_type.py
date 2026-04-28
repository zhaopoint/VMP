"""fix: change last_login_at from String(64) to DateTime(timezone=True)

Revision ID: 001_fix_last_login_at_type
Revises: 
Create Date: 2026-04-28

P10 修复：将 users.last_login_at 字段从 VARCHAR(64) 改为 TIMESTAMPTZ，
以正确存储时区感知的登录时间。

注意事项：
- 如果 last_login_at 列中已有字符串数据，迁移前需手动清空或转换
- PostgreSQL 支持 CAST(col AS TIMESTAMPTZ)，但字符串格式需与 ISO 8601 兼容
"""
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op


# revision identifiers
revision: str = "001_fix_last_login_at_type"
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # 将 last_login_at 从 VARCHAR(64) 改为 TIMESTAMPTZ
    op.alter_column(
        "users",
        "last_login_at",
        existing_type=sa.String(64),
        type_=sa.DateTime(timezone=True),
        existing_nullable=True,
        # PostgreSQL USING 子句：若旧列有数据则尝试转换，无数据直接类型变更
        postgresql_using="last_login_at::TIMESTAMPTZ",
    )


def downgrade() -> None:
    # 回滚：将 TIMESTAMPTZ 改回 VARCHAR(64)
    op.alter_column(
        "users",
        "last_login_at",
        existing_type=sa.DateTime(timezone=True),
        type_=sa.String(64),
        existing_nullable=True,
        postgresql_using="last_login_at::TEXT",
    )
