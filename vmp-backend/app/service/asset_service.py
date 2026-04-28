"""资产业务逻辑层"""
from typing import List, Optional, Tuple

from sqlalchemy import select, func, or_, desc, asc, String, cast
from sqlalchemy.ext.asyncio import AsyncSession
from structlog import get_logger

from app.core.exceptions import BizError, ErrorCode
from app.model.asset import Asset
from app.model.vulnerability import Vulnerability
from app.schema.asset import AssetCreateRequest, AssetUpdateRequest, AssetFilterParams

logger = get_logger()


async def create_asset(db: AsyncSession, data: AssetCreateRequest) -> Asset:
    """创建资产。"""
    asset = Asset(**data.model_dump())
    db.add(asset)
    await db.flush()
    return asset


async def get_asset_by_id(db: AsyncSession, asset_id: str) -> Asset:
    """获取资产详情。"""
    import uuid
    result = await db.execute(
        select(Asset).where(Asset.id == uuid.UUID(asset_id))
    )
    asset = result.scalar_one_or_none()
    if not asset:
        raise BizError(ErrorCode.ASSET_NOT_FOUND, "资产不存在")
    return asset


async def list_assets(
    db: AsyncSession,
    params: AssetFilterParams,
    page: int = 1,
    page_size: int = 20,
) -> Tuple[List[dict], int]:
    """资产列表查询。"""
    query = select(Asset)
    count_query = select(func.count(Asset.id))

    # 关键词搜索
    if params.keyword:
        like_pattern = f"%{params.keyword}%"
        keyword_filter = or_(
            Asset.ip.ilike(like_pattern),
            Asset.domain.ilike(like_pattern),
            Asset.hostname.ilike(like_pattern),
        )
        query = query.where(keyword_filter)
        count_query = count_query.where(keyword_filter)

    # 精确过滤
    if params.team:
        query = query.where(Asset.team == params.team)
        count_query = count_query.where(Asset.team == params.team)
    if params.importance:
        query = query.where(Asset.importance == params.importance)
        count_query = count_query.where(Asset.importance == params.importance)
    if params.is_active is not None:
        query = query.where(Asset.is_active == params.is_active)
        count_query = count_query.where(Asset.is_active == params.is_active)

    # 是否有漏洞
    if params.has_vulns is True:
        query = query.where(
            select(func.count(Vulnerability.id))
            .where(Vulnerability.asset_id == Asset.id)
            .correlate(Asset)
            .exists()
        )
        count_query = count_query.where(
            select(func.count(Vulnerability.id))
            .where(Vulnerability.asset_id == Asset.id)
            .correlate(Asset)
            .exists()
        )
    elif params.has_vulns is False:
        query = query.where(
            ~select(func.count(Vulnerability.id))
            .where(Vulnerability.asset_id == Asset.id)
            .correlate(Asset)
            .exists()
        )
        count_query = count_query.where(
            ~select(func.count(Vulnerability.id))
            .where(Vulnerability.asset_id == Asset.id)
            .correlate(Asset)
            .exists()
        )

    # 排序
    sort_col = getattr(Asset, params.sort_by, Asset.created_at)
    order = desc if params.sort_order == "desc" else asc
    query = query.order_by(order(sort_col))

    total = (await db.execute(count_query)).scalar() or 0
    offset = (page - 1) * page_size
    query = query.offset(offset).limit(page_size)

    result = await db.execute(query)
    assets = result.scalars().all()

    # 附带漏洞数量
    items = []
    for asset in assets:
        vuln_count_result = await db.execute(
            select(func.count(Vulnerability.id)).where(
                Vulnerability.asset_id == asset.id
            )
        )
        vuln_count = vuln_count_result.scalar() or 0
        item = _asset_to_dict(asset)
        item["vuln_count"] = vuln_count
        items.append(item)

    return items, total


async def update_asset(
    db: AsyncSession,
    asset: Asset,
    data: AssetUpdateRequest,
) -> Asset:
    """更新资产。"""
    update_fields = data.model_dump(exclude_unset=True)
    for field, value in update_fields.items():
        setattr(asset, field, value)
    await db.flush()
    return asset


async def delete_asset(db: AsyncSession, asset: Asset) -> None:
    """删除资产。"""
    await db.delete(asset)
    await db.flush()


async def auto_link_asset_by_ip(db: AsyncSession, ip: str) -> Optional[Asset]:
    """根据 IP 自动匹配资产（用于漏洞入库时自动关联）。"""
    if not ip:
        return None
    result = await db.execute(
        select(Asset).where(Asset.ip == ip, Asset.is_active.is_(True)).limit(1)
    )
    return result.scalar_one_or_none()


def _asset_to_dict(asset: Asset) -> dict:
    """序列化资产。"""
    return {
        "id": str(asset.id),
        "ip": asset.ip,
        "domain": asset.domain,
        "hostname": asset.hostname,
        "port_list": asset.port_list,
        "os": asset.os,
        "protocol": asset.protocol,
        "team": asset.team,
        "owner": asset.owner,
        "owner_email": asset.owner_email,
        "importance": asset.importance,
        "tags": asset.tags,
        "description": asset.description,
        "is_active": asset.is_active,
        "created_at": asset.created_at.isoformat() if asset.created_at else None,
        "updated_at": asset.updated_at.isoformat() if asset.updated_at else None,
    }
