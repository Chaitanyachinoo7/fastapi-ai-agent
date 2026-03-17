from pydantic_settings import BaseSettings
from functools import lru_cache


class Settings(BaseSettings):
    app_name: str = "FastAPI AI Agent"
    openai_api_key: str
    openai_model: str = "gpt-4o"
    redis_url: str = "redis://localhost:6379"
    max_tokens: int = 1000
    temperature: float = 0.7
    debug: bool = False

    class Config:
        env_file = ".env"


@lru_cache()
def get_settings() -> Settings:
    return Settings()
