import type { ReactNode } from "react";

type Props = {
  titulo?: string;
  acao?: ReactNode;
  assinatura?: boolean;
  recomendado?: boolean;
  children: ReactNode;
};

/**
 * A surface. `assinatura` switches the uniform radius for the brand's asymmetric
 * shape, and the design system allows exactly one of those per region.
 */
export function Cartao({ titulo, acao, assinatura, recomendado, children }: Props) {
  const classes = [
    "sen-cartao",
    assinatura ? "sen-cartao--assinatura" : "",
    recomendado ? "sen-cartao--recomendado" : "",
  ].join(" ");

  return (
    <section className={classes}>
      {(titulo || acao) && (
        <div className="sen-cartao-cabecalho">
          {titulo && <h2 className="sen-cartao-titulo">{titulo}</h2>}
          {acao}
        </div>
      )}
      {children}
    </section>
  );
}
