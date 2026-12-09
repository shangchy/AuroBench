#!/usr/bin/env bash
# AuroBench 评测系统 - Linux + vLLM 一键部署
# 用法：bash deploy.sh
set -e

# ================= 可配置项 =================
REPO_URL="https://github.com/shangchy/AuroBench.git"
INSTALL_DIR="$(pwd)/aurbench"
VLLM_PORT=8001
LITELLM_PORT=4000
BACKEND_PORT=8000
FRONTEND_PORT=4173
# 主评测模型（vLLM 一次 serve 一个模型；多个模型需起多个 vLLM 实例）
MODEL_ID="Qwen/Qwen2.5-7B-Instruct"
MODEL_ALIAS="qwen2.5:7b"
# ============================================

echo "============================================"
echo "  AuroBench Evaluation System - Linux + vLLM Deploy"
echo "============================================"

echo "[1/7] Checking prerequisites..."
command -v python3 >/dev/null 2>&1 || { echo "[ERROR] python3 not found"; exit 1; }
command -v git >/dev/null 2>&1 || { echo "[ERROR] git not found"; exit 1; }
command -v node >/dev/null 2>&1 || { echo "[ERROR] node not found (needed for frontend build)"; exit 1; }
command -v nvidia-smi >/dev/null 2>&1 || { echo "[ERROR] NVIDIA driver not found"; exit 1; }
nvidia-smi --query-gpu=name,memory.total --format=csv,noheader
echo "  prerequisites ok"

echo "[2/7] Installing vLLM + LiteLLM..."
pip install vllm "litellm[proxy]"

echo "[3/7] Fetching source code..."
if [ -d "$INSTALL_DIR/.git" ]; then
    echo "  already exists, git pull..."
    git -C "$INSTALL_DIR" pull
else
    echo "  cloning..."
    git clone "$REPO_URL" "$INSTALL_DIR"
fi

echo "[4/7] Installing backend deps..."
pip install -r "$INSTALL_DIR/console/backend/requirements.txt"

echo "[5/7] Building frontend..."
( cd "$INSTALL_DIR/console/frontend" && npm install && npm run build )

echo "[6/7] Starting services (vLLM + LiteLLM + backend + frontend)..."
# vLLM（主评测模型）
nohup vllm serve "$MODEL_ID" --host 0.0.0.0 --port "$VLLM_PORT" --gpu-memory-utilization 0.9 --dtype auto \
    > "$INSTALL_DIR/vllm.log" 2>&1 &
echo "  vLLM started on :$VLLM_PORT (model $MODEL_ID, alias $MODEL_ALIAS)"

# LiteLLM（路由到 vLLM）
( cd "$INSTALL_DIR/scripts/gateway" && nohup litellm --config litellm_config_vllm.yaml --port "$LITELLM_PORT" \
    > "$INSTALL_DIR/litellm.log" 2>&1 & )
echo "  LiteLLM started on :$LITELLM_PORT"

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
echo "  vLLM        : http://localhost:$VLLM_PORT/v1"
echo "  Login       : admin / admin123"
echo ""
echo "  更多模型：另起 vLLM 实例（不同端口）并在 litellm_config_vllm.yaml 加路由"
echo "============================================"
