from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = "Loan Orchestrator"
    enable_sentiment_step: bool = True
    openai_api_key: str | None = None
    openai_model: str = "gpt-4o-mini"
    database_url: str = "sqlite:///./data.db"

    model_config = SettingsConfigDict(env_file=".env", env_prefix="ORCH_")


settings = Settings()
