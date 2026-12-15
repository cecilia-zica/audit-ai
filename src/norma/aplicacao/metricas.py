"""Turns reviews into the four named quantities the panel shows.

Every number here is produced by `estatistica.estimar`, with a different pair of
indicators. Six readings, one formula — which is why this module contains no
arithmetic of its own.

The names travel with the numbers on purpose. Precision is unconditional and can
be compared across weeks; escape, false discovery of referral and wrongful refusal
are conditional on the operating point in force, and comparing them across weeks
with different thresholds compares different populations.
"""

from collections.abc import Mapping, Sequence
from dataclasses import replace
from typing import cast

from norma.adaptadores import documentos
from norma.dominio import estatistica
from norma.dominio.configuracao_auditoria import ConfiguracaoAuditoria
from norma.dominio.contrato import TIPOS, Braco
from norma.dominio.erros import NaoEncontrado
from norma.dominio.medidas import (
    Cobertura,
    Estimativa,
    MatrizDeConfusao,
    PainelDaSemana,
    ResultadoDeriva,
    UnidadeAmostrada,
)


def calcular(semana: int, config: ConfiguracaoAuditoria) -> PainelDaSemana:
    """Build the week's panel from the reviews that have come back.

    Args:
        semana: The week to read.
        config: The policy in force, for the goals and the alpha.

    Returns:
        The four named quantities with their intervals and status, plus the
        coverage that says whether they can be read at all.
    """
    linhas = documentos.unidades_amostradas(semana)
    recebidos = documentos.recebidos(semana)
    auditaveis = documentos.populacao_dos_estratos(semana)

    revisadas = [linha for linha in linhas if linha["resposta"]]
    cobertura = Cobertura.de_contagens(
        recebidos=recebidos,
        auditaveis=sum(auditaveis) if auditaveis else recebidos,
        amostra=len(linhas),
        concluidos=len(revisadas),
    )

    unidades = [_unidade(dict(linha)) for linha in revisadas]
    limiar = str(linhas[0]["limiar_vigente"]) if linhas else ""

    por_tipo = _precisao_por_tipo(unidades, config)
    por_braco = _separar_por_braco([dict(linha) for linha in revisadas])
    return PainelDaSemana(
        semana=semana,
        limiar_vigente=limiar,
        cobertura=cobertura,
        precisao_por_tipo=por_tipo,
        escape=_do_braco(
            por_braco,
            "aceito_auto",
            "taxa_escape",
            "errado",
            config,
            semana,
            config.metas.teto_escape,
        ),
        descoberta_falsa=_do_braco(
            por_braco, "revisao_humana", "taxa_descoberta_falsa", "ia_certa", config, semana
        ),
        recusa_indevida=_do_braco(
            por_braco,
            "recusado_auto",
            "taxa_recusa_indevida",
            "documento_bom",
            config,
            semana,
            config.metas.teto_recusa_indevida,
        ),
    )


def _numero(linha: Mapping[str, object], chave: str) -> float:
    """Read one numeric column out of a row the driver typed loosely."""
    valor = linha[chave]
    assert isinstance(valor, int | float), f"{chave} deveria ser numero, veio {type(valor)}"
    return float(valor)


def _unidade(linha: Mapping[str, object]) -> UnidadeAmostrada:
    """Turn one review into the unit the estimator consumes.

    Every quantity on the panel is a pair of these indicators, which is what lets
    one formula answer six questions.
    """
    acertou = linha["previsto"] == linha["resposta"]
    return UnidadeAmostrada(
        estrato=str(linha["tipo"]),
        peso=_numero(linha, "peso"),
        fpc=_numero(linha, "fpc"),
        n_populacao_estrato=int(_numero(linha, "n_populacao_estrato")),
        n_amostra_estrato=int(_numero(linha, "n_amostra_estrato")),
        indicadores={
            "unidade": 1.0,
            "acerto": float(acertou),
            "errado": float(not acertou),
            "ia_certa": float(acertou),
            "documento_bom": float(acertou),
        },
    )


