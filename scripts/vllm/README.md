# vLLM 部署方案（跑满血大模型）

> 用于在 GPU 机器上运行「满血」大模型（DeepSeek-R1 671B、Qwen2.5-72B 等），替代 ollama。
> **注意：vLLM 官方只支持 Linux**（Windows 上需用 WSL2，且 WSL2 要能访问 GPU）。

## 一、前置条件

- Linux（Ubuntu 22.04 推荐）或 WSL2（已配置 GPU 直通）
- NVIDIA 驱动 + CUDA 12.x
- Python 3.10~3.12

## 二、安装

```bash
pip install vllm
```

## 三、启动服务

vLLM 提供 OpenAI 兼容接口（`/v1/chat/completions`），LiteLLM / 任何 AI 工具都能直连。

```bash
# 72B 模型（如 Qwen2.5-72B-Instruct）：需要 4×48GB 或 2×80GB 显存
vllm serve Qwen/Qwen2.5-72B-Instruct \
    --tensor-parallel-size 4 \
    --port 8001 --host 0.0.0.0

# 671B 满血（DeepSeek-R1）：需要 8×H100 80GB（FP8）
vllm serve deepseek-ai/DeepSeek-R1 \
    --tensor-parallel-size 8 \
    --port 8001 --host 0.0.0.0
```

常用参数：

| 参数 | 说明 |
|------|------|
| `--tensor-parallel-size N` | 张量并行卡数（通常 = 单卡显存不够时叠加的卡数） |
| `--gpu-memory-utilization` | 显存利用率，默认 0.9 |
| `--max-model-len` | 最大上下文长度 |
| `--dtype auto` / `bfloat16` / `float16` | 精度 |
| `--port` / `--host` | 监听端口 / 地址 |

## 四、显存需求（FP16/BF16 估算）

| 模型 | 参数 | 显存 | 建议硬件 |
|------|------|------|---------|
| Qwen2.5-32B | 32B | ~64GB | 2×48GB |
| Qwen2.5-72B | 72B | ~144GB | 4×48GB / 2×80GB |
| Llama-3.1-70B | 70B | ~140GB | 4×48GB / 2×80GB |
| DeepSeek-R1/V3 | 671B | ~1.3TB（FP8 约 700GB） | 8×H100 80GB（FP8） |

> 满血大模型显存需求极大，务必先确认 GPU 卡数和单卡显存。

## 五、一键启动脚本

用 `start_vllm.sh`（见同目录），示例：

```bash
bash start_vllm.sh Qwen/Qwen2.5-72B-Instruct 4 8001
# 参数：模型名、tensor-parallel-size、端口
```

## 六、LiteLLM 路由切换

把 vLLM 模型加进 LiteLLM 配置（`litellm_config.yaml`），之后评测框架 / AI 工具统一走 LiteLLM：

```yaml
model_list:
  - model_name: qwen72b          # 对外别名
    litellm_params:
      model: openai/Qwen/Qwen2.5-72B-Instruct
      api_base: http://<vllm-host>:8001/v1
      api_key: sk-dummy          # vLLM 默认不校验 key，随便填
```

完整示例见 `scripts/gateway/litellm_config_vllm.yaml`（含 ollama 小模型 + vLLM 大模型混合路由）。

启动 LiteLLM（用含 vLLM 的配置）：

```bash
cd scripts/gateway
litellm --config litellm_config_vllm.yaml --port 4000
```

## 七、与 ollama 的分工

| 场景 | 用 |
|------|-----|
| 小模型（≤32B）本地评测 | ollama |
| 满血大模型（72B/671B） | vLLM |
| 统一对外入口 | LiteLLM（同时路由 ollama + vLLM） |
