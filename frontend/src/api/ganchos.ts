/** One hook per route, with the invalidations each mutation owes.
 *
 * Every query key carries the source, so switching to the demonstration mode and
 * back never serves one mode's numbers under the other mode's banner.
 */

import { useMutation, useQuery, useQueryClient, type UseMutationResult } from "@tanstack/react-query";

import {
  configDeExemplo,
  filaDeExemplo,
  matrizDeExemplo,
  metricasDeExemplo,
  planoDeExemplo,
  revelacaoDeExemplo,
  criteriosDeExemplo,
  reprovacoesDeExemplo,
  revisoresDeExemplo,
  semanasDeExemplo,
  trabalhoDeExemplo,
} from "../demonstracao/exemplos";
import type { Revelacao, TipoDocumento } from "./cego";
import { useFonte } from "./fonte";
import * as rotas from "./rotas";

export function useSemanas() {
  const fonte = useFonte();
  return useQuery({
    queryKey: ["semanas", fonte],
    queryFn: fonte === "demonstracao" ? async () => semanasDeExemplo() : rotas.listarSemanas,
  });
}

/** The week the panel opens on, so it never opens on a week with nothing in it. */
export function useSemanaAtual() {
  return useQuery({ queryKey: ["semana-atual"], queryFn: rotas.obterSemanaAtual, staleTime: 60_000 });
}

export function usePlano(semana: number) {
  const fonte = useFonte();
  return useQuery({
    queryKey: ["plano", fonte, semana],
    queryFn: fonte === "demonstracao" ? async () => planoDeExemplo(semana) : () => rotas.obterPlano(semana),
  });
}

/**
 * The week's measured quantities.
 *
 * `habilitado` is a blindness control, not an optimisation: a role without the
 * Métricas tab must not pull the AI's performance into their browser, because a
 * reviewer who knows the score stops reviewing blind.
 */
export function useMetricas(semana: number, habilitado = true) {
  const fonte = useFonte();
  return useQuery({
    queryKey: ["metricas", fonte, semana],
    queryFn: fonte === "demonstracao" ? async () => metricasDeExemplo(semana) : () => rotas.obterMetricas(semana),
    enabled: habilitado,
  });
}

export function useMatriz(semana: number) {
  const fonte = useFonte();
  return useQuery({
    queryKey: ["matriz", fonte, semana],
    queryFn: fonte === "demonstracao" ? async () => matrizDeExemplo() : () => rotas.obterMatriz(semana),
  });
}

export function useFila(semana: number, responsavel: string, limite = 20) {
  const fonte = useFonte();
  return useQuery({
    queryKey: ["fila", fonte, semana, responsavel, limite],
    queryFn:
      fonte === "demonstracao"
        ? async () => filaDeExemplo(semana)
        : () => rotas.obterFila(semana, responsavel, limite),
  });
}

export function useMeuTrabalho(semana: number, responsavel: string) {
  const fonte = useFonte();
  return useQuery({
    queryKey: ["meu-trabalho", fonte, semana, responsavel],
    queryFn:
      fonte === "demonstracao"
        ? async () => trabalhoDeExemplo(semana, responsavel)
        : () => rotas.obterMeuTrabalho(semana, responsavel),
  });
}

export function usePessoas() {
  return useQuery({ queryKey: ["pessoas"], queryFn: rotas.listarPessoas });
}

export function useConfig() {
  const fonte = useFonte();
  return useQuery({
    queryKey: ["config", fonte],
    queryFn: fonte === "demonstracao" ? async () => configDeExemplo() : rotas.lerConfig,
  });
}

/**
 * Record a blind answer.
 *
 * The reveal is the mutation's return value and is handed to the caller; it is
 * never written into a query cache, because a cache is something that reheats and
 * a reheated reveal could land on a document nobody has answered yet.
 */
export function useEnviarRevisao(
  semana: number,
  autor: string,
): UseMutationResult<
  Revelacao,
  Error,
  { amostra_id: number; resposta: TipoDocumento; corpo?: rotas.RespostaDaRevisao }
