"""扫描器业务逻辑层"""
import json
import time
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional, Tuple

from sqlalchemy import select, func, desc
from sqlalchemy.ext.asyncio import AsyncSession
from structlog import get_logger

from app.core.exceptions import BizError, ErrorCode
from app.model.scanner import ScannerConfig
from app.model.sync_log import SyncLog
from app.model.vulnerability import Vulnerability
from app.adapter import get_adapter
from app.schema.scanner import (
    ScannerCreateRequest,
    ScannerUpdateRequest,
    SyncStatsResponse,
)

logger = get_logger()


# ── 扫描器配置 CRUD ──────────────────────────────────────────

async def create_scanner(db: AsyncSession, data: ScannerCreateRequest) -> ScannerConfig:
    """创建扫描器配置。"""
    scanner = ScannerConfig(
        name=data.name,
        scanner_type=data.scanner_type,
        base_url=data.base_url,
        api_token=data.api_token,
        webhook_secret=data.webhook_secret,
        enabled=data.enabled,
        extra_config=json.dumps(data.extra_config) if data.extra_config else None,
        remark=data.remark,
    )
    db.add(scanner)
    await db.flush()
    return scanner


async def get_scanner_by_id(db: AsyncSession, scanner_id: str) -> ScannerConfig:
    """获取扫描器配置。"""
    import uuid
    result = await db.execute(
        select(ScannerConfig).where(ScannerConfig.id == uuid.UUID(scanner_id))
    )
    scanner = result.scalar_one_or_none()
    if not scanner:
        raise BizError(ErrorCode.SCANNER_NOT_FOUND, "扫描器配置不存在")
    return scanner


async def list_scanners(
    db: AsyncSession,
    scanner_type: Optional[str] = None,
    enabled_only: bool = False,
) -> List[ScannerConfig]:
    """列出扫描器配置。"""
    query = select(ScannerConfig).order_by(desc(ScannerConfig.created_at))
    if scanner_type:
        query = query.where(ScannerConfig.scanner_type == scanner_type)
    if enabled_only:
        query = query.where(ScannerConfig.enabled == True)  # noqa: E712
    result = await db.execute(query)
    return list(result.scalars().all())


async def update_scanner(
    db: AsyncSession,
    scanner: ScannerConfig,
    data: ScannerUpdateRequest,
) -> ScannerConfig:
    """更新扫描器配置。"""
    update_fields = data.model_dump(exclude_unset=True)
    if "extra_config" in update_fields and update_fields["extra_config"] is not None:
        update_fields["extra_config"] = json.dumps(update_fields["extra_config"])
    for field, value in update_fields.items():
        setattr(scanner, field, value)
    await db.flush()
    return scanner


async def delete_scanner(db: AsyncSession, scanner: ScannerConfig) -> None:
    """删除扫描器配置。"""
    await db.delete(scanner)
    await db.flush()


# ── 连通性测试 ────────────────────────────────────────────────

async def test_scanner_connection(db: AsyncSession, scanner: ScannerConfig) -> Dict[str, Any]:
    """测试扫描器连通性。"""
    config = _scanner_to_config(scanner)
    adapter = get_adapter(scanner.scanner_type, config)
    return await adapter.test_connection()


# ── 漏洞同步 ─────────────────────────────────────────────────

