# coletor-precos

Projeto de demonstração: coleta de catálogo de livros com histórico de preço em PostgreSQL e API FastAPI.

## Rodar localmente (Ubuntu)

```bash
cp .env.example .env
docker compose up -d   # ou um PostgreSQL local com os bancos coletor e coletor_teste
uv sync
uv run alembic upgrade head
uv run uvicorn api.main:app --reload   # documentação em http://localhost:8000/docs
uv run pytest -q
```

## Coleta

```bash
uv run playwright install --with-deps chromium   # uma vez (instala o navegador e libs do sistema)
uv run coletor --fonte livros --limite-paginas 3
uv run coletor --fonte citacoes
```

- Fontes: [books.toscrape.com](https://books.toscrape.com) e [quotes.toscrape.com](https://quotes.toscrape.com), sites públicos feitos para treino de coleta.
- Coleta educada: Chromium headless sem imagens, fontes e CSS; User-Agent do projeto; respeita `robots.txt`; uma página por vez com pausa (`PAUSA_SEGUNDOS`, padrão 1 s); até 3 tentativas com espera crescente.
- Pipeline: parse → validação com Pydantic → upsert pela URL canônica → nova linha em `historico_preco` só quando o preço muda. Cada execução grava uma linha em `coletas` com os contadores (novos, atualizados, preços alterados, erros). Um item com problema é descartado e contado sem derrubar a coleta.
- Testes sem rede: os parsers rodam sobre HTML salvo em `tests/fixtures_html/` e o pipeline usa um navegador falso que serve esses arquivos. `uv run pytest -m online` roda o único teste que acessa o site de verdade.

## Endpoints

- `GET /saude`
- `GET /livros`: filtros `categoria`, `preco_min`, `preco_max`, `avaliacao_min`; `ordem` (`titulo`, `preco`, `avaliacao`, com `-` para decrescente); `pagina` e `por_pagina` (até 100)
- `GET /livros/{id}`: livro com histórico de preço
