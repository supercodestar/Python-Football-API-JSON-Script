from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings loaded from environment variables (.env)."""

    # Reads from env var API_FOOTBALL_KEY (see .env.example)
    api_football_key: str
    # football-data.org v4 base URL
    api_football_base_url: str = "https://api.football-data.org/v4"

    model_config = SettingsConfigDict(env_file=".env")


settings = Settings()
