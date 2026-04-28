# VMP 漏洞管理平台 - 快速部署指南

> **环境**: Ubuntu 24.04 / 2C8G50G
> **预计耗时**: 20 分钟
> **版本**: Phase 1 MVP

---

## 部署流程一览

```
安装基础软件 → 传代码到服务器 → 启动基础设施(PG/Redis/ES)
→ 配置环境变量 → 初始化数据库 → 构建前端 → 配置 Nginx → 启动后端 → 完成
```

---

## 第一步：安装基础软件（约 5 分钟）

SSH 登录服务器后执行：

```bash
# 1) 更新系统 & 安装基础工具
sudo apt update && sudo apt upgrade -y
sudo apt install -y git curl nginx python3.12 python3.12-venv python3-pip

# 2) 安装 Docker（基础设施 PG/Redis/ES 用 Docker 跑）
sudo install -m 0755 -d /etc/apt/keyrings
curl -fsSL https://download.docker.com/linux/ubuntu/gpg | sudo gpg --dearmor -o /etc/apt/keyrings/docker.gpg
echo "deb [arch=$(dpkg --print-architecture) signed-by=/etc/apt/keyrings/docker.gpg] https://download.docker.com/linux/ubuntu $(. /etc/os-release && echo $VERSION_CODENAME) stable" | sudo tee /etc/apt/sources.list.d/docker.list
sudo apt update && sudo apt install -y docker-ce docker-ce-cli docker-compose-plugin
sudo usermod -aG docker $USER
# 重新登录 SSH 使 docker 组生效

# 3) 安装 Node.js 20（构建前端用）
curl -fsSL https://deb.nodesource.com/setup_20.x | sudo -E bash -
sudo apt install -y nodejs

# 4) 设置 ES 需要的内核参数（重启后也生效）
echo "vm.max_map_count=262144" | sudo tee -a /etc/sysctl.conf
sudo sysctl -p
```

---

## 第二步：传代码到服务器

**方式 A - Git clone（推荐）**：
```bash
cd /opt
sudo git clone <你的仓库地址> vmp
sudo chown -R $USER:$USER /opt/vmp
```

**方式 B - 本地打包上传**：
```bash
# 在 Windows 上，用 scp 或其他工具把代码传到服务器
# 例如在 PowerShell:
scp -r E:\漏洞管理平台 user@服务器IP:/opt/vmp
```

---

## 第三步：启动基础设施（PG / Redis / ES）

> ⚠️ 2C8G 内存紧张，ES 限制为 512M。如果内存不够可以暂时去掉 ES（不影响核心功能）。

```bash
cd /opt/vmp/vmp-backend

# 修改密码！把 docker-compose.yml 中的密码改成你自己的
# 重点改：POSTGRES_PASSWORD（两处要一致：docker-compose.yml 和 .env）
vim docker-compose.yml
```

需要改的密码（在 `docker-compose.yml` 中）：

```yaml
# postgres 服务
POSTGRES_PASSWORD: 改成你的强密码    # 例如: pgVmp2026!xK9

# redis 服务，加一行 command:
command: redis-server --requirepass 改成你的Redis密码   # 例如: rdVmp2026!mQ3

# elasticsearch 服务，确认内存限制（2C8G 只能给 512M）
ES_JAVA_OPTS=-Xms512m -Xmx512m
```

启动：

```bash
cd /opt/vmp/vmp-backend
docker compose up -d

# 等待服务就绪（约 30 秒）
sleep 30
docker compose ps    # 确认三个服务都是 Up 状态
```

验证：
```bash
# PostgreSQL
docker exec vmp-postgres pg_isready -U vmp
# Redis（如果有密码）
docker exec vmp-redis redis-cli -a 你的Redis密码 ping
# Elasticsearch
curl -s http://localhost:9200/_cluster/health | head -5
```

---

## 第四步：配置后端环境变量

```bash
cd /opt/vmp/vmp-backend
cp .env .env.backup   # 先备份原来的

# 生成 JWT 密钥
JWT_KEY=$(python3 -c "import secrets; print(secrets.token_urlsafe(48))")
echo "生成的 JWT 密钥: $JWT_KEY"

# 编辑 .env，改成以下内容（填入你的实际值）
vim .env
```

`.env` 内容（直接复制后修改标 ★ 的项）：

