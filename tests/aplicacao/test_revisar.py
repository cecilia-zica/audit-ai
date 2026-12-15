"""The blind queue, and the slice each reviewer owns.

Two rules are measured here. The queue carries nothing the AI produced, because a
reviewer who has seen the prediction is no longer measuring it. And a reviewer gets
their own slice, because two people answering the same document would destroy the
double review that measures reviewer error.
"""

from collections.abc import Callable

import pytest
from hypothesis import HealthCheck, given, settings
from hypothesis import strategies as st

from norma.adaptadores import configuracao
from norma.aplicacao import revisar, sortear
from norma.dominio.erros import ForaDoEscopo, JaRevisado, NaoEncontrado
from norma.dominio.pessoas import REVISORES

TIPOS = ("budget", "invoice", "form", "memo", "letter", "resume")

CAMPOS_DA_IA = {"saida", "decisao", "confianca", "previsao_sombra", "tipo", "braco"}


@pytest.fixture
def semana_sorteada(mart: Callable[..., None]) -> None:
    """Draw a week of 24 documents, so every reviewer has a slice of it."""
    mart(
        (f"D{i:03d}", TIPOS[i % len(TIPOS)], "aceito_auto" if i % 3 else "revisao_humana")
        for i in range(24)
    )
    sortear.sortear_lote(49, configuracao.ler(), semente=11)


def test_a_fila_respeita_o_responsavel(semana_sorteada: None) -> None:
    da_pessoa = revisar.listar_fila(49, limite=100, responsavel="ezequiel")
    do_outro = revisar.listar_fila(49, limite=100, responsavel="simone")
    assert {item.amostra_id for item in da_pessoa}.isdisjoint(
        {item.amostra_id for item in do_outro}
    )


def test_as_fatias_juntas_sao_a_fila_inteira(semana_sorteada: None) -> None:
    inteira = {item.amostra_id for item in revisar.listar_fila(49, limite=100)}
    fatias: set[int] = set()
    for revisor in REVISORES:
        fatias |= {
            item.amostra_id for item in revisar.listar_fila(49, limite=100, responsavel=revisor.id)
        }
    assert fatias == inteira


def test_o_total_da_fila_e_o_da_propria_fatia(semana_sorteada: None) -> None:
    da_pessoa = revisar.listar_fila(49, limite=100, responsavel="ezequiel")
    assert da_pessoa[0].total == len(da_pessoa)


# Regressao: posicao vem da ordem global do sorteio, nao da fatia. Quem tem 12 documentos ve
# 'documento 24 de 12'.
def test_a_posicao_nunca_passa_do_total_da_fatia(semana_sorteada: None) -> None:
    da_pessoa = revisar.listar_fila(49, limite=100, responsavel="ezequiel")
    assert max(item.posicao for item in da_pessoa) <= da_pessoa[0].total


def test_quem_nao_tem_fatia_recebe_fila_vazia(semana_sorteada: None) -> None:
    assert revisar.listar_fila(49, limite=100, responsavel="alessandra") == []


def test_a_fila_esquece_o_que_ja_foi_respondido(semana_sorteada: None) -> None:
    antes = revisar.listar_fila(49, limite=100, responsavel="simone")
    revisar.registrar_revisao(antes[0].amostra_id, "budget", autor="simone")
    depois = revisar.listar_fila(49, limite=100, responsavel="simone")
    assert antes[0].amostra_id not in {item.amostra_id for item in depois}


def test_a_fila_sai_na_ordem_do_sorteio(semana_sorteada: None) -> None:
    posicoes = [item.posicao for item in revisar.listar_fila(49, limite=100)]
    assert posicoes == sorted(posicoes)


@given(
    limite=st.integers(min_value=1, max_value=60),
    responsavel=st.sampled_from(["", "simone", "ezequiel", "alessandra"]),
)
@settings(max_examples=25, suppress_health_check=[HealthCheck.function_scoped_fixture])
def test_a_fila_nunca_devolve_nada_da_ia(
    semana_sorteada: None, limite: int, responsavel: str
) -> None:
    for item in revisar.listar_fila(49, limite=limite, responsavel=responsavel):
        assert not CAMPOS_DA_IA & set(item.__slots__)


