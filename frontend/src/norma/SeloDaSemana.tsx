import { horas as formatarHoras, inteiro } from "../dominio/formato";
import { CorpoDaNorma } from "./CorpoDaNorma";

type Props = {
  semana: number;
  revisados: number;
  total: number;
  horas: number;
  /** The seed hash, when this session has it. It is the proof, not decoration. */
  hashSemente?: string | undefined;
};

/**
 * The artefact an audit ends with.
 *
 * Finishing a queue is the product's best moment and it used to render as "nothing
 * drawn in this slice". An audit does not end in confetti, it ends in a seal: the
 * week, what it cost, and the seed hash that proves the draw was committed to
 * before it ran. It stays on screen rather than fading.
 *
 * The seal is over the person's slice, never over the week. One reviewer finishing
 * 48 of a 95-document sample leaves the week half measured, and a seal that said
 * "semana medida" there contradicted the Metricas screen reading the same week.
 */
export function SeloDaSemana({ semana, revisados, total, horas, hashSemente }: Props) {
  return (
    <div className="dn-selo-area">
      <CorpoDaNorma progresso={1} tamanho={132} />
      <div className="dn-selo">
        <p className="dn-selo-titulo">
          <span aria-hidden="true">◉</span> Sua fatia da semana {semana}
        </p>
        <p className="dn-selo-numeros sen-tabular">
          {inteiro(revisados)} de {inteiro(total)} revisados · {formatarHoras(horas)}
        </p>
        {hashSemente && (
          <p className="dn-selo-semente">
            semente <code>{hashSemente.slice(0, 8)}</code> · revelada depois do sorteio
          </p>
        )}
      </div>
    </div>
  );
}
