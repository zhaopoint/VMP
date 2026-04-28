"""漏洞统计业务逻辑层"""
from datetime import date, datetime, timedelta, timezone

from sqlalchemy import Select, select, func, case, text, and_, or_, desc
from sqlalchemy.ext.asyncio import AsyncSession
from structlog import get_logger

from app.schema.stats import (
    OverviewStats,
    TrendDayPoint,
    TrendStats,
    SeverityBucket,
    SeverityStats,
    SourceBucket,
    SourceStats,
    TopUnfixedVuln,
    TopUnfixedStats,
)
from app.model.vulnerability import Vulnerability
from app.model.enums import VulnSeverity, VulnStatus

logger = get_logger()

# 终态集合：已修复、误报、接受风险
_TERMINAL_STATUSES = {
    VulnStatus.FIXED.value,
    VulnStatus.FALSE_POSITIVE.value,
    VulnStatus.ACCEPTED_RISK.value,
}

# 未修复集合：open + in_progress + pending_verify
_OPEN_STATUSES = {
    VulnStatus.OPEN.value,
    VulnStatus.IN_PROGRESS.value,
    VulnStatus.PENDING_VERIFY.value,
}

# 所有严重等级
_ALL_SEVERITIES = ["critical", "high", "medium", "low", "info"]


async def get_overview(db: AsyncSession) -> OverviewStats:
    """
    Dashboard 概览数据：
    - 今日新增
    - 未修复总数
    - 修复率
    - SLA 达标率（简化版：deadline 未超期的修复数 / 修复总数）
    - 未修复 Critical / High 数
    - 漏洞总数
    """
    today_start = datetime.now(timezone.utc).replace(hour=0, minute=0, second=0, microsecond=0)

    # ── 今日新增 ──
    stmt_today = select(func.count()).select_from(Vulnerability).where(
        Vulnerability.created_at >= today_start
    )
    result = await db.execute(stmt_today)
    today_new: int = result.scalar_one()

    # ── 总数 ──
    stmt_total = select(func.count()).select_from(Vulnerability)
    result = await db.execute(stmt_total)
    total: int = result.scalar_one()

    # ── 未修复总数 ──
    stmt_open = select(func.count()).select_from(Vulnerability).where(
        Vulnerability.status.in_(_OPEN_STATUSES)
    )
    result = await db.execute(stmt_open)
    open_total: int = result.scalar_one()

    # ── 修复率：fixed / (fixed + false_positive + accepted_risk) ──
    stmt_fixed = select(func.count()).select_from(Vulnerability).where(
        Vulnerability.status == VulnStatus.FIXED.value
    )
    result = await db.execute(stmt_fixed)
    fixed_count: int = result.scalar_one()

    stmt_terminal = select(func.count()).select_from(Vulnerability).where(
        Vulnerability.status.in_(_TERMINAL_STATUSES)
    )
    result = await db.execute(stmt_terminal)
    terminal_count: int = result.scalar_one()

    fix_rate = round((fixed_count / terminal_count * 100) if terminal_count > 0 else 0.0, 1)

    # ── SLA 达标率：有 deadline 且在 deadline 前修复的 / 有 deadline 的修复总数 ──
    # 简化：已修复且 deadline 不为空 且 fixed_at <= deadline
    stmt_sla_ok = select(func.count()).select_from(Vulnerability).where(
        and_(
            Vulnerability.status == VulnStatus.FIXED.value,
            Vulnerability.deadline.isnot(None),
            Vulnerability.fixed_at <= Vulnerability.deadline,
        )
    )
    result = await db.execute(stmt_sla_ok)
    sla_ok: int = result.scalar_one()

    stmt_sla_total = select(func.count()).select_from(Vulnerability).where(
        and_(
            Vulnerability.status == VulnStatus.FIXED.value,
            Vulnerability.deadline.isnot(None),
        )
    )
    result = await db.execute(stmt_sla_total)
    sla_total: int = result.scalar_one()

    sla_compliance_rate = round((sla_ok / sla_total * 100) if sla_total > 0 else 100.0, 1)

    # ── 未修复 Critical / High ──
    stmt_crit = select(func.count()).select_from(Vulnerability).where(
        and_(
            Vulnerability.status.in_(_OPEN_STATUSES),
            Vulnerability.severity == VulnSeverity.CRITICAL.value,
        )
    )
    result = await db.execute(stmt_crit)
    critical_open: int = result.scalar_one()

    stmt_high = select(func.count()).select_from(Vulnerability).where(
        and_(
            Vulnerability.status.in_(_OPEN_STATUSES),
            Vulnerability.severity == VulnSeverity.HIGH.value,
        )
    )
    result = await db.execute(stmt_high)
    high_open: int = result.scalar_one()

    return OverviewStats(
        today_new=today_new,
        open_total=open_total,
        fix_rate=fix_rate,
        sla_compliance_rate=sla_compliance_rate,
        critical_open=critical_open,
        high_open=high_open,
        total=total,
    )


