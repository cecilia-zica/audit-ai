"""The statistical layer: every formula the product uses, each one written once.

Three ideas hold this module together.

First, a single ratio estimator. Precision, escape rate, false discovery rate of the
referral arm and wrongful refusal rate are the same computation: a weighted ratio of
two indicators, with a linearised (delta method) variance aggregated stratum by stratum
and corrected by the finite population factor. :func:`estimar` is that computation, and
it is the only one in the project.

Second, the design is stratified by predicted type, not by type crossed with arm. Six
strata instead of eighteen keeps every cell large enough to carry its own variance; the
arm is a domain of analysis, read off the indicators, not a cell of the design.

Third, intervals never leave ``[0, 1]``. A proportion inside one stratum gets a Wilson
interval, never a Wald one, and the ratio estimator gets a logit interval that degrades
to Wilson at the boundaries.

Everything here is a pure function over plain values. No I/O, no framework, no clock,
and no type of its own: what goes in lives in `dominio.medidas`, what comes out lives
in `dominio.medidas` and `dominio.plano`.
"""

from __future__ import annotations

import hashlib
import math
from collections.abc import Hashable, Mapping, Sequence

import numpy as np
from scipy.stats import chi2, norm

from norma.dominio.contrato import TIPOS, Braco
from norma.dominio.erros import AmostraInsuficiente, EntradaInvalida
from norma.dominio.medidas import (
    Estimativa,
    Intervalo,
    ResultadoDeriva,
    UnidadeAmostrada,
)
from norma.dominio.plano import AlocacaoDoEstrato, CurvaDeJoelho, PlanoAmostral

BRACO_COM_PISO: Braco = "aceito_auto"
PISO_DO_BRACO = 30

OK = "ok"
ATENCAO = "atencao"
ALERTA = "alerta"


# ---------------------------------------------------------------- base


def _z(nivel: float) -> float:
    """Return the two-sided normal quantile for a confidence level.

    Args:
        nivel: Confidence level, strictly between 0 and 1.

    Returns:
        The quantile ``z`` such that the central area is ``nivel``.

    Raises:
        EntradaInvalida: If the level is not inside ``(0, 1)``.
    """
    if not 0.0 < nivel < 1.0:
        raise EntradaInvalida(f"nivel de confianca fora de (0,1): {nivel!r}")
    return float(norm.ppf(1.0 - (1.0 - nivel) / 2.0))


def _limitar(valor: float) -> float:
    """Clamp a value to the unit interval.

    Args:
        valor: Any real number.

    Returns:
        The value pushed into ``[0, 1]``.
    """
    return min(1.0, max(0.0, valor))


def fpc(n_populacao: int, n_amostra: int) -> float:
    """Return the finite population correction of a stratum, on the margin scale.

    The factor is ``sqrt((N - n) / (N - 1))``, so it multiplies a standard error or a
    margin directly; the multiplier of a *variance* is its square. Keeping the correction
    on the same scale everywhere is what lets the plan, the curve and the estimator quote
    the same number. A census corrects the uncertainty away entirely and returns 0; a
    population of one has nothing to correct and returns 1.

    Args:
        n_populacao: Units of the stratum in the population.
        n_amostra: Units of the stratum in the sample.

    Returns:
        The correction factor, inside ``[0, 1]``.

    Raises:
        EntradaInvalida: If the sample size is negative.
    """
    if n_amostra < 0:
        raise EntradaInvalida(f"amostra negativa: {n_amostra!r}")
    if n_populacao > 0 and n_amostra >= n_populacao:
        return 0.0
    if n_populacao <= 1:
        return 1.0
    return math.sqrt((n_populacao - n_amostra) / (n_populacao - 1))


# ---------------------------------------------------------------- intervalos


