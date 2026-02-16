from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    database_url: str = "postgresql+asyncpg://muxed:muxed_dev_2026@db:5432/muxedroutes"
    database_url_sync: str = "postgresql+psycopg2://muxed:muxed_dev_2026@db:5432/muxedroutes"
    redis_url: str = "redis://redis:6379/0"
    osrm_url: str = "http://osrm:5000"
    osrm_foot_url: str = "http://osrm-foot:5001"
    otp_url: str = "http://otp:8080"
    transit_api_key: str = ""
    environment: str = "development"
    log_level: str = "info"
    cors_origins: list[str] = [
        "http://localhost:3000",
        "http://localhost:5173",
        "http://127.0.0.1:3000",
    ]

    model_config = {"env_file": ".env", "extra": "ignore"}


settings = Settings()
