"""The blind review, as two types: what the reviewer sees, and what comes after.

One rule carries all the weight in this file. `ItemDaFila` has no field for the
AI's output, its arm or its confidence — not even optional ones. The blind review
is guaranteed by the shape of this type, not by remembering to filter, and a
future change that tries to leak the prediction into the queue will not typecheck.

`Revelacao` is the other side of the same guarantee: it exists only to be returned
*after* an answer is written, which is why the two live together and neither one
hides inside a larger module.
"""

from dataclasses import dataclass
from typing import Self

from norma.dominio.contrato import Braco
from norma.dominio.medidas import Intervalo


@dataclass(frozen=True, slots=True)
class ItemDaFila:
    """One document waiting for a blind review.

    Deliberately carries nothing the AI produced. The reviewer answers before the
    prediction exists on their screen, and this type is what makes that true.
    """

    amostra_id: int
    doc_id: str
    url_imagem: str
    posicao: int
    total: int


@dataclass(frozen=True, slots=True)
class RevisaoFeita:
    """One document this reviewer already answered, and what they answered.

    Carries their own answer and nothing the AI produced. They saw the reveal once,
    at the moment they recorded the review, and that is where it belongs: a list
    that repeated it would turn their own history into a running score of the AI,
    which is the one thing this role must not read.
    """

    amostra_id: int
    doc_id: str
    url_imagem: str
    resposta: str
    revisado_em: str
    posicao: int


@dataclass(frozen=True, slots=True)
class Revelacao:
    """What the AI had said, released only after the review is recorded."""

    saida: str
    decisao: Braco
    confianca: float
    previsao_sombra: str
    versao_leitor: str
    versao_motor: str
    acertou: bool


@dataclass(frozen=True, slots=True)
class MeuTrabalho:
    """What one reviewer needs to know about their own week.

    Carries nothing about how the AI is doing. A reviewer who knows the AI scores
    94% on memos will review the next memo expecting that, and the review stops
    being blind — which is the measurement itself. Their progress is theirs; the
    AI's performance is the manager's.
    """

    semana: int
    pessoa: str
    atribuidos: int
    revisados: int
    restantes: int
    horas_feitas: float
    horas_restantes: float
    #: Derived from the two counts above, so the bar on the queue reads it instead
    #: of dividing again. An ordinary field because a property never serializes.
    progresso: float

    @classmethod
    def de_contagens(
        cls, semana: int, pessoa: str, atribuidos: int, revisados: int, por_hora: float
    ) -> Self:
        """Build one reviewer's progress, deriving everything from two counts.

        Args:
            semana: The week being reviewed.
            pessoa: Whose slice this is.
            atribuidos: Documents drawn for this person.
            revisados: Documents this person has answered.
            por_hora: Hours one review costs, from the policy.

        Returns:
            The progress with the remainder, the hours and the share filled in.
        """
        restantes = atribuidos - revisados
        return cls(
            semana=semana,
            pessoa=pessoa,
            atribuidos=atribuidos,
            revisados=revisados,
            restantes=restantes,
            horas_feitas=revisados * por_hora,
            horas_restantes=restantes * por_hora,
            progresso=revisados / atribuidos if atribuidos else 0.0,
        )


@dataclass(frozen=True, slots=True)
class CriterioDaSemana:
    """How often one checklist item failed, inside one document type."""

    tipo: str
    criterio: str
    n_revisado: int
    n_reprovado: int
    taxa: float
    intervalo: Intervalo


@dataclass(frozen=True, slots=True)
class ReprovacaoDoTipo:
    """How the refusals of one type break down, which decides what to do about them.

    A document failing one item and a document failing every item are different
    operational problems that read the same as "Não Ok": the first is a missing
    piece and gets an instruction to the client, the second is a document that is
    not there at all and gets blocked.
    """

    tipo: str
    n_revisado: int
    n_reprovado: int
    por_um_criterio: int
    por_todos: int
    #: Recusados sem nenhum criterio respondido. Existe para a soma fechar com
    #: `n_reprovado`, em vez de a diferenca sumir sem explicacao.
    sem_criterio: int
