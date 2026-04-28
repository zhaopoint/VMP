"""健康检查与基础功能测试"""
import pytest
from httpx import ASGITransport, AsyncClient

from app import app


@pytest.fixture
def anyio_backend():
    return "asyncio"


@pytest.fixture
async def client():
    async with AsyncClient(
        transport=ASGITransport(app=app), base_url="http://test"
    ) as ac:
        yield ac


async def test_health_check(client: AsyncClient):
    """测试健康检查接口。"""
    resp = await client.get("/health")
    assert resp.status_code == 200
    data = resp.json()
    assert data["status"] == "ok"
    assert data["version"] == "0.1.0"


async def test_openapi_docs_available(client: AsyncClient):
    """测试 Swagger 文档可访问。"""
    resp = await client.get("/api/openapi.json")
    assert resp.status_code == 200
    data = resp.json()
    assert data["info"]["title"] == "VMP - 漏洞管理平台"


async def test_unauthorized_access(client: AsyncClient):
    """测试未认证访问受保护接口应返回 401。"""
    resp = await client.get("/api/v1/auth/me")
    assert resp.status_code == 401


async def test_feishu_login_missing_code(client: AsyncClient):
    """测试飞书登录缺少授权码应返回 422。"""
    resp = await client.post("/api/v1/auth/feishu-login", json={})
    assert resp.status_code == 422
