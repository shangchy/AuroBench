@echo off
chcp 65001 >nul
setlocal
echo ================================================
echo   本地 LLM 服务一键启动（ollama + LiteLLM）
echo ================================================

rem 读取配置（路径/端口在 local_llm_config.bat 里改）
call "%~dp0local_llm_config.bat"

rem ---- 1. ollama ----
curl -s --max-time 3 http://localhost:11434/api/tags 2>nul | find /i "qwen2.5:7b" >nul
if %errorlevel%==0 (
    echo [1/2] ollama 已在运行，模型列表完整。
) else (
    echo [1/2] 启动 ollama（模型目录 %OLLAMA_MODELS%）...
    taskkill /f /im ollama.exe >nul 2>&1
    timeout /t 2 /nobreak >nul
    start "ollama" "%OLLAMA_EXE%" serve
    timeout /t 6 /nobreak >nul
)

rem ---- 2. LiteLLM ----
curl -s --max-time 2 http://localhost:%LITELLM_PORT%/health/liveliness >nul 2>&1
if %errorlevel%==0 (
    echo [2/2] LiteLLM 已在运行。
) else (
    echo [2/2] 启动 LiteLLM（端口 %LITELLM_PORT%）...
    start "litellm" /D "%~dp0gateway" litellm --config litellm_config.yaml --port %LITELLM_PORT%
    timeout /t 6 /nobreak >nul
)

echo.
echo ================================================
echo   启动完成
echo   接口地址: http://localhost:%LITELLM_PORT%/v1
echo   API Key : %LITELLM_KEY%
echo   对话模型: qwen2.5:1.5b / 3b / 7b / llama3.2:3b
echo            gemma2:2b / glm4:9b / deepseek-r1:1.5b
echo            seed-coder-8b
echo   嵌入模型: text-embedding
echo ================================================
echo.
pause
endlocal