async def sync_vulnerabilities(
    db: AsyncSession,
    scanner: ScannerConfig,
    since: Optional[datetime] = None,
) -> SyncStatsResponse:
    """
    从扫描器同步漏洞（API 拉取）。

    流程:
    1. 通过适配器拉取原始数据
    2. 归一化
    3. 去重检查
    4. 入库
    5. 记录同步日志
    """
    start_time = time.time()
    stats = SyncStatsResponse()
    errors: List[str] = []

    config = _scanner_to_config(scanner)
    adapter = get_adapter(scanner.scanner_type, config)

    try:
        # 拉取
        raw_vulns = await adapter.fetch_vulnerabilities(since=since, limit=500)
        stats.total_fetched = len(raw_vulns)

        for raw in raw_vulns:
            try:
                normalized = adapter.normalize(raw)

                # 构造指纹进行去重
                from app.service.vuln_service import _compute_fingerprint, check_duplicate

                fingerprint = _compute_fingerprint(
                    normalized.get("asset_ip"),
                    normalized.get("vuln_type"),
                    normalized.get("asset_path"),
                    normalized.get("title", ""),
                )

                existing = await check_duplicate(fingerprint, db)
                if existing:
                    stats.total_duplicate += 1
                    continue

                # 创建漏洞
                from app.schema.vuln import VulnCreateRequest

                create_data = VulnCreateRequest(
                    title=normalized["title"],
                    description=normalized.get("description"),
                    vuln_type=normalized.get("vuln_type"),
                    severity=normalized.get("severity", "medium"),
                    cvss_score=normalized.get("cvss_score"),
                    asset_ip=normalized.get("asset_ip"),
                    asset_domain=normalized.get("asset_domain"),
                    asset_port=normalized.get("asset_port"),
                    asset_path=normalized.get("asset_path"),
                    poc=normalized.get("poc"),
                    solution=normalized.get("solution"),
                    references=normalized.get("references"),
                    source=normalized.get("source", scanner.scanner_type),
                    source_id=normalized.get("source_id"),
                    discovered_at=normalized.get("discovered_at"),
                )

                from app.service.vuln_service import create_vuln
                await create_vuln(db, create_data, reporter_id="system:sync")
                stats.total_created += 1

            except BizError:
                stats.total_duplicate += 1
            except Exception as e:
                stats.total_failed += 1
                error_msg = f"处理漏洞失败: {str(e)[:200]}"
                errors.append(error_msg)
                logger.error("sync_vuln_error", scanner=scanner.name, error=str(e))

    except Exception as e:
        stats.errors.append(f"拉取失败: {str(e)[:200]}")
        logger.error("sync_fetch_error", scanner=scanner.name, error=str(e))

    stats.duration_ms = int((time.time() - start_time) * 1000)

    # 更新扫描器同步状态
    scanner.last_sync_at = datetime.now(tz=timezone.utc)
    scanner.last_sync_status = "success" if stats.total_failed == 0 else "partial"

    # 记录同步日志
    sync_log = SyncLog(
        scanner_id=str(scanner.id),
        scanner_type=scanner.scanner_type,
        sync_type="api_pull",
        status=scanner.last_sync_status,
        total_fetched=stats.total_fetched,
        total_created=stats.total_created,
        total_duplicate=stats.total_duplicate,
        total_failed=stats.total_failed,
        duration_ms=stats.duration_ms,
        error_message="; ".join(errors) if errors else None,
    )
    db.add(sync_log)
    await db.flush()

    logger.info(
        "sync_completed",
        scanner=scanner.name,
        fetched=stats.total_fetched,
        created=stats.total_created,
        duplicate=stats.total_duplicate,
        failed=stats.total_failed,
        duration_ms=stats.duration_ms,
    )

    return stats


# ── Webhook 处理 ──────────────────────────────────────────────

