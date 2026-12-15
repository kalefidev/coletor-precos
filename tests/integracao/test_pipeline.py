"""Pipeline completo contra o banco de teste, com um navegador falso que serve HTML salvo."""

import asyncio
from decimal import Decimal
from pathlib import Path

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from coletor import pipeline
from coletor.coleta import Baixar, citacoes
from coletor.modelos import Autor, Citacao, Coleta, HistoricoPreco, Livro

FIXTURES = Path(__file__).parents[1] / "fixtures_html"
LIVROS = "https://books.toscrape.com/catalogue/"
LIVRO_1000 = LIVROS + "a-light-in-the-attic_1000/index.html"


def ler(nome: str) -> str:
    return (FIXTURES / nome).read_text(encoding="utf-8")


def coletar(sessao: Session, fonte: str, paginas: dict[str, str], limite: int = 1) -> Coleta:
    async def baixar(url: str) -> str:
        return paginas[url]  # URL sem fixture vira KeyError, como uma página fora do ar

    navegador_falso: Baixar = baixar
    return asyncio.run(pipeline.executar(sessao, fonte, navegador_falso, limite))


def paginas_de_livros() -> dict[str, str]:
    return {
        LIVROS + "page-1.html": ler("livros_lista_1.html"),
        LIVRO_1000: ler("livros_detalhe_1000.html"),
        LIVROS + "tipping-the-velvet_999/index.html": ler("livros_detalhe_999.html"),
    }


def contar(sessao: Session, modelo: type[object]) -> int:
    return sessao.scalar(select(func.count()).select_from(modelo)) or 0


def test_coleta_de_livros_grava_e_conta_paginas_que_falharam(sessao: Session) -> None:
    coleta = coletar(sessao, "livros", paginas_de_livros())

    assert (coleta.status, coleta.novos, coleta.erros) == ("ok", 2, 18)
    livro = sessao.scalars(select(Livro).where(Livro.url == LIVRO_1000)).one()
    assert (livro.titulo, livro.categoria, livro.preco_atual) == (
        "A Light in the Attic",
        "Poetry",
        Decimal("51.77"),
    )
    assert [h.preco for h in livro.historico] == [Decimal("51.77")]


def test_segunda_coleta_nao_duplica_nada(sessao: Session) -> None:
    coletar(sessao, "livros", paginas_de_livros())
    segunda = coletar(sessao, "livros", paginas_de_livros())

    assert (segunda.novos, segunda.atualizados, segunda.precos_alterados) == (0, 0, 0)
    assert contar(sessao, Livro) == 2
    assert contar(sessao, HistoricoPreco) == 2


def test_preco_alterado_cria_historico(sessao: Session) -> None:
    paginas = paginas_de_livros()
    coletar(sessao, "livros", paginas)
    paginas[LIVRO_1000] = paginas[LIVRO_1000].replace("£51.77", "£45.00")
    segunda = coletar(sessao, "livros", paginas)

    assert (segunda.novos, segunda.atualizados, segunda.precos_alterados) == (0, 1, 1)
    livro = sessao.scalars(select(Livro).where(Livro.url == LIVRO_1000)).one()
    assert livro.preco_atual == Decimal("45.00")
    assert sorted(h.preco for h in livro.historico) == [Decimal("45.00"), Decimal("51.77")]


def test_livro_invalido_e_descartado_sem_derrubar_a_coleta(sessao: Session) -> None:
    paginas = paginas_de_livros()
    paginas[LIVRO_1000] = paginas[LIVRO_1000].replace("£51.77", "£0.00")
    coleta = coletar(sessao, "livros", paginas)

    assert (coleta.status, coleta.novos, coleta.erros) == ("ok", 1, 19)


def test_lista_inacessivel_encerra_a_coleta_com_erro(sessao: Session) -> None:
    coleta = coletar(sessao, "livros", {})

    assert (coleta.status, coleta.novos) == ("erro", 0)
    assert coleta.fim is not None


def test_citacoes_reaproveitam_autor_e_nao_duplicam(sessao: Session) -> None:
    paginas = {f"{citacoes.URL_BASE}page/{n}/": ler(f"citacoes_lista_{n}.html") for n in (1, 2)}
    primeira = coletar(sessao, "citacoes", paginas, limite=2)
    segunda = coletar(sessao, "citacoes", paginas, limite=2)

    autores = {
        item["autor"]
        for pagina in paginas.items()
        for item in citacoes.parse_lista(pagina[1], pagina[0])[0]
    }
    assert (primeira.status, primeira.novos, primeira.erros) == ("ok", 20, 0)
    assert (segunda.novos, segunda.atualizados) == (0, 0)
    assert contar(sessao, Citacao) == 20
    assert contar(sessao, Autor) == len(autores)
