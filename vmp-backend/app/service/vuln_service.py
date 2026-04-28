"""漏洞业务逻辑层"""
import hashlib
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional, Tuple

from sqlalchemy import Select, select, func, or_, and_, desc, asc
from sqlalchemy.ext.asyncio import AsyncSession
from structlog import get_logger

from app.core.exceptions import BizError, ErrorCode
from app.model.vulnerability import Vulnerability, STATUS_TRANSITIONS
from app.model.audit_log import AuditLog
from app.model.enums import VulnStatus
from app.schema.vuln import (
    VulnCreateRequest,
    VulnQuickCreateRequest,
    VulnUpdateRequest,
    VulnFilterParams,
)

logger = get_logger()


def _compute_fingerprint(
    asset_ip: Optional[str],
    vuln_type: Optional[str],
    asset_path: Optional[str],
    title: str,
) -> str:
    """计算去重指纹 SHA256。"""
    raw = "|".join([asset_ip or "", vuln_type or "", asset_path or "", title])
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()


def _severity_to_priority(severity: str) -> str:
    """根据 severity 推算 priority（如果没有显式指定）。"""
    mapping = {
        "critical": "critical",
        "high": "high",
        "medium": "medium",
        "low": "low",
        "info": "info",
    }
    return mapping.get(severity, "medium")


async def create_vuln(
    db: AsyncSession,
    data: VulnCreateRequest,
    reporter_id: Optional[str] = None,
) -> Vulnerability:
    """创建漏洞（标准录入）。"""
    priority = data.priority or _severity_to_priority(data.severity)
    fingerprint = _compute_fingerprint(data.asset_ip, data.vuln_type, data.asset_path, data.title)

    # 去重检查
    existing = await db.execute(
        select(Vulnerability).where(Vulnerability.fingerprint == fingerprint)
    )
    if existing.scalar_one_or_none():
        raise BizError(ErrorCode.VULN_DUPLICATE, "该漏洞已存在（指纹重复）")

    now = datetime.now(timezone.utc)
    vuln = Vulnerability(
        source=data.source,
        title=data.title,
        description=data.description,
        vuln_type=data.vuln_type,
        cve_id=data.cve_id,
        cwe_id=data.cwe_id,
        cvss_score=data.cvss_score,
        cvss_vector=data.cvss_vector,
        business_impact=data.business_impact,
        priority=priority,
        severity=data.severity,
        asset_ip=data.asset_ip,
        asset_domain=data.asset_domain,
        asset_port=data.asset_port,
        asset_path=data.asset_path,
        poc=data.poc,
        solution=data.solution,
        references=data.references,
        tags=data.tags,
        fingerprint=fingerprint,
        status=VulnStatus.OPEN.value,
        reporter_id=reporter_id,
        discovered_at=data.discovered_at or now,
        reported_at=now,
    )
    db.add(vuln)
    await db.flush()

    # 审计日志
    _add_audit_log(
        db, vuln_id=vuln.id, action="create",
        new_value=vuln.to_dict(),
        operator_id=reporter_id,
    )
    await db.flush()

    # 飞书告警通知（Critical/High 等级）
    try:
        from app.service.feishu_notify import notify_new_vuln
        notify_new_vuln(vuln)
    except Exception as e:
        logger.warning("feishu_notify_error_on_create", error=str(e))

    return vuln


async def create_vuln_quick(
    db: AsyncSession,
    data: VulnQuickCreateRequest,
    reporter_id: Optional[str] = None,
) -> Vulnerability:
    """快速录入漏洞。"""
    request = VulnCreateRequest(
        title=data.title,
        severity=data.severity,
        asset_ip=data.asset_ip,
        source="manual",
    )
    return await create_vuln(db, request, reporter_id)


async def check_duplicate(fingerprint: str, db: AsyncSession) -> Optional[Vulnerability]:
    """检查指纹是否重复。"""
    result = await db.execute(
        select(Vulnerability).where(Vulnerability.fingerprint == fingerprint)
    )
    return result.scalar_one_or_none()


async def get_vuln_by_id(db: AsyncSession, vuln_id: str) -> Vulnerability:
    """获取漏洞详情。"""
    import uuid
    result = await db.execute(
        select(Vulnerability).where(Vulnerability.id == uuid.UUID(vuln_id))
    )
    vuln = result.scalar_one_or_none()
    if not vuln:
        raise BizError(ErrorCode.VULN_NOT_FOUND, "漏洞不存在")
    return vuln


