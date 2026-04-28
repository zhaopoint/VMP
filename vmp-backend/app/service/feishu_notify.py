"""飞书告警推送服务

在漏洞创建、分配等事件时自动触发飞书消息推送。
通过 Celery 异步任务发送，避免阻塞主流程。
"""
from datetime import datetime, timezone
from typing import Optional

from structlog import get_logger

from app.model.vulnerability import Vulnerability
from app.core.config import settings

logger = get_logger()


def get_vuln_detail_url(vuln_id: str) -> str:
    """构建漏洞详情页 URL。"""
    # TODO: 根据实际部署域名配置
    base_url = "http://localhost:5173"
    return f"{base_url}/vulns/{vuln_id}"


def format_asset_info(vuln: Vulnerability) -> str:
    """格式化资产信息显示。"""
    parts = []
    if vuln.asset_ip:
        parts.append(vuln.asset_ip)
    if vuln.asset_domain:
        parts.append(vuln.asset_domain)
    if vuln.asset_port:
        if parts:
            parts[-1] = f"{parts[-1]}:{vuln.asset_port}"
    if vuln.asset_path and vuln.asset_path != "/":
        parts.append(vuln.asset_path)
    return " | ".join(parts) if parts else "未知"


def format_datetime(dt: Optional[datetime]) -> str:
    """格式化日期时间。"""
    if not dt:
        return "未知"
    if dt.tzinfo:
        dt = dt.astimezone(timezone.utc)
    return dt.strftime("%Y-%m-%d %H:%M UTC")


# ── Celery 异步推送任务 ──────────────────────────────────────

from app.tasks.celery_app import celery_app


@celery_app.task(
    name="feishu.send_vuln_alert",
    queue="feishu",
    bind=True,
    max_retries=3,
    default_retry_delay=30,
)
def send_vuln_alert_task(self, vuln_data: dict):
    """
    异步发送漏洞告警（Celery 任务）。

    vuln_data: 漏洞数据字典（从 to_dict() 获取）。
    """
    import asyncio
    try:
        asyncio.run(_async_send_vuln_alert(vuln_data))
    except Exception as exc:
        logger.error("feishu_alert_failed", vuln_id=vuln_data.get("id"), error=str(exc))
        raise self.retry(exc=exc)


@celery_app.task(
    name="feishu.send_assign_notification",
    queue="feishu",
    bind=True,
    max_retries=3,
    default_retry_delay=30,
)
def send_assign_notification_task(self, notification_data: dict):
    """异步发送漏洞分配通知。"""
    import asyncio
    try:
        asyncio.run(_async_send_assign_notification(notification_data))
    except Exception as exc:
        logger.error("feishu_assign_notify_failed", error=str(exc))
        raise self.retry(exc=exc)


# ── 异步发送实现 ─────────────────────────────────────────────

