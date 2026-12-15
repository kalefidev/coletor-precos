"""quotes.toscrape.com: a lista paginada já traz texto, autor e tags (não precisa de detalhe)."""

from collections.abc import AsyncIterator

from selectolax.lexbor import LexborHTMLParser

from coletor.coleta import Baixar, Item, proxima_pagina, texto

URL_BASE = "https://quotes.toscrape.com/"


async def coletar(baixar: Baixar, limite_paginas: int) -> AsyncIterator[Item]:
    url: str | None = URL_BASE + "page/1/"
    for _ in range(limite_paginas):
        if url is None:
            return
        itens, url = parse_lista(await baixar(url), url)
        for item in itens:
            yield item


def parse_lista(html: str, url: str) -> tuple[list[dict[str, object]], str | None]:
    arvore = LexborHTMLParser(html)
    itens: list[dict[str, object]] = [
        {
            "texto": texto(q, ".text").strip("“”"),
            "autor": texto(q, ".author"),
            "tags": [tag.text(strip=True) for tag in q.css("a.tag")],
        }
        for q in arvore.css("div.quote")
    ]
    return itens, proxima_pagina(arvore, url)
