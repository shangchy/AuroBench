# -*- coding: utf-8 -*-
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
    EVAL_JUDGE_NUM_PREDICT: int = 128
    EVAL_TIMEOUT_SECONDS: int = 900

    EVIDENCE_DIR: str = "./evidence"

    class Config:
        env_file = ".env"
        extra = "ignore"


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
