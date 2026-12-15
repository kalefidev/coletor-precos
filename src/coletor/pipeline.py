"""coleta → valida (Pydantic) → upsert idempotente → histórico de preço → fecha a Coleta."""

import logging
from collections.abc import AsyncIterator, Callable
from datetime import UTC, datetime
from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from coletor.coleta import Baixar, Item, citacoes, livros
from coletor.modelos import Autor, Citacao, Coleta, Fonte, HistoricoPreco, Livro

log = logging.getLogger(__name__)


class LivroDados(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    url: str = Field(min_length=1, max_length=500)
    titulo: str = Field(min_length=1, max_length=500)
    categoria: str = Field(min_length=1, max_length=100)
    avaliacao: int = Field(ge=1, le=5)
    disponivel: bool
    preco: Decimal = Field(gt=0, max_digits=10, decimal_places=2)


class CitacaoDados(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    texto: str = Field(min_length=1)
    autor: str = Field(min_length=1, max_length=200)
    tags: list[str]


def salvar_livro(sessao: Session, fonte_id: int, item: dict[str, object], coleta: Coleta) -> None:
    """Upsert pela URL canônica; nova linha de histórico só quando o preço muda."""
    dados = LivroDados.model_validate(item).model_dump()
    preco = dados.pop("preco")
    livro = sessao.scalar(select(Livro).where(Livro.url == dados["url"]))
    if livro is None:
        historico = [HistoricoPreco(preco=preco)]
        sessao.add(Livro(fonte_id=fonte_id, preco_atual=preco, historico=historico, **dados))
        coleta.novos += 1
        return
    if livro.preco_atual != preco:
        livro.historico.append(HistoricoPreco(preco=preco))
        coleta.precos_alterados += 1
    mudancas = {k: v for k, v in {**dados, "preco_atual": preco}.items() if getattr(livro, k) != v}
    for campo, valor in mudancas.items():
        setattr(livro, campo, valor)
    coleta.atualizados += bool(mudancas)


def salvar_citacao(sessao: Session, fonte_id: int, item: dict[str, object], coleta: Coleta) -> None:
    """Upsert por (texto, autor); só as tags podem mudar."""
    dados = CitacaoDados.model_validate(item)
    citacao = sessao.scalar(
        select(Citacao)
        .join(Citacao.autor)
        .where(Citacao.texto == dados.texto, Autor.nome == dados.autor)
    )
    if citacao is None:
        autor = sessao.scalar(select(Autor).where(Autor.nome == dados.autor))
        autor = autor or Autor(nome=dados.autor)
        sessao.add(Citacao(fonte_id=fonte_id, autor=autor, texto=dados.texto, tags=dados.tags))
        coleta.novos += 1
    elif citacao.tags != dados.tags:
        citacao.tags = dados.tags
        coleta.atualizados += 1


Coletar = Callable[[Baixar, int], AsyncIterator[Item]]
Salvar = Callable[[Session, int, dict[str, object], Coleta], None]

FONTES: dict[str, tuple[str, Coletar, Salvar]] = {
    "livros": (livros.URL_BASE, livros.coletar, salvar_livro),
    "citacoes": (citacoes.URL_BASE, citacoes.coletar, salvar_citacao),
}


async def executar(sessao: Session, nome_fonte: str, baixar: Baixar, limite_paginas: int) -> Coleta:
    url_base, coletar, salvar = FONTES[nome_fonte]
    fonte = sessao.scalar(select(Fonte).where(Fonte.nome == nome_fonte))
    if fonte is None:
        fonte = Fonte(nome=nome_fonte, url_base=url_base)
        sessao.add(fonte)
        sessao.flush()
    coleta = Coleta(fonte_id=fonte.id, novos=0, atualizados=0, precos_alterados=0, erros=0)
    sessao.add(coleta)
    try:
        async for item in coletar(baixar, limite_paginas):
            try:
                if isinstance(item, Exception):
                    raise item
                with sessao.begin_nested():  # item inválido desfaz só a si mesmo
                    salvar(sessao, fonte.id, item, coleta)
            except Exception:
                coleta.erros += 1
                log.exception("item descartado")
        coleta.status = "ok"
    except Exception:
        coleta.status = "erro"
        log.exception("coleta de %s interrompida", nome_fonte)
    coleta.fim = datetime.now(UTC)
    sessao.commit()
    return coleta
