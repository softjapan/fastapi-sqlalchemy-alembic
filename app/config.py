from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
    )

    database_url: str = "sqlite+aiosqlite:///./dev.db"
    debug: bool = False
    app_name: str = "Items API"
    app_version: str = "0.1.0"


def get_settings() -> Settings:
    return Settings()
