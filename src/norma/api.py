"""The Dona Norma API. Routes are thin: they validate, call a use case and return.

The audited AI is never imported here. Dona Norma only knows the input contract.
"""

import os
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.responses import FileResponse, JSONResponse
from pydantic import BaseModel

from norma.adaptadores import configuracao, db, documentos
from norma.adaptadores.contrato_entrada import ContratoPredicao, RespostaDaRevisao
from norma.aplicacao import metricas as calculo_metricas
from norma.aplicacao import predicoes, revisar, sortear
from norma.aplicacao.planejar import planejar
from norma.dominio.configuracao_auditoria import ConfiguracaoAuditoria
from norma.dominio.contrato import ResumoIngestao
from norma.dominio.criterios import CRITERIOS_POR_TIPO
from norma.dominio.erros import (
    EntradaInvalida,
    ErroDominio,
    ForaDoEscopo,
    JaRevisado,
    NaoEncontrado,
)
from norma.dominio.medidas import MatrizDeConfusao, PainelDaSemana, ResultadoDeriva
from norma.dominio.pessoas import ELENCO, PessoaNaTela, pessoa
from norma.dominio.plano import LoteSorteado, PlanoDaSemana, Semana
from norma.dominio.revisao import (
    CriterioDaSemana,
    ItemDaFila,
    MeuTrabalho,
    ReprovacaoDoTipo,
    Revelacao,
    RevisaoFeita,
)

RAIZ_DOCUMENTOS = os.environ.get("DOCUMENTOS_DIR", "data/docs")

_STATUS: dict[type[ErroDominio], int] = {
    EntradaInvalida: 400,
    NaoEncontrado: 404,
    ForaDoEscopo: 403,
    JaRevisado: 409,
}


class LoteDePredicoes(BaseModel):
    """The body of POST /predicoes."""

    predicoes: list[ContratoPredicao]


@asynccontextmanager
async def _ciclo(_app: FastAPI) -> AsyncIterator[None]:
    """Create the schema before serving the first request."""
    db.criar_esquema()
    yield


