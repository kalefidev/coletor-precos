# Duas imagens: `--target api` (slim, sem navegador) e `--target coletor` (com Chromium).
FROM python:3.12-slim AS base
COPY --from=ghcr.io/astral-sh/uv:0.13.15 /uv /bin/uv
ENV UV_COMPILE_BYTECODE=1 UV_LINK_MODE=copy UV_NO_CACHE=1 UV_PYTHON_DOWNLOADS=never \
    PATH="/app/.venv/bin:$PATH" PYTHONUNBUFFERED=1
WORKDIR /app
RUN useradd --create-home --uid 10001 app

FROM base AS api
COPY pyproject.toml uv.lock README.md ./
RUN uv sync --locked --no-default-groups --no-install-project
COPY alembic.ini ./
COPY alembic ./alembic
COPY src ./src
RUN uv sync --locked --no-default-groups
USER app
EXPOSE 8000
CMD ["uvicorn", "api.main:app", "--host", "0.0.0.0", "--port", "8000"]

FROM base AS coletor
ENV PLAYWRIGHT_BROWSERS_PATH=/ms-playwright
COPY pyproject.toml uv.lock README.md ./
RUN apt-get update && apt-get install -y --no-install-recommends libatomic1 \
    && uv sync --locked --no-dev --no-install-project \
    && playwright install --with-deps chromium \
    && rm -rf /var/lib/apt/lists/*
COPY alembic.ini ./
COPY alembic ./alembic
COPY src ./src
RUN uv sync --locked --no-dev
USER app
ENTRYPOINT ["coletor"]
CMD ["--fonte", "livros", "--limite-paginas", "3"]