```env
# ── 生产环境 ──
DEBUG=false
APP_NAME="VMP - 漏洞管理平台"
LOG_LEVEL=INFO
LOG_FORMAT=json

# ── Server ──
HOST=127.0.0.1
PORT=8000

# ── PostgreSQL（密码要与 docker-compose.yml 一致）★
POSTGRES_HOST=localhost
POSTGRES_PORT=5432
POSTGRES_USER=vmp
POSTGRES_PASSWORD=改成你的PG密码
POSTGRES_DB=vmp

# ── Redis（密码要与 docker-compose.yml 一致）★
REDIS_HOST=localhost
REDIS_PORT=6379
REDIS_DB=0
REDIS_PASSWORD=改成你的Redis密码

# ── JWT ★
JWT_SECRET_KEY=粘贴上面生成的JWT密钥
JWT_ACCESS_TOKEN_EXPIRE_MINUTES=60
JWT_REFRESH_TOKEN_EXPIRE_DAYS=7

# ── 飞书（如果暂时不配置，留空可以走 mock 登录模式测试）★
FEISHU_APP_ID=
FEISHU_APP_SECRET=
FEISHU_REDIRECT_URI=

# ── Elasticsearch ──
ES_HOST=http://localhost:9200
ES_INDEX_PREFIX=vmp
```

> 💡 **飞书先不配置也能跑**：`FEISHU_APP_ID` 留空时，前端会走 mock 登录模式（自动创建测试用户）。先跑通流程，再配飞书。

---

## 第五步：安装后端依赖 & 初始化数据库

```bash
cd /opt/vmp/vmp-backend

# 创建虚拟环境
python3.12 -m venv /opt/vmp/venv
source /opt/vmp/venv/bin/activate

# 安装依赖
pip install -r requirements.txt

# 初始化数据库（建表 + 初始数据）
python scripts/init_db.py
```

快速验证后端：
```bash
source /opt/vmp/venv/bin/activate
cd /opt/vmp/vmp-backend
python -m uvicorn main:app --host 127.0.0.1 --port 8000 &

# 另开一个终端测试
curl http://127.0.0.1:8000/health
# 预期: {"status":"ok","version":"1.0.0","timestamp":...}
curl http://127.0.0.1:8000/api/health
# 预期: {"status":"ok"}

# 测试完 kill 掉测试进程
kill %1
```

---

## 第六步：构建前端

```bash
cd /opt/vmp/vmp-frontend

# 安装依赖
npm install

# 构建前先配置环境变量
vim .env.production
```

`.env.production` 内容：

```env
VITE_API_BASE_URL=http://你的服务器IP/api/v1
VITE_FEISHU_APP_ID=
VITE_FEISHU_AUTH_URL=
VITE_APP_TITLE=VMP 漏洞管理平台
```

> 💡 内网部署用 HTTP + IP 即可。等配了域名和 SSL 再改成 HTTPS。

构建：
```bash
cd /opt/vmp/vmp-frontend
npm run build
# 产物在 dist/ 目录，确认有文件
ls dist/
```

> ⚠️ 如果 `npm run build` 报 typescript 错误，可以跳过类型检查直接构建：
> ```bash
> npx vite build
> ```

---

## 第七步：配置 Nginx

```bash
sudo vim /etc/nginx/sites-available/vmp.conf
```

粘贴以下内容（**把 `你的服务器IP` 替换成实际 IP 或域名**）：

```nginx
server {
    listen 80;
    server_name 你的服务器IP;   # 改成实际 IP 或域名

    # 前端静态文件
    root /opt/vmp/vmp-frontend/dist;
    index index.html;

    # 静态资源长缓存
    location /assets/ {
        expires 1y;
        add_header Cache-Control "public, immutable";
    }

    # Vue Router history 模式
    location / {
        try_files $uri $uri/ /index.html;
    }

    # API 反向代理
    location /api/ {
        proxy_pass http://127.0.0.1:8000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
        proxy_read_timeout 120s;
        client_max_body_size 50m;
    }

    # 健康检查
    location /health {
        proxy_pass http://127.0.0.1:8000;
        access_log off;
    }

    # Gzip
    gzip on;
    gzip_types text/plain text/css application/json application/javascript text/xml;
    gzip_min_length 1024;
}
```

启用：
```bash
sudo rm -f /etc/nginx/sites-enabled/default
sudo ln -sf /etc/nginx/sites-available/vmp.conf /etc/nginx/sites-enabled/
sudo nginx -t          # 检查配置
sudo systemctl reload nginx
```

---

## 第八步：配置 Systemd 服务（开机自启）

### 8.1 后端服务

```bash
sudo vim /etc/systemd/system/vmp-backend.service
```

```ini
[Unit]
Description=VMP Backend (FastAPI)
After=network.target

[Service]
Type=simple
User=root
WorkingDirectory=/opt/vmp/vmp-backend
Environment="PATH=/opt/vmp/venv/bin"
ExecStart=/opt/vmp/venv/bin/python -m uvicorn main:app --host 127.0.0.1 --port 8000 --workers 2
Restart=always
RestartSec=5

[Install]
WantedBy=multi-user.target
```

> 💡 2C 用 2 个 worker。公式：`workers = CPU核数 * 2 + 1`，但 2C 跑 2 个就够了，留资源给 PG/Redis/ES。

