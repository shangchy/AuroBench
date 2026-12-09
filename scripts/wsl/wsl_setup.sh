#!/usr/bin/env bash
# WSL2 内执行：装 CUDA + Python + vLLM + LiteLLM + 后端依赖 + 构建前端 + 启动服务
# 由 install_wsl_vllm.bat 调用，在仓库根目录内执行
set -e

echo "=== [1/6] Install base packages ==="
sudo apt update
sudo apt install -y python3 python3-pip python3-venv git curl

echo "=== [2/6] Install CUDA toolkit (WSL2 build) ==="
if ! command -v nvcc >/dev/null 2>&1; then
    wget -q https://developer.download.nvidia.com/compute/cuda/repos/wsl-ubuntu/x86_64/cuda-keyring_1.1-1_all.deb
    sudo dpkg -i cuda-keyring_1.1-1_all.deb
    sudo apt update
    sudo apt install -y cuda-toolkit-12-4
fi

echo "=== [3/6] Install vLLM + LiteLLM + backend deps ==="
pip3 install --upgrade pip
pip3 install vllm "litellm[proxy]"
pip3 install -r console/backend/requirements.txt

echo "=== [4/6] Install Node.js + build frontend ==="
if ! command -v node >/dev/null 2>&1; then
    curl -fsSL https://deb.nodesource.com/setup_20.x | sudo -E bash -
    sudo apt install -y nodejs
fi
( cd console/frontend && npm install && npm run build )

echo "=== [5/6] Start vLLM + LiteLLM + backend + frontend ==="
# vLLM: main eval model qwen2.5:7b (more models = more vLLM instances, see README)
nohup vllm serve Qwen/Qwen2.5-7B-Instruct --host 0.0.0.0 --port 8001 --gpu-memory-utilization 0.9 --dtype auto \
    > vllm.log 2>&1 &

# LiteLLM
( cd scripts/gateway && nohup litellm --config litellm_config_vllm.yaml --port 4000 > ../../litellm.log 2>&1 & )

# Backend
( cd console/backend && nohup python3 -m uvicorn app.main:app --host 0.0.0.0 --port 8000 > ../../backend.log 2>&1 & )

# Frontend
( cd console/frontend && nohup npm run preview -- --port 4173 --host > ../../frontend.log 2>&1 & )

echo "=== [6/6] Done! ==="
echo "  Backend : http://localhost:8000/docs"
echo "  Web UI  : http://localhost:4173"
echo "  LiteLLM : http://localhost:4000/v1  (Key: sk-local-eval)"
echo "  vLLM    : http://localhost:8001/v1"