def wilson(acertos: int, n: int, nivel: float = 0.95) -> Intervalo:
    """Return the Wilson score interval for a proportion inside one stratum.

    The Wald interval collapses to zero width at 0 and at 1, exactly where the audit
    needs an honest bound, so it is never used. Wilson keeps a width at the boundaries
    and never leaves ``[0, 1]``.

    Args:
        acertos: Successes observed, between 0 and ``n``.
        n: Units observed, strictly positive.
        nivel: Confidence level.

    Returns:
        The interval, carrying the level it was built at.

    Raises:
        AmostraInsuficiente: If ``n`` is not positive.
        EntradaInvalida: If ``acertos`` is outside ``[0, n]``.
    """
    if n <= 0:
        raise AmostraInsuficiente("intervalo de Wilson exige ao menos uma unidade")
    if not 0 <= acertos <= n:
        raise EntradaInvalida(f"acertos fora de [0,{n}]: {acertos!r}")

    z = _z(nivel)
    proporcao = acertos / n
    denominador = 1.0 + z * z / n
    centro = (proporcao + z * z / (2.0 * n)) / denominador
    raio = z * math.sqrt(proporcao * (1.0 - proporcao) / n + z * z / (4.0 * n * n))
    raio /= denominador
    return Intervalo(
        inferior=_limitar(centro - raio),
        superior=_limitar(centro + raio),
        nivel=nivel,
    )


def _intervalo_logit(razao: float, erro_padrao: float, n: int, nivel: float) -> Intervalo:
    """Return a logit interval for a ratio, degrading to Wilson at the boundaries.

    On the logit scale the interval is symmetric and its ends map back inside ``(0, 1)``
    by construction. At 0, at 1 or with no estimable variance the transform has no
    derivative to borrow, so the interval falls back to Wilson over the denominator count.

    Args:
        razao: The estimated ratio.
        erro_padrao: Its standard error on the natural scale.
        n: Units contributing to the denominator, used by the fallback.
        nivel: Confidence level.

    Returns:
        The interval, always inside ``[0, 1]`` and always containing ``razao``.
    """
    if 0.0 < razao < 1.0 and erro_padrao > 0.0:
        z = _z(nivel)
        centro = math.log(razao / (1.0 - razao))
        raio = z * erro_padrao / (razao * (1.0 - razao))
        return Intervalo(
            inferior=_limitar(1.0 / (1.0 + math.exp(-(centro - raio)))),
            superior=_limitar(1.0 / (1.0 + math.exp(-(centro + raio)))),
            nivel=nivel,
        )
    return wilson(round(_limitar(razao) * n), n, nivel)


# ---------------------------------------------------------------- desenho


def tamanho_fechado(
    n_populacao: int,
    margem: float = 0.05,
    p: float = 0.9,
    nivel: float = 0.95,
) -> int:
    """Return the sample size that buys a given margin of error.

    Solves the infinite-population size ``n0 = z^2 p (1 - p) / d^2`` and then applies the
    finite population correction ``n = n0 / (1 + n0 / N)``, rounding up.

    Args:
        n_populacao: Units available.
        margem: Half-width wanted, in proportion points.
        p: Proportion the size is planned around; 0.9 is the expected accuracy.
        nivel: Confidence level.

    Returns:
        The number of units to draw, never above ``n_populacao``.

    Raises:
        EntradaInvalida: If the population, the margin or ``p`` is out of range.
    """
    if n_populacao <= 0:
        raise EntradaInvalida(f"populacao deve ser positiva: {n_populacao!r}")
    if margem <= 0.0:
        raise EntradaInvalida(f"margem deve ser positiva: {margem!r}")
    if not 0.0 <= p <= 1.0:
        raise EntradaInvalida(f"p fora de [0,1]: {p!r}")

    z = _z(nivel)
    n0 = z * z * p * (1.0 - p) / (margem * margem)
    n = n0 / (1.0 + n0 / n_populacao)
    return min(n_populacao, math.ceil(n))


def margem_para_tamanho(
    n: int,
    n_populacao: int,
    p: float = 0.9,
    nivel: float = 0.95,
) -> float:
    """Return the margin of error a given sample size delivers.

    Args:
        n: Units drawn, between 1 and ``n_populacao``.
        n_populacao: Units available.
        p: Proportion the margin is evaluated at.
        nivel: Confidence level.

    Returns:
        The half-width of the interval, in proportion points.

    Raises:
        EntradaInvalida: If ``n`` is outside ``[1, n_populacao]``.
    """
    if n_populacao <= 0:
        raise EntradaInvalida(f"populacao deve ser positiva: {n_populacao!r}")
    if not 1 <= n <= n_populacao:
        raise EntradaInvalida(f"tamanho fora de [1,{n_populacao}]: {n!r}")

    z = _z(nivel)
    return z * math.sqrt(p * (1.0 - p) / n) * fpc(n_populacao, n)


