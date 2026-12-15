# -*- coding: utf-8 -*-
import os
from functools import lru_cache

from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    PROJECT_NAME: str = "AuraBench Console"
    API_V1_PREFIX: str = "/api/v1"

    SECRET_KEY: str = "change-me-in-production"
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30
    REFRESH_TOKEN_EXPIRE_MINUTES: int = 60 * 24 * 7

    DATABASE_URL: str = "postgresql+psycopg2://aurbench:aurbench@localhost:5432/aurbench"

    LITELLM_BASE_URL: str = "http://localhost:4000/v1"
    LITELLM_MASTER_KEY: str = "sk-local-eval"

    OLLAMA_URL: str = "http://localhost:11434"
    EVAL_GEN_TEMPERATURE: float = 0.2
    EVAL_GEN_TOP_P: float = 0.9
    EVAL_GEN_NUM_PREDICT: int = 384
    # 推理模型（r1/reasoner/thinking 等）thinking 会占用输出预算，需更大的 max_tokens，
    # 否则 content 可能为空（预算全耗在思考上），导致翻译等任务被误判为 0 分。
    EVAL_REASONING_NUM_PREDICT: int = 32768
    EVAL_JUDGE_NUM_PREDICT: int = 128
    EVAL_TIMEOUT_SECONDS: int = 900
    # 仅使用自动判定结果：开启时 needs_review（人工评审）任务不计入成功率分母，
    # 成功率只按自动判定的 success/fail 计算（人工任务仍保留在逐条明细中）。
    EVAL_AUTO_ONLY: bool = True
    # 所有任务都走自动判定：忽略任务上的 judge:"human" 分流；
    # 无自动判定条件（无 expected/verify）的任务采用弱判定，并在 summary.md 标注需补充人工评审。
    EVAL_FORCE_AUTO_JUDGE: bool = True

    EVIDENCE_DIR: str = "./evidence"

    # 评测任务 files 字段引用的数据根目录（检索/抽取/翻译/摘要等「读取文件」用例的落地位置）
    DATA_ROOT: str = os.path.abspath(
        os.path.join(os.path.dirname(__file__), "..", "..", "..", "..", "_gencoderepo")
    )

    class Config:
        env_file = ".env"
        extra = "ignore"


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
