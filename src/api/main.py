from fastapi import FastAPI

from api.rotas import livros, saude

app = FastAPI(
    title="Coletor de preços",
    description="API de demonstração: catálogo de livros com histórico de preço.",
    version="0.1.0",
)
app.include_router(saude.router)
app.include_router(livros.router)
