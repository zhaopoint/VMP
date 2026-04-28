#!/usr/bin/env python3
"""
数据库初始化脚本
用法：python scripts/init_db.py
- 运行 alembic upgrade head 创建/更新表结构
- 可选：创建初始管理员账号（需配置 ADMIN_OPEN_ID）
"""
import asyncio
import os
import subprocess
import sys

# 将项目根目录加入 PATH
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


def run_migrations():
    """执行 Alembic 迁移。"""
    print("▶ 执行数据库迁移...")
    result = subprocess.run(
        ["python", "-m", "alembic", "upgrade", "head"],
        capture_output=False,
    )
    if result.returncode != 0:
        print("✗ 迁移失败，请检查数据库连接配置")
        sys.exit(1)
    print("✓ 数据库迁移完成")


async def create_initial_migration():
    """生成初始迁移文件（首次运行时）。"""
    import os
    versions_dir = os.path.join(
        os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
        "alembic", "versions"
    )
    files = [f for f in os.listdir(versions_dir) if f.endswith(".py")]
    if not files:
        print("▶ 未发现迁移文件，正在生成初始迁移...")
        result = subprocess.run(
            ["python", "-m", "alembic", "revision", "--autogenerate", "-m", "initial"],
            capture_output=False,
        )
        if result.returncode != 0:
            print("✗ 生成迁移文件失败")
            sys.exit(1)
        print("✓ 初始迁移文件已生成")
    else:
        print(f"✓ 发现 {len(files)} 个迁移文件，跳过生成步骤")


if __name__ == "__main__":
    asyncio.run(create_initial_migration())
    run_migrations()
    print("\n✅ 数据库初始化完成！")
