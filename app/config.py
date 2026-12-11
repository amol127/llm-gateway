from pydantic_settings import BaseSettings, SettingsConfigDict
from pydantic import SecretStr


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env")
    anthropic_api_key: str = ""
    gemini_api_key: SecretStr = SecretStr("")
    database_url: str = "postgresql+asyncpg://gateway:gateway@localhost:5433/gateway"

    redis_url: str = "redis://localhost:6379/0"
    rate_limit_capacity: int = 50      # max burst
    rate_limit_refill_per_sec: float = 1.0
    cache_ttl_seconds: int = 3600
    semantic_threshold: float = 0.92
    pii_mode: str = "mask"

    timing_enabled: bool = False

    docs_enabled: bool = True


    

settings = Settings()