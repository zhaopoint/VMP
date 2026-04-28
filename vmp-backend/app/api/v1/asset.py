"""资产管理 API"""
from typing import Optional

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.deps import get_current_user, require_roles
from app.core.database import get_db
from app.model.enums import UserRole
from app.schema.common import PaginationResponse
from app.schema.asset import (
    AssetCreateRequest,
    AssetUpdateRequest,
    AssetFilterParams,
    AssetResponse,
)
from app.service import asset_service

router = APIRouter(prefix="/assets", tags=["资产管理"])


@router.post("", response_model=AssetResponse, summary="创建资产")
async def create_asset(
    data: AssetCreateRequest,
    db: AsyncSession = Depends(get_db),
    _current_user: dict = Depends(require_roles(UserRole.ADMIN, UserRole.SECURITY_EXPERT)),
):
    asset = await asset_service.create_asset(db, data)
    return asset_service._asset_to_dict(asset)


@router.get("", response_model=PaginationResponse, summary="资产列表")
async def list_assets(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    keyword: Optional[str] = Query(None),
    team: Optional[str] = Query(None),
    importance: Optional[int] = Query(None),
    is_active: Optional[bool] = Query(None),
    has_vulns: Optional[bool] = Query(None),
    sort_by: str = Query("created_at"),
    sort_order: str = Query("desc"),
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    params = AssetFilterParams(
        keyword=keyword,
        team=team,
        importance=importance,
        is_active=is_active,
        has_vulns=has_vulns,
        sort_by=sort_by,
        sort_order=sort_order,
    )
    items, total = await asset_service.list_assets(db, params, page, page_size)
    return PaginationResponse.create(
        items=items, total=total, page=page, page_size=page_size,
    )


@router.get("/{asset_id}", response_model=AssetResponse, summary="资产详情")
async def get_asset(
    asset_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    asset = await asset_service.get_asset_by_id(db, asset_id)
    # 附带漏洞数量
    from sqlalchemy import select, func
    from app.model.vulnerability import Vulnerability
    vuln_count_result = await db.execute(
        select(func.count(Vulnerability.id)).where(
            Vulnerability.asset_id == asset.id
        )
    )
    result = asset_service._asset_to_dict(asset)
    result["vuln_count"] = vuln_count_result.scalar() or 0
    return result


@router.patch("/{asset_id}", response_model=AssetResponse, summary="更新资产")
async def update_asset(
    asset_id: str,
    data: AssetUpdateRequest,
    db: AsyncSession = Depends(get_db),
    _current_user: dict = Depends(require_roles(UserRole.ADMIN, UserRole.SECURITY_EXPERT)),
):
    asset = await asset_service.get_asset_by_id(db, asset_id)
    updated = await asset_service.update_asset(db, asset, data)
    return asset_service._asset_to_dict(updated)


@router.delete("/{asset_id}", summary="删除资产（仅 Admin）")
async def delete_asset(
    asset_id: str,
    db: AsyncSession = Depends(get_db),
    _current_user: dict = Depends(require_roles(UserRole.ADMIN)),
):
    asset = await asset_service.get_asset_by_id(db, asset_id)
    await asset_service.delete_asset(db, asset)
    return {"success": True, "message": "资产已删除"}
