/** Which kind of number the section below is made of. */
export type Granularidade = "ia" | "auditoria" | "comparacao";

const SELO: Record<Granularidade, { selo: string; titulo: string }> = {
  ia: { selo: "A IA", titulo: "Decisões automáticas" },
  auditoria: { selo: "Auditoria manual", titulo: "Cobertura da revisão" },
  comparacao: { selo: "IA × auditoria", titulo: "Qualidade estimada" },
};

/**
 * The band that says which kind of number comes next.
 *
 * Three granularities used to sit on one screen without anything separating them,
 * and a reader looking at "72,0% em alerta" had no way to tell whether that came
 * from the AI, from the human review, or from comparing the two. The seal answers
 * that before the first figure is read, which is the only place it is still cheap
 * to answer. Whether each figure is exact or estimated stays on the cards, where
 * the figure is, instead of being promised up here and forgotten on the way down.
 */
export function FaixaDeSecao({ de }: { de: Granularidade }) {
  const { selo, titulo } = SELO[de];
  return (
    <div className="dn-faixa" data-de={de}>
      <span className="dn-faixa-selo">{selo}</span>
      <strong className="dn-faixa-titulo">{titulo}</strong>
    </div>
  );
}
