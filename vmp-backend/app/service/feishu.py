"""飞书消息推送 SDK

封装飞书 Open API 的消息发送能力：
- tenant_access_token 管理（自动刷新 + 缓存）
- 文本消息 / 交互卡片消息
- 单聊 / 群聊
- OAuth2 用户授权
- 通讯录用户查询
"""
import time
from typing import Any, Dict, List, Optional

import httpx
from structlog import get_logger

from app.core.config import settings

logger = get_logger()

# 飞书 API 端点
FEISHU_API_BASE = "https://open.feishu.cn/open-apis"
TOKEN_URL = f"{FEISHU_API_BASE}/auth/v3/tenant_access_token/internal"
SEND_MSG_URL = f"{FEISHU_API_BASE}/im/v1/messages"


class FeishuClient:
    """飞书 API 客户端（单例模式，内置 Token 缓存）"""

    _instance: Optional["FeishuClient"] = None
    _token: str = ""
    _token_expires_at: float = 0

    def __new__(cls) -> "FeishuClient":
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance

    @classmethod
    def get_instance(cls) -> "FeishuClient":
        """获取单例实例。"""
        if cls._instance is None:
            cls._instance = cls()
        return cls._instance

    async def get_access_token(self) -> str:
        """获取 tenant_access_token，自动缓存和刷新。"""
        if self._token and time.time() < self._token_expires_at:
            return self._token

        app_id = settings.FEISHU_APP_ID
        app_secret = settings.FEISHU_APP_SECRET

        if not app_id or not app_secret:
            logger.warning("feishu_no_credentials", message="飞书 App ID/Secret 未配置")
            raise ValueError("飞书 App ID 或 App Secret 未配置")

        async with httpx.AsyncClient(timeout=10.0) as client:
            resp = await client.post(
                TOKEN_URL,
                json={
                    "app_id": app_id,
                    "app_secret": app_secret,
                },
            )
            data = resp.json()

        if data.get("code") != 0:
            error_msg = data.get("msg", "未知错误")
            logger.error("feishu_token_error", code=data.get("code"), msg=error_msg)
            raise RuntimeError(f"获取飞书 token 失败: {error_msg}")

        self._token = data["tenant_access_token"]
        # 提前 5 分钟过期，留缓冲
        self._token_expires_at = time.time() + data.get("expire", 7200) - 300
        logger.info("feishu_token_refreshed")
        return self._token

    # ── 别名，与 feishu_client.py 旧接口兼容 ──────────────
    async def get_tenant_access_token(self) -> str:
        """get_access_token 的别名，保持兼容性。"""
        return await self.get_access_token()

    async def _request(
        self,
        method: str,
        path: str,
        json_data: Optional[Dict] = None,
        params: Optional[Dict] = None,
        timeout: float = 15.0,
    ) -> Dict[str, Any]:
        """发送认证请求到飞书 API。"""
        token = await self.get_access_token()
        url = f"{FEISHU_API_BASE}{path}"
        headers = {
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json",
        }

        async with httpx.AsyncClient(timeout=timeout) as client:
            resp = await client.request(
                method, url,
                headers=headers,
                json=json_data,
                params=params,
            )
            return resp.json()

    # ── OAuth2 / 用户信息 ──────────────────────────────────

    async def get_user_info_by_code(self, code: str) -> dict:
        """通过飞书 OAuth2 授权码获取用户信息。"""
        token = await self.get_access_token()

        async with httpx.AsyncClient(timeout=10) as client:
            # 1. 用 code 换取用户 access_token
            resp = await client.get(
                f"{FEISHU_API_BASE}/authen/v1/oidc/access_token",
                params={"code": code},
                headers={"Authorization": f"Bearer {token}"},
            )
            data = resp.json()
            if data.get("code") != 0:
                logger.error("feishu_oauth_token_failed", response=data)
                raise RuntimeError(f"飞书 OAuth 授权失败: {data.get('msg')}")

            user_token = data["data"]["access_token"]

            # 2. 获取用户详情
            resp2 = await client.get(
                f"{FEISHU_API_BASE}/authen/v1/user_info",
                headers={"Authorization": f"Bearer {user_token}"},
            )
            user_data = resp2.json()
            if user_data.get("code") != 0:
                logger.error("feishu_get_user_info_failed", response=user_data)
                raise RuntimeError(f"飞书获取用户信息失败: {user_data.get('msg')}")

            return user_data["data"]

    async def get_user_by_open_id(self, open_id: str) -> dict:
        """通过 open_id 获取通讯录中的用户详情。"""
        token = await self.get_access_token()

        async with httpx.AsyncClient(timeout=10) as client:
            resp = await client.get(
                f"{FEISHU_API_BASE}/contact/v3/users/{open_id}",
                params={"user_id_type": "open_id"},
                headers={"Authorization": f"Bearer {token}"},
            )
            data = resp.json()
            if data.get("code") != 0:
                logger.error("feishu_get_contact_user_failed", response=data)
                raise RuntimeError(f"获取通讯录用户失败: {data.get('msg')}")
            return data["data"]["user"]

    # ── 消息发送 ──────────────────────────────────────────

    async def send_text(
        self,
        receive_id: str,
        text: str,
        receive_id_type: str = "open_id",
    ) -> Dict[str, Any]:
        """
        发送文本消息。

        Args:
            receive_id: 接收者 ID（open_id / user_id / union_id / chat_id）
            text: 文本内容
            receive_id_type: ID 类型

        Returns:
            飞书 API 响应
        """
        payload = {
            "receive_id": receive_id,
            "msg_type": "text",
            "content": f'{{"text": {_escape_json_string(text)}}}',
        }
        return await self._request(
            "POST",
            "/im/v1/messages",
            json_data=payload,
            params={"receive_id_type": receive_id_type},
        )

    async def send_card(
        self,
        receive_id: str,
        card: Dict[str, Any],
        receive_id_type: str = "open_id",
    ) -> Dict[str, Any]:
        """
        发送交互卡片消息。

        Args:
            receive_id: 接收者 ID
            card: 卡片 JSON（飞书卡片格式）
            receive_id_type: ID 类型

        Returns:
            飞书 API 响应
        """
        import json
        payload = {
            "receive_id": receive_id,
            "msg_type": "interactive",
            "content": json.dumps(card, ensure_ascii=False),
        }
        return await self._request(
            "POST",
            "/im/v1/messages",
            json_data=payload,
            params={"receive_id_type": receive_id_type},
        )

    async def send_text_to_chat(
        self,
        chat_id: str,
        text: str,
    ) -> Dict[str, Any]:
        """发送文本消息到群聊。"""
        return await self.send_text(chat_id, text, receive_id_type="chat_id")

    async def send_card_to_chat(
        self,
        chat_id: str,
        card: Dict[str, Any],
    ) -> Dict[str, Any]:
        """发送卡片消息到群聊。"""
        return await self.send_card(chat_id, card, receive_id_type="chat_id")

    async def send_message(
        self,
        receive_id: str,
        msg_type: str = "text",
        content: str = "",
        receive_id_type: str = "open_id",
    ) -> dict:
        """
        发送飞书消息（旧接口兼容）。
        推荐使用 send_text / send_card 更语义化的方法。
        """
        token = await self.get_access_token()

        async with httpx.AsyncClient(timeout=10) as client:
            resp = await client.post(
                f"{FEISHU_API_BASE}/im/v1/messages",
                params={"receive_id_type": receive_id_type},
                json={
                    "receive_id": receive_id,
                    "msg_type": msg_type,
                    "content": content,
                },
                headers={"Authorization": f"Bearer {token}"},
            )
            data = resp.json()
            if data.get("code") != 0:
                logger.error("feishu_send_message_failed", response=data)
                raise RuntimeError(f"飞书发送消息失败: {data.get('msg')}")
            return data["data"]


