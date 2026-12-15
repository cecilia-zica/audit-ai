"""Use cases. They orchestrate the domain and the database; they contain no formula."""

from collections.abc import Sequence
from typing import cast

from sqlalchemy import select

from norma.adaptadores import db, documentos, tabelas
from norma.adaptadores.contrato_entrada import ContratoPredicao
from norma.dominio.contrato import Braco, ResumoIngestao
from norma.dominio.erros import EntradaInvalida
from norma.dominio.plano import Estrato, Semana


def ingerir_predicoes(entradas: Sequence[ContratoPredicao]) -> ResumoIngestao:
    """Store the AI's predictions, ignoring the ones already received.

    Args:
        entradas: Predictions already validated against the input contract.

    Returns:
        How many predictions were stored and how many were repeats.
    """
    if not entradas:
        raise EntradaInvalida("nenhuma predicao enviada")

    gravadas = 0
    repetidas = 0
    with db.sessao() as s:
        existentes = {
            (doc, sem)
            for doc, sem in s.execute(
                select(tabelas.Predicao.doc_id, tabelas.Predicao.semana)
            ).all()
        }
        for e in entradas:
            if (e.doc_id, e.semana) in existentes:
                repetidas += 1
                continue
            s.add(
                tabelas.Predicao(
                    doc_id=e.doc_id,
                    semana=e.semana,
                    link=e.link,
                    versao_leitor=e.versao_leitor,
                    versao_motor=e.versao_motor,
                    previsto_em=e.previsto_em,
                    tipo_saida=e.tipo_saida,
                    saida=e.saida,
                    decisao=e.decisao,
                    confianca=e.confianca,
                    previsao_sombra=e.previsao_sombra,
                    limiar_vigente=e.limiar_vigente,
                )
            )
            existentes.add((e.doc_id, e.semana))
            gravadas += 1
    return ResumoIngestao(gravadas=gravadas, repetidas=repetidas)


def listar_semanas() -> list[Semana]:
    """Return every ingested week with its count per predicted type and arm.

    The weeks come from the marts, which is where a document lands however it
    arrived. Counting the `predicao` table instead would only ever see what came
    through `POST /predicoes`, and that door has been the secondary one since the
    AI started writing to its own database — the panel would offer no week at all.
    """
    por_semana: dict[int, list[Estrato]] = {}
    for semana, tipo, braco, n in documentos.semanas_com_estratos():
        por_semana.setdefault(semana, []).append(Estrato(tipo=tipo, braco=cast(Braco, braco), n=n))

    datas = documentos.datas_das_semanas()
    return [
        Semana(
            semana=semana,
            total=sum(e.n for e in estratos),
            estratos=sorted(estratos, key=lambda e: (e.tipo, e.braco)),
            inicio=datas.get(semana, ("", ""))[0],
            fim=datas.get(semana, ("", ""))[1],
        )
        for semana, estratos in sorted(por_semana.items())
    ]
