import type { ComposicaoDoTipo, DeltaDoTipo } from "../dominio/censo";
import { inteiro, proporcao } from "../dominio/formato";
import { rotuloDoTipo } from "../dominio/rotulos";
import { BarraDeArmas, LegendaDasArmas, sentidoDoDelta } from "./BarraDeArmas";

/**
 * What the AI did with every document of each type, as a share of that type.
 *
 * This is a census, so the bars are exact and carry no interval. They answer the
 * question that comes before quality: how much work reached a person at all. A type
 * the AI resolves alone costs nothing however well or badly it is classified, and a
 * type that lands on the desk costs an hour either way.
 *
 * The bars run to 100% of their own type rather than sharing one absolute scale,
 * because the comparison that matters here is "what share of THIS type bothered
 * someone", not "which type is biggest" — the count sits next to the bar for that.
 */
export function BarraDeComposicao({
  linhas,
  deltas,
}: {
  linhas: ComposicaoDoTipo[];
  deltas?: DeltaDoTipo[];
}) {
  const porTipo = new Map((deltas ?? []).map((d) => [d.tipo, d]));

  return (
    <div className="dn-composicao">
      <LegendaDasArmas />

      {linhas.map((linha) => {
        const delta = porTipo.get(linha.tipo);
        return (
          <div className="dn-composicao-linha" key={linha.tipo}>
            <span className="dn-composicao-tipo">{rotuloDoTipo(linha.tipo)}</span>

            <BarraDeArmas
              valores={linha}
              total={linha.total}
              rotulo={`${rotuloDoTipo(linha.tipo)}: ${proporcao(linha.fracao_mesa)} foi para revisão humana, em ${inteiro(linha.total)} documentos`}
            />

            <span className="dn-composicao-mesa sen-tabular">{proporcao(linha.fracao_mesa)}</span>
            <span className="dn-composicao-n sen-tabular">{inteiro(linha.total)}</span>

            {/* Mais mesa e pior, entao o lado bom e descer. */}
            <span
              className="dn-composicao-delta sen-tabular"
              data-sentido={sentidoDoDelta(delta ? delta.pontos : null, false)}
            >
              {delta && Math.abs(delta.pontos) >= 1 ? formatarPontos(delta.pontos) : ""}
            </span>
          </div>
        );
      })}
    </div>
  );
}


function formatarPontos(pontos: number): string {
  const sinal = pontos > 0 ? "+" : "−";
  return `${sinal}${Math.abs(pontos).toFixed(1)} pp`;
}
