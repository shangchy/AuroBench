#!/usr/bin/env bash
# 启动 vLLM 服务：bash start_vllm.sh <模型名> <tensor-parallel-size> <端口>
# 示例：bash start_vllm.sh Qwen/Qwen2.5-72B-Instruct 4 8001
set -e

MODEL="${1:-Qwen/Qwen2.5-72B-Instruct}"
TP="${2:-4}"
PORT="${3:-8001}"

if ! command -v vllm >/dev/null 2>&1; then
    echo "vllm not found, installing..."
    pip install vllm
fi

echo "Starting vLLM: model=$MODEL tensor_parallel=$TP port=$PORT"
exec vllm serve "$MODEL" \
    --tensor-parallel-size "$TP" \
    --host 0.0.0.0 \
    --port "$PORT" \
    --gpu-memory-utilization 0.9 \
    --dtype auto