def curva_de_joelho(
    n_populacao: int,
    p: float = 0.9,
    nivel: float = 0.95,
    ganho_minimo: float = 0.0005,
) -> CurvaDeJoelho:
    """Return the margin curve and the size where one more review stops paying.

    The knee is the smallest size whose marginal gain — the margin saved by reviewing one
    extra document — has already fallen below ``ganho_minimo``. It is what turns "why 95
    and not 300" into a number instead of an opinion.

    Args:
        n_populacao: Units available.
        p: Proportion the margins are evaluated at.
        nivel: Confidence level.
        ganho_minimo: Marginal gain below which the curve is considered flat.

    Returns:
        The curve and its knee.

    Raises:
        EntradaInvalida: If the population is not above one or the gain is not positive.
    """
    if n_populacao <= 1:
        raise EntradaInvalida(f"a curva exige populacao acima de 1: {n_populacao!r}")
    if ganho_minimo <= 0.0:
        raise EntradaInvalida(f"ganho minimo deve ser positivo: {ganho_minimo!r}")

    tamanhos = tuple(range(1, n_populacao))
    margens = tuple(margem_para_tamanho(n, n_populacao, p, nivel) for n in tamanhos)
    ganhos = tuple(
        margens[i] - margem_para_tamanho(n + 1, n_populacao, p, nivel)
        for i, n in enumerate(tamanhos)
    )

    joelho = tamanhos[-1]
    for n, ganho in zip(tamanhos, ganhos, strict=True):
        if ganho < ganho_minimo:
            joelho = n
            break

    return CurvaDeJoelho(
        n_populacao=n_populacao,
        nivel=nivel,
        ganho_minimo=ganho_minimo,
        tamanhos=tamanhos,
        margens=margens,
        ganhos=ganhos,
        joelho=joelho,
        margem_no_joelho=margens[joelho - 1],
    )


def _repartir(populacao: Mapping[str, int], n_total: int) -> dict[str, int]:
    """Split a total sample proportionally across strata, by largest remainder.

    Every non-empty stratum keeps at least one unit and none is asked for more units than
    it has, so the arithmetic closes on ``n_total`` without inventing documents.

    Args:
        populacao: Units available per stratum.
        n_total: Units to split.

    Returns:
        Units to draw per stratum.
    """
    vivos = {tipo: n for tipo, n in populacao.items() if n > 0}
    total = sum(vivos.values())
    if not vivos or n_total <= 0:
        return {tipo: 0 for tipo in populacao}

    quotas = {tipo: n_total * n / total for tipo, n in vivos.items()}
    alocado = {tipo: min(vivos[tipo], max(1, math.floor(quota))) for tipo, quota in quotas.items()}

    # Largest remainder: hand out what rounding left over, take back what it overspent.
    por_resto = sorted(vivos, key=lambda tipo: quotas[tipo] - math.floor(quotas[tipo]))
    sobra = n_total - sum(alocado.values())
    while sobra > 0:
        movido = False
        for tipo in reversed(por_resto):
            if sobra <= 0:
                break
            if alocado[tipo] < vivos[tipo]:
                alocado[tipo] += 1
                sobra -= 1
                movido = True
        if not movido:
            break
    while sobra < 0:
        movido = False
        for tipo in por_resto:
            if sobra >= 0:
                break
            if alocado[tipo] > 1:
                alocado[tipo] -= 1
                sobra += 1
                movido = True
        if not movido:
            break

    return {tipo: alocado.get(tipo, 0) for tipo in populacao}


def levantar_pelo_piso(alvo: int, n_populacao: int, populacao_do_braco: int, piso: int) -> int:
    """Raise the sample size until the protected arm is expected to hold ``piso`` units.

    The floor guards the one arm where a mistake reaches the process with no human in
    the way. Since the arm is not a cell of the design, it cannot be filled directly —
    the total is raised until proportional allocation is expected to cover it.

    Args:
        alvo: Sample size the rule asked for.
        n_populacao: Auditable documents in the week.
        populacao_do_braco: Auditable documents sitting in the protected arm.
        piso: Minimum expected sampled units in that arm. Zero skips the floor.

    Returns:
        The sample size, raised when needed and never above the population.
    """
    if populacao_do_braco <= 0 or piso <= 0:
        return alvo
    esperado = alvo * populacao_do_braco / n_populacao
    if esperado >= piso:
        return alvo
    necessario = math.ceil(piso * n_populacao / populacao_do_braco)
    return min(n_populacao, max(alvo, necessario))


