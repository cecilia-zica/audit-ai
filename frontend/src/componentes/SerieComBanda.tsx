import type { PontoDaSerie } from "../dominio/serie";
import { ondeOLimiarMudou } from "../dominio/serie";
import { inteiro, proporcao } from "../dominio/formato";

const LARGURA = 640;
const ALTURA = 240;
const MARGEM = { topo: 16, direita: 16, baixo: 32, esquerda: 48 };

/**
 * One measured quantity across the weeks, drawn with its uncertainty.
 *
 * The band is the point of the chart, not decoration. A bare line between two
 * sampled points invites the reader to see a trend in what may be the same number
 * measured twice, and on this panel that reading would be wrong far more often
 * than it is right.
 *
 * Weeks where the operating point changed carry a vertical mark. A conditional
 * rate measured under a different threshold is a different quantity, so the mark
 * is not a note on the chart: it is the boundary of what may be compared at all.
 */
export function SerieComBanda({
  pontos,
  meta,
  nomeDoEstimando,
}: {
  pontos: readonly PontoDaSerie[];
  meta?: number | undefined;
  nomeDoEstimando: string;
}) {
  if (pontos.length === 0) return null;

  const minimo = Math.min(...pontos.map((p) => p.inferior), meta ?? 1);
  const maximo = Math.max(...pontos.map((p) => p.superior), meta ?? 0);
  const folga = Math.max((maximo - minimo) * 0.12, 0.02);
  const baixo = Math.max(0, minimo - folga);
  const alto = Math.min(1, maximo + folga);

  const dentro = {
    largura: LARGURA - MARGEM.esquerda - MARGEM.direita,
    altura: ALTURA - MARGEM.topo - MARGEM.baixo,
  };
  // Uma semana so nao tem eixo: o ponto vai ao centro em vez de dividir por zero.
  const x = (i: number) =>
    MARGEM.esquerda +
    (pontos.length === 1 ? dentro.largura / 2 : (i / (pontos.length - 1)) * dentro.largura);
  const y = (v: number) =>
    MARGEM.topo + dentro.altura - ((v - baixo) / (alto - baixo || 1)) * dentro.altura;

  const marcas = new Set(ondeOLimiarMudou(pontos));
  const area = [
    ...pontos.map((p, i) => `${i === 0 ? "M" : "L"} ${x(i)} ${y(p.superior)}`),
    ...[...pontos].reverse().map((p, i) => `L ${x(pontos.length - 1 - i)} ${y(p.inferior)}`),
    "Z",
  ].join(" ");
  const linha = pontos.map((p, i) => `${i === 0 ? "M" : "L"} ${x(i)} ${y(p.valor)}`).join(" ");

  return (
    <svg
      viewBox={`0 0 ${LARGURA} ${ALTURA}`}
      width={LARGURA}
      height={ALTURA}
      role="img"
      aria-label={`${nomeDoEstimando} por semana, com a faixa de incerteza de cada semana`}
      style={{ maxWidth: "100%", height: "auto" }}
    >
      {[baixo, (baixo + alto) / 2, alto].map((v) => (
        <g key={v}>
          <line
            x1={MARGEM.esquerda}
            x2={LARGURA - MARGEM.direita}
            y1={y(v)}
            y2={y(v)}
            stroke="var(--sen-viz-grade)"
            strokeWidth={1}
          />
          <text x={MARGEM.esquerda - 8} y={y(v) + 4} fontSize={12} textAnchor="end" fill="var(--sen-viz-eixo)">
            {proporcao(v)}
          </text>
        </g>
      ))}

      {meta != null && (
        <line
          x1={MARGEM.esquerda}
          x2={LARGURA - MARGEM.direita}
          y1={y(meta)}
          y2={y(meta)}
          stroke="var(--sen-viz-meta)"
          strokeWidth={1}
          strokeDasharray="4 3"
        />
      )}

      <path d={area} fill="var(--sen-viz-banda)" stroke="var(--sen-viz-banda-borda)" strokeWidth={1} />
      <path d={linha} fill="none" stroke="var(--sen-viz-serie-1)" strokeWidth={2} />

      {pontos.map((p, i) => (
        <g key={p.semana}>
          {marcas.has(p.semana) && (
            <line
              x1={x(i)}
              x2={x(i)}
              y1={MARGEM.topo}
              y2={MARGEM.topo + dentro.altura}
              stroke="var(--sen-viz-serie-5)"
              strokeWidth={1}
              strokeDasharray="2 3"
            />
          )}
          <circle cx={x(i)} cy={y(p.valor)} r={3.5} fill="var(--sen-viz-ponto)" />
          <text
            x={x(i)}
            y={ALTURA - 10}
            fontSize={12}
            textAnchor="middle"
            fill={marcas.has(p.semana) ? "var(--sen-viz-serie-5)" : "var(--sen-viz-eixo)"}
          >
            {inteiro(p.semana)}
            {marcas.has(p.semana) ? " ◆" : ""}
          </text>
        </g>
      ))}
    </svg>
  );
}
