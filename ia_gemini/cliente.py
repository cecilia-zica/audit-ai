"""The only module that talks to the network.

Kept raw on purpose: the REST call is about fifteen lines, while the official SDK
would add a dependency and a version to keep up with. Everything the Gemini API
needs to know lives here; everything Dona Norma needs to know lives next door in
`classificador.py`.
"""

import base64
import os

import requests

RAIZ = "https://generativelanguage.googleapis.com/v1beta/models"
MODELO = os.environ.get("GEMINI_MODELO", "gemini-2.5-flash-lite")


class SemChave(RuntimeError):
    """GEMINI_API_KEY is not set, so no call can be made."""


def _chave() -> str:
    chave = os.environ.get("GEMINI_API_KEY", "").strip()
    if not chave:
        raise SemChave(
            "defina GEMINI_API_KEY no ambiente. "
            "A chave sai de https://aistudio.google.com/apikey, no plano gratuito."
        )
    return chave


def perguntar(imagem: bytes, instrucao: str, esquema: dict, tempo_limite: int = 60) -> dict:
    """Send one image plus one instruction and return the raw API response.

    Args:
        imagem: The document page, as JPEG or PNG bytes.
        instrucao: The prompt describing what to answer.
        esquema: A responseSchema, so the model answers JSON instead of prose.
        tempo_limite: Seconds to wait before giving up.

    Returns:
        The decoded JSON body exactly as the API returned it. Reading it is the
        caller's job, because what counts as an answer is a Dona Norma decision,
        not a transport decision.
    """
    corpo = {
        "contents": [
            {
                "parts": [
                    {"inline_data": {"mime_type": "image/jpeg", "data": _b64(imagem)}},
                    {"text": instrucao},
                ]
            }
        ],
        "generationConfig": {
            "temperature": 0,
            "responseMimeType": "application/json",
            "responseSchema": esquema,
        },
    }
    # A chave vai no cabecalho, e nao na query string: a URL inteira aparece em log
    # de servidor, em proxy e em rastro de excecao, e levaria a credencial junto.
    resposta = requests.post(
        f"{RAIZ}/{MODELO}:generateContent",
        headers={"x-goog-api-key": _chave()},
        json=corpo,
        timeout=tempo_limite,
    )
    resposta.raise_for_status()
    return resposta.json()


def _b64(dados: bytes) -> str:
    return base64.b64encode(dados).decode("ascii")
