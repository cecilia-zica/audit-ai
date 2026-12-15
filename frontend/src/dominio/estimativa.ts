/** The state an estimate is in, and the one margin the panel still computes.
 *
 * Measured quantities arrive already estimated and already tested from
 * `GET /semanas/{s}/metricas`: the statistics live in `dominio/estatistica.py` and
 * nowhere else. What remains here is the *planning* margin, which answers "what
 * would this rule buy me?" before any document is reviewed and before any policy is
 * saved — the plan route returns the design (n, N, fpc), not the margin it implies.
 */

export type Estado = "ok" | "atencao" | "alerta" | "neutro";

/** Two-sided normal quantiles for the confidence levels the policy offers. */
const Z: ReadonlyArray<readonly [number, number]> = [
  [0.8, 1.2816],
  [0.9, 1.6449],
  [0.95, 1.96],
  [0.98, 2.3263],
  [0.99, 2.5758],
];

function z(nivel: number): number {
  let melhor = Z[2] as readonly [number, number];
  for (const par of Z) {
    if (Math.abs(par[0] - nivel) < Math.abs(melhor[0] - nivel)) melhor = par;
  }
  return melhor[1];
}

/**
 * Return the finite population correction of a stratum, on the margin scale.
 *
 * Mirrors `fpc()` in `dominio/estatistica.py`: it multiplies a margin or a standard
 * error directly, so the plan and the curve quote the same number as the estimator.
 *
 * Args:
 *     n_populacao: Units of the stratum in the population.
 *     n_amostra: Units of the stratum in the sample.
 *
 * Returns:
 *     The correction factor, inside [0, 1].
 */
export function fpc(n_populacao: number, n_amostra: number): number {
  if (n_populacao > 0 && n_amostra >= n_populacao) return 0;
  if (n_populacao <= 1) return 1;
  return Math.sqrt((n_populacao - n_amostra) / (n_populacao - 1));
}

/**
 * Return the margin a sample of this size would buy, with finite population correction.
 *
 * Args:
 *     p: The proportion the policy expects.
 *     n_amostra: How many documents the plan draws.
 *     n_populacao: How many auditable documents the week has.
 *     nivel: Confidence level, as a proportion.
 *
 * Returns:
 *     The half-width of the interval the design implies.
 */
export function margemPlanejada(p: number, n_amostra: number, n_populacao: number, nivel: number): number {
  if (n_amostra <= 0) return 0.5;
  return z(nivel) * Math.sqrt((p * (1 - p)) / n_amostra) * fpc(n_populacao, n_amostra);
}

/** Translate the status the domain decided into the one the pill understands. */
export function estadoDaApi(status: string | null | undefined): Estado {
  return status === "ok" || status === "atencao" || status === "alerta" ? status : "neutro";
}

const PALAVRA: Record<Estado, string> = {
  ok: "Dentro da meta",
  atencao: "Atenção",
  alerta: "Alerta",
  neutro: "Sem dado",
};

/** Return the word a state pill shows, because a state is never colour alone. */
export function palavraDoEstado(estado: Estado): string {
  return PALAVRA[estado];
}

/** Rank the states the way the metrics table is read: worst first. */
export const ORDEM_DO_ESTADO: Record<Estado, number> = {
  alerta: 0,
  atencao: 1,
  ok: 2,
  neutro: 3,
};
