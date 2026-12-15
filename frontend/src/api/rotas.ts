/** One function per route. Nothing else lives here. */

import { apenasCego, type ItemDaFila, type Revelacao, type TipoDocumento } from "./cego";
import { consulta, pedir, urlDaApi } from "./cliente";
import type { components } from "./esquema";

export type Semana = components["schemas"]["Semana"];
export type Estrato = components["schemas"]["Estrato"];
export type LinhaDoPlano = components["schemas"]["LinhaDoPlano"];
export type PlanoDaSemana = components["schemas"]["PlanoDaSemana"];
export type LoteSorteado = components["schemas"]["LoteSorteado"];
export type PainelDaSemana = components["schemas"]["PainelDaSemana"];
export type Estimativa = components["schemas"]["Estimativa"];
export type Cobertura = components["schemas"]["Cobertura"];
export type Pessoa = components["schemas"]["PessoaNaTela"];
export type MeuTrabalho = components["schemas"]["MeuTrabalho"];
export type MatrizDeConfusao = components["schemas"]["MatrizDeConfusao"];
/** The policy as the API always sends it: the four blocks are never absent. */
export type ConfiguracaoAuditoria = Required<components["schemas"]["ConfiguracaoAuditoria"]>;
export type RegraDeAmostra = components["schemas"]["RegraDeAmostra"];
export type Elegibilidade = components["schemas"]["Elegibilidade"];
export type Metas = components["schemas"]["Metas"];
export type RevisaoFeita = components["schemas"]["RevisaoFeita"];
export type CriterioDaSemana = components["schemas"]["CriterioDaSemana"];
export type Intervalo = components["schemas"]["Intervalo"];
export type ReprovacaoDoTipo = components["schemas"]["ReprovacaoDoTipo"];
export type Custos = components["schemas"]["Custos"];
export type ModoDeAmostra = RegraDeAmostra["modo"];

/** List the ingested weeks with the count per predicted type and arm. */
export function listarSemanas(): Promise<Semana[]> {
  return pedir<Semana[]>("/semanas");
}

/** Return the most recent week that has data. */
export async function obterSemanaAtual(): Promise<number> {
  const corpo = await pedir<{ semana: number }>("/semanas/atual");
  return corpo.semana;
}

/** Preview what the week's draw would take, under the policy in force. */
export function obterPlano(semana: number): Promise<PlanoDaSemana> {
  return pedir<PlanoDaSemana>(`/semanas/${semana}/plano`);
}

/** Return the week's measured quantities, each one named and tested in the domain. */
export function obterMetricas(semana: number): Promise<PainelDaSemana> {
  return pedir<PainelDaSemana>(`/semanas/${semana}/metricas`);
}

/** Draw the week's sample, committing to the seed before it runs. */
export function rodarJobSemanal(semana: number, semente?: number): Promise<LoteSorteado> {
  return pedir<LoteSorteado>(`/jobs/semanal${consulta({ semana, semente })}`, {
    method: "POST",
  });
}

/** Return what the AI said against what the reviewers found, weighted by the design. */
export function obterMatriz(semana: number): Promise<MatrizDeConfusao> {
  return pedir<MatrizDeConfusao>(`/semanas/${semana}/matriz`);
}

/** Return one reviewer's own progress. It carries nothing the AI produced. */
export function obterMeuTrabalho(semana: number, responsavel: string): Promise<MeuTrabalho> {
  return pedir<MeuTrabalho>(`/semanas/${semana}/meu-trabalho${consulta({ responsavel })}`);
}

/** List who can sign in, with the role that decides what each one sees. */
export function listarPessoas(): Promise<Pessoa[]> {
  return pedir<Pessoa[]>("/pessoas");
}

/** Return one person, to restore a session from a stored id. */
export function obterPessoa(identificador: string): Promise<Pessoa> {
  return pedir<Pessoa>(`/pessoas/${encodeURIComponent(identificador)}`);
}

/**
 * Return the next documents to review, with every AI field stripped at the edge.
 *
 * The slice is per reviewer on purpose: two analysts landing on the same document
 * would destroy the double review, which is the only thing that measures the
 * reviewer's own error.
 */
export async function obterFila(semana: number, responsavel: string, limite = 20): Promise<ItemDaFila[]> {
  const bruto = await pedir<unknown[]>(`/semanas/${semana}/fila${consulta({ limite, responsavel })}`);
  // The image path is relative to the API, so it is resolved against the proxy here
  // rather than inside a component that has no business knowing where the API is.
  return bruto.map(apenasCego).map((i) => ({ ...i, url_imagem: urlDaApi(i.url_imagem) }));
}

/** What the reviewer filled beside the type: the checklist and the document verdict. */
export type RespostaDaRevisao = {
  veredito?: string;
  comentario?: string;
  criterios?: Record<string, string>;
};

/** Record a blind answer and only then receive what the AI had said. */
export function enviarRevisao(
  amostra_id: number,
  resposta: TipoDocumento,
  autor: string,
  corpo?: RespostaDaRevisao,
): Promise<Revelacao> {
  return pedir<Revelacao>(`/revisoes${consulta({ amostra_id, resposta, autor })}`, {
    method: "POST",
    body: JSON.stringify(corpo ?? {}),
  });
}

/** The checklist each type is reviewed against, read from the API so there is one list. */
export function obterCriterios(): Promise<Record<string, string[]>> {
  return pedir<Record<string, string[]>>("/criterios");
}

/** Return the audit policy in force. */
export function lerConfig(): Promise<ConfiguracaoAuditoria> {
  return pedir<ConfiguracaoAuditoria>("/config");
}

/** Record a new audit policy, keeping the previous ones readable. */
export function salvarConfig(nova: ConfiguracaoAuditoria): Promise<ConfiguracaoAuditoria> {
  return pedir<ConfiguracaoAuditoria>("/config", {
    method: "PUT",
    body: JSON.stringify(nova),
  });
}

/** List what this reviewer already answered. Carries no prediction. */
export async function obterRevisoesFeitas(semana: number, responsavel: string): Promise<RevisaoFeita[]> {
  const feitas = await pedir<RevisaoFeita[]>(
    `/semanas/${semana}/minhas-revisoes${consulta({ responsavel })}`,
  );
  return feitas.map((r) => ({ ...r, url_imagem: urlDaApi(r.url_imagem) }));
}

/** Erase a week's draw so it can be run again. Rehearsal only; destroys the reviews. */
export function apagarLote(semana: number): Promise<{ revisoes_apagadas: number }> {
  return pedir<{ revisoes_apagadas: number }>(`/semanas/${semana}/lote`, { method: "DELETE" });
}

/** One panel per measured week, oldest first. Weeks with no review are absent. */
export function obterSerie(de?: number, ate?: number): Promise<PainelDaSemana[]> {
  return pedir<PainelDaSemana[]>(`/metricas${consulta({ de, ate })}`);
}

/** How far each reviewer got with their own slice. Carries nothing about the AI. */
export function obterRevisores(semana: number): Promise<MeuTrabalho[]> {
  return pedir<MeuTrabalho[]>(`/semanas/${semana}/revisores`);
}

/** How often each checklist item failed this week, per document type. */
export function obterCriteriosDaSemana(semana: number): Promise<CriterioDaSemana[]> {
  return pedir<CriterioDaSemana[]>(`/semanas/${semana}/criterios`);
}

/** How each type's refusals split between a missing piece and a missing document. */
export function obterReprovacoes(semana: number): Promise<ReprovacaoDoTipo[]> {
  return pedir<ReprovacaoDoTipo[]>(`/semanas/${semana}/reprovacoes`);
}
