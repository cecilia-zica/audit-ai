import { inteiro, proporcao } from "../dominio/formato";
import { rotuloDoTipo } from "../dominio/rotulos";

/** One cell, named by both axes. It is how the list points at the matrix. */
export type Celula = { previsto: string; revisado: string };

type Props = {
  tipos: readonly string[];
  /** Design-weighted cells, `celulas[previsto][revisado]`. */
  celulas: readonly (readonly number[])[];
  /** Raw counts behind each cell, so nobody reads meaning into an n of one. */
  cruas: readonly (readonly number[])[];
  /** The cell the list is pointing at, if any. */
  destaque?: Celula | null;
};

const CELULA = 76;
const VAO = 6;
const ROTULO = 116;
const TOPO = 64;
const EIXO = 22;
const RAIO = 10;

/**
 * What the AI said against what the reviewers found.
 *
 * This is the chart an audit of a classifier is actually about: the diagonal is
 * agreement and every cell off it is a confusion with a name on both axes.
 *
 * Every cell is drawn, including the empty ones. Drawing only the cells with a
 * number left the filled ones floating with nothing to line up against, and a
 * matrix whose rows cannot be traced is just a scatter of boxes. The grid is what
 * makes it readable; the colour then only has to carry magnitude.
 *
 * The raw count stays in the tooltip rather than under every number. Six by six is
 * thirty-six cells, and a second line in each one turned the whole block into text.
 * What survives on the surface is the one thing that changes how a cell is read: a
 * cell built on a single document keeps a dashed outline.
 */
