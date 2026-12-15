"""The statistical layer, checked against a reference implementation wherever one exists.

Where statsmodels or scipy already own a formula, the test compares against them instead
of restating the algebra, which would only prove the test and the code share a typo. The
numbers that came out of a design decision — 95 reviews, the knee at 78 — are pinned as
literals, because that is the point of having decided them.
"""

import math

import pytest
from hypothesis import given
from hypothesis import strategies as st
from scipy.stats import chi2_contingency
from statsmodels.stats.multitest import multipletests
from statsmodels.stats.proportion import proportion_confint

from norma.dominio.erros import AmostraInsuficiente, EntradaInvalida
from norma.dominio.estatistica import (
    benjamini_hochberg,
    classificar_contra_teto,
    classificar_status,
    contra_meta,
    curva_de_joelho,
    estimar,
    fpc,
    planejar_amostra,
    qui_quadrado_com_cramer,
    tamanho_fechado,
    wilson,
)
from norma.dominio.medidas import Estimativa, Intervalo, UnidadeAmostrada


def _unidades(
    acertos: int,
    n: int,
    estrato: str = "invoice",
    peso: float = 1.0,
    n_populacao: int | None = None,
) -> list[UnidadeAmostrada]:
    """Build a one-stratum sample with a given number of successes."""
    n_populacao = n if n_populacao is None else n_populacao
    return [
        UnidadeAmostrada(
            estrato=estrato,
            peso=peso,
            fpc=fpc(n_populacao, n),
            n_populacao_estrato=n_populacao,
            n_amostra_estrato=n,
            indicadores={"unidade": 1.0, "acerto": 1.0 if i < acertos else 0.0},
        )
        for i in range(n)
    ]


# ---------------------------------------------------------------- wilson


@pytest.mark.parametrize(
    ("acertos", "n"),
    [(0, 30), (1, 30), (29, 29), (17, 95), (86, 95), (95, 95), (50, 100)],
)
def test_wilson_bate_com_statsmodels(acertos: int, n: int) -> None:
    """The interval matches proportion_confint(method='wilson') to machine precision."""
    esperado = proportion_confint(acertos, n, alpha=0.05, method="wilson")
    obtido = wilson(acertos, n)
    assert obtido.inferior == pytest.approx(esperado[0], abs=1e-12)
    assert obtido.superior == pytest.approx(esperado[1], abs=1e-12)
    assert obtido.nivel == 0.95


def test_wilson_nao_colapsa_em_acerto_total() -> None:
    """At 29 out of 29 the interval still has width, which is why Wald is not used."""
    intervalo = wilson(29, 29)
    assert intervalo.superior - intervalo.inferior > 0.0
    assert intervalo.inferior < 1.0
    assert intervalo.superior == 1.0


def test_wilson_com_zero_acertos_tem_teto_acima_de_zero() -> None:
    """At 0 out of 30 the ceiling is informative instead of being pinned at zero."""
    intervalo = wilson(0, 30)
    assert intervalo.inferior == pytest.approx(0.0, abs=1e-12)
    assert intervalo.superior > 0.0


def test_wilson_sem_unidade_recusa() -> None:
    """An empty stratum has no proportion to report."""
    with pytest.raises(AmostraInsuficiente):
        wilson(0, 0)


# ---------------------------------------------------------------- tamanho e curva


def test_tamanho_fechado_na_populacao_da_semana() -> None:
    """300 documents, 5pp and 95% give the 95 reviews the plan was built on."""
    assert tamanho_fechado(300) == 95


def test_tamanho_fechado_satura_em_populacao_grande() -> None:
    """The closed form stops growing: 100k documents still ask for 139 reviews."""
    assert tamanho_fechado(100_000) == 139


def test_tamanho_fechado_nunca_passa_da_populacao() -> None:
    """A tiny population is a census, not an impossible draw."""
    assert tamanho_fechado(5) == 5
    assert tamanho_fechado(20) == 18


def test_curva_de_joelho_acha_o_joelho_em_78() -> None:
    """Below 78 reviews each extra document still buys more than 0.05pp of margin."""
    curva = curva_de_joelho(300)
    assert curva.joelho == 78
    assert curva.ganhos[curva.joelho - 1] < curva.ganho_minimo
    assert curva.ganhos[curva.joelho - 2] >= curva.ganho_minimo
    assert curva.margem_no_joelho == pytest.approx(curva.margens[77])


