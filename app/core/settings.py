from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    PROJECT_NAME: str = "URL Shortener API"
    VERSION: str = "0.1.0"
    DEBUG: bool = False

    # Configurações do Mongo
    MONGO_URL: str
    MONGO_DB_NAME: str = "url_shortener_db"
    REDIS_URL: str = "redis://localhost:6379/0"  # Fallback local

    model_config = SettingsConfigDict(
        env_file=".env", env_file_encoding="utf-8", extra="ignore"
    )


settings = Settings()
