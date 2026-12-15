from typing import Annotated

from fastapi import APIRouter, Query
from sqlalchemy import any_, func, select

from api.esquemas import CitacaoSaida, Pagina
from api.rotas import Sessao
from coletor.modelos import Autor, Citacao

router = APIRouter(prefix="/citacoes", tags=["citações"])


@router.get("")
def listar_citacoes(
    sessao: Sessao,
    autor: Annotated[str | None, Query(description="Parte do nome, sem diferenciar caixa")] = None,
    tag: str | None = None,
    pagina: Annotated[int, Query(ge=1)] = 1,
    por_pagina: Annotated[int, Query(ge=1, le=100)] = 20,
) -> Pagina[CitacaoSaida]:
    filtros = []
    if autor is not None:
        filtros.append(Autor.nome.icontains(autor, autoescape=True))
    if tag is not None:
        filtros.append(any_(Citacao.tags) == tag)

    base = select(Citacao).join(Citacao.autor).where(*filtros)
    linhas = sessao.execute(
        base.with_only_columns(Citacao.id, Citacao.texto, Autor.nome.label("autor"), Citacao.tags)
        .order_by(Citacao.id)
        .offset((pagina - 1) * por_pagina)
        .limit(por_pagina)
    )
    total = sessao.scalar(base.with_only_columns(func.count())) or 0
    return Pagina[CitacaoSaida](
        itens=[CitacaoSaida.model_validate(linha) for linha in linhas],
        total=total,
        pagina=pagina,
        por_pagina=por_pagina,
    )
