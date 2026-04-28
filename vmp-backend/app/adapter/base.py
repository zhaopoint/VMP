"""扫描器适配器抽象基类"""
from abc import ABC, abstractmethod
from datetime import datetime
from typing import Any, Dict, List, Optional


class ScannerAdapter(ABC):
    """所有扫描器适配器的统一抽象接口。"""

    def __init__(self, config: Dict[str, Any]):
        """
        初始化适配器。

        Args:
            config: 扫描器配置字典，通常来自 ScannerConfig 模型。
        """
        self.config = config
        self.base_url = config.get("base_url", "").rstrip("/")
        self.api_token = config.get("api_token", "")

    @abstractmethod
    async def fetch_vulnerabilities(
        self,
        since: Optional[datetime] = None,
        limit: int = 100,
    ) -> List[Dict[str, Any]]:
        """
        从扫描器 API 拉取漏洞数据。

        Args:
            since: 增量拉取起始时间，None 表示全量。
            limit: 单次拉取最大数量。

        Returns:
            原始漏洞数据列表（每个元素为扫描器原始 JSON）。
        """

    @abstractmethod
    def normalize(self, raw: Dict[str, Any]) -> Dict[str, Any]:
        """
        将扫描器原始数据归一化为 VMP 统一漏洞模型。

        返回的字典字段应与 VulnCreateRequest 对齐：
        - title, description, vuln_type, severity, cvss_score
        - asset_ip, asset_domain, asset_port, asset_path
        - poc, solution, references
        - source_id, discovered_at
        """

    @abstractmethod
    async def test_connection(self) -> Dict[str, Any]:
        """
        测试与扫描器的连通性。

        Returns:
            {"success": bool, "message": str, "latency_ms": int}
        """

    def handle_webhook(self, payload: Dict[str, Any]) -> List[Dict[str, Any]]:
        """
        处理扫描器 Webhook 推送（可选覆盖）。

        Args:
            payload: Webhook 原始 JSON body。

        Returns:
            归一化后的漏洞列表。
        """
        raise NotImplementedError("该扫描器不支持 Webhook 推送")

    @property
    @abstractmethod
    def scanner_type(self) -> str:
        """返回扫描器类型标识，如 'xray'。"""

    @property
    @abstractmethod
    def display_name(self) -> str:
        """返回扫描器显示名称，如 '长亭洞态 X'。"""
