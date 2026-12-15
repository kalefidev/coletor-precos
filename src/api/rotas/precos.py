from datetime import UTC, datetime, timedelta
from typing import Annotated, Any

from fastapi import APIRouter, Query
from sqlalchemy import ColumnElement, case, func, select
from sqlalchemy.dialects.postgresql import distinct_on

from api.esquemas import Variacao, Variacoes
from api.rotas import Sessao
from coletor.modelos import HistoricoPreco, Livro

router = APIRouter(prefix="/precos", tags=["preços"])


@router.get("/variacoes")
def variacoes(
    sessao: Sessao,
    dias: Annotated[int, Query(ge=1, le=365)] = 30,
    limite: Annotated[int, Query(ge=1, le=50)] = 10,
) -> Variacoes:
    """Maiores altas e quedas: preço atual contra o preço vigente no início do período
    (ou o primeiro preço registrado, para livros que surgiram dentro dele)."""
    desde = datetime.now(UTC) - timedelta(days=dias)
    distancia = func.abs(func.extract("epoch", HistoricoPreco.coletado_em - desde))
    inicial = (
        select(HistoricoPreco.livro_id, HistoricoPreco.preco)
        .ext(distinct_on(HistoricoPreco.livro_id))
        .order_by(
            HistoricoPreco.livro_id,
            case((HistoricoPreco.coletado_em <= desde, 0), else_=1),
            distancia,
        )
        .subquery()
    )
    variacao = Livro.preco_atual - inicial.c.preco
    percentual = func.round(variacao * 100 / inicial.c.preco, 2)
    consulta = select(
        Livro.id.label("livro_id"),
        Livro.titulo,
        inicial.c.preco.label("preco_inicial"),
        Livro.preco_atual,
        variacao.label("variacao"),
        percentual.label("percentual"),
    ).join(inicial, inicial.c.livro_id == Livro.id)

    def top(filtro: ColumnElement[bool], ordem: ColumnElement[Any]) -> list[Variacao]:
        linhas = sessao.execute(consulta.where(filtro).order_by(ordem, Livro.id).limit(limite))
        return [Variacao.model_validate(linha) for linha in linhas]

    return Variacoes(
        desde=desde,
        altas=top(variacao > 0, percentual.desc()),
        quedas=top(variacao < 0, percentual.asc()),
    )
