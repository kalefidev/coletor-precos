"""Linha de comando: `uv run coletor --fonte livros --limite-paginas 3`."""

import argparse
import asyncio
import logging

from coletor import pipeline
from coletor.coleta import navegador
from coletor.config import config
from coletor.db import SessaoLocal

log = logging.getLogger("coletor")


async def rodar(fonte: str, limite_paginas: int) -> bool:
    async with navegador.abrir(config.pausa_segundos) as baixar:
        with SessaoLocal() as sessao:
            c = await pipeline.executar(sessao, fonte, baixar, limite_paginas)
            log.info(
                "coleta %d de %s: %s; novos=%d atualizados=%d precos_alterados=%d erros=%d",
                *(c.id, fonte, c.status, c.novos, c.atualizados, c.precos_alterados, c.erros),
            )
            return c.status == "ok"


def main() -> None:
    parser = argparse.ArgumentParser(prog="coletor", description="Coleta catálogo e preços.")
    parser.add_argument("--fonte", choices=sorted(pipeline.FONTES), required=True)
    parser.add_argument("--limite-paginas", type=int, default=100)
    args = parser.parse_args()
    logging.basicConfig(
        level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s"
    )
    raise SystemExit(0 if asyncio.run(rodar(args.fonte, args.limite_paginas)) else 1)
