"""The operating point: where the confidence score turns into an arm.

This belongs to the audited AI, not ta Dona Norma. The product never decides an
arm — it reads `limiar_vigente` from the contract as text and reports what the AI
did under it. Keeping a second copy inside the product would invite the two to
drift apart, and the audit would be measuring a threshold nobody applied.

This is the only place that maps confidence to a decision. The simulated AI
service and the dashboard both read it, so the demo cannot drift between the
number shown and the number used.
"""

from dataclasses import dataclass
from typing import Literal

Braco = Literal["aceito_auto", "revisao_humana", "recusado_auto"]


@dataclass(frozen=True, slots=True)
class PontoDeOperacao:
    """The two cuts that split the confidence axis into three arms."""

    aceite: float = 0.90
    recusa: float = 0.60

    def braco(self, confianca: float) -> Braco:
        """Return the arm this confidence falls into."""
        if confianca >= self.aceite:
            return "aceito_auto"
        if confianca >= self.recusa:
            return "revisao_humana"
        return "recusado_auto"

    def rotulo(self) -> str:
        """Describe the operating point for the audit trail."""
        return f"aceite>={self.aceite:.2f};recusa<{self.recusa:.2f}"


PONTO_PADRAO = PontoDeOperacao()
