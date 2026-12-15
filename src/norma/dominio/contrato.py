"""The vocabulary every layer shares: the three arms and the six audited types.

The HTTP shape the audited AI posts used to live here too. It moved to
`adaptadores/contrato_entrada.py`, because a request body is a fact of the edge
and keeping pydantic out of the domain is what lets the layering contract say so.

`ResumoIngestao` is the receipt of that door, and it lives here rather than with
the measurements: it counts what arrived, it does not measure anything.
"""

from dataclasses import dataclass
from typing import Literal

Braco = Literal["aceito_auto", "revisao_humana", "recusado_auto"]
TipoSaida = Literal["rotulo", "campos", "descricao"]

TIPOS = ("invoice", "form", "letter", "memo", "resume", "budget")


@dataclass(frozen=True, slots=True)
class ResumoIngestao:
    """How many predictions were stored and how many were already known."""

    gravadas: int
    repetidas: int
