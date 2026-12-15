"""The standard error has to show the uncertainty that is really there.

A stratum with a single reviewed unit used to be dropped in silence, and the panel
then claimed absolute certainty over a handful of reviews. The remedy is to collapse
the lone units into one combined stratum. These tests hold that remedy to the rule
behind it: when the reviews disagree, the standard error is not zero.
"""

from norma.dominio import estatistica
from norma.dominio.medidas import UnidadeAmostrada


def unidade(
    estrato: str, acertou: bool, n_populacao: int = 100, n_amostra: int = 4
) -> UnidadeAmostrada:
    """One reviewed unit of a stratum sampled ``n_amostra`` out of ``n_populacao``."""
    return UnidadeAmostrada(
        estrato=estrato,
        peso=n_populacao / n_amostra,
        fpc=estatistica.fpc(n_populacao, n_amostra),
        n_populacao_estrato=n_populacao,
        n_amostra_estrato=n_amostra,
        indicadores={"unidade": 1.0, "acerto": float(acertou), "errado": float(not acertou)},
    )


def test_estrato_que_discorda_tem_erro_padrao() -> None:
    unidades = [unidade("invoice", True), unidade("invoice", False)]
    assert estatistica.estimar(unidades, "precisao", "acerto").erro_padrao > 0.0


def test_dois_estratos_de_uma_unidade_so_nao_somem() -> None:
    unidades = [unidade("invoice", True, n_amostra=1), unidade("memo", False, n_amostra=1)]
    assert estatistica.estimar(unidades, "precisao", "acerto").erro_padrao > 0.0


def test_censo_de_verdade_nao_tem_erro_de_amostragem() -> None:
    unidades = [
        unidade("invoice", True, n_populacao=2, n_amostra=2),
        unidade("invoice", False, n_populacao=2, n_amostra=2),
    ]
    assert estatistica.estimar(unidades, "precisao", "acerto").erro_padrao == 0.0


# Regressao: o estrato de uma unidade so e colapsado quando ha dois ou mais. Sobrando um, ele
# continua sendo descartado em silencio: a estimativa vira 0,5 com erro padrao zero, e o p
# contra a meta sai 0,0 — certeza absoluta em 4 revisoes.
def test_a_unidade_sozinha_que_discorda_entra_na_variancia() -> None:
    unidades = [
        unidade("invoice", True),
        unidade("invoice", True),
        unidade("invoice", True),
        unidade("memo", False, n_amostra=1),
    ]
    assert estatistica.estimar(unidades, "precisao", "acerto").erro_padrao > 0.0


# Regressao: o estrato colapsado usa o fpc da primeira unidade. Se ela vier de um estrato
# censitario, o fpc 0 zera tambem a variancia da unidade esparsa.
def test_o_estrato_colapsado_nao_herda_o_fpc_de_um_censo() -> None:
    unidades = [
        unidade("censo", True, n_populacao=3, n_amostra=3),
        unidade("esparso", False, n_populacao=100, n_amostra=1),
    ]
    assert estatistica.estimar(unidades, "precisao", "acerto").erro_padrao > 0.0


# Regressao: com erro padrao zero, contra_meta devolve 0,0 e o painel declara alerta sem
# incerteza nenhuma sobre 4 revisoes.
def test_sem_erro_padrao_o_p_contra_a_meta_nao_e_certeza() -> None:
    unidades = [
        unidade("invoice", True),
        unidade("invoice", True),
        unidade("invoice", True),
        unidade("memo", False, n_amostra=1),
    ]
    estimativa = estatistica.estimar(unidades, "precisao", "acerto")
    assert estatistica.contra_meta(estimativa, 0.90, 0.05) > 0.0