async def list_vulns(
    db: AsyncSession,
    params: VulnFilterParams,
    page: int = 1,
    page_size: int = 20,
) -> Tuple[List[Vulnerability], int]:
    """漏洞列表查询（分页 + 多维度过滤）。"""
    query: Select = select(Vulnerability)
    count_query = select(func.count(Vulnerability.id))

    # 关键词搜索（标题/描述/CVE）
    if params.keyword:
        like_pattern = f"%{params.keyword}%"
        keyword_filter = or_(
            Vulnerability.title.ilike(like_pattern),
            Vulnerability.description.ilike(like_pattern),
            Vulnerability.cve_id.ilike(like_pattern),
            Vulnerability.vuln_type.ilike(like_pattern),
        )
        query = query.where(keyword_filter)
        count_query = count_query.where(keyword_filter)

    # 精确过滤
    filters = {
        "status": params.status,
        "severity": params.severity,
        "priority": params.priority,
        "source": params.source,
        "vuln_type": params.vuln_type,
        "asset_ip": params.asset_ip,
        "asset_domain": params.asset_domain,
        "assignee_id": params.assignee_id,
        "reporter_id": params.reporter_id,
    }
    for field, value in filters.items():
        if value is not None:
            col = getattr(Vulnerability, field)
            query = query.where(col == value)
            count_query = count_query.where(col == value)

    # 标签过滤
    if params.tag:
        query = query.where(Vulnerability.tags.any(params.tag))
        count_query = count_query.where(Vulnerability.tags.any(params.tag))

    # 布尔过滤
    if params.has_cve is True:
        query = query.where(Vulnerability.cve_id.isnot(None))
        count_query = count_query.where(Vulnerability.cve_id.isnot(None))
    elif params.has_cve is False:
        query = query.where(Vulnerability.cve_id.is_(None))
        count_query = count_query.where(Vulnerability.cve_id.is_(None))

    if params.has_poc is True:
        query = query.where(Vulnerability.poc.isnot(None))
        count_query = count_query.where(Vulnerability.poc.isnot(None))
    elif params.has_poc is False:
        query = query.where(Vulnerability.poc.is_(None))
        count_query = count_query.where(Vulnerability.poc.is_(None))

    # 时间范围
    if params.discovered_start:
        query = query.where(Vulnerability.discovered_at >= params.discovered_start)
        count_query = count_query.where(Vulnerability.discovered_at >= params.discovered_start)
    if params.discovered_end:
        query = query.where(Vulnerability.discovered_at <= params.discovered_end)
        count_query = count_query.where(Vulnerability.discovered_at <= params.discovered_end)

    # 排序
    sort_col = getattr(Vulnerability, params.sort_by, Vulnerability.created_at)
    order = desc if params.sort_order == "desc" else asc
    query = query.order_by(order(sort_col))

    # 计数
    total = (await db.execute(count_query)).scalar() or 0

    # 分页
    offset = (page - 1) * page_size
    query = query.offset(offset).limit(page_size)

    result = await db.execute(query)
    items = list(result.scalars().all())
    return items, total


async def update_vuln(
    db: AsyncSession,
    vuln: Vulnerability,
    data: VulnUpdateRequest,
    operator_id: Optional[str] = None,
) -> Vulnerability:
    """更新漏洞。"""
    old_dict = vuln.to_dict()

    update_fields = data.model_dump(exclude_unset=True)
    for field, value in update_fields.items():
        setattr(vuln, field, value)

    # 自动重算优先级（如果 severity 变化且没有显式指定 priority）
    if "severity" in update_fields and "priority" not in update_fields:
        vuln.priority = _severity_to_priority(vuln.severity)

    await db.flush()

    new_dict = vuln.to_dict()
    _add_audit_log(
        db, vuln_id=vuln.id, action="update",
        old_value=old_dict, new_value=new_dict,
        operator_id=operator_id,
    )
    await db.flush()
    return vuln


async def delete_vuln(
    db: AsyncSession,
    vuln: Vulnerability,
    operator_id: Optional[str] = None,
) -> None:
    """删除漏洞（仅 Admin）。"""
    _add_audit_log(
        db, vuln_id=vuln.id, action="delete",
        old_value=vuln.to_dict(),
        operator_id=operator_id,
    )
    await db.delete(vuln)
    await db.flush()


