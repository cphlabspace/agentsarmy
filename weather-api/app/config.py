"""Application configuration using Pydantic Settings."""
from pydantic_settings import BaseSettings, SettingsConfigDict
from functools import lru_cache


class Settings(BaseSettings):
    """Application settings with environment variable support."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore"
    )

    # API Configuration
    app_name: str = "Weather Forecast API"
    app_version: str = "1.0.0"
    debug: bool = False

    # OpenWeatherMap Configuration
    openweather_api_key: str
    openweather_base_url: str = "https://pro.openweathermap.org/data/2.5"
    openweather_timeout: int = 10

    # Redis Configuration (optional for caching)
    redis_enabled: bool = False
    redis_host: str = "localhost"
    redis_port: int = 6379
    redis_db: int = 0
    redis_password: str | None = None
    cache_ttl: int = 3600  # 1 hour cache

    # Rate Limiting
    rate_limit_enabled: bool = True
    rate_limit_calls: int = 60
    rate_limit_period: int = 60  # seconds

    # CORS
    cors_origins: list[str] = ["*"]
    cors_allow_credentials: bool = True
    cors_allow_methods: list[str] = ["*"]
    cors_allow_headers: list[str] = ["*"]


@lru_cache
def get_settings() -> Settings:
    """Get cached settings instance."""
    return Settings()