async def handle_webhook(
    db: AsyncSession,
    scanner_type: str,
    payload: Dict[str, Any],
    scanner: Optional[ScannerConfig] = None,
) -> SyncStatsResponse:
    """
    处理扫描器 Webhook 推送。

    流程与 sync_vulnerabilities 类似，但数据来源是 Webhook payload。
    """
    start_time = time.time()
    stats = SyncStatsResponse()

    if not scanner:
        # 查找已启用的该类型扫描器配置
        result = await db.execute(
            select(ScannerConfig).where(
                ScannerConfig.scanner_type == scanner_type,
                ScannerConfig.enabled == True,  # noqa: E712
            )
        )
        scanner = result.scalars().first()

    config = _scanner_to_config(scanner) if scanner else {}
    adapter = get_adapter(scanner_type, config)

    try:
        normalized_list = adapter.handle_webhook(payload)
        stats.total_fetched = len(normalized_list)

        for normalized in normalized_list:
            try:
                from app.service.vuln_service import _compute_fingerprint, check_duplicate, create_vuln
                from app.schema.vuln import VulnCreateRequest

                fingerprint = _compute_fingerprint(
                    normalized.get("asset_ip"),
                    normalized.get("vuln_type"),
                    normalized.get("asset_path"),
                    normalized.get("title", ""),
                )

                existing = await check_duplicate(fingerprint, db)
                if existing:
                    stats.total_duplicate += 1
                    continue

                create_data = VulnCreateRequest(
                    title=normalized["title"],
                    description=normalized.get("description"),
                    vuln_type=normalized.get("vuln_type"),
                    severity=normalized.get("severity", "medium"),
                    cvss_score=normalized.get("cvss_score"),
                    asset_ip=normalized.get("asset_ip"),
                    asset_domain=normalized.get("asset_domain"),
                    asset_port=normalized.get("asset_port"),
                    asset_path=normalized.get("asset_path"),
                    poc=normalized.get("poc"),
                    solution=normalized.get("solution"),
                    references=normalized.get("references"),
                    source=normalized.get("source", scanner_type),
                    source_id=normalized.get("source_id"),
                    discovered_at=normalized.get("discovered_at"),
                )

                await create_vuln(db, create_data, reporter_id="system:webhook")
                stats.total_created += 1

            except BizError:
                stats.total_duplicate += 1
            except Exception as e:
                stats.total_failed += 1
                stats.errors.append(f"处理失败: {str(e)[:200]}")
                logger.error("webhook_vuln_error", error=str(e))

    except NotImplementedError:
        raise BizError(
            ErrorCode.SCANNER_CONNECTION_FAILED,
            f"扫描器类型 {scanner_type} 不支持 Webhook 推送",
        )
    except Exception as e:
        stats.errors.append(f"Webhook 处理失败: {str(e)[:200]}")
        logger.error("webhook_error", scanner_type=scanner_type, error=str(e))

    stats.duration_ms = int((time.time() - start_time) * 1000)

    # 记录同步日志
    sync_log = SyncLog(
        scanner_id=str(scanner.id) if scanner else None,
        scanner_type=scanner_type,
        sync_type="webhook",
        status="success" if stats.total_failed == 0 else "partial",
        total_fetched=stats.total_fetched,
        total_created=stats.total_created,
        total_duplicate=stats.total_duplicate,
        total_failed=stats.total_failed,
        duration_ms=stats.duration_ms,
        error_message="; ".join(stats.errors) if stats.errors else None,
    )
    db.add(sync_log)
    await db.flush()

    return stats


# ── 同步日志 ─────────────────────────────────────────────────

async def list_sync_logs(
    db: AsyncSession,
    scanner_id: Optional[str] = None,
    limit: int = 20,
) -> List[SyncLog]:
    """获取同步日志。"""
    query = select(SyncLog).order_by(desc(SyncLog.created_at)).limit(limit)
    if scanner_id:
        query = query.where(SyncLog.scanner_id == scanner_id)
    result = await db.execute(query)
    return list(result.scalars().all())


# ── 内部工具 ─────────────────────────────────────────────────

def _scanner_to_config(scanner: ScannerConfig) -> Dict[str, Any]:
    """将 ScannerConfig ORM 转为适配器 config 字典。"""
    config = {
        "base_url": scanner.base_url,
        "api_token": scanner.api_token,
        "webhook_secret": scanner.webhook_secret,
    }
    if scanner.extra_config:
        try:
            config["extra"] = json.loads(scanner.extra_config)
        except (json.JSONDecodeError, TypeError):
            pass
    return config