def get_feishu_client() -> FeishuClient:
    """获取飞书客户端单例。"""
    return FeishuClient.get_instance()


# ── 工具函数 ─────────────────────────────────────────────────

def _escape_json_string(text: str) -> str:
    """转义 JSON 字符串中的特殊字符。"""
    import json
    return json.dumps(text, ensure_ascii=False)


# ── 预定义卡片模板 ──────────────────────────────────────────

def build_critical_vuln_card(
    vuln_title: str,
    cvss_score: Optional[float],
    asset_info: str,
    discovered_at: str,
    vuln_detail_url: str,
    vuln_id: str,
    description: Optional[str] = None,
) -> Dict[str, Any]:
    """构建 Critical 漏洞告警卡片。"""
    cvss_str = f"{cvss_score:.1f}" if cvss_score else "N/A"
    desc_brief = (description or "暂无描述")[:150]
    if description and len(description) > 150:
        desc_brief += "..."

    return {
        "config": {"wide_screen_mode": True},
        "header": {
            "title": {"tag": "plain_text", "content": "🔴 Critical 漏洞告警"},
            "template": "red",
        },
        "elements": [
            {
                "tag": "div",
                "fields": [
                    {"is_short": True, "text": {"tag": "lark_md", "content": f"**漏洞标题**\n{vuln_title}"}},
                    {"is_short": True, "text": {"tag": "lark_md", "content": f"**CVSS 评分**\n{cvss_str}"}},
                    {"is_short": True, "text": {"tag": "lark_md", "content": f"**受影响资产**\n{asset_info}"}},
                    {"is_short": True, "text": {"tag": "lark_md", "content": f"**发现时间**\n{discovered_at}"}},
                ],
            },
            {"tag": "hr"},
            {
                "tag": "div",
                "text": {"tag": "lark_md", "content": f"**漏洞描述**\n{desc_brief}"},
            },
            {"tag": "hr"},
            {
                "tag": "action",
                "actions": [
                    {
                        "tag": "button",
                        "text": {"tag": "plain_text", "content": "查看详情"},
                        "type": "primary",
                        "url": vuln_detail_url,
                    },
                    {
                        "tag": "button",
                        "text": {"tag": "plain_text", "content": "标记误报"},
                        "type": "default",
                        "value": {"action": "false_positive", "vuln_id": vuln_id},
                    },
                ],
            },
        ],
    }


