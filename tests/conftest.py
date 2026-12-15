from collections.abc import Iterator

import pytest
from sqlalchemy import Engine, create_engine

from coletor.config import config


@pytest.fixture(scope="session")
def engine() -> Iterator[Engine]:
    eng = create_engine(config.test_database_url)
    yield eng
    eng.dispose()