@given(limite=st.integers(min_value=1, max_value=60))
@settings(max_examples=25, suppress_health_check=[HealthCheck.function_scoped_fixture])
def test_a_fila_nunca_entrega_mais_que_o_limite(semana_sorteada: None, limite: int) -> None:
    assert len(revisar.listar_fila(49, limite=limite)) <= limite


def test_responder_duas_vezes_e_recusado(semana_sorteada: None) -> None:
    amostra_id = revisar.listar_fila(49, limite=1, responsavel="simone")[0].amostra_id
    revisar.registrar_revisao(amostra_id, "budget", autor="simone")
    with pytest.raises(JaRevisado):
        revisar.registrar_revisao(amostra_id, "invoice", autor="simone")


def test_responder_amostra_que_nao_existe_e_recusado(semana_sorteada: None) -> None:
    with pytest.raises(NaoEncontrado):
        revisar.registrar_revisao(999_999, "budget")


def test_meu_trabalho_conta_so_a_propria_fatia(semana_sorteada: None) -> None:
    minha = len(revisar.listar_fila(49, limite=100, responsavel="ezequiel"))
    trabalho = revisar.meu_trabalho(49, "ezequiel", minutos_por_documento=1.5)
    assert trabalho.atribuidos == minha


def test_meu_trabalho_anda_quando_a_pessoa_responde(semana_sorteada: None) -> None:
    amostra_id = revisar.listar_fila(49, limite=1, responsavel="ezequiel")[0].amostra_id
    revisar.registrar_revisao(amostra_id, "budget", autor="ezequiel")
    trabalho = revisar.meu_trabalho(49, "ezequiel", minutos_por_documento=1.5)
    assert trabalho.revisados == 1


def test_meu_trabalho_nao_conta_a_resposta_do_outro(semana_sorteada: None) -> None:
    amostra_id = revisar.listar_fila(49, limite=1, responsavel="simone")[0].amostra_id
    revisar.registrar_revisao(amostra_id, "budget", autor="simone")
    trabalho = revisar.meu_trabalho(49, "ezequiel", minutos_por_documento=1.5)
    assert trabalho.revisados == 0


def test_o_que_falta_fecha_com_o_que_foi_atribuido(semana_sorteada: None) -> None:
    amostra_id = revisar.listar_fila(49, limite=1, responsavel="ezequiel")[0].amostra_id
    revisar.registrar_revisao(amostra_id, "budget", autor="ezequiel")
    trabalho = revisar.meu_trabalho(49, "ezequiel", minutos_por_documento=1.5)
    assert trabalho.restantes == trabalho.atribuidos - trabalho.revisados


def test_as_horas_restantes_seguem_o_custo_por_documento(semana_sorteada: None) -> None:
    trabalho = revisar.meu_trabalho(49, "ezequiel", minutos_por_documento=3.0)
    assert trabalho.horas_restantes == pytest.approx(trabalho.restantes * 3.0 / 60.0)


def test_quem_nao_tem_fatia_nao_tem_progresso(semana_sorteada: None) -> None:
    trabalho = revisar.meu_trabalho(49, "alessandra", minutos_por_documento=1.5)
    assert trabalho.atribuidos == 0 and trabalho.progresso == 0.0


def test_meu_trabalho_nao_fala_da_ia(semana_sorteada: None) -> None:
    trabalho = revisar.meu_trabalho(49, "ezequiel", minutos_por_documento=1.5)
    assert not CAMPOS_DA_IA & set(trabalho.__slots__)


def test_responder_o_documento_de_outro_e_recusado(semana_sorteada: None) -> None:
    """The slice is a rule of the measurement, not an arrangement of the screen."""
    do_ezequiel = revisar.listar_fila(49, limite=1, responsavel="ezequiel")[0].amostra_id
    with pytest.raises(ForaDoEscopo):
        revisar.registrar_revisao(do_ezequiel, "budget", autor="simone")

    # E segue respondivel por quem recebeu, sem efeito colateral da recusa.
    revelacao = revisar.registrar_revisao(do_ezequiel, "budget", autor="ezequiel")
    assert revelacao.saida
