import { useState } from "react";

import type { RevisaoFeita } from "../api/rotas";
import { rotuloDoTipo } from "../dominio/rotulos";
import { Botao } from "./Botao";
import { VisorDocumento } from "./VisorDocumento";

/**
 * What this reviewer already answered, and a way back to any of it.
 *
 * Going back opens the document in reading mode and never in editing mode. By the
 * time a reviewer wants a second look, they have already seen what the AI said for
 * that document — the reveal arrives with the answer — so letting them change it now
 * would mean the recorded answer was written with the prediction in view, and the
 * week's measurement would no longer be a blind one.
 *
 * Changing an answer is a real need and it has a real shape: a correction recorded
 * beside the first answer, with the blind one still carrying the measurement. That is
 * a separate feature, and pretending an edit here is the same thing would quietly
 * break the number the whole product sells.
 */
export function MinhasRevisoes({ feitas }: { feitas: readonly RevisaoFeita[] }) {
  const [aberta, setAberta] = useState<RevisaoFeita | null>(null);

  if (feitas.length === 0) return null;

  if (aberta) {
    return (
      <div className="dn-revisitada">
        <div className="sen-entre">
          <Botao variante="secundario" onClick={() => setAberta(null)}>
            ← Voltar para a lista
          </Botao>
          <span className="sen-apoio">
            Você respondeu <strong>{rotuloDoTipo(aberta.resposta)}</strong> em{" "}
            {formatarQuando(aberta.revisado_em)}
          </span>
        </div>

        <VisorDocumento
          docId={aberta.doc_id}
          urlImagem={aberta.url_imagem}
          posicao={aberta.posicao}
          total={feitas.length}
        />

        <p className="sen-apoio">
          Esta revisão está fechada. A sua resposta foi registrada às cegas, antes de a
          previsão aparecer, e é isso que ela mede.
        </p>
      </div>
    );
  }

  return (
    <details className="dn-feitas">
      <summary>
        O que você já decidiu <span className="sen-tabular">({feitas.length})</span>
      </summary>
      <ul className="dn-feitas-lista">
        {feitas.map((feita) => (
          <li key={feita.amostra_id}>
            <button type="button" className="dn-feitas-item" onClick={() => setAberta(feita)}>
              <span className="dn-feitas-posicao sen-tabular">{feita.posicao}</span>
              <span className="dn-feitas-doc">{feita.doc_id}</span>
              <span className="dn-feitas-resposta">{rotuloDoTipo(feita.resposta)}</span>
              <span className="dn-feitas-quando sen-apoio">{formatarQuando(feita.revisado_em)}</span>
            </button>
          </li>
        ))}
      </ul>
    </details>
  );
}

/** The timestamp as a reader reads it, not as the API writes it. */
function formatarQuando(iso: string): string {
  const quando = new Date(iso);
  if (Number.isNaN(quando.getTime())) return iso;
  return quando.toLocaleString("pt-BR", {
    day: "2-digit",
    month: "2-digit",
    hour: "2-digit",
    minute: "2-digit",
  });
}
