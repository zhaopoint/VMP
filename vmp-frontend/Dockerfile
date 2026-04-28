# ============================================================
# VMP 漏洞管理平台 - Frontend Dockerfile
# ============================================================
# 第一阶段：构建
FROM node:20-alpine AS builder

WORKDIR /app

# 安装依赖（利用 Docker 缓存）
COPY package.json package-lock.json* ./
RUN npm ci --only=production=false

# 复制源代码
COPY . .

# 构建生产版本
ARG VITE_API_BASE_URL=/api/v1
ARG VITE_APP_TITLE=VMP漏洞管理平台
ENV VITE_API_BASE_URL=$VITE_API_BASE_URL
ENV VITE_APP_TITLE=$VITE_APP_TITLE

RUN npm run build

# ============================================================
# 第二阶段：运行
FROM nginx:alpine

LABEL maintainer="VMP Team"
LABEL description="VMP Frontend - Vulnerability Management Platform"

# 复制构建产物
COPY --from=builder /app/dist /usr/share/nginx/html

# 复制 Nginx 配置
COPY nginx.conf /etc/nginx/conf.d/default.conf

# 暴露端口
EXPOSE 80

# 启动 Nginx
CMD ["nginx", "-g", "daemon off;"]
