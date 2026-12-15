# coletor-precos

Projeto de demonstração: coleta de catálogo de livros com histórico de preço em PostgreSQL e API FastAPI.

## Rodar localmente (Ubuntu)

```bash
cp .env.example .env
docker compose up -d   # ou um PostgreSQL local com os bancos coletor e coletor_teste
uv sync
uv run pytest -q
```
