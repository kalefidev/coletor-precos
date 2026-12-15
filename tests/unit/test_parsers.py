from decimal import Decimal
from pathlib import Path

import pytest

from coletor.coleta import citacoes, livros

FIXTURES = Path(__file__).parents[1] / "fixtures_html"
LIVROS = "https://books.toscrape.com/catalogue/"
CITACOES = "https://quotes.toscrape.com/page/"


def ler(nome: str) -> str:
    return (FIXTURES / nome).read_text(encoding="utf-8")


def test_lista_de_livros_traz_links_absolutos_e_proxima_pagina() -> None:
    links, proxima = livros.parse_lista(ler("livros_lista_1.html"), LIVROS + "page-1.html")
    assert len(links) == 20
    assert links[0] == LIVROS + "a-light-in-the-attic_1000/index.html"
    assert links[1] == LIVROS + "tipping-the-velvet_999/index.html"
    assert proxima == LIVROS + "page-2.html"


def test_ultima_pagina_de_livros_nao_tem_proxima() -> None:
    links, proxima = livros.parse_lista(ler("livros_lista_50.html"), LIVROS + "page-50.html")
    assert len(links) == 20
    assert proxima is None


@pytest.mark.parametrize(
    ("arquivo", "esperado"),
    [
        (
            "livros_detalhe_1000.html",
            {
                "titulo": "A Light in the Attic",
                "categoria": "Poetry",
                "preco": Decimal("51.77"),
                "avaliacao": 3,
                "disponivel": True,
            },
        ),
        (
            "livros_detalhe_999.html",
            {
                "titulo": "Tipping the Velvet",
                "categoria": "Historical Fiction",
                "preco": Decimal("53.74"),
                "avaliacao": 1,
                "disponivel": True,
            },
        ),
    ],
)
def test_detalhe_do_livro(arquivo: str, esperado: dict[str, object]) -> None:
    assert livros.parse_detalhe(ler(arquivo)) == esperado


def test_detalhe_sem_estoque() -> None:
    html = ler("livros_detalhe_1000.html").replace("In stock (22 available)", "Out of stock")
    assert livros.parse_detalhe(html)["disponivel"] is False


def test_lista_de_citacoes_limpa_aspas_e_traz_tags() -> None:
    itens, proxima = citacoes.parse_lista(ler("citacoes_lista_1.html"), CITACOES + "1/")
    assert itens[0] == {
        "texto": "The world as we have created it is a process of our thinking. "
        "It cannot be changed without changing our thinking.",
        "autor": "Albert Einstein",
        "tags": ["change", "deep-thoughts", "thinking", "world"],
    }
    assert proxima == CITACOES + "2/"


@pytest.mark.parametrize("pagina", [1, 2, 3, 10])
def test_toda_pagina_de_citacoes_tem_10_itens_com_texto_e_autor(pagina: int) -> None:
    itens, _ = citacoes.parse_lista(ler(f"citacoes_lista_{pagina}.html"), f"{CITACOES}{pagina}/")
    assert len(itens) == 10
    assert all(item["texto"] and item["autor"] for item in itens)


def test_citacao_sem_tags_vira_lista_vazia() -> None:
    itens, _ = citacoes.parse_lista(ler("citacoes_lista_3.html"), CITACOES + "3/")
    assert sum(item["tags"] == [] for item in itens) == 1


def test_ultima_pagina_de_citacoes_nao_tem_proxima() -> None:
    _, proxima = citacoes.parse_lista(ler("citacoes_lista_10.html"), CITACOES + "10/")
    assert proxima is None
