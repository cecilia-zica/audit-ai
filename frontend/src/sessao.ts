/** Who is signed in, remembered across reloads.
 *
 * `localStorage` throws in a private window and comes back empty when site data is
 * cleared, so every read and write is guarded and the panel falls back to the sign-in
 * screen rather than to an error.
 */

const CHAVE = "dona-norma.pessoa";

/** Return the id stored from a previous session, or null. */
export function lerSessao(): string | null {
  try {
    return window.localStorage.getItem(CHAVE);
  } catch {
    return null;
  }
}

/** Remember the id, or forget it when null is given. */
export function gravarSessao(identificador: string | null): void {
  try {
    if (identificador === null) window.localStorage.removeItem(CHAVE);
    else window.localStorage.setItem(CHAVE, identificador);
  } catch {
    // A session that cannot be remembered is not an error: she signs in again.
  }
}
