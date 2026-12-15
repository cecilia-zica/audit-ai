/** The blind review's types, and the filter that keeps them blind.
 *
 * `ItemDaFila` has no field for the AI's output, its arm or its confidence — not
 * even an optional one — so reading any of them does not compile. `Revelacao` is
 * reachable only through the `revelada` branch of `Revisavel`, and that branch is
 * built in exactly one place: the success handler of `POST /revisoes`.
 */

import type { components } from "./esquema";

export type TipoDocumento = string;
export type Braco = components["schemas"]["Estrato"]["braco"];

/** One queued document, exactly as the blind queue may know it. */
export type ItemDaFila = {
  amostra_id: number;
  doc_id: string;
  url_imagem: string;
  posicao: number;
  total: number;
  /**
   * The document's pages, when it has more than one. The first is `url_imagem`.
   *
   * The real contract serves one file per document today, so this is empty there.
   * It exists because the reviewer's screen has to handle the multi-page case the
   * day the contract carries it, and a page switcher that was never exercised is
   * a page switcher that does not work.
   */
  paginas?: readonly string[];
};

/** What the AI said. It exists only as the response of POST /revisoes. */
export type Revelacao = components["schemas"]["Revelacao"];

/** The queue item and, once it has been answered, what the AI had said about it. */
export type Revisavel =
  | { estado: "cega"; item: ItemDaFila }
  | {
      estado: "revelada";
      item: ItemDaFila;
      resposta: TipoDocumento;
      revelacao: Revelacao;
    };

/**
 * Keep only the fields the blind queue is allowed to see.
 *
 * Args:
 *     bruto: One raw queue row as it came off the wire.
 *
 * Returns:
 *     The same row with five named keys copied and everything else dropped, so a
 *     field added to the route tomorrow dies at the network edge.
 */
export function apenasCego(bruto: unknown): ItemDaFila {
  const linha = bruto as Record<string, unknown>;
  return {
    amostra_id: Number(linha["amostra_id"]),
    doc_id: String(linha["doc_id"]),
    url_imagem: String(linha["url_imagem"]),
    posicao: Number(linha["posicao"]),
    total: Number(linha["total"]),
  };
}
