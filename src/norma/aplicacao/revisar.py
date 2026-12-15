"""The blind queue and what happens when an answer comes back.

The queue never carries what the AI said. `ItemDaFila` has no field for it, so the
guarantee is in the shape of the type rather than in remembering to filter — a
future change that tries to leak the prediction will not typecheck.

The prediction is read only after the review is written, and returned once, as the
reveal. Reading it earlier would make the review no longer blind, and the whole
measurement would be of a reviewer who had already seen the answer.
"""

from collections.abc import Mapping
from datetime import UTC, datetime

from sqlalchemy import case, func, select

from norma.adaptadores import db, documentos, tabelas
from norma.dominio import estatistica
from norma.dominio.contrato import TIPOS
from norma.dominio.criterios import criterios_de
from norma.dominio.erros import EntradaInvalida, ForaDoEscopo, JaRevisado, NaoEncontrado
from norma.dominio.pessoas import REVISORES
from norma.dominio.revisao import (
    CriterioDaSemana,
    ItemDaFila,
    MeuTrabalho,
    ReprovacaoDoTipo,
    Revelacao,
    RevisaoFeita,
)

# O que uma marca de criterio ou de documento pode valer. Mesmo vocabulario da
# planilha que a equipe ja usa a mao: Ok ou Nao Ok, nada no meio.
VEREDITOS = ("ok", "nao_ok")


def listar_fila(semana: int, limite: int = 20, responsavel: str = "") -> list[ItemDaFila]:
    """Return the next documents waiting for a blind review.

    Args:
        semana: The week being reviewed.
        limite: How many to hand over at once.
        responsavel: Whose slice to hand over. Empty means everyone's, which is
            only for the panel's overview — a reviewer always gets their own.

    Returns:
        Items carrying only an identifier and where to find the page.
    """
    # A fatia da pessoa, quando ela foi informada. O total mostrado na tela segue a
    # mesma condicao: dizer "12 de 95" a quem so tem 48 e contar o trabalho alheio.
    da_pessoa = [tabelas.Amostra.semana == semana]
    if responsavel:
        da_pessoa.append(tabelas.Amostra.responsavel == responsavel)

    with db.sessao() as s:
        total = (
            s.execute(
                select(func.count()).select_from(tabelas.Amostra).where(*da_pessoa)
            ).scalar_one()
            or 0
        )
        revisados = select(tabelas.Revisao.amostra_id).scalar_subquery()
        # A posicao conta dentro da fatia da pessoa, nao na ordem global do sorteio.
        # Com a ordem global, quem tem 12 documentos ve "documento 24 de 12".
        feitos = (
            s.execute(
                select(func.count())
                .select_from(tabelas.Amostra)
                .join(tabelas.Revisao, tabelas.Revisao.amostra_id == tabelas.Amostra.id)
                .where(*da_pessoa)
            ).scalar_one()
            or 0
        )
        linhas = s.execute(
            select(tabelas.Amostra.id, tabelas.Amostra.documento_id)
            .where(*da_pessoa, tabelas.Amostra.id.not_in(revisados))
            .order_by(tabelas.Amostra.ordem)
            .limit(limite)
        ).all()

    return [
        ItemDaFila(
            amostra_id=amostra_id,
            doc_id=documento_id,
            url_imagem=f"/documentos/{documento_id}",
            posicao=feitos + i + 1,
            total=total,
        )
        for i, (amostra_id, documento_id) in enumerate(linhas)
    ]


