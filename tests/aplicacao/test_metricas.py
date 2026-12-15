"""The four named quantities, and the matrix behind them.

What is tested is the naming as much as the arithmetic: precision is unconditional
and counts every reviewed document, while escape, false discovery of referral and
wrongful refusal are read inside one arm each and never over the whole week.
"""

from collections.abc import Callable

import pytest
from hypothesis import HealthCheck, given, settings
from hypothesis import strategies as st
from sqlalchemy import text

from norma.aplicacao import metricas
from norma.dominio import estatistica
from norma.dominio.configuracao_auditoria import ConfiguracaoAuditoria, Metas

TIPOS = ("budget", "invoice", "form", "memo", "letter", "resume")

COM_CORRECAO = ConfiguracaoAuditoria(metas=Metas(corrigir_multiplicidade=True))
SEM_CORRECAO = ConfiguracaoAuditoria(metas=Metas(corrigir_multiplicidade=False))


def unidade(
    documento_id: str,
    tipo: str,
    braco: str,
    resposta: str | None,
    n_populacao: int = 10,
    n_amostra: int = 5,
) -> dict[str, object]:
    """Describe one sampled document, with the design numbers it was drawn under."""
    return {
        "documento_id": documento_id,
        "tipo": tipo,
        "braco": braco,
        "resposta": resposta,
        "peso": n_populacao / n_amostra,
        "fpc": estatistica.fpc(n_populacao, n_amostra),
        "n_populacao": n_populacao,
        "n_amostra": n_amostra,
    }


@pytest.fixture
def semana_com(mart: Callable[..., None], amostrar: Callable[..., None]) -> Callable[..., None]:
    """Return a function that writes one week of sampled, maybe reviewed, documents.

    Each call starts from an empty week, so a property test that runs many examples
    measures the week it just described and not the sum of the ones before it.
    """
    from norma.adaptadores import db

    def montar(unidades: list[dict[str, object]], semana: int = 49) -> None:
        with db.sessao() as s:
            for tabela in ("revisao", "amostra", "lote", "fct_documento_semana"):
                s.execute(text(f"DELETE FROM {tabela}"))
        mart(
            ((str(u["documento_id"]), str(u["tipo"]), str(u["braco"])) for u in unidades),
            semana=semana,
        )
        amostrar(unidades, semana=semana)

    return montar


def precisao_de(painel: object, tipo: str) -> object:
    estimativas = painel.precisao_por_tipo  # type: ignore[attr-defined]
    return next(e for e in estimativas if e.estrato == tipo)


# ---------------------------------------------------------------- as unidades


def test_a_precisao_sai_do_acordo_entre_previsto_e_revisado(
    semana_com: Callable[..., None],
) -> None:
    semana_com(
        [
            unidade("D1", "invoice", "aceito_auto", "invoice"),
            unidade("D2", "invoice", "aceito_auto", "invoice"),
            unidade("D3", "invoice", "aceito_auto", "invoice"),
            unidade("D4", "invoice", "aceito_auto", "memo"),
        ]
    )
    painel = metricas.calcular(49, COM_CORRECAO)
    assert precisao_de(painel, "invoice").valor == pytest.approx(0.75)  # type: ignore[attr-defined]


def test_o_que_ainda_nao_voltou_fica_fora_da_taxa(semana_com: Callable[..., None]) -> None:
    semana_com(
        [
            unidade("D1", "invoice", "aceito_auto", "invoice"),
            unidade("D2", "invoice", "aceito_auto", "invoice"),
            unidade("D3", "invoice", "aceito_auto", None),
            unidade("D4", "invoice", "aceito_auto", None),
        ]
    )
    painel = metricas.calcular(49, COM_CORRECAO)
    assert precisao_de(painel, "invoice").valor == pytest.approx(1.0)  # type: ignore[attr-defined]


def test_a_cobertura_separa_o_sorteado_do_concluido(semana_com: Callable[..., None]) -> None:
    semana_com(
        [
            unidade("D1", "invoice", "aceito_auto", "invoice"),
            unidade("D2", "invoice", "aceito_auto", None),
            unidade("D3", "invoice", "aceito_auto", None),
        ]
    )
    cobertura = metricas.calcular(49, COM_CORRECAO).cobertura
    assert (cobertura.amostra, cobertura.concluidos) == (3, 1)