def planejar_amostra(
    populacao_por_tipo: Mapping[str, int],
    n_total: int | None = None,
    margem: float = 0.05,
    p: float = 0.9,
    nivel: float = 0.95,
    populacao_do_braco_com_piso: int = 0,
    piso_do_braco: int = PISO_DO_BRACO,
    braco_com_piso: Braco = BRACO_COM_PISO,
) -> PlanoAmostral:
    """Build the weekly sampling plan: how many reviews, and how they split by type.

    The design is stratified by predicted type. The arm is not a cell of the design, so
    the minimum of ``piso_do_braco`` units in the auto-accepted arm is honoured by raising
    the total until the expected count in that arm reaches the floor, never by carving the
    arm into strata of its own.

    Args:
        populacao_por_tipo: Units available per predicted type.
        n_total: Total to draw; the closed-form size is used when omitted.
        margem: Margin of error the closed-form size is solved for.
        p: Proportion the size is planned around.
        nivel: Confidence level.
        populacao_do_braco_com_piso: Units in the protected arm; 0 skips the floor.
        braco_com_piso: Which arm the floor protects, as the policy chose it.
        piso_do_braco: Minimum sampled units wanted in that arm.

    Returns:
        The plan, with one allocation line per type.

    Raises:
        EntradaInvalida: If a type is unknown, a count is negative or the total is empty.
    """
    for tipo, n in populacao_por_tipo.items():
        if tipo not in TIPOS:
            raise EntradaInvalida(f"tipo desconhecido: {tipo!r}; esperado um de {TIPOS}")
        if n < 0:
            raise EntradaInvalida(f"populacao negativa em {tipo!r}: {n!r}")

    n_populacao = sum(populacao_por_tipo.values())
    if n_populacao <= 0:
        raise EntradaInvalida("nao ha unidades para planejar")
    if populacao_do_braco_com_piso < 0 or populacao_do_braco_com_piso > n_populacao:
        raise EntradaInvalida(
            f"populacao do braco fora de [0,{n_populacao}]: {populacao_do_braco_com_piso!r}"
        )

    alvo = tamanho_fechado(n_populacao, margem, p, nivel) if n_total is None else n_total
    if not 1 <= alvo <= n_populacao:
        raise EntradaInvalida(f"n_total fora de [1,{n_populacao}]: {alvo!r}")

    alvo = levantar_pelo_piso(alvo, n_populacao, populacao_do_braco_com_piso, piso_do_braco)

    repartido = _repartir(populacao_por_tipo, alvo)
    ordem = [tipo for tipo in TIPOS if tipo in populacao_por_tipo]
    alocacoes = tuple(
        AlocacaoDoEstrato(
            tipo=tipo,
            n_populacao=populacao_por_tipo[tipo],
            n_amostra=repartido[tipo],
            peso=(populacao_por_tipo[tipo] / repartido[tipo]) if repartido[tipo] else 0.0,
            fpc=fpc(populacao_por_tipo[tipo], repartido[tipo]),
        )
        for tipo in ordem
    )

    return PlanoAmostral(
        n_populacao=n_populacao,
        n_amostra=sum(linha.n_amostra for linha in alocacoes),
        margem_alvo=margem,
        nivel=nivel,
        braco_com_piso=braco_com_piso,
        piso_do_braco=piso_do_braco,
        alocacoes=alocacoes,
    )


# ---------------------------------------------------------------- estimador


