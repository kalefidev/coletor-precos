"""quotes.toscrape.com: a lista paginada já traz texto, autor e tags (não precisa de detalhe)."""

from selectolax.lexbor import LexborHTMLParser

from coletor.coleta import proxima_pagina, texto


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
