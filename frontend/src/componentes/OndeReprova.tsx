import type { CriterioDaSemana, ReprovacaoDoTipo } from "../api/rotas";
import { inteiro, proporcao } from "../dominio/formato";
import { rotuloDoTipo } from "../dominio/rotulos";

/**
 * Which checklist item the review refuses on, worst first.
 *
 * The acceptance rate says how much was refused; this says what for, which is the
 * thing someone can act on. An item that fails across many documents is a process
 * leak and gets a fix upstream; one that fails once is a case.
 *
 * The rate comes from the reviewed sample, so each bar carries the band of its
 * interval. Several of these rest on a handful of reviews, and a bare bar would
 * read as a measured fact rather than an estimate.
 */
export function OndeReprova({ criterios }: { criterios: readonly CriterioDaSemana[] }) {
  const comFalha = criterios.filter((c) => c.n_reprovado > 0);
  if (comFalha.length === 0) return null;

  return (
    <div className="dn-reprova">
      {comFalha.map((c) => (
        <div className="dn-reprova-linha" key={`${c.tipo}-${c.criterio}`}>
          <span className="dn-reprova-tipo">{rotuloDoTipo(c.tipo)}</span>
          <span className="dn-reprova-criterio">{c.criterio}</span>

          <div
            className="dn-barra dn-barra--fina"
            role="img"
            aria-label={`${c.criterio} em ${rotuloDoTipo(c.tipo)}: ${proporcao(c.taxa)} de reprovação em ${inteiro(c.n_revisado)} revisões`}
          >
            <div className="dn-barra-preenchida" data-estado="alerta" style={{ width: `${c.taxa * 100}%` }} />
            <div
              className="dn-barra-faixa"
              style={{
                left: `${c.intervalo.inferior * 100}%`,
                width: `${(c.intervalo.superior - c.intervalo.inferior) * 100}%`,
              }}
            />
          </div>

          <span className="dn-reprova-taxa sen-tabular">{proporcao(c.taxa)}</span>
          <span className="dn-reprova-n sen-tabular">
            {inteiro(c.n_reprovado)} de {inteiro(c.n_revisado)}
          </span>
        </div>
      ))}
    </div>
  );
}

/**
 * The two shapes a refusal takes, which call for opposite responses.
 *
 * A document missing one item is a document that exists and needs a correction
 * asked of the client. A document failing every item is a document that is not
 * there, and asking for a correction wastes everyone's time.
 */
export function FormasDeReprovar({ linhas }: { linhas: readonly ReprovacaoDoTipo[] }) {
  const comReprovacao = linhas.filter((l) => l.n_reprovado > 0);
  if (comReprovacao.length === 0) return null;

  return (
    <table className="sen-tabela">
      <thead>
        <tr>
          <th scope="col">Tipo</th>
          <th scope="col">Reprovados</th>
          <th scope="col" title="O documento existe e falta uma peça.">
            Por um critério
          </th>
          <th scope="col" title="Falhou em tudo: na prática o documento não está ali.">
            Por todos
          </th>
        </tr>
      </thead>
      <tbody>
        {comReprovacao.map((l) => (
          <tr key={l.tipo}>
            <th scope="row">{rotuloDoTipo(l.tipo)}</th>
            <td className="sen-tabular">
              {inteiro(l.n_reprovado)} de {inteiro(l.n_revisado)}
            </td>
            <td className="sen-tabular">{inteiro(l.por_um_criterio)}</td>
            <td className="sen-tabular">{inteiro(l.por_todos)}</td>
          </tr>
        ))}
      </tbody>
    </table>
  );
}