def estimar(
    unidades: Sequence[UnidadeAmostrada],
    quantidade: str,
    numerador: str,
    denominador: str = "unidade",
    nivel: float = 0.95,
) -> Estimativa:
    """Estimate one quantity as a weighted ratio of two indicators.

    This is the only ratio formula in the project. Precision, escape rate, false discovery
    rate of the referral arm and wrongful refusal rate differ only in which pair of
    indicator names is passed here, which is why none of them can drift from the others.

    The point estimate is ``sum(w y) / sum(w x)``. The variance comes from the delta
    method: the residual ``u = y - R x`` is aggregated inside each stratum with its own
    finite population correction, and the strata are summed. A stratum with a single
    reviewed unit carries no estimable variance and contributes zero, which widens nothing
    and hides nothing — it is reported through ``n_amostra``.

    Args:
        unidades: Reviewed units, each carrying its weight, its fpc and its indicators.
        quantidade: Name of the estimand; it travels with the number on purpose.
        numerador: Indicator key that counts upward.
        denominador: Indicator key that defines the base; ``unidade`` is unconditional.
        nivel: Confidence level.

    Returns:
        The estimate, with its standard error and interval.

    Raises:
        AmostraInsuficiente: If there are no units or the weighted base is zero.
        EntradaInvalida: If an indicator key is missing from some unit.
    """
    if not unidades:
        raise AmostraInsuficiente(f"sem unidades amostradas para estimar {quantidade!r}")

    for unidade in unidades:
        for chave in (numerador, denominador):
            if chave not in unidade.indicadores:
                raise EntradaInvalida(
                    f"indicador {chave!r} ausente na unidade do estrato {unidade.estrato!r}"
                )

    base = sum(u.peso * u.indicadores[denominador] for u in unidades)
    if base <= 0.0:
        raise AmostraInsuficiente(
            f"denominador {denominador!r} zerado na amostra para {quantidade!r}"
        )
    topo = sum(u.peso * u.indicadores[numerador] for u in unidades)
    razao = topo / base

    por_estrato: dict[str, list[UnidadeAmostrada]] = {}
    for unidade in unidades:
        por_estrato.setdefault(unidade.estrato, []).append(unidade)

    # Estratos com uma unidade so nao tem variancia propria, e ignora-los faria o
    # estimador afirmar certeza onde nao ha nenhuma. O remedio padrao e colapsa-los
    # num estrato combinado, que e o que acontece quando um dominio de analise, como
    # o braco da decisao, atravessa um desenho estratificado por outra coisa.
    # Estratos de uma unidade so nao tem variancia propria. Descarta-los faria o
    # estimador afirmar certeza onde nao ha nenhuma, entao eles sao colapsados num
    # estrato combinado. Sobrando UM singular, ele vai para o maior grupo cheio em
    # vez de ser descartado: uma unidade sozinha que discorda de todas as outras e
    # exatamente a que mais carrega incerteza.
    cheios = [g for g in por_estrato.values() if len(g) >= 2]
    singulares = [u for g in por_estrato.values() if len(g) == 1 for u in g]
    if len(singulares) >= 2:
        cheios.append(singulares)
    elif singulares and cheios:
        maior = max(cheios, key=len)
        cheios[cheios.index(maior)] = [*maior, *singulares]
    elif singulares:
        cheios.append(singulares)

    # Variancia sobre residuos JA PONDERADOS. Essa forma vale mesmo quando o estrato
    # reune unidades de pesos diferentes, o que e justamente o caso do colapsado.
    variancia = 0.0
    for grupo in cheios:
        n_h = len(grupo)
        if n_h < 2:
            continue
        ponderados = [
            u.peso * (u.indicadores[numerador] - razao * u.indicadores[denominador]) for u in grupo
        ]
        media = sum(ponderados) / n_h
        soma = sum((v - media) ** 2 for v in ponderados)
        # A correcao e a MAIOR do grupo, nao a da primeira unidade. Num grupo
        # colapsado a primeira pode vir de um estrato censitario, cujo fpc e zero,
        # e esse zero apagaria a incerteza real das outras.
        correcao = max(u.fpc for u in grupo) ** 2
        variancia += correcao * soma * n_h / (n_h - 1)

    erro_padrao = math.sqrt(variancia) / base if variancia > 0.0 else 0.0
    n_base = sum(1 for u in unidades if u.indicadores[denominador] > 0.0)
    n_populacao = sum({u.estrato: u.n_populacao_estrato for u in unidades}.values())

    estratos = {u.estrato for u in unidades}
    return Estimativa(
        quantidade=quantidade,
        estrato=estratos.pop() if len(estratos) == 1 else None,
        valor=razao,
        erro_padrao=erro_padrao,
        intervalo=_intervalo_logit(razao, erro_padrao, max(1, n_base), nivel),
        n_amostra=n_base,
        n_populacao=n_populacao,
        condicional=denominador != "unidade",
    )


# ---------------------------------------------------------------- testes e status