async def transition_vuln(
    db: AsyncSession,
    vuln: Vulnerability,
    target_status: str,
    remark: Optional[str] = None,
    operator_id: Optional[str] = None,
) -> Vulnerability:
    """状态流转。"""
    allowed = STATUS_TRANSITIONS.get(vuln.status, [])
    if target_status not in allowed:
        raise BizError(
            ErrorCode.VULN_INVALID_TRANSITION,
            f"非法状态转换: {vuln.status} → {target_status}，"
            f"允许的目标状态: {allowed}",
        )

    old_status = vuln.status
    vuln.status = target_status
    now = datetime.now(timezone.utc)

    # 自动设置时间戳
    if target_status == VulnStatus.IN_PROGRESS.value and vuln.assigned_at is None:
        vuln.assigned_at = now
    elif target_status == VulnStatus.PENDING_VERIFY.value:
        pass  # 等验证通过后再设 fixed_at
    elif target_status == VulnStatus.FIXED.value:
        vuln.fixed_at = now
        vuln.verified_at = now

    await db.flush()

    _add_audit_log(
        db, vuln_id=vuln.id, action="transition",
        old_value={"status": old_status},
        new_value={"status": target_status},
        operator_id=operator_id,
        remark=remark,
    )
    await db.flush()
    return vuln


async def batch_assign(
    db: AsyncSession,
    vuln_ids: List[str],
    assignee_id: str,
    operator_id: Optional[str] = None,
) -> Tuple[int, List[str]]:
    """批量指派。"""
    import uuid
    success_count = 0
    failed_ids = []
    now = datetime.now(timezone.utc)

    for vid in vuln_ids:
        try:
            vuln = await get_vuln_by_id(db, vid)
            old_assignee = vuln.assignee_id
            vuln.assignee_id = assignee_id
            vuln.assigned_at = now

            if vuln.status == VulnStatus.OPEN.value:
                vuln.status = VulnStatus.IN_PROGRESS.value

            await db.flush()
            _add_audit_log(
                db, vuln_id=vuln.id, action="assign",
                old_value={"assignee_id": old_assignee},
                new_value={"assignee_id": assignee_id},
                operator_id=operator_id,
            )
            success_count += 1
        except BizError:
            failed_ids.append(vid)

    await db.flush()

    # 飞书分配通知
    if success_count > 0:
        try:
            from app.service.feishu_notify import notify_vuln_assigned
            # 重新查询已分配的漏洞发送通知
            import uuid as _uuid
            for vid in vuln_ids:
                if vid in failed_ids:
                    continue
                vuln = await get_vuln_by_id(db, vid)
                if vuln.assignee_id:
                    notify_vuln_assigned(vuln, assigner_name=operator_id or "系统")
        except Exception as e:
            logger.warning("feishu_notify_error_on_batch_assign", error=str(e))

    return success_count, failed_ids


async def batch_close(
    db: AsyncSession,
    vuln_ids: List[str],
    reason: str,
    close_as: str = "fixed",
    operator_id: Optional[str] = None,
) -> Tuple[int, List[str]]:
    """批量关闭漏洞。"""
    import uuid
    success_count = 0
    failed_ids = []
    target_status = close_as if close_as in ("false_positive", "accepted_risk") else "fixed"
    now = datetime.now(timezone.utc)

    for vid in vuln_ids:
        try:
            vuln = await get_vuln_by_id(db, vid)
            old_status = vuln.status
            vuln.status = target_status

            if target_status == "fixed":
                vuln.fixed_at = now
                vuln.verified_at = now

            await db.flush()
            _add_audit_log(
                db, vuln_id=vuln.id, action="batch_close",
                old_value={"status": old_status},
                new_value={"status": target_status, "reason": reason},
                operator_id=operator_id,
                remark=reason,
            )
            success_count += 1
        except BizError:
            failed_ids.append(vid)

    await db.flush()
    return success_count, failed_ids


def _add_audit_log(
    db: AsyncSession,
    *,
    vuln_id,
    action: str,
    old_value: Optional[Dict] = None,
    new_value: Optional[Dict] = None,
    operator_id: Optional[str] = None,
    operator_name: Optional[str] = None,
    remark: Optional[str] = None,
) -> AuditLog:
    """添加审计日志。"""
    log = AuditLog(
        vuln_id=vuln_id,
        action=action,
        old_value=old_value,
        new_value=new_value,
        operator_id=operator_id,
        operator_name=operator_name,
        remark=remark,
    )
    db.add(log)
    return log
