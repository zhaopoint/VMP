"""扫描器相关 Schema"""
from datetime import datetime
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field


# ── 扫描器配置 ─────────────────────────────────────────────

class ScannerCreateRequest(BaseModel):
    """创建扫描器配置"""
    name: str = Field(..., min_length=1, max_length=128, description="扫描器名称")
    scanner_type: str = Field(..., description="扫描器类型: xray")
    base_url: str = Field(..., min_length=1, max_length=512, description="API 地址")
    api_token: str = Field(..., min_length=1, max_length=512, description="API Token")
    webhook_secret: Optional[str] = Field(None, max_length=256, description="Webhook 签名密钥")
    enabled: bool = Field(True, description="是否启用")
    extra_config: Optional[Dict[str, Any]] = Field(None, description="额外配置")
    remark: Optional[str] = Field(None, description="备注")


class ScannerUpdateRequest(BaseModel):
    """更新扫描器配置"""
    name: Optional[str] = Field(None, min_length=1, max_length=128)
    base_url: Optional[str] = Field(None, min_length=1, max_length=512)
    api_token: Optional[str] = Field(None, min_length=1, max_length=512)
    webhook_secret: Optional[str] = Field(None, max_length=256)
    enabled: Optional[bool] = None
    extra_config: Optional[Dict[str, Any]] = None
    remark: Optional[str] = None


class ScannerResponse(BaseModel):
    """扫描器配置响应"""
    id: str
    name: str
    scanner_type: str
    base_url: str
    enabled: bool
    last_sync_at: Optional[str] = None
    last_sync_status: Optional[str] = None
    remark: Optional[str] = None
    created_at: Optional[str] = None
    updated_at: Optional[str] = None


class ScannerDetailResponse(ScannerResponse):
    """扫描器详情响应（含同步日志）"""
    recent_sync_logs: Optional[List["SyncLogResponse"]] = None


class TestConnectionResponse(BaseModel):
    """连通性测试响应"""
    success: bool
    message: str
    latency_ms: int


# ── 同步日志 ────────────────────────────────────────────────

class SyncLogResponse(BaseModel):
    """同步日志响应"""
    id: str
    scanner_id: Optional[str] = None
    scanner_type: str
    sync_type: str
    status: str
    total_fetched: int
    total_created: int
    total_duplicate: int
    total_failed: int
    duration_ms: Optional[int] = None
    error_message: Optional[str] = None
    created_at: Optional[str] = None


class TriggerSyncResponse(BaseModel):
    """触发同步响应"""
    task_id: str
    message: str


# ── 同步结果统计 ────────────────────────────────────────────

class SyncStatsResponse(BaseModel):
    """同步统计响应"""
    total_fetched: int = 0
    total_created: int = 0
    total_duplicate: int = 0
    total_failed: int = 0
    duration_ms: int = 0
    errors: List[str] = Field(default_factory=list)


# 前向引用解析
ScannerDetailResponse.model_rebuild()