async def get_trend(db: AsyncSession, days: int = 30) -> TrendStats:
    """
    漏洞趋势：最近 N 天每日新增和修复数量。
    使用 PostgreSQL DATE() 函数按天分组。
    """
    days = max(1, min(days, 90))
    start_date = date.today() - timedelta(days=days - 1)

    # 每日新增
    stmt_new = (
        select(
            func.date(Vulnerability.created_at).label("day"),
            func.count().label("cnt"),
        )
        .where(
            and_(
                Vulnerability.created_at.isnot(None),
                func.date(Vulnerability.created_at) >= start_date,
            )
        )
        .group_by(text("day"))
        .order_by(text("day"))
    )
    result = await db.execute(stmt_new)
    new_map: dict[date, int] = {row.day: row.cnt for row in result.all()}

    # 每日修复（fixed_at 不为空）
    stmt_fixed = (
        select(
            func.date(Vulnerability.fixed_at).label("day"),
            func.count().label("cnt"),
        )
        .where(
            and_(
                Vulnerability.fixed_at.isnot(None),
                func.date(Vulnerability.fixed_at) >= start_date,
            )
        )
        .group_by(text("day"))
        .order_by(text("day"))
    )
    result = await db.execute(stmt_fixed)
    fixed_map: dict[date, int] = {row.day: row.cnt for row in result.all()}

    # 组装完整时间线
    points: list[TrendDayPoint] = []
    for i in range(days):
        d = start_date + timedelta(days=i)
        points.append(
            TrendDayPoint(
                date=d,
                new_count=new_map.get(d, 0),
                fixed_count=fixed_map.get(d, 0),
            )
        )

    return TrendStats(days=days, points=points)


async def get_by_severity(db: AsyncSession) -> SeverityStats:
    """按严重等级分布统计。"""
    buckets: list[SeverityBucket] = []

    for sev in _ALL_SEVERITIES:
        # 总数
        stmt_total = select(func.count()).select_from(Vulnerability).where(
            Vulnerability.severity == sev
        )
        result = await db.execute(stmt_total)
        total: int = result.scalar_one()

        # 未修复数
        stmt_open = select(func.count()).select_from(Vulnerability).where(
            and_(
                Vulnerability.severity == sev,
                Vulnerability.status.in_(_OPEN_STATUSES),
            )
        )
        result = await db.execute(stmt_open)
        open_count: int = result.scalar_one()

        buckets.append(SeverityBucket(severity=sev, total=total, open_count=open_count))

    return SeverityStats(distribution=buckets)


async def get_by_source(db: AsyncSession) -> SourceStats:
    """按来源分布统计。"""
    buckets: list[SourceBucket] = []

    # 先查出实际存在的来源
    stmt_sources = (
        select(Vulnerability.source, func.count().label("cnt"))
        .group_by(Vulnerability.source)
        .order_by(desc(text("cnt")))
    )
    result = await db.execute(stmt_sources)
    existing_sources = [row.source for row in result.all()]

    for src in existing_sources:
        # 总数
        stmt_total = select(func.count()).select_from(Vulnerability).where(
            Vulnerability.source == src
        )
        result = await db.execute(stmt_total)
        total: int = result.scalar_one()

        # 未修复数
        stmt_open = select(func.count()).select_from(Vulnerability).where(
            and_(
                Vulnerability.source == src,
                Vulnerability.status.in_(_OPEN_STATUSES),
            )
        )
        result = await db.execute(stmt_open)
        open_count: int = result.scalar_one()

        buckets.append(SourceBucket(source=src, total=total, open_count=open_count))

    return SourceStats(distribution=buckets)


async def get_top_unfixed(
    db: AsyncSession,
    limit: int = 10,
) -> TopUnfixedStats:
    """Top N 未修复漏洞（按严重程度 + 发现时间排序）。"""
    limit = max(1, min(limit, 50))

    # 严重程度排序权重
    severity_order = case(
        (Vulnerability.severity == "critical", 1),
        (Vulnerability.severity == "high", 2),
        (Vulnerability.severity == "medium", 3),
        (Vulnerability.severity == "low", 4),
        else_=5,
    )

    stmt = (
        select(Vulnerability)
        .where(Vulnerability.status.in_(_OPEN_STATUSES))
        .order_by(severity_order, Vulnerability.discovered_at.asc().nullslast())
        .limit(limit)
    )
    result = await db.execute(stmt)
    vulns = result.scalars().all()

    now = datetime.now(timezone.utc)

    items: list[TopUnfixedVuln] = []
    for v in vulns:
        days_open = 0
        if v.discovered_at:
            delta = now - v.discovered_at.replace(tzinfo=timezone.utc) if v.discovered_at.tzinfo is None else now - v.discovered_at
            days_open = delta.days

        items.append(
            TopUnfixedVuln(
                id=str(v.id),
                title=v.title,
                severity=v.severity,
                asset_ip=v.asset_ip,
                asset_domain=v.asset_domain,
                vuln_type=v.vuln_type,
                status=v.status,
                discovered_at=v.discovered_at,
                days_open=days_open,
            )
        )

    # 符合条件的总数
    stmt_count = select(func.count()).select_from(Vulnerability).where(
        Vulnerability.status.in_(_OPEN_STATUSES)
    )
    result = await db.execute(stmt_count)
    total: int = result.scalar_one()

    return TopUnfixedStats(total=total, items=items)
