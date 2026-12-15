"""Who is using the audit, and what that changes.

The role is not decoration. An analyst reviews a personal slice of the sample and
must never see the same document twice; a manager changes the policy and reads the
panel. Mixing the two would break the measurement: if one person could review every
document, the double review that measures the reviewer's own error would have no
second reviewer to compare against.

Authentication itself is deliberately not here. What the product needs is the
identity of whoever acted, so the trail can say who did what. Where that identity
comes from — a picked name, Google, a corporate directory — is a detail of the edge.
"""

from dataclasses import dataclass
from typing import Literal

Papel = Literal["analista", "gestor", "auditor"]

# As abas que cada papel enxerga, e o motivo de cada recorte.
#
# O analista nao ve as metricas da IA, e isso nao e privilegio: e validade de
# medicao. Quem sabe que a IA acerta 94% em memorando revisa o proximo memorando
# com essa expectativa na cabeca, e a revisao deixa de ser cega. Pela mesma razao
# ele nao ve a politica: mudar a regra no meio da propria fila e o jeito mais
# simples de produzir um numero que agrada.
#
# O analista tem uma aba so dele, "trabalho", que responde o que ele precisa saber:
# quanto ja revisei, quanto falta, em que ritmo.
ABAS_POR_PAPEL: dict[Papel, tuple[str, ...]] = {
    "analista": ("fila", "trabalho"),
    "gestor": ("plano", "metricas", "admin"),
    "auditor": ("metricas",),
}

# O que cada aba mostra, para o painel nao precisar deduzir.
TITULO_DA_ABA: dict[str, str] = {
    "fila": "Minha fila",
    "trabalho": "Meu trabalho",
    "plano": "Plano e revisão",
    "metricas": "Métricas",
    "admin": "Admin",
}

DESCRICAO_DO_PAPEL: dict[Papel, str] = {
    "analista": "Revisa a própria fatia, às cegas. Não vê o desempenho da IA.",
    "gestor": "Define a política e lê o painel inteiro.",
    "auditor": "Lê os números e a trilha, sem mudar nada.",
}


@dataclass(frozen=True, slots=True)
class Pessoa:
    """Someone who acts on the audit, human or machine.

    Attributes:
        id: Stable identifier, used in the trail and to slice the queue.
        nome: What the panel shows.
        papel: What this person may see and do.
        maquina: True for the AI's own fixed user, so the trail can separate what
            the machine did from what a person did.
    """

    id: str
    nome: str
    papel: Papel
    maquina: bool = False

    @property
    def abas(self) -> tuple[str, ...]:
        """Return the tabs this person may open."""
        return ABAS_POR_PAPEL[self.papel]

    def pode(self, aba: str) -> bool:
        """Report whether this person may open one tab."""
        return aba in self.abas

    @property
    def descricao(self) -> str:
        """Return the one-line description of what this role does."""
        return DESCRICAO_DO_PAPEL[self.papel]

    def na_tela(self) -> "PessoaNaTela":
        """Return this person as the panel reads them."""
        return PessoaNaTela(
            id=self.id,
            nome=self.nome,
            papel=self.papel,
            descricao=self.descricao,
            abas=self.abas,
            titulos={aba: TITULO_DA_ABA[aba] for aba in self.abas},
        )


@dataclass(frozen=True, slots=True)
class PessoaNaTela:
    """What the panel needs to know about whoever is signed in.

    The role's consequences — which tabs open, what the role does — are resolved
    here instead of in the client, so the rule lives in one place and the screen
    only renders what it is told.
    """

    id: str
    nome: str
    papel: Papel
    descricao: str
    abas: tuple[str, ...]
    titulos: dict[str, str]


# O elenco da demonstracao. A IA tem usuario proprio para que a trilha nunca confunda
# o que a maquina fez com o que uma pessoa fez.
ELENCO: tuple[Pessoa, ...] = (
    Pessoa(id="cecilia", nome="Cecilia Zica", papel="gestor"),
    Pessoa(id="ezequiel", nome="Ezequiel Medeiros", papel="analista"),
    Pessoa(id="simone", nome="Simone Camargo", papel="analista"),
    Pessoa(id="alessandra", nome="Alessandra Mazzochi", papel="auditor"),
    Pessoa(id="ia", nome="IA auditada", papel="auditor", maquina=True),
)

POR_ID: dict[str, Pessoa] = {p.id: p for p in ELENCO}

# Quem recebe fatia da fila: os analistas, que sao quem revisa as cegas. O gestor
# recebia fatia sem ter aba de fila para abri-la, entao a parte dele ficava parada.
REVISORES: tuple[Pessoa, ...] = tuple(p for p in ELENCO if p.papel == "analista")


def pessoa(identificador: str) -> Pessoa | None:
    """Return the person with this id, or None when nobody has it."""
    return POR_ID.get(identificador)


def responsavel_por(ordem: int) -> str:
    """Return which reviewer owns the sampled document at this position.

    The sample is dealt round-robin so every reviewer gets a comparable slice of
    every stratum. Dealing by block would give one person all the easy types.
    """
    return REVISORES[ordem % len(REVISORES)].id
