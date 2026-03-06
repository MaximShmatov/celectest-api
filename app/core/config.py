from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    database_url: str = "postgresql+asyncpg://postgres:postgres@db:5432/postgres"
    localhost_database_url: str = "postgresql+asyncpg://postgres:postgres@localhost/postgres"
    log_level: str = "INFO"
    parse_schedule_minutes: int = 5

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
    )
settings = Settings()
