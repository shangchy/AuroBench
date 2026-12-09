# WSL2 + vLLM 部署（Windows 目标机器）

在 Windows 机器上通过 WSL2 跑 vLLM 满血大模型。一键脚本 `install_wsl_vllm.bat` 会自动装 WSL2、配置 GPU 直通、装 CUDA + vLLM + LiteLLM、启动全部服务。

## 一、前置（一次性）

- Windows 10/11，已装 **NVIDIA 驱动**（WSL2 内不用再装 Linux 驱动）。
- 有管理员权限。

## 二、一键安装

1. 把仓库拷到目标机器（`git clone` 或解压部署包）。
2. 双击 `scripts/wsl/install_wsl_vllm.bat`。

脚本行为：

- **第一次运行**：检测到没装 WSL，执行 `wsl --install -d Ubuntu-22.04`，然后提示**重启电脑**。
- **重启后再次双击**：检测 WSL 已装 → 检查 GPU 直通（`wsl nvidia-smi`）→ 在 WSL2 内执行 `wsl_setup.sh`（装 CUDA + Python + vLLM + LiteLLM + 后端依赖 + 构建前端 + 启动服务）。

## 三、脚本文件

| 文件 | 作用 |
|------|------|
| `install_wsl_vllm.bat` | Windows 一键入口（检查 WSL/GPU，调用 wsl_setup.sh） |
| `wsl_setup.sh` | WSL2 内安装与启动（CUDA + vLLM + LiteLLM + 后端 + 前端） |

## 四、服务与端口

| 服务 | 端口 | 地址 |
|------|------|------|
| vLLM | 8001 | `http://localhost:8001/v1` |
| LiteLLM | 4000 | `http://localhost:4000/v1`（Key `sk-local-eval`） |
| 后端 API | 8000 | `http://localhost:8000/docs` |
| 前端网页 | 4173 | `http://localhost:4173` |

登录 `admin / admin123`。

## 五、多模型 / 满血大模型

`wsl_setup.sh` 默认只起了主模型 `qwen2.5:7b`（端口 8001）。要跑更多模型或满血大模型：

1. 在 WSL2 里另起 vLLM 实例（每个模型一个实例，不同端口）：
   ```bash
   vllm serve Qwen/Qwen2.5-72B-Instruct --tensor-parallel-size 4 --port 8010 --host 0.0.0.0
   ```
2. 在 `scripts/gateway/litellm_config_vllm.yaml` 里加对应路由（`api_base` 指向该端口）。

## 六、注意事项

1. **多卡满血大模型（72B/671B）在 WSL2 下 NCCL 不稳定**，建议原生 Linux。单卡没问题。
2. **别在 WSL2 里装 Linux 版 NVIDIA 驱动**（用 Windows 驱动）。
3. 首次跑 `wsl --install` 后必须**重启**才生效。
4. 如果 `wsl nvidia-smi` 报错，先确认 Windows 驱动 + `wsl --set-default-version 2`。
