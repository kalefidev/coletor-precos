import asyncio
from typing import Annotated

from fastapi import APIRouter, BackgroundTasks, Depends, Query
from sqlalchemy import select

from api.esquemas import ColetaAgendada, ColetaSaida, Erro, PedidoColeta
from api.rotas import Sessao
from api.seguranca import exigir_chave
from coletor.modelos import Coleta, Fonte

router = APIRouter(prefix="/coletas", tags=["coletas"])


def executar_coleta(fonte: str, limite_paginas: int) -> None:
    from coletor import cli  # import tardio: a API só carrega o Playwright se disparar coleta

    asyncio.run(cli.rodar(fonte, limite_paginas))


@router.get("")
def ultimas_coletas(
    sessao: Sessao, limite: Annotated[int, Query(ge=1, le=50)] = 10
) -> list[ColetaSaida]:
    linhas = sessao.execute(
        select(*Coleta.__table__.c, Fonte.nome.label("fonte"))
        .join(Fonte, Fonte.id == Coleta.fonte_id)
        .order_by(Coleta.inicio.desc(), Coleta.id.desc())
        .limit(limite)
    )
    return [ColetaSaida.model_validate(linha) for linha in linhas]


@router.post(
    "",
    status_code=202,
    dependencies=[Depends(exigir_chave)],
    responses={401: {"model": Erro}, 503: {"model": Erro}},
)
def disparar_coleta(pedido: PedidoColeta, tarefas: BackgroundTasks) -> ColetaAgendada:
    """Agenda a coleta para rodar depois da resposta. Exige o cabeçalho `X-API-Key`."""
    tarefas.add_task(executar_coleta, pedido.fonte, pedido.limite_paginas)
    return ColetaAgendada(mensagem="Coleta agendada", **pedido.model_dump())
