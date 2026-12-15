"""What a reviewer checks in each document type, before giving the verdict.

This is product content, not demonstration data: the list is what the person who
reviews actually sees. It lives here, in the domain, because the API validates
against it — two lists, one per language, would drift on the first change.

The lists mirror the audit spreadsheet the team already runs by hand, where each
type is a tab with one column per criterion, answered Ok or Não Ok.
"""

from typing import Literal

Veredito = Literal["ok", "nao_ok"]

CRITERIOS_POR_TIPO: dict[str, tuple[str, ...]] = {
    "invoice": (
        "Emitente e CNPJ presentes",
        "Número e data de emissão legíveis",
        "Valor total presente",
        "Discriminação dos itens completa",
    ),
    "form": (
        "Todos os campos obrigatórios preenchidos",
        "Assinatura presente",
        "Data dentro do prazo",
        "Sem rasura nos campos de valor",
    ),
    "letter": (
        "Remetente identificado",
        "Destinatário identificado",
        "Data presente",
        "Assinatura presente",
    ),
    "memo": (
        "Origem e destino identificados",
        "Assunto declarado",
        "Data presente",
        "Numeração interna presente",
    ),
    "resume": (
        "Nome e contato presentes",
        "Experiência com datas",
        "Formação declarada",
        "Sem período em branco maior que um ano",
    ),
    "budget": (
        "Fornecedor e CNPJ presentes",
        "Validade da proposta declarada",
        "Itens com preço unitário",
        "Valor total confere com a soma",
    ),
}


def criterios_de(tipo: str) -> tuple[str, ...]:
    """Return the checklist of a predicted type, empty when the type has none."""
    return CRITERIOS_POR_TIPO.get(tipo, ())
