import type { Cobertura } from "../api/rotas";
import { inteiro, proporcao } from "../dominio/formato";

/**
 * The three counts of the week as one chain, because apart they do not explain.
 *
 * They used to sit as three separate plates, and the same figure appeared twice
 * meaning different things: 95 was the sample next to one label and the reviewed
 * count next to another, with nothing saying that the second 95 came out of the
 * first. Side by side with an arrow between them, each number is read from the one
 * before it, which is also the order the week actually happens in.
 *
 * The percentages stay because each answers a different question. The share drawn
 * says how much of the week is being looked at, and the share reviewed says how
 * much of that work is done.
 */
export function CaminhoDaAmostra({ cobertura }: { cobertura: Cobertura }) {
  const passos = [
    {
      chave: "auditaveis",
      n: cobertura.auditaveis,
      rotulo: "auditáveis",
      nota: `de ${inteiro(cobertura.recebidos)} recebidos`,
    },
    {
      chave: "sorteados",
      n: cobertura.amostra,
      rotulo: "sorteados",
      nota: `${proporcao(cobertura.taxa_amostra)} dos auditáveis`,
    },
    {
      chave: "revisados",
      n: cobertura.concluidos,
      rotulo: "revisados",
      nota: `${proporcao(cobertura.conclusao)} dos sorteados`,
    },
  ];

  return (
    <ol className="dn-caminho" aria-label="Do total da semana até o que já foi revisado">
      {passos.map((passo, i) => (
        <li key={passo.chave} className="dn-caminho-passo">
          {i > 0 && (
            <span className="dn-caminho-seta" aria-hidden="true">
              →
            </span>
          )}
          <span className="dn-caminho-bloco">
            <span className="dn-caminho-n sen-tabular">{inteiro(passo.n)}</span>
            <span className="dn-caminho-rotulo">{passo.rotulo}</span>
            <span className="dn-caminho-nota sen-tabular">{passo.nota}</span>
          </span>
        </li>
      ))}
    </ol>
  );
}
