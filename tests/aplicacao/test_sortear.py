"""The weekly draw: commit to the seed first, reveal it after.

The seed is written as a hash before the shuffle runs and only revealed once the
sample is recorded. That order is what turns "the sample was random" from a claim
into evidence anyone can re-check, so it is tested as a property of the receipt,
not as a sequence of calls.
"""

import hashlib
from collections.abc import Callable

import pytest
from sqlalchemy import select, text

from norma.adaptadores import db, tabelas
from norma.aplicacao import sortear
from norma.dominio.configuracao_auditoria import (
    ConfiguracaoAuditoria,
    Elegibilidade,
    RegraDeAmostra,
)
from norma.dominio.erros import EntradaInvalida
from norma.dominio.pessoas import REVISORES

TIPOS = ("budget", "invoice", "form", "memo", "letter", "resume")

# Um quarto de cada tipo, sem piso e sem teto: a amostra fica longe do censo, que e
# a unica situacao em que duas sementes diferentes teriam o que sortear diferente.
PARCIAL = ConfiguracaoAuditoria(
    elegibilidade=Elegibilidade(),
    amostra=RegraDeAmostra(
        modo="percentual",
        taxa_por_tipo=dict.fromkeys(TIPOS, 0.25),
        piso=0,
        teto=1000,
    ),
)


@pytest.fixture
def semana(mart: Callable[..., None]) -> None:
    """Write a week of 60 auditable documents, spread over the three arms."""
    bracos = ("aceito_auto", "revisao_humana", "recusado_auto")
    mart((f"D{i:03d}", TIPOS[i % len(TIPOS)], bracos[i % len(bracos)]) for i in range(60))


def _documentos_sorteados(semana: int = 49) -> list[str]:
    with db.sessao() as s:
        return list(
            s.execute(
                select(tabelas.Amostra.documento_id)
                .where(tabelas.Amostra.semana == semana)
                .order_by(tabelas.Amostra.ordem)
            )
            .scalars()
            .all()
        )


def _apagar_o_sorteio() -> None:
    with db.sessao() as s:
        s.execute(text("DELETE FROM amostra"))
        s.execute(text("DELETE FROM lote"))


def test_o_hash_e_o_compromisso_com_a_semente_revelada(semana: None) -> None:
    lote = sortear.sortear_lote(49, PARCIAL, semente=7)
    assert lote.hash_semente == hashlib.sha256(b"7").hexdigest()


def test_o_hash_e_gravado_no_lote(semana: None) -> None:
    lote = sortear.sortear_lote(49, PARCIAL, semente=7)
    with db.sessao() as s:
        gravado = s.get(tabelas.Lote, lote.lote_id)
        assert gravado is not None and gravado.hash_semente == lote.hash_semente


def test_o_hash_nao_depende_do_que_foi_sorteado(semana: None, mart: Callable[..., None]) -> None:
    primeiro = sortear.sortear_lote(49, PARCIAL, semente=7)
    mart(((f"E{i:03d}", "invoice", "aceito_auto") for i in range(30)), semana=50)
    segundo = sortear.sortear_lote(50, PARCIAL, semente=7)
    assert primeiro.hash_semente == segundo.hash_semente


def test_a_semente_so_aparece_depois_do_sorteio_gravado(semana: None) -> None:
    lote = sortear.sortear_lote(49, PARCIAL, semente=7)
    with db.sessao() as s:
        gravado = s.get(tabelas.Lote, lote.lote_id)
        assert gravado is not None and gravado.semente == 7


def test_a_mesma_semente_sorteia_os_mesmos_documentos(semana: None) -> None:
    sortear.sortear_lote(49, PARCIAL, semente=7)
    primeiro = _documentos_sorteados()
    _apagar_o_sorteio()
    sortear.sortear_lote(49, PARCIAL, semente=7)
    assert _documentos_sorteados() == primeiro


def test_sementes_diferentes_sorteiam_documentos_diferentes(semana: None) -> None:
    sortear.sortear_lote(49, PARCIAL, semente=7)
    primeiro = set(_documentos_sorteados())
    _apagar_o_sorteio()
    sortear.sortear_lote(49, PARCIAL, semente=8)
    assert set(_documentos_sorteados()) != primeiro


def test_a_amostra_nao_repete_documento(semana: None) -> None:
    sortear.sortear_lote(49, PARCIAL, semente=7)
    sorteados = _documentos_sorteados()
    assert len(sorteados) == len(set(sorteados))


def test_so_entra_na_amostra_documento_de_braco_elegivel(semana: None) -> None:
    so_aceito = ConfiguracaoAuditoria(
        elegibilidade=Elegibilidade(bracos=["aceito_auto"]),
        amostra=PARCIAL.amostra,
    )
    sortear.sortear_lote(49, so_aceito, semente=7)
    with db.sessao() as s:
        bracos = set(s.execute(select(tabelas.Amostra.braco).distinct()).scalars().all())
    assert bracos == {"aceito_auto"}


def test_sortear_a_mesma_semana_duas_vezes_e_recusado(semana: None) -> None:
    sortear.sortear_lote(49, PARCIAL, semente=7)
    with pytest.raises(EntradaInvalida, match="ja foi sorteada"):
        sortear.sortear_lote(49, PARCIAL, semente=7)


def test_semana_sem_documentos_auditaveis_e_recusada(semana: None) -> None:
    with pytest.raises(EntradaInvalida, match="nao tem documentos auditaveis"):
        sortear.sortear_lote(99, PARCIAL, semente=7)


def test_todo_documento_sorteado_tem_responsavel(semana: None) -> None:
    sortear.sortear_lote(49, PARCIAL, semente=7)
    with db.sessao() as s:
        responsaveis = s.execute(select(tabelas.Amostra.responsavel)).scalars().all()
    assert set(responsaveis) <= {revisor.id for revisor in REVISORES}


def test_a_amostra_e_repartida_de_forma_equilibrada(semana: None) -> None:
    sortear.sortear_lote(49, PARCIAL, semente=7)
    with db.sessao() as s:
        responsaveis = list(s.execute(select(tabelas.Amostra.responsavel)).scalars().all())
    contagem = [responsaveis.count(revisor.id) for revisor in REVISORES]
    assert max(contagem) - min(contagem) <= 1


def test_cada_revisor_recebe_de_todo_estrato(semana: None) -> None:
    sortear.sortear_lote(49, PARCIAL, semente=7)
    with db.sessao() as s:
        pares = s.execute(
            select(tabelas.Amostra.responsavel, tabelas.Amostra.tipo).distinct()
        ).all()
    por_revisor: dict[str, set[str]] = {}
    for responsavel, tipo in pares:
        por_revisor.setdefault(responsavel, set()).add(tipo)
    assert all(tipos == set(TIPOS) for tipos in por_revisor.values())


def test_o_recibo_conta_o_que_foi_gravado(semana: None) -> None:
    lote = sortear.sortear_lote(49, PARCIAL, semente=7)
    assert lote.n_amostra == len(_documentos_sorteados())
