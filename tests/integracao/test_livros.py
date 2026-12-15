from datetime import UTC, datetime
from decimal import Decimal

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from coletor.modelos import Fonte, HistoricoPreco, Livro

BASE = "https://books.toscrape.com/catalogue"


@pytest.fixture
def livros(sessao: Session) -> list[Livro]:
    fonte = Fonte(nome="books.toscrape.com", url_base="https://books.toscrape.com")
    dados = [
        ("A Light in the Attic", "Poetry", 3, "51.77"),
        ("Tipping the Velvet", "Historical Fiction", 1, "53.74"),
        ("Soumission", "Fiction", 1, "50.10"),
        ("Sharp Objects", "Mystery", 4, "47.82"),
        ("Shakespeare's Sonnets", "Poetry", 4, "20.66"),
    ]
    itens = [
        Livro(
            fonte=fonte,
            titulo=titulo,
            url=f"{BASE}/{i}/index.html",
            categoria=categoria,
            avaliacao=avaliacao,
            disponivel=True,
            preco_atual=Decimal(preco),
        )
        for i, (titulo, categoria, avaliacao, preco) in enumerate(dados)
    ]
    sessao.add_all(itens)
    sessao.flush()
    return itens


def test_saude(cliente: TestClient) -> None:
    resposta = cliente.get("/saude")
    assert resposta.status_code == 200
    assert resposta.json() == {"status": "ok"}


def test_lista_paginada_por_titulo(cliente: TestClient, livros: list[Livro]) -> None:
    corpo = cliente.get("/livros", params={"por_pagina": 2, "pagina": 2}).json()
    assert corpo["total"] == 5
    assert [livro["titulo"] for livro in corpo["itens"]] == ["Sharp Objects", "Soumission"]
    assert corpo["itens"][0]["preco_atual"] == "47.82"


def test_filtros_e_ordem(cliente: TestClient, livros: list[Livro]) -> None:
    corpo = cliente.get("/livros", params={"categoria": "Poetry", "ordem": "-preco"}).json()
    assert [livro["preco_atual"] for livro in corpo["itens"]] == ["51.77", "20.66"]

    params: dict[str, str | int] = {
        "preco_min": "48",
        "preco_max": "52",
        "avaliacao_min": 1,
        "ordem": "preco",
    }
    corpo = cliente.get("/livros", params=params).json()
    assert [livro["titulo"] for livro in corpo["itens"]] == ["Soumission", "A Light in the Attic"]

    corpo = cliente.get("/livros", params={"avaliacao_min": 4, "ordem": "-avaliacao"}).json()
    assert corpo["total"] == 2

    corpo = cliente.get("/livros", params={"busca": "SHA"}).json()
    assert [livro["titulo"] for livro in corpo["itens"]] == [
        "Shakespeare's Sonnets",
        "Sharp Objects",
    ]


@pytest.mark.parametrize(
    "params", [{"por_pagina": 0}, {"por_pagina": 101}, {"ordem": "url"}, {"avaliacao_min": 6}]
)
def test_parametros_invalidos(cliente: TestClient, params: dict[str, str | int]) -> None:
    assert cliente.get("/livros", params=params).status_code == 422


def test_detalhe_com_historico(cliente: TestClient, sessao: Session, livros: list[Livro]) -> None:
    livro = livros[0]
    sessao.add_all(
        [
            HistoricoPreco(
                livro_id=livro.id,
                preco=Decimal("49.90"),
                coletado_em=datetime(2026, 12, 2, tzinfo=UTC),
            ),
            HistoricoPreco(
                livro_id=livro.id,
                preco=Decimal("45.00"),
                coletado_em=datetime(2026, 12, 1, tzinfo=UTC),
            ),
        ]
    )
    sessao.flush()

    corpo = cliente.get(f"/livros/{livro.id}").json()
    assert corpo["titulo"] == "A Light in the Attic"
    assert [h["preco"] for h in corpo["historico"]] == ["45.00", "49.90"]


def test_detalhe_inexistente(cliente: TestClient) -> None:
    assert cliente.get("/livros/999999").status_code == 404


def test_url_do_livro_e_unica(sessao: Session, livros: list[Livro]) -> None:
    duplicado = Livro(
        fonte_id=livros[0].fonte_id,
        titulo="Outro",
        url=livros[0].url,
        categoria="Poetry",
        avaliacao=1,
        disponivel=True,
        preco_atual=Decimal("1.00"),
    )
    sessao.add(duplicado)
    with pytest.raises(IntegrityError):
        sessao.flush()
