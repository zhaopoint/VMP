"""统一异常处理与错误码规范"""
from enum import Enum
from typing import Any, Optional

from fastapi import FastAPI, Request, status
from fastapi.responses import JSONResponse
from structlog import get_logger

logger = get_logger()


class ErrorCode(str, Enum):
    """业务错误码规范，格式: MODULE_ERROR_TYPE"""

    # ── 通用 ───────────────────────────────────────────────
    INTERNAL_ERROR = "COMMON_INTERNAL_ERROR"
    VALIDATION_ERROR = "COMMON_VALIDATION_ERROR"
    NOT_FOUND = "COMMON_NOT_FOUND"
    UNAUTHORIZED = "COMMON_UNAUTHORIZED"
    FORBIDDEN = "COMMON_FORBIDDEN"
    RATE_LIMITED = "COMMON_RATE_LIMITED"

    # ── 用户 / 认证 ────────────────────────────────────────
    AUTH_INVALID_TOKEN = "AUTH_INVALID_TOKEN"
    AUTH_TOKEN_EXPIRED = "AUTH_TOKEN_EXPIRED"
    AUTH_FEISHU_FAILED = "AUTH_FEISHU_FAILED"
    USER_NOT_FOUND = "USER_NOT_FOUND"
    USER_ALREADY_EXISTS = "USER_ALREADY_EXISTS"

    # ── 漏洞 ──────────────────────────────────────────────
    VULN_NOT_FOUND = "VULN_NOT_FOUND"
    VULN_DUPLICATE = "VULN_DUPLICATE"
    VULN_INVALID_TRANSITION = "VULN_INVALID_TRANSITION"

    # ── 资产 ──────────────────────────────────────────────
    ASSET_NOT_FOUND = "ASSET_NOT_FOUND"

    # ── 扫描器 ────────────────────────────────────────────
    SCANNER_NOT_FOUND = "SCANNER_NOT_FOUND"
    SCANNER_CONNECTION_FAILED = "SCANNER_CONNECTION_FAILED"


class BizError(Exception):
    """业务异常基类"""

    def __init__(
        self,
        code: ErrorCode,
        message: str = "",
        status_code: int = status.HTTP_400_BAD_REQUEST,
        detail: Any = None,
    ):
        self.code = code
        self.message = message or code.value
        self.status_code = status_code
        self.detail = detail
        super().__init__(self.message)


def _build_error_body(
    code: str,
    message: str,
    detail: Any = None,
    request_id: Optional[str] = None,
) -> dict:
    body: dict = {
        "code": code,
        "message": message,
    }
    if detail:
        body["detail"] = detail
    if request_id:
        body["request_id"] = request_id
    return body


def register_exception_handlers(app: FastAPI) -> None:
    """注册全局异常处理器。"""

    @app.exception_handler(BizError)
    async def biz_error_handler(request: Request, exc: BizError):
        request_id = getattr(request.state, "request_id", None)
        logger.warning(
            "biz_error",
            code=exc.code,
            message=exc.message,
            request_id=request_id,
            path=request.url.path,
        )
        return JSONResponse(
            status_code=exc.status_code,
            content=_build_error_body(exc.code, exc.message, exc.detail, request_id),
        )

    @app.exception_handler(status.HTTP_404_NOT_FOUND)
    async def not_found_handler(request: Request, exc: Exception):
        request_id = getattr(request.state, "request_id", None)
        return JSONResponse(
            status_code=status.HTTP_404_NOT_FOUND,
            content=_build_error_body(
                ErrorCode.NOT_FOUND,
                f"资源不存在: {request.url.path}",
                request_id=request_id,
            ),
        )

    @app.exception_handler(status.HTTP_401_UNAUTHORIZED)
    async def unauthorized_handler(request: Request, exc: Exception):
        request_id = getattr(request.state, "request_id", None)
        return JSONResponse(
            status_code=status.HTTP_401_UNAUTHORIZED,
            content=_build_error_body(
                ErrorCode.UNAUTHORIZED,
                "认证失败，请重新登录",
                request_id=request_id,
            ),
        )

    @app.exception_handler(Exception)
    async def unhandled_error_handler(request: Request, exc: Exception):
        request_id = getattr(request.state, "request_id", None)
        logger.exception(
            "unhandled_error",
            error=str(exc),
            request_id=request_id,
            path=request.url.path,
        )
        return JSONResponse(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            content=_build_error_body(
                ErrorCode.INTERNAL_ERROR,
                "服务器内部错误，请联系管理员",
                request_id=request_id,
            ),
        )
