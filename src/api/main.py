from collections.abc import Awaitable, Callable, Mapping
from pathlib import Path

from fastapi import FastAPI, Request, Response
from fastapi.encoders import jsonable_encoder
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from starlette.exceptions import HTTPException

from api.esquemas import Erro
from api.rotas import citacoes, coletas, livros, precos, saude
from api.seguranca import ip_do_cliente, limite

app = FastAPI(
    title="Coletor de preços",
    description="API de demonstração: catálogo de livros com histórico de preço e citações, "
    "coletados de sites públicos feitos para treino de coleta.",
    version="0.2.0",
    responses={422: {"model": Erro}, 429: {"model": Erro}},
)
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["GET"])


def erro(
    status: int, mensagem: str, detalhes: object = None, headers: Mapping[str, str] | None = None
) -> JSONResponse:
    corpo = Erro(status=status, erro=mensagem, detalhes=jsonable_encoder(detalhes))
    return JSONResponse(corpo.model_dump(), status_code=status, headers=headers)


@app.exception_handler(HTTPException)
async def http_erro(_: Request, exc: HTTPException) -> JSONResponse:
    return erro(exc.status_code, str(exc.detail), headers=exc.headers)


@app.exception_handler(RequestValidationError)
async def validacao_erro(_: Request, exc: RequestValidationError) -> JSONResponse:
    return erro(422, "Parâmetros inválidos", exc.errors())


@app.middleware("http")
async def limitar_taxa(
    request: Request, call_next: Callable[[Request], Awaitable[Response]]
) -> Response:
    if not limite.permitir(ip_do_cliente(request)):
        return erro(
            429, "Limite de requisições excedido; tente em 1 minuto", headers={"Retry-After": "60"}
        )
    return await call_next(request)


for modulo in (saude, livros, precos, citacoes, coletas):
    app.include_router(modulo.router)
app.mount("/painel", StaticFiles(directory=Path(__file__).parent / "painel", html=True), "painel")


@app.get("/", include_in_schema=False)
def inicio() -> RedirectResponse:
    return RedirectResponse("/painel/")
