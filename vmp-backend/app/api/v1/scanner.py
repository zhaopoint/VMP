"""扫描器管理 API"""
from typing import List, Optional

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.deps import get_current_user, require_roles
from app.model.enums import UserRole
from app.model.scanner import ScannerConfig
from app.schema.scanner import (
    ScannerCreateRequest,
    ScannerUpdateRequest,
    ScannerResponse,
    ScannerDetailResponse,
    TestConnectionResponse,
    TriggerSyncResponse,
    SyncLogResponse,
    SyncStatsResponse,
)
from app.service import scanner_service

router = APIRouter(prefix="/scanners", tags=["scanners"])


@router.get("", response_model=List[ScannerResponse], summary="获取扫描器列表")
async def list_scanners(
    scanner_type: Optional[str] = Query(None, description="按类型过滤"),
    db: AsyncSession = Depends(get_db),
    _user: dict = Depends(get_current_user),
):
    """获取所有已配置的扫描器列表。"""
    scanners = await scanner_service.list_scanners(db, scanner_type=scanner_type)
    return [_scanner_to_response(s) for s in scanners]


@router.get("/{scanner_id}", response_model=ScannerDetailResponse, summary="获取扫描器详情")
async def get_scanner(
    scanner_id: str,
    db: AsyncSession = Depends(get_db),
    _user: dict = Depends(get_current_user),
):
    """获取扫描器配置详情，含最近同步日志。"""
    scanner = await scanner_service.get_scanner_by_id(db, scanner_id)
    logs = await scanner_service.list_sync_logs(db, scanner_id=scanner_id, limit=10)
    return _scanner_to_detail_response(scanner, logs)


@router.post("", response_model=ScannerResponse, summary="创建扫描器配置")
async def create_scanner(
    data: ScannerCreateRequest,
    db: AsyncSession = Depends(get_db),
    _user: dict = Depends(require_roles(UserRole.ADMIN, UserRole.SECURITY_DIRECTOR)),
):
    """创建新的扫描器配置（需要 Admin 或 Security Director 权限）。"""
    scanner = await scanner_service.create_scanner(db, data)
    await db.commit()
    return _scanner_to_response(scanner)


@router.patch("/{scanner_id}", response_model=ScannerResponse, summary="更新扫描器配置")
async def update_scanner(
    scanner_id: str,
    data: ScannerUpdateRequest,
    db: AsyncSession = Depends(get_db),
    _user: dict = Depends(require_roles(UserRole.ADMIN, UserRole.SECURITY_DIRECTOR)),
):
    """更新扫描器配置。"""
    scanner = await scanner_service.get_scanner_by_id(db, scanner_id)
    scanner = await scanner_service.update_scanner(db, scanner, data)
    await db.commit()
    return _scanner_to_response(scanner)


@router.delete("/{scanner_id}", summary="删除扫描器配置")
async def delete_scanner(
    scanner_id: str,
    db: AsyncSession = Depends(get_db),
    _user: dict = Depends(require_roles(UserRole.ADMIN)),
):
    """删除扫描器配置（仅 Admin）。"""
    scanner = await scanner_service.get_scanner_by_id(db, scanner_id)
    await scanner_service.delete_scanner(db, scanner)
    await db.commit()
    return {"message": "删除成功"}


@router.post("/{scanner_id}/test", response_model=TestConnectionResponse, summary="测试连通性")
async def test_connection(
    scanner_id: str,
    db: AsyncSession = Depends(get_db),
    _user: dict = Depends(get_current_user),
):
    """测试与扫描器的网络连通性和认证有效性。"""
    scanner = await scanner_service.get_scanner_by_id(db, scanner_id)
    result = await scanner_service.test_scanner_connection(db, scanner)
    return TestConnectionResponse(**result)


@router.post("/{scanner_id}/sync", response_model=SyncStatsResponse, summary="手动触发同步")
async def trigger_sync(
    scanner_id: str,
    db: AsyncSession = Depends(get_db),
    _user: dict = Depends(require_roles(UserRole.ADMIN, UserRole.SECURITY_DIRECTOR)),
):
    """手动触发从扫描器拉取漏洞（同步执行）。"""
    scanner = await scanner_service.get_scanner_by_id(db, scanner_id)

    if not scanner.enabled:
        return SyncStatsResponse(
            errors=["扫描器已禁用，请先启用后再同步"],
        )

    stats = await scanner_service.sync_vulnerabilities(db, scanner)
    await db.commit()
    return stats


@router.get(
    "/{scanner_id}/sync-logs",
    response_model=List[SyncLogResponse],
    summary="获取同步日志",
)
async def get_sync_logs(
    scanner_id: str,
    limit: int = Query(20, ge=1, le=100),
    db: AsyncSession = Depends(get_db),
    _user: dict = Depends(get_current_user),
):
    """获取指定扫描器的同步日志列表。"""
    logs = await scanner_service.list_sync_logs(db, scanner_id=scanner_id, limit=limit)
    return [_log_to_response(log) for log in logs]


# ── 转换函数 ─────────────────────────────────────────────────

def _scanner_to_response(scanner: ScannerConfig) -> ScannerResponse:
    return ScannerResponse(
        id=str(scanner.id),
        name=scanner.name,
        scanner_type=scanner.scanner_type,
        base_url=scanner.base_url,
        enabled=scanner.enabled,
        last_sync_at=scanner.last_sync_at.isoformat() if scanner.last_sync_at else None,
        last_sync_status=scanner.last_sync_status,
        remark=scanner.remark,
        created_at=scanner.created_at.isoformat() if scanner.created_at else None,
        updated_at=scanner.updated_at.isoformat() if scanner.updated_at else None,
    )


def _scanner_to_detail_response(
    scanner: ScannerConfig,
    logs: list,
) -> ScannerDetailResponse:
    resp = _scanner_to_response(scanner)
    return ScannerDetailResponse(
        **resp.model_dump(),
        recent_sync_logs=[_log_to_response(log) for log in logs],
    )


def _log_to_response(log) -> SyncLogResponse:
    return SyncLogResponse(
        id=str(log.id),
        scanner_id=log.scanner_id,
        scanner_type=log.scanner_type,
        sync_type=log.sync_type,
        status=log.status,
        total_fetched=log.total_fetched,
        total_created=log.total_created,
        total_duplicate=log.total_duplicate,
        total_failed=log.total_failed,
        duration_ms=log.duration_ms,
        error_message=log.error_message,
        created_at=log.created_at.isoformat() if log.created_at else None,
    )
