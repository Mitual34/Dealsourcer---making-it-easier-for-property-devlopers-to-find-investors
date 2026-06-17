from pydantic_settings import BaseSettings
from pydantic import ConfigDict


class Settings(BaseSettings):
    # Database
    database_url: str = "postgresql+asyncpg://postgres:postgres@localhost/dealsourcer"

    # Redis
    redis_url: str = "redis://localhost:6379/0"

    # JWT
    jwt_secret: str = "change-me-in-production"
    jwt_algorithm: str = "HS256"
    access_token_expire_minutes: int = 30

    # AWS / S3 (MinIO compatible)
    aws_access_key_id: str = "minioadmin"
    aws_secret_access_key: str = "minioadmin"
    aws_endpoint_url: str = "http://localhost:9000"
    aws_bucket_name: str = "dealsourcer"

    # LLM
    llm_api_key: str = "mock-key"
    llm_model: str = "gpt-4"

    # External APIs (mock for now)
    enrichment_api_key: str = "mock"
    investor_db_api_key: str = "mock"

    model_config = ConfigDict(env_file=".env", extra="ignore")


settings = Settings()