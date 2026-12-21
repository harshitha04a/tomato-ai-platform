from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = "Tomato AI Platform"
    app_env: str = "development"
    eval_hooks_enabled: bool = False

    database_url: str
    redis_url: str

    ollama_enabled: bool = True
    ollama_base_url: str = "http://localhost:11434/v1"

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )


settings = Settings()