def registrar_revisao(
    amostra_id: int,
    resposta: str,
    autor: str = "analista",
    veredito: str | None = None,
    comentario: str | None = None,
    criterios: Mapping[str, str] | None = None,
) -> Revelacao:
    """Record a blind answer, then reveal what the AI had said.

    The checklist travels with the answer because it is a different question from
    the type: "what document is this" against "does this document hold up". The AI
    decides on the second, so without the checklist the panel can only measure
    whether it named the document right, never whether it was right to accept it.

    Args:
        amostra_id: The sampled document being answered.
        resposta: The type the reviewer chose.
        autor: Who reviewed it.
        veredito: Whether the document holds up, `ok` or `nao_ok`.
        comentario: What failed, in the reviewer's words.
        criterios: One verdict per checklist item of the chosen type.

    Returns:
        What the AI had predicted, released only now.

    Raises:
        EntradaInvalida: If the answer, the verdict or a criterion is not valid.
        NaoEncontrado: If the sampled document does not exist.
        JaRevisado: If it already has an answer.
        ForaDoEscopo: If the document was assigned to someone else.
    """
    if resposta not in TIPOS:
        raise EntradaInvalida(f"resposta fora dos tipos auditados: {resposta!r}")
    if veredito is not None and veredito not in VEREDITOS:
        raise EntradaInvalida(f"veredito fora de {VEREDITOS}: {veredito!r}")

    marcados = dict(criterios or {})
    # A lista e a do tipo que a pessoa escolheu, e nao a de qualquer tipo: aceitar um
    # criterio alheio deixaria a agregacao somando peras com macas sem ninguem ver.
    da_lista = set(criterios_de(resposta))
    for nome, marca in marcados.items():
        if nome not in da_lista:
            raise EntradaInvalida(f"criterio {nome!r} nao pertence ao tipo {resposta!r}")
        if marca not in VEREDITOS:
            raise EntradaInvalida(f"veredito de {nome!r} fora de {VEREDITOS}: {marca!r}")

    with db.sessao() as s:
        amostra = s.get(tabelas.Amostra, amostra_id)
        if amostra is None:
            raise NaoEncontrado(f"amostra {amostra_id} nao existe")

        # A fatia pessoal e uma regra da medida, nao um arranjo de tela: a fila de cada
        # pessoa foi sorteada para ela, e uma resposta vinda de outra mao muda de quem
        # e a taxa que o painel atribui.
        if amostra.responsavel and amostra.responsavel != autor:
            raise ForaDoEscopo(
                f"a amostra {amostra_id} foi atribuida a {amostra.responsavel!r}, nao a {autor!r}"
            )

        ja = s.execute(
            select(tabelas.Revisao.id).where(tabelas.Revisao.amostra_id == amostra_id)
        ).first()
        if ja is not None:
            raise JaRevisado(f"a amostra {amostra_id} ja foi revisada")

        revisao = tabelas.Revisao(
            amostra_id=amostra_id,
            resposta=resposta,
            origem="cega",
            autor=autor,
            revisado_em=datetime.now(UTC),
            veredito=veredito,
            comentario=comentario or None,
        )
        s.add(revisao)
        s.flush()
        for nome, marca in marcados.items():
            s.add(tabelas.CriterioRevisao(revisao_id=revisao.id, criterio=nome, veredito=marca))
        documento_id, semana = amostra.documento_id, amostra.semana

    prevista = documentos.previsao(documento_id, semana)
    if prevista is None:
        raise NaoEncontrado(f"o documento {documento_id} nao esta na semana {semana}")

    saida = str(prevista["tipo"])
    return Revelacao(
        saida=saida,
        decisao=str(prevista["braco"]),  # type: ignore[arg-type]
        confianca=float(prevista["confianca"]),  # type: ignore[arg-type]
        previsao_sombra=saida,
        versao_leitor=str(prevista["versao_leitor"]),
        versao_motor=str(prevista["versao_motor"]),
        acertou=saida == resposta,
    )


