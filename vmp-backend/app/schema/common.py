"""通用 Schema"""
from typing import Any, List, Optional
from pydantic import BaseModel, Field


class PaginationResponse(BaseModel):
    """分页响应包装"""
    items: List[Any]
    total: int
    page: int
    page_size: int
    pages: int = Field(description="总页数")

    @classmethod
    def create(cls, items: list, total: int, page: int, page_size: int):
        pages = (total + page_size - 1) // page_size if page_size > 0 else 0
        return cls(items=items, total=total, page=page, page_size=page_size, pages=pages)


class BulkResponse(BaseModel):
    """批量操作响应"""
    success_count: int = Field(description="成功数量")
    fail_count: int = Field(description="失败数量")
    failed_ids: List[str] = Field(default_factory=list, description="失败的 ID 列表")
    errors: List[str] = Field(default_factory=list, description="错误信息列表")
