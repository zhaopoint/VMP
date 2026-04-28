"""飞书 API 客户端 — 向后兼容适配层

P12 修复：原 feishu_client.py 和 feishu.py 存在两套 FeishuClient 重复实现，
Token 不共享会触发飞书 API 限流。

现统一使用 feishu.py 中的单例 FeishuClient（内置 Token 缓存 + 自动刷新），
本文件仅作重导出，保持原有 import 路径（app.service.feishu_client）不变。
"""
from app.service.feishu import FeishuClient, get_feishu_client  # noqa: F401

# 向后兼容：与原文件保持相同的模块级变量名
feishu_client: FeishuClient = get_feishu_client()

__all__ = ["FeishuClient", "feishu_client", "get_feishu_client"]
