from collections.abc import Iterator

from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker

from coletor.config import config

engine = create_engine(config.database_url, pool_pre_ping=True)  # Neon fecha conexões ociosas
SessaoLocal = sessionmaker(engine)


def get_sessao() -> Iterator[Session]:
    with SessaoLocal() as sessao:
        yield sessao
