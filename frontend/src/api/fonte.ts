/** Where the panel's numbers come from, and the promise that it says so out loud.
 *
 * `reais` is the product: every figure comes from code running over real documents.
 * `demonstracao` exists so a week with no data can still be shown end to end, and it
 * is only acceptable because the panel states it on screen while it is on. Nothing
 * reads this flag without also rendering the warning that belongs to it.
 */

import { createContext, useContext } from "react";

export type Fonte = "reais" | "demonstracao";

const Contexto = createContext<Fonte>("reais");

export const ProvedorDeFonte = Contexto.Provider;

/** Return which source the panel is reading from. */
export function useFonte(): Fonte {
  return useContext(Contexto);
}
