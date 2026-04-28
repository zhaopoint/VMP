"""统计 API"""
from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.deps import get_current_user, require_min_role
from app.core.database import get_db
from app.core.response import success_response
from app.model.enums import UserRole
from app.schema.stats import (
    OverviewStats,
    TrendStats,
    SeverityStats,
    SourceStats,
    TopUnfixedStats,
)
from app.service import stats_service

router = APIRouter(prefix="/stats", tags=["统计"])


@router.get("/overview", summary="Dashboard 概览统计")
async def get_overview(
    db: AsyncSession = Depends(get_db),
    _user: dict = Depends(get_current_user),
):
    """返回今日新增、未修复总数、修复率、SLA达标率等核心指标。"""
    data = await stats_service.get_overview(db)
    return success_response(data)


@router.get("/trend", summary="漏洞趋势（N天）")
async def get_trend(
    days: int = Query(default=30, ge=1, le=90, description="天数"),
    db: AsyncSession = Depends(get_db),
    _user: dict = Depends(get_current_user),
):
    """返回最近 N 天每日新增和修复数量。"""
    data = await stats_service.get_trend(db, days=days)
    return success_response(data)


@router.get("/by_severity", summary="按严重等级分布")
async def get_by_severity(
    db: AsyncSession = Depends(get_db),
    _user: dict = Depends(get_current_user),
):
    """返回按 critical/high/medium/low/info 等级分布。"""
    data = await stats_service.get_by_severity(db)
    return success_response(data)


@router.get("/by_source", summary="按来源分布")
async def get_by_source(
    db: AsyncSession = Depends(get_db),
    _user: dict = Depends(get_current_user),
):
    """返回按 xray/manual/pentest 等来源分布。"""
    data = await stats_service.get_by_source(db)
    return success_response(data)


@router.get("/top_unfixed", summary="Top N 未修复漏洞")
async def get_top_unfixed(
    limit: int = Query(default=10, ge=1, le=50, description="返回条数"),
    db: AsyncSession = Depends(get_db),
    _user: dict = Depends(get_current_user),
):
    """返回 Top N 未修复漏洞（按严重程度+发现时间排序）。"""
    data = await stats_service.get_top_unfixed(db, limit=limit)
    return success_response(data)
