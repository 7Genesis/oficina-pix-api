from functools import lru_cache

from pydantic import Field, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Configuração lida das variáveis de ambiente e do .env."""

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    database_url: str
    jwt_secret: SecretStr = Field(min_length=32)
    jwt_expire_minutes: int = 60
    webhook_secret: SecretStr = Field(min_length=32)
    gateway_base_url: str = "https://www.juntosefaz.com.br/gateway/api/v1"
    gateway_token: SecretStr
    gateway_timeout_seconds: float = 10.0


@lru_cache
def get_settings() -> Settings:
    return Settings()