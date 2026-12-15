import type { ButtonHTMLAttributes } from "react";

type Props = ButtonHTMLAttributes<HTMLButtonElement> & {
  variante?: "primario" | "secundario" | "texto";
};

/** The panel's only button. One primary per region. */
export function Botao({ variante = "secundario", className, type = "button", ...resto }: Props) {
  return <button type={type} className={`sen-botao sen-botao--${variante} ${className ?? ""}`} {...resto} />;
}