def test_curva_de_joelho_tem_margem_decrescente() -> None:
    """More reviews never buy a worse margin."""
    curva = curva_de_joelho(200)
    assert all(a >= b for a, b in zip(curva.margens, curva.margens[1:], strict=False))


# ---------------------------------------------------------------- fpc


@pytest.mark.parametrize(
    ("n_populacao", "n_amostra", "esperado"),
    [(300, 95, math.sqrt(205 / 299)), (300, 300, 0.0), (300, 400, 0.0), (1, 1, 0.0), (0, 0, 1.0)],
)
def test_fpc(n_populacao: int, n_amostra: int, esperado: float) -> None:
    """The correction is on the margin scale, zero at a census."""
    assert fpc(n_populacao, n_amostra) == pytest.approx(esperado)


# ---------------------------------------------------------------- plano


def test_planejar_amostra_reparte_proporcionalmente() -> None:
    """The allocation follows the volume of each type and closes on the total."""
    populacao = {"invoice": 150, "form": 90, "letter": 60}
    plano = planejar_amostra(populacao)

    assert plano.n_populacao == 300
    assert plano.n_amostra == 95
    assert sum(linha.n_amostra for linha in plano.alocacoes) == 95
    por_tipo = {linha.tipo: linha.n_amostra for linha in plano.alocacoes}
    assert por_tipo["invoice"] > por_tipo["form"] > por_tipo["letter"]
    for linha in plano.alocacoes:
        assert linha.peso == pytest.approx(linha.n_populacao / linha.n_amostra)
        assert linha.fpc == pytest.approx(fpc(linha.n_populacao, linha.n_amostra))


def test_planejar_amostra_nunca_zera_um_tipo_presente() -> None:
    """A rare type keeps at least one review, so it never leaves the panel silently."""
    plano = planejar_amostra({"invoice": 295, "memo": 2, "resume": 3})
    por_tipo = {linha.tipo: linha.n_amostra for linha in plano.alocacoes}
    assert por_tipo["memo"] >= 1
    assert por_tipo["resume"] >= 1
    assert plano.n_amostra == 95


def test_planejar_amostra_sobe_o_total_pelo_piso_do_braco() -> None:
    """When the auto-accepted arm is small the total grows until it holds 30 reviews."""
    populacao = {"invoice": 150, "form": 90, "letter": 60}
    plano = planejar_amostra(populacao, populacao_do_braco_com_piso=60)

    assert plano.braco_com_piso == "aceito_auto"
    assert plano.n_amostra == 150
    assert plano.n_amostra * 60 / 300 >= plano.piso_do_braco


def test_planejar_amostra_nao_mexe_no_total_quando_o_braco_e_grande() -> None:
    """A dominant arm already clears the floor, so the closed-form size stands."""
    plano = planejar_amostra({"invoice": 150, "form": 150}, populacao_do_braco_com_piso=280)
    assert plano.n_amostra == 95


def test_planejar_amostra_recusa_tipo_desconhecido() -> None:
    """A label outside the configured list is an input error, not a new stratum."""
    with pytest.raises(EntradaInvalida):
        planejar_amostra({"nota_fiscal": 10})


# ---------------------------------------------------------------- estimar


def test_estimar_com_pesos_um_reproduz_a_proporcao_simples() -> None:
    """With every weight at 1 the ratio estimator is the plain proportion."""
    estimativa = estimar(_unidades(acertos=86, n=95), "precisao", "acerto")

    assert estimativa.valor == pytest.approx(86 / 95)
    assert estimativa.n_amostra == 95
    assert estimativa.condicional is False
    assert estimativa.quantidade == "precisao"


def test_estimar_reconhece_quantidade_condicional() -> None:
    """A rate whose base is not the unit is flagged as conditional, and never 'precision'."""
    unidades = [
        UnidadeAmostrada(
            estrato="invoice",
            peso=1.0,
            fpc=fpc(40, 20),
            n_populacao_estrato=40,
            n_amostra_estrato=20,
            indicadores={
                "unidade": 1.0,
                "aceito_auto": 1.0 if i < 12 else 0.0,
                "errado": 1.0 if i < 3 else 0.0,
            },
        )
        for i in range(20)
    ]
    estimativa = estimar(unidades, "escape", "errado", denominador="aceito_auto")

    assert estimativa.valor == pytest.approx(3 / 12)
    assert estimativa.condicional is True
    assert estimativa.n_amostra == 12


def test_estimar_aplica_peso_e_fpc_no_erro_padrao() -> None:
    """In one stratum the delta variance collapses to fpc * s / sqrt(n), the hand formula."""
    n, n_populacao, acertos = 95, 300, 86
    unidades = _unidades(acertos, n, peso=n_populacao / n, n_populacao=n_populacao)
    estimativa = estimar(unidades, "precisao", "acerto")

    media = acertos / n
    s2 = (acertos * (1 - media) ** 2 + (n - acertos) * media**2) / (n - 1)
    esperado = fpc(n_populacao, n) * math.sqrt(s2 / n)

    assert estimativa.valor == pytest.approx(media)
    assert estimativa.erro_padrao == pytest.approx(esperado)
    assert estimativa.n_populacao == n_populacao


def test_estimar_pondera_entre_estratos() -> None:
    """Two strata of equal sample but different volume do not get equal say."""
    unidades = _unidades(10, 10, estrato="invoice", peso=9.0, n_populacao=90) + _unidades(
        0, 10, estrato="memo", peso=1.0, n_populacao=10
    )
    estimativa = estimar(unidades, "precisao", "acerto")
    assert estimativa.valor == pytest.approx(0.9)


def test_estimar_mantem_o_intervalo_coerente_com_o_ponto() -> None:
    """The interval brackets the estimate and stays inside the unit interval."""
    estimativa = estimar(_unidades(86, 95, peso=300 / 95, n_populacao=300), "precisao", "acerto")
    intervalo = estimativa.intervalo
    assert 0.0 <= intervalo.inferior <= estimativa.valor <= intervalo.superior <= 1.0


def test_estimar_sem_unidades_recusa() -> None:
    """No reviews means no number, not a zero."""
    with pytest.raises(AmostraInsuficiente):
        estimar([], "precisao", "acerto")


def test_estimar_com_denominador_zerado_recusa() -> None:
    """An empty base is an absent quantity, never a rate of zero."""
    unidades = [
        UnidadeAmostrada(
            estrato="invoice",
            peso=1.0,
            fpc=1.0,
            n_populacao_estrato=10,
            n_amostra_estrato=2,
            indicadores={"unidade": 1.0, "aceito_auto": 0.0, "errado": 0.0},
        )
        for _ in range(2)
    ]
    with pytest.raises(AmostraInsuficiente):
        estimar(unidades, "escape", "errado", denominador="aceito_auto")


def test_estimar_com_indicador_ausente_recusa() -> None:
    """A missing indicator is a wiring bug and has to surface as one."""
    with pytest.raises(EntradaInvalida):
        estimar(_unidades(5, 10), "escape", "nao_existe")


# ---------------------------------------------------------------- multiplicidade


@pytest.mark.parametrize(
    "brutos",
    [
        [0.001, 0.008, 0.039, 0.041, 0.042, 0.06, 0.074, 0.205, 0.212, 0.216],
        [0.01, 0.02, 0.03, 0.04],
        [0.5],
        [0.9, 0.9, 0.9],
        [0.0, 1.0, 0.03],
    ],
)
def test_benjamini_hochberg_bate_com_statsmodels(brutos: list[float]) -> None:
    """The adjusted values match multipletests(method='fdr_bh')."""
    chaves = [f"teste_{i}" for i in range(len(brutos))]
    esperado = multipletests(brutos, alpha=0.05, method="fdr_bh")[1]
    obtido = benjamini_hochberg(dict(zip(chaves, brutos, strict=True)), alfa=0.05)

    assert list(obtido) == chaves
    for chave, valor in zip(chaves, esperado, strict=True):
        assert obtido[chave] == pytest.approx(valor, abs=1e-12)


def test_benjamini_hochberg_vazio() -> None:
    """A week with nothing to test adjusts nothing."""
    assert benjamini_hochberg({}, alfa=0.05) == {}


def test_benjamini_hochberg_recusa_p_invalido() -> None:
    """A p-value outside [0,1] is a bug upstream, not something to adjust."""
    with pytest.raises(EntradaInvalida):
        benjamini_hochberg({"a": 1.5}, alfa=0.05)


# ---------------------------------------------------------------- meta e status


def test_contra_meta_e_unilateral_para_baixo() -> None:
    """Being above the goal is never evidence against it."""
    acima = estimar(_unidades(90, 95, peso=300 / 95, n_populacao=300), "precisao", "acerto")
    abaixo = estimar(_unidades(70, 95, peso=300 / 95, n_populacao=300), "precisao", "acerto")

    assert contra_meta(acima, meta=0.9, alfa=0.05) > 0.5
    assert contra_meta(abaixo, meta=0.9, alfa=0.05) < 0.01


def test_classificar_status_ok_quando_o_intervalo_inteiro_passa_da_meta() -> None:
    """Green needs the unlucky end of the interval to clear the goal too."""
    estimativa = estimar(_unidades(95, 95, peso=300 / 95, n_populacao=300), "precisao", "acerto")
    assert estimativa.intervalo.inferior >= 0.8
    assert classificar_status(estimativa, meta=0.8, p_ajustado=1.0, alfa=0.05) == "ok"


def test_classificar_status_alerta_quando_o_teste_rejeita() -> None:
    """Red is the adjusted test rejecting, not the point estimate looking low."""
    estimativa = estimar(_unidades(70, 95, peso=300 / 95, n_populacao=300), "precisao", "acerto")
    assert classificar_status(estimativa, meta=0.9, p_ajustado=0.001, alfa=0.05) == "alerta"


def test_classificar_status_atencao_no_meio() -> None:
    """Amber is the honest answer when the data neither clears nor convicts."""
    estimativa = estimar(_unidades(84, 95, peso=300 / 95, n_populacao=300), "precisao", "acerto")
    assert estimativa.intervalo.inferior < 0.9
    assert classificar_status(estimativa, meta=0.9, p_ajustado=0.4, alfa=0.05) == "atencao"


def test_classificar_status_recusa_alfa_invalido() -> None:
    """A level outside (0,1) would make every status meaningless."""
    estimativa = estimar(_unidades(80, 95), "precisao", "acerto")
    with pytest.raises(EntradaInvalida):
        classificar_status(estimativa, meta=0.9, p_ajustado=0.4, alfa=0.0)


# ---------------------------------------------------------------- deriva


def test_qui_quadrado_bate_com_scipy() -> None:
    """The statistic, the degrees of freedom and the p-value match chi2_contingency."""
    base = {"invoice": 120, "form": 80, "letter": 60, "memo": 40}
    atual = {"invoice": 60, "form": 100, "letter": 90, "memo": 50}
    resultado = qui_quadrado_com_cramer(base, atual, limite_v=0.1, alfa=0.05)

    categorias = sorted(base)
    tabela = [[base[c] for c in categorias], [atual[c] for c in categorias]]
    esperado = chi2_contingency(tabela, correction=False)

    assert resultado.qui_quadrado == pytest.approx(float(esperado[0]))
    assert resultado.p == pytest.approx(float(esperado[1]))
    assert resultado.graus == 3
    assert resultado.v_cramer == pytest.approx(math.sqrt(float(esperado[0]) / 600))
    assert resultado.material is True


def test_deriva_significante_mas_pequena_nao_e_material() -> None:
    """With enough documents a one-point shift rejects; the effect size holds the alert."""
    base = {"invoice": 50_000, "form": 50_000}
    atual = {"invoice": 50_600, "form": 49_400}
    resultado = qui_quadrado_com_cramer(base, atual, limite_v=0.1, alfa=0.05)

    assert resultado.p < 0.05
    assert resultado.v_cramer < 0.1
    assert resultado.material is False


