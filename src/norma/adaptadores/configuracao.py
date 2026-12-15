"""Reading and saving the audit policy.

Every save appends a row rather than updating one. A week's numbers depend on the
policy that was in force when the sample was drawn, so a later edit must not
silently rewrite what an earlier week meant.
"""

import json
from dataclasses import asdict
from datetime import UTC, datetime
from typing import Any

from sqlalchemy import select

from norma.adaptadores import db, tabelas
from norma.dominio.configuracao_auditoria import (
    POLITICA_PADRAO,
    ConfiguracaoAuditoria,
    Custos,
    Elegibilidade,
    Metas,
    RegraDeAmostra,
)


def ler() -> ConfiguracaoAuditoria:
    """Return the policy in force, or the default when nothing was ever saved."""
    with db.sessao() as s:
        linha = s.execute(
            select(tabelas.Configuracao.conteudo).order_by(tabelas.Configuracao.id.desc()).limit(1)
        ).scalar_one_or_none()

    if linha is None:
        return POLITICA_PADRAO
    return _de_dicionario(json.loads(linha))


def salvar(nova: ConfiguracaoAuditoria, ator: str) -> ConfiguracaoAuditoria:
    """Record a new policy, keeping the previous ones readable.

    Args:
        nova: The policy to put in force from now on.
        ator: Who made the change, for the audit trail.

    Returns:
        The policy that was stored.
    """
    with db.sessao() as s:
        s.add(
            tabelas.Configuracao(
                conteudo=json.dumps(asdict(nova)),
                ator=ator,
                salva_em=datetime.now(UTC),
            )
        )
    return nova


def _de_dicionario(guardado: dict[str, Any]) -> ConfiguracaoAuditoria:
    """Rebuild the frozen policy from what was stored.

    Missing keys fall back to the default, so a policy written by an older version
    still loads after a new field is added.
    """

    def juntar(padrao: Any, chave: str) -> dict[str, Any]:
        return {**asdict(padrao), **(guardado.get(chave) or {})}

    return ConfiguracaoAuditoria(
        elegibilidade=Elegibilidade(**juntar(POLITICA_PADRAO.elegibilidade, "elegibilidade")),
        amostra=RegraDeAmostra(**juntar(POLITICA_PADRAO.amostra, "amostra")),
        metas=Metas(**juntar(POLITICA_PADRAO.metas, "metas")),
        custos=Custos(**juntar(POLITICA_PADRAO.custos, "custos")),
    )
