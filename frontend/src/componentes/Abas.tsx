export type Aba = "plano" | "metricas" | "admin" | "fila" | "trabalho";

/** Every screen the panel can render. What each role calls them comes from the API. */
export const ABAS: readonly Aba[] = ["fila", "trabalho", "plano", "metricas", "admin"];

/** Whether this string names a screen the panel knows how to render. */
export function ehAba(valor: string | undefined): valor is Aba {
  return valor !== undefined && (ABAS as readonly string[]).includes(valor);
}

type Props = {
  atual: Aba;
  aoTrocar: (aba: Aba) => void;
  /** The screens this role may open, already resolved by the server. */
  permitidas: readonly string[];
  /** What this role calls each screen, also decided by the server. */
  titulos: Record<string, string>;
  emAlerta?: number;
};

/** The screens this person has. The dot on Métricas says how many types are in alert. */
export function Abas({ atual, aoTrocar, permitidas, titulos, emAlerta = 0 }: Props) {
  return (
    <nav className="sen-abas" aria-label="Telas do painel">
      {permitidas.filter(ehAba).map((id) => (
        <button
          key={id}
          type="button"
          className="sen-aba"
          aria-current={id === atual ? "page" : undefined}
          onClick={() => aoTrocar(id)}
        >
          {titulos[id] ?? id}
          {id === "metricas" && emAlerta > 0 && (
            <>
              <span className="sen-aba-marca" aria-hidden="true" />
              <span className="sen-oculto">{emAlerta} tipos em alerta</span>
            </>
          )}
        </button>
      ))}
    </nav>
  );
}
