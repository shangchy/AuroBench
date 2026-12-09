@echo off
setlocal EnableDelayedExpansion
title AuroBench WSL2+vLLM Install

rem Repo root (this script lives in scripts/wsl/)
set "REPO_WIN=%~dp0..\.."

echo ============================================
echo   AuroBench - WSL2 + vLLM One-Click Install
echo ============================================

rem ---- 1. Check / install WSL ----
wsl --status >nul 2>&1
if errorlevel 1 (
    echo [1/3] WSL not found, installing WSL2 + Ubuntu-22.04 ...
    wsl --install -d Ubuntu-22.04 --no-launch
    echo.
    echo [IMPORTANT] Reboot required after WSL install.
    echo             After reboot, double-click this script again to continue.
    echo.
    pause
    exit /b 0
)
echo [1/3] WSL already installed.

rem ---- 2. Check GPU passthrough ----
echo [2/3] Checking GPU passthrough ...
wsl nvidia-smi >nul 2>&1
if errorlevel 1 (
    echo [ERROR] GPU not visible inside WSL2. Please check:
    echo         1) NVIDIA driver installed on Windows
    echo         2) WSL default version is 2:  wsl --set-default-version 2
    echo.
    pause
    exit /b 1
)
echo [2/3] GPU passthrough OK.

rem ---- 3. Run setup inside WSL2 ----
echo [3/3] Running setup inside WSL2 (install CUDA + vLLM + deps + start services)...
for /f "delims=" %%p in ('wsl wslpath -a "%REPO_WIN%"') do set "REPO_WSL=%%p"
wsl bash -c "cd %REPO_WSL% && bash scripts/wsl/wsl_setup.sh"

echo.
echo ============================================
echo   Done!
echo   Backend : http://localhost:8000/docs
echo   Web UI  : http://localhost:4173
echo   LiteLLM : http://localhost:4000/v1  (Key: sk-local-eval)
echo ============================================
pause
endlocal
