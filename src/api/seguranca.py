"""Chave de API para rotas de escrita e limite simples de requisições por IP."""

import secrets
import time
from typing import Annotated

from fastapi import Depends, HTTPException, Request
from fastapi.security import APIKeyHeader

from coletor.config import config

cabecalho_chave = APIKeyHeader(name="X-API-Key", auto_error=False)


def exigir_chave(chave: Annotated[str | None, Depends(cabecalho_chave)]) -> None:
    if not config.api_key:
        raise HTTPException(503, "Disparo de coleta desligado neste ambiente (API_KEY ausente)")
    if chave is None or not secrets.compare_digest(chave, config.api_key):
        raise HTTPException(401, "X-API-Key ausente ou inválida")


class LimiteTaxa:
    """Janela fixa de 1 minuto por IP, em memória (vale por processo/instância)."""

    def __init__(self, por_minuto: int) -> None:
        self.por_minuto = por_minuto
        self.zerar()

    def zerar(self) -> None:
        self.janela = 0
        self.contagem: dict[str, int] = {}

    def permitir(self, chave: str) -> bool:
        janela = int(time.time() // 60)
        if janela != self.janela:
            self.janela, self.contagem = janela, {}
        self.contagem[chave] = self.contagem.get(chave, 0) + 1
        return self.contagem[chave] <= self.por_minuto


limite = LimiteTaxa(config.limite_por_minuto)


def ip_do_cliente(request: Request) -> str:
    encaminhado = request.headers.get("x-forwarded-for")
    if encaminhado:
        return encaminhado.split(",")[0].strip()
    return request.client.host if request.client else "desconhecido"