def meu_trabalho(semana: int, responsavel: str, minutos_por_documento: float) -> MeuTrabalho:
    """Report one reviewer's own progress for the week.

    Args:
        semana: The week being reviewed.
        responsavel: Whose slice to report.
        minutos_por_documento: How long one review takes, from the policy.

    Returns:
        How much of their slice is done and what is left, and nothing else.
    """
    with db.sessao() as s:
        atribuidos = (
            s.execute(
                select(func.count())
                .select_from(tabelas.Amostra)
                .where(tabelas.Amostra.semana == semana, tabelas.Amostra.responsavel == responsavel)
            ).scalar_one()
            or 0
        )
        revisados = (
            s.execute(
                select(func.count())
                .select_from(tabelas.Amostra)
                .join(tabelas.Revisao, tabelas.Revisao.amostra_id == tabelas.Amostra.id)
                .where(tabelas.Amostra.semana == semana, tabelas.Amostra.responsavel == responsavel)
            ).scalar_one()
            or 0
        )

    return MeuTrabalho.de_contagens(
        semana=semana,
        pessoa=responsavel,
        atribuidos=atribuidos,
        revisados=revisados,
        por_hora=minutos_por_documento / 60.0,
    )


__all__ = ["listar_fila", "meu_trabalho", "registrar_revisao"]


def listar_revisoes_feitas(semana: int, responsavel: str = "") -> list[RevisaoFeita]:
    """Return what this reviewer already answered, newest first.

    Only their own answers travel. The AI's prediction was revealed once, when each
    review was recorded, and repeating it here would hand the reviewer a running
    tally of how the AI is doing — which is exactly what keeps the next review from
    being blind.

    Args:
        semana: The week being listed.
        responsavel: Whose slice to list. Empty means everyone's, for the overview.

    Returns:
        One entry per answered document, most recent first.
    """
    da_pessoa = [tabelas.Amostra.semana == semana]
    if responsavel:
        da_pessoa.append(tabelas.Amostra.responsavel == responsavel)

    with db.sessao() as s:
        linhas = s.execute(
            select(
                tabelas.Amostra.id,
                tabelas.Amostra.documento_id,
                tabelas.Revisao.resposta,
                tabelas.Revisao.revisado_em,
            )
            .join(tabelas.Revisao, tabelas.Revisao.amostra_id == tabelas.Amostra.id)
            .where(*da_pessoa)
            .order_by(tabelas.Revisao.revisado_em.desc(), tabelas.Amostra.ordem.desc())
        ).all()

    return [
        RevisaoFeita(
            amostra_id=amostra_id,
            doc_id=documento_id,
            url_imagem=f"/documentos/{documento_id}",
            resposta=resposta,
            revisado_em=revisado_em.isoformat(),
            # Conta da mais recente para a mais antiga, para casar com a ordem da lista.
            posicao=len(linhas) - i,
        )
        for i, (amostra_id, documento_id, resposta, revisado_em) in enumerate(linhas)
    ]


def trabalho_dos_revisores(semana: int, minutos_por_documento: float) -> list[MeuTrabalho]:
    """Report every reviewer's progress for the week, in cast order.

    The audit is split between people, so "95 of 95 reviewed" can hide one person
    finished and another not started. Who is behind is an operational fact the
    manager acts on during the week, and it disappears in the week's total.

    Nothing about the AI travels here, only how much of each slice is done, so
    this stays readable by the same roles that already read the coverage.

    Args:
        semana: The week being reviewed.
        minutos_por_documento: How long one review takes, from the policy.

    Returns:
        One entry per reviewer, including those with nothing done yet.
    """
    return [meu_trabalho(semana, revisor.id, minutos_por_documento) for revisor in REVISORES]


