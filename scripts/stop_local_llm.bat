@echo off
chcp 65001 >nul
setlocal
echo ================================================
echo   停止本地 LLM 服务（ollama + LiteLLM）
echo ================================================

call "%~dp0local_llm_config.bat"

rem ---- 停止 LiteLLM（python 进程里跑 litellm）----
powershell -NoProfile -Command "Get-CimInstance Win32_Process -Filter \"name='python.exe'\" | Where-Object { \$_.CommandLine -like '*litellm*' } | ForEach-Object { Stop-Process -Id \$_.ProcessId -Force }" 2>nul
echo [1/2] LiteLLM 已停止（端口 %LITELLM_PORT%）

rem ---- 停止 ollama ----
taskkill /f /im ollama.exe >nul 2>&1
if %errorlevel%==0 (
    echo [2/2] ollama 已停止
) else (
    echo [2/2] ollama 未在运行
)

echo.
echo 服务已全部停止。
echo.
pause
endlocal
