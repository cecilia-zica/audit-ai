"""The ORM tables Dona Norma writes: the week's lot, its sample, the reviews, the policy.

Only this module knows a column name. The marts dbt builds are read through
`adaptadores.documentos`, and the frozen mirror of the AI's database is written by
`adaptadores.espelho`; neither one maps to a class here.

Portable column types only, so moving from SQLite to Postgres is a change of URL,
not a change of code.
"""

from datetime import datetime

from sqlalchemy import (
    DateTime,
    Float,
    ForeignKey,
    Integer,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class Base(DeclarativeBase):
    """Declarative base for every table."""


class Predicao(Base):
    """One decision the audited AI made about one document, as it arrived."""

    __tablename__ = "predicao"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    doc_id: Mapped[str] = mapped_column(String(64), index=True)
    semana: Mapped[int] = mapped_column(Integer, index=True)
    link: Mapped[str] = mapped_column(String(512))
    versao_leitor: Mapped[str] = mapped_column(String(64))
    versao_motor: Mapped[str] = mapped_column(String(64))
    previsto_em: Mapped[datetime] = mapped_column(DateTime)
    tipo_saida: Mapped[str] = mapped_column(String(16))
    saida: Mapped[str] = mapped_column(String(64), index=True)
    decisao: Mapped[str] = mapped_column(String(32), index=True)
    confianca: Mapped[float] = mapped_column(Float)
    previsao_sombra: Mapped[str] = mapped_column(String(64))
    limiar_vigente: Mapped[str] = mapped_column(String(128))

    __table_args__ = (UniqueConstraint("doc_id", "semana", name="uq_predicao_doc_semana"),)


class Lote(Base):
    """The photograph of one weekly draw."""

    __tablename__ = "lote"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    semana: Mapped[int] = mapped_column(Integer, unique=True, index=True)
    gerado_em: Mapped[datetime] = mapped_column(DateTime)
    hash_semente: Mapped[str] = mapped_column(String(64))
    semente: Mapped[int | None] = mapped_column(Integer, nullable=True)
    config: Mapped[str] = mapped_column(Text)


class Amostra(Base):
    """One sampled document: which stratum it came from and how much it weighs."""

    __tablename__ = "amostra"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    lote_id: Mapped[int] = mapped_column(ForeignKey("lote.id"), index=True)
    # Aponta para o documento, nao para a predicao: o grao da auditoria e o documento
    # na sua decisao vigente, e a populacao vem do espelho congelado da ingestao.
    documento_id: Mapped[str] = mapped_column(String(64), index=True)
    semana: Mapped[int] = mapped_column(Integer, index=True)
    tipo: Mapped[str] = mapped_column(String(64), index=True)
    braco: Mapped[str] = mapped_column(String(32), index=True)
    peso: Mapped[float] = mapped_column(Float)
    fpc: Mapped[float] = mapped_column(Float)
    n_populacao_estrato: Mapped[int] = mapped_column(Integer)
    n_amostra_estrato: Mapped[int] = mapped_column(Integer)
    ordem: Mapped[int] = mapped_column(Integer)
    fase: Mapped[str] = mapped_column(String(16), default="principal")
    responsavel: Mapped[str] = mapped_column(String(64), index=True, default="")


class Revisao(Base):
    """The analyst's blind answer. The AI is revealed only after it is written."""

    __tablename__ = "revisao"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    amostra_id: Mapped[int] = mapped_column(ForeignKey("amostra.id"), index=True)
    resposta: Mapped[str] = mapped_column(String(64))
    origem: Mapped[str] = mapped_column(String(16))
    autor: Mapped[str] = mapped_column(String(64))
    revisado_em: Mapped[datetime] = mapped_column(DateTime)
    corrige_revisao_id: Mapped[int | None] = mapped_column(Integer, nullable=True)
    # O veredito do documento e outra pergunta da resposta de tipo: "que documento e
    # este" contra "este documento presta". A IA decide sobre a segunda.
    veredito: Mapped[str | None] = mapped_column(String(16), nullable=True)
    comentario: Mapped[str | None] = mapped_column(Text, nullable=True)


class CriterioRevisao(Base):
    """One checklist item answered inside a review.

    One row per criterion per review, which is the grain the team's spreadsheet
    already uses: a tab per type, a column per criterion, Ok or Não Ok in the cell.
    """

    __tablename__ = "criterio_revisao"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    revisao_id: Mapped[int] = mapped_column(ForeignKey("revisao.id"), index=True)
    criterio: Mapped[str] = mapped_column(String(120), index=True)
    veredito: Mapped[str] = mapped_column(String(16))


class Configuracao(Base):
    """The audit policy, stored as one versioned row per save.

    Saving appends instead of updating: a week's numbers depend on the policy in
    force when it was drawn, so the old rows have to stay readable.
    """

    __tablename__ = "configuracao"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    conteudo: Mapped[str] = mapped_column(Text)
    ator: Mapped[str] = mapped_column(String(64))
    salva_em: Mapped[datetime] = mapped_column(DateTime)
