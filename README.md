# ============================================================
# VMP 漏洞管理平台 - 根目录 README
# ============================================================

# VMP - 漏洞管理平台

企业级漏洞管理平台，支持资产管理、漏洞扫描、漏洞跟踪、工单流转、报表统计等功能。

## 快速开始

### 前置要求

- Docker 20.10+
- Docker Compose 2.0+
- 最低配置: 2CPU / 4GB RAM / 20GB Disk

### 一键安装 (Linux/macOS)

```bash
# 克隆或解压代码后
chmod +x install.sh
./install.sh
```

### 一键安装 (Windows)

```powershell
# 在 PowerShell 中运行
.\install.bat
```

### 手动部署

```bash
# 1. 复制并编辑配置
cp .env.production.template .env
# 编辑 .env 填写真实值

# 2. 构建并启动
docker compose up -d --build

# 3. 等待数据库就绪后执行迁移
docker compose exec backend python -m alembic upgrade head
```

## 访问地址

| 服务 | 地址 |
|------|------|
| 前端 | http://localhost |
| 后端 API | http://localhost:8000/api/v1 |
| API 文档 | http://localhost:8000/docs |
| PostgreSQL | localhost:5432 |
| Redis | localhost:6379 |
| Elasticsearch | localhost:9200 |

## 常用命令

```bash
# 查看服务状态
docker compose ps

# 查看日志
docker compose logs -f
docker compose logs -f backend    # 只看后端
docker compose logs -f frontend   # 只看前端

# 重启服务
docker compose restart

# 停止服务
docker compose down

# 更新代码后重新部署
docker compose up -d --build

# 执行数据库迁移
docker compose exec backend python -m alembic upgrade head

# 创建新的迁移
docker compose exec backend python -m alembic revision --autogenerate -m "description"
```

## 系统架构

```
┌─────────────────────────────────────────────────────────┐
│                      Nginx (前端)                        │
│                    vmp-frontend:80                       │
└─────────────────────────┬───────────────────────────────┘
                          │ /api/
┌─────────────────────────▼───────────────────────────────┐
│                   FastAPI (后端)                         │
│                    vmp-backend:8000                      │
├──────────────┬──────────────┬───────────────────────────┤
│ Celery Worker│  Celery Beat │  PostgreSQL  Redis  ES   │
│  (异步任务)  │  (定时调度)  │    16     7      8.16     │
└──────────────┴──────────────┴───────────────────────────┘
```

## 配置说明

### 必需配置

| 变量 | 说明 | 示例 |
|------|------|------|
| `JWT_SECRET_KEY` | JWT 签名密钥 (≥32字符) | `your-secure-secret-key-here` |
| `POSTGRES_PASSWORD` | PostgreSQL 密码 | `vmp_secure_password` |

### 可选配置

| 变量 | 说明 | 默认值 |
|------|------|--------|
| `FEISHU_APP_ID` | 飞书应用 App ID | - |
| `FEISHU_APP_SECRET` | 飞书应用 App Secret | - |
| `APP_TITLE` | 应用显示名称 | `VMP漏洞管理平台` |
| `LOG_LEVEL` | 日志级别 | `INFO` |

### 飞书登录配置

如需启用飞书扫码登录:

1. 在 [飞书开放平台](https://open.feishu.cn/) 创建应用
2. 配置应用权限和重定向 URL
3. 填入 `FEISHU_APP_ID` 和 `FEISHU_APP_SECRET`
4. 重定向 URL 格式: `https://your-domain.com/auth/callback`

## 目录结构

```
漏洞管理平台/
├── docker-compose.yml      # Docker Compose 配置
├── install.sh              # Linux/macOS 一键安装脚本
├── install.bat             # Windows 一键安装脚本
├── .env.production.template # 环境变量模板
├── README.md               # 本文件
├── DEPLOY.md               # 详细部署文档
├── vmp-backend/            # 后端源码
│   ├── Dockerfile
│   ├── requirements.txt
│   ├── alembic/            # 数据库迁移
│   ├── app/                # 应用代码
│   └── scripts/            # 工具脚本
└── vmp-frontend/          # 前端源码
    ├── Dockerfile
    ├── nginx.conf          # Nginx 配置
    ├── package.json
    └── src/                # Vue 源码
```

## 安全建议

1. **修改默认密码**: 首次部署后立即修改所有默认密码
2. **JWT 密钥**: 使用强随机密钥，建议 64+ 字符
3. **数据库密码**: PostgreSQL 密码使用强随机字符串
4. **网络访问**: 生产环境建议使用 HTTPS，可在前端加一层 Nginx 反向代理
5. **定期备份**: 定期备份 PostgreSQL 和 Elasticsearch 数据

## 数据备份

```bash
# 备份 PostgreSQL
docker compose exec -T postgres pg_dump -U vmp vmp > backup_$(date +%Y%m%d).sql

# 备份 Elasticsearch
curl -s http://localhost:9200/_snapshot/backup -X PUT -d '{"type":"fs","settings":{"location":"/usr/share/elasticsearch/backup"}}'
curl -s http://localhost:9200/_snapshot/backup/snapshot_$(date +%Y%m%d)?wait_for_completion=true -X PUT

# 恢复备份
docker compose exec -T postgres psql -U vmp vmp < backup_20240101.sql
```

## 故障排查

### 服务启动失败

```bash
# 查看详细日志
docker compose logs backend
docker compose logs postgres
```

### 数据库连接失败

```bash
# 检查 PostgreSQL 状态
docker compose ps postgres
docker compose exec postgres pg_isready -U vmp
```

### 前端无法访问 API

```bash
# 检查后端是否正常
curl http://localhost:8000/health

# 检查 Nginx 日志
docker compose logs frontend
```

## License

MIT License
