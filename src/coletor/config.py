from pydantic_settings import BaseSettings, SettingsConfigDict


class Config(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    database_url: str = "postgresql+psycopg://coletor:coletor@localhost:5432/coletor"
    test_database_url: str = "postgresql+psycopg://coletor:coletor@localhost:5432/coletor_teste"
    pausa_segundos: float = 1.0
    api_key: str = ""
    limite_por_minuto: int = 60


config = Config()
