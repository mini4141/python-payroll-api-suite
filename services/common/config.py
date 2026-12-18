"""Settings from environment variables (see .env.example). One object shared by all services."""

from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(extra="ignore")

    service_name: str = "payroll-suite"
    database_url: str = "postgresql+asyncpg://payroll:payroll@localhost:5432/payroll"
    kafka_bootstrap: str = "localhost:9092"
    es_url: str = "http://localhost:9200"
    redis_url: str = "redis://localhost:6379/0"

    s3_bucket: str = "python-payroll-api-suite-payslips"
    s3_endpoint: str | None = None  # set locally (LocalStack); empty on AWS
    aws_region: str = "ap-southeast-2"

    llm_url: str = "http://localhost:8080"
    llm_timeout_seconds: float = 5.0
    llm_concurrency: int = 4

    invoicing_grpc: str = "localhost:50051"
    payroll_url: str = "http://localhost:8010"
    invoicing_url: str = "http://localhost:8020"
    search_url: str = "http://localhost:8030"

    jwt_secret: str = "dev-only-change-me"
    demo_user: str = "demo@payroll.local"
    demo_password: str = "demo"
    login_limit_per_minute: int = 5
    api_limit_per_minute: int = 600


@lru_cache
def settings() -> Settings:
    return Settings()
