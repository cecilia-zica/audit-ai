/**
 * Reading a measurement across weeks, which is where sampled numbers mislead most.
 *
 * Two weeks always differ. The question is never whether the number moved but
 * whether the move is more than the sample moving, and a panel that highlights
 * every difference teaches the reader to act on noise.
 */

import type { Estimativa, PainelDaSemana } from "../api/rotas";

/** The two ends of an interval. Anything that has them can be compared. */
export type Faixa = { inferior: number; superior: number };

/** One week's point on a trend, with the interval that says how firm it is. */
export type PontoDaSerie = Faixa & {
  semana: number;
  valor: number;
  /** The operating point in force that week. A change here breaks comparability. */
  limiar: string;
  /** The ceiling or target the policy gave this quantity that week, if any. */
  teto: number | null;
};

/**
 * Whether two estimates moved by more than their own uncertainty.
 *
 * True only when the intervals do not touch. Overlapping intervals are consistent
 * with no change at all, so calling that a move would be reporting noise as news —
 * the statistical counterpart of the rule that a partial day is not compared.
 *
 * This is deliberately conservative: non-overlapping intervals are sufficient for a
 * real difference but not necessary, so some genuine moves are left unmarked. On a
 * panel whose whole claim is that it does not overstate, that is the right side to
 * err on, and the test that would catch the rest belongs in the domain, not here.
 */
export function mudouDeVerdade(antes: Faixa, depois: Faixa): boolean {
  return depois.inferior > antes.superior || depois.superior < antes.inferior;
}

/**
 * Pull one named quantity out of each week's panel, in week order.
 *
 * A week where the quantity was not estimated is skipped rather than interpolated:
 * a line drawn through a gap claims a measurement nobody made.
 */
export function serieDe(
  paineis: readonly PainelDaSemana[],
  escolher: (p: PainelDaSemana) => Estimativa | null | undefined,
): PontoDaSerie[] {
  const pontos: PontoDaSerie[] = [];
  for (const painel of paineis) {
    const e = escolher(painel);
    if (!e) continue;
    pontos.push({
      semana: painel.semana,
      valor: e.valor,
      inferior: e.intervalo.inferior,
      superior: e.intervalo.superior,
      limiar: painel.limiar_vigente,
      teto: e.meta ?? null,
    });
  }
  return pontos.sort((a, b) => a.semana - b.semana);
}

/**
 * The weeks where the operating point changed, so the chart can mark them.
 *
 * Without the mark a policy change reads as the AI getting worse. It is the same
 * job as a version line on a monitoring chart: the series did not move, the thing
 * being measured did, and the two look identical on a plain line.
 */
export function ondeOLimiarMudou(pontos: readonly PontoDaSerie[]): number[] {
  const marcas: number[] = [];
  for (let i = 1; i < pontos.length; i += 1) {
    if (pontos[i]!.limiar !== pontos[i - 1]!.limiar) marcas.push(pontos[i]!.semana);
  }
  return marcas;
}

/**
 * The point before this week's, among the weeks that actually have an estimate.
 *
 * Walking the raw panels instead would step onto a week with no estimate and come
 * back empty, so a real previous measurement two weeks back would never be compared
 * and the screen would report "no change" when it had simply not looked.
 */
export function anteriorDe(
  pontos: readonly PontoDaSerie[],
  semana: number,
): PontoDaSerie | undefined {
  const i = pontos.findIndex((p) => p.semana === semana);
  return i > 0 ? pontos[i - 1] : undefined;
}

/**
 * Whether every week's band sits entirely above the ceiling the policy gave it.
 *
 * Each week is tested against its own ceiling. Reading one week's ceiling and
 * applying it to the whole series would quietly report the wrong verdict the first
 * time the policy changes, which is exactly when someone is looking.
 */
export function todasAcimaDoTeto(pontos: readonly PontoDaSerie[]): boolean {
  return pontos.length > 0 && pontos.every((p) => p.teto != null && p.inferior > p.teto);
}
