from decimal import Decimal
from typing import Annotated, Literal

from fastapi import APIRouter, HTTPException, Query
from sqlalchemy import func, select

from api.esquemas import Erro, LivroDetalhe, LivroSaida, Pagina
from api.rotas import Sessao
from coletor.modelos import Livro

router = APIRouter(prefix="/livros", tags=["livros"])

Ordem = Literal["titulo", "-titulo", "preco", "-preco", "avaliacao", "-avaliacao"]
COLUNAS = {"titulo": Livro.titulo, "preco": Livro.preco_atual, "avaliacao": Livro.avaliacao}


@router.get("")
def listar_livros(
    sessao: Sessao,
    busca: Annotated[
        str | None, Query(description="Parte do título, sem diferenciar caixa")
    ] = None,
    categoria: str | None = None,
    preco_min: Annotated[Decimal | None, Query(ge=0)] = None,
    preco_max: Annotated[Decimal | None, Query(ge=0)] = None,
    avaliacao_min: Annotated[int | None, Query(ge=1, le=5)] = None,
    ordem: Ordem = "titulo",
    pagina: Annotated[int, Query(ge=1)] = 1,
    por_pagina: Annotated[int, Query(ge=1, le=100)] = 20,
) -> Pagina[LivroSaida]:
    filtros = []
    if busca is not None:
        filtros.append(Livro.titulo.icontains(busca, autoescape=True))
    if categoria is not None:
        filtros.append(Livro.categoria == categoria)
    if preco_min is not None:
        filtros.append(Livro.preco_atual >= preco_min)
    if preco_max is not None:
        filtros.append(Livro.preco_atual <= preco_max)
    if avaliacao_min is not None:
        filtros.append(Livro.avaliacao >= avaliacao_min)

    coluna = COLUNAS[ordem.lstrip("-")]
    ordenacao = coluna.desc() if ordem.startswith("-") else coluna.asc()
    livros = sessao.scalars(
        select(Livro)
        .where(*filtros)
        .order_by(ordenacao, Livro.id)
        .offset((pagina - 1) * por_pagina)
        .limit(por_pagina)
    ).all()
    total = sessao.scalar(select(func.count()).select_from(Livro).where(*filtros)) or 0
    return Pagina[LivroSaida](
        itens=[LivroSaida.model_validate(livro) for livro in livros],
        total=total,
        pagina=pagina,
        por_pagina=por_pagina,
    )


@router.get("/{livro_id}", responses={404: {"model": Erro}})
def detalhar_livro(livro_id: int, sessao: Sessao) -> LivroDetalhe:
    livro = sessao.get(Livro, livro_id)
    if livro is None:
        raise HTTPException(404, "Livro não encontrado")
    return LivroDetalhe.model_validate(livro)
