"""books.toscrape.com: lista paginada de livros e página de detalhe de cada um."""

from decimal import Decimal

from selectolax.lexbor import LexborHTMLParser

from coletor.coleta import link, proxima_pagina, texto

ESTRELAS = {"One": 1, "Two": 2, "Three": 3, "Four": 4, "Five": 5}


def parse_lista(html: str, url: str) -> tuple[list[str], str | None]:
    """Links absolutos dos livros da página e a URL da próxima página (ou None)."""
    arvore = LexborHTMLParser(html)
    links = [link(a, url) for a in arvore.css("article.product_pod h3 a")]
    return links, proxima_pagina(arvore, url)


def parse_detalhe(html: str) -> dict[str, object]:
    arvore = LexborHTMLParser(html)
    principal = ".product_main"  # a página também lista livros relacionados com preço e estrelas
    return {
        "titulo": texto(arvore, f"{principal} h1"),
        "categoria": texto(arvore, "ul.breadcrumb li:nth-child(3) a"),
        "preco": Decimal(texto(arvore, f"{principal} .price_color").lstrip("£")),
        "avaliacao": next(
            (n for nome, n in ESTRELAS.items() if arvore.css_first(f"{principal} .{nome}")), 0
        ),
        "disponivel": texto(arvore, f"{principal} .availability").startswith("In stock"),
    }
