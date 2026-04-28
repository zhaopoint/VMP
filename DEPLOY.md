# VMP 漏洞管理平台 - 生产部署文档

> **版本**: Phase 1 MVP (v1.0.0)  
> **更新日期**: 2026-04-07  
> **目标读者**: 运维工程师 / 安全团队

---

## 目录

1. [架构概览](#1-架构概览)
2. [服务器要求](#2-服务器要求)
3. [基础设施部署 (Docker)](#3-基础设施部署-docker)
4. [后端部署](#4-后端部署)
5. [前端部署](#5-前端部署)
6. [Nginx 反向代理配置](#6-nginx-反向代理配置)
7. [Celery 异步任务](#7-celery-异步任务)
8. [Systemd 服务管理](#8-systemd-服务管理)
9. [SSL/TLS 证书](#9-ssltls-证书)
10. [飞书应用配置](#10-飞书应用配置)
11. [环境变量清单](#11-环境变量清单)
12. [日常运维](#12-日常运维)
13. [故障排查](#13-故障排查)
14. [安全加固清单](#14-安全加固清单)

---

## 1. 架构概览

```
                    ┌──────────────┐
                    │   Nginx      │
                    │  (443/80)    │
                    └──────┬───────┘
                           │
              ┌────────────┴────────────┐
              ▼                         ▼
     ┌────────────────┐       ┌────────────────┐
     │  前端静态文件    │       │  /api/*        │
     │  Vue3 SPA      │       │  反向代理       │
     └────────────────┘       └───────┬────────┘
                                      ▼
                             ┌────────────────┐
                             │  FastAPI       │
                             │  (Uvicorn)     │
                             │  :8000         │
                             └──┬────┬────┬───┘
                                │    │    │
                    ┌───────────┘    │    └───────────┐
                    ▼                ▼                 ▼
              ┌──────────┐   ┌──────────┐      ┌──────────────┐
              │ PostgreSQL│   │  Redis   │      │ Elasticsearch│
              │  :5432    │   │  :6379   │      │    :9200     │
              └──────────┘   └──────────┘      └──────────────┘
                                  │
                                  ▼
                           ┌──────────────┐
                           │   Celery     │
                           │  Worker      │
                           │  (定时同步)   │
                           └──────────────┘
```

---

## 2. 服务器要求

### 2.1 最低配置（测试/小团队）

| 项目 | 要求 |
|------|------|
| CPU | 2 核 |
| 内存 | 4 GB |
| 磁盘 | 50 GB SSD |
| 操作系统 | Ubuntu 22.04 LTS / CentOS 8+ / Debian 12 |
| Python | 3.11+ |
| Node.js | 18+（仅构建时需要） |
| Docker | 24+（运行基础设施） |

### 2.2 推荐配置（生产）

| 项目 | 要求 |
|------|------|
| CPU | 4 核+ |
| 内存 | 8 GB+（ES 吃内存，建议单独分配 2GB+） |
| 磁盘 | 200 GB+ SSD（ES 数据增长快） |
| 网络 | 内网互通，443 端口对外 |

---

## 3. 基础设施部署 (Docker)

项目自带 `vmp-backend/docker-compose.yml`，包含 PostgreSQL / Redis / Elasticsearch 三个基础服务。

### 3.1 拉取代码

```bash
git clone <repo-url> /opt/vmp
cd /opt/vmp
```

### 3.2 修改基础设施密码

**生产环境必须修改默认密码！** 编辑 `vmp-backend/docker-compose.yml`：

```yaml
services:
  postgres:
    environment:
      POSTGRES_PASSWORD: <生成一个强密码，如: pg_VMP_2026_xK9#mQ2>

  redis:
    # 添加密码认证
    command: redis-server --requirepass <Redis强密码>
```

### 3.3 启动基础设施

```bash
cd /opt/vmp/vmp-backend
docker compose up -d

# 验证服务状态
docker compose ps
docker compose logs -f  # 确认三个服务都 healthy
```

健康检查通过后，三个服务就绪：
- PostgreSQL: `localhost:5432`
- Redis: `localhost:6379`
- Elasticsearch: `localhost:9200`

---

## 4. 后端部署

### 4.1 创建虚拟环境 & 安装依赖

```bash
cd /opt/vmp/vmp-backend

python3.11 -m venv /opt/vmp/venv
source /opt/vmp/venv/bin/activate

pip install -r requirements.txt
```

### 4.2 配置环境变量

```bash
# 复制模板
cp .env.example .env

# 编辑生产配置
vim .env
```

**必须修改的关键配置**（完整清单见[第 11 节](#11-环境变量清单)）：

```env
# ═══ 生产环境必须修改 ═══
DEBUG=false
POSTGRES_PASSWORD=<与 docker-compose.yml 中一致>
REDIS_PASSWORD=<与 docker-compose.yml 中一致>
JWT_SECRET_KEY=<生成随机密钥，至少32字符>
FEISHU_APP_ID=<飞书应用 App ID>
FEISHU_APP_SECRET=<飞书应用 App Secret>
FEISHU_REDIRECT_URI=https://vmp.yourdomain.com/auth/callback

# ═══ 生产推荐配置 ═══
LOG_FORMAT=json
LOG_LEVEL=INFO
```

生成 JWT 密钥：

```bash
python3 -c "import secrets; print(secrets.token_urlsafe(48))"
```

### 4.3 数据库迁移

```bash
source /opt/vmp/venv/bin/activate
cd /opt/vmp/vmp-backend

python scripts/init_db.py
```

### 4.4 验证后端启动

```bash
# 先手动测试
cd /opt/vmp/vmp-backend
source /opt/vmp/venv/bin/activate
python -m uvicorn main:app --host 127.0.0.1 --port 8000

# 另一个终端验证
curl http://127.0.0.1:8000/health
# 预期: {"status":"ok","version":"1.0.0","timestamp":...}
```

---

## 5. 前端部署

### 5.1 安装依赖 & 构建

前端构建只需要 Node.js，运行时不需要：

```bash
cd /opt/vmp/vmp-frontend

npm ci
npm run build
```

构建产物在 `vmp-frontend/dist/` 目录。

### 5.2 配置生产环境变量

构建前，编辑 `vmp-frontend/.env.production`：

```env
VITE_API_BASE_URL=https://vmp.yourdomain.com/api/v1
VITE_FEISHU_APP_ID=<飞书应用 App ID>
VITE_FEISHU_AUTH_URL=https://open.feishu.cn/open-apis/authen/v1/authorize?app_id=<APP_ID>&redirect_uri=https%3A%2F%2Fvmp.yourdomain.com%2Fauth%2Fcallback&response_type=code
VITE_APP_TITLE=VMP 漏洞管理平台
```

> ⚠️ 修改 `.env.production` 后需要**重新构建**才能生效。

---

## 6. Nginx 反向代理配置

### 6.1 安装 Nginx

```bash
# Ubuntu/Debian
apt install nginx -y

# CentOS
yum install nginx -y
```

### 6.2 创建站点配置

```bash
vim /etc/nginx/sites-available/vmp.conf
```

```nginx
server {
    listen 80;
    server_name vmp.yourdomain.com;

    # HTTP -> HTTPS 重定向
    return 301 https://$server_name$request_uri;
}

server {
    listen 443 ssl http2;
    server_name vmp.yourdomain.com;

    # ── SSL 证书（Let's Encrypt 或自签） ──
    ssl_certificate     /etc/nginx/ssl/vmp.crt;
    ssl_certificate_key /etc/nginx/ssl/vmp.key;
    ssl_protocols       TLSv1.2 TLSv1.3;
    ssl_ciphers         HIGH:!aNULL:!MD5;

    # ── 安全头 ──
    add_header X-Frame-Options "SAMEORIGIN" always;
    add_header X-Content-Type-Options "nosniff" always;
    add_header X-XSS-Protection "1; mode=block" always;
    add_header Strict-Transport-Security "max-age=31536000; includeSubDomains" always;

    # ── 前端静态文件 ──
    root /opt/vmp/vmp-frontend/dist;
    index index.html;

    # 静态资源缓存（Vite 构建的带 hash 文件）
    location /assets/ {
        expires 1y;
        add_header Cache-Control "public, immutable";
        try_files $uri =404;
    }

    # Vue Router history 模式 fallback
    location / {
        try_files $uri $uri/ /index.html;
    }

    # ── API 反向代理 ──
    location /api/ {
        proxy_pass http://127.0.0.1:8000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;

        # WebSocket 支持（可选，未来实时功能用）
        proxy_http_version 1.1;
        proxy_set_header Upgrade $http_upgrade;
        proxy_set_header Connection "upgrade";

        # 超时设置（漏洞扫描同步可能较慢）
        proxy_read_timeout 120s;
        proxy_send_timeout 120s;

        # 文件上传大小限制（渗透报告上传）
        client_max_body_size 50m;
    }

    # ── 健康检查（不走认证） ──
    location /health {
        proxy_pass http://127.0.0.1:8000;
        access_log off;
    }

    # ── 禁止访问隐藏文件 ──
    location ~ /\. {
        deny all;
        access_log off;
        log_not_found off;
    }

    # ── Gzip 压缩 ──
    gzip on;
    gzip_types text/plain text/css application/json application/javascript text/xml;
    gzip_min_length 1024;
}
```

### 6.3 启用站点

```bash
ln -sf /etc/nginx/sites-available/vmp.conf /etc/nginx/sites-enabled/
rm -f /etc/nginx/sites-enabled/default

# 检查配置语法
nginx -t

# 重载
systemctl reload nginx
```

---

## 7. Celery 异步任务

VMP 使用 Celery + Redis 处理异步任务（漏洞同步、飞书推送等）。

### 7.1 启动 Celery Worker

```bash
source /opt/vmp/venv/bin/activate
cd /opt/vmp/vmp-backend

# Worker（处理异步任务）
celery -A app.tasks worker \
    --loglevel=info \
    --concurrency=4 \
    --max-tasks-per-child=1000 \
    -Q default

# Beat（定时任务调度，如漏洞同步）
celery -A app.tasks beat \
    --loglevel=info
```

> 生产环境建议通过 Systemd 管理（见第 8 节）。

---

## 8. Systemd 服务管理

### 8.1 VMP 后端服务

```bash
vim /etc/systemd/system/vmp-backend.service
```

```ini
[Unit]
Description=VMP Backend (FastAPI/Uvicorn)
After=network.target docker.service
Requires=docker.service

[Service]
Type=simple
User=www-data
Group=www-data
WorkingDirectory=/opt/vmp/vmp-backend
Environment="PATH=/opt/vmp/venv/bin"
ExecStart=/opt/vmp/venv/bin/python -m uvicorn main:app \
    --host 127.0.0.1 \
    --port 8000 \
    --workers 4 \
    --log-level info
Restart=always
RestartSec=5

[Install]
WantedBy=multi-user.target
```

### 8.2 Celery Worker 服务

```bash
vim /etc/systemd/system/vmp-celery.service
```

```ini
[Unit]
Description=VMP Celery Worker
After=network.target redis.service

[Service]
Type=simple
User=www-data
Group=www-data
WorkingDirectory=/opt/vmp/vmp-backend
Environment="PATH=/opt/vmp/venv/bin"
ExecStart=/opt/vmp/venv/bin/celery -A app.tasks worker \
    --loglevel=info \
    --concurrency=4 \
    --max-tasks-per-child=1000 \
    --queues=default
Restart=always
RestartSec=10

[Install]
WantedBy=multi-user.target
```

### 8.3 Celery Beat 服务（定时调度）

```bash
vim /etc/systemd/system/vmp-beat.service
```

```ini
[Unit]
Description=VMP Celery Beat
After=network.target redis.service

[Service]
Type=simple
User=www-data
Group=www-data
WorkingDirectory=/opt/vmp/vmp-backend
Environment="PATH=/opt/vmp/venv/bin"
ExecStart=/opt/vmp/venv/bin/celery -A app.tasks beat \
    --loglevel=info
Restart=always
RestartSec=10

[Install]
WantedBy=multi-user.target
```

### 8.4 启用并启动所有服务

```bash
systemctl daemon-reload

# 启用开机自启
systemctl enable vmp-backend vmp-celery vmp-beat

# 启动服务
systemctl start vmp-backend vmp-celery vmp-beat

# 检查状态
systemctl status vmp-backend
systemctl status vmp-celery
systemctl status vmp-beat

# 查看日志
journalctl -u vmp-backend -f
journalctl -u vmp-celery -f
```

---

## 9. SSL/TLS 证书

### 方案 A: Let's Encrypt (推荐)

```bash
# 安装 certbot
apt install certbot python3-certbot-nginx -y

# 获取证书（自动配置 Nginx）
certbot --nginx -d vmp.yourdomain.com

# 自动续期（certbot 已自动添加 cron）
certbot renew --dry-run
```

### 方案 B: 自签证书（内网使用）

```bash
mkdir -p /etc/nginx/ssl
openssl req -x509 -nodes -days 365 \
    -newkey rsa:2048 \
    -keyout /etc/nginx/ssl/vmp.key \
    -out /etc/nginx/ssl/vmp.crt \
    -subj "/CN=vmp.yourdomain.com"
```

---

## 10. 飞书应用配置

### 10.1 创建飞书企业自建应用

1. 登录 [飞书开放平台](https://open.feishu.cn/) → 创建企业自建应用
2. 获取 **App ID** 和 **App Secret**
3. 配置 **重定向 URL**：`https://vmp.yourdomain.com/auth/callback`
4. 权限申请（所需最小权限集）：

| 权限 | 说明 |
|------|------|
| `contact:user.id:readonly` | 获取用户 user_id / open_id |
| `im:message:send_as_bot` | 以机器人身份发送消息 |
| `im:chat:readonly` | 获取群聊信息 |

### 10.2 发布应用

1. 权限审批通过后，创建应用版本并发布
2. 获取安全值班群的 `chat_id`（通过飞书 API 或群设置获取）
3. 将 `chat_id` 填入后端环境变量 `FEISHU_ALERT_GROUP_ID`

### 10.3 配置长亭洞态 X（可选）

1. 登录长亭洞态 X 管理后台
2. 生成 API Key
3. 在 VMP 系统的扫描器管理页面添加洞态 X 适配器
4. 配置 Webhook 回调地址：`https://vmp.yourdomain.com/api/v1/webhook/dongtai`

---

## 11. 环境变量清单

### 后端 (`vmp-backend/.env`)

| 变量 | 示例值 | 说明 | 生产必改 |
|------|--------|------|---------|
| `DEBUG` | `false` | 调试模式（关闭 Swagger 文档） | ✅ |
| `APP_NAME` | `VMP - 漏洞管理平台` | 应用名称 | |
| `HOST` | `0.0.0.0` | 监听地址 | |
| `PORT` | `8000` | 监听端口 | |
| `POSTGRES_HOST` | `localhost` | PG 地址 | |
| `POSTGRES_PORT` | `5432` | PG 端口 | |
| `POSTGRES_USER` | `vmp` | PG 用户名 | |
| `POSTGRES_PASSWORD` | `Str0ng_P@ss!2026` | PG 密码 | ✅ |
| `POSTGRES_DB` | `vmp` | PG 数据库名 | |
| `REDIS_HOST` | `localhost` | Redis 地址 | |
| `REDIS_PORT` | `6379` | Redis 端口 | |
| `REDIS_DB` | `0` | Redis DB 编号 | |
| `REDIS_PASSWORD` | `r3d1s_S3cret!` | Redis 密码 | ✅ |
| `JWT_SECRET_KEY` | `随机48字符` | JWT 签名密钥 | ✅ |
| `JWT_ACCESS_TOKEN_EXPIRE_MINUTES` | `60` | Access Token 有效期(分) | |
| `JWT_REFRESH_TOKEN_EXPIRE_DAYS` | `7` | Refresh Token 有效期(天) | |
| `FEISHU_APP_ID` | `cli_a1b2c3d4e5` | 飞书 App ID | ✅ |
| `FEISHU_APP_SECRET` | `xxxxxxxxx` | 飞书 App Secret | ✅ |
| `FEISHU_REDIRECT_URI` | `https://vmp.xxx.com/auth/callback` | OAuth 回调 URL | ✅ |
| `FEISHU_ALERT_GROUP_ID` | `oc_xxxxx` | 安全值班群 chat_id | ✅ |
| `FEISHU_DIRECTOR_OPEN_ID` | `ou_xxxxx` | 安全总监 open_id | |
| `ES_HOST` | `http://localhost:9200` | ES 地址 | |
| `ES_INDEX_PREFIX` | `vmp` | ES 索引前缀 | |
| `LOG_LEVEL` | `INFO` | 日志级别 | |
| `LOG_FORMAT` | `json` | 日志格式（json 便于 ELK 接入） | ✅ |

### 前端 (`vmp-frontend/.env.production`)

| 变量 | 示例值 | 说明 |
|------|--------|------|
| `VITE_API_BASE_URL` | `https://vmp.yourdomain.com/api/v1` | API 基础 URL |
| `VITE_FEISHU_APP_ID` | `cli_a1b2c3d4e5` | 飞书 App ID（非空则走飞书登录） |
| `VITE_FEISHU_AUTH_URL` | `https://open.feishu.cn/...` | 飞书授权完整 URL |
| `VITE_APP_TITLE` | `VMP 漏洞管理平台` | 浏览器标签页标题 |

> ⚠️ 前端环境变量是**构建时注入**的，修改后需要重新 `npm run build`。

---

## 12. 日常运维

### 12.1 一键部署脚本（首次）

```bash
#!/bin/bash
set -e

VMP_DIR=/opt/vmp

echo "=== 1. 启动基础设施 ==="
cd $VMP_DIR/vmp-backend
docker compose up -d
echo "等待服务健康..."
sleep 15

echo "=== 2. 安装后端依赖 ==="
source $VMP_DIR/venv/bin/activate
cd $VMP_DIR/vmp-backend
pip install -r requirements.txt

echo "=== 3. 数据库迁移 ==="
python scripts/init_db.py

echo "=== 4. 构建前端 ==="
cd $VMP_DIR/vmp-frontend
npm ci
npm run build

echo "=== 5. 启动服务 ==="
systemctl daemon-reload
systemctl restart vmp-backend vmp-celery vmp-beat
systemctl reload nginx

echo "=== 6. 验证 ==="
sleep 3
curl -sf http://127.0.0.1:8000/health && echo "✅ 后端健康" || echo "❌ 后端异常"
curl -sf https://vmp.yourdomain.com/health && echo "✅ Nginx 代理正常" || echo "❌ Nginx 异常"

echo "=== 部署完成 ==="
```

### 12.2 版本更新流程

```bash
cd /opt/vmp
git pull origin main

# 后端
source /opt/vmp/venv/bin/activate
cd vmp-backend
pip install -r requirements.txt
python scripts/init_db.py
systemctl restart vmp-backend vmp-celery vmp-beat

# 前端
cd ../vmp-frontend
npm ci
npm run build
systemctl reload nginx
```

### 12.3 数据库备份

```bash
# 手动备份
docker exec vmp-postgres pg_dump -U vmp vmp > /opt/vmp/backup/vmp_$(date +%Y%m%d_%H%M%S).sql

# 自动备份（crontab，每天凌晨3点）
crontab -e
# 添加：0 3 * * * docker exec vmp-postgres pg_dump -U vmp vmp | gzip > /opt/vmp/backup/vmp_$(date +\%Y\%m\%d).sql.gz
```

### 12.4 日志管理

```bash
# 后端日志（systemd journal）
journalctl -u vmp-backend -f --since "1 hour ago"

# Celery 日志
journalctl -u vmp-celery -f

# Nginx 访问日志
tail -f /var/log/nginx/vmp_access.log

# Nginx 错误日志
tail -f /var/log/nginx/vmp_error.log

# Docker 基础设施日志
cd /opt/vmp/vmp-backend && docker compose logs -f postgres
```

---

## 13. 故障排查

### 13.1 后端启动失败

```bash
# 检查服务状态
systemctl status vmp-backend

# 查看详细日志
journalctl -u vmp-backend -n 100 --no-pager

# 常见原因：
# 1. 数据库连接失败 → 检查 PG 是否启动、密码是否一致
# 2. Redis 连接失败 → 检查 Redis 是否启动、密码是否设置
# 3. 端口占用 → ss -tlnp | grep 8000
# 4. 依赖缺失 → source venv && pip install -r requirements.txt
```

### 13.2 前端白屏 / API 404

```bash
# 检查 Nginx 配置
nginx -t

# 检查静态文件是否存在
ls -la /opt/vmp/vmp-frontend/dist/

# 检查 API 代理
curl -v https://vmp.yourdomain.com/api/v1/health

# 常见原因：
# 1. .env.production 中 VITE_API_BASE_URL 配置错误
# 2. 前端未构建（dist/ 为空）
# 3. Nginx try_files 配置遗漏（Vue Router 404）
```

### 13.3 飞书登录失败

```bash
# 检查后端日志中的飞书 OAuth 错误
journalctl -u vmp-backend | grep -i feishu

# 常见原因：
# 1. FEISHU_APP_ID / SECRET 配置错误
# 2. FEISHU_REDIRECT_URI 与飞书后台不一致
# 3. 应用未发布或权限未审批
# 4. 前端 VITE_FEISHU_APP_ID 为空（走了 mock 模式）
```

### 13.4 Celery 任务不执行

```bash
systemctl status vmp-celery vmp-beat

# 检查 Redis 连接
redis-cli -a <password> ping

# 查看已注册任务
cd /opt/vmp/vmp-backend
source /opt/vmp/venv/bin/activate
celery -A app.tasks inspect registered
```

### 13.5 Elasticsearch 不可用

```bash
# 检查 ES 容器状态
docker ps | grep vmp-es

# 检查 ES 健康状态
curl http://localhost:9200/_cluster/health?pretty

# 常见原因：
# 1. 内存不足（JVM OOM）→ 调整 ES_JAVA_OPTS
# 2. 磁盘空间不足 → docker system prune
# 3. vm.max_map_count 未设置 → sysctl -w vm.max_map_count=262144
```

---

## 14. 安全加固清单

### 部署前必检

- [x] `DEBUG=false`（关闭 Swagger 文档暴露）
- [x] `JWT_SECRET_KEY` 使用随机强密钥（非默认值）
- [x] `POSTGRES_PASSWORD` 使用强密码（非默认值）
- [x] `REDIS_PASSWORD` 已设置（非空）
- [x] `FEISHU_APP_SECRET` 未硬编码在代码中
- [x] `.env` 文件权限 `600`（仅 owner 可读写）
- [x] 数据库端口 `5432` 仅监听内网（docker compose 未暴露到公网）
- [x] Redis 端口 `6379` 仅监听内网
- [x] ES 端口 `9200` 仅监听内网
- [x] Nginx 配置了安全头（X-Frame-Options / CSP / HSTS）
- [x] SSL/TLS 证书有效，禁用了弱加密套件
- [x] 飞书应用仅授权了最小必要权限

### 系统层面

```bash
# 限制 .env 文件权限
chmod 600 /opt/vmp/vmp-backend/.env

# 设置 ES 内存参数
echo "vm.max_map_count=262144" >> /etc/sysctl.conf
sysctl -p

# 防火墙（仅暴露 80/443）
ufw allow 80/tcp
ufw allow 443/tcp
ufw enable

# 文件上传限制已在 Nginx 中配置
# client_max_body_size 50m;
```

---

## 附录 A: 端口汇总

| 服务 | 端口 | 对外 | 说明 |
|------|------|------|------|
| Nginx | 80/443 | ✅ | HTTPS 入口 |
| FastAPI | 8000 | ❌ | 仅 127.0.0.1 |
| PostgreSQL | 5432 | ❌ | Docker 内网 |
| Redis | 6379 | ❌ | Docker 内网 |
| Elasticsearch | 9200 | ❌ | Docker 内网 |

## 附录 B: API 端点汇总

| 方法 | 路径 | 说明 |
|------|------|------|
| `GET` | `/health` | 健康检查（无需认证） |
| `GET` | `/api/health` | API 健康检查（无需认证） |
| `POST` | `/api/v1/auth/feishu` | 飞书 OAuth 登录 |
| `POST` | `/api/v1/auth/refresh` | 刷新 Token |
| `GET/POST/PUT/DELETE` | `/api/v1/vulns/*` | 漏洞 CRUD |
| `POST` | `/api/v1/vulns/batch` | 批量操作 |
| `GET/POST/PUT/DELETE` | `/api/v1/assets/*` | 资产管理 |
| `GET/POST/PUT/DELETE` | `/api/v1/scanners/*` | 扫描器管理 |
| `POST` | `/api/v1/scanners/{id}/sync` | 手动触发同步 |
| `POST` | `/api/v1/webhook/dongtai` | 长亭 Webhook |
| `GET` | `/api/v1/stats/overview` | 概览统计 |
| `GET` | `/api/v1/stats/trend` | 趋势统计 |
| `GET` | `/api/v1/stats/by_severity` | 等级分布 |
| `GET` | `/api/v1/stats/by_source` | 来源分布 |
| `GET` | `/api/v1/stats/top_unfixed` | Top 未修复 |
| `GET` | `/api/v1/audit-logs` | 审计日志 |

---

*VMP 漏洞管理平台 - 部署文档 v1.0 | Phase 1 MVP*
