import { useState } from "react";

import { inteiro } from "../dominio/formato";
import { LupaDoDocumento } from "./LupaDoDocumento";

type Props = {
  docId: string;
  urlImagem: string;
  posicao: number;
  total: number;
  /** Extra pages, when the document has them. The first page is `urlImagem`. */
  paginas?: readonly string[];
};

/**
 * The document under review.
 *
 * It has no prop for anything the AI produced, so there is no accidental way for a
 * prediction to reach this surface. The props are the five neutral fields and
 * nothing else.
 */
export function VisorDocumento({ docId, urlImagem, posicao, total, paginas }: Props) {
  const [falhou, setFalhou] = useState(false);
  const [ampliado, setAmpliado] = useState(false);
  const todas = paginas && paginas.length > 0 ? paginas : [urlImagem];

  return (
    <div>
      <div className="sen-entre" style={{ marginBottom: "var(--sen-esp-4)" }}>
        <span className="sen-etiqueta">
          Documento {inteiro(posicao)} de {inteiro(total)}
        </span>
        <span className="sen-apoio">
          {docId}
          {todas.length > 1 ? ` · ${todas.length} páginas` : ""}
        </span>
      </div>
      <div className="sen-poco">
        {falhou ? (
          <p className="sen-poco-vazio">
            A imagem deste documento não está disponível por <code>{urlImagem}</code>. A revisão continua possível: o
            identificador acima é o que o manifesto usa.
          </p>
        ) : (
          /* Clicar amplia: na miniatura do cartao nao da para decidir se uma
             assinatura esta ali, que e metade do que a revisao pergunta. */
          <button type="button" className="dn-visor-abrir" onClick={() => setAmpliado(true)}>
            <img src={todas[0]} alt={`Documento ${docId}`} onError={() => setFalhou(true)} />
            <span className="dn-visor-dica sen-apoio">Clique para ampliar</span>
          </button>
        )}
      </div>

      {ampliado && !falhou && (
        <LupaDoDocumento docId={docId} paginas={todas} aoFechar={() => setAmpliado(false)} />
      )}
    </div>
  );
}