def test_a_taxa_de_conclusao_fica_entre_zero_e_um(semana_com: Callable[..., None]) -> None:
    semana_com(
        [
            unidade("D1", "invoice", "aceito_auto", "invoice"),
            unidade("D2", "invoice", "aceito_auto", None),
        ]
    )
    assert metricas.calcular(49, COM_CORRECAO).cobertura.conclusao == pytest.approx(0.5)


def test_cada_tipo_tem_a_propria_precisao(semana_com: Callable[..., None]) -> None:
    semana_com(
        [
            unidade("D1", "invoice", "aceito_auto", "invoice"),
            unidade("D2", "invoice", "aceito_auto", "invoice"),
            unidade("D3", "memo", "aceito_auto", "letter"),
            unidade("D4", "memo", "aceito_auto", "letter"),
        ]
    )
    painel = metricas.calcular(49, COM_CORRECAO)
    valores = {e.estrato: e.valor for e in painel.precisao_por_tipo}
    assert valores == {"invoice": pytest.approx(1.0), "memo": pytest.approx(0.0)}


def test_a_precisao_e_incondicional(semana_com: Callable[..., None]) -> None:
    semana_com([unidade("D1", "invoice", "aceito_auto", "invoice")])
    assert all(not e.condicional for e in metricas.calcular(49, COM_CORRECAO).precisao_por_tipo)


def test_o_painel_leva_o_limiar_que_estava_em_vigor(semana_com: Callable[..., None]) -> None:
    semana_com([unidade("D1", "invoice", "aceito_auto", "invoice")])
    assert metricas.calcular(49, COM_CORRECAO).limiar_vigente == "aceite>=0.90;recusa<0.60"


# ---------------------------------------------------------------- os bracos


def test_o_escape_olha_so_o_braco_que_a_ia_aceitou(semana_com: Callable[..., None]) -> None:
    semana_com(
        [
            unidade("D1", "invoice", "aceito_auto", "invoice"),
            unidade("D2", "invoice", "aceito_auto", "invoice"),
            unidade("D3", "invoice", "aceito_auto", "invoice"),
            unidade("D4", "invoice", "aceito_auto", "memo"),
            unidade("D5", "invoice", "recusado_auto", "memo"),
            unidade("D6", "invoice", "recusado_auto", "memo"),
        ]
    )
    escape = metricas.calcular(49, COM_CORRECAO).escape
    assert escape is not None and escape.valor == pytest.approx(0.25)


def test_a_recusa_indevida_olha_so_o_braco_recusado(semana_com: Callable[..., None]) -> None:
    semana_com(
        [
            unidade("D1", "invoice", "aceito_auto", "memo"),
            unidade("D2", "invoice", "recusado_auto", "invoice"),
            unidade("D3", "invoice", "recusado_auto", "memo"),
        ]
    )
    recusa = metricas.calcular(49, COM_CORRECAO).recusa_indevida
    assert recusa is not None and recusa.n_amostra == 2


def test_a_descoberta_falsa_olha_so_o_braco_que_foi_para_humano(
    semana_com: Callable[..., None],
) -> None:
    semana_com(
        [
            unidade("D1", "invoice", "revisao_humana", "invoice"),
            unidade("D2", "invoice", "revisao_humana", "memo"),
            unidade("D3", "invoice", "aceito_auto", "invoice"),
        ]
    )
    descoberta = metricas.calcular(49, COM_CORRECAO).descoberta_falsa
    assert descoberta is not None and descoberta.valor == pytest.approx(0.5)


def test_braco_sem_revisao_nao_vira_numero(semana_com: Callable[..., None]) -> None:
    semana_com([unidade("D1", "invoice", "aceito_auto", "invoice")])
    assert metricas.calcular(49, COM_CORRECAO).recusa_indevida is None


def test_as_taxas_de_braco_sao_condicionais(semana_com: Callable[..., None]) -> None:
    semana_com([unidade("D1", "invoice", "aceito_auto", "invoice")])
    escape = metricas.calcular(49, COM_CORRECAO).escape
    assert escape is not None and escape.condicional