> {
  const fonte = useFonte();
  const cliente = useQueryClient();
  return useMutation({
    mutationFn: async ({ amostra_id, resposta, corpo }) =>
      fonte === "demonstracao"
        ? revelacaoDeExemplo(resposta)
        : rotas.enviarRevisao(amostra_id, resposta, autor, corpo),
    onSuccess: () => {
      if (fonte === "demonstracao") return;
      void cliente.invalidateQueries({ queryKey: ["fila", fonte, semana] });
      void cliente.invalidateQueries({ queryKey: ["metricas", fonte, semana] });
      void cliente.invalidateQueries({ queryKey: ["meu-trabalho", fonte, semana] });
      void cliente.invalidateQueries({ queryKey: ["matriz", fonte, semana] });
    },
  });
}

export function useRodarJobSemanal(semana: number) {
  const fonte = useFonte();
  const cliente = useQueryClient();
  return useMutation({
    mutationFn: (semente?: number) => rotas.rodarJobSemanal(semana, semente),
    onSuccess: () => {
      void cliente.invalidateQueries({ queryKey: ["plano", fonte, semana] });
      void cliente.invalidateQueries({ queryKey: ["fila", fonte, semana] });
      void cliente.invalidateQueries({ queryKey: ["semanas", fonte] });
    },
  });
}

/** Save the policy and let every number that depends on it be recomputed. */
export function useSalvarConfig(semana: number) {
  const fonte = useFonte();
  const cliente = useQueryClient();
  return useMutation({
    mutationFn: rotas.salvarConfig,
    onSuccess: (salva) => {
      cliente.setQueryData(["config", fonte], salva);
      void cliente.invalidateQueries({ queryKey: ["plano", fonte, semana] });
      void cliente.invalidateQueries({ queryKey: ["metricas", fonte, semana] });
    },
  });
}

/** What this reviewer already answered, for the list they navigate back through. */
export function useRevisoesFeitas(semana: number, responsavel: string) {
  const fonte = useFonte();
  return useQuery({
    queryKey: ["minhas-revisoes", fonte, semana, responsavel],
    // O modo demonstracao nao guarda resposta, entao a lista dele e vazia por desenho.
    queryFn: fonte === "demonstracao" ? async () => [] : () => rotas.obterRevisoesFeitas(semana, responsavel),
  });
}

/** Erase the week's draw so it can be run again. Rehearsal control, never the flow. */
export function useApagarLote(semana: number) {
  const fonte = useFonte();
  const cliente = useQueryClient();
  return useMutation({
    mutationFn: () => rotas.apagarLote(semana),
    onSuccess: () => {
      for (const chave of ["plano", "fila", "semanas", "metricas", "meu-trabalho", "matriz", "minhas-revisoes"]) {
        void cliente.invalidateQueries({ queryKey: [chave, fonte] });
      }
    },
  });
}

/** The week-by-week series, so a trend can be read instead of a single point. */
export function useSerie(habilitado = true) {
  const fonte = useFonte();
  return useQuery({
    queryKey: ["serie", fonte],
    // O modo demonstracao tem uma semana so, entao a serie dele e a propria semana.
    queryFn: fonte === "demonstracao" ? async () => [] : () => rotas.obterSerie(),
    enabled: habilitado,
  });
}

/** Each reviewer's own progress, so the week's total stops hiding who is behind. */
export function useRevisores(semana: number) {
  const fonte = useFonte();
  return useQuery({
    queryKey: ["revisores", fonte, semana],
    queryFn: fonte === "demonstracao" ? async () => revisoresDeExemplo(semana) : () => rotas.obterRevisores(semana),
  });
}

/** The checklist per type, from the API, so the panel and the validation share one list. */
export function useCriterios() {
  const fonte = useFonte();
  return useQuery({
    queryKey: ["criterios", fonte],
    queryFn: rotas.obterCriterios,
    // A lista e conteudo do produto e nao muda durante a sessao.
    staleTime: Infinity,
  });
}

/** Where the review refuses: the checklist rates and the shape of each refusal. */
export function useCriteriosDaSemana(semana: number) {
  const fonte = useFonte();
  return useQuery({
    queryKey: ["criterios-semana", fonte, semana],
    queryFn:
      fonte === "demonstracao" ? async () => criteriosDeExemplo() : () => rotas.obterCriteriosDaSemana(semana),
  });
}

export function useReprovacoes(semana: number) {
  const fonte = useFonte();
  return useQuery({
    queryKey: ["reprovacoes", fonte, semana],
    queryFn: fonte === "demonstracao" ? async () => reprovacoesDeExemplo() : () => rotas.obterReprovacoes(semana),
  });
}
