from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    gcp_project_id: str
    gcp_location: str = "us-central1"
    bq_max_bytes_billed: int = 10 * 1024**3  # 10 GB
    gemini_model: str = "gemini-1.5-flash-002"
    cors_origins: list[str] = ["http://localhost:3000"]

    class Config:
        env_file = ".env"


settings = Settings()
