from datetime import UTC, datetime, timedelta
from decimal import Decimal

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from api.rotas import coletas
from api.seguranca import limite
from coletor.config import config
from coletor.modelos import Autor, Citacao, Coleta, Fonte, HistoricoPreco, Livro

AGORA = datetime.now(UTC)


def dias_atras(n: int) -> datetime:
    return AGORA - timedelta(days=n)


def livro(fonte: Fonte, titulo: str, precos: list[tuple[int, str]]) -> Livro:
    """precos: (dias atrás, preço); o último vira o preço atual."""
    return Livro(
        fonte=fonte,
        titulo=titulo,
        url=f"https://books.toscrape.com/catalogue/{titulo}/index.html",
        categoria="Poetry",
        avaliacao=3,
        disponivel=True,
        preco_atual=Decimal(precos[-1][1]),
        historico=[HistoricoPreco(preco=Decimal(p), coletado_em=dias_atras(d)) for d, p in precos],
    )


@pytest.fixture
def fonte(sessao: Session) -> Fonte:
    f = Fonte(nome="livros", url_base="https://books.toscrape.com")
    sessao.add(f)
    sessao.flush()
    return f


def test_variacoes_altas_e_quedas(cliente: TestClient, sessao: Session, fonte: Fonte) -> None:
    sessao.add_all(
        [
            livro(fonte, "subiu", [(60, "10.00"), (40, "20.00"), (5, "25.00")]),  # base 20 → +25%
            livro(fonte, "subiu-muito", [(3, "10.00"), (1, "15.00")]),  # novo no período → +50%
            livro(fonte, "caiu", [(45, "40.00"), (2, "30.00")]),  # -25%
            livro(fonte, "estavel", [(50, "12.00")]),
            livro(fonte, "mudou-antes", [(90, "8.00"), (60, "9.00")]),  # fora do período
        ]
    )
    sessao.flush()

    corpo = cliente.get("/precos/variacoes", params={"dias": 30}).json()
    assert [v["titulo"] for v in corpo["altas"]] == ["subiu-muito", "subiu"]
    assert corpo["altas"][1] == corpo["altas"][1] | {
        "preco_inicial": "20.00",
        "preco_atual": "25.00",
        "variacao": "5.00",
        "percentual": "25.00",
    }
    assert [(v["titulo"], v["percentual"]) for v in corpo["quedas"]] == [("caiu", "-25.00")]

    corpo = cliente.get("/precos/variacoes", params={"dias": 30, "limite": 1}).json()
    assert [v["titulo"] for v in corpo["altas"]] == ["subiu-muito"]


@pytest.fixture
def citacoes(sessao: Session, fonte: Fonte) -> None:
    einstein, austen = Autor(nome="Albert Einstein"), Autor(nome="Jane Austen")
    sessao.add_all(
        [
            Citacao(fonte_id=fonte.id, autor=einstein, texto="a", tags=["vida", "humor"]),
            Citacao(fonte_id=fonte.id, autor=einstein, texto="b", tags=["ciencia"]),
            Citacao(fonte_id=fonte.id, autor=austen, texto="c", tags=["humor"]),
        ]
    )
    sessao.flush()


@pytest.mark.usefixtures("citacoes")
def test_citacoes_filtros_e_paginacao(cliente: TestClient) -> None:
    corpo = cliente.get("/citacoes", params={"por_pagina": 2}).json()
    assert corpo["total"] == 3
    assert [c["texto"] for c in corpo["itens"]] == ["a", "b"]
    assert corpo["itens"][0] == corpo["itens"][0] | {"autor": "Albert Einstein"}

    corpo = cliente.get("/citacoes", params={"autor": "einst"}).json()
    assert [c["texto"] for c in corpo["itens"]] == ["a", "b"]

    corpo = cliente.get("/citacoes", params={"tag": "humor"}).json()
    assert [c["autor"] for c in corpo["itens"]] == ["Albert Einstein", "Jane Austen"]

    corpo = cliente.get("/citacoes", params={"autor": "austen", "tag": "ciencia"}).json()
    assert corpo == {"itens": [], "total": 0, "pagina": 1, "por_pagina": 20}