def _precisao_por_tipo(
    unidades: Sequence[UnidadeAmostrada], config: ConfiguracaoAuditoria
) -> list[Estimativa]:
    """Estimate unconditional precision per predicted type, corrected for multiplicity.

    Looking at several types every week means several chances of a false alarm, so
    the p-values are adjusted together before any of them becomes an alert.
    """
    tipos = sorted({u.estrato for u in unidades})
    brutas: dict[str, Estimativa] = {}
    ps: dict[str, float] = {}

    for tipo in tipos:
        do_tipo = [u for u in unidades if u.estrato == tipo]
        if not do_tipo:
            continue
        e = estatistica.estimar(
            do_tipo, "precisao_incondicional", "acerto", nivel=config.amostra.nivel
        )
        brutas[tipo] = e
        ps[tipo] = estatistica.contra_meta(e, config.metas.precisao, config.metas.alfa)

    ajustados = (
        estatistica.benjamini_hochberg(ps, config.metas.alfa)
        if config.metas.corrigir_multiplicidade
        else dict(ps)
    )

    return [
        _com_veredito(brutas[tipo], ajustados[tipo], config, condicional=False)
        for tipo in tipos
        if tipo in brutas
    ]


def _separar_por_braco(
    revisadas: Sequence[Mapping[str, object]],
) -> dict[str, list[UnidadeAmostrada]]:
    """Group the reviewed units by the arm their document landed in.

    The arm is a dimension of analysis, not of the sampling design, so it groups
    the units here instead of travelling inside them.
    """
    grupos: dict[str, list[UnidadeAmostrada]] = {}
    for linha in revisadas:
        grupos.setdefault(str(linha["braco"]), []).append(_unidade(linha))
    return grupos


def _do_braco(
    por_braco: Mapping[str, list[UnidadeAmostrada]],
    braco: str,
    quantidade: str,
    indicador: str,
    config: ConfiguracaoAuditoria,
    semana: int,
    teto: float | None = None,
) -> Estimativa | None:
    """Estimate one conditional rate, over the units that fell in one arm.

    The ceiling travels with the estimate. Leaving it behind is what made the panel
    say "sem teto definido" about a policy that defines one.

    The population is the arm's, not the week's. Summing the strata the arm's units
    happen to touch returns the whole week whenever the arm spans every type, which
    is how all three rates came to report the same 300 documents — a conditional rate
    is read against the documents the condition actually selects.
    """
    do_braco = por_braco.get(braco, [])
    if not do_braco:
        return None

    e = estatistica.estimar(do_braco, quantidade, indicador, nivel=config.amostra.nivel)
    parcial = Estimativa(
        quantidade=e.quantidade,
        estrato=e.estrato,
        valor=e.valor,
        erro_padrao=e.erro_padrao,
        intervalo=e.intervalo,
        n_amostra=e.n_amostra,
        n_populacao=documentos.populacao_do_braco(semana, cast(Braco, braco)),
        condicional=True,
    )
    if teto is None:
        return parcial
    return replace(parcial, meta=teto, status=estatistica.classificar_contra_teto(parcial, teto))


def _com_veredito(
    estimativa: Estimativa,
    p_ajustado: float,
    config: ConfiguracaoAuditoria,
    condicional: bool,
) -> Estimativa:
    """Attach the goal, the adjusted p-value and the resulting status."""
    return Estimativa(
        quantidade=estimativa.quantidade,
        estrato=estimativa.estrato,
        valor=estimativa.valor,
        erro_padrao=estimativa.erro_padrao,
        intervalo=estimativa.intervalo,
        n_amostra=estimativa.n_amostra,
        n_populacao=estimativa.n_populacao,
        condicional=condicional,
        meta=config.metas.precisao,
        p_ajustado=p_ajustado,
        status=estatistica.classificar_status(
            estimativa, config.metas.precisao, p_ajustado, config.metas.alfa
        ),
    )