export function MatrizDeConfusao({ tipos, celulas, cruas, destaque = null }: Props) {
  const maior = Math.max(1, ...celulas.flatMap((l) => [...l]));
  const largura = ROTULO + tipos.length * CELULA;
  const altura = TOPO + tipos.length * CELULA + 8;

  const x = (j: number) => ROTULO + j * CELULA;
  const y = (i: number) => TOPO + i * CELULA;

  return (
    <div className="sen-rolagem">
      <svg
        viewBox={`0 0 ${largura} ${altura}`}
        width={largura}
        height={altura}
        role="img"
        aria-label="Matriz de confusão: o que a IA previu contra o que a revisão encontrou"
        style={{ maxWidth: "100%", height: "auto" }}
      >
        <text
          x={ROTULO}
          y={14}
          fontSize={10}
          fill="var(--sen-viz-eixo)"
          letterSpacing="0.1em"
          fontWeight={600}
        >
          A REVISÃO ENCONTROU
        </text>
        {/* O eixo das linhas fica deitado na vertical: solto no canto ele parecia um
            rotulo da primeira linha, e nao do bloco inteiro. */}
        <text
          transform={`translate(${EIXO - 10} ${TOPO + (tipos.length * CELULA) / 2}) rotate(-90)`}
          textAnchor="middle"
          fontSize={10}
          fill="var(--sen-viz-eixo)"
          letterSpacing="0.1em"
          fontWeight={600}
        >
          A IA DISSE
        </text>

        {tipos.map((t, j) => (
          <text
            key={`c-${t}`}
            x={x(j) + CELULA / 2}
            y={TOPO - 14}
            fontSize={11}
            textAnchor="middle"
            fill="var(--sen-cor-texto-suave)"
          >
            {rotuloDoTipo(t)}
          </text>
        ))}

        {tipos.map((previsto, i) => (
          <g key={previsto}>
            <text
              x={ROTULO - 14}
              y={y(i) + CELULA / 2 + 4}
              fontSize={12}
              textAnchor="end"
              fill="var(--sen-cor-texto-medio)"
            >
              {rotuloDoTipo(previsto)}
            </text>
            {tipos.map((revisado, j) => {
              const valor = celulas[i]?.[j] ?? 0;
              const crua = cruas[i]?.[j] ?? 0;
              const diagonal = i === j;
              const intensidade = valor / maior;
              const vazia = crua === 0;
              const apontada = destaque?.previsto === previsto && destaque?.revisado === revisado;
              // Enquanto uma celula esta apontada as outras recuam, senao "destacada"
              // vira so "um pouco mais clara" no meio de trinta e seis iguais.
              const recuada = destaque !== null && !apontada;

              const fundo = vazia
                ? "var(--sen-cor-fundo-afundado)"
                : diagonal
                  ? "var(--sen-cor-ok-marca)"
                  : "var(--sen-cor-atencao-marca)";
              // A diagonal e o caso esperado e fica discreta; a confusao e que precisa
              // saltar, entao so ela cresce em cor com o tamanho.
              const cheia = vazia ? 0.45 : diagonal ? 0.14 : 0.2 + intensidade * 0.65;
              const opacidade = recuada ? cheia * 0.3 : apontada ? Math.max(cheia, 0.55) : cheia;

              return (
                <g key={revisado}>
                  <rect
                    x={x(j) + VAO / 2}
                    y={y(i) + VAO / 2}
                    width={CELULA - VAO}
                    height={CELULA - VAO}
                    rx={RAIO}
                    fill={fundo}
                    fillOpacity={opacidade}
                    {...(apontada
                      ? {
                          stroke: "var(--sen-cor-texto-forte)",
                          strokeWidth: 2,
                        }
                      : {})}
                    {...(!apontada && crua === 1
                      ? {
                          stroke: "var(--sen-cor-atencao-borda)",
                          strokeWidth: 1,
                          strokeDasharray: "3 3",
                        }
                      : {})}
                  >
                    <title>
                      {vazia
                        ? `A IA disse ${rotuloDoTipo(previsto)}, a revisão encontrou ${rotuloDoTipo(revisado)}: nenhum documento revisado.`
                        : `A IA disse ${rotuloDoTipo(previsto)}, a revisão encontrou ${rotuloDoTipo(revisado)}: ${inteiro(crua)} ${crua === 1 ? "documento revisado" : "documentos revisados"}, ${inteiro(Math.round(valor))} na população depois do peso do desenho.`}
                    </title>
                  </rect>
                  {!vazia && (
                    <text
                      x={x(j) + CELULA / 2}
                      y={y(i) + CELULA / 2 + 6}
                      fontSize={17}
                      textAnchor="middle"
                      fill={diagonal ? "var(--sen-cor-texto-medio)" : "var(--sen-cor-texto-forte)"}
                      fontWeight={apontada ? 700 : diagonal ? 400 : 600}
                      fillOpacity={recuada ? 0.35 : 1}
                      style={{ fontVariantNumeric: "tabular-nums" }}
                      pointerEvents="none"
                    >
                      {inteiro(Math.round(valor))}
                    </text>
                  )}
                </g>
              );
            })}
          </g>
        ))}
      </svg>
    </div>
  );
}

export type Confusao = { previsto: string; revisado: string; crua: number; ponderado: number };

/**
 * The off-diagonal cells, largest first.
 *
 * The matrix shows the pattern; this list names the problem, which is the form
 * someone carries to the owner of the AI.
 *
 * The order is by the weighted estimate, the same number the matrix prints. Sorting
 * by the raw count instead put a cell of 10 documents below one of 3 and gave the
 * reader two different rankings of the same eight confusions.
 */
export function confusoesDaMatriz(
  tipos: readonly string[],
  celulas: readonly (readonly number[])[],
  cruas: readonly (readonly number[])[],
): Confusao[] {
  const fora: Confusao[] = [];
  tipos.forEach((previsto, i) =>
    tipos.forEach((revisado, j) => {
      const crua = cruas[i]?.[j] ?? 0;
      if (i !== j && crua > 0) fora.push({ previsto, revisado, crua, ponderado: celulas[i]?.[j] ?? 0 });
    }),
  );
  return fora.sort((a, b) => b.ponderado - a.ponderado);
}

/** The share of reviewed documents that sit on the diagonal. */
export function concordanciaDaMatriz(cruas: readonly (readonly number[])[]): string {
  const total = cruas.reduce((t, l) => t + l.reduce((a, b) => a + b, 0), 0);
  const certos = cruas.reduce((t, l, i) => t + (l[i] ?? 0), 0);
  return total ? proporcao(certos / total) : "—";
}
