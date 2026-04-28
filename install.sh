#!/bin/bash
# ============================================================
# VMP 漏洞管理平台 - 一键安装脚本 (Linux/macOS)
# ============================================================
set -e

# 颜色定义
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# 默认配置
DEFAULT_APP_TITLE="VMP漏洞管理平台"
DEFAULT_DOMAIN="localhost"
DEFAULT_BACKEND_PORT="8000"
DEFAULT_FRONTEND_PORT="80"
DEFAULT_POSTGRES_PORT="5432"
DEFAULT_ES_PORT="9200"

echo -e "${BLUE}================================================${NC}"
echo -e "${BLUE}  VMP 漏洞管理平台 - 一键安装脚本${NC}"
echo -e "${BLUE}================================================${NC}"
echo ""

# 检查 Docker
if ! command -v docker &> /dev/null; then
    echo -e "${RED}错误: Docker 未安装${NC}"
    echo "请先安装 Docker: https://docs.docker.com/get-docker/"
    exit 1
fi

if ! command -v docker-compose &> /dev/null && ! docker compose version &> /dev/null; then
    echo -e "${RED}错误: Docker Compose 未安装${NC}"
    echo "请先安装 Docker Compose"
    exit 1
fi

echo -e "${GREEN}[1/5] 收集配置信息...${NC}"
echo ""

# 读取配置或使用默认值
read -p "应用名称 [${DEFAULT_APP_TITLE}]: " APP_TITLE
APP_TITLE=${APP_TITLE:-${DEFAULT_APP_TITLE}}

read -p "访问域名/地址 [${DEFAULT_DOMAIN}]: " DOMAIN
DOMAIN=${DOMAIN:-${DEFAULT_DOMAIN}}

read -p "后端端口 [${DEFAULT_BACKEND_PORT}]: " BACKEND_PORT
BACKEND_PORT=${BACKEND_PORT:-${DEFAULT_BACKEND_PORT}}

read -p "前端端口 [${DEFAULT_FRONTEND_PORT}]: " FRONTEND_PORT
FRONTEND_PORT=${FRONTEND_PORT:-${DEFAULT_FRONTEND_PORT}}

echo ""
echo -e "${YELLOW}JWT 密钥配置 (重要 - 请使用强密钥):${NC}"
read -p "JWT Secret Key (至少32字符): " JWT_SECRET_KEY

# 验证 JWT Secret
while [ ${#JWT_SECRET_KEY} -lt 32 ]; do
    echo -e "${RED}错误: JWT Secret 至少需要32字符${NC}"
    read -p "JWT Secret Key: " JWT_SECRET_KEY
done

echo ""
echo -e "${YELLOW}飞书配置 (可选 - 可后续在界面配置):${NC}"
read -p "飞书 App ID [留空跳过]: " FEISHU_APP_ID
read -p "飞书 App Secret [留空跳过]: " FEISHU_APP_SECRET

# 生成回调 URL
FEISHU_REDIRECT_URI="http://${DOMAIN}/auth/callback"

echo ""
echo -e "${GREEN}[2/5] 创建环境变量文件...${NC}"

# 创建 .env 文件
cat > .env << EOF
# ============================================================
# VMP 漏洞管理平台 - 环境变量配置
# ============================================================

# 应用配置
APP_TITLE=${APP_TITLE}
DEBUG=false
ENV=production

# 端口配置
BACKEND_PORT=${BACKEND_PORT}
FRONTEND_PORT=${FRONTEND_PORT}
POSTGRES_PORT=${POSTGRES_PORT}
ES_PORT=${DEFAULT_ES_PORT}

# PostgreSQL 配置
POSTGRES_USER=vmp
POSTGRES_PASSWORD=vmp_secure_password_$(openssl rand -base64 24 | tr -dc 'a-zA-Z0-9' | head -c 16)
POSTGRES_DB=vmp

# Redis 配置
REDIS_PORT=6379
REDIS_PASSWORD=

# JWT 配置 (请务必修改为强密钥)
JWT_SECRET_KEY=${JWT_SECRET_KEY}
JWT_ACCESS_TOKEN_EXPIRE_MINUTES=60
JWT_REFRESH_TOKEN_EXPIRE_DAYS=7

# 飞书配置 (可选)
FEISHU_APP_ID=${FEISHU_APP_ID}
FEISHU_APP_SECRET=${FEISHU_APP_SECRET}
FEISHU_REDIRECT_URI=${FEISHU_REDIRECT_URI}

# Elasticsearch 配置
ES_HOST=http://elasticsearch:9200
ES_INDEX_PREFIX=vmp

# 日志配置
LOG_LEVEL=INFO
EOF

echo -e "${GREEN}[3/5] 拉取 Docker 镜像...${NC}"
docker compose pull

echo ""
echo -e "${GREEN}[4/5] 构建并启动服务...${NC}"
docker compose up -d --build

echo ""
echo -e "${GREEN}[5/5] 等待服务就绪...${NC}"
echo "这可能需要几分钟时间..."

# 等待数据库就绪
echo -n "等待 PostgreSQL"
for i in {1..30}; do
    if docker compose exec -T postgres pg_isready -U vmp > /dev/null 2>&1; then
        echo -e " ${GREEN}OK${NC}"
        break
    fi
    echo -n "."
    sleep 2
done

# 执行数据库迁移
echo ""
echo -e "${GREEN}执行数据库迁移...${NC}"
docker compose exec -T backend python -m alembic upgrade head || true

echo ""
echo -e "${BLUE}================================================${NC}"
echo -e "${GREEN}  安装完成！${NC}"
echo -e "${BLUE}================================================${NC}"
echo ""
echo -e "访问地址:"
echo -e "  前端: ${GREEN}http://${DOMAIN}:${FRONTEND_PORT}${NC}"
echo -e "  后端API: ${GREEN}http://${DOMAIN}:${BACKEND_PORT}/api/v1${NC}"
echo -e "  API文档: ${GREEN}http://${DOMAIN}:${BACKEND_PORT}/docs${NC}"
echo ""
echo -e "常用命令:"
echo -e "  查看日志: ${YELLOW}docker compose logs -f${NC}"
echo -e "  停止服务: ${YELLOW}docker compose down${NC}"
echo -e "  重启服务: ${YELLOW}docker compose restart${NC}"
echo ""
echo -e "${YELLOW}首次使用请先在界面上注册管理员账户${NC}"
echo ""