def matriz(semana: int) -> MatrizDeConfusao:
    """Build the week's confusion matrix from the reviews that came back.

    Args:
        semana: The week to read.

    Returns:
        Weighted counts of predicted against reviewed, plus the raw counts so the
        panel can show how thin a cell is before anyone reads meaning into it.
    """
    linhas = documentos.unidades_amostradas(semana)

    tipos = list(TIPOS)
    indice = {tipo: i for i, tipo in enumerate(tipos)}
    celulas = [[0.0] * len(tipos) for _ in tipos]
    cruas = [[0] * len(tipos) for _ in tipos]
    n = 0

    for linha in linhas:
        if not linha["resposta"]:
            continue
        previsto, revisado = str(linha["previsto"]), str(linha["resposta"])
        if previsto not in indice or revisado not in indice:
            continue
        i, j = indice[previsto], indice[revisado]
        celulas[i][j] += _numero(linha, "peso")
        cruas[i][j] += 1
        n += 1

    return MatrizDeConfusao(tipos=tipos, celulas=celulas, cruas=cruas, n_revisado=n)


def calcular_serie(
    config: ConfiguracaoAuditoria, de: int | None = None, ate: int | None = None
) -> list[PainelDaSemana]:
    """Build one panel per ingested week in the range, oldest first.

    Every route here answered a single week, so a trend could not be drawn at all
    even though the marts have kept the history since the first ingestion. This
    iterates the week calculation rather than writing a second one: a series whose
    points were computed differently from the week they claim to summarise would
    disagree with the week's own screen, and the reader would be right to trust
    neither.

    Weeks with no draw are left out instead of being plotted as zero. Nothing was
    measured there, and a zero would read as a week where the AI got everything
    wrong.

    Args:
        config: The policy in force, for the goals and the alpha.
        de: First week to include. Open at the start when omitted.
        ate: Last week to include. Open at the end when omitted.

    Returns:
        One panel per week that has at least one review, in week order.
    """
    serie = []
    for semana in documentos.semanas_ingeridas():
        if de is not None and semana < de:
            continue
        if ate is not None and semana > ate:
            continue
        painel = calcular(semana, config)
        if painel.cobertura.concluidos > 0:
            serie.append(painel)
    return serie


def deriva(semana: int, contra: int, config: ConfiguracaoAuditoria) -> ResultadoDeriva:
    """Compare two weeks' output profiles and say whether the move is material.

    This is the reading that keeps a changed number from being over-read. A shift
    between two weeks can be the AI drifting or it can be the ordinary movement of
    a sample, and `qui_quadrado_com_cramer` already separates those — it has been in
    the domain, tested, with nothing calling it, which is also why `limite_v_cramer`
    sat in the policy with no reader.

    The profile compared is the whole week, not the sample: the arm each document
    landed in is known for every one of them, so this particular comparison is a
    census and carries no sampling error of its own.

    Args:
        semana: The week under audit.
        contra: The reference week.
        config: The policy in force, for the materiality threshold and alpha.

    Returns:
        The statistic, its p-value, Cramér's V and the materiality verdict.

    Raises:
        NaoEncontrado: If either week has no documents.
    """
    atual = _perfil_do_braco(semana)
    base = _perfil_do_braco(contra)
    if not atual or not base:
        faltando = semana if not atual else contra
        raise NaoEncontrado(f"a semana {faltando} nao tem documentos para comparar")

    return estatistica.qui_quadrado_com_cramer(
        base=base,
        atual=atual,
        limite_v=config.metas.limite_v_cramer,
        alfa=config.metas.alfa,
    )


def _perfil_do_braco(semana: int) -> dict[str, int]:
    """Return how many documents of the week landed in each decision arm."""
    perfil: dict[str, int] = {}
    for s, _tipo, braco, n in documentos.semanas_com_estratos():
        if s == semana:
            perfil[braco] = perfil.get(braco, 0) + n
    return perfil
