"""漏洞相关 Schema"""
from datetime import datetime
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field


# ── 漏洞创建 ───────────────────────────────────────────────

class VulnCreateRequest(BaseModel):
    """标准漏洞录入"""
    title: str = Field(..., min_length=1, max_length=512, description="漏洞标题")
    description: Optional[str] = Field(None, description="详细描述")
    vuln_type: Optional[str] = Field(None, max_length=128, description="漏洞类型")
    cve_id: Optional[str] = Field(None, max_length=32, description="CVE 编号")
    cwe_id: Optional[str] = Field(None, max_length=32, description="CWE 编号")
    cvss_score: Optional[float] = Field(None, ge=0, le=10, description="CVSS 3.1 评分")
    cvss_vector: Optional[str] = Field(None, max_length=256, description="CVSS 向量")
    severity: str = Field("medium", description="严重程度")
    priority: Optional[str] = Field(None, description="优先级")
    business_impact: int = Field(3, ge=1, le=5, description="业务影响 1-5")

    # 资产信息
    asset_ip: Optional[str] = Field(None, max_length=45, description="受影响 IP")
    asset_domain: Optional[str] = Field(None, max_length=256, description="受影响域名")
    asset_port: Optional[int] = Field(None, description="受影响端口")
    asset_path: Optional[str] = Field(None, max_length=1024, description="受影响路径")

    # 详情
    poc: Optional[str] = Field(None, description="验证 PoC")
    solution: Optional[str] = Field(None, description="修复建议")
    references: Optional[List[str]] = Field(None, description="参考链接")
    tags: Optional[List[str]] = Field(None, description="标签")

    # 来源
    source: str = Field("manual", description="来源（manual/xray/pentest/...）")
    source_id: Optional[str] = Field(None, max_length=256, description="来源系统的原始 ID（扫描器同步时自动填入）")

    # 时间
    discovered_at: Optional[datetime] = Field(None, description="发现时间")


class VulnQuickCreateRequest(BaseModel):
    """快速录入（三字段极速入库）"""
    title: str = Field(..., min_length=1, max_length=512, description="漏洞标题")
    severity: str = Field("medium", description="严重程度")
    asset_ip: Optional[str] = Field(None, max_length=45, description="受影响 IP")


class VulnUpdateRequest(BaseModel):
    """漏洞更新（部分字段）"""
    title: Optional[str] = Field(None, min_length=1, max_length=512)
    description: Optional[str] = None
    vuln_type: Optional[str] = Field(None, max_length=128)
    cve_id: Optional[str] = Field(None, max_length=32)
    cwe_id: Optional[str] = Field(None, max_length=32)
    cvss_score: Optional[float] = Field(None, ge=0, le=10)
    cvss_vector: Optional[str] = Field(None, max_length=256)
    business_impact: Optional[int] = Field(None, ge=1, le=5)
    priority: Optional[str] = None
    severity: Optional[str] = None

    asset_id: Optional[str] = Field(None, description="关联资产 ID")
    asset_ip: Optional[str] = Field(None, max_length=45)
    asset_domain: Optional[str] = Field(None, max_length=256)
    asset_port: Optional[int] = None
    asset_path: Optional[str] = Field(None, max_length=1024)

    poc: Optional[str] = None
    solution: Optional[str] = None
    references: Optional[List[str]] = None
    tags: Optional[List[str]] = None

    assignee_id: Optional[str] = Field(None, description="指派修复人")
    deadline: Optional[datetime] = Field(None, description="SLA 截止时间")


class VulnTransitionRequest(BaseModel):
    """状态流转"""
    target_status: str = Field(..., description="目标状态")
    remark: Optional[str] = Field(None, description="备注/原因说明")


class VulnBatchAssignRequest(BaseModel):
    """批量指派"""
    vuln_ids: List[str] = Field(..., min_length=1, description="漏洞 ID 列表")
    assignee_id: str = Field(..., description="指派修复人 ID")


class VulnBatchCloseRequest(BaseModel):
    """批量关闭"""
    vuln_ids: List[str] = Field(..., min_length=1, description="漏洞 ID 列表")
    reason: str = Field(..., min_length=1, description="关闭原因")
    close_as: str = Field("fixed", description="关闭方式: fixed/false_positive")


# ── 查询参数 ────────────────────────────────────────────────

class VulnFilterParams(BaseModel):
    """漏洞列表过滤参数"""
    keyword: Optional[str] = Field(None, description="搜索关键词（标题/描述/CVE）")
    status: Optional[str] = Field(None, description="状态过滤")
    severity: Optional[str] = Field(None, description="严重程度过滤")
    priority: Optional[str] = Field(None, description="优先级过滤")
    source: Optional[str] = Field(None, description="来源过滤")
    vuln_type: Optional[str] = Field(None, description="漏洞类型过滤")
    asset_ip: Optional[str] = Field(None, description="资产 IP 过滤")
    asset_domain: Optional[str] = Field(None, description="资产域名过滤")
    assignee_id: Optional[str] = Field(None, description="责任人过滤")
    reporter_id: Optional[str] = Field(None, description="报告人过滤")
    tag: Optional[str] = Field(None, description="标签过滤")
    has_cve: Optional[bool] = Field(None, description="是否有 CVE")
    has_poc: Optional[bool] = Field(None, description="是否有 PoC")
    discovered_start: Optional[datetime] = Field(None, description="发现时间起始")
    discovered_end: Optional[datetime] = Field(None, description="发现时间结束")
    sort_by: str = Field("created_at", description="排序字段")
    sort_order: str = Field("desc", description="排序方向: asc/desc")


# ── 响应 ──────────────────────────────────────────────────

class VulnResponse(BaseModel):
    """漏洞响应"""
    id: str
    source: str
    source_id: Optional[str] = None
    fingerprint: str
    title: str
    description: Optional[str] = None
    vuln_type: Optional[str] = None
    cve_id: Optional[str] = None
    cwe_id: Optional[str] = None
    cvss_score: Optional[float] = None
    cvss_vector: Optional[str] = None
    business_impact: int = 3
    priority: str = "medium"
    severity: str = "medium"
    asset_id: Optional[str] = None
    asset_ip: Optional[str] = None
    asset_domain: Optional[str] = None
    asset_port: Optional[int] = None
    asset_path: Optional[str] = None
    poc: Optional[str] = None
    solution: Optional[str] = None
    references: Optional[List[str]] = None
    tags: Optional[List[str]] = None
    status: str = "open"
    discovered_at: Optional[str] = None
    reported_at: Optional[str] = None
    assigned_at: Optional[str] = None
    deadline: Optional[str] = None
    fixed_at: Optional[str] = None
    verified_at: Optional[str] = None
    assignee_id: Optional[str] = None
    reporter_id: Optional[str] = None
    feishu_ticket_id: Optional[str] = None
    feishu_doc_url: Optional[str] = None
    created_at: Optional[str] = None
    updated_at: Optional[str] = None
