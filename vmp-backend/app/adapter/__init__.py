"""扫描器适配器"""
from app.adapter.base import ScannerAdapter
from app.adapter.xray import XrayAdapter

# 适配器注册表
ADAPTER_REGISTRY: dict[str, type[ScannerAdapter]] = {
    "xray": XrayAdapter,
    # 预留扩展
    # "nessus": NessusAdapter,
    # "nsfocus_ess": NsfocusESSAdapter,
    # "tenable_sc": TenableSCAdapter,
    # "tenable_io": TenableIOAdapter,
}


def get_adapter(scanner_type: str, config: dict) -> ScannerAdapter:
    """根据扫描器类型获取适配器实例。"""
    adapter_cls = ADAPTER_REGISTRY.get(scanner_type)
    if not adapter_cls:
        raise ValueError(
            f"不支持的扫描器类型: {scanner_type}，"
            f"支持类型: {list(ADAPTER_REGISTRY.keys())}"
        )
    return adapter_cls(config)