### 8.2 Celery Worker（异步任务）

```bash
sudo vim /etc/systemd/system/vmp-celery.service
```

```ini
[Unit]
Description=VMP Celery Worker
After=network.target

[Service]
Type=simple
User=root
WorkingDirectory=/opt/vmp/vmp-backend
Environment="PATH=/opt/vmp/venv/bin"
ExecStart=/opt/vmp/venv/bin/celery -A app.tasks worker --loglevel=info --concurrency=2 --queues=default
Restart=always
RestartSec=10

[Install]
WantedBy=multi-user.target
```

### 8.3 Celery Beat（定时任务调度）

```bash
sudo vim /etc/systemd/system/vmp-beat.service
```

```ini
[Unit]
Description=VMP Celery Beat
After=network.target

[Service]
Type=simple
User=root
WorkingDirectory=/opt/vmp/vmp-backend
Environment="PATH=/opt/vmp/venv/bin"
ExecStart=/opt/vmp/venv/bin/celery -A app.tasks beat --loglevel=info
Restart=always
RestartSec=10

[Install]
WantedBy=multi-user.target
```

### 8.4 启动所有服务

```bash
sudo systemctl daemon-reload
sudo systemctl enable vmp-backend vmp-celery vmp-beat
sudo systemctl start vmp-backend vmp-celery vmp-beat

# 检查状态
sudo systemctl status vmp-backend --no-pager
sudo systemctl status vmp-celery --no-pager
sudo systemctl status vmp-beat --no-pager
```

---

## 第九步：验证部署

```bash
# 1) 健康检查
curl http://127.0.0.1:8000/health
curl http://你的服务器IP/health
curl http://你的服务器IP/api/health

# 2) 浏览器访问
# http://你的服务器IP/
# 应该能看到 VMP 登录页面
```

🎉 **部署完成！** 用浏览器访问 `http://你的服务器IP` 即可看到 VMP。

---

## 附录

### A. 日常运维命令

```bash
# 查看日志
sudo journalctl -u vmp-backend -f        # 后端日志
sudo journalctl -u vmp-celery -f         # Celery 日志
sudo tail -f /var/log/nginx/error.log    # Nginx 错误日志

# 重启服务
sudo systemctl restart vmp-backend       # 后端
sudo systemctl restart vmp-celery        # Celery Worker

# 更新代码后重新部署
cd /opt/vmp && git pull
cd vmp-backend && source /opt/vmp/venv/bin/activate && pip install -r requirements.txt && python scripts/init_db.py
cd ../vmp-frontend && npm install && npm run build
sudo systemctl restart vmp-backend vmp-celery vmp-beat
sudo systemctl reload nginx
```

### B. 数据库备份

```bash
# 手动备份
mkdir -p /opt/vmp/backup
docker exec vmp-postgres pg_dump -U vmp vmp > /opt/vmp/backup/vmp_$(date +%Y%m%d).sql

# 自动备份（每天凌晨3点）
echo "0 3 * * * docker exec vmp-postgres pg_dump -U vmp vmp | gzip > /opt/vmp/backup/vmp_\$(date +\%Y\%m\%d).sql.gz" | crontab -
```

### C. 内存不足的应对

2C8G 跑全套有点紧，内存分配建议：

| 组件 | 内存占用 |
|------|---------|
| 系统 + Docker | ~500MB |
| PostgreSQL | ~300MB |
| Redis | ~100MB |
| Elasticsearch | 512MB（已限制） |
| FastAPI (2 workers) | ~400MB |
| Celery Worker | ~300MB |
| Nginx | ~30MB |
| **合计** | **~2.1GB** |

如果内存不够：
1. 去掉 ES：`docker compose stop elasticsearch`，注释掉 `.env` 中的 ES 配置。ES 目前只用于漏洞审计日志搜索，去掉不影响核心功能。
2. 减少 worker 数量：改成 `--workers 1`

### D. 后续配置飞书

等平台跑通后，再配置飞书登录：

1. 去 [飞书开放平台](https://open.feishu.cn/) 创建企业自建应用
2. 获取 App ID 和 App Secret
3. 在应用后台配置重定向 URL：`http://你的服务器IP/auth/callback`
4. 修改后端 `.env`：填入 `FEISHU_APP_ID`、`FEISHU_APP_SECRET`、`FEISHU_REDIRECT_URI`
5. 修改前端 `.env.production`：填入 `VITE_FEISHU_APP_ID` 和 `VITE_FEISHU_AUTH_URL`
6. 重新构建前端：`cd /opt/vmp/vmp-frontend && npm run build`
7. 重启后端：`sudo systemctl restart vmp-backend`

---

*VMP 快速部署指南 v1.0 | Ubuntu 24.04 / 2C8G50G*
