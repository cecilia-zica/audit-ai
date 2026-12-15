import type { PlanoDaSemana } from "../api/rotas";
import { horas as formatarHoras, inteiro, proporcao } from "../dominio/formato";
import { rotuloDoTipo } from "../dominio/rotulos";

/**
 * What the draw takes from each document type, and what it costs.
 *
 * The frontier above prices the whole week as one number. This is the same plan
 * opened up, because the question a manager asks next is never "how many hours" but
 * "where do they go": a type with few documents can still take a large share of the
 * sample, and that is the sort of thing a single total hides.
 *
 * `peso` and `fpc` carry their explanation in the header rather than in a note,
 * because they are the two columns nobody reads correctly on first sight and the
 * reader should not have to leave the table to find out what they mean.
 */
export function TabelaDoPlano({ plano }: { plano: PlanoDaSemana }) {
  const linhas = [...plano.linhas].sort((a, b) => b.n_amostra - a.n_amostra);
  const horasTotais = linhas.reduce((soma, l) => soma + l.horas, 0);

  return (
    <div className="sen-rolagem">
      <table className="sen-tabela">
        <thead>
          <tr>
            <th scope="col">Tipo</th>
            <th scope="col">Na semana</th>
            <th scope="col">Sorteados</th>
            <th scope="col">Fatia sorteada</th>
            <th scope="col" title="Quantos documentos da semana cada sorteado representa.">
              Peso
            </th>
            <th scope="col" title="Correção de população finita: quanto a incerteza encolhe por a amostra ser grande perto do total do tipo.">
              fpc
            </th>
            <th scope="col">Horas</th>
          </tr>
        </thead>
        <tbody>
          {linhas.map((l) => (
            <tr key={l.tipo}>
              <th scope="row">{rotuloDoTipo(l.tipo)}</th>
              <td className="sen-tabular">{inteiro(l.n_populacao)}</td>
              <td className="sen-tabular">{inteiro(l.n_amostra)}</td>
              <td className="sen-tabular">
                {l.n_populacao > 0 ? proporcao(l.n_amostra / l.n_populacao) : "—"}
              </td>
              <td className="sen-tabular">{l.peso.toFixed(1)}×</td>
              <td className="sen-tabular">{l.fpc.toFixed(2)}</td>
              <td className="sen-tabular">{formatarHoras(l.horas)}</td>
            </tr>
          ))}
        </tbody>
        <tfoot>
          <tr>
            <th scope="row">Total</th>
            <td className="sen-tabular">{inteiro(plano.n_populacao)}</td>
            <td className="sen-tabular">{inteiro(plano.n_amostra)}</td>
            <td className="sen-tabular">
              {plano.n_populacao > 0 ? proporcao(plano.n_amostra / plano.n_populacao) : "—"}
            </td>
            <td />
            <td />
            <td className="sen-tabular">{formatarHoras(horasTotais)}</td>
          </tr>
        </tfoot>
      </table>
    </div>
  );
}
