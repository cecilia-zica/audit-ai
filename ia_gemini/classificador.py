"""Translates a Gemini answer into the shape Dona Norma already understands.

This module exists so that `servico.py` can return exactly what the DiT service
returns. That symmetry is the point of the whole folder: Dona Norma never learns
which model answered.

One honest warning, which belongs in the code and not only in the README: the
confidence a language model reports about itself is NOT a calibrated probability.
The DiT's confidence is a softmax over classes it was trained on; this one is a
number the model wrote because it was asked to. They are different quantities,
so the operating point of one never transfers to the other. `versao_motor`
records which kind it is, and Dona Norma treats each reader version separately.
"""

from typing import Any

from ia_gemini import cliente

TIPOS = ("invoice", "form", "letter", "memo", "resume", "budget")

VERSAO_LEITOR = f"gemini:{cliente.MODELO}"
VERSAO_MOTOR = "confianca-autorrelatada-v1"

INSTRUCAO = (
    "Você classifica documentos escaneados. Responda qual dos tipos listados "
    "descreve melhor esta página e quão confiante você está, de 0 a 1. "
    "Use 'confianca' baixa quando a imagem estiver ilegível ou ambígua. "
    "Responda apenas o JSON pedido."
)

ESQUEMA: dict[str, Any] = {
    "type": "OBJECT",
    "properties": {
        "tipo": {"type": "STRING", "enum": list(TIPOS)},
        "confianca": {"type": "NUMBER"},
    },
    "required": ["tipo", "confianca"],
}


def classificar_imagem(imagem: bytes) -> dict[str, object]:
    """Classify one document page and report it in the DiT service's shape.

    Args:
        imagem: The scanned page, as JPEG or PNG bytes.

    Returns:
        The predicted type, the self-reported confidence clamped to [0, 1], and
        the two model versions, ready to be mapped onto the input contract.
    """
    bruto = cliente.perguntar(imagem, INSTRUCAO, ESQUEMA)
    resposta = _ler(bruto)

    return {
        "tipo": resposta["tipo"],
        "confianca": min(1.0, max(0.0, float(resposta["confianca"]))),
        "versao_leitor": VERSAO_LEITOR,
        "versao_motor": VERSAO_MOTOR,
    }


def _ler(bruto: dict) -> dict:
    """Pull the JSON answer out of the API envelope, failing loudly if it is not there."""
    import json

    try:
        texto = bruto["candidates"][0]["content"]["parts"][0]["text"]
    except (KeyError, IndexError) as erro:
        raise ValueError(f"resposta do Gemini sem conteudo utilizavel: {bruto}") from erro

    resposta = json.loads(texto)
    if resposta.get("tipo") not in TIPOS:
        raise ValueError(f"tipo fora da lista auditada: {resposta.get('tipo')!r}")
    return resposta
