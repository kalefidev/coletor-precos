from datetime import datetime
from decimal import Decimal
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class Erro(BaseModel):
    """Formato único de erro de todas as rotas."""

    status: int = Field(examples=[404])
    erro: str = Field(examples=["Livro não encontrado"])
    detalhes: list[dict[str, object]] | None = Field(default=None, examples=[None])


class HistoricoSaida(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    preco: Decimal = Field(examples=["51.77"])
    coletado_em: datetime


class LivroSaida(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int = Field(examples=[1])
    titulo: str = Field(examples=["A Light in the Attic"])
    url: str = Field(
        examples=["https://books.toscrape.com/catalogue/a-light-in-the-attic_1000/index.html"]
    )
    categoria: str = Field(examples=["Poetry"])
    avaliacao: int = Field(examples=[3])
    disponivel: bool = Field(examples=[True])
    preco_atual: Decimal = Field(examples=["51.77"])


class LivroDetalhe(LivroSaida):
    historico: list[HistoricoSaida]


class CitacaoSaida(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int = Field(examples=[1])
    texto: str = Field(examples=["“A day without sunshine is like, you know, night.”"])
    autor: str = Field(examples=["Steve Martin"])
    tags: list[str] = Field(examples=[["humor", "obvious", "simile"]])


class Pagina[T](BaseModel):
    itens: list[T]
    total: int = Field(examples=[1000])
    pagina: int = Field(examples=[1])
    por_pagina: int = Field(examples=[20])


class Variacao(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    livro_id: int = Field(examples=[1])
    titulo: str = Field(examples=["A Light in the Attic"])
    preco_inicial: Decimal = Field(examples=["50.00"])
    preco_atual: Decimal = Field(examples=["51.77"])
    variacao: Decimal = Field(examples=["1.77"])
    percentual: Decimal = Field(examples=["3.54"])


class Variacoes(BaseModel):
    desde: datetime
    altas: list[Variacao]
    quedas: list[Variacao]


class PedidoColeta(BaseModel):
    fonte: Literal["livros", "citacoes"] = Field(examples=["livros"])
    limite_paginas: int = Field(default=50, ge=1, le=50, examples=[3])


class ColetaAgendada(BaseModel):
    mensagem: str = Field(examples=["Coleta agendada"])
    fonte: str = Field(examples=["livros"])
    limite_paginas: int = Field(examples=[3])


class ColetaSaida(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int = Field(examples=[12])
    fonte: str = Field(examples=["livros"])
    inicio: datetime
    fim: datetime | None
    status: str = Field(examples=["ok"])
    novos: int = Field(examples=[0])
    atualizados: int = Field(examples=[3])
    precos_alterados: int = Field(examples=[1])
    erros: int = Field(examples=[0])
