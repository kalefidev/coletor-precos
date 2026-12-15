"""Chromium headless educado: User-Agent próprio, robots.txt, uma página por vez, pausa e retry."""

import asyncio
import logging
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from urllib.parse import urljoin
from urllib.robotparser import RobotFileParser

from playwright.async_api import Route, async_playwright

from coletor.coleta import Baixar

USER_AGENT = "coletor-precos/0.1 (projeto de demonstracao; github.com/kalefidev/coletor-precos)"
BLOQUEADOS = {"image", "font", "media", "stylesheet"}
TENTATIVAS = 3

log = logging.getLogger(__name__)


async def _bloquear(route: Route) -> None:
    if route.request.resource_type in BLOQUEADOS:
        await route.abort()
    else:
        await route.continue_()


@asynccontextmanager
async def abrir(pausa: float) -> AsyncIterator[Baixar]:
    """Abre o navegador e entrega `baixar(url) -> html`."""
    robots: dict[str, RobotFileParser] = {}
    async with async_playwright() as pw:
        navegador = await pw.chromium.launch()
        contexto = await navegador.new_context(user_agent=USER_AGENT)
        await contexto.route("**/*", _bloquear)
        pagina = await contexto.new_page()

        async def baixar(url: str) -> str:
            url_robots = urljoin(url, "/robots.txt")
            if url_robots not in robots:
                robots[url_robots] = RobotFileParser(url_robots)
                await asyncio.to_thread(robots[url_robots].read)
            if not robots[url_robots].can_fetch(USER_AGENT, url):
                raise PermissionError(f"robots.txt não permite {url}")
            tentativa = 0
            while True:
                tentativa += 1
                await asyncio.sleep(pausa)
                try:
                    resposta = await pagina.goto(url, wait_until="domcontentloaded")
                    if resposta is None or not resposta.ok:
                        raise RuntimeError(f"HTTP {resposta and resposta.status} em {url}")
                    return await pagina.content()
                except Exception as erro:
                    if tentativa == TENTATIVAS:
                        raise
                    log.warning("tentativa %d falhou em %s: %s", tentativa, url, erro)
                    await asyncio.sleep(2**tentativa)

        yield baixar
