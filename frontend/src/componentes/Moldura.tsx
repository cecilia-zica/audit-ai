import type { ReactNode } from "react";

type Props = {
  lateral: ReactNode;
  titulo: string;
  acoes?: ReactNode;
  sessao?: ReactNode;
  /** Dona Norma, at the foot of the sidebar, in the same place on every screen. */
  norma?: ReactNode;
  children: ReactNode;
};

/**
 * The layout grammar: a dark frame with a large radius, a light dashboard floating
 * inside it, a sidebar of about 18% and a content column of header plus grid.
 */
export function Moldura({ lateral, titulo, acoes, sessao, norma, children }: Props) {
  return (
    <main className="sen-moldura">
      <div className="sen-painel">
        <aside className="sen-lateral">
          <div className="dn-marca">
            <img className="dn-logo dn-logo--p" src="/norma/logo-192.png" alt="" width={192} height={192} />
            <p className="dn-marca-nome">
              Dona <b>Norma</b>
            </p>
          </div>
          {lateral}
          {norma}
          {sessao}
        </aside>
        <div className="sen-conteudo">
          <header className="sen-cabecalho">
            <h1 className="sen-titulo-tela">{titulo}</h1>
            {acoes}
          </header>
          {children}
        </div>
      </div>
    </main>
  );
}
