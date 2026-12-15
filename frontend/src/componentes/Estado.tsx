import { NormaDiz } from "../norma/DonaNorma";
import type { Expressao } from "../norma/DonaNorma";

type Variante = "carregando" | "erro" | "vazio" | "inexistente" | "sem-carga";

const TITULO: Record<Variante, string> = {
  carregando: "Carregando",
  erro: "Não foi possível carregar",
  vazio: "Nenhum documento sorteado neste recorte",
  inexistente: "Este recorte não existe nesta semana",
  "sem-carga": "Semana sem dado carregado",
};

const EXPRESSAO: Record<Variante, Expressao> = {
  carregando: "serena",
  erro: "atenta",
  vazio: "serena",
  inexistente: "serena",
  "sem-carga": "serena",
};

/**
 * The four things a region can be instead of data.
 *
 * `inexistente`, `vazio` and `sem-carga` are deliberately different: the first says
 * the slice does not exist, the second says it exists and nothing was drawn into it,
 * and the third says nothing was ever loaded for that week. Saying "sem dados" for
 * all three hides two of them, and each sends someone to fix a different thing.
 * Dona Norma carries the sentence, because an empty screen should tell someone what
 * to do, not just that it is empty.
 */
export function Estado({ variante, mensagem }: { variante: Variante; mensagem: string }) {
  return (
    <div role={variante === "erro" ? "alert" : "status"}>
      <NormaDiz expressao={EXPRESSAO[variante]} titulo={TITULO[variante]}>
        <p>{mensagem}</p>
      </NormaDiz>
    </div>
  );
}