def test_ultimas_coletas(cliente: TestClient, sessao: Session, fonte: Fonte) -> None:
    sessao.add_all(
        [
            Coleta(fonte_id=fonte.id, inicio=dias_atras(2), status="ok", novos=60),
            Coleta(fonte_id=fonte.id, inicio=dias_atras(1), status="erro", erros=1),
        ]
    )
    sessao.flush()

    corpo = cliente.get("/coletas", params={"limite": 1}).json()
    assert len(corpo) == 1
    assert corpo[0] == corpo[0] | {"fonte": "livros", "status": "erro", "erros": 1}


@pytest.fixture
def disparos(monkeypatch: pytest.MonkeyPatch) -> list[tuple[str, int]]:
    chamadas: list[tuple[str, int]] = []
    monkeypatch.setattr(coletas, "executar_coleta", lambda *args: chamadas.append(args))
    monkeypatch.setattr(config, "api_key", "segredo-de-teste")
    return chamadas


def test_disparo_de_coleta(cliente: TestClient, disparos: list[tuple[str, int]]) -> None:
    pedido = {"fonte": "citacoes", "limite_paginas": 2}
    resposta = cliente.post("/coletas", json=pedido, headers={"X-API-Key": "segredo-de-teste"})
    assert resposta.status_code == 202
    assert resposta.json() == {"mensagem": "Coleta agendada", **pedido}
    assert disparos == [("citacoes", 2)]


@pytest.mark.parametrize("cabecalhos", [{}, {"X-API-Key": "errada"}])
def test_disparo_sem_chave_valida(
    cliente: TestClient, disparos: list[tuple[str, int]], cabecalhos: dict[str, str]
) -> None:
    resposta = cliente.post("/coletas", json={"fonte": "livros"}, headers=cabecalhos)
    assert resposta.status_code == 401
    assert resposta.json()["erro"] == "X-API-Key ausente ou inválida"
    assert disparos == []


def test_disparo_desligado_sem_api_key(
    cliente: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(config, "api_key", "")
    resposta = cliente.post("/coletas", json={"fonte": "livros"}, headers={"X-API-Key": ""})
    assert resposta.status_code == 503


def test_erros_padronizados(cliente: TestClient) -> None:
    assert cliente.get("/livros/999999").json() == {
        "status": 404,
        "erro": "Livro não encontrado",
        "detalhes": None,
    }
    corpo = cliente.get("/livros", params={"por_pagina": 0}).json()
    assert corpo["status"] == 422
    assert corpo["detalhes"][0]["loc"] == ["query", "por_pagina"]
    assert cliente.get("/nao-existe").json()["status"] == 404


def test_limite_de_taxa(cliente: TestClient, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(limite, "por_minuto", 2)
    ip = {"X-Forwarded-For": "203.0.113.7"}
    assert [cliente.get("/saude", headers=ip).status_code for _ in range(2)] == [200, 200]
    resposta = cliente.get("/saude", headers=ip)
    assert resposta.status_code == 429
    assert resposta.headers["Retry-After"] == "60"
    assert cliente.get("/saude").status_code == 200  # outro IP


def test_cors_e_openapi(cliente: TestClient) -> None:
    resposta = cliente.get("/saude", headers={"Origin": "https://exemplo.dev"})
    assert resposta.headers["access-control-allow-origin"] == "*"
    esquemas = cliente.get("/openapi.json").json()["components"]["schemas"]
    assert esquemas["PedidoColeta"]["properties"]["fonte"]["examples"] == ["livros"]


def test_painel(cliente: TestClient) -> None:
    assert cliente.get("/", follow_redirects=False).headers["location"] == "/painel/"
    pagina = cliente.get("/painel/")
    assert pagina.status_code == 200
    assert "chart.umd.min.js" in pagina.text
    assert cliente.get("/painel/painel.js").status_code == 200
