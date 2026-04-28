"""资产相关 Schema"""
from typing import List, Optional

from pydantic import BaseModel, Field


class AssetCreateRequest(BaseModel):
    """创建资产"""
    ip: Optional[str] = Field(None, max_length=45, description="IP 地址")
    domain: Optional[str] = Field(None, max_length=256, description="域名")
    hostname: Optional[str] = Field(None, max_length=256, description="主机名")
    port_list: Optional[List[int]] = Field(None, description="开放端口列表")
    os: Optional[str] = Field(None, max_length=128, description="操作系统")
    protocol: Optional[str] = Field(None, max_length=32, description="协议")
    team: Optional[str] = Field(None, max_length=256, description="归属团队")
    owner: Optional[str] = Field(None, max_length=128, description="业务负责人")
    owner_email: Optional[str] = Field(None, max_length=256, description="负责人邮箱")
    importance: int = Field(3, ge=1, le=5, description="重要性等级 1-5")
    tags: Optional[List[str]] = Field(None, description="标签")
    description: Optional[str] = Field(None, description="资产描述")


class AssetUpdateRequest(BaseModel):
    """更新资产"""
    ip: Optional[str] = Field(None, max_length=45)
    domain: Optional[str] = Field(None, max_length=256)
    hostname: Optional[str] = Field(None, max_length=256)
    port_list: Optional[List[int]] = None
    os: Optional[str] = Field(None, max_length=128)
    protocol: Optional[str] = Field(None, max_length=32)
    team: Optional[str] = Field(None, max_length=256)
    owner: Optional[str] = Field(None, max_length=128)
    owner_email: Optional[str] = Field(None, max_length=256)
    importance: Optional[int] = Field(None, ge=1, le=5)
    tags: Optional[List[str]] = None
    description: Optional[str] = None
    is_active: Optional[bool] = None


class AssetFilterParams(BaseModel):
    """资产列表过滤参数"""
    keyword: Optional[str] = Field(None, description="搜索关键词（IP/域名/主机名）")
    team: Optional[str] = Field(None, description="团队过滤")
    importance: Optional[int] = Field(None, description="重要性等级过滤")
    is_active: Optional[bool] = Field(None, description="是否活跃")
    has_vulns: Optional[bool] = Field(None, description="是否存在漏洞")
    sort_by: str = Field("created_at", description="排序字段")
    sort_order: str = Field("desc", description="排序方向")


class AssetResponse(BaseModel):
    """资产响应"""
    id: str
    ip: Optional[str] = None
    domain: Optional[str] = None
    hostname: Optional[str] = None
    port_list: Optional[List[int]] = None
    os: Optional[str] = None
    protocol: Optional[str] = None
    team: Optional[str] = None
    owner: Optional[str] = None
    owner_email: Optional[str] = None
    importance: int = 3
    tags: Optional[List[str]] = None
    description: Optional[str] = None
    is_active: bool = True
    vuln_count: int = 0
    created_at: Optional[str] = None
    updated_at: Optional[str] = None
