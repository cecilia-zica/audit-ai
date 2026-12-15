import type { Estado } from "../dominio/estimativa";
import { palavraDoEstado } from "../dominio/estimativa";

/** A state badge. The word is always there, because a state is never colour alone. */
export function Pilula({ estado, titulo }: { estado: Estado; titulo?: string }) {
  return (
    <span
      className={`sen-pilula sen-pilula--${estado === "neutro" ? "neutro" : estado}`}
      title={titulo}
      aria-label={titulo}
    >
      {palavraDoEstado(estado)}
    </span>
  );
}
