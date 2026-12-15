import { horas as formatarHoras, inteiro, proporcao } from "../dominio/formato";
import { rotuloDoTipo } from "../dominio/rotulos";

export type LinhaDeEstrato = {
  tipo: string;
  n_populacao: number;
  n_amostra: number;
  peso: number;
  fpc: number;
  horas: number;
};

type Props = {
  linhas: readonly LinhaDeEstrato[];
  total: { n_populacao: number; n_amostra: number; horas: number };
};

/** The sampling design, one row per stratum. A stratum with no draw stays visible. */
export function TabelaEstratos({ linhas, total }: Props) {
  return (
    <div className="sen-rolagem">
      <table className="sen-tabela">
        <thead>
          <tr>
            <th scope="col">Tipo</th>
            <th scope="col" className="sen-numero">
              População
            </th>
            <th scope="col" className="sen-numero">
              Amostra
            </th>
            <th scope="col" className="sen-numero">
              Peso
            </th>
            <th scope="col" className="sen-numero">
              FPC
            </th>
            <th scope="col" className="sen-numero">
              Horas
            </th>
          </tr>
        </thead>
        <tbody>
          {linhas.map((l) => (
            <tr key={l.tipo}>
              <th scope="row">{rotuloDoTipo(l.tipo)}</th>
              <td className="sen-numero">{inteiro(l.n_populacao)}</td>
              <td className="sen-numero">{l.n_amostra === 0 ? "—" : inteiro(l.n_amostra)}</td>
              <td className="sen-numero">{l.peso.toFixed(2)}</td>
              <td className="sen-numero">{proporcao(l.fpc)}</td>
              <td className="sen-numero">{formatarHoras(l.horas)}</td>
            </tr>
          ))}
        </tbody>
        <tfoot>
          <tr>
            <td colSpan={2}>Total</td>
            <td className="sen-numero">{inteiro(total.n_populacao)}</td>
            <td className="sen-numero">{inteiro(total.n_amostra)}</td>
            <td className="sen-numero">—</td>
            <td className="sen-numero">—</td>
            <td className="sen-numero">{formatarHoras(total.horas)}</td>
          </tr>
        </tfoot>
      </table>
    </div>
  );
}