def test_as_taxas_de_braco_nao_se_chamam_precisao(semana_com: Callable[..., None]) -> None:
    semana_com(
        [
            unidade("D1", "invoice", "aceito_auto", "invoice"),
            unidade("D2", "invoice", "revisao_humana", "invoice"),
            unidade("D3", "invoice", "recusado_auto", "invoice"),
        ]
    )
    painel = metricas.calcular(49, COM_CORRECAO)
    nomes = {
        painel.escape.quantidade,  # type: ignore[union-attr]
        painel.descoberta_falsa.quantidade,  # type: ignore[union-attr]
        painel.recusa_indevida.quantidade,  # type: ignore[union-attr]
    }
    assert nomes == {"taxa_escape", "taxa_descoberta_falsa", "taxa_recusa_indevida"}


# ---------------------------------------------------------------- multiplicidade


def _semana_de_varios_tipos() -> list[dict[str, object]]:
    unidades: list[dict[str, object]] = []
    for posicao, tipo in enumerate(TIPOS):
        for i in range(4):
            acertou = i >= posicao % 4
            unidades.append(
                unidade(
                    f"D{posicao}{i}",
                    tipo,
                    "aceito_auto",
                    tipo if acertou else "letter" if tipo != "letter" else "memo",
                )
            )
    return unidades


def test_a_correcao_de_multiplicidade_nunca_baixa_o_p(semana_com: Callable[..., None]) -> None:
    semana_com(_semana_de_varios_tipos())
    com = {e.estrato: e.p_ajustado for e in metricas.calcular(49, COM_CORRECAO).precisao_por_tipo}
    sem = {e.estrato: e.p_ajustado for e in metricas.calcular(49, SEM_CORRECAO).precisao_por_tipo}
    assert all(com[tipo] >= sem[tipo] for tipo in com)  # type: ignore[operator]


def test_a_correcao_de_multiplicidade_muda_alguma_coisa(
    semana_com: Callable[..., None],
) -> None:
    semana_com(_semana_de_varios_tipos())
    com = {e.estrato: e.p_ajustado for e in metricas.calcular(49, COM_CORRECAO).precisao_por_tipo}
    sem = {e.estrato: e.p_ajustado for e in metricas.calcular(49, SEM_CORRECAO).precisao_por_tipo}
    assert com != sem


def test_desligada_a_correcao_o_p_e_o_bruto(semana_com: Callable[..., None]) -> None:
    semana_com(_semana_de_varios_tipos())
    painel = metricas.calcular(49, SEM_CORRECAO)
    for estimativa in painel.precisao_por_tipo:
        bruto = estatistica.contra_meta(
            estimativa, SEM_CORRECAO.metas.precisao, SEM_CORRECAO.metas.alfa
        )
        assert estimativa.p_ajustado == pytest.approx(bruto)


def test_o_status_sai_da_meta_e_do_p_ajustado(semana_com: Callable[..., None]) -> None:
    semana_com(_semana_de_varios_tipos())
    painel = metricas.calcular(49, COM_CORRECAO)
    assert all(e.status in {"ok", "atencao", "alerta"} for e in painel.precisao_por_tipo)


def test_a_meta_viaja_junto_com_o_numero(semana_com: Callable[..., None]) -> None:
    semana_com([unidade("D1", "invoice", "aceito_auto", "invoice")])
    painel = metricas.calcular(49, COM_CORRECAO)
    assert all(e.meta == COM_CORRECAO.metas.precisao for e in painel.precisao_por_tipo)


# ---------------------------------------------------------------- invariantes


@given(
    respostas=st.lists(st.sampled_from(TIPOS), min_size=2, max_size=18),
    bracos=st.lists(
        st.sampled_from(["aceito_auto", "revisao_humana", "recusado_auto"]),
        min_size=2,
        max_size=18,
    ),
)
@settings(
    max_examples=25,
    deadline=None,
    suppress_health_check=[HealthCheck.function_scoped_fixture],
)
def test_nenhum_intervalo_sai_de_zero_um(
    semana_com: Callable[..., None], respostas: list[str], bracos: list[str]
) -> None:
    unidades = [
        unidade(f"D{i}", TIPOS[i % len(TIPOS)], bracos[i % len(bracos)], resposta)
        for i, resposta in enumerate(respostas)
    ]
    semana_com(unidades)

    painel = metricas.calcular(49, COM_CORRECAO)
    todas = [*painel.precisao_por_tipo, painel.escape, painel.descoberta_falsa]
    todas.append(painel.recusa_indevida)
    for estimativa in todas:
        if estimativa is None:
            continue
        assert 0.0 <= estimativa.intervalo.inferior <= estimativa.intervalo.superior <= 1.0
        assert 0.0 <= estimativa.valor <= 1.0


