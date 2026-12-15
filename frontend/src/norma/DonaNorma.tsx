import { useEffect, useRef, useState } from "react";
import type { ReactNode } from "react";

import type { Expressao } from "./falas";

export type { Expressao };
export type TamanhoDaNorma = "p" | "m" | "g" | "canto";

type Props = {
  /** The intent: what she is reacting to. It is also her resting face. */
  expressao: Expressao;
  tamanho?: TamanhoDaNorma;
  /** What she is reacting to, for anyone who is not looking at the picture. */
  descricao: string;
  /** While true, her mouth moves. */
  falando?: boolean;
  flutuar?: boolean;
};

const QUADROS: readonly Expressao[] = ["serena", "contente", "atenta", "satisfeita"];

/** The open-mouth frames. They exist for the talking cycle and nothing else. */
const BOCA_ABERTA: readonly Expressao[] = ["contente", "atenta", "satisfeita"];

/** How long a smile holds after a good result before settling back. */
const SORRISO_MS = 4000;

/**
 * At rest she is only ever calm or smiling.
 *
 * A small round mouth held still reads as a grimace, not as concern: when a line is
 * an alert, the seriousness belongs to its words, never to a face frozen mid-vowel.
 * So the two open-mouth frames are reachable only from the talking cycle.
 */
function repouso(intencao: Expressao): Expressao {
  return intencao === "satisfeita" ? "satisfeita" : "serena";
}

const RITMO_MIN = 140;
const RITMO_MAX = 190;

const ALT: Record<Expressao, string> = {
  serena: "Dona Norma, serena",
  contente: "Dona Norma, contente",
  atenta: "Dona Norma, atenta",
  satisfeita: "Dona Norma, satisfeita",
};

function caminho(e: Expressao): string {
  return `/norma/${e}.png`;
}

/** Whether this viewer asked for less movement. */
function pediuMenosMovimento(): boolean {
  return typeof window !== "undefined" && window.matchMedia("(prefers-reduced-motion: reduce)").matches;
}

/**
 * The application's character.
 *
 * She is a dumb component: she knows a face, a size and whether she is talking.
 * Nothing about data reaches her.
 *
 * The mouth is the only animation. While `falando` is true the frame is drawn from
 * the three open-mouth variants, never twice in a row and never in a fixed order —
 * a fixed cycle reads as a machine, a shuffled one reads as speech. She starts and
 * ends on her resting face, so the mouth actually closes when she stops.
 *
 * Nothing else moves while she talks: no scale, no drift, no change of framing. The
 * caller decides how long the mouth runs, which is far shorter than how long the
 * sentence stays on screen.
 */
export function DonaNorma({ expressao, tamanho = "m", descricao, falando = false, flutuar = true }: Props) {
  const parada = repouso(expressao);
  const [quadro, setQuadro] = useState<Expressao>(parada);
  const [sorrindo, setSorrindo] = useState(parada === "satisfeita");
  const ultimo = useRef<Expressao>(parada);

  // Preloading all four on mount is what keeps the first cycle from flashing.
  useEffect(() => {
    for (const e of QUADROS) {
      const img = new Image();
      img.src = caminho(e);
    }
  }, []);

  // A smile is a reaction, not a resting face: it holds for a few seconds and then
  // settles back to calm.
  useEffect(() => {
    if (parada !== "satisfeita") {
      setSorrindo(false);
      return;
    }
    setSorrindo(true);
    const id = window.setTimeout(() => setSorrindo(false), SORRISO_MS);
    return () => window.clearTimeout(id);
  }, [parada, expressao]);

  const descanso: Expressao = sorrindo ? "satisfeita" : "serena";

  useEffect(() => {
    if (!falando || pediuMenosMovimento()) {
      setQuadro(descanso);
      return;
    }

    let vivo = true;
    let id = 0;
    const proximo = () => {
      if (!vivo) return;
      const opcoes = BOCA_ABERTA.filter((e) => e !== ultimo.current);
      const escolhido = opcoes[Math.floor(Math.random() * opcoes.length)] ?? "contente";
      ultimo.current = escolhido;
      setQuadro(escolhido);
      id = window.setTimeout(proximo, RITMO_MIN + Math.random() * (RITMO_MAX - RITMO_MIN));
    };
    id = window.setTimeout(proximo, RITMO_MIN);

    return () => {
      vivo = false;
      window.clearTimeout(id);
      ultimo.current = descanso;
      setQuadro(descanso);
    };
  }, [falando, descanso]);

  const classes = [
    "dn-norma",
    `dn-norma--${tamanho}`,
    flutuar ? "dn-norma--flutua" : "",
    falando ? "dn-norma--falando" : "",
  ]
    .filter(Boolean)
    .join(" ");

  return (
    <figure className={classes}>
      <img className="dn-norma-face" src={caminho(quadro)} alt={ALT[parada]} draggable={false} />
      <figcaption className="sen-oculto">{descricao}</figcaption>
    </figure>
  );
}

/**
 * Dona Norma with something to say.
 *
 * Used wherever a screen would otherwise print a flat sentence at someone: an empty
 * state, a finished queue, a type that fell below its goal.
 */
export function NormaDiz({
  expressao,
  titulo,
  children,
  tamanho = "m",
}: {
  expressao: Expressao;
  titulo: string;
  children: ReactNode;
  tamanho?: TamanhoDaNorma;
}) {
  return (
    <div className="dn-fala">
      <DonaNorma expressao={expressao} tamanho={tamanho} descricao={titulo} />
      <div className="dn-fala-balao">
        <strong className="dn-fala-titulo">{titulo}</strong>
        <div className="dn-fala-corpo">{children}</div>
      </div>
    </div>
  );
}
