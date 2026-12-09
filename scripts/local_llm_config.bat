@echo off
rem ============================================================
rem  本地 LLM 服务配置（按需修改本文件的路径/端口）
rem  被 start_local_llm.bat / stop_local_llm.bat 引用
rem ============================================================

rem ollama 可执行文件路径
set "OLLAMA_EXE=C:\Users\xunhe-084\AppData\Local\Programs\Ollama\ollama.exe"

rem ollama 模型目录（完整模型库所在目录）
set "OLLAMA_MODELS=D:\ollama\models"

rem LiteLLM 网关端口
set "LITELLM_PORT=4000"

rem LiteLLM API Key
set "LITELLM_KEY=sk-local-eval"
