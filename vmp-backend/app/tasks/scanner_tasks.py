"""扫描器定时同步任务

Celery Beat 定时任务：每 15 分钟增量拉取所有已启用扫描器的漏洞。
"""
from datetime import datetime, timezone

from sqlalchemy import select
from structlog import get_logger

from app.tasks.celery_app import celery_app
from app.core.database import async_session_factory

logger = get_logger()


@celery_app.task(
    name="scanner.sync_all",
    queue="scanner",
    bind=True,
    max_retries=2,
    default_retry_delay=300,
)
def sync_all_scanners(self):
    """同步所有已启用的扫描器（Celery 同步任务，内部启动 async 循环）。"""
    import asyncio

    try:
        asyncio.run(_async_sync_all())
    except Exception as exc:
        logger.exception("sync_all_scanners_failed", error=str(exc))
        raise self.retry(exc=exc)


@celery_app.task(
    name="scanner.sync_single",
    queue="scanner",
    bind=True,
    max_retries=2,
    default_retry_delay=60,
)
def sync_single_scanner(self, scanner_id: str):
    """同步单个扫描器。"""
    import asyncio

    try:
        asyncio.run(_async_sync_single(scanner_id))
    except Exception as exc:
        logger.exception("sync_single_failed", scanner_id=scanner_id, error=str(exc))
        raise self.retry(exc=exc)


async def _async_sync_all():
    """异步：同步所有已启用扫描器。"""
    from app.model.scanner import ScannerConfig
    from app.service.scanner_service import sync_vulnerabilities

    async with async_session_factory() as db:
        result = await db.execute(
            select(ScannerConfig).where(ScannerConfig.enabled == True)  # noqa: E712
        )
        scanners = list(result.scalars().all())

        for scanner in scanners:
            try:
                # 增量拉取：使用上次同步时间
                since = scanner.last_sync_at or datetime(2020, 1, 1, tzinfo=timezone.utc)
                stats = await sync_vulnerabilities(db, scanner, since=since)
                logger.info(
                    "scanner_synced",
                    scanner=scanner.name,
                    fetched=stats.total_fetched,
                    created=stats.total_created,
                )
                await db.commit()
            except Exception as e:
                await db.rollback()
                logger.error(
                    "scanner_sync_error",
                    scanner=scanner.name,
                    error=str(e),
                )


async def _async_sync_single(scanner_id: str):
    """异步：同步单个扫描器。"""
    from app.model.scanner import ScannerConfig
    from app.service.scanner_service import (
        get_scanner_by_id,
        sync_vulnerabilities,
    )

    async with async_session_factory() as db:
        try:
            scanner = await get_scanner_by_id(db, scanner_id)
            if not scanner.enabled:
                logger.info("scanner_disabled_skip", scanner=scanner.name)
                return

            since = scanner.last_sync_at or datetime(2020, 1, 1, tzinfo=timezone.utc)
            stats = await sync_vulnerabilities(db, scanner, since=since)
            await db.commit()

            logger.info(
                "scanner_single_synced",
                scanner=scanner.name,
                fetched=stats.total_fetched,
                created=stats.total_created,
            )
        except Exception as e:
            await db.rollback()
            logger.error("scanner_single_sync_error", scanner_id=scanner_id, error=str(e))


# ── Celery Beat 配置（可在 celery_app.py 中引用）────────────

BEAT_SCHEDULE = {
    "sync-all-scanners-every-15min": {
        "task": "scanner.sync_all",
        "schedule": 900.0,  # 每 15 分钟 = 900 秒
        "options": {"queue": "scanner"},
    },
}
