@echo off
setlocal EnableDelayedExpansion
title AuroBench Deploy

rem ================= Config (edit as needed) =================
set "REPO_URL=https://github.com/shangchy/AuroBench.git"
set "INSTALL_DIR=%~dp0aurbench"
set "LITELLM_PORT=4000"
set "BACKEND_PORT=8000"
set "FRONTEND_PORT=4173"
rem ============================================================

echo ============================================
echo   AuroBench Evaluation System - One-Click Deploy
echo ============================================

echo [0/6] Checking prerequisites (auto-install if missing)...
set NEED_RESTART=0

rem --- Python ---
where python >nul 2>nul
if errorlevel 1 (
    where py >nul 2>nul
    if errorlevel 1 (
        echo   Python not found, installing Python 3.12 via winget...
        winget install Python.Python.3.12 --accept-package-agreements --accept-source-agreements --silent
        if errorlevel 1 (
            echo   [ERROR] Auto-install failed. Please install Python 3.10+ from https://www.python.org
            pause
            exit /b 1
        )
        set NEED_RESTART=1
    )
)

rem --- Node.js ---
where node >nul 2>nul
if errorlevel 1 (
    echo   Node.js not found, installing Node.js LTS via winget...
    winget install OpenJS.NodeJS.LTS --accept-package-agreements --accept-source-agreements --silent
    if errorlevel 1 (
        echo   [ERROR] Auto-install failed. Please install Node.js 18+ from https://nodejs.org
        pause
        exit /b 1
    )
    set NEED_RESTART=1
)

rem --- Git ---
where git >nul 2>nul
if errorlevel 1 (
    echo   Git not found, installing Git via winget...
    winget install Git.Git --accept-package-agreements --accept-source-agreements --silent
    if errorlevel 1 (
        echo   [ERROR] Auto-install failed. Please install Git from https://git-scm.com
        pause
        exit /b 1
    )
    set NEED_RESTART=1
)

rem --- ollama ---
where ollama >nul 2>nul
if errorlevel 1 (
    echo   ollama not found, installing Ollama via winget...
    winget install Ollama.Ollama --accept-package-agreements --accept-source-agreements --silent
    if errorlevel 1 (
        echo   [ERROR] Auto-install failed. Please install ollama from https://ollama.com
        pause
        exit /b 1
    )
    set NEED_RESTART=1
)

rem If any dependency was just installed, PATH needs a fresh window
if "%NEED_RESTART%"=="1" (
    echo.
    echo   [NOTE] Dependencies were just installed. PATH needs a new window.
    echo          Please CLOSE this window and double-click deploy.bat again.
    echo.
    pause
    exit /b 0
)
echo   Python / Node.js / Git / ollama ready.

echo [1/6] Fetching source code...
if exist "%INSTALL_DIR%\.git" (
    echo   Already exists, running git pull...
    git -C "%INSTALL_DIR%" pull
) else (
    echo   Cloning repository...
    git clone %REPO_URL% "%INSTALL_DIR%"
)
if not exist "%INSTALL_DIR%\console\backend\app\main.py" (
    echo [ERROR] Failed to fetch source. Check REPO_URL: %REPO_URL%
    pause
    exit /b 1
)

echo [2/6] Installing backend Python dependencies...
pip install -r "%INSTALL_DIR%\console\backend\requirements.txt"
pip install "litellm[proxy]"

echo [3/6] Building frontend...
pushd "%INSTALL_DIR%\console\frontend"
call npm install
call npm run build
popd

echo [4/6] Pulling models (GPU auto-detected via CUDA; first download is slow)...
for %%m in (qwen2.5:7b qwen2.5:1.5b qwen2.5:3b glm4:9b llama3.2:3b gemma2:2b deepseek-r1:1.5b qwen3-embedding:0.6b) do (
    echo   Pulling %%m ...
    ollama pull %%m
)

echo [5/6] Starting services...
start "ollama" ollama serve
timeout /t 5 /nobreak >nul
start "litellm" cmd /c "cd /d %INSTALL_DIR%\scripts\gateway && litellm --config litellm_config.yaml --port %LITELLM_PORT%"
start "backend" cmd /c "cd /d %INSTALL_DIR%\console\backend && python -m uvicorn app.main:app --host 0.0.0.0 --port %BACKEND_PORT%"
start "frontend" cmd /c "cd /d %INSTALL_DIR%\console\frontend && npm run preview -- --port %FRONTEND_PORT% --host"

echo.
echo ============================================
echo   Deployment complete!
echo   Backend API : http://localhost:%BACKEND_PORT%/docs
echo   Web UI      : http://localhost:%FRONTEND_PORT%
echo   LiteLLM     : http://localhost:%LITELLM_PORT%/v1  (Key: sk-local-eval)
echo   Login       : admin / admin123
echo ============================================
echo.
pause
endlocal
