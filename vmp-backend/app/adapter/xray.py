"""长亭洞态 X (Xray) 适配器

长亭洞态 X API 文档：
- API 拉取: GET /api/v1/vulns
- Webhook 推送: POST /webhook/vuln
- 字段映射参见设计文档 4.2 节
"""
import hashlib
import hmac
import time
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional
from urllib.parse import urlparse

import httpx
from structlog import get_logger

from app.adapter.base import ScannerAdapter

logger = get_logger()

# xray severity → VMP severity 映射
SEVERITY_MAP = {
    "high": "high",
    "medium": "medium",
    "low": "low",
    "info": "info",
    "critical": "critical",
    "warning": "medium",
}


class XrayAdapter(ScannerAdapter):
    """长亭洞态 X 适配器"""

    @property
    def scanner_type(self) -> str:
        return "xray"

    @property
    def display_name(self) -> str:
        return "长亭洞态 X"

    def _build_headers(self) -> Dict[str, str]:
        """构建 API 请求头。"""
        return {
            "Authorization": f"Bearer {self.api_token}",
            "Content-Type": "application/json",
        }

    async def _request(
        self,
        method: str,
        path: str,
        params: Optional[Dict] = None,
        json_data: Optional[Dict] = None,
        timeout: float = 30.0,
    ) -> Dict[str, Any]:
        """发送 HTTP 请求到 xray API。"""
        url = f"{self.base_url}{path}"
        headers = self._build_headers()

        # ssl_verify 可在扫描器配置中通过 config["ssl_verify"] = false 关闭（仅限内网自签名环境）
        ssl_verify: bool = self.config.get("ssl_verify", True)
        if not ssl_verify:
            logger.warning(
                "xray_ssl_verify_disabled",
                base_url=self.base_url,
                message="SSL 证书验证已关闭（仅限受信任内网环境使用）",
            )

        async with httpx.AsyncClient(verify=ssl_verify, timeout=timeout) as client:
            resp = await client.request(
                method, url,
                headers=headers,
                params=params,
                json=json_data,
            )
            resp.raise_for_status()
            return resp.json()

    async def fetch_vulnerabilities(
        self,
        since: Optional[datetime] = None,
        limit: int = 100,
    ) -> List[Dict[str, Any]]:
        """
        从 xray API 拉取漏洞。

        API: GET {base_url}/api/v1/vulns
        支持分页和时间过滤。
        """
        params: Dict[str, Any] = {"limit": limit}

        if since:
            # xray API 使用 create_time 字段过滤
            params["create_time_start"] = int(since.timestamp())
            params["create_time_end"] = int(time.time())

        try:
            data = await self._request("GET", "/api/v1/vulns", params=params)
        except httpx.HTTPStatusError as e:
            logger.error(
                "xray_api_error",
                status_code=e.response.status_code,
                url=str(e.request.url),
                detail=e.response.text[:500],
            )
            raise

        # xray API 返回格式: {"code": 0, "data": {"vulns": [...], "total": N}}
        vulns = []
        if isinstance(data, dict):
            inner = data.get("data", data)
            vulns = inner.get("vulns", inner.get("data", []))
            if isinstance(vulns, dict):
                vulns = vulns.get("list", vulns.get("vulns", []))

        return vulns if isinstance(vulns, list) else [vulns]

    def normalize(self, raw: Dict[str, Any]) -> Dict[str, Any]:
        """
        将 xray 漏洞数据归一化为 VMP 统一模型。

        字段映射（参见设计文档 4.2）:
        - xray.vuln_type     → vmp.vuln_type
        - xray.severity      → vmp.severity (high/medium/low)
        - xray.target        → vmp.asset_ip + asset_path
        - xray.plugin_id     → vmp.source_id
        - xray.create_time   → vmp.discovered_at
        - xray.detail.snip   → vmp.poc
        - xray.detail.fix    → vmp.solution
        """
        # 解析 target（格式可能为 "http://host:port/path"）
        target = raw.get("target", "") or ""
        asset_ip = ""
        asset_port = None
        asset_path = ""
        asset_domain = ""

        if target:
            try:
                parsed = urlparse(target)
                asset_ip = parsed.hostname or ""
                asset_port = parsed.port
                asset_path = parsed.path or ""
                if parsed.scheme in ("https", "http") and asset_ip:
                    # 区分 IP 和域名
                    parts = asset_ip.split(".")
                    if any(not p.isdigit() for p in parts):
                        asset_domain = asset_ip
                        asset_ip = ""
            except Exception:
                asset_ip = target

        # severity 映射
        raw_severity = (raw.get("severity") or "").lower()
        severity = SEVERITY_MAP.get(raw_severity, "medium")

        # 时间
        create_time = raw.get("create_time", 0)
        if isinstance(create_time, (int, float)) and create_time > 0:
            discovered_at = datetime.fromtimestamp(create_time, tz=timezone.utc)
        elif isinstance(create_time, str):
            try:
                discovered_at = datetime.fromisoformat(create_time.replace("Z", "+00:00"))
            except (ValueError, TypeError):
                discovered_at = datetime.now(tz=timezone.utc)
        else:
            discovered_at = datetime.now(tz=timezone.utc)

        # PoC 和修复建议
        detail = raw.get("detail", {}) or {}
        if isinstance(detail, str):
            try:
                import json
                detail = json.loads(detail)
            except (json.JSONDecodeError, TypeError):
                detail = {}

        snip = detail.get("snip", {}) or {}
        poc_content = snip.get("data", "") or snip.get("req", "") or raw.get("request", "")
        if not poc_content and isinstance(snip, dict):
            poc_content = snip.get("response", "") or snip.get("html", "")

        solution = detail.get("fix", "") or raw.get("solution", "") or ""

        # 标题
        title = raw.get("vuln_class", "") or raw.get("plugin", "") or raw.get("title", "")
        vuln_type = raw.get("vuln_type", "") or raw.get("plugin", "")

        # CVSS
        cvss_score = None
        raw_cvss = raw.get("cvss_score") or raw.get("level", "")
        if isinstance(raw_cvss, (int, float)):
            cvss_score = float(raw_cvss)
        elif isinstance(raw_cvss, str):
            try:
                cvss_score = float(raw_cvss)
            except ValueError:
                cvss_score = None

        # references
        references = []
        if raw.get("url"):
            references.append(raw["url"])
        if raw.get("references"):
            if isinstance(raw["references"], list):
                references.extend(raw["references"])
            else:
                references.append(str(raw["references"]))

        return {
            "source": "xray",
            "source_id": str(raw.get("plugin_id", "") or raw.get("id", "")),
            "title": f"[Xray] {title}" if title else "[Xray] Unknown Vulnerability",
            "description": raw.get("description", "") or detail.get("description", ""),
            "vuln_type": vuln_type,
            "severity": severity,
            "cvss_score": cvss_score,
            "asset_ip": asset_ip,
            "asset_domain": asset_domain,
            "asset_port": asset_port,
            "asset_path": asset_path,
            "poc": str(poc_content)[:10000] if poc_content else None,
            "solution": str(solution)[:10000] if solution else None,
            "references": references or None,
            "discovered_at": discovered_at,
            "raw_data": raw,  # 保留原始数据
        }

    def handle_webhook(self, payload: Dict[str, Any]) -> List[Dict[str, Any]]:
        """
        处理 xray Webhook 推送。

        xray Webhook payload 格式:
        {
            "type": "vuln",
            "data": {
                "vuln": { ... },  // 同 API 返回的漏洞对象
                "scan_task": { ... }
            }
        }
        """
        if not payload:
            return []

        # 提取漏洞数据
        data = payload.get("data", payload)
        if isinstance(data, dict):
            vuln_data = data.get("vuln", data)
        else:
            vuln_data = data

        if isinstance(vuln_data, list):
            return [self.normalize(v) for v in vuln_data]
        elif isinstance(vuln_data, dict):
            return [self.normalize(vuln_data)]
        return []

    def verify_webhook_signature(
        self,
        payload: bytes,
        signature: str,
    ) -> bool:
        """
        验证 xray Webhook 签名。

        xray 使用 HMAC-SHA256 签名：
        signature = HMAC-SHA256(webhook_secret, payload)
        """
        if not self.config.get("webhook_secret"):
            # 没有配置密钥时跳过验证（仅开发环境）
            logger.warning("xray_webhook_no_secret", message="未配置 webhook_secret，跳过签名验证")
            return True

        expected = hmac.new(
            self.config["webhook_secret"].encode("utf-8"),
            payload,
            hashlib.sha256,
        ).hexdigest()
        return hmac.compare_digest(expected, signature)

    async def test_connection(self) -> Dict[str, Any]:
        """测试与 xray 的连通性。"""
        start = time.time()
        try:
            # 尝试请求 /api/v1/vulns?limit=1
            data = await self._request("GET", "/api/v1/vulns", params={"limit": 1}, timeout=10.0)
            latency = int((time.time() - start) * 1000)

            # 检查返回结构
            if isinstance(data, dict):
                code = data.get("code", 0)
                if code != 0 and code != "0":
                    return {
                        "success": False,
                        "message": f"xray API 返回错误码: {code}, message: {data.get('message', '未知')}",
                        "latency_ms": latency,
                    }

                inner = data.get("data", data)
                total = inner.get("total", 0)
                return {
                    "success": True,
                    "message": f"连接成功，当前漏洞总数: {total}",
                    "latency_ms": latency,
                }

            return {
                "success": True,
                "message": "连接成功",
                "latency_ms": latency,
            }

        except httpx.ConnectError:
            latency = int((time.time() - start) * 1000)
            return {
                "success": False,
                "message": f"无法连接到 {self.base_url}，请检查网络和地址配置",
                "latency_ms": latency,
            }
        except httpx.HTTPStatusError as e:
            latency = int((time.time() - start) * 1000)
            return {
                "success": False,
                "message": f"HTTP {e.response.status_code}: {e.response.text[:200]}",
                "latency_ms": latency,
            }
        except Exception as e:
            latency = int((time.time() - start) * 1000)
            return {
                "success": False,
                "message": f"连接异常: {str(e)}",
                "latency_ms": latency,
            }
