"""The three sampling modes, the ceiling, and the floor that protects one arm.

The modes answer the same question from different directions, so what is tested is
the promise each one makes — a rate of the population, a target margin, the point
where the curve flattens — and not the number that happens to come out today.
"""

import pytest
from hypothesis import given, settings
from hypothesis import strategies as st

from norma.aplicacao.planejar import planejar
from norma.dominio import estatistica
from norma.dominio.configuracao_auditoria import (
    ConfiguracaoAuditoria,
    Custos,
    Elegibilidade,
    RegraDeAmostra,
)
from norma.dominio.erros import EntradaInvalida

TIPOS = ("budget", "invoice", "form", "memo", "letter", "resume")


def politica(**regra: object) -> ConfiguracaoAuditoria:
    """Build a policy with one sampling rule changed, and no floor in the way."""
    base: dict[str, object] = {"piso": 0, "teto": 10_000}
    return ConfiguracaoAuditoria(amostra=RegraDeAmostra(**{**base, **regra}))  # type: ignore[arg-type]


def populacao(por_tipo: int) -> dict[str, int]:
    return dict.fromkeys(TIPOS, por_tipo)


def test_o_modo_percentual_tira_a_fracao_pedida() -> None:
    config = politica(modo="percentual", taxa_por_tipo=dict.fromkeys(TIPOS, 0.20))
    plano = planejar(49, populacao(100), config)
    assert plano.n_amostra == 120


def test_o_modo_margem_entrega_a_margem_alvo() -> None:
    config = politica(modo="margem", margem_alvo=0.05, p_esperado=0.90, nivel=0.95)
    plano = planejar(49, populacao(100), config)
    esperado = estatistica.tamanho_fechado(600, margem=0.05, p=0.90, nivel=0.95)
    assert plano.n_amostra == esperado


def test_uma_margem_mais_apertada_custa_mais_revisao() -> None:
    larga = planejar(49, populacao(100), politica(modo="margem", margem_alvo=0.10))
    apertada = planejar(49, populacao(100), politica(modo="margem", margem_alvo=0.02))
    assert apertada.n_amostra > larga.n_amostra


def test_o_modo_joelho_para_onde_a_curva_deixa_de_pagar() -> None:
    config = politica(modo="joelho", p_esperado=0.90, nivel=0.95, ganho_minimo=0.0005)
    plano = planejar(49, populacao(100), config)
    curva = estatistica.curva_de_joelho(600, p=0.90, nivel=0.95, ganho_minimo=0.0005)
    assert plano.n_amostra == curva.joelho


def test_um_ganho_minimo_maior_para_antes() -> None:
    cedo = planejar(49, populacao(100), politica(modo="joelho", ganho_minimo=0.005))
    tarde = planejar(49, populacao(100), politica(modo="joelho", ganho_minimo=0.00005))
    assert cedo.n_amostra < tarde.n_amostra


def test_o_teto_limita_o_total() -> None:
    config = ConfiguracaoAuditoria(
        amostra=RegraDeAmostra(
            modo="percentual", taxa_por_tipo=dict.fromkeys(TIPOS, 0.90), piso=0, teto=50
        )
    )
    plano = planejar(49, populacao(100), config)
    assert plano.n_amostra == 50


def test_o_piso_levanta_o_total_ate_cobrir_o_braco() -> None:
    config = ConfiguracaoAuditoria(
        amostra=RegraDeAmostra(
            modo="percentual",
            taxa_por_tipo=dict.fromkeys(TIPOS, 0.02),
            piso=30,
            teto=10_000,
        )
    )
    sem_piso = planejar(49, populacao(100), config, populacao_do_braco_com_piso=0)
    com_piso = planejar(49, populacao(100), config, populacao_do_braco_com_piso=300)
    assert com_piso.n_amostra > sem_piso.n_amostra


def test_o_piso_so_vale_para_o_braco_que_ele_protege() -> None:
    config = ConfiguracaoAuditoria(
        amostra=RegraDeAmostra(
            modo="percentual",
            taxa_por_tipo=dict.fromkeys(TIPOS, 0.02),
            piso=30,
            teto=10_000,
        )
    )
    plano = planejar(49, populacao(100), config, populacao_do_braco_com_piso=300)
    esperado_no_braco = plano.n_amostra * 300 / 600
    assert esperado_no_braco >= 30


def test_o_piso_nunca_pede_mais_do_que_existe() -> None:
    config = ConfiguracaoAuditoria(
        amostra=RegraDeAmostra(
            modo="percentual", taxa_por_tipo=dict.fromkeys(TIPOS, 0.10), piso=500, teto=10_000
        )
    )
    plano = planejar(49, populacao(10), config, populacao_do_braco_com_piso=30)
    assert plano.n_amostra <= plano.n_populacao