def criar_app() -> FastAPI:
    """Build the application with its routes and the single error handler."""
    app = FastAPI(
        lifespan=_ciclo,
        title="Dona Norma",
        description=(
            "Auditoria continua da qualidade de uma IA de documentos de terceiros. "
            "A IA auditada nao e o projeto."
        ),
        version="0.1.0",
    )

    @app.exception_handler(ErroDominio)
    async def tratar(_request: object, exc: ErroDominio) -> JSONResponse:
        return JSONResponse(
            status_code=_STATUS.get(type(exc), 400),
            content={"erro": type(exc).__name__, "detalhe": str(exc)},
        )

    @app.get("/health", tags=["operacional"])
    def health() -> dict[str, str]:
        """Report that the process is alive."""
        return {"status": "ok"}

    @app.post("/predicoes", tags=["contrato"])
    def receber_predicoes(corpo: LoteDePredicoes) -> ResumoIngestao:
        """Receive predictions in the input contract."""
        return predicoes.ingerir_predicoes(corpo.predicoes)

    @app.get("/semanas", tags=["painel"])
    def semanas() -> list[Semana]:
        """List the ingested weeks with the count per predicted type and arm."""
        return predicoes.listar_semanas()

    @app.get("/semanas/atual", tags=["painel"])
    def semana_atual() -> dict[str, int]:
        """Return the most recent week with data, so the panel opens on it.

        The panel should land on something real, not on an empty week the person
        has to guess their way out of.
        """
        semanas = documentos.semanas_ingeridas()
        if not semanas:
            raise NaoEncontrado("nenhuma semana foi ingerida ainda")
        return {"semana": semanas[-1]}

    @app.get("/semanas/{semana}/plano", tags=["painel"])
    def plano(semana: int) -> PlanoDaSemana:
        """Preview what the week's draw would take, under the policy in force."""
        config = configuracao.ler()
        populacao = documentos.populacao_por_tipo(semana, config.elegibilidade)
        no_braco = documentos.populacao_do_braco(semana, config.amostra.braco_do_piso)
        return planejar(semana, populacao, config, populacao_do_braco_com_piso=no_braco)

    @app.post("/jobs/semanal", tags=["operacional"])
    def job_semanal(semana: int, semente: int | None = None) -> LoteSorteado:
        """Draw the week's sample, committing to the seed before it runs."""
        return sortear.sortear_lote(semana, configuracao.ler(), semente)

    @app.delete("/semanas/{semana}/lote", tags=["operacional"])
    def apagar_lote(semana: int) -> dict[str, int]:
        """Erase a week's draw so it can be run again. Rehearsal only.

        Redrawing throws away the seed commitment that makes the first draw
        evidence rather than a claim, so this is a demonstration control and the
        panel labels it as one.
        """
        return {"revisoes_apagadas": sortear.apagar_lote(semana)}

    @app.get("/pessoas", tags=["acesso"])
    def pessoas() -> list[PessoaNaTela]:
        """List who can sign in, with the role that decides what each one sees."""
        return [p.na_tela() for p in ELENCO if not p.maquina]

    @app.get("/pessoas/{identificador}", tags=["acesso"])
    def quem(identificador: str) -> PessoaNaTela:
        """Return one person, to restore a session from a stored id."""
        encontrada = pessoa(identificador)
        if encontrada is None:
            raise NaoEncontrado(f"pessoa {identificador!r} nao existe")
        return encontrada.na_tela()

    @app.get("/semanas/{semana}/fila", tags=["revisao"])
    def fila(semana: int, limite: int = 20, responsavel: str = "") -> list[ItemDaFila]:
        """Return the next documents to review, without anything the AI said.

        A reviewer gets only their own slice: two people reviewing the same
        document would destroy the double review that measures reviewer error.
        """
        return revisar.listar_fila(semana, limite, responsavel)

    @app.get("/semanas/{semana}/criterios", tags=["painel"])
    def criterios_da_semana(semana: int) -> list[CriterioDaSemana]:
        """How often each checklist item failed, per document type.

        The rate comes from the reviewed sample, so it travels with its interval.
        """
        return revisar.criterios_da_semana(semana, configuracao.ler().amostra.nivel)

    @app.get("/semanas/{semana}/reprovacoes", tags=["painel"])
    def reprovacoes(semana: int) -> list[ReprovacaoDoTipo]:
        """Split each type's refusals between a missing piece and a missing document."""
        return revisar.reprovacoes_da_semana(semana)

    @app.get("/semanas/{semana}/revisores", tags=["revisao"])
    def revisores(semana: int) -> list[MeuTrabalho]:
        """Report how far each reviewer got with their own slice.

        The week's total hides who is behind: 95 of 95 reads the same whether two
        people split it evenly or one carried all of it.
        """
        config = configuracao.ler()
        return revisar.trabalho_dos_revisores(semana, config.custos.minutos_por_documento)

    @app.get("/semanas/{semana}/minhas-revisoes", tags=["revisao"])
    def minhas_revisoes(semana: int, responsavel: str = "") -> list[RevisaoFeita]:
        """List what this reviewer already answered, with their answer and nothing else.

        The AI's prediction is not repeated here: it was revealed once, when each
        review was recorded, and a list that showed it again would be a running
        score of the AI in the one role that must not read one.
        """
        return revisar.listar_revisoes_feitas(semana, responsavel)

    @app.get("/semanas/{semana}/meu-trabalho", tags=["revisao"])
    def meu_trabalho(semana: int, responsavel: str) -> MeuTrabalho:
        """Report one reviewer's own progress, with nothing about the AI."""
        config = configuracao.ler()
        return revisar.meu_trabalho(semana, responsavel, config.custos.minutos_por_documento)

    @app.get("/criterios", tags=["revisao"])
    def criterios() -> dict[str, list[str]]:
        """List what a reviewer checks in each document type.

        The panel reads the list from here rather than carrying its own copy, so
        the checklist the person answers is the same one the API validates.
        """
        return {tipo: list(lista) for tipo, lista in CRITERIOS_POR_TIPO.items()}

    @app.post("/revisoes", tags=["revisao"])
    def gravar_revisao(
        amostra_id: int,
        resposta: str,
        autor: str = "analista",
        corpo: RespostaDaRevisao | None = None,
    ) -> Revelacao:
        """Record a blind answer and only then reveal the AI's prediction.

        The checklist comes in the body and stays optional, so a client that only
        answers the type keeps working.
        """
        return revisar.registrar_revisao(
            amostra_id,
            resposta,
            autor,
            veredito=corpo.veredito if corpo else None,
            comentario=corpo.comentario if corpo else None,
            criterios=corpo.criterios if corpo else None,
        )

    @app.get("/documentos/{documento_id}", tags=["revisao"])
    def documento(documento_id: str) -> FileResponse:
        """Serve the scanned page the reviewer is looking at."""
        caminho = Path(RAIZ_DOCUMENTOS) / f"{documento_id}.jpg"
        if not caminho.is_file():
            raise NaoEncontrado(f"documento {documento_id} nao encontrado")
        return FileResponse(caminho, media_type="image/jpeg")

    @app.get("/semanas/{semana}/metricas", tags=["painel"])
    def metricas(semana: int) -> PainelDaSemana:
        """Return the week's four named quantities, with intervals and status."""
        return calculo_metricas.calcular(semana, configuracao.ler())

    @app.get("/metricas", tags=["painel"])
    def serie(de: int | None = None, ate: int | None = None) -> list[PainelDaSemana]:
        """Return one panel per measured week, so a trend can be drawn at all.

        Weeks with no review are left out rather than plotted as zero: nothing was
        measured there, and a zero would read as a week the AI got entirely wrong.
        """
        return calculo_metricas.calcular_serie(configuracao.ler(), de, ate)

    @app.get("/semanas/{semana}/deriva", tags=["painel"])
    def deriva(semana: int, contra: int) -> ResultadoDeriva:
        """Say whether the decision profile moved between two weeks, and if it matters.

        Significance alone would fire on movements nobody would act on, so the
        verdict asks for both a small p and an effect above the policy's Cramér's V.
        """
        return calculo_metricas.deriva(semana, contra, configuracao.ler())

    @app.get("/semanas/{semana}/matriz", tags=["painel"])
    def matriz(semana: int) -> MatrizDeConfusao:
        """Return the week's confusion matrix, weighted by the sampling design."""
        return calculo_metricas.matriz(semana)

    @app.get("/config", tags=["admin"])
    def ler_config() -> ConfiguracaoAuditoria:
        """Return the audit policy in force."""
        return configuracao.ler()

    @app.put("/config", tags=["admin"])
    def salvar_config(nova: ConfiguracaoAuditoria, ator: str = "analista") -> ConfiguracaoAuditoria:
        """Record a new audit policy, keeping the previous ones readable."""
        return configuracao.salvar(nova, ator)

    return app


app = criar_app()
