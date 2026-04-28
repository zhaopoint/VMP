"""Webhook 接收端点

接收外部扫描器的实时推送（无需 JWT 认证，使用签名验证）。
"""
from typing import Dict

from fastapi import APIRouter, Depends, Request, Response
from sqlalchemy.ext.asyncio import AsyncSession
from structlog import get_logger

from app.core.database import get_db
from app.model.sync_log import SyncLog
from app.service import scanner_service
from app.schema.scanner import SyncStatsResponse
from app.core.exceptions import BizError, ErrorCode

logger = get_logger()

router = APIRouter(tags=["webhook"])


@router.post(
    "/webhook/xray",
    response_model=SyncStatsResponse,
    summary="接收长亭洞态 X Webhook 推送",
)
async def xray_webhook(
    request: Request,
    db: AsyncSession = Depends(get_db),
):
    """
    接收 xray Webhook 推送的漏洞数据。

    - 支持 HMAC-SHA256 签名验证（如果配置了 webhook_secret）
    - 自动归一化、去重、入库
    - 记录同步日志
    """
    body = await request.body()
    content_type = request.headers.get("content-type", "")

    # 尝试解析 JSON
    try:
        import json
        payload = json.loads(body)
    except json.JSONDecodeError:
        return Response(content="Invalid JSON", status_code=400)

    # 签名验证
    signature = request.headers.get("x-xray-signature", "") or ""
    if signature:
        # 查找 xray 扫描器配置获取密钥
        from app.model.scanner import ScannerConfig
        from sqlalchemy import select
        result = await db.execute(
            select(ScannerConfig).where(
                ScannerConfig.scanner_type == "xray",
                ScannerConfig.enabled == True,  # noqa: E712
            )
        )
        scanner = result.scalars().first()

        if scanner and scanner.webhook_secret:
            from app.adapter.xray import XrayAdapter
            config = scanner_service._scanner_to_config(scanner)
            adapter = XrayAdapter(config)
            if not adapter.verify_webhook_signature(body, signature):
                logger.warning("xray_webhook_invalid_signature")
                return Response(content="Invalid signature", status_code=403)

    # 处理 webhook 数据
    try:
        stats = await scanner_service.handle_webhook(
            db=db,
            scanner_type="xray",
            payload=payload,
        )
        await db.commit()
        return stats
    except BizError as e:
        await db.rollback()
        logger.error("webhook_biz_error", error=e.message)
        return Response(content=e.message, status_code=e.status_code)
    except Exception as e:
        await db.rollback()
        logger.exception("webhook_unexpected_error", error=str(e))
        return Response(content="Internal Server Error", status_code=500)


@router.get(
    "/webhook/health",
    summary="Webhook 健康检查",
)
async def webhook_health():
    """用于外部系统检测 Webhook 端点是否可用。"""
    return {"status": "ok", "message": "Webhook endpoint is alive"}
