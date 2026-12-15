import type { Estado } from "../dominio/estimativa";
import { proporcao } from "../dominio/formato";

export type SerieDaBanda = {
  rotulo: string;
  ponto: number;
  inferior: number;
  superior: number;
  estado: Estado;
};

type Props = {
  series: readonly SerieDaBanda[];
  /** The target line. Absent when the policy defines none, and then none is drawn. */
  meta?: number | undefined;
  dominio?: [number, number];
  nomeDoEstimando: string;
};

const LINHA = 36;
const ROTULO = 128;
const DIREITA = 44; // room for the axis label at the right end, which is centred on it
const LARGURA = 720;
const TOPO = 34;
const EIXO = 22;

/**
 * Dot-and-whisker by category, drawn by hand.
 *
 * No chart library does a categorical uncertainty band without a fight, and the
 * scale of a proportion in [0,1] is one multiplication. The target is a neutral
 * dashed rule so it never doubles the signal the pill already carries.
 *
 * The drawing has a fixed coordinate system and a maximum width: a chart with one
 * row must not stretch until its own labels become headlines.
 */
export function GraficoBanda({ series, meta, dominio = [0, 1], nomeDoEstimando }: Props) {
  const [min, max] = dominio;
  const span = max - min || 1;
  const faixa = LARGURA - ROTULO - DIREITA;
  const x = (v: number) => ROTULO + ((v - min) / span) * faixa;
  const base = TOPO + series.length * LINHA;
  const altura = base + EIXO;

  return (
    <svg
      viewBox={`0 0 ${LARGURA} ${altura}`}
      width={LARGURA}
      height={altura}
      role="img"
      aria-label={rotuloDoGrafico(nomeDoEstimando, meta)}
      style={{ maxWidth: "100%", height: "auto" }}
    >
      {[min, (min + max) / 2, max].map((v) => (
        <g key={v}>
          <line x1={x(v)} x2={x(v)} y1={TOPO - 10} y2={base} stroke="var(--sen-viz-grade)" strokeWidth={1} />
          <text x={x(v)} y={altura - 6} fontSize={12} textAnchor="middle" fill="var(--sen-viz-eixo)">
            {proporcao(v)}
          </text>
        </g>
      ))}

      {meta != null && (
        <>
      <line
        x1={x(meta)}
        x2={x(meta)}
        y1={TOPO - 16}
        y2={base}
        stroke="var(--sen-viz-meta)"
        strokeWidth={1}
        strokeDasharray="4 3"
      />
      <text x={x(meta)} y={TOPO - 20} fontSize={12} textAnchor="middle" fill="var(--sen-viz-eixo)">
        meta {proporcao(meta)}
      </text>
        </>
      )}

      {series.map((s, i) => {
        const y = TOPO + i * LINHA + LINHA / 2;
        return (
          <g key={s.rotulo}>
            <text x={0} y={y + 4} fontSize={13} fill="var(--sen-cor-texto-medio)">
              {s.rotulo}
            </text>
            <line
              x1={x(s.inferior)}
              x2={x(s.superior)}
              y1={y}
              y2={y}
              stroke="var(--sen-viz-banda-borda)"
              strokeWidth={8}
            />
            <line
              x1={x(s.inferior)}
              x2={x(s.inferior)}
              y1={y - 7}
              y2={y + 7}
              stroke="var(--sen-viz-banda-borda)"
              strokeWidth={2}
            />
            <line
              x1={x(s.superior)}
              x2={x(s.superior)}
              y1={y - 7}
              y2={y + 7}
              stroke="var(--sen-viz-banda-borda)"
              strokeWidth={2}
            />
            <circle
              cx={x(s.ponto)}
              cy={y}
              r={4.5}
              fill="var(--sen-viz-serie-1)"
              stroke="var(--sen-viz-ponto)"
              strokeWidth={1}
            />
          </g>
        );
      })}
    </svg>
  );
}

/** The chart's alt text, which only mentions a target when there is one. */
function rotuloDoGrafico(nomeDoEstimando: string, meta?: number): string {
  const base = `${nomeDoEstimando} por tipo, com intervalo de confiança`;
  return meta != null ? `${base} e a meta em ${proporcao(meta)}` : base;
}
