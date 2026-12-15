"""The policy is versioned: saving appends, and the old rows stay readable.

A week's numbers depend on the policy that was in force when the sample was drawn,
so an edit that rewrote the previous row would rewrite what an earlier week meant.
"""

import json

from sqlalchemy import text

from norma.adaptadores import configuracao, db
from norma.dominio.configuracao_auditoria import (
    POLITICA_PADRAO,
    ConfiguracaoAuditoria,
    Custos,
    Metas,
    RegraDeAmostra,
)


def _contar_versoes() -> int:
    with db.sessao() as s:
        return int(s.execute(text("SELECT count(*) FROM configuracao")).scalar_one())


def _gravar_cru(conteudo: dict[str, object], ator: str = "versao-antiga") -> None:
    """Write a policy the way an older release would have written it."""
    with db.sessao() as s:
        s.execute(
            text(
                "INSERT INTO configuracao (conteudo, ator, salva_em) "
                "VALUES (:conteudo, :ator, '2026-01-01 00:00:00')"
            ),
            {"conteudo": json.dumps(conteudo), "ator": ator},
        )


def test_sem_nada_salvo_vale_a_politica_padrao(banco: None) -> None:
    assert configuracao.ler() == POLITICA_PADRAO


def test_a_politica_em_vigor_e_a_ultima_salva(banco: None) -> None:
    configuracao.salvar(ConfiguracaoAuditoria(metas=Metas(precisao=0.80)), "cecilia")
    configuracao.salvar(ConfiguracaoAuditoria(metas=Metas(precisao=0.70)), "cecilia")
    assert configuracao.ler().metas.precisao == 0.70


def test_salvar_nao_apaga_a_politica_anterior(banco: None) -> None:
    configuracao.salvar(ConfiguracaoAuditoria(metas=Metas(precisao=0.80)), "cecilia")
    configuracao.salvar(ConfiguracaoAuditoria(metas=Metas(precisao=0.70)), "cecilia")
    assert _contar_versoes() == 2


def test_cada_versao_guarda_quem_mudou(banco: None) -> None:
    configuracao.salvar(ConfiguracaoAuditoria(), "cecilia")
    with db.sessao() as s:
        atores = list(s.execute(text("SELECT ator FROM configuracao")).scalars().all())
    assert atores == ["cecilia"]


def test_a_politica_salva_volta_inteira(banco: None) -> None:
    nova = ConfiguracaoAuditoria(
        amostra=RegraDeAmostra(modo="joelho", teto=77),
        custos=Custos(minutos_por_documento=4.0),
    )
    configuracao.salvar(nova, "cecilia")
    assert configuracao.ler() == nova


def test_politica_antiga_sem_um_campo_de_hoje_ainda_carrega(banco: None) -> None:
    _gravar_cru({"metas": {"precisao": 0.85, "alfa": 0.05}})
    assert configuracao.ler().metas.precisao == 0.85


def test_o_campo_que_falta_na_politica_antiga_vem_do_padrao(banco: None) -> None:
    _gravar_cru({"metas": {"precisao": 0.85, "alfa": 0.05}})
    lida = configuracao.ler().metas
    assert lida.corrigir_multiplicidade == POLITICA_PADRAO.metas.corrigir_multiplicidade


def test_secao_inteira_ausente_vem_do_padrao(banco: None) -> None:
    _gravar_cru({"metas": {"precisao": 0.85}})
    assert configuracao.ler().custos == POLITICA_PADRAO.custos


def test_secao_nula_na_politica_antiga_vem_do_padrao(banco: None) -> None:
    _gravar_cru({"metas": None, "custos": None})
    assert configuracao.ler() == POLITICA_PADRAO
