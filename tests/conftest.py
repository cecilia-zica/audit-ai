"""Point every test at a throwaway database before the adapter is imported.

`adaptadores.db` builds its engine at import time from DATABASE_URL, so this has to
happen in conftest, which pytest loads first. Without it the suite would write into
the demo database.

The fixtures below build the one mart the application reads. Creating the table here
instead of running dbt keeps the suite fast and makes the contract between the two
layers explicit: this is the shape the application expects, and if the
transformation stops producing it, these tests say so.
"""

import os
import tempfile
from pathlib import Path

_TEMP = Path(tempfile.mkdtemp(prefix="norma-teste-")) / "teste.db"
os.environ["DATABASE_URL"] = f"sqlite:///{_TEMP}"

from collections.abc import Callable, Iterable, Mapping  # noqa: E402
from datetime import UTC, datetime  # noqa: E402

import pytest  # noqa: E402
from sqlalchemy import text  # noqa: E402

MART = """
CREATE TABLE IF NOT EXISTS fct_documento_semana (
    documento_id TEXT, semana INTEGER, ciclo INTEGER, tipo TEXT, braco TEXT,
    confianca REAL, versao_leitor TEXT, versao_motor TEXT, limiar_vigente TEXT,
    orientacao TEXT, analisado_em TEXT, decidido_em TEXT, ingestao_id INTEGER
)
"""

# Ordem importa: a filha sai antes da mae, senao a limpeza esbarra na chave.
TABELAS_DA_NORMA = ("criterio_revisao", "revisao", "amostra", "lote", "configuracao", "predicao")

LIMIAR = "aceite>=0.90;recusa<0.60"


@pytest.fixture
def banco() -> None:
    """Give the test an empty schema, with the mart the use cases read."""
    from norma.adaptadores import db

    db.criar_esquema()
    with db.sessao() as s:
        s.execute(text(MART))
        s.execute(text("DELETE FROM fct_documento_semana"))
        for tabela in TABELAS_DA_NORMA:
            s.execute(text(f"DELETE FROM {tabela}"))


@pytest.fixture
def mart(banco: None) -> Callable[..., None]:
    """Return a function that writes documents into the week's mart.

    Each document is a ``(documento_id, tipo, braco)`` triple, which is everything
    the sampling and the metrics read out of the mart.
    """
    from norma.adaptadores import db

    def gravar(documentos: Iterable[tuple[str, str, str]], semana: int = 49) -> None:
        with db.sessao() as s:
            for documento_id, tipo, braco in documentos:
                s.execute(
                    text(
                        "INSERT INTO fct_documento_semana VALUES "
                        "(:doc, :semana, 1, :tipo, :braco, :conf, 'dit-base-rvlcdip', "
                        "'confianca-v1', :limiar, NULL, "
                        "'2026-11-30T10:00:00', '2026-11-30T10:00:01', 1)"
                    ),
                    {
                        "doc": documento_id,
                        "semana": semana,
                        "tipo": tipo,
                        "braco": braco,
                        "conf": 0.95 if braco == "aceito_auto" else 0.40,
                        "limiar": LIMIAR,
                    },
                )

    return gravar


@pytest.fixture
def amostrar() -> Callable[..., None]:
    """Return a function that records a sample and its reviews directly.

    Some statistical situations — a stratum with a single reviewed unit, a censused
    stratum next to a sparse one — are reached by choosing the design numbers rather
    than by waiting for a draw to land on them. This writes those rows itself so the
    test says, in one place, exactly which design it is measuring.
    """
    from norma.adaptadores import db, tabelas

    def gravar(
        unidades: Iterable[Mapping[str, object]],
        semana: int = 49,
        lote_id: int = 1,
    ) -> None:
        with db.sessao() as s:
            if s.get(tabelas.Lote, lote_id) is None:
                s.add(
                    tabelas.Lote(
                        id=lote_id,
                        semana=semana,
                        gerado_em=datetime.now(UTC),
                        hash_semente="0" * 64,
                        semente=1,
                        config="{}",
                    )
                )
                s.flush()

            for ordem, unidade in enumerate(unidades):
                amostra = tabelas.Amostra(
                    lote_id=lote_id,
                    documento_id=str(unidade["documento_id"]),
                    semana=semana,
                    tipo=str(unidade["tipo"]),
                    braco=str(unidade["braco"]),
                    peso=float(unidade["peso"]),  # type: ignore[arg-type]
                    fpc=float(unidade["fpc"]),  # type: ignore[arg-type]
                    n_populacao_estrato=int(unidade["n_populacao"]),  # type: ignore[call-overload]
                    n_amostra_estrato=int(unidade["n_amostra"]),  # type: ignore[call-overload]
                    ordem=ordem,
                    fase="principal",
                    responsavel=str(unidade.get("responsavel", "ezequiel")),
                )
                s.add(amostra)
                s.flush()

                resposta = unidade.get("resposta")
                if resposta:
                    s.add(
                        tabelas.Revisao(
                            amostra_id=amostra.id,
                            resposta=str(resposta),
                            origem="cega",
                            autor="ezequiel",
                            revisado_em=datetime.now(UTC),
                        )
                    )

    return gravar
