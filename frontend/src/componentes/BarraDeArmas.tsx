import { rotuloDoBraco } from "../dominio/rotulos";

/** The three arms, in the order every stacked bar on the panel builds them. */
export const ARMAS = ["aceito_auto", "revisao_humana", "recusado_auto"] as const;

export type Arma = (typeof ARMAS)[number];

export const COR_DO_BRACO: Record<Arma, string> = {
  aceito_auto: "var(--sen-viz-serie-2)",
  revisao_humana: "var(--sen-viz-serie-1)",
  recusado_auto: "var(--sen-viz-serie-3)",
};

/**
 * One stacked bar of the three arms, drawn the same way everywhere it appears.
 *
 * It used to be written twice, once per type and once per week, with its own copy
 * of the colours. Two copies of one picture drift the moment somebody edits one of
 * them, and a stacked bar whose colours no longer agree between two cards on the
 * same screen is worse than no bar.
 */
export function BarraDeArmas({
  valores,
  total,
  rotulo,
  largura,
}: {
  valores: Record<Arma, number>;
  total: number;
  rotulo: string;
  /** Share of the row the bar takes, for comparing weeks of different sizes. */
  largura?: string;
}) {
  return (
    <div className="dn-composicao-barra" style={largura ? { width: largura } : undefined} role="img" aria-label={rotulo}>
      {ARMAS.map((braco) =>
        valores[braco] > 0 ? (
          <span
            key={braco}
            className="dn-composicao-faixa"
            style={{ width: `${(valores[braco] / total) * 100}%`, background: COR_DO_BRACO[braco] }}
          />
        ) : null,
      )}
    </div>
  );
}

/** The legend the stacked bar needs, written once beside the bar it explains. */
export function LegendaDasArmas() {
  return (
    <ul className="dn-composicao-legenda">
      {ARMAS.map((braco) => (
        <li key={braco}>
          <span className="dn-composicao-amostra" style={{ background: COR_DO_BRACO[braco] }} aria-hidden="true" />
          {rotuloDoBraco(braco)}
        </li>
      ))}
    </ul>
  );
}

/**
 * Which way a move in percentage points should be coloured.
 *
 * The same two class names carry opposite meanings on this panel: more work on the
 * desk is worse, more resolved by the AI alone is better. Passing `melhorSubindo`
 * at the call site keeps that decision visible instead of hidden in a second copy
 * of this function with the signs quietly flipped.
 */
export function sentidoDoDelta(pontos: number | null, melhorSubindo: boolean, minimo = 1): string {
  if (pontos == null || Math.abs(pontos) < minimo) return "nenhum";
  const bom = melhorSubindo ? pontos > 0 : pontos < 0;
  return bom ? "desceu" : "subiu";
}
