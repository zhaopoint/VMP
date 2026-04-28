"""漏洞管理 API"""
import uuid
from typing import List, Optional

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.deps import get_current_user, require_roles
from app.core.database import get_db
from app.core.exceptions import BizError, ErrorCode
from app.model.enums import UserRole
from app.schema.common import PaginationResponse, BulkResponse
from app.schema.vuln import (
    VulnCreateRequest,
    VulnQuickCreateRequest,
    VulnUpdateRequest,
    VulnTransitionRequest,
    VulnBatchAssignRequest,
    VulnBatchCloseRequest,
    VulnFilterParams,
    VulnResponse,
)
from app.service import vuln_service

router = APIRouter(prefix="/vulns", tags=["漏洞管理"])


@router.post("", response_model=VulnResponse, summary="创建漏洞（标准录入）")
async def create_vuln(
    data: VulnCreateRequest,
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    vuln = await vuln_service.create_vuln(
        db, data, reporter_id=current_user.get("sub"),
    )
    return vuln.to_dict()


@router.post("/quick", response_model=VulnResponse, summary="快速录入漏洞")
async def create_vuln_quick(
    data: VulnQuickCreateRequest,
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    vuln = await vuln_service.create_vuln_quick(
        db, data, reporter_id=current_user.get("sub"),
    )
    return vuln.to_dict()


@router.get("/check-duplicate", summary="录入前重复检测")
async def check_duplicate(
    title: str = Query(..., description="漏洞标题"),
    asset_ip: Optional[str] = Query(None, description="资产 IP"),
    vuln_type: Optional[str] = Query(None, description="漏洞类型"),
    asset_path: Optional[str] = Query(None, description="资产路径"),
    db: AsyncSession = Depends(get_db),
    _current_user: dict = Depends(get_current_user),  # P6: 已登录才可查询，防止信息泄露
):
    from app.service.vuln_service import _compute_fingerprint
    fingerprint = _compute_fingerprint(asset_ip, vuln_type, asset_path, title)
    existing = await vuln_service.check_duplicate(fingerprint, db)
    if existing:
        return {"duplicate": True, "existing": existing.to_dict()}
    return {"duplicate": False, "existing": None}


# ── 批量操作路由（注册在 /{vuln_id} 之前，防止被动态参数遮蔽）──────
# P11: /batch/* 必须在 /{vuln_id} 之前注册

@router.post("/batch/assign", response_model=BulkResponse, summary="批量指派")
async def batch_assign(
    data: VulnBatchAssignRequest,
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    success_count, failed_ids = await vuln_service.batch_assign(
        db, data.vuln_ids, data.assignee_id,
        operator_id=current_user.get("sub"),
    )
    return BulkResponse(
        success_count=success_count,
        fail_count=len(failed_ids),
        failed_ids=failed_ids,
    )


@router.post("/batch/close", response_model=BulkResponse, summary="批量关闭")
async def batch_close(
    data: VulnBatchCloseRequest,
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    success_count, failed_ids = await vuln_service.batch_close(
        db, data.vuln_ids, data.reason,
        close_as=data.close_as, operator_id=current_user.get("sub"),
    )
    return BulkResponse(
        success_count=success_count,
        fail_count=len(failed_ids),
        failed_ids=failed_ids,
    )


# ── 列表查询 ─────────────────────────────────────────────────

@router.get("", response_model=PaginationResponse, summary="漏洞列表查询")
async def list_vulns(
    page: int = Query(1, ge=1, description="页码"),
    page_size: int = Query(20, ge=1, le=100, description="每页数量"),
    keyword: Optional[str] = Query(None, description="关键词搜索"),
    status: Optional[str] = Query(None, description="状态过滤"),
    severity: Optional[str] = Query(None, description="严重程度过滤"),
    priority: Optional[str] = Query(None, description="优先级过滤"),
    source: Optional[str] = Query(None, description="来源过滤"),
    vuln_type: Optional[str] = Query(None, description="漏洞类型过滤"),
    asset_ip: Optional[str] = Query(None, description="资产 IP"),
    asset_domain: Optional[str] = Query(None, description="资产域名"),
    assignee_id: Optional[str] = Query(None, description="责任人"),
    reporter_id: Optional[str] = Query(None, description="报告人"),
    tag: Optional[str] = Query(None, description="标签"),
    has_cve: Optional[bool] = Query(None, description="是否有 CVE"),
    has_poc: Optional[bool] = Query(None, description="是否有 PoC"),
    discovered_start: Optional[str] = Query(None, description="发现时间起始"),
    discovered_end: Optional[str] = Query(None, description="发现时间结束"),
    sort_by: str = Query("created_at", description="排序字段"),
    sort_order: str = Query("desc", description="排序方向"),
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    params = VulnFilterParams(
        keyword=keyword,
        status=status,
        severity=severity,
        priority=priority,
        source=source,
        vuln_type=vuln_type,
        asset_ip=asset_ip,
        asset_domain=asset_domain,
        assignee_id=assignee_id,
        reporter_id=reporter_id,
        tag=tag,
        has_cve=has_cve,
        has_poc=has_poc,
        sort_by=sort_by,
        sort_order=sort_order,
    )
    items, total = await vuln_service.list_vulns(db, params, page, page_size)
    return PaginationResponse.create(
        items=[v.to_dict() for v in items],
        total=total, page=page, page_size=page_size,
    )


# ── 单条操作（动态路由 /{vuln_id} 必须在固定路径之后）──────────

@router.get("/{vuln_id}", response_model=VulnResponse, summary="漏洞详情")
async def get_vuln(
    vuln_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    vuln = await vuln_service.get_vuln_by_id(db, vuln_id)
    return vuln.to_dict()


@router.patch("/{vuln_id}", response_model=VulnResponse, summary="更新漏洞")
async def update_vuln(
    vuln_id: str,
    data: VulnUpdateRequest,
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    vuln = await vuln_service.get_vuln_by_id(db, vuln_id)
    updated = await vuln_service.update_vuln(
        db, vuln, data, operator_id=current_user.get("sub"),
    )
    return updated.to_dict()


@router.delete("/{vuln_id}", summary="删除漏洞（仅 Admin）")
async def delete_vuln(
    vuln_id: str,
    db: AsyncSession = Depends(get_db),
    _current_user: dict = Depends(require_roles(UserRole.ADMIN)),
):
    vuln = await vuln_service.get_vuln_by_id(db, vuln_id)
    await vuln_service.delete_vuln(
        db, vuln, operator_id=_current_user.get("sub"),
    )
    return {"success": True, "message": "漏洞已删除"}


@router.post("/{vuln_id}/transition", response_model=VulnResponse, summary="状态流转")
async def transition_vuln(
    vuln_id: str,
    data: VulnTransitionRequest,
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    vuln = await vuln_service.get_vuln_by_id(db, vuln_id)
    updated = await vuln_service.transition_vuln(
        db, vuln, data.target_status,
        remark=data.remark, operator_id=current_user.get("sub"),
    )
    return updated.to_dict()

