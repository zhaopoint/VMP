"""VMP 漏洞管理平台 - FastAPI 应用入口"""
import time

import structlog
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.core.config import settings
from app.core.exceptions import BizError
from app.core.logging import setup_logging
from app.middleware.access_log import AccessLogMiddleware
from app.middleware.request_id import RequestIdMiddleware

# 初始化日志
setup_logging()
logger = structlog.get_logger(__name__)

# ── 应用实例 ──────────────────────────────────────────────
app = FastAPI(
    title="VMP 漏洞管理平台",
    description="企业漏洞全生命周期管理系统 API",
    version="1.0.0",
    docs_url="/api/docs" if settings.DEBUG else None,
    redoc_url="/api/redoc" if settings.DEBUG else None,
    openapi_url="/api/openapi.json" if settings.DEBUG else None,
)

# ── 中间件（注册顺序：外层先执行）──────────────────────────
app.add_middleware(AccessLogMiddleware)
app.add_middleware(RequestIdMiddleware)
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ── 异常处理器 ────────────────────────────────────────────
@app.exception_handler(BizError)
async def biz_error_handler(request: Request, exc: BizError):
    logger.warning(
        "biz_error",
        code=exc.code,
        message=exc.message,
        path=request.url.path,
    )
    return JSONResponse(
        status_code=exc.status_code,
        content={
            "success": False,
            "code": exc.code,
            "message": exc.message,
            "data": None,
            "request_id": getattr(request.state, "request_id", ""),
        },
    )


@app.exception_handler(Exception)
async def generic_error_handler(request: Request, exc: Exception):
    logger.exception("unhandled_exception", path=request.url.path, error=str(exc))
    return JSONResponse(
        status_code=500,
        content={
            "success": False,
            "code": "INTERNAL_ERROR",
            "message": "服务器内部错误，请稍后重试",
            "data": None,
            "request_id": getattr(request.state, "request_id", ""),
        },
    )


# ── 生命周期 ──────────────────────────────────────────────
@app.on_event("startup")
async def on_startup():
    logger.info(
        "app_startup",
        app_name="VMP 漏洞管理平台",
        version="1.0.0",
        debug=settings.DEBUG,
        env=settings.ENV,
    )


@app.on_event("shutdown")
async def on_shutdown():
    logger.info("app_shutdown")


# ── 路由注册 ──────────────────────────────────────────────
from app.api.v1.router import api_v1_router as v1_router  # noqa: E402

app.include_router(v1_router, prefix="/api/v1")


# ── 健康检查 ──────────────────────────────────────────────
@app.get("/health", tags=["系统"])
async def health_check():
    return {
        "status": "ok",
        "version": "1.0.0",
        "timestamp": time.time(),
    }


@app.get("/api/health", tags=["系统"])
async def api_health():
    return {"status": "ok"}
