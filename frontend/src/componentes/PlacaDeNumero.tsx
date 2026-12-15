import type { Estado } from "../dominio/estimativa";
import { intervalo as formatarIntervalo, inteiro, proporcao } from "../dominio/formato";
import { Pilula } from "./Pilula";

/** The bar under a figure, and the uncertainty around it when there is any. */
type Barra = {
  /** The point estimate, as a share of the bar's full width. */
  valor: number;
  estado?: Estado;
  /** The confidence interval, drawn as a band over the bar. */
  faixa?: { inferior: number; superior: number };
  /** The target, drawn as a mark on the bar. */
  meta?: number | undefined;
};

type Props = {
  nome: string;
  valor: string;
  estado?: Estado;
  faixa?: { inferior: number; superior: number };
  denominador?: { n: number; populacao: number };
  nota?: string;
  tituloDoEstado?: string;
  barra?: Barra;
};

/**
 * One named quantity.
 *
 * The label, the figure and everything below share one left axis: a number that
 * drifts away from its own title reads as belonging to the next column. The
 * estimand's name travels with the number on purpose, because the number travels
 * in screenshots and slides without its column header.
 *
 * When the figure comes from a sample, `barra.faixa` draws the interval over the
 * bar rather than leaving it to the line of text below. A point drawn alone reads
 * as exact, and on this panel most points are not: the band is what stops a reader
 * from treating an estimate as a count.
 */
export function PlacaDeNumero({
  nome,
  valor,
  estado,
  faixa,
  denominador,
  nota,
  tituloDoEstado,
  barra,
}: Props) {
  return (
    <div className="sen-placa">
      <div className="sen-placa-topo">
        <span className="sen-etiqueta">{nome}</span>
        {estado && estado !== "neutro" && <Pilula estado={estado} titulo={tituloDoEstado} />}
      </div>
      <strong className="sen-placa-valor sen-tabular">{valor}</strong>

      {barra && (
        <div
          className="dn-barra dn-barra--fina"
          role="img"
          aria-label={
            barra.faixa
              ? `${valor}, intervalo ${formatarIntervalo(barra.faixa.inferior, barra.faixa.superior)}`
              : valor
          }
        >
          <div
            className="dn-barra-preenchida"
            data-estado={barra.estado}
            style={{ width: `${barra.valor * 100}%` }}
          />
          {barra.faixa && (
            <div
              className="dn-barra-faixa"
              style={{
                left: `${barra.faixa.inferior * 100}%`,
                width: `${(barra.faixa.superior - barra.faixa.inferior) * 100}%`,
              }}
            />
          )}
          {barra.meta != null && <div className="dn-barra-meta" style={{ left: `${barra.meta * 100}%` }} />}
        </div>
      )}

      {faixa && <p className="sen-apoio sen-tabular">{formatarIntervalo(faixa.inferior, faixa.superior)}</p>}
      {denominador && (
        <p className="sen-apoio sen-tabular">
          n = {inteiro(denominador.n)} de {inteiro(denominador.populacao)}
        </p>
      )}
      {nota && <p className="sen-apoio">{nota}</p>}
    </div>
  );
}

/** The share formatted the way every plate shows it, so callers do not each pick one. */
export function valorDaPlaca(fracao: number): string {
  return proporcao(fracao);
}