def test_deriva_sem_semana_base() -> None:
    """Nothing to compare against is not drift."""
    resultado = qui_quadrado_com_cramer({}, {"invoice": 10}, limite_v=0.1, alfa=0.05)
    assert resultado.qui_quadrado == 0.0
    assert resultado.p == 1.0
    assert resultado.material is False


# ---------------------------------------------------------------- propriedades


@given(
    n=st.integers(min_value=1, max_value=2_000),
    fracao=st.floats(min_value=0.0, max_value=1.0),
    nivel=st.sampled_from([0.8, 0.9, 0.95, 0.99]),
)
def test_propriedade_wilson_fica_em_zero_um_e_contem_a_proporcao(
    n: int, fracao: float, nivel: float
) -> None:
    """Whatever the count, the interval stays in [0,1] and brackets the observed share."""
    acertos = round(fracao * n)
    intervalo = wilson(acertos, n, nivel)
    proporcao = acertos / n

    assert 0.0 <= intervalo.inferior <= intervalo.superior <= 1.0
    assert intervalo.inferior <= proporcao + 1e-12
    assert proporcao <= intervalo.superior + 1e-12


@given(
    n=st.integers(min_value=2, max_value=300),
    acertos_frac=st.floats(min_value=0.0, max_value=1.0),
    n_populacao=st.integers(min_value=300, max_value=5_000),
)
def test_propriedade_estimar_fica_em_zero_um_e_contem_o_ponto(
    n: int, acertos_frac: float, n_populacao: int
) -> None:
    """The ratio interval never leaves [0,1] and never excludes its own estimate."""
    acertos = round(acertos_frac * n)
    estimativa = estimar(
        _unidades(acertos, n, peso=n_populacao / n, n_populacao=n_populacao),
        "precisao",
        "acerto",
    )
    intervalo = estimativa.intervalo

    assert 0.0 <= intervalo.inferior <= intervalo.superior <= 1.0
    assert intervalo.inferior <= estimativa.valor + 1e-12
    assert estimativa.valor <= intervalo.superior + 1e-12


@given(
    n_populacao=st.integers(min_value=2, max_value=50_000),
    margem=st.floats(min_value=0.01, max_value=0.2),
)
def test_propriedade_tamanho_fechado_entrega_a_margem_pedida(
    n_populacao: int, margem: float
) -> None:
    """The size that was solved for a margin really delivers it.

    The closed form corrects by ``(N - n) / N`` and the margin by ``(N - n) / (N - 1)``,
    the two textbook spellings of the same correction, so the delivered margin may sit a
    factor of ``sqrt(N / (N - 1))`` above the target. The bound is written out rather than
    hidden in a loose tolerance.
    """
    from norma.dominio.estatistica import margem_para_tamanho

    n = tamanho_fechado(n_populacao, margem)
    folga = math.sqrt(n_populacao / (n_populacao - 1))
    assert 1 <= n <= n_populacao
    assert margem_para_tamanho(n, n_populacao) <= margem * folga + 1e-9


def _com_intervalo(inferior: float, superior: float) -> Estimativa:
    """Build the only part of an estimate the ceiling rule reads."""
    return Estimativa(
        quantidade="taxa_escape",
        estrato=None,
        valor=(inferior + superior) / 2,
        erro_padrao=0.01,
        intervalo=Intervalo(inferior=inferior, superior=superior, nivel=0.95),
        n_amostra=30,
        n_populacao=300,
        condicional=True,
    )


def test_o_teto_le_o_intervalo_pelas_duas_pontas() -> None:
    """A rate held below a ceiling runs the opposite way from precision."""
    # Verde so quando ate a ponta azarada fica sob o teto.
    assert classificar_contra_teto(_com_intervalo(0.01, 0.04), 0.05) == "ok"
    # Vermelho so quando nem a ponta sortuda alcanca o teto.
    assert classificar_contra_teto(_com_intervalo(0.28, 0.67), 0.10) == "alerta"
    # Entre as duas o painel diz que nao sabe, em vez de escolher um lado.
    assert classificar_contra_teto(_com_intervalo(0.0, 0.068), 0.05) == "atencao"


def test_teto_fora_de_zero_a_um_e_recusado() -> None:
    with pytest.raises(EntradaInvalida):
        classificar_contra_teto(_com_intervalo(0.1, 0.2), 1.5)
