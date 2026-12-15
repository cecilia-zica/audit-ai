"""What the audit measures: the unit it reads, the number it produces, and its interval.

These are plain frozen dataclasses, not Pydantic models. They are computed results
whose shape *is* the panel's contract, so duplicating them in a schema module would
create a mirror that has to change twice. FastAPI serialises dataclasses natively
and describes them in the OpenAPI document, which is what lets the frontend generate
its types instead of hand-writing them.

`UnidadeAmostrada` is the input side of the same subject: the reviewed document
reduced to the indicators the estimator reads. Keeping it next to `Estimativa`
is what makes the one-formula rule legible — the unit goes in, the estimate comes
out, and nothing in between is written twice.
"""

from collections.abc import Mapping
from dataclasses import dataclass
from typing import Self


@dataclass(frozen=True, slots=True)
class UnidadeAmostrada:
    """One reviewed document, reduced to the numbers the estimator reads.

    Attributes:
        estrato: Name of the stratum the unit was drawn from.
        peso: Design weight of the unit, ``n_populacao_estrato / n_amostra_estrato``.
        fpc: Finite population correction of its stratum, on the margin scale.
        n_populacao_estrato: Units of that stratum in the population.
        n_amostra_estrato: Units of that stratum in the sample.
        indicadores: Zero-or-one (or counted) values keyed by indicator name.
    """

    estrato: str
    peso: float
    fpc: float
    n_populacao_estrato: int
    n_amostra_estrato: int
    indicadores: Mapping[str, float]


@dataclass(frozen=True, slots=True)
class Intervalo:
    """A confidence interval, carrying the level it was built at."""

    inferior: float
    superior: float
    nivel: float


@dataclass(frozen=True, slots=True)
class Estimativa:
    """One estimated quantity, named, with its interval and the test against the goal.

    `quantidade` is the estimand's name and it travels with the number on purpose:
    calling a conditional rate "the AI's precision" is an estimand error, not loose
    wording. `condicional` says whether this number may be compared across weeks.
    """

    quantidade: str
    estrato: str | None
    valor: float
    erro_padrao: float
    intervalo: Intervalo
    n_amostra: int
    n_populacao: int
    condicional: bool
    meta: float | None = None
    p_ajustado: float | None = None
    status: str | None = None


@dataclass(frozen=True, slots=True)
class ResultadoDeriva:
    """Whether the profile of outputs moved, and whether the move is material.

    Attributes:
        qui_quadrado: Pearson statistic over the two-row contingency table.
        graus: Degrees of freedom, one less than the number of live categories.
        p: Upper-tail probability of the statistic.
        v_cramer: Cramér's V, the effect size the materiality rule reads.
        material: True only when the move is both significant and large enough.
        categorias: Categories that were compared, in a stable order.
    """

    qui_quadrado: float
    graus: int
    p: float
    v_cramer: float
    material: bool
    categorias: tuple[str, ...]


@dataclass(frozen=True, slots=True)
class Cobertura:
    """How much of the week was received, was auditable, was drawn and came back.

    Separating these four is what keeps a quality number honest. The acceptance
    rate is computed over the reviews that came back, never over the sample that
    was drawn: a document still waiting for a reviewer is neither right nor wrong,
    and folding it into either side moves the rate by how fast people worked.

    `conclusao` is the one that says whether the rest can be read at all. A week
    at 40% reviewed has a precision number, but not one to decide on.
    """

    recebidos: int
    auditaveis: int
    amostra: int
    concluidos: int
    #: Derived from the counts above. These were `@property` and never reached the
    #: JSON, so every screen divided the counts again by hand. They are ordinary
    #: fields because neither a property nor an `init=False` field serializes, and
    #: `de_contagens` is what keeps the one definition.
    taxa_amostra: float
    conclusao: float

    @classmethod
    def de_contagens(cls, recebidos: int, auditaveis: int, amostra: int, concluidos: int) -> Self:
        """Build the coverage, deriving the two shares so no caller computes them.

        Args:
            recebidos: Every document of the week, before eligibility.
            auditaveis: Documents a review could still change a decision about.
            amostra: Documents the draw took.
            concluidos: Documents a reviewer has already answered.

        Returns:
            The coverage with both shares already filled in.
        """
        return cls(
            recebidos=recebidos,
            auditaveis=auditaveis,
            amostra=amostra,
            concluidos=concluidos,
            taxa_amostra=amostra / auditaveis if auditaveis else 0.0,
            conclusao=concluidos / amostra if amostra else 0.0,
        )


@dataclass(frozen=True, slots=True)
class PainelDaSemana:
    """Everything the metrics screen shows for one week."""

    semana: int
    limiar_vigente: str
    cobertura: Cobertura
    precisao_por_tipo: list[Estimativa]
    escape: Estimativa | None
    descoberta_falsa: Estimativa | None
    recusa_indevida: Estimativa | None


@dataclass(frozen=True, slots=True)
class MatrizDeConfusao:
    """Where the AI's answer met the reviewer's, counted and weighted.

    The diagonal is agreement; everything off it is one type being taken for
    another. Reading it by row answers "when the AI said X, what was it really?",
    and by column "when it really was Y, what did the AI call it?" — precision and
    recall, as a picture instead of a number.

    Counts are weighted by the design, so a cell reads as documents in the week
    rather than documents in the sample.

    Attributes:
        tipos: The labels, in a fixed order, for both axes.
        celulas: Weighted counts, `celulas[previsto][revisado]`.
        cruas: The same cells before weighting, so the panel can say how many
            reviews each one actually rests on.
        n_revisado: How many reviews the matrix is built from.
    """

    tipos: list[str]
    celulas: list[list[float]]
    cruas: list[list[int]]
    n_revisado: int
