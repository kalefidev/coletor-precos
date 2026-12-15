import pytest

from coletor.config import Config


@pytest.mark.parametrize(
    ("url", "esperada"),
    [
        (
            "postgresql://neon.tech/db?sslmode=require",
            "postgresql+psycopg://neon.tech/db?sslmode=require",
        ),
        ("postgres://h/db", "postgresql+psycopg://h/db"),
        ("postgresql+psycopg://h/db", "postgresql+psycopg://h/db"),
    ],
)
def test_database_url_usa_psycopg(url: str, esperada: str) -> None:
    assert Config(database_url=url).database_url == esperada