async def _async_send_vuln_alert(vuln_data: dict):
    """根据漏洞等级发送不同级别的告警。"""
    from app.service.feishu import get_feishu_client, build_critical_vuln_card, build_high_vuln_card

    severity = vuln_data.get("severity", "medium")
    vuln_id = vuln_data.get("id", "")
    title = vuln_data.get("title", "未知漏洞")

    if severity not in ("critical", "high"):
        logger.debug("skip_non_critical_alert", severity=severity, vuln_id=vuln_id)
        return

    client = get_feishu_client()

    try:
        if severity == "critical":
            # Critical → 安全总监 + 安全值班群
            card = build_critical_vuln_card(
                vuln_title=title,
                cvss_score=vuln_data.get("cvss_score"),
                asset_info=_format_asset_from_dict(vuln_data),
                discovered_at=vuln_data.get("discovered_at", "")[:19],
                vuln_detail_url=get_vuln_detail_url(vuln_id),
                vuln_id=vuln_id,
                description=vuln_data.get("description"),
            )

            # 推送给安全总监
            director_id = settings.FEISHU_DIRECTOR_OPEN_ID
            if director_id:
                await client.send_card(director_id, card)
                logger.info("feishu_critical_alert_sent", vuln_id=vuln_id, target="director")

            # 推送到安全值班群
            group_id = settings.FEISHU_ALERT_GROUP_ID
            if group_id:
                await client.send_card_to_chat(group_id, card)
                logger.info("feishu_critical_alert_sent", vuln_id=vuln_id, target="alert_group")

        elif severity == "high":
            # High → 安全值班群
            card = build_high_vuln_card(
                vuln_title=title,
                cvss_score=vuln_data.get("cvss_score"),
                asset_info=_format_asset_from_dict(vuln_data),
                discovered_at=vuln_data.get("discovered_at", "")[:19],
                vuln_detail_url=get_vuln_detail_url(vuln_id),
                vuln_id=vuln_id,
                description=vuln_data.get("description"),
            )

            group_id = settings.FEISHU_ALERT_GROUP_ID
            if group_id:
                await client.send_card_to_chat(group_id, card)
                logger.info("feishu_high_alert_sent", vuln_id=vuln_id, target="alert_group")

    except ValueError as e:
        logger.warning("feishu_not_configured", message=str(e))
    except Exception as e:
        logger.error("feishu_send_alert_error", vuln_id=vuln_id, error=str(e))


async def _async_send_assign_notification(data: dict):
    """发送漏洞分配通知给责任人。"""
    from app.service.feishu import get_feishu_client, build_assign_notification_card

    assignee_id = data.get("assignee_id")
    if not assignee_id:
        logger.warning("feishu_assign_no_target", vuln_id=data.get("vuln_id"))
        return

    client = get_feishu_client()

    try:
        card = build_assign_notification_card(
            vuln_title=data.get("title", "未知漏洞"),
            severity=data.get("severity", "medium"),
            asset_info=data.get("asset_info", "未知"),
            assigner_name=data.get("assigner_name", "系统"),
            vuln_detail_url=get_vuln_detail_url(data.get("vuln_id", "")),
            vuln_id=data.get("vuln_id", ""),
        )

        await client.send_card(assignee_id, card)
        logger.info(
            "feishu_assign_sent",
            vuln_id=data.get("vuln_id"),
            assignee_id=assignee_id,
        )
    except ValueError as e:
        logger.warning("feishu_not_configured", message=str(e))
    except Exception as e:
        logger.error("feishu_assign_error", error=str(e))


# ── 触发入口（供其他模块调用）─────────────────────────────────

def notify_new_vuln(vuln: Vulnerability):
    """
    通知新漏洞创建。

    在创建漏洞后调用，通过 Celery 异步发送。
    """
    vuln_data = vuln.to_dict()
    send_vuln_alert_task.delay(vuln_data)


def notify_vuln_assigned(
    vuln: Vulnerability,
    assigner_name: str = "系统",
):
    """
    通知漏洞分配。

    在漏洞被分配后调用，通过 Celery 异步发送。
    """
    data = {
        "vuln_id": str(vuln.id),
        "title": vuln.title,
        "severity": vuln.severity,
        "assignee_id": vuln.assignee_id,
        "asset_info": format_asset_info(vuln),
        "assigner_name": assigner_name,
    }
    send_assign_notification_task.delay(data)


# ── 内部工具 ─────────────────────────────────────────────────

def _format_asset_from_dict(vuln_data: dict) -> str:
    """从漏洞字典格式化资产信息。"""
    parts = []
    if vuln_data.get("asset_ip"):
        parts.append(vuln_data["asset_ip"])
    if vuln_data.get("asset_domain"):
        parts.append(vuln_data["asset_domain"])
    if vuln_data.get("asset_port"):
        if parts:
            parts[-1] = f"{parts[-1]}:{vuln_data['asset_port']}"
    return " | ".join(parts) if parts else "未知"
