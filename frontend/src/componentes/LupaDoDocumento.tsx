import { useEffect, useRef, useState } from "react";

import { inteiro } from "../dominio/formato";
import { Botao } from "./Botao";

const ZOOMS = [1, 1.5, 2, 3] as const;

/**
 * The document, big, for the moment the thumbnail is not enough.
 *
 * A reviewer deciding whether a signature is there cannot do it on a page scaled to
 * a card. This opens over the screen, zooms in steps rather than freely so the
 * reader always knows what they are looking at, and drags when the page no longer
 * fits.
 *
 * It carries nothing the AI produced, like every other surface on the blind queue.
 */
export function LupaDoDocumento({
  docId,
  paginas,
  inicial = 0,
  aoFechar,
}: {
  docId: string;
  paginas: readonly string[];
  inicial?: number;
  aoFechar: () => void;
}) {
  const [pagina, setPagina] = useState(inicial);
  const [zoom, setZoom] = useState(0);
  const palco = useRef<HTMLDivElement>(null);

  // O foco entra no dialogo, senao o Esc nao chega e o leitor de tela fica fora.
  useEffect(() => palco.current?.focus(), []);

  // Teclado antes de mouse: quem revisa dezenas de documentos nao larga o teclado.
  useEffect(() => {
    const aoTeclar = (e: KeyboardEvent) => {
      if (e.key === "Escape") {
        aoFechar();
        return;
      }
      // A seta tambem rola o palco, que tem overflow proprio. Sem segurar o padrao,
      // trocar de pagina vinha junto com um solavanco na imagem.
      if (e.key === "ArrowRight" && paginas.length > 1) {
        e.preventDefault();
        setPagina((p) => Math.min(paginas.length - 1, p + 1));
      }
      if (e.key === "ArrowLeft" && paginas.length > 1) {
        e.preventDefault();
        setPagina((p) => Math.max(0, p - 1));
      }
      if (e.key === "+" || e.key === "=") setZoom((z) => Math.min(ZOOMS.length - 1, z + 1));
      if (e.key === "-") setZoom((z) => Math.max(0, z - 1));
    };
    window.addEventListener("keydown", aoTeclar);
    return () => window.removeEventListener("keydown", aoTeclar);
  }, [aoFechar, paginas.length]);

  const atual = paginas[pagina] ?? paginas[0] ?? "";
  const escala = ZOOMS[zoom] ?? 1;
  const temPaginas = paginas.length > 1;

  return (
    <div
      className="dn-lupa"
      role="dialog"
      aria-modal="true"
      aria-label={`Documento ${docId}, ampliado`}
      ref={palco}
      tabIndex={-1}
    >
      <div className="dn-lupa-barra">
        <span className="sen-etiqueta">{docId}</span>
        {/* O controle aparece sempre, e nao so quando ha paginas: escondido, ninguem
            descobre que ele existe, e desabilitado ele ainda diz quantas paginas o
            documento tem, que e informacao. */}
        <span className="dn-lupa-paginas">
          <Botao onClick={() => setPagina((p) => Math.max(0, p - 1))} disabled={pagina === 0}>
            ← Anterior
          </Botao>
          <span className="sen-tabular">
            Página {inteiro(pagina + 1)} de {inteiro(paginas.length)}
          </span>
          <Botao
            onClick={() => setPagina((p) => Math.min(paginas.length - 1, p + 1))}
            disabled={pagina >= paginas.length - 1}
          >
            Próxima →
          </Botao>
        </span>
        <span className="dn-lupa-zoom">
          <Botao onClick={() => setZoom((z) => Math.max(0, z - 1))} disabled={zoom === 0}>
            −
          </Botao>
          <span className="sen-tabular">{escala}×</span>
          <Botao onClick={() => setZoom((z) => Math.min(ZOOMS.length - 1, z + 1))} disabled={zoom === ZOOMS.length - 1}>
            +
          </Botao>
        </span>
        <Botao variante="primario" onClick={aoFechar}>
          Fechar
        </Botao>
      </div>

      <div className="dn-lupa-palco">
        <img
          className="dn-lupa-img"
          src={atual}
          alt={`Documento ${docId}, página ${pagina + 1}`}
          style={{ width: `${escala * 100}%` }}
        />
      </div>

      <p className="dn-lupa-dica sen-apoio">
        Esc fecha{temPaginas ? ", as setas trocam de página" : ""}, mais e menos aproximam.
      </p>
    </div>
  );
}
