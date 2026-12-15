"""Helpers de parse compartilhados pelos coletores."""

from collections.abc import Awaitable, Callable
from urllib.parse import urljoin

from selectolax.lexbor import LexborHTMLParser, LexborNode

Baixar = Callable[[str], Awaitable[str]]
"""Recebe uma URL e devolve o HTML (navegador real ou falso nos testes)."""

Item = dict[str, object] | Exception
"""O que um coletor entrega: dados brutos de um item ou o erro que impediu lê-lo."""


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
