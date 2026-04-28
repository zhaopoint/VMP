# ────────────────────────────────────────────────────────────
#  VMP 漏洞管理平台 - Makefile
#  用法：make <target>
# ────────────────────────────────────────────────────────────

.PHONY: help dev-backend dev-frontend dev install-backend install-frontend \
        migrate migrate-create test lint docker-up docker-down docker-logs clean

help: ## 显示帮助信息
	@grep -E '^[a-zA-Z_-]+:.*?## .*$$' $(MAKEFILE_LIST) | awk 'BEGIN {FS = ":.*?## "}; {printf "  \033[36m%-20s\033[0m %s\n", $$1, $$2}'

# ── 开发服务器 ─────────────────────────────────────────────
dev-backend: ## 启动后端开发服务器 (port 8000)
	cd vmp-backend && python scripts/dev.py

dev-frontend: ## 启动前端开发服务器 (port 5173)
	cd vmp-frontend && npm run dev

# ── 依赖安装 ───────────────────────────────────────────────
install-backend: ## 安装后端依赖
	cd vmp-backend && pip install -r requirements.txt

install-frontend: ## 安装前端依赖
	cd vmp-frontend && npm install

install: install-backend install-frontend ## 安装所有依赖

# ── 数据库迁移 ─────────────────────────────────────────────
migrate: ## 执行数据库迁移
	cd vmp-backend && python scripts/init_db.py

migrate-create: ## 生成新的迁移文件（需设置 MSG 变量）
	cd vmp-backend && python -m alembic revision --autogenerate -m "$(MSG)"

# ── 测试 ───────────────────────────────────────────────────
test: ## 运行后端测试
	cd vmp-backend && python -m pytest tests/ -v

test-fe: ## 运行前端类型检查
	cd vmp-frontend && npm run type-check

# ── 代码质量 ───────────────────────────────────────────────
lint: ## 后端代码格式检查
	cd vmp-backend && python -m ruff check app/ main.py

lint-fix: ## 后端代码自动修复
	cd vmp-backend && python -m ruff check --fix app/ main.py && python -m ruff format app/ main.py

# ── Docker ─────────────────────────────────────────────────
docker-up: ## 启动 Docker 基础服务 (PG + Redis + ES)
	cd vmp-backend && docker-compose up -d

docker-down: ## 停止 Docker 服务
	cd vmp-backend && docker-compose down

docker-logs: ## 查看 Docker 服务日志
	cd vmp-backend && docker-compose logs -f

# ── 构建 ───────────────────────────────────────────────────
build-fe: ## 构建前端生产包
	cd vmp-frontend && npm run build

# ── 清理 ───────────────────────────────────────────────────
clean: ## 清理缓存和编译产物
	find . -type d -name "__pycache__" -exec rm -rf {} + 2>/dev/null || true
	find . -name "*.pyc" -delete 2>/dev/null || true
	rm -rf vmp-frontend/dist vmp-frontend/node_modules/.cache 2>/dev/null || true
