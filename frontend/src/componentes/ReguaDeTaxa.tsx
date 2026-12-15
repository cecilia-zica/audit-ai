import type { Estimativa } from "../api/rotas";
import { estadoDaApi } from "../dominio/estimativa";
import { inteiro, proporcao } from "../dominio/formato";
import { rotuloDoEstimando } from "../dominio/rotulos";
import { Pilula } from "./Pilula";

const LARGURA = 320;
const ALTURA = 44;
const TRILHO = 30;
const MARGEM = 2;

const COR: Record<string, string> = {
  ok: "var(--sen-cor-ok-marca)",
  atencao: "var(--sen-cor-atencao-marca)",
  alerta: "var(--sen-cor-alerta-marca)",
  neutro: "var(--sen-viz-serie-6)",
};

/**
 * One conditional rate drawn against the ceiling the policy gives it.
 *
 * Four stacked lines of text — the value, the interval, the counts, the ceiling —
 * left the reader to work out the one thing that decides the week: whether the
 * interval clears the ceiling. On a ruler that comparison is the picture. A band
 * entirely to the right of the dashed line is an alert and looks like one; a band
 * straddling it is the honest "we do not know yet".
 *
 * The scale starts at zero and ends past whichever is larger, the ceiling or the
 * top of the interval, so the ceiling is always on screen and two rates are never
 * drawn on silently different scales within the same card.
 */
export function ReguaDeTaxa({ estimativa }: { estimativa: Estimativa }) {
  const { valor, intervalo, meta, n_amostra, n_populacao } = estimativa;
  const estado = estadoDaApi(estimativa.status);
  const cor = COR[estado] ?? COR["neutro"];

  const fim = Math.max(intervalo.superior, meta ?? 0, 0.02) * 1.25;
  const emX = (v: number) => MARGEM + (Math.min(v, fim) / fim) * (LARGURA - 2 * MARGEM);

  return (
    <div className="dn-regua">
      <div className="dn-regua-topo">
        <span className="sen-etiqueta">{rotuloDoEstimando(estimativa.quantidade)}</span>
        {estado !== "neutro" && <Pilula estado={estado} />}
      </div>

      <p className="dn-regua-valor sen-tabular" style={{ color: cor }}>
        {proporcao(valor)}
      </p>

      <svg
        viewBox={`0 0 ${LARGURA} ${ALTURA}`}
        width="100%"
        height={ALTURA}
        role="img"
        aria-label={
          meta != null
            ? `${proporcao(valor)}, entre ${proporcao(intervalo.inferior)} e ${proporcao(intervalo.superior)}, contra um teto de ${proporcao(meta)}.`
            : `${proporcao(valor)}, entre ${proporcao(intervalo.inferior)} e ${proporcao(intervalo.superior)}. A política não define teto.`
        }
      >
        <rect
          x={MARGEM}
          y={TRILHO - 3}
          width={LARGURA - 2 * MARGEM}
          height={6}
          rx={3}
          fill="var(--sen-cor-fundo-afundado)"
        />
        <rect
          x={emX(intervalo.inferior)}
          y={TRILHO - 5}
          width={Math.max(2, emX(intervalo.superior) - emX(intervalo.inferior))}
          height={10}
          rx={5}
          fill={cor}
          fillOpacity={0.35}
        />
        <circle cx={emX(valor)} cy={TRILHO} r={5} fill={cor} />

        {meta != null && (
          <>
            <line
              x1={emX(meta)}
              x2={emX(meta)}
              y1={12}
              y2={TRILHO + 9}
              stroke="var(--sen-cor-texto-suave)"
              strokeWidth={1}
              strokeDasharray="3 3"
            />
            <text
              x={emX(meta)}
              y={8}
              fontSize={10}
              textAnchor={emX(meta) > LARGURA * 0.75 ? "end" : "start"}
              fill="var(--sen-cor-texto-suave)"
            >
              teto {proporcao(meta)}
            </text>
          </>
        )}
      </svg>

      <p className="dn-regua-base">
        {meta == null && <span className="dn-regua-sem-teto">A política não define teto. </span>}
        {inteiro(n_amostra)} revisados de {inteiro(n_populacao)} no braço
      </p>
    </div>
  );
}
