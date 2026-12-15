"""Reads the auditable documents of a week from the marts dbt builds.

The use cases ask questions here instead of writing SQL of their own, so the
transformation layer stays the single place that knows how a document becomes a
row of the auditable population, and no SQL is written above this layer.
"""

from collections.abc import Mapping

from sqlalchemy import select, text

from norma.adaptadores import db, tabelas
from norma.dominio.configuracao_auditoria import Elegibilidade
from norma.dominio.contrato import Braco


def populacao_por_tipo(semana: int, elegibilidade: Elegibilidade) -> dict[str, int]:
    """Return how many auditable documents each predicted type has this week.

    The eligibility filter runs here, before any sample size is computed. It is
    what lets a small percentage be enough: the documents that cannot change a
    decision never enter the denominator.
    """
    marcadores = ",".join(f":b{i}" for i in range(len(elegibilidade.bracos)))
    with db.sessao() as s:
        linhas = s.execute(
            text(
                f"SELECT tipo, count(*) AS n FROM fct_documento_semana "
                f"WHERE semana = :semana AND braco IN ({marcadores}) "
                f"GROUP BY tipo ORDER BY tipo"
            ),
            {"semana": semana, **{f"b{i}": b for i, b in enumerate(elegibilidade.bracos)}},
        ).all()
    return {tipo: n for tipo, n in linhas}


def populacao_do_braco(semana: int, braco: Braco) -> int:
    """Return how many auditable documents sit in one arm this week."""
    with db.sessao() as s:
        return (
            s.execute(
                text(
                    "SELECT count(*) FROM fct_documento_semana "
                    "WHERE semana = :semana AND braco = :braco"
                ),
                {"semana": semana, "braco": braco},
            ).scalar_one()
            or 0
        )


def documentos_do_estrato(
    semana: int, tipo: str, elegibilidade: Elegibilidade
) -> list[tuple[str, Braco]]:
    """Return the auditable documents of one type, in a stable order.

    The order is by document id so that the same seed always produces the same
    draw: a shuffle is only reproducible if what it shuffles starts the same way.
    """
    marcadores = ",".join(f":b{i}" for i in range(len(elegibilidade.bracos)))
    with db.sessao() as s:
        linhas = s.execute(
            text(
                f"SELECT documento_id, braco FROM fct_documento_semana "
                f"WHERE semana = :semana AND tipo = :tipo AND braco IN ({marcadores}) "
                f"ORDER BY documento_id"
            ),
            {
                "semana": semana,
                "tipo": tipo,
                **{f"b{i}": b for i, b in enumerate(elegibilidade.bracos)},
            },
        ).all()
    return [(doc, braco) for doc, braco in linhas]


def recebidos(semana: int) -> int:
    """Return every document of the week, before the eligibility filter."""
    with db.sessao() as s:
        return (
            s.execute(
                text("SELECT count(*) FROM fct_documento_semana WHERE semana = :semana"),
                {"semana": semana},
            ).scalar_one()
            or 0
        )


def semanas_ingeridas() -> list[int]:
    """Return every week present in the frozen mirror."""
    with db.sessao() as s:
        return [
            int(s)
            for (s,) in s.execute(
                text("SELECT DISTINCT semana FROM fct_documento_semana ORDER BY semana")
            ).all()
        ]


def previsao(documento_id: str, semana: int) -> Mapping[str, object] | None:
    """Return what the AI said about one document, for the reveal after a review."""
    with db.sessao() as s:
        linha = (
            s.execute(
                text(
                    "SELECT tipo, braco, confianca, versao_leitor, versao_motor "
                    "FROM fct_documento_semana WHERE documento_id = :doc AND semana = :semana"
                ),
                {"doc": documento_id, "semana": semana},
            )
            .mappings()
            .first()
        )
    return dict(linha) if linha else None


UNIDADES_AMOSTRADAS = """
SELECT a.tipo, a.braco, a.peso, a.fpc, a.n_populacao_estrato, a.n_amostra_estrato,
       r.resposta, f.tipo AS previsto, f.limiar_vigente
  FROM amostra a
  JOIN fct_documento_semana f
    ON f.documento_id = a.documento_id AND f.semana = a.semana
  LEFT JOIN revisao r ON r.amostra_id = a.id
 WHERE a.semana = :semana
"""


def unidades_amostradas(semana: int) -> list[dict[str, object]]:
    """Return every sampled document of the week with its review, when it exists.

    The join is a left one on purpose: a document still waiting for a reviewer has
    to show up in the count of what was drawn, and be left out of the rate.
    """
    with db.sessao() as s:
        linhas = s.execute(text(UNIDADES_AMOSTRADAS), {"semana": semana}).mappings().all()
    return [dict(linha) for linha in linhas]


def populacao_dos_estratos(semana: int) -> list[int]:
    """Return the population size of each stratum the week's draw recorded.

    One row per stratum, which is why the distinct is on the stratum and not on the
    size: two strata that happen to hold the same number of documents are still two
    strata, and collapsing them would shrink the auditable population the panel
    divides by.
    """
    with db.sessao() as s:
        linhas = s.execute(
            select(tabelas.Amostra.tipo, tabelas.Amostra.n_populacao_estrato)
            .where(tabelas.Amostra.semana == semana)
            .distinct()
        ).all()
    return [tamanho for _, tamanho in linhas]


def semanas_com_estratos() -> list[tuple[int, str, str, int]]:
    """Return every week in the mirror, broken down by predicted type and arm."""
    with db.sessao() as s:
        linhas = s.execute(
            text(
                "SELECT semana, tipo, braco, count(*) AS n FROM fct_documento_semana "
                "GROUP BY semana, tipo, braco ORDER BY semana, tipo, braco"
            )
        ).all()
    return [(int(sem), str(tipo), str(braco), int(n)) for sem, tipo, braco, n in linhas]


def datas_das_semanas() -> dict[int, tuple[str, str]]:
    """Return the first and last day each ingested week actually covers.

    Derived from the documents themselves rather than from the ISO calendar: the
    panel would otherwise have to assume a year nowhere in the data, and a date
    range that disagrees with the documents it labels is worse than no date.
    """
    with db.sessao() as s:
        linhas = s.execute(
            text(
                "SELECT semana, min(date(analisado_em)), max(date(analisado_em)) "
                "FROM fct_documento_semana GROUP BY semana ORDER BY semana"
            )
        ).all()
    return {int(sem): (str(ini), str(fim)) for sem, ini, fim in linhas}
