"""Where the audited AI writes what it decided.

This is the AI's own database, not Dona Norma's. In production it would be BigQuery
on GCP; here it is a separate SQLite file, which keeps the boundary visible: the
audit reads from it and never writes to it.

Two tables because there are two services with two owners and two version lines.
The reader (`analise`) is the probabilistic part — it looks at the page and says
what it sees. The engine (`decisao`) is ordinary versioned code that turns that
into a verdict. A drop in quality can start in either, so the audit has to know
which version of each produced every row.
"""

import os
import sqlite3
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path

CAMINHO = os.environ.get("IA_DB", "ia.db")

ESQUEMA = """
CREATE TABLE IF NOT EXISTS analise (
    id             INTEGER PRIMARY KEY,
    documento_id   TEXT    NOT NULL,
    ciclo          INTEGER NOT NULL,
    versao_leitor  TEXT    NOT NULL,
    analisado_em   TEXT    NOT NULL,
    tipo_previsto  TEXT    NOT NULL,
    confianca      REAL    NOT NULL,
    semana         INTEGER NOT NULL,
    UNIQUE (documento_id, ciclo)
);

CREATE TABLE IF NOT EXISTS decisao (
    id             INTEGER PRIMARY KEY,
    analise_id     INTEGER NOT NULL REFERENCES analise(id),
    versao_motor   TEXT    NOT NULL,
    veredito       TEXT    NOT NULL,
    limiar_vigente TEXT    NOT NULL,
    decidido_em    TEXT    NOT NULL,
    orientacao     TEXT,
    UNIQUE (analise_id)
);

CREATE INDEX IF NOT EXISTS ix_analise_semana ON analise(semana);
"""


@contextmanager
def conexao(caminho: str | None = None) -> Iterator[sqlite3.Connection]:
    """Open the AI's database, creating its schema on first use."""
    destino = Path(caminho or CAMINHO)
    destino.parent.mkdir(parents=True, exist_ok=True)
    con = sqlite3.connect(destino)
    try:
        con.executescript(ESQUEMA)
        yield con
        con.commit()
    except Exception:
        con.rollback()
        raise
    finally:
        con.close()


def gravar(linhas: list[dict], caminho: str | None = None) -> int:
    """Write analyses and decisions as the AI service would have written them.

    Args:
        linhas: One dict per decision, carrying the reader's fields and the
            engine's fields together, the way the sender already builds them.
        caminho: Override for the database path.

    Returns:
        How many decisions were written. Repeats are ignored, so running the
        loader twice is safe.
    """
    gravadas = 0
    with conexao(caminho) as con:
        for linha in linhas:
            cur = con.execute(
                "INSERT OR IGNORE INTO analise "
                "(documento_id, ciclo, versao_leitor, analisado_em, "
                " tipo_previsto, confianca, semana) VALUES (?,?,?,?,?,?,?)",
                (
                    linha["documento_id"],
                    linha["ciclo"],
                    linha["versao_leitor"],
                    linha["analisado_em"],
                    linha["tipo_previsto"],
                    linha["confianca"],
                    linha["semana"],
                ),
            )
            if not cur.rowcount:
                continue

            con.execute(
                "INSERT OR IGNORE INTO decisao "
                "(analise_id, versao_motor, veredito, limiar_vigente, "
                " decidido_em, orientacao) VALUES (?,?,?,?,?,?)",
                (
                    cur.lastrowid,
                    linha["versao_motor"],
                    linha["veredito"],
                    linha["limiar_vigente"],
                    linha["decidido_em"],
                    linha.get("orientacao"),
                ),
            )
            gravadas += 1
    return gravadas
