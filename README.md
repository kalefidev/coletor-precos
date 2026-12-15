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

## Endpoints

- `GET /saude`
- `GET /livros`: filtros `categoria`, `preco_min`, `preco_max`, `avaliacao_min`; `ordem` (`titulo`, `preco`, `avaliacao`, com `-` para decrescente); `pagina` e `por_pagina` (até 100)
- `GET /livros/{id}`: livro com histórico de preço
