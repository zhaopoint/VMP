@echo off
REM ============================================================
REM VMP 漏洞管理平台 - 一键安装脚本 (Windows PowerShell)
REM ============================================================
setlocal enabledelayedexpansion

chcp 65001 > nul
echo ============================================================
echo   VMP 漏洞管理平台 - 一键安装脚本
echo ============================================================
echo.

REM 检查 Docker
where docker >nul 2>&1
if %errorlevel% neq 0 (
    echo [错误] Docker 未安装
    echo 请先安装 Docker Desktop: https://docs.docker.com/desktop/install/windows-install/
    pause
    exit /b 1
)

REM 检查 Docker Compose
docker compose version >nul 2>&1
if %errorlevel% neq 0 (
    echo [错误] Docker Compose 未安装
    pause
    exit /b 1
)

echo [1/5] 收集配置信息...
echo.

set /p APP_TITLE="应用名称 [VMP漏洞管理平台]: "
if "!APP_TITLE!"=="" set APP_TITLE=VMP漏洞管理平台

set /p DOMAIN="访问域名/地址 [localhost]: "
if "!DOMAIN!"=="" set DOMAIN=localhost

set /p BACKEND_PORT="后端端口 [8000]: "
if "!BACKEND_PORT!"=="" set BACKEND_PORT=8000

set /p FRONTEND_PORT="前端端口 [80]: "
if "!FRONTEND_PORT!"=="" set FRONTEND_PORT=80

echo.
echo [警告] JWT 密钥配置 (重要 - 请使用强密钥)
set /p JWT_SECRET_KEY="JWT Secret Key (至少32字符): "

REM 验证 JWT Secret
:check_jwt
if "!JWT_SECRET_KEY!"=="" (
    echo [错误] JWT Secret 不能为空
    set /p JWT_SECRET_KEY="JWT Secret Key (至少32字符): "
    goto :check_jwt
)
if "!JWT_SECRET_KEY!" lss "                                " (
    echo [错误] JWT Secret 至少需要32字符
    set /p JWT_SECRET_KEY="JWT Secret Key (至少32字符): "
    goto :check_jwt
)

echo.
echo 飞书配置 (可选 - 可后续在界面配置)
set /p FEISHU_APP_ID="飞书 App ID (留空跳过): "
set /p FEISHU_APP_SECRET="飞书 App Secret (留空跳过): "

set FEISHU_REDIRECT_URI=http://!DOMAIN!/auth/callback

echo.
echo [2/5] 创建环境变量文件...

REM 生成随机密码
for /f "delims=" %%i in ('powershell -Command "[System.IO.Path]::GetRandomFileName()"') do set RAND=%%i
set POSTGRES_PASSWORD=vmp_secure_password_!RAND:~0,16!

(
echo # ============================================================
echo # VMP 漏洞管理平台 - 环境变量配置
echo # ============================================================
echo.
echo # 应用配置
echo APP_TITLE=!APP_TITLE!
echo DEBUG=false
echo ENV=production
echo.
echo # 端口配置
echo BACKEND_PORT=!BACKEND_PORT!
echo FRONTEND_PORT=!FRONTEND_PORT!
echo POSTGRES_PORT=5432
echo ES_PORT=9200
echo.
echo # PostgreSQL 配置
echo POSTGRES_USER=vmp
echo POSTGRES_PASSWORD=!POSTGRES_PASSWORD!
echo POSTGRES_DB=vmp
echo.
echo # Redis 配置
echo REDIS_PORT=6379
echo REDIS_PASSWORD=
echo.
echo # JWT 配置 ^(请务必修改为强密钥^)
echo JWT_SECRET_KEY=!JWT_SECRET_KEY!
echo JWT_ACCESS_TOKEN_EXPIRE_MINUTES=60
echo JWT_REFRESH_TOKEN_EXPIRE_DAYS=7
echo.
echo # 飞书配置 ^(可选^)
echo FEISHU_APP_ID=!FEISHU_APP_ID!
echo FEISHU_APP_SECRET=!FEISHU_APP_SECRET!
echo FEISHU_REDIRECT_URI=!FEISHU_REDIRECT_URI!
echo.
echo # Elasticsearch 配置
echo ES_HOST=http://elasticsearch:9200
echo ES_INDEX_PREFIX=vmp
echo.
echo # 日志配置
echo LOG_LEVEL=INFO
) > .env

echo [3/5] 拉取 Docker 镜像...
docker compose pull

echo.
echo [4/5] 构建并启动服务...
docker compose up -d --build

echo.
echo [5/5] 等待服务就绪...
echo 这可能需要几分钟时间...

REM 等待 PostgreSQL
set /a attempts=0
:wait_pg
if !attempts! lss 30 (
    docker compose exec -T postgres pg_isready -U vmp >nul 2>&1
    if !errorlevel! equ 0 (
        echo [OK]
    ) else (
        set /a attempts+=1
        echo . . .
        timeout /t 2 /nobreak >nul
        goto :wait_pg
    )
)

echo.
echo 执行数据库迁移...
docker compose exec -T backend python -m alembic upgrade head

echo.
echo ============================================================
echo   安装完成！
echo ============================================================
echo.
echo 访问地址:
echo   前端: http://!DOMAIN!:!FRONTEND_PORT!
echo   后端API: http://!DOMAIN!:!BACKEND_PORT!/api/v1
echo   API文档: http://!DOMAIN!:!BACKEND_PORT!/docs
echo.
echo 常用命令:
echo   查看日志: docker compose logs -f
echo   停止服务: docker compose down
echo   重启服务: docker compose restart
echo.
echo [警告] 首次使用请先在界面上注册管理员账户
echo.
pause
