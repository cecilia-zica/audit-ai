"""The database handle: the engine, the session, and creating the schema.

Reads DATABASE_URL and nothing else, so moving from SQLite to Postgres is a change
of environment variable. The tables themselves live in `adaptadores.tabelas`; this
module knows how to reach the database, not what is in it.
"""

import os
from collections.abc import Iterator
from contextlib import contextmanager

from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker

from norma.adaptadores.tabelas import Base

URL = os.environ.get("DATABASE_URL", "sqlite:///demo.db")

_engine = create_engine(URL, future=True)
_Sessao = sessionmaker(bind=_engine, future=True, expire_on_commit=False)


def criar_esquema() -> None:
    """Create missing tables, and add columns that appeared since the last run.

    `create_all` only creates what does not exist; it never touches a table that
    is already there. On SQLite that silently leaves an old table missing a new
    column, and the failure only shows up at the first insert, far from the cause.

    Adding the missing columns here keeps a demo database usable across changes
    without a migration tool. It is deliberately one-way: it adds, never drops or
    retypes. Anything beyond that belongs to a real migration.
    """
    Base.metadata.create_all(_engine)

    with _engine.begin() as con:
        for tabela in Base.metadata.sorted_tables:
            existentes = {
                linha[1] for linha in con.exec_driver_sql(f"PRAGMA table_info({tabela.name})")
            }
            if not existentes:
                continue
            for coluna in tabela.columns:
                if coluna.name in existentes:
                    continue
                tipo = coluna.type.compile(_engine.dialect)
                valor = getattr(coluna.default, "arg", None)
                padrao = f" DEFAULT {valor!r}" if isinstance(valor, str | int | float) else ""
                con.exec_driver_sql(
                    f"ALTER TABLE {tabela.name} ADD COLUMN {coluna.name} {tipo}{padrao}"
                )


@contextmanager
def sessao() -> Iterator[Session]:
    """Yield a session and commit it, rolling back on failure."""
    s = _Sessao()
    try:
        yield s
        s.commit()
    except Exception:
        s.rollback()
        raise
    finally:
        s.close()
