from typing import Annotated

from fastapi import Depends
from sqlalchemy.orm import Session

from coletor.db import get_sessao

Sessao = Annotated[Session, Depends(get_sessao)]