def benjamini_hochberg[K: Hashable](ps: Mapping[K, float], alfa: float) -> dict[K, float]:
    """Adjust p-values for multiplicity by the Benjamini-Hochberg step-up procedure.

    Six types times four quantities is enough tests for one of them to look bad by chance
    every week. BH controls the false discovery rate instead of the family-wise error, so
    the panel keeps its power to see a real fall.

    The adjusted values do not depend on ``alfa``; it is taken so that the caller declares
    the level the comparison will be made at, and it is validated here.

    Args:
        ps: Raw p-values, keyed by whatever identifies each test.
        alfa: Level the adjusted values will be compared against.

    Returns:
        Adjusted p-values under the same keys.

    Raises:
        EntradaInvalida: If ``alfa`` or any p-value is out of range.
    """
    if not 0.0 < alfa < 1.0:
        raise EntradaInvalida(f"alfa fora de (0,1): {alfa!r}")
    for chave, p in ps.items():
        if not 0.0 <= p <= 1.0:
            raise EntradaInvalida(f"p fora de [0,1] em {chave!r}: {p!r}")
    if not ps:
        return {}

    m = len(ps)
    ordenadas = sorted(ps.items(), key=lambda par: par[1])
    ajustadas: dict[K, float] = {}
    menor_ate_aqui = 1.0
    # Walk from the largest p down so the step-up stays monotone.
    for posicao in range(m - 1, -1, -1):
        chave, p = ordenadas[posicao]
        menor_ate_aqui = min(menor_ate_aqui, m * p / (posicao + 1))
        ajustadas[chave] = min(1.0, menor_ate_aqui)
    return {chave: ajustadas[chave] for chave in ps}


def contra_meta(estimativa: Estimativa, meta: float, alfa: float) -> float:
    """Test one estimate against its goal and return the one-sided p-value.

    The question the audit asks is never "did it move" but "did it fall below what was
    promised", so the alternative is one-sided and points downward.

    Args:
        estimativa: The estimate to test.
        meta: The goal the quantity is held to.
        alfa: Level the result will be compared against; validated, not applied.

    Returns:
        The probability of seeing a value this low when the goal is met.

    Raises:
        EntradaInvalida: If ``alfa`` or ``meta`` is out of range.
    """
    if not 0.0 < alfa < 1.0:
        raise EntradaInvalida(f"alfa fora de (0,1): {alfa!r}")
    if not 0.0 <= meta <= 1.0:
        raise EntradaInvalida(f"meta fora de [0,1]: {meta!r}")

    if estimativa.erro_padrao <= 0.0:
        return 0.0 if estimativa.valor < meta else 1.0
    return float(norm.cdf((estimativa.valor - meta) / estimativa.erro_padrao))


def classificar_status(
    estimativa: Estimativa,
    meta: float,
    p_ajustado: float,
    alfa: float,
) -> str:
    """Turn an estimate, a goal and an adjusted p-value into the panel's status.

    Green means the whole interval sits above the goal, so the week is safe even at the
    unlucky end of the uncertainty. Red means the test still rejects after the
    multiplicity adjustment. Everything in between is amber: the data neither clears the
    goal nor convicts the week, and the panel says so instead of picking a side.

    Args:
        estimativa: The estimate being classified.
        meta: The goal the quantity is held to.
        p_ajustado: The p-value already adjusted for multiplicity.
        alfa: Level the adjusted p-value is compared against.

    Returns:
        One of ``ok``, ``atencao`` or ``alerta``.

    Raises:
        EntradaInvalida: If ``alfa``, ``meta`` or ``p_ajustado`` is out of range.
    """
    if not 0.0 < alfa < 1.0:
        raise EntradaInvalida(f"alfa fora de (0,1): {alfa!r}")
    if not 0.0 <= meta <= 1.0:
        raise EntradaInvalida(f"meta fora de [0,1]: {meta!r}")
    if not 0.0 <= p_ajustado <= 1.0:
        raise EntradaInvalida(f"p ajustado fora de [0,1]: {p_ajustado!r}")

    if estimativa.intervalo.inferior >= meta:
        return OK
    if p_ajustado <= alfa:
        return ALERTA
    return ATENCAO


