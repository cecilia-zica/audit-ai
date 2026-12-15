import type { MeuTrabalho } from "../api/rotas";
import { horas as formatarHoras, inteiro, proporcao } from "../dominio/formato";

/**
 * How far each reviewer got with their own slice.
 *
 * The week's total answers "is the audit done", and that is a different question
 * from "is anyone stuck". Ninety-five of ninety-five reads identically whether two
 * people split the work evenly or one carried all of it, and only the second case
 * needs someone to do something about it this week.
 *
 * Nothing about the AI appears here, so the card stays readable wherever coverage
 * is readable.
 */
export function FatiaPorRevisor({ revisores, nomeDe }: { revisores: readonly MeuTrabalho[]; nomeDe: (id: string) => string }) {
  const comFatia = revisores.filter((r) => r.atribuidos > 0);
  if (comFatia.length === 0) return null;

  return (
    <ul className="dn-revisores">
      {comFatia.map((r) => (
        <li key={r.pessoa} className="dn-revisor" data-pronto={r.restantes === 0 ? "sim" : undefined}>
          <span className="dn-revisor-nome">{nomeDe(r.pessoa)}</span>
          <span className="dn-revisor-conta sen-tabular">
            {inteiro(r.revisados)} de {inteiro(r.atribuidos)}
          </span>
          <div
            className="dn-barra dn-barra--fina"
            role="progressbar"
            aria-valuenow={r.revisados}
            aria-valuemin={0}
            aria-valuemax={r.atribuidos}
            aria-label={`Fatia de ${nomeDe(r.pessoa)}`}
          >
            <div className="dn-barra-preenchida" style={{ width: `${r.progresso * 100}%` }} />
          </div>
          <span className="dn-revisor-pct sen-tabular">{proporcao(r.progresso)}</span>
          <span className="dn-revisor-falta sen-apoio sen-tabular">
            {r.restantes === 0 ? "fatia completa" : `faltam ${inteiro(r.restantes)} · ${formatarHoras(r.horas_restantes)}`}
          </span>
        </li>
      ))}
    </ul>
  );
}
