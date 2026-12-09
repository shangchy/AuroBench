@echo off
chcp 65001 >nul
setlocal EnableDelayedExpansion

rem ================= 可配置项（按需修改）=================
set "REPO_URL=https://github.com/shangchy/AuroBench.git"
set "INSTALL_DIR=%~dp0aurbench"
set "LITELLM_PORT=4000"
set "BACKEND_PORT=8000"
set "FRONTEND_PORT=4173"
rem =====================================================

echo ============================================
echo   AuroBench 评测系统 - 一键部署（Windows + GPU）
echo ============================================

rem ---- 第 0 步：检查 + 自动安装前置依赖 ----
echo [0/6] 检查前置依赖（缺失则尝试自动安装）...
set NEED_RESTART=0

rem --- Python ---
where python >nul 2>nul
if errorlevel 1 (
    where py >nul 2>nul
    if errorlevel 1 (
        echo        未检测到 Python，通过 winget 安装 Python 3.12 ...
        winget install Python.Python.3.12 --accept-package-agreements --accept-source-agreements --silent
        if errorlevel 1 (
            echo        [错误] 自动安装失败，请手动安装 Python 3.10+（https://www.python.org）后重试
            pause & exit /b 1
        )
        set NEED_RESTART=1
    )
)

rem --- Node.js ---
where node >nul 2>nul
if errorlevel 1 (
    echo        未检测到 Node.js，通过 winget 安装 Node.js LTS ...
    winget install OpenJS.NodeJS.LTS --accept-package-agreements --accept-source-agreements --silent
    if errorlevel 1 (
        echo        [错误] 自动安装失败，请手动安装 Node.js 18+（https://nodejs.org）后重试
        pause & exit /b 1
    )
    set NEED_RESTART=1
)

rem --- Git ---
where git >nul 2>nul
if errorlevel 1 (
    echo        未检测到 Git，通过 winget 安装 Git ...
    winget install Git.Git --accept-package-agreements --accept-source-agreements --silent
    if errorlevel 1 (
        echo        [错误] 自动安装失败，请手动安装 Git（https://git-scm.com）后重试
        pause & exit /b 1
    )
    set NEED_RESTART=1
)

rem --- ollama ---
where ollama >nul 2>nul
if errorlevel 1 (
    echo        未检测到 ollama，通过 winget 安装 Ollama ...
    winget install Ollama.Ollama --accept-package-agreements --accept-source-agreements --silent
    if errorlevel 1 (
        echo        [错误] 自动安装失败，请手动安装 ollama（https://ollama.com）后重试
        pause & exit /b 1
    )
    set NEED_RESTART=1
)

rem 刚安装了依赖时，PATH 需刷新，提示重跑
if "%NEED_RESTART%"=="1" (
    echo.
    echo [提示] 刚安装了依赖，PATH 环境变量需要在新窗口刷新。
    echo        请【关闭本窗口】后重新双击 deploy.bat 继续部署。
    echo.
    pause
    exit /b 0
)
echo        Python / Node / Git / ollama 就绪

echo [1/6] 获取源码...
if exist "%INSTALL_DIR%\.git" (
    echo        已存在，执行 git pull ...
    git -C "%INSTALL_DIR%" pull
) else (
    echo        克隆仓库 ...
    git clone %REPO_URL% "%INSTALL_DIR%"
)
if not exist "%INSTALL_DIR%\console\backend\app\main.py" (
    echo [错误] 源码获取失败，请检查仓库地址 %REPO_URL% & pause & exit /b 1
)

echo [2/6] 安装后端 Python 依赖...
pip install -r "%INSTALL_DIR%\console\backend\requirements.txt"
pip install "litellm[proxy]"

echo [3/6] 构建前端...
pushd "%INSTALL_DIR%\console\frontend"
call npm install
call npm run build
popd

echo [4/6] 拉取模型（GPU 自动使用 CUDA，首次下载较慢）...
for %%m in (qwen2.5:7b qwen2.5:1.5b qwen2.5:3b glm4:9b llama3.2:3b gemma2:2b deepseek-r1:1.5b qwen3-embedding:0.6b) do (
    echo        拉取 %%m ...
    ollama pull %%m
)

echo [5/6] 启动服务 ...
start "ollama" ollama serve
timeout /t 5 /nobreak >nul
start "litellm" cmd /c "cd /d %INSTALL_DIR%\scripts\gateway && litellm --config litellm_config.yaml --port %LITELLM_PORT%"
start "backend" cmd /c "cd /d %INSTALL_DIR%\console\backend && python -m uvicorn app.main:app --host 0.0.0.0 --port %BACKEND_PORT%"
start "frontend" cmd /c "cd /d %INSTALL_DIR%\console\frontend && npm run preview -- --port %FRONTEND_PORT% --host"

echo.
echo ============================================
echo   部署完成！
echo   后端 API : http://localhost:%BACKEND_PORT%/docs
echo   前端网页 : http://localhost:%FRONTEND_PORT%
echo   LiteLLM  : http://localhost:%LITELLM_PORT%/v1  (Key: sk-local-eval)
echo   登录账号 : admin / admin123
echo ============================================
echo.
pause
endlocal
