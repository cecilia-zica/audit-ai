import type { RevisaoFeita } from "../api/rotas";
import { inteiro, proporcao } from "../dominio/formato";
import { rotuloDoTipo } from "../dominio/rotulos";

/**
 * How the reviewer's own answers are spread across the document types.
 *
 * Counted from what they answered, never from what is still in the queue. The
 * pending documents carry the AI's predicted type, and showing their breakdown
 * would tell the reviewer what the AI expects before they open them — which is
 * the one thing the blind queue exists to prevent, and it would quietly undo the
 * week's measurement.
 *
 * So this is a record of their own work: what they have been saying, not what is
 * coming.
 */
export function MeusTipos({ feitas }: { feitas: readonly RevisaoFeita[] }) {
  if (feitas.length === 0) return null;

  const porTipo = new Map<string, number>();
  for (const feita of feitas) porTipo.set(feita.resposta, (porTipo.get(feita.resposta) ?? 0) + 1);

  const linhas = [...porTipo.entries()].sort((a, b) => b[1] - a[1] || a[0].localeCompare(b[0]));
  const maior = Math.max(...linhas.map(([, n]) => n));

  return (
    <div className="dn-meus-tipos">
      {linhas.map(([tipo, n]) => (
        <div className="dn-meus-tipos-linha" key={tipo}>
          <span className="dn-meus-tipos-nome">{rotuloDoTipo(tipo)}</span>
          <div className="dn-barra dn-barra--fina" aria-hidden="true">
            <div className="dn-barra-preenchida" style={{ width: `${(n / maior) * 100}%` }} />
          </div>
          <span className="dn-meus-tipos-n sen-tabular">{inteiro(n)}</span>
          <span className="dn-meus-tipos-pct sen-tabular">{proporcao(n / feitas.length)}</span>
        </div>
      ))}
    </div>
  );
}
