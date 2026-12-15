"""The second audited AI, behind its own API.

Deliberately a mirror of ia_auditada/servico.py: same route, same response
fields, different port. Dona Norma cannot tell the two apart, and that is the
whole demonstration.
"""

from fastapi import FastAPI, UploadFile

from ia_gemini import classificador

app = FastAPI(
    title="IA auditada (Gemini)",
    description="Segunda IA sob auditoria. Nao faz parte da Dona Norma.",
    version="1.0.0",
)


@app.get("/health")
def health() -> dict[str, str]:
    """Report that the service is alive and which model answers."""
    return {"status": "ok", "modelo": classificador.VERSAO_LEITOR}


@app.post("/classificar")
async def classificar(arquivo: UploadFile) -> dict[str, object]:
    """Classify the uploaded document image."""
    return classificador.classificar_imagem(await arquivo.read())
