"""
Application configuration loaded from environment variables.
"""
from pydantic_settings import BaseSettings
from functools import lru_cache


class Settings(BaseSettings):
    # Qwen Cloud
    QWEN_API_KEY: str = "your_qwen_api_key_here"
    QWEN_BASE_URL: str = "https://dashscope.aliyuncs.com/compatible-mode/v1"
    QWEN_MODEL: str = "qwen-max"

    # Alibaba Cloud
    ALIBABA_ACCESS_KEY_ID: str = ""
    ALIBABA_ACCESS_KEY_SECRET: str = ""
    ALIBABA_REGION_ID: str = "ap-southeast-1"
    ALIBABA_OSS_BUCKET: str = "debateforge-assets"
    ALIBABA_OSS_ENDPOINT: str = "https://oss-ap-southeast-1.aliyuncs.com"

    # Redis
    REDIS_URL: str = "redis://localhost:6379"
    REDIS_PASSWORD: str = ""

    # App
    APP_ENV: str = "development"
    APP_PORT: int = 8000
    FRONTEND_URL: str = "http://localhost:3000"
    SECRET_KEY: str = "change_this_in_production"

    # Debate
    MAX_DEBATE_ROUNDS: int = 3
    MAX_CLAIMS_PER_AGENT: int = 5
    DEBATE_TIMEOUT_SECONDS: int = 120

    class Config:
        env_file = ".env"
        case_sensitive = True


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
