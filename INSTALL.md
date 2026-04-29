# VMP 漏洞管理平台 - 安装指引

## 📋 环境要求

| 组件 | 最低配置 | 推荐配置 |
|------|---------|---------|
| CPU | 2 核 | 4 核+ |
| 内存 | 4 GB | 8 GB+ |
| 磁盘 | 20 GB | 50 GB+ |
| Docker | 20.10+ | 最新稳定版 |
| Docker Compose | 2.0+ | 最新稳定版 |

### 安装 Docker

**Linux (Ubuntu/Debian):**
```bash
curl -fsSL https://get.docker.com | sh
sudo usermod -aG docker $USER
```

**Windows:**
下载安装 [Docker Desktop](https://docs.docker.com/desktop/install/windows-install/)

**macOS:**
下载安装 [Docker Desktop](https://docs.docker.com/desktop/install/mac-install/)

---

## 🚀 一键安装

### 方式一：Linux/macOS

```bash
# 克隆项目
git clone https://github.com/zhaopoint/vmp.git
cd vmp

# 运行安装脚本
chmod +x install.sh
./install.sh
```

### 方式二：Windows

```powershell
# 在 PowerShell 中
git clone https://github.com/zhaopoint/vmp.git
cd vmp
.\install.bat
```

### 方式三：手动部署

```bash
# 1. 克隆项目
git clone https://github.com/zhaopoint/vmp.git
cd vmp

# 2. 创建配置文件
cp .env.production.template .env
# 编辑 .env 填写真实值 (至少修改 JWT_SECRET_KEY)

# 3. 启动服务
docker compose up -d --build

# 4. 等待服务就绪 (约2-3分钟)
docker compose ps

# 5. 执行数据库迁移
docker compose exec backend python -m alembic upgrade head

# 6. 查看日志确认启动成功
docker compose logs -f backend
```

---

## ⚙️ 必需配置项

编辑 `.env` 文件：

```bash
# 必须修改：JWT 签名密钥 (至少32字符)
JWT_SECRET_KEY=your-very-secure-secret-key-here-change-this

# 可选修改：PostgreSQL 密码
POSTGRES_PASSWORD=your_postgres_password
```

### 完整配置说明

| 变量 | 说明 | 必填 | 默认值 |
|------|------|------|--------|
| `JWT_SECRET_KEY` | JWT 签名密钥 (≥32字符) | ✅ | - |
| `POSTGRES_PASSWORD` | PostgreSQL 数据库密码 | ❌ | 自动生成 |
| `APP_TITLE` | 应用显示名称 | ❌ | VMP漏洞管理平台 |
| `FEISHU_APP_ID` | 飞书应用 App ID | ❌ | - |
| `FEISHU_APP_SECRET` | 飞书应用 Secret | ❌ | - |

---

## 🌐 访问服务

安装完成后，访问以下地址：

| 服务 | 地址 |
|------|------|
| **前端界面** | http://localhost |
| **后端 API** | http://localhost:8000/api/v1 |
| **API 文档** | http://localhost:8000/docs |
| **健康检查** | http://localhost:8000/health |

---

## 🔧 常用运维命令

### 查看服务状态
```bash
docker compose ps
```

### 查看日志
```bash
# 所有服务
docker compose logs -f

# 指定服务
docker compose logs -f backend
docker compose logs -f frontend
docker compose logs -f postgres
```

### 重启服务
```bash
docker compose restart
docker compose restart backend  # 只重启后端
```

### 停止服务
```bash
docker compose down        # 停止并保留数据
docker compose down -v     # 停止并删除数据(慎用!)
```

### 更新代码后重新部署
```bash
git pull
docker compose up -d --build
docker compose exec backend python -m alembic upgrade head
```

### 数据库迁移
```bash
# 执行迁移
docker compose exec backend python -m alembic upgrade head

# 查看当前版本
docker compose exec backend python -m alembic current

# 创建新迁移
docker compose exec backend python -m alembic revision --autogenerate -m "描述"
```

---

## 🔐 安全配置

### 1. 修改默认密码

首次部署后，立即在界面修改管理员密码。

### 2. 使用 HTTPS

生产环境建议使用 HTTPS：

```nginx
# 添加到 nginx 配置
server {
    listen 443 ssl http2;
    server_name your-domain.com;

    ssl_certificate /path/to/cert.pem;
    ssl_certificate_key /path/to/key.pem;

    # ... 其他配置
}
```

### 3. 防火墙设置

仅开放必要端口：

| 端口 | 用途 | 建议 |
|------|------|------|
| 80 | HTTP | 内网可访问 |
| 443 | HTTPS | 公网访问 |
| 22 | SSH | 仅管理员 |

---

## 📊 数据备份

### 备份 PostgreSQL
```bash
# 备份数据库
docker compose exec -T postgres pg_dump -U vmp vmp > backup_$(date +%Y%m%d).sql

# 恢复数据库
docker compose exec -T postgres psql -U vmp vmp < backup_20240101.sql
```

### 备份 Elasticsearch
```bash
# 创建快照仓库
curl -X PUT "localhost:9200/_snapshot/backup" \
  -H 'Content-Type: application/json' \
  -d '{"type":"fs","settings":{"location":"/usr/share/elasticsearch/backup"}}'

# 创建快照
curl -X PUT "localhost:9200/_snapshot/backup/snapshot_$(date +%Y%m%d)?wait_for_completion=true"
```

---

## 🐛 故障排查

### 服务启动失败

```bash
# 查看详细日志
docker compose logs backend --tail=100

# 检查端口占用
netstat -tlnp | grep -E '8000|5432|6379|9200'
```

### 数据库连接失败

```bash
# 检查 PostgreSQL 状态
docker compose ps postgres
docker compose exec postgres pg_isready -U vmp

# 查看 PostgreSQL 日志
docker compose logs postgres
```

### 前端无法访问 API

```bash
# 检查后端是否正常
curl http://localhost:8000/health

# 检查 Nginx 日志
docker compose logs frontend
```

### 内存不足

```bash
# 查看资源使用
docker stats

# 增加 Docker 内存限制 (Docker Desktop -> Settings -> Resources)
```

---

## 📁 项目结构

```
vmp/
├── docker-compose.yml      # Docker Compose 配置
├── install.sh              # Linux/macOS 一键安装脚本
├── install.bat             # Windows 一键安装脚本
├── .env.production.template # 环境变量模板
├── README.md               # 项目说明
├── INSTALL.md              # 本安装指引
│
├── vmp-backend/            # 后端源码
│   ├── Dockerfile          # 后端镜像构建
│   ├── requirements.txt    # Python 依赖
│   ├── alembic/            # 数据库迁移
│   ├── app/                # 应用代码
│   │   ├── api/            # API 路由
│   │   ├── core/           # 核心模块
│   │   ├── model/          # 数据模型
│   │   ├── schema/         # Pydantic 模型
│   │   ├── service/        # 业务逻辑
│   │   └── tasks/          # Celery 任务
│   └── scripts/            # 工具脚本
│
└── vmp-frontend/          # 前端源码
    ├── Dockerfile          # 前端镜像构建
    ├── nginx.conf          # Nginx 配置
    ├── package.json        # Node 依赖
    └── src/                # Vue 源码
```

---

## 🔗 相关链接

- [GitHub 仓库](https://github.com/zhaopoint/vmp)
- [API 文档](http://localhost:8000/docs)
- [飞书开放平台](https://open.feishu.cn/)
- [Docker 官方文档](https://docs.docker.com/)
- [Docker Compose 官方文档](https://docs.docker.com/compose/)

---

## 💬 获取帮助

如有问题，请提交 [GitHub Issue](https://github.com/zhaopoint/vmp/issues)
