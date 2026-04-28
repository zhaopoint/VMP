"""V1 版本路由聚合"""
from fastapi import APIRouter

from app.api.v1.auth import router as auth_router
from app.api.v1.vuln import router as vuln_router
from app.api.v1.asset import router as asset_router
from app.api.v1.scanner import router as scanner_router
from app.api.v1.webhook import router as webhook_router
from app.api.v1.stats import router as stats_router

api_v1_router = APIRouter()

api_v1_router.include_router(auth_router)
api_v1_router.include_router(vuln_router)
api_v1_router.include_router(asset_router)
api_v1_router.include_router(scanner_router)
api_v1_router.include_router(webhook_router)
api_v1_router.include_router(stats_router)
