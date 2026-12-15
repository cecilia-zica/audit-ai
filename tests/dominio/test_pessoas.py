"""The role decides what opens, and the round-robin decides who reviews what.

Both rules are load-bearing for the measurement, not for convenience: an analyst
who sees the AI's score stops reviewing blind, and a slice dealt by block gives one
person all the easy types.
"""

from hypothesis import given
from hypothesis import strategies as st

from norma.dominio.pessoas import (
    ABAS_POR_PAPEL,
    REVISORES,
    TITULO_DA_ABA,
    Pessoa,
    pessoa,
    responsavel_por,
)


def test_o_analista_nao_abre_as_metricas_da_ia() -> None:
    analista = Pessoa(id="x", nome="X", papel="analista")
    assert not analista.pode("metricas")


def test_o_analista_nao_abre_a_politica() -> None:
    analista = Pessoa(id="x", nome="X", papel="analista")
    assert not analista.pode("admin")


def test_o_analista_abre_a_propria_fila_e_o_proprio_trabalho() -> None:
    analista = Pessoa(id="x", nome="X", papel="analista")
    assert analista.abas == ("fila", "trabalho")


def test_o_auditor_le_sem_mudar_a_politica() -> None:
    auditor = Pessoa(id="x", nome="X", papel="auditor")
    assert auditor.pode("metricas") and not auditor.pode("admin")


def test_toda_aba_de_todo_papel_tem_titulo() -> None:
    abas = {aba for abas_do_papel in ABAS_POR_PAPEL.values() for aba in abas_do_papel}
    assert abas <= set(TITULO_DA_ABA)


def test_a_pessoa_na_tela_leva_o_titulo_de_cada_aba() -> None:
    na_tela = Pessoa(id="x", nome="X", papel="gestor").na_tela()
    assert set(na_tela.titulos) == set(na_tela.abas)


def test_quem_nao_existe_nao_vira_pessoa() -> None:
    assert pessoa("ninguem") is None


def test_a_ia_nao_recebe_fatia_da_fila() -> None:
    assert all(not revisor.maquina for revisor in REVISORES)


def test_o_auditor_nao_recebe_fatia_da_fila() -> None:
    assert all(revisor.papel != "auditor" for revisor in REVISORES)


@given(st.integers(min_value=0, max_value=10_000))
def test_o_rodizio_so_devolve_revisor(ordem: int) -> None:
    assert responsavel_por(ordem) in {revisor.id for revisor in REVISORES}


@given(st.integers(min_value=1, max_value=500))
def test_o_rodizio_reparte_de_forma_equilibrada(n: int) -> None:
    fatias = [responsavel_por(ordem) for ordem in range(n)]
    contagem = [fatias.count(revisor.id) for revisor in REVISORES]
    assert max(contagem) - min(contagem) <= 1


@given(st.integers(min_value=1, max_value=500))
def test_as_fatias_sao_disjuntas_e_cobrem_a_amostra(n: int) -> None:
    fatias: dict[str, set[int]] = {revisor.id: set() for revisor in REVISORES}
    for ordem in range(n):
        fatias[responsavel_por(ordem)].add(ordem)

    uniao: set[int] = set()
    for posicoes in fatias.values():
        assert not uniao & posicoes
        uniao |= posicoes
    assert uniao == set(range(n))
