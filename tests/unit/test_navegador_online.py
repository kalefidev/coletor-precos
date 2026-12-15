"""Único teste que acessa a internet: `uv run pytest -m online`."""

import asyncio

import pytest

from coletor.coleta import citacoes, navegador


@pytest.mark.online
def test_navegador_baixa_e_parseia_pagina_real() -> None:
    url = citacoes.URL_BASE + "page/1/"

    async def baixar_uma() -> str:
        async with navegador.abrir(pausa=0) as baixar:
            return await baixar(url)

    itens, proxima = citacoes.parse_lista(asyncio.run(baixar_uma()), url)
    assert len(itens) == 10
    assert proxima == citacoes.URL_BASE + "page/2/"
