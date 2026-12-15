import type { SemanaDosBracos } from "../dominio/censo";
import { inteiro, proporcao } from "../dominio/formato";
import { BarraDeArmas, LegendaDasArmas, sentidoDoDelta } from "./BarraDeArmas";

/**
 * Where the week's documents landed, week after week.
 *
 * One stacked bar per week carries volume and mix at once, which two separate
 * charts would split into a comparison the reader has to make in their head.
 *
 * Every figure here is a count over all the documents, so the bars are exact and
 * carry no band. That is the whole difference from the quality trend elsewhere on
 * this screen, and it is why the two are never drawn in the same card.
 */
export function SerieDeComposicao({ semanas }: { semanas: readonly SemanaDosBracos[] }) {
  if (semanas.length === 0) return null;
  const maior = Math.max(...semanas.map((s) => s.total));

  return (
    <div className="dn-serie-censo">
      <LegendaDasArmas />

      {semanas.map((semana, i) => {
        const anterior = semanas[i - 1];
        const pontos = anterior ? (semana.sozinha - anterior.sozinha) * 100 : null;
        return (
          <div className="dn-serie-censo-linha" key={semana.semana}>
            <span className="dn-serie-censo-semana">Semana {inteiro(semana.semana)}</span>

            <BarraDeArmas
              valores={semana}
              total={semana.total}
              largura={`${(semana.total / maior) * 100}%`}
              rotulo={`Semana ${semana.semana}: ${proporcao(semana.sozinha)} resolvidos pela IA, em ${inteiro(semana.total)} documentos`}
            />

            <span className="dn-serie-censo-sozinha sen-tabular">{proporcao(semana.sozinha)}</span>
            <span className="dn-serie-censo-total sen-tabular">{inteiro(semana.total)}</span>
            {/* Resolver mais sozinha e menos trabalho na mesa, entao subir e o lado bom. */}
            <span
              className="dn-serie-censo-delta sen-tabular"
              data-sentido={sentidoDoDelta(pontos, true, 0.1)}
            >
              {pontos != null && Math.abs(pontos) >= 0.1
                ? `${pontos > 0 ? "+" : "−"}${Math.abs(pontos).toFixed(1)} pp`
                : ""}
            </span>
          </div>
        );
      })}
    </div>
  );
}

