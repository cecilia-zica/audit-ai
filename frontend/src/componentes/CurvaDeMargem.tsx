import { margemPlanejada } from "../dominio/estimativa";
import { inteiro, proporcao } from "../dominio/formato";

type Props = {
  n_populacao: number;
  n_atual: number;
  p: number;
  nivel: number;
};

// O desenho ocupa a largura do cartao: encolhido num canto, a curva achatava e o
// joelho, que e a unica coisa que ela tem a dizer, sumia.
const LARGURA = 1120;
const ALTURA = 260;
const MARGEM = { esquerda: 64, direita: 28, topo: 26, baixo: 48 };

/**
 * What another document buys, drawn as the curve it actually is.
 *
 * One of the sampling modes is called "the knee of the curve" and the curve was
 * never on screen. The marker is where the policy in force sits on it, so the cost
 * of a tighter margin is visible instead of inferred.
 */
export function CurvaDeMargem({ n_populacao, n_atual, p, nivel }: Props) {
  const maxN = Math.max(10, n_populacao);
  const pontos: Array<[number, number]> = [];
  for (let n = 5; n <= maxN; n += Math.max(1, Math.round(maxN / 120))) {
    pontos.push([n, margemPlanejada(p, n, n_populacao, nivel)]);
  }
  const maiorMargem = Math.max(...pontos.map(([, m]) => m), 0.01);
  const larguraUtil = LARGURA - MARGEM.esquerda - MARGEM.direita;
  const alturaUtil = ALTURA - MARGEM.topo - MARGEM.baixo;
  const x = (n: number) => MARGEM.esquerda + (n / maxN) * larguraUtil;
  const y = (m: number) => MARGEM.topo + (1 - m / maiorMargem) * alturaUtil;

  const caminho = pontos.map(([n, m], i) => `${i === 0 ? "M" : "L"}${x(n).toFixed(1)},${y(m).toFixed(1)}`).join(" ");
  const margemAtual = margemPlanejada(p, n_atual, n_populacao, nivel);

  return (
    <svg
      viewBox={`0 0 ${LARGURA} ${ALTURA}`}
      width="100%"
      height={ALTURA}
      role="img"
      aria-label={`Margem de erro contra tamanho da amostra. No ponto atual, ${inteiro(n_atual)} documentos dão ± ${proporcao(margemAtual)}.`}
      style={{ maxWidth: "100%", height: "auto" }}
    >
      <line
        x1={MARGEM.esquerda}
        x2={LARGURA - MARGEM.direita}
        y1={ALTURA - MARGEM.baixo}
        y2={ALTURA - MARGEM.baixo}
        stroke="var(--sen-viz-eixo)"
      />
      <line
        x1={MARGEM.esquerda}
        x2={MARGEM.esquerda}
        y1={MARGEM.topo}
        y2={ALTURA - MARGEM.baixo}
        stroke="var(--sen-viz-eixo)"
      />
      <path d={caminho} fill="none" stroke="var(--sen-viz-serie-1)" strokeWidth={2} />

      <line
        x1={x(n_atual)}
        x2={x(n_atual)}
        y1={MARGEM.topo}
        y2={ALTURA - MARGEM.baixo}
        stroke="var(--sen-viz-meta)"
        strokeDasharray="4 3"
      />
      <circle
        cx={x(n_atual)}
        cy={y(margemAtual)}
        r={5}
        fill="var(--sen-viz-serie-1)"
        stroke="var(--sen-cor-fundo-superficie)"
        strokeWidth={2}
      />
      <text x={x(n_atual) + 8} y={y(margemAtual) - 8} fontSize={12} fill="var(--sen-cor-texto-forte)">
        {inteiro(n_atual)} · ± {proporcao(margemAtual)}
      </text>

      <text x={MARGEM.esquerda - 6} y={MARGEM.topo + 10} fontSize={12} textAnchor="end" fill="var(--sen-viz-eixo)">
        {proporcao(maiorMargem)}
      </text>
      <text x={MARGEM.esquerda - 6} y={ALTURA - MARGEM.baixo} fontSize={12} textAnchor="end" fill="var(--sen-viz-eixo)">
        0%
      </text>
      <text x={LARGURA - MARGEM.direita} y={ALTURA - 8} fontSize={12} textAnchor="end" fill="var(--sen-viz-eixo)">
        {inteiro(maxN)} documentos
      </text>
      <text x={MARGEM.esquerda} y={ALTURA - 8} fontSize={12} fill="var(--sen-viz-eixo)">
        documentos sorteados →
      </text>
      {/* O eixo vertical diz o que o numero e, para a curva nao precisar de legenda
          fora dela: quanto mais alta, menos a semana consegue afirmar. */}
      <text
        x={14}
        y={MARGEM.topo + (ALTURA - MARGEM.topo - MARGEM.baixo) / 2}
        fontSize={12}
        textAnchor="middle"
        fill="var(--sen-viz-eixo)"
        transform={`rotate(-90 14 ${MARGEM.topo + (ALTURA - MARGEM.topo - MARGEM.baixo) / 2})`}
      >
        margem de erro
      </text>
    </svg>
  );
}
