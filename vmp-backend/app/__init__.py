"""
VMP Backend - 漏洞管理平台
FastAPI application entry point.
"""
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.core.config import settings
from app.core.logging import setup_logging
from app.core.exceptions import register_exception_handlers
from app.api.v1.router import api_v1_router
from app.middleware.request_id import RequestIDMiddleware
from app.middleware.access_log import AccessLogMiddleware


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan - startup and shutdown events."""
    setup_logging()
    yield


app = FastAPI(
    title=settings.APP_NAME,
    description="漏洞管理平台 (Vulnerability Management Platform) API",
    version="0.1.0",
    docs_url="/api/docs",
    redoc_url="/api/redoc",
    openapi_url="/api/openapi.json",
    lifespan=lifespan,
)

# ── Middleware ──────────────────────────────────────────────
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
app.add_middleware(RequestIDMiddleware)
app.add_middleware(AccessLogMiddleware)

# ── Routers ────────────────────────────────────────────────
app.include_router(api_v1_router, prefix="/api/v1")

# ── Exception Handlers ─────────────────────────────────────
register_exception_handlers(app)


@app.get("/health", tags=["health"])
async def health_check():
    """Health check endpoint."""
    return {"status": "ok", "version": "0.1.0"}
