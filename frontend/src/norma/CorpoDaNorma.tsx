/** The four full-body poses, in the order the progress passes through them. */
const POSES = [
  {
    nome: "tristinha",
    ate: 0.3,
    alt: "Dona Norma segurando a prancheta, ainda no começo da fila",
  },
  {
    nome: "neutra",
    ate: 0.75,
    alt: "Dona Norma anotando na prancheta, com a revisão em andamento",
  },
  {
    nome: "animadinha",
    ate: 0.999,
    alt: "Dona Norma acenando, com a maior parte da fila revisada",
  },
  {
    nome: "comemorando",
    ate: Infinity,
    alt: "Dona Norma comemorando com o documento revisado na mão",
  },
] as const;

/** Return the pose that belongs to a share of the queue already reviewed. */
export function poseDoProgresso(progresso: number): (typeof POSES)[number] {
  const limpo = Number.isFinite(progresso) ? Math.min(Math.max(progresso, 0), 1) : 0;
  // A ultima pose fecha a lista com `Infinity`, entao sempre existe uma escolhida.
  return POSES.find((p) => limpo < p.ate) ?? POSES[POSES.length - 1]!;
}

/**
 * Dona Norma reacting to how much of the queue is done.
 *
 * The character is the progress bar's second reading: the number says 62% and the
 * pose says what 62% feels like. The low pose is deliberately not miserable — it
 * means "there is a lot left", not "you are failing", and a mascot that sulks at
 * someone starting their work would be worse than no mascot.
 */
export function CorpoDaNorma({ progresso, tamanho = 148 }: { progresso: number; tamanho?: number }) {
  const pose = poseDoProgresso(progresso);
  return (
    <figure className="dn-corpo" style={{ width: tamanho }}>
      <img
        className="dn-corpo-img"
        src={`/norma/corpo/${pose.nome}.png`}
        alt={pose.alt}
        width={tamanho}
        height={tamanho}
        // A pose muda junto com a fila e nao precisa estar pronta antes dela.
        loading="lazy"
        decoding="async"
      />
    </figure>
  );
}