def test_o_erro_padrao_nao_e_zero_quando_o_estrato_discorda(
    semana_com: Callable[..., None],
) -> None:
    semana_com(
        [
            unidade("D1", "invoice", "aceito_auto", "invoice"),
            unidade("D2", "invoice", "aceito_auto", "memo"),
            unidade("D3", "invoice", "aceito_auto", "invoice"),
            unidade("D4", "invoice", "aceito_auto", "memo"),
        ]
    )
    assert precisao_de(metricas.calcular(49, COM_CORRECAO), "invoice").erro_padrao > 0.0  # type: ignore[attr-defined]


# Regressao: a populacao auditavel vem de um DISTINCT sobre o tamanho do estrato, entao dois
# estratos do mesmo tamanho viram um so e a taxa passa de 100%.
def test_a_taxa_de_amostra_nunca_passa_de_um(semana_com: Callable[..., None]) -> None:
    # Dois estratos de 10 documentos, 6 sorteados em cada: 12 de 20, nunca 12 de 10.
    semana_com(
        [
            unidade(f"D{tipo}{i}", tipo, "aceito_auto", tipo, n_populacao=10, n_amostra=6)
            for tipo in ("invoice", "memo")
            for i in range(6)
        ]
    )
    assert metricas.calcular(49, COM_CORRECAO).cobertura.taxa_amostra <= 1.0


# ---------------------------------------------------------------- a matriz


def test_a_matriz_soma_o_total_de_revisoes(semana_com: Callable[..., None]) -> None:
    semana_com(
        [
            unidade("D1", "invoice", "aceito_auto", "invoice"),
            unidade("D2", "invoice", "aceito_auto", "memo"),
            unidade("D3", "memo", "aceito_auto", "memo"),
        ]
    )
    matriz = metricas.matriz(49)
    assert sum(sum(linha) for linha in matriz.cruas) == matriz.n_revisado == 3


def test_a_matriz_ignora_quem_ainda_nao_foi_revisado(semana_com: Callable[..., None]) -> None:
    semana_com(
        [
            unidade("D1", "invoice", "aceito_auto", "invoice"),
            unidade("D2", "invoice", "aceito_auto", None),
        ]
    )
    assert metricas.matriz(49).n_revisado == 1


def test_a_diagonal_da_matriz_e_o_acordo(semana_com: Callable[..., None]) -> None:
    semana_com(
        [
            unidade("D1", "invoice", "aceito_auto", "invoice"),
            unidade("D2", "invoice", "aceito_auto", "memo"),
        ]
    )
    matriz = metricas.matriz(49)
    i = matriz.tipos.index("invoice")
    j = matriz.tipos.index("memo")
    assert matriz.cruas[i][i] == 1 and matriz.cruas[i][j] == 1


def test_a_matriz_pesa_pelo_desenho(semana_com: Callable[..., None]) -> None:
    semana_com([unidade("D1", "invoice", "aceito_auto", "invoice", n_populacao=10, n_amostra=5)])
    matriz = metricas.matriz(49)
    i = matriz.tipos.index("invoice")
    assert matriz.celulas[i][i] == pytest.approx(2.0)


def test_a_matriz_de_semana_sem_revisao_e_vazia(semana_com: Callable[..., None]) -> None:
    semana_com([unidade("D1", "invoice", "aceito_auto", None)])
    matriz = metricas.matriz(49)
    assert matriz.n_revisado == 0 and sum(sum(linha) for linha in matriz.cruas) == 0


@given(respostas=st.lists(st.sampled_from(TIPOS), min_size=1, max_size=18))
@settings(
    max_examples=25,
    deadline=None,
    suppress_health_check=[HealthCheck.function_scoped_fixture],
)
def test_a_matriz_sempre_fecha_com_o_que_foi_revisado(
    semana_com: Callable[..., None], respostas: list[str]
) -> None:
    semana_com(
        [
            unidade(f"D{i}", TIPOS[i % len(TIPOS)], "aceito_auto", resposta)
            for i, resposta in enumerate(respostas)
        ]
    )
    matriz = metricas.matriz(49)
    assert sum(sum(linha) for linha in matriz.cruas) == matriz.n_revisado == len(respostas)
