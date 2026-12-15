import type { Revelacao } from "../api/cego";
import { proporcao } from "../dominio/formato";
import { rotuloDoBraco, rotuloDoTipo } from "../dominio/rotulos";
import { DonaNorma } from "../norma/DonaNorma";
import { Pilula } from "./Pilula";

type Props = {
  revelacao: Revelacao;
  resposta: string;
};

/**
 * What the AI had said.
 *
 * `revelacao` is required and never optional, so this component cannot be rendered
 * with an empty prediction waiting to be filled in.
 */
export function RevelacaoIA({ revelacao, resposta }: Props) {
  return (
    <div className="sen-revelacao">
      <div className="dn-ao-lado" style={{ marginBottom: "var(--sen-esp-4)" }}>
        <DonaNorma
          expressao={revelacao.acertou ? "contente" : "atenta"}
          tamanho="p"
          descricao={revelacao.acertou ? "A IA concordou com a revisão" : "A IA discordou da revisão"}
        />
        <span className="sen-etiqueta" style={{ flex: "1 1 auto" }}>
          O que a IA tinha dito
        </span>
        <Pilula
          estado={revelacao.acertou ? "ok" : "alerta"}
          titulo={revelacao.acertou ? "Concordou com a revisão" : "Discordou da revisão"}
        />
      </div>
      <div className="sen-par">
        <span>Sua resposta</span>
        <strong>{rotuloDoTipo(resposta)}</strong>
      </div>
      <div className="sen-par">
        <span>Saída da IA</span>
        <strong>{rotuloDoTipo(revelacao.saida)}</strong>
      </div>
      <div className="sen-par">
        <span>Decisão</span>
        <strong>{rotuloDoBraco(revelacao.decisao)}</strong>
      </div>
      <div className="sen-par">
        <span>Confiança</span>
        <strong className="sen-numero">{proporcao(revelacao.confianca)}</strong>
      </div>
      <div className="sen-par">
        <span>Previsão sombra</span>
        <strong>{rotuloDoTipo(revelacao.previsao_sombra)}</strong>
      </div>
      <div className="sen-par">
        <span>Versões</span>
        <strong>
          {revelacao.versao_leitor} · {revelacao.versao_motor}
        </strong>
      </div>
    </div>
  );
}
