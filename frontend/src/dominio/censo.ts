/**
 * The census side of the panel: what happened to every document, not what we measured.
 *
 * These numbers cover all the documents the AI decided, so they are exact and carry no
 * interval. That is the whole reason this module is separate from `estimativa.ts`: a
 * census figure and a sampled figure look alike on screen and mean different things,
 * and mixing them is how a panel ends up claiming a precision its data cannot support.
 *
 * Nothing here computes uncertainty. If a function in this file ever needs a confidence
 * interval, it belongs on the sample side instead.
 */

import type { Braco } from "../api/cego";
import type { Semana } from "../api/rotas";

/** One document type, with the three arms it was split across in a given week. */
export type ComposicaoDoTipo = {
  tipo: string;
  aceito_auto: number;
  revisao_humana: number;
  recusado_auto: number;
  total: number;
  /** The share of this type that the AI sent to a human. */
  fracao_mesa: number;
};

const ZERO = { aceito_auto: 0, revisao_humana: 0, recusado_auto: 0 } as const;

/**
 * Break a week down by document type, ordered by the volume that reached the desk.
 *
 * The desk is the cost: a type the AI resolves on its own is a type nobody paid for.
 * Ordering by raw total would put the biggest type first even when it never bothers
 * anyone, which answers a question the reader did not ask.
 */
export function composicaoPorTipo(semana: Semana): ComposicaoDoTipo[] {
  const porTipo = new Map<string, Record<Braco, number>>();

  for (const estrato of semana.estratos ?? []) {
    const atual = porTipo.get(estrato.tipo) ?? { ...ZERO };
    atual[estrato.braco] += estrato.n;
    porTipo.set(estrato.tipo, atual);
  }

  return [...porTipo.entries()]
    .map(([tipo, bracos]) => {
      const total = bracos.aceito_auto + bracos.revisao_humana + bracos.recusado_auto;
      return {
        tipo,
        ...bracos,
        total,
        fracao_mesa: total > 0 ? bracos.revisao_humana / total : 0,
      };
    })
    .sort((a, b) => b.revisao_humana - a.revisao_humana || a.tipo.localeCompare(b.tipo));
}

/**
 * The share of documents the AI closed without a human, accepting or refusing.
 *
 * A refusal is resolution too. Counting only the acceptances would read as if every
 * refused document still cost someone an hour, and it did not.
 */
export function resolvidoSozinho(semana: Semana): number {
  let sozinho = 0;
  let total = 0;
  for (const estrato of semana.estratos ?? []) {
    if (estrato.braco !== "revisao_humana") sozinho += estrato.n;
    total += estrato.n;
  }
  return total > 0 ? sozinho / total : 0;
}

/** One type's move between two weeks, in percentage points of desk share. */
export type DeltaDoTipo = {
  tipo: string;
  antes: number;
  depois: number;
  /** Percentage points, so 0.42 - 0.40 reads as 2, not as 0.02. */
  pontos: number;
};

/**
 * Compare two weeks type by type, on the share that reached the desk.
 *
 * A type missing from one of the weeks is left out rather than treated as zero: zero
 * desk share and no documents at all are different facts, and the second one is not a
 * drop worth drawing.
 */
export function deltaEntre(antes: Semana, depois: Semana): DeltaDoTipo[] {
  const anterior = new Map(composicaoPorTipo(antes).map((c) => [c.tipo, c]));

  return composicaoPorTipo(depois)
    .filter((atual) => anterior.has(atual.tipo))
    .map((atual) => {
      const previa = anterior.get(atual.tipo)!;
      return {
        tipo: atual.tipo,
        antes: previa.fracao_mesa,
        depois: atual.fracao_mesa,
        pontos: (atual.fracao_mesa - previa.fracao_mesa) * 100,
      };
    })
    .sort((a, b) => Math.abs(b.pontos) - Math.abs(a.pontos));
}

/** One week's arm mix, as shares that add to one. */
export type SemanaDosBracos = {
  semana: number;
  total: number;
  aceito_auto: number;
  revisao_humana: number;
  recusado_auto: number;
  /** Share the AI closed without a human, accepting or refusing. */
  sozinha: number;
};

/**
 * The arm mix week by week, for watching the AI's behaviour move.
 *
 * This is the census side of a trend, so the shares are exact and no interval
 * belongs on them. It answers a different question from the quality trend next
 * to it: not "is the AI right more often" but "is it deciding more often, and
 * where is the work landing".
 */
export function serieDeBracos(semanas: readonly Semana[]): SemanaDosBracos[] {
  return semanas
    .map((semana) => {
      const soma = { ...ZERO };
      for (const estrato of semana.estratos ?? []) soma[estrato.braco] += estrato.n;
      const total = soma.aceito_auto + soma.revisao_humana + soma.recusado_auto;
      return {
        semana: semana.semana,
        total,
        ...soma,
        sozinha: total > 0 ? (soma.aceito_auto + soma.recusado_auto) / total : 0,
      };
    })
    .filter((s) => s.total > 0)
    .sort((a, b) => a.semana - b.semana);
}