def build_high_vuln_card(
    vuln_title: str,
    cvss_score: Optional[float],
    asset_info: str,
    discovered_at: str,
    vuln_detail_url: str,
    vuln_id: str,
    description: Optional[str] = None,
) -> Dict[str, Any]:
    """构建 High 漏洞告警卡片。"""
    cvss_str = f"{cvss_score:.1f}" if cvss_score else "N/A"
    desc_brief = (description or "暂无描述")[:150]
    if description and len(description) > 150:
        desc_brief += "..."

    return {
        "config": {"wide_screen_mode": True},
        "header": {
            "title": {"tag": "plain_text", "content": "🟠 High 漏洞告警"},
            "template": "orange",
        },
        "elements": [
            {
                "tag": "div",
                "fields": [
                    {"is_short": True, "text": {"tag": "lark_md", "content": f"**漏洞标题**\n{vuln_title}"}},
                    {"is_short": True, "text": {"tag": "lark_md", "content": f"**CVSS 评分**\n{cvss_str}"}},
                    {"is_short": True, "text": {"tag": "lark_md", "content": f"**受影响资产**\n{asset_info}"}},
                    {"is_short": True, "text": {"tag": "lark_md", "content": f"**发现时间**\n{discovered_at}"}},
                ],
            },
            {"tag": "hr"},
            {
                "tag": "div",
                "text": {"tag": "lark_md", "content": f"**漏洞描述**\n{desc_brief}"},
            },
            {"tag": "hr"},
            {
                "tag": "action",
                "actions": [
                    {
                        "tag": "button",
                        "text": {"tag": "plain_text", "content": "查看详情"},
                        "type": "primary",
                        "url": vuln_detail_url,
                    },
                    {
                        "tag": "button",
                        "text": {"tag": "plain_text", "content": "立即分发"},
                        "type": "danger",
                        "value": {"action": "dispatch", "vuln_id": vuln_id},
                    },
                ],
            },
        ],
    }


def build_assign_notification_card(
    vuln_title: str,
    severity: str,
    asset_info: str,
    assigner_name: str,
    vuln_detail_url: str,
    vuln_id: str,
) -> Dict[str, Any]:
    """构建漏洞分配通知卡片。"""
    severity_emoji = {
        "critical": "🔴",
        "high": "🟠",
        "medium": "🟡",
        "low": "🔵",
        "info": "⚪",
    }

    return {
        "config": {"wide_screen_mode": True},
        "header": {
            "title": {"tag": "plain_text", "content": "📋 漏洞分配通知"},
            "template": "blue",
        },
        "elements": [
            {
                "tag": "div",
                "text": {
                    "tag": "lark_md",
                    "content": (
                        f"{severity_emoji.get(severity, '⚪')} **{severity.upper()}** "
                        f"漏洞已分配给你\n\n"
                        f"**漏洞标题**: {vuln_title}\n"
                        f"**受影响资产**: {asset_info}\n"
                        f"**分配人**: {assigner_name}\n"
                    ),
                },
            },
            {"tag": "hr"},
            {
                "tag": "action",
                "actions": [
                    {
                        "tag": "button",
                        "text": {"tag": "plain_text", "content": "查看详情"},
                        "type": "primary",
                        "url": vuln_detail_url,
                    },
                ],
            },
        ],
    }
