"""The sampling design, from the curve that sizes it to the receipt of the draw.

Everything the audit decides *before* anyone reviews a document lives here: how big
the week is, how the sample splits across types, what each drawn unit weighs, and
the lot that records the draw.

`AlocacaoDoEstrato`/`PlanoAmostral` and `LinhaDoPlano`/`PlanoDaSemana` sit side by
side on purpose. The first pair is what the formula returns — population, sample,
weight, fpc, and nothing else. The second is what the panel reads, which adds the
arm the floor protects and the hours the review costs. They stay two types because
one is arithmetic and the other is the API contract; keeping them in one file is
what makes the translation in `aplicacao.planejar` visible instead of hidden.
"""

from dataclasses import dataclass, field

from norma.dominio.contrato import Braco

# ---------------------------------------------------------------- o que a fórmula devolve


@dataclass(frozen=True, slots=True)
class CurvaDeJoelho:
    """The margin-versus-sample-size curve and the point where it stops paying.

    Attributes:
        n_populacao: Size of the population the curve was drawn for.
        nivel: Confidence level the margins were computed at.
        ganho_minimo: Marginal gain below which one more review stops being worth it.
        tamanhos: Sample sizes, ascending, from 1 to ``n_populacao - 1``.
        margens: Margin of error at each size in ``tamanhos``.
        ganhos: Margin saved by moving from each size to the next one.
        joelho: Smallest size whose marginal gain already fell below ``ganho_minimo``.
        margem_no_joelho: Margin of error at ``joelho``.
    """

    n_populacao: int
    nivel: float
    ganho_minimo: float
    tamanhos: tuple[int, ...]
    margens: tuple[float, ...]
    ganhos: tuple[float, ...]
    joelho: int
    margem_no_joelho: float


@dataclass(frozen=True, slots=True)
class AlocacaoDoEstrato:
    """What the draw takes from one stratum, with the numbers the estimator needs.

    Attributes:
        tipo: Predicted type that names the stratum.
        n_populacao: Units of this type in the week.
        n_amostra: Units to draw from it.
        peso: Design weight, ``n_populacao / n_amostra``.
        fpc: Finite population correction of the stratum, on the margin scale.
    """

    tipo: str
    n_populacao: int
    n_amostra: int
    peso: float
    fpc: float


@dataclass(frozen=True, slots=True)
class PlanoAmostral:
    """The sampling design for one week: how many reviews, and where they go.

    Attributes:
        n_populacao: Total units available.
        n_amostra: Total units to draw.
        margem_alvo: Margin of error the closed-form size was solved for.
        nivel: Confidence level behind ``margem_alvo``.
        braco_com_piso: The arm the minimum count protects.
        piso_do_braco: Minimum number of sampled units expected in that arm.
        alocacoes: One line per stratum, in the order of the configured types.
    """

    n_populacao: int
    n_amostra: int
    margem_alvo: float
    nivel: float
    braco_com_piso: Braco
    piso_do_braco: int
    alocacoes: tuple[AlocacaoDoEstrato, ...]


# ---------------------------------------------------------------- o que o painel lê


@dataclass(frozen=True, slots=True)
class Estrato:
    """One cell of the sampling design: a predicted type inside a decision arm."""

    tipo: str
    braco: Braco
    n: int


@dataclass(frozen=True, slots=True)
class Semana:
    """One ingested week, with its count per stratum."""

    semana: int
    total: int
    estratos: list[Estrato] = field(default_factory=list)
    #: Primeiro e ultimo dia que a semana cobre, dos proprios documentos. Vazio
    #: quando a semana ainda nao tem documento com data.
    inicio: str = ""
    fim: str = ""


@dataclass(frozen=True, slots=True)
class LinhaDoPlano:
    """What the draw will take from one stratum, and what it costs in hours.

    There is no arm here. A stratum is a predicted type, and the documents of one
    type are spread across all three arms; carrying the policy's floor arm on every
    row made six rows claim an arm none of them belongs to.
    """

    tipo: str
    n_populacao: int
    n_amostra: int
    peso: float
    fpc: float
    horas: float


@dataclass(frozen=True, slots=True)
class PlanoDaSemana:
    """The weekly sampling plan: volume against sample, and the hours either way."""

    semana: int
    linhas: list[LinhaDoPlano]
    n_populacao: int
    n_amostra: int
    horas_censo: float
    horas_amostra: float
    economia: float
    #: The arm the floor protects. It is a fact of the policy, said once.
    braco_do_piso: Braco


@dataclass(frozen=True, slots=True)
class LoteSorteado:
    """The receipt of a weekly draw: the seed is revealed only after it ran."""

    semana: int
    lote_id: int
    hash_semente: str
    semente: int
    n_amostra: int
    gerado_em: str
