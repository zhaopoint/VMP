"""访问日志中间件：记录每个请求的方法、路径、状态码、耗时。"""
import time

from starlette.middleware.base import BaseHTTPMiddleware, RequestResponseEndpoint
from starlette.requests import Request
from starlette.responses import Response

import structlog

logger = structlog.get_logger(__name__)

# 不记录的路径前缀
_SKIP_PREFIXES = ("/health", "/api/docs", "/api/redoc", "/api/openapi")


class AccessLogMiddleware(BaseHTTPMiddleware):
    """记录请求访问日志。"""

    async def dispatch(self, request: Request, call_next: RequestResponseEndpoint) -> Response:
        if any(request.url.path.startswith(p) for p in _SKIP_PREFIXES):
            return await call_next(request)

        start = time.perf_counter()
        response = await call_next(request)
        duration_ms = (time.perf_counter() - start) * 1000

        logger.info(
            "access_log",
            method=request.method,
            path=request.url.path,
            query=str(request.url.query)[:200],
            status_code=response.status_code,
            duration_ms=round(duration_ms, 2),
            client_ip=request.client.host if request.client else "-",
        )
        return response
