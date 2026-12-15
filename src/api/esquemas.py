from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel, ConfigDict


class HistoricoSaida(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    preco: Decimal
    coletado_em: datetime


class LivroSaida(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    titulo: str
    url: str
    categoria: str
    avaliacao: int
    disponivel: bool
    preco_atual: Decimal


class LivroDetalhe(LivroSaida):
    historico: list[HistoricoSaida]


class PaginaLivros(BaseModel):
    itens: list[LivroSaida]
    total: int
    pagina: int
    por_pagina: int