def criterios_da_semana(semana: int, nivel: float = 0.95) -> list[CriterioDaSemana]:
    """How often each checklist item failed, per document type, in one week.

    The rate comes from the sampled documents, not from the week, so it carries a
    Wilson interval like every other sampled figure on the panel. Reading it as an
    exact count would overstate a number that often rests on a handful of reviews.

    Args:
        semana: The week being read.
        nivel: Confidence level for the interval.

    Returns:
        One entry per type and criterion that was answered at least once, worst
        rate first.
    """
    with db.sessao() as s:
        linhas = s.execute(
            select(
                tabelas.Revisao.resposta,
                tabelas.CriterioRevisao.criterio,
                func.count().label("n"),
                func.sum(case((tabelas.CriterioRevisao.veredito == "nao_ok", 1), else_=0)).label(
                    "ruins"
                ),
            )
            .join(tabelas.Revisao, tabelas.Revisao.id == tabelas.CriterioRevisao.revisao_id)
            .join(tabelas.Amostra, tabelas.Amostra.id == tabelas.Revisao.amostra_id)
            .where(tabelas.Amostra.semana == semana)
            .group_by(tabelas.Revisao.resposta, tabelas.CriterioRevisao.criterio)
        ).all()

    medidos = [
        CriterioDaSemana(
            tipo=str(tipo),
            criterio=str(criterio),
            n_revisado=int(n),
            n_reprovado=int(ruins or 0),
            taxa=(int(ruins or 0) / int(n)) if n else 0.0,
            intervalo=estatistica.wilson(int(ruins or 0), int(n), nivel),
        )
        for tipo, criterio, n, ruins in linhas
    ]
    return sorted(medidos, key=lambda c: (-c.taxa, c.tipo, c.criterio))


def reprovacoes_da_semana(semana: int) -> list[ReprovacaoDoTipo]:
    """How each type's refusals split between a missing piece and a missing document.

    Args:
        semana: The week being read.

    Returns:
        One entry per type with at least one review, biggest refusal count first.
    """
    with db.sessao() as s:
        linhas = s.execute(
            select(
                tabelas.Revisao.resposta,
                tabelas.Revisao.id,
                tabelas.Revisao.veredito,
                func.count(tabelas.CriterioRevisao.id).label("total"),
                func.sum(case((tabelas.CriterioRevisao.veredito == "nao_ok", 1), else_=0)).label(
                    "ruins"
                ),
            )
            .join(tabelas.Amostra, tabelas.Amostra.id == tabelas.Revisao.amostra_id)
            .outerjoin(
                tabelas.CriterioRevisao,
                tabelas.CriterioRevisao.revisao_id == tabelas.Revisao.id,
            )
            .where(tabelas.Amostra.semana == semana)
            # As tres colunas vao ao agrupamento, e nao so o id: o SQLite aceita a
            # forma relaxada e o Postgres recusa, e trocar de banco e uma variavel.
            .group_by(tabelas.Revisao.id, tabelas.Revisao.resposta, tabelas.Revisao.veredito)
        ).all()

    por_tipo: dict[str, dict[str, int]] = {}
    for tipo, _id, veredito, total, ruins in linhas:
        conta = por_tipo.setdefault(str(tipo), {"n": 0, "ruim": 0, "um": 0, "todos": 0, "sem": 0})
        conta["n"] += 1
        if veredito != "nao_ok":
            continue
        conta["ruim"] += 1
        quantos, de_quantos = int(ruins or 0), int(total or 0)
        if de_quantos == 0:
            # Recusado sem responder criterio nenhum. Nao da para dizer se faltou uma
            # peca ou o documento inteiro, e some-lo a qualquer um dos dois inventaria
            # uma leitura: fica no seu proprio balde para a conta fechar.
            conta["sem"] += 1
        elif quantos == 1:
            # Um unico criterio falhou. Quando a pessoa respondeu so esse criterio, o
            # caso tambem satisfaz "falhou em todos", e a escolha e deliberada: com uma
            # marca so nao ha evidencia de documento ausente, so de peca faltando.
            conta["um"] += 1
        elif quantos == de_quantos:
            conta["todos"] += 1

    return sorted(
        (
            ReprovacaoDoTipo(
                tipo=tipo,
                n_revisado=c["n"],
                n_reprovado=c["ruim"],
                por_um_criterio=c["um"],
                por_todos=c["todos"],
                sem_criterio=c["sem"],
            )
            for tipo, c in por_tipo.items()
        ),
        key=lambda r: (-r.n_reprovado, r.tipo),
    )
