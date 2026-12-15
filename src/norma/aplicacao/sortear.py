"""Draws the week's sample, and commits to the seed before seeing what it picks.

The seed is drawn at random and only its hash is written before the shuffle runs.
The seed itself is revealed afterwards. The draw stays fully reproducible, and
nobody — including whoever runs it — can know in advance which documents will be
audited. Without that order, "the sample was random" is a claim; with it, it is
evidence anyone can re-check.
"""

import hashlib
import json
import secrets
from dataclasses import asdict
from datetime import UTC, datetime

from sqlalchemy import select

from norma.adaptadores import db, documentos, tabelas
from norma.aplicacao.planejar import planejar
from norma.dominio import estatistica
from norma.dominio.configuracao_auditoria import ConfiguracaoAuditoria
from norma.dominio.erros import EntradaInvalida, NaoEncontrado
from norma.dominio.pessoas import responsavel_por
from norma.dominio.plano import LoteSorteado


def sortear_lote(
    semana: int, config: ConfiguracaoAuditoria, semente: int | None = None
) -> LoteSorteado:
    """Draw the weekly sample and record it, seed hash first.

    Args:
        semana: The week to draw.
        config: The policy in force, frozen into the lot so the week keeps meaning
            what it meant when it was drawn.
        semente: Fixed seed, for a reproducible demonstration. Drawn at random
            when omitted.

    Returns:
        The lot receipt, with the committed hash and the revealed seed.

    Raises:
        EntradaInvalida: If the week has no auditable documents or was already drawn.
    """
    if _ja_sorteada(semana):
        raise EntradaInvalida(f"a semana {semana} ja foi sorteada")

    populacao = documentos.populacao_por_tipo(semana, config.elegibilidade)
    no_braco = documentos.populacao_do_braco(semana, config.amostra.braco_do_piso)
    plano = planejar(semana, populacao, config, populacao_do_braco_com_piso=no_braco)

    semente_real = semente if semente is not None else secrets.randbelow(2**31)
    hash_semente = hashlib.sha256(str(semente_real).encode()).hexdigest()
    agora = datetime.now(UTC)

    with db.sessao() as s:
        lote = tabelas.Lote(
            semana=semana,
            gerado_em=agora,
            hash_semente=hash_semente,
            semente=None,
            config=json.dumps(asdict(config)),
        )
        s.add(lote)
        s.flush()
        lote_id = lote.id

        ordem = 0
        for linha in plano.linhas:
            do_estrato = documentos.documentos_do_estrato(semana, linha.tipo, config.elegibilidade)
            ordem_do_estrato = estatistica.ordem_sorteada(
                len(do_estrato), semente_real, linha.tipo
            )[: linha.n_amostra]
            sorteados = [do_estrato[i] for i in ordem_do_estrato]

            for documento_id, braco in sorteados:
                s.add(
                    tabelas.Amostra(
                        lote_id=lote_id,
                        documento_id=documento_id,
                        semana=semana,
                        tipo=linha.tipo,
                        braco=braco,
                        peso=linha.peso,
                        fpc=linha.fpc,
                        n_populacao_estrato=linha.n_populacao,
                        n_amostra_estrato=linha.n_amostra,
                        ordem=ordem,
                        fase="principal",
                        responsavel=responsavel_por(ordem),
                    )
                )
                ordem += 1

        # A semente so e revelada depois que o sorteio ja esta gravado.
        lote.semente = semente_real

    return LoteSorteado(
        semana=semana,
        lote_id=lote_id,
        hash_semente=hash_semente,
        semente=semente_real,
        n_amostra=plano.n_amostra,
        gerado_em=agora.isoformat(timespec="seconds"),
    )


def _ja_sorteada(semana: int) -> bool:
    """Report whether this week already has a lot."""
    with db.sessao() as s:
        return (
            s.execute(select(tabelas.Lote.id).where(tabelas.Lote.semana == semana)).first()
            is not None
        )


def apagar_lote(semana: int) -> int:
    """Erase a week's lot, its sample and every review written against it.

    This exists for rehearsal, not for operation. Redrawing a week throws away the
    commitment the first draw made: the seed hash was published before anyone knew
    what it would pick, and that order is the whole evidence that the sample was not
    chosen to flatter the result. A week drawn twice can no longer prove it.

    So the caller is expected to be a demonstration control, never the normal flow,
    and the count comes back so the screen can say what it destroyed.

    Args:
        semana: The week to erase.

    Returns:
        How many reviews were thrown away with the lot.

    Raises:
        NaoEncontrado: If the week has no lot to erase.
    """
    with db.sessao() as s:
        lote = s.execute(
            select(tabelas.Lote).where(tabelas.Lote.semana == semana)
        ).scalar_one_or_none()
        if lote is None:
            raise NaoEncontrado(f"A semana {semana} nao tem sorteio para refazer.")

        amostras = list(
            s.execute(
                select(tabelas.Amostra.id).where(tabelas.Amostra.lote_id == lote.id)
            ).scalars()
        )
        apagadas = 0
        if amostras:
            apagadas = (
                s.query(tabelas.Revisao).filter(tabelas.Revisao.amostra_id.in_(amostras)).delete(
                    synchronize_session=False
                )
                or 0
            )
            s.query(tabelas.Amostra).filter(tabelas.Amostra.lote_id == lote.id).delete(
                synchronize_session=False
            )
        s.delete(lote)
        return apagadas
