"""Reads the AI's database and freezes a week inside Dona Norma's.

This is the main door of the product. The audited AI already writes what it decides;
Dona Norma reads that and keeps a copy. `POST /predicoes` stays as a second door for
an AI whose database is not reachable, but nothing here depends on it.

Why a frozen copy instead of querying the source live: the weekly draw commits to a
seed by publishing its hash over *that* population. If the source changes afterwards,
the draw stops being reproducible and the audit becomes an opinion. The mirror is what
lets the evidence survive six months.

The mirror keeps the grain the AI wrote in — one row per decision — so a resent
document keeps its history. Choosing which decision counts is a separate, named step
that happens later, in `int_decisao_vigente`.
"""

import hashlib
import sqlite3
from dataclasses import dataclass
from datetime import UTC, datetime

from sqlalchemy import text

from norma.adaptadores import db
from norma.dominio.erros import EntradaInvalida

ESQUEMA_ORIGEM = """
CREATE TABLE IF NOT EXISTS origem_decisao (
    documento_id   TEXT    NOT NULL,
    ciclo          INTEGER NOT NULL,
    semana         INTEGER NOT NULL,
    versao_leitor  TEXT    NOT NULL,
    versao_motor   TEXT    NOT NULL,
    tipo_previsto  TEXT    NOT NULL,
    confianca      REAL    NOT NULL,
    veredito       TEXT    NOT NULL,
    limiar_vigente TEXT    NOT NULL,
    orientacao     TEXT,
    analisado_em   TEXT    NOT NULL,
    decidido_em    TEXT    NOT NULL,
    ingerido_em    TEXT    NOT NULL,
    ingestao_id    INTEGER NOT NULL,
    hash_linha     TEXT    NOT NULL,
    PRIMARY KEY (documento_id, ciclo)
);

CREATE TABLE IF NOT EXISTS ingestao (
    id           INTEGER PRIMARY KEY,
    semana       INTEGER NOT NULL,
    origem       TEXT    NOT NULL,
    ingerido_em  TEXT    NOT NULL,
    n_linhas     INTEGER NOT NULL,
    hash_lote    TEXT    NOT NULL
);

CREATE INDEX IF NOT EXISTS ix_origem_semana ON origem_decisao(semana);
"""

CONSULTA = """
SELECT a.documento_id, a.ciclo, a.semana, a.versao_leitor, d.versao_motor,
       a.tipo_previsto, a.confianca, d.veredito, d.limiar_vigente, d.orientacao,
       a.analisado_em, d.decidido_em
  FROM analise a
  JOIN decisao d ON d.analise_id = a.id
 WHERE a.semana = ?
 ORDER BY a.documento_id, a.ciclo
"""

CAMPOS = (
    "documento_id, ciclo, semana, versao_leitor, versao_motor, tipo_previsto, "
    "confianca, veredito, limiar_vigente, orientacao, analisado_em, decidido_em, "
    "ingerido_em, ingestao_id, hash_linha"
)


@dataclass(frozen=True, slots=True)
class ResumoDoEspelho:
    """What one ingestion run froze."""

    semana: int
    n_linhas: int
    hash_lote: str
    ingerido_em: str


def _hash_linha(linha: tuple[object, ...]) -> str:
    """Fingerprint one source row, so a later change is detectable."""
    cru = "\x1f".join("" if v is None else str(v) for v in linha)
    return hashlib.sha256(cru.encode()).hexdigest()


def ingerir_semana(semana: int, origem: str) -> ResumoDoEspelho:
    """Copy one week from the AI's database inta Dona Norma's, and freeze it.

    Args:
        semana: The week to pull.
        origem: Path to the AI's SQLite database.

    Returns:
        How many rows were frozen and the fingerprint of the batch.

    Raises:
        EntradaInvalida: If the week has no rows in the source.
    """
    with sqlite3.connect(f"file:{origem}?mode=ro", uri=True) as fonte:
        linhas = fonte.execute(CONSULTA, (semana,)).fetchall()

    if not linhas:
        raise EntradaInvalida(f"a semana {semana} nao existe no banco da IA ({origem})")

    agora = datetime.now(UTC).isoformat(timespec="seconds")
    hashes = [_hash_linha(linha) for linha in linhas]
    hash_lote = hashlib.sha256("".join(hashes).encode()).hexdigest()

    with db.sessao() as s:
        for comando in ESQUEMA_ORIGEM.strip().split(";"):
            if comando.strip():
                s.execute(text(comando))

        ingestao_id = s.execute(
            text(
                "INSERT INTO ingestao (semana, origem, ingerido_em, n_linhas, hash_lote) "
                "VALUES (:semana, :origem, :em, :n, :hash) RETURNING id"
            ),
            {"semana": semana, "origem": origem, "em": agora, "n": len(linhas), "hash": hash_lote},
        ).scalar_one()

        marcadores = ",".join([f":c{i}" for i in range(15)])
        for linha, hash_linha in zip(linhas, hashes, strict=True):
            valores = dict(enumerate((*linha, agora, ingestao_id, hash_linha)))
            s.execute(
                text(f"INSERT OR REPLACE INTO origem_decisao ({CAMPOS}) VALUES ({marcadores})"),
                {f"c{i}": v for i, v in valores.items()},
            )

    return ResumoDoEspelho(
        semana=semana, n_linhas=len(linhas), hash_lote=hash_lote, ingerido_em=agora
    )
