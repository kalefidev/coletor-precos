from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Config(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    database_url: str = "postgresql+psycopg://coletor:coletor@localhost:5432/coletor"
    test_database_url: str = "postgresql+psycopg://coletor:coletor@localhost:5432/coletor_teste"
    pausa_segundos: float = 1.0
    api_key: str = ""
    limite_por_minuto: int = 60

    @field_validator("database_url", "test_database_url")
    @classmethod
    def usar_psycopg(cls, url: str) -> str:
        """Aceita a URL como o Neon entrega (postgres:// ou postgresql://) e usa o psycopg 3."""
        esquema, _, resto = url.partition("://")
        return f"postgresql+psycopg://{resto}" if esquema in ("postgres", "postgresql") else url


config = Config()
