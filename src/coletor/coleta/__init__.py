"""Helpers de parse compartilhados pelos coletores."""

from urllib.parse import urljoin

from selectolax.lexbor import LexborHTMLParser, LexborNode


def texto(no: LexborHTMLParser | LexborNode, seletor: str) -> str:
    achado = no.css_first(seletor)
    if achado is None:
        raise ValueError(f"seletor não encontrado: {seletor}")
    return achado.text(strip=True)


def link(no: LexborNode, url_da_pagina: str) -> str:
    return urljoin(url_da_pagina, no.attributes.get("href") or "")


def proxima_pagina(arvore: LexborHTMLParser, url_da_pagina: str) -> str | None:
    no = arvore.css_first("li.next a")
    return link(no, url_da_pagina) if no else None
