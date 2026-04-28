"""统计相关 Schema"""
from datetime import date, datetime
from typing import Optional

from pydantic import BaseModel, Field


# ── 概览 ─────────────────────────────────────────────────

class OverviewStats(BaseModel):
    """Dashboard 概览统计"""
    today_new: int = Field(description="今日新增漏洞数")
    open_total: int = Field(description="未修复（open + in_progress + pending_verify）总数")
    fix_rate: float = Field(description="修复率（fixed / 全部已终结），百分比 0-100")
    sla_compliance_rate: float = Field(description="SLA 达标率，百分比 0-100")
    critical_open: int = Field(description="未修复 Critical 漏洞数")
    high_open: int = Field(description="未修复 High 漏洞数")
    total: int = Field(description="漏洞总数")


# ── 趋势 ─────────────────────────────────────────────────

class TrendDayPoint(BaseModel):
    """单日趋势数据点"""
    date: date = Field(description="日期")
    new_count: int = Field(description="当日新增")
    fixed_count: int = Field(description="当日修复")


class TrendStats(BaseModel):
    """漏洞趋势（30天）"""
    days: int = Field(description="天数")
    points: list[TrendDayPoint] = Field(description="每日数据点")


# ── 按等级分布 ───────────────────────────────────────────

class SeverityBucket(BaseModel):
    """单个等级统计"""
    severity: str = Field(description="等级: critical/high/medium/low/info")
    total: int = Field(description="总数")
    open_count: int = Field(description="未修复数")


class SeverityStats(BaseModel):
    """按等级分布"""
    distribution: list[SeverityBucket] = Field(description="各等级分布")


# ── 按来源分布 ───────────────────────────────────────────

class SourceBucket(BaseModel):
    """单个来源统计"""
    source: str = Field(description="来源: xray/manual/pentest")
    total: int = Field(description="总数")
    open_count: int = Field(description="未修复数")


class SourceStats(BaseModel):
    """按来源分布"""
    distribution: list[SourceBucket] = Field(description="各来源分布")


# ── Top 未修复 ───────────────────────────────────────────

class TopUnfixedVuln(BaseModel):
    """Top 未修复漏洞条目"""
    id: str
    title: str
    severity: str
    asset_ip: Optional[str] = None
    asset_domain: Optional[str] = None
    vuln_type: Optional[str] = None
    status: str
    discovered_at: Optional[datetime] = None
    days_open: int = Field(description="已开放天数")


class TopUnfixedStats(BaseModel):
    """Top 未修复漏洞列表"""
    total: int = Field(description="符合条件的总数")
    items: list[TopUnfixedVuln] = Field(description="Top 列表")