def classificar_contra_teto(estimativa: Estimativa, teto: float) -> str:
    """Classify a rate that must stay *below* a ceiling, not above a goal.

    Escape, false discovery and wrongful refusal run the opposite way from precision:
    a good week is a small number. The rule reads the interval from both ends, so a
    week is only green when even the unlucky end stays under the ceiling, and only red
    when even the lucky end is over it.

    The ceiling has no multiplicity adjustment because these three rates are not part
    of the family of per-type tests the correction was computed over — borrowing that
    p-value would be applying a correction to a question it was not asked about.

    Args:
        estimativa: The conditional rate being classified.
        teto: The highest value the policy accepts.

    Returns:
        One of ``ok``, ``atencao`` or ``alerta``.

    Raises:
        EntradaInvalida: If ``teto`` is out of range.
    """
    if not 0.0 <= teto <= 1.0:
        raise EntradaInvalida(f"teto fora de [0,1]: {teto!r}")

    if estimativa.intervalo.superior <= teto:
        return OK
    if estimativa.intervalo.inferior > teto:
        return ALERTA
    return ATENCAO


# ---------------------------------------------------------------- deriva


def qui_quadrado_com_cramer(
    base: Mapping[str, int],
    atual: Mapping[str, int],
    limite_v: float,
    alfa: float,
) -> ResultadoDeriva:
    """Compare two profiles of outputs and say whether the difference matters.

    Significance alone is not an answer: with enough documents a one-point shift rejects.
    Materiality asks for both, a small p and an effect size above ``limite_v``, so the
    alert fires on movements someone would actually act on.

    Args:
        base: Counts per category in the reference week.
        atual: Counts per category in the week under audit.
        limite_v: Cramér's V from which the move is considered material.
        alfa: Level the p-value is compared against.

    Returns:
        The statistic, its p-value, the effect size and the materiality verdict.

    Raises:
        EntradaInvalida: If a count is negative or a threshold is out of range.
    """
    if not 0.0 < alfa < 1.0:
        raise EntradaInvalida(f"alfa fora de (0,1): {alfa!r}")
    if not 0.0 <= limite_v <= 1.0:
        raise EntradaInvalida(f"limite de V fora de [0,1]: {limite_v!r}")
    for nome, contagens in (("base", base), ("atual", atual)):
        for categoria, valor in contagens.items():
            if valor < 0:
                raise EntradaInvalida(f"contagem negativa em {nome}/{categoria!r}: {valor!r}")

    categorias = tuple(
        sorted(c for c in set(base) | set(atual) if base.get(c, 0) + atual.get(c, 0) > 0)
    )
    total_base = sum(base.get(c, 0) for c in categorias)
    total_atual = sum(atual.get(c, 0) for c in categorias)
    total = total_base + total_atual
    graus = max(0, len(categorias) - 1)

    if graus == 0 or total_base == 0 or total_atual == 0:
        return ResultadoDeriva(
            qui_quadrado=0.0,
            graus=graus,
            p=1.0,
            v_cramer=0.0,
            material=False,
            categorias=categorias,
        )

    estatistica = 0.0
    for categoria in categorias:
        coluna = base.get(categoria, 0) + atual.get(categoria, 0)
        for observado, linha in (
            (base.get(categoria, 0), total_base),
            (atual.get(categoria, 0), total_atual),
        ):
            esperado = linha * coluna / total
            estatistica += (observado - esperado) ** 2 / esperado

    p = _limitar(float(chi2.sf(estatistica, graus)))
    v_cramer = math.sqrt(estatistica / total)
    return ResultadoDeriva(
        qui_quadrado=estatistica,
        graus=graus,
        p=p,
        v_cramer=v_cramer,
        material=p <= alfa and v_cramer >= limite_v,
        categorias=categorias,
    )


def ordem_sorteada(n: int, semente: int, estrato: str) -> list[int]:
    """Return a reproducible shuffled order of ``n`` positions for one stratum.

    Shuffling a whole stratum once and taking a prefix is what makes a smaller
    sample nested inside a larger one: raising the size later keeps every unit
    already drawn, so the audit can grow without discarding work.

    The stratum name is mixed into the seed so two strata never share the same
    permutation, which would correlate what they pick.

    Args:
        n: How many units the stratum has.
        semente: The committed seed for the week.
        estrato: The stratum's name.

    Returns:
        The positions 0..n-1 in drawn order.
    """
    mistura = int.from_bytes(hashlib.sha256(f"{semente}:{estrato}".encode()).digest()[:8], "big")
    return [int(i) for i in np.random.default_rng(mistura).permutation(n)]
