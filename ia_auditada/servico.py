"""The audited AI, behind its own API. This is NOT the project.

A DiT model from Microsoft, trained on 400k scanned documents, running on the CPU.
Dona Norma never imports this module: it only reads what POST /classificar returns,
through the input contract. Swap this service for any other and the panel does not change.
"""

import io
from functools import lru_cache

import torch
from fastapi import FastAPI, UploadFile
from PIL import Image
from transformers import AutoImageProcessor, AutoModelForImageClassification

MODELO = "microsoft/dit-base-finetuned-rvlcdip"
VERSAO_LEITOR = "dit-base-rvlcdip"
VERSAO_MOTOR = "confianca-v1"

# O produto audita 6 dos 16 tipos do modelo; o resto e redistribuido fora desse recorte.
TIPOS = ("invoice", "form", "letter", "memo", "resume", "budget")


@lru_cache
def _carregar() -> tuple[object, object]:
    processador = AutoImageProcessor.from_pretrained(MODELO)
    modelo = AutoModelForImageClassification.from_pretrained(MODELO)
    modelo.eval()
    return processador, modelo


def classificar_imagem(imagem: Image.Image) -> dict[str, object]:
    """Classify one document image and report the label with its confidence.

    Args:
        imagem: The scanned page.

    Returns:
        The predicted type, the confidence renormalised over the audited types,
        and the model versions, ready to be mapped onto the input contract.
    """
    processador, modelo = _carregar()
    entradas = processador(images=imagem.convert("RGB"), return_tensors="pt")
    with torch.no_grad():
        logits = modelo(**entradas).logits
    probabilidades = logits.softmax(-1)[0]

    # O rotulo sai dos tipos auditados, mas a confianca e a crua, sobre as 16 classes.
    # Renormalizar sobre as 6 infla o numero e empurra quase tudo para o braco aceito.
    indices = [i for i, nome in modelo.config.id2label.items() if nome in TIPOS]
    melhor = max(indices, key=lambda i: float(probabilidades[i]))

    return {
        "tipo": modelo.config.id2label[melhor],
        "confianca": float(probabilidades[melhor]),
        "versao_leitor": VERSAO_LEITOR,
        "versao_motor": VERSAO_MOTOR,
    }


app = FastAPI(
    title="IA auditada (DiT)",
    description="Modelo de terceiros sob auditoria. Nao faz parte da Dona Norma.",
    version="1.0.0",
)


@app.get("/health")
def health() -> dict[str, str]:
    """Report that the model service is alive."""
    return {"status": "ok", "modelo": MODELO}


@app.post("/classificar")
async def classificar(arquivo: UploadFile) -> dict[str, object]:
    """Classify the uploaded document image."""
    imagem = Image.open(io.BytesIO(await arquivo.read()))
    return classificar_imagem(imagem)
