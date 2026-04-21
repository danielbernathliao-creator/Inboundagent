from functools import lru_cache

from pydantic import model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    database_url: str = "postgresql+asyncpg://postgres:postgres@localhost:5432/inbound_agent"
    openai_api_key: str = ""
    gmail_credentials_json: str = ""
    use_mock_llm: bool = True
    use_mock_email: bool = True
    openai_model: str = "gpt-4o-mini"
    api_host: str = "0.0.0.0"
    api_port: int = 8000

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    @model_validator(mode="after")
    def apply_mock_defaults(self) -> "Settings":
        self.use_mock_llm = not bool(self.openai_api_key.strip())
        self.use_mock_email = not bool(self.gmail_credentials_json.strip())
        return self


@lru_cache
def get_settings() -> Settings:
    return Settings()
