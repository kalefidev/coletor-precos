# coletor-precos

Projeto de demonstração: pipeline que coleta todo dia o catálogo de dois sites públicos feitos para treino de coleta, guarda o histórico de preço em PostgreSQL e publica os dados numa API FastAPI com um painel de gráficos.

- Painel: https://coletor-precos.vercel.app/painel/
- API (OpenAPI): https://coletor-precos.vercel.app/docs

![Painel com totais, última coleta, histórico de preço de um livro e variações](docs/painel.png)

## Problema

Acompanhar preço em site de terceiros pede uma coleta diária que não duplique registros, não perca o histórico e não sobrecarregue o site. E o dado só serve se der para consultar: filtrar, paginar e ver o que subiu ou caiu num período.

## Solução

- **Coleta** com Playwright (Chromium headless) em [books.toscrape.com](https://books.toscrape.com) (1000 livros em 50 páginas) e [quotes.toscrape.com](https://quotes.toscrape.com) (100 citações), sites feitos para treino de coleta.
- **Pipeline**: parse do HTML → validação com Pydantic → upsert pela URL canônica → nova linha em `historico_preco` só quando o preço muda → uma linha em `coletas` com os contadores da execução.
- **Agendamento** diário no GitHub Actions gravando no PostgreSQL do Neon; linha de cron documentada para rodar no Ubuntu.
- **API pública** na Vercel: livros com filtros, ordenação e paginação, histórico de um livro, maiores altas e quedas no período, citações por autor ou tag e status das coletas. O **painel** é HTML + Chart.js servido pela própria API, sem build de front.

## Arquitetura

```mermaid
flowchart LR
    subgraph fontes["Sites de treino"]
        L[("books.toscrape.com")]
        Q[("quotes.toscrape.com")]
    end
    subgraph coleta["Coleta: GitHub Actions diário ou cron no Ubuntu"]
        N["Playwright<br/>Chromium headless"] --> P["parse<br/>selectolax"]
        P --> V["validação<br/>Pydantic"]
        V --> U["upsert pela URL<br/>histórico só na mudança"]
    end
    L --> N
    Q --> N
    U --> DB[("PostgreSQL<br/>Neon")]
    DB --> API["API FastAPI<br/>Vercel"]
    API --> PN["/painel<br/>HTML + Chart.js"]
    API --> C["clientes HTTP"]
```

Tabelas (SQLAlchemy 2 + Alembic): `fontes`, `livros`, `historico_preco`, `autores`, `citacoes` e `coletas`.

## Decisões e trade-offs

- **Playwright, e não só HTTP + parser.** Os dois sites são HTML estático e um cliente HTTP bastaria. Usei Playwright porque é o que funciona em sites que montam a página com JavaScript, e isolei o custo: o navegador só existe na coleta (grupo `coleta` do uv, imagem Docker `coletor`, job do Actions). A API não depende dele. Imagens, fontes, mídia e CSS são bloqueados para cada página carregar só o HTML.
- **Coleta educada.** User-Agent identificando o projeto, `robots.txt` respeitado, uma página por vez com pausa (`PAUSA_SEGUNDOS`, padrão 1 s) e até 3 tentativas com espera crescente. Por isso a coleta completa de livros leva cerca de 20 minutos.
- **Idempotência.** A chave natural do livro é a URL canônica: a coleta faz upsert e rodar duas vezes seguidas não cria nada (`novos=0`, `atualizados=0`).
- **Histórico só na mudança.** `historico_preco` ganha linha apenas quando o preço difere do atual. Com 1000 livros e coleta diária, gravar tudo daria 365 mil linhas por ano de preços repetidos. A variação no período compara o preço atual com o preço vigente no início do período (ou com o primeiro preço, para livros que surgiram dentro dele).
- **Preço em `Numeric(10,2)`.** `Decimal` de ponta a ponta, nunca `float`; a API devolve o preço como string.
- **Item ruim não derruba a coleta.** Cada item é gravado num savepoint; se falhar, é descartado e contado em `erros`.
- **SQLAlchemy síncrono na API.** As consultas são curtas e síncronas simplificam os testes de integração (cada teste roda numa transação revertida). Só o navegador é assíncrono.
- **Disparo de coleta pela API.** `POST /coletas` exige `X-API-Key` e responde 503 quando `API_KEY` não está configurada. Na Vercel ela fica desligada: a função não tem navegador e tem limite de tempo. A coleta de produção roda no GitHub Actions.
- **Rate limit simples.** Janela fixa de 1 minuto por IP, em memória (`LIMITE_POR_MINUTO`, padrão 60). Na Vercel cada instância conta separado; um limite global pediria um armazenamento compartilhado.
- **Duas imagens Docker.** `api`: Python slim, sem navegador, usuário não-root. `coletor`: com Chromium e as libs do sistema. O CI constrói as duas.
- **URL do Neon.** O Neon entrega `postgresql://`; a configuração troca o esquema para `postgresql+psycopg://` (psycopg 3), então a mesma URL serve na Vercel e no Actions.

## Rodar localmente (Ubuntu)

```bash
cp .env.example .env
docker compose up -d postgres   # ou um PostgreSQL local com os bancos coletor e coletor_teste
uv sync
uv run alembic upgrade head
uv run uvicorn api.main:app --app-dir src --reload   # painel em http://localhost:8000/painel/
```

Com Docker para tudo: `docker compose up -d --build` sobe PostgreSQL e API (migrations na subida) e `docker compose run --rm coletor --fonte livros --limite-paginas 3` roda uma coleta.

## Coleta

```bash
uv run playwright install --with-deps chromium   # uma vez (navegador e libs do sistema)
uv run coletor --fonte livros --limite-paginas 3
uv run coletor --fonte citacoes
```

## Agendamento

- **GitHub Actions** (`.github/workflows/coleta.yml`): todo dia às 06:00 de Brasília e sob demanda em Actions → Coleta → Run workflow (com limite de páginas). Aplica as migrations e grava no banco do secret `DATABASE_URL`; sem o secret, o job avisa e pula a coleta. A primeira coleta de produção gravou 1000 livros e 100 citações.
- **Cron no Ubuntu**: `crontab -e` e acrescente a linha abaixo (log em `~/coletor.log`). No WSL, o cron só roda enquanto a distro estiver ligada.

```cron
0 6 * * * cd "$HOME/projects/coletor-precos" && for f in livros citacoes; do "$HOME/.local/bin/uv" run coletor --fonte $f; done >> "$HOME/coletor.log" 2>&1
```

## Endpoints

Leitura pública, CORS liberado para `GET`. Erros sempre no formato `{"status", "erro", "detalhes"}`.

- `GET /saude`
- `GET /livros`: filtros `categoria`, `preco_min`, `preco_max`, `avaliacao_min`; `ordem` (`titulo`, `preco`, `avaliacao`, com `-` para decrescente); `pagina` e `por_pagina` (até 100)
- `GET /livros/{id}`: livro com histórico de preço
- `GET /precos/variacoes`: maiores altas e quedas; `dias` (1 a 365, padrão 30) e `limite` (até 50)
- `GET /citacoes`: filtros `autor` (parte do nome) e `tag`; paginação
- `GET /coletas`: últimas execuções com status e contadores
- `POST /coletas`: agenda uma coleta (`{"fonte": "livros", "limite_paginas": 3}`), com cabeçalho `X-API-Key`
- `GET /painel/`: painel; `GET /docs`: OpenAPI com exemplos

## Testes

```bash
uv run pytest -q          # 43 testes: parsers, pipeline, API e configuração
uv run pytest -m online   # 1 teste que acessa o site de verdade (sob demanda)
uv run ruff check . && uv run mypy src tests
```

- Parsers testados sobre HTML salvo em `tests/fixtures_html/`; o pipeline usa um navegador falso que serve esses arquivos, então a suíte não acessa a internet.
- Testes de integração da API contra PostgreSQL real, com transação revertida por teste.
- CI no GitHub Actions: Ruff, mypy strict e pytest com serviço PostgreSQL 17, mais o build das duas imagens Docker.

## O que eu faria a seguir

- Rate limit global com armazenamento compartilhado, no lugar do contador por instância.
- Alertas de queda de preço (webhook ou e-mail) a partir de `historico_preco`.
- Coleta incremental: visitar só as páginas de detalhe dos livros novos ou alterados.
- Métricas da coleta (duração por página, tentativas, falhas) no painel.
- Teste de ponta a ponta do painel com Playwright.