def test_semana_sem_documentos_auditaveis_e_recusada() -> None:
    with pytest.raises(EntradaInvalida, match="nao tem documentos auditaveis"):
        planejar(49, dict.fromkeys(TIPOS, 0), politica(modo="percentual"))


def test_a_economia_e_o_que_a_amostra_poupa_do_censo() -> None:
    plano = planejar(49, populacao(100), politica(modo="percentual"))
    assert plano.economia == pytest.approx(1 - plano.n_amostra / plano.n_populacao)


def test_as_horas_seguem_o_custo_por_documento() -> None:
    config = ConfiguracaoAuditoria(
        amostra=RegraDeAmostra(modo="percentual", piso=0, teto=10_000),
        custos=Custos(minutos_por_documento=3.0),
    )
    plano = planejar(49, populacao(100), config)
    assert plano.horas_amostra == pytest.approx(plano.n_amostra * 3.0 / 60.0)


def test_o_plano_so_fala_dos_tipos_que_existem_na_semana() -> None:
    plano = planejar(49, {"invoice": 40, "memo": 20}, politica(modo="percentual"))
    assert [linha.tipo for linha in plano.linhas] == ["invoice", "memo"]


# O modo joelho desenha a curva inteira antes de escolher, entao a populacao do
# exemplo fica pequena de proposito: o que se testa e a invariante, nao a velocidade.
@given(
    por_tipo=st.integers(min_value=1, max_value=60),
    modo=st.sampled_from(["percentual", "margem", "joelho"]),
)
@settings(max_examples=30, deadline=None)
def test_a_amostra_nunca_passa_da_populacao(por_tipo: int, modo: str) -> None:
    plano = planejar(49, populacao(por_tipo), politica(modo=modo))
    assert 1 <= plano.n_amostra <= plano.n_populacao


@given(
    por_tipo=st.integers(min_value=1, max_value=60),
    modo=st.sampled_from(["percentual", "margem", "joelho"]),
)
@settings(max_examples=30, deadline=None)
def test_nenhum_estrato_e_sorteado_alem_do_que_tem(por_tipo: int, modo: str) -> None:
    plano = planejar(49, populacao(por_tipo), politica(modo=modo))
    assert all(linha.n_amostra <= linha.n_populacao for linha in plano.linhas)


@given(por_tipo=st.integers(min_value=1, max_value=400))
@settings(max_examples=30, deadline=None)
def test_a_economia_fica_entre_zero_e_um(por_tipo: int) -> None:
    plano = planejar(49, populacao(por_tipo), politica(modo="margem"))
    assert 0.0 <= plano.economia < 1.0


# Regressao: o modo percentual tira a media das taxas e reparte proporcional a populacao,
# entao a taxa configurada para um tipo nao vale para aquele tipo.
def test_a_taxa_por_tipo_vale_por_tipo() -> None:
    config = politica(
        modo="percentual",
        taxa_por_tipo={**dict.fromkeys(TIPOS, 0.0), "invoice": 1.0},
    )
    plano = planejar(49, populacao(100), config)
    do_invoice = next(linha for linha in plano.linhas if linha.tipo == "invoice")
    assert do_invoice.n_amostra == 100


# Regressao: minimo_por_tipo nao e lido em lugar nenhum; o reparte garante uma unidade por
# estrato, nao o minimo que a politica pediu.
def test_o_minimo_por_tipo_e_respeitado() -> None:
    config = politica(
        modo="percentual",
        taxa_por_tipo=dict.fromkeys(TIPOS, 0.01),
        minimo_por_tipo=5,
    )
    plano = planejar(49, populacao(20), config)
    assert all(linha.n_amostra >= 5 for linha in plano.linhas)


def test_o_piso_nao_vale_quando_o_braco_sai_da_elegibilidade() -> None:
    """A floor over an arm nobody can draw from measured a population that did not exist."""
    populacao = {"budget": 40, "invoice": 40, "form": 40}
    regra = RegraDeAmostra(modo="margem", piso=30, braco_do_piso="aceito_auto")

    com_braco = planejar(
        49,
        populacao,
        ConfiguracaoAuditoria(amostra=regra, elegibilidade=Elegibilidade(bracos=["aceito_auto"])),
        populacao_do_braco_com_piso=100,
    )
    sem_braco = planejar(
        49,
        populacao,
        ConfiguracaoAuditoria(amostra=regra, elegibilidade=Elegibilidade(bracos=["recusado_auto"])),
        populacao_do_braco_com_piso=100,
    )

    # Sem o braco na elegibilidade, o piso nao pode puxar a amostra para cima.
    assert sem_braco.n_amostra <= com_braco.n_amostra
