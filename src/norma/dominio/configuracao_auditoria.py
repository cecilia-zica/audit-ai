"""The audit's policy, in one place.

Everything here is a decision someone makes, not a constant the code invented:
which documents are auditable, how big the sample is, what counts as passing,
and what an hour of review costs. It lives in the database and is edited from the
admin screen, because a rule that only exists in source is a rule nobody reviews.

Changing any of it changes the week's result, so every edit is written to the
audit trail with its author.
"""

from dataclasses import dataclass, field
from typing import Literal

from norma.dominio.contrato import TIPOS, Braco

ModoDeAmostra = Literal["percentual", "margem", "joelho"]

# Os estados em que faz sentido auditar: a IA decidiu e ninguem conferiu ainda.
ELEGIVEIS_PADRAO: list[Braco] = ["aceito_auto", "revisao_humana", "recusado_auto"]


@dataclass(frozen=True, slots=True)
class Elegibilidade:
    """Which documents enter the auditable population, before any sampling.

    This runs before the sample size is even computed, and it is the step that
    makes a small percentage enough: it drops from the denominator the documents
    that cannot change a decision.
    """

    bracos: list[Braco] = field(default_factory=lambda: list(ELEGIVEIS_PADRAO))
    excluir_ja_auditado: bool = True
    apenas_decisao_vigente: bool = True


@dataclass(frozen=True, slots=True)
class RegraDeAmostra:
    """How the weekly sample size is decided.

    Three modes that answer the same question from different directions, and in
    practice land on the same number:

    - `percentual`: a rate per document type, the way an operation usually runs it
    - `margem`: the closed form for a target margin of error, with finite
      population correction
    - `joelho`: where the marginal document stops buying precision

    `piso` guards the one arm where a mistake reaches the process with no human in
    the way, so it never gets thin no matter what the rest of the rule says.
    """

    modo: ModoDeAmostra = "margem"
    margem_alvo: float = 0.05
    nivel: float = 0.95
    p_esperado: float = 0.90
    ganho_minimo: float = 0.0005
    taxa_por_tipo: dict[str, float] = field(default_factory=lambda: dict.fromkeys(TIPOS, 0.10))
    piso: int = 30
    braco_do_piso: Braco = "aceito_auto"
    minimo_por_tipo: int = 5
    teto: int = 140


@dataclass(frozen=True, slots=True)
class Metas:
    """What counts as good enough, and how a drop is called.

    `semanas_para_alarme` exists because a single week cannot separate 87.7% from
    90%: the gap is smaller than the sampling noise at any affordable size. The
    evidence accumulates over weeks instead.
    """

    precisao: float = 0.90
    teto_escape: float = 0.05
    teto_recusa_indevida: float = 0.10
    alfa: float = 0.05
    corrigir_multiplicidade: bool = True
    semanas_para_alarme: int = 2
    limite_v_cramer: float = 0.10


@dataclass(frozen=True, slots=True)
class Custos:
    """What review costs, so the panel can price the certainty it sells."""

    minutos_por_documento: float = 1.5
    custo_hora: float = 0.0
    horas_disponiveis_semana: float = 8.0


@dataclass(frozen=True, slots=True)
class ConfiguracaoAuditoria:
    """The whole policy, as one frozen object the panel reads and writes."""

    elegibilidade: Elegibilidade = field(default_factory=Elegibilidade)
    amostra: RegraDeAmostra = field(default_factory=RegraDeAmostra)
    metas: Metas = field(default_factory=Metas)
    custos: Custos = field(default_factory=Custos)

    def horas(self, n: int) -> float:
        """Return how many analyst hours reviewing `n` documents costs."""
        return n * self.custos.minutos_por_documento / 60.0


POLITICA_PADRAO = ConfiguracaoAuditoria()
