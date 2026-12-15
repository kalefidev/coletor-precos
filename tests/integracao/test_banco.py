from sqlalchemy import Engine, text


def test_conecta_no_banco_de_teste(engine: Engine) -> None:
    with engine.connect() as conn:
        assert conn.scalar(text("SELECT 1")) == 1
