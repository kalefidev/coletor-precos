from datetime import datetime
from decimal import Decimal

from sqlalchemy import ARRAY, DateTime, ForeignKey, Numeric, String, Text, UniqueConstraint, func
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship


class Base(DeclarativeBase):
    pass


class Fonte(Base):
    __tablename__ = "fontes"

    id: Mapped[int] = mapped_column(primary_key=True)
    nome: Mapped[str] = mapped_column(String(100), unique=True)
    url_base: Mapped[str] = mapped_column(String(300))


class Autor(Base):
    __tablename__ = "autores"

    id: Mapped[int] = mapped_column(primary_key=True)
    nome: Mapped[str] = mapped_column(String(200), unique=True)


class Citacao(Base):
    __tablename__ = "citacoes"
    __table_args__ = (UniqueConstraint("texto", "autor_id"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    fonte_id: Mapped[int] = mapped_column(ForeignKey("fontes.id"))
    autor_id: Mapped[int] = mapped_column(ForeignKey("autores.id"))
    texto: Mapped[str] = mapped_column(Text)
    tags: Mapped[list[str]] = mapped_column(ARRAY(String(100)), default=list)

    autor: Mapped[Autor] = relationship()


class HistoricoPreco(Base):
    __tablename__ = "historico_preco"

    id: Mapped[int] = mapped_column(primary_key=True)
    livro_id: Mapped[int] = mapped_column(ForeignKey("livros.id", ondelete="CASCADE"), index=True)
    preco: Mapped[Decimal] = mapped_column(Numeric(10, 2))
    coletado_em: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )


class Livro(Base):
    __tablename__ = "livros"

    id: Mapped[int] = mapped_column(primary_key=True)
    fonte_id: Mapped[int] = mapped_column(ForeignKey("fontes.id"))
    titulo: Mapped[str] = mapped_column(String(500))
    url: Mapped[str] = mapped_column(String(500), unique=True)
    categoria: Mapped[str] = mapped_column(String(100), index=True)
    avaliacao: Mapped[int]
    disponivel: Mapped[bool]
    preco_atual: Mapped[Decimal] = mapped_column(Numeric(10, 2))
    atualizado_em: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )

    fonte: Mapped[Fonte] = relationship()
    historico: Mapped[list[HistoricoPreco]] = relationship(
        order_by=HistoricoPreco.coletado_em, cascade="all, delete-orphan"
    )


class Coleta(Base):
    __tablename__ = "coletas"

    id: Mapped[int] = mapped_column(primary_key=True)
    fonte_id: Mapped[int] = mapped_column(ForeignKey("fontes.id"))
    inicio: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    fim: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    status: Mapped[str] = mapped_column(String(20), default="rodando")
    novos: Mapped[int] = mapped_column(default=0)
    atualizados: Mapped[int] = mapped_column(default=0)
    precos_alterados: Mapped[int] = mapped_column(default=0)
    erros: Mapped[int] = mapped_column(default=0)
