/** The single place in the panel that calls `fetch`. */

const BASE = "/api";

/** An error the API itself described, with the status it answered. */
export class ErroDaApi extends Error {
  readonly status: number;
  readonly detalhe: string;

  constructor(status: number, erro: string, detalhe: string) {
    super(detalhe || erro);
    this.name = "ErroDaApi";
    this.status = status;
    this.detalhe = detalhe;
  }
}

type CorpoDeErro = { erro?: string; detalhe?: string; detail?: unknown };

/**
 * Perform one request against the API and surface domain errors as a typed throw.
 *
 * Args:
 *     caminho: Path below the API root, starting with a slash.
 *     init: Standard fetch options; a JSON body is serialised by the caller.
 *
 * Returns:
 *     The decoded JSON body.
 *
 * Raises:
 *     ErroDaApi: When the response status is not in the 2xx range.
 */
export async function pedir<T>(caminho: string, init?: RequestInit): Promise<T> {
  const resposta = await fetch(`${BASE}${caminho}`, {
    ...init,
    headers: { "Content-Type": "application/json", ...init?.headers },
  });

  if (!resposta.ok) {
    const corpo = (await resposta.json().catch(() => ({}))) as CorpoDeErro;
    const detalhe =
      corpo.detalhe ?? (typeof corpo.detail === "string" ? corpo.detail : JSON.stringify(corpo.detail ?? {}));
    throw new ErroDaApi(resposta.status, corpo.erro ?? "ErroDaApi", detalhe);
  }

  return (await resposta.json()) as T;
}

/** Resolve a path the API handed back into one the browser can fetch through the proxy. */
export function urlDaApi(caminho: string): string {
  return caminho.startsWith("/") ? `${BASE}${caminho}` : caminho;
}

/** Build a query string, dropping the parameters that were not given. */
export function consulta(parametros: Record<string, string | number | undefined>): string {
  const partes = Object.entries(parametros).filter(([, v]) => v !== undefined && v !== "");
  return partes.length ? `?${partes.map(([k, v]) => `${k}=${encodeURIComponent(String(v))}`).join("&")}` : "";
}
