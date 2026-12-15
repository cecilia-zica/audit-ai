"""The shape an external AI may post, validated at the edge.

This is a request body, not a domain idea: it describes what arrives over HTTP on
`POST /predicoes`, the secondary door kept for an AI whose database the audit
cannot reach. It lives here, in the adapters, so that `dominio/` stays free of
pydantic and the import-linter contract can say so out loud.
"""

from datetime import datetime

from pydantic import BaseModel, Field, field_validator

from norma.dominio.contrato import TIPOS, Braco, TipoSaida


class ContratoPredicao(BaseModel):
    """One decision the audited AI made about one document."""

    doc_id: str
    link: str
    versao_leitor: str
    versao_motor: str
    previsto_em: datetime
    tipo_saida: TipoSaida = "rotulo"
    saida: str
    decisao: Braco
    confianca: float = Field(ge=0.0, le=1.0)
    previsao_sombra: str
    limiar_vigente: str
    semana: int

    @field_validator("saida", "previsao_sombra")
    @classmethod
    def tipo_conhecido(cls, v: str) -> str:
        """Reject a label outside the configured type list."""
        if v not in TIPOS:
            raise ValueError(f"tipo desconhecido: {v!r}; esperado um de {TIPOS}")
        return v


class RespostaDaRevisao(BaseModel):
    """The checklist a reviewer fills beside the type they chose.

    Optional as a whole: a client that answers only the type is still a valid
    review, which is what the queue did before the checklist existed.
    """

    veredito: str | None = None
    comentario: str | None = None
    criterios: dict[str, str] = Field(default_factory=dict)
