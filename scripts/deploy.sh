#!/usr/bin/env bash
# AuroBench 评测系统 - Linux + ollama 一键部署（两个最高参数模型）
# 模型：deepseek-r1:14b（走 ollama 直连）、qwen2.5:14b（走 LiteLLM 网关）
# 用法：bash deploy.sh
set -e

# ================= 可配置项 =================
REPO_URL="https://github.com/shangchy/AuroBench.git"
INSTALL_DIR="$(pwd)/aurbench"
LITELLM_PORT=4000
BACKEND_PORT=8000
FRONTEND_PORT=4173
OLLAMA_MODELS="deepseek-r1:14b qwen2.5:14b qwen3-embedding:0.6b"
# ============================================

echo "============================================"
echo "  AuroBench Evaluation System - Linux + ollama Deploy"
echo "============================================"

echo "[1/7] Checking prerequisites..."
command -v python3 >/dev/null 2>&1 || { echo "[ERROR] python3 not found"; exit 1; }
command -v git >/dev/null 2>&1 || { echo "[ERROR] git not found"; exit 1; }
command -v node >/dev/null 2>&1 || { echo "[ERROR] node not found (needed for frontend build)"; exit 1; }
command -v nvidia-smi >/dev/null 2>&1 || { echo "[ERROR] NVIDIA driver not found"; exit 1; }
nvidia-smi --query-gpu=name,memory.total --format=csv,noheader
echo "  prerequisites ok"

echo "[2/7] Installing ollama..."
if ! command -v ollama >/dev/null 2>&1; then
    curl -fsSL https://ollama.com/install.sh | sh
fi

echo "[3/7] Installing LiteLLM + backend deps..."
pip install "litellm[proxy]"
pip install -r "$INSTALL_DIR/console/backend/requirements.txt" 2>/dev/null || true

echo "[4/7] Fetching source code..."
if [ -d "$INSTALL_DIR/.git" ]; then
    echo "  already exists, git pull..."
    git -C "$INSTALL_DIR" pull
else
    echo "  cloning..."
    git clone "$REPO_URL" "$INSTALL_DIR"
fi

echo "[5/7] Pulling models (GPU auto-detected; first download is slow)..."
for m in $OLLAMA_MODELS; do
    echo "  ollama pull $m ..."
    ollama pull "$m"
done

echo "[6/7] Building frontend..."
( cd "$INSTALL_DIR/console/frontend" && npm install && npm run build )

echo "[7/7] Starting services (ollama + LiteLLM + backend + frontend)..."
# ollama（deepseek-r1:14b 走 ollama 直连）
nohup ollama serve > "$INSTALL_DIR/ollama.log" 2>&1 &
echo "  ollama started (deepseek-r1:14b 直连)"

# LiteLLM（qwen2.5:14b 走 LiteLLM 网关）
( cd "$INSTALL_DIR/scripts/gateway" && nohup litellm --config litellm_config.yaml --port "$LITELLM_PORT" \
    > "$INSTALL_DIR/litellm.log" 2>&1 & )
echo "  LiteLLM started on :$LITELLM_PORT (qwen2.5:14b 网关)"

# 后端
( cd "$INSTALL_DIR/console/backend" && nohup python3 -m uvicorn app.main:app --host 0.0.0.0 --port "$BACKEND_PORT" \
    > "$INSTALL_DIR/backend.log" 2>&1 & )
echo "  backend started on :$BACKEND_PORT"

# 前端
( cd "$INSTALL_DIR/console/frontend" && nohup npm run preview -- --port "$FRONTEND_PORT" --host \
    > "$INSTALL_DIR/frontend.log" 2>&1 & )
echo "  frontend started on :$FRONTEND_PORT"

echo ""
echo "============================================"
echo "  Deployment complete!"
echo "  Backend API : http://localhost:$BACKEND_PORT/docs"
echo "  Web UI      : http://localhost:$FRONTEND_PORT"
echo "  LiteLLM     : http://localhost:$LITELLM_PORT/v1  (Key: sk-local-eval)"
echo "  ollama      : http://localhost:11434"
echo "  Models      : deepseek-r1:14b (ollama 直连) / qwen2.5:14b (LiteLLM 网关)"
echo "  Login       : admin / admin123"
echo "============================================"
