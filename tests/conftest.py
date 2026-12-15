from collections.abc import Iterator

import pytest
from alembic import command
from alembic.config import Config as AlembicConfig
from fastapi.testclient import TestClient
from sqlalchemy import Engine, create_engine
from sqlalchemy.orm import Session

from api.main import app
from api.seguranca import limite
from coletor.config import config
from coletor.db import get_sessao


@pytest.fixture(scope="session")
def engine() -> Iterator[Engine]:
    alembic_cfg = AlembicConfig("alembic.ini")
    alembic_cfg.set_main_option("sqlalchemy.url", config.test_database_url)
    command.upgrade(alembic_cfg, "head")
    eng = create_engine(config.test_database_url)
    yield eng
    eng.dispose()


@pytest.fixture
def sessao(engine: Engine) -> Iterator[Session]:
    """Sessão dentro de uma transação revertida ao fim de cada teste."""
    with engine.connect() as conn:
        transacao = conn.begin()
        s = Session(bind=conn, join_transaction_mode="create_savepoint")
        yield s
        s.close()
        transacao.rollback()


@pytest.fixture
def cliente(sessao: Session) -> Iterator[TestClient]:
    limite.zerar()
    app.dependency_overrides[get_sessao] = lambda: sessao
    with TestClient(app) as c:
        yield c
    app.dependency_overrides.clear()
