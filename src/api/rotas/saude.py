from fastapi import APIRouter
from sqlalchemy import text

from api.rotas import Sessao

router = APIRouter(tags=["saúde"])


@router.get("/saude")
def saude(sessao: Sessao) -> dict[str, str]:
    sessao.execute(text("SELECT 1"))
    return {"status": "ok"}
