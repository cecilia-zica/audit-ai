import { useMeuTrabalho, useRevisoesFeitas } from "../api/ganchos";
import type { Pessoa } from "../api/rotas";
import { Cartao } from "../componentes/Cartao";
import { Estado } from "../componentes/Estado";
import { MeusTipos } from "../componentes/MeusTipos";
import { PlacaDeNumero } from "../componentes/PlacaDeNumero";
import { horas as formatarHoras, inteiro, proporcao } from "../dominio/formato";

const RAIO = 54;
const TRACO = 14;
const LADO = (RAIO + TRACO) * 2;
/** The clear space inside the ring. The label has to live within it. */
const VAO = (RAIO - TRACO / 2) * 2;
const CORPO_MAX = 30;
/** Average glyph width in this face, as a share of the font size. */
const LARGURA_DO_GLIFO = 0.58;

/**
 * The font size that keeps a label inside the ring.
 *
 * At full progress the label is "100,0%", two characters longer than the usual
 * "47,0%", and a fixed size runs it under the stroke. The number is the reading,
 * so it shrinks to fit rather than being clipped by the ring that frames it.
 */
function corpoDoRotulo(rotulo: string): number {
  const cabe = (VAO * 0.86) / (rotulo.length * LARGURA_DO_GLIFO);
  return Math.min(CORPO_MAX, cabe);
}

/**
 * How far this reviewer has got, and nothing else.
 *
 * There is no precision here, no escape rate and no comparison against the AI, and
 * that is a measurement decision rather than a privilege one: a reviewer who knows
 * the AI is right 94% of the time on memos reads the next memo with that figure in
 * mind, and the review stops being blind. The blind review is the whole measurement.
 */
export function TelaMeuTrabalho({ semana, pessoa }: { semana: number; pessoa: Pessoa }) {
  const trabalho = useMeuTrabalho(semana, pessoa.id);
  const feitas = useRevisoesFeitas(semana, pessoa.id);

  if (trabalho.isPending) {
    return <Estado variante="carregando" mensagem="Buscando o seu progresso desta semana." />;
  }
  if (trabalho.isError || !trabalho.data) {
    return (
      <Estado
        variante="inexistente"
        mensagem={`A semana ${semana} ainda não tem fatia atribuída a você. Quando o lote for sorteado, a sua parte aparece aqui.`}
      />
    );
  }

  const { atribuidos, revisados, restantes, horas_feitas, horas_restantes } = trabalho.data;
  const fracao = atribuidos > 0 ? revisados / atribuidos : 0;
  const volta = 2 * Math.PI * RAIO;

  return (
    <div className="sen-grade">
      <div className="sen-grade sen-grade-2">
        <Cartao titulo={`Semana ${semana}`} assinatura>
          <div className="dn-progresso">
            <svg
              viewBox={`0 0 ${LADO} ${LADO}`}
              width={LADO}
              height={LADO}
              role="img"
              aria-label={`${proporcao(fracao)} da sua fatia revisada: ${inteiro(revisados)} de ${inteiro(atribuidos)}`}
              style={{ maxWidth: "100%", height: "auto" }}
            >
              <circle
                cx={LADO / 2}
                cy={LADO / 2}
                r={RAIO}
                fill="none"
                stroke="var(--sen-viz-grade)"
                strokeWidth={TRACO}
              />
              <circle
                cx={LADO / 2}
                cy={LADO / 2}
                r={RAIO}
                fill="none"
                stroke="var(--sen-viz-serie-1)"
                strokeWidth={TRACO}
                strokeLinecap="round"
                strokeDasharray={`${volta * fracao} ${volta}`}
                transform={`rotate(-90 ${LADO / 2} ${LADO / 2})`}
              />
              <text
                x={LADO / 2}
                y={LADO / 2}
                fontSize={corpoDoRotulo(proporcao(fracao))}
                textAnchor="middle"
                dominantBaseline="central"
                fill="var(--sen-cor-texto-forte)"
                fontWeight={200}
              >
                {proporcao(fracao)}
              </text>
            </svg>
            <div className="dn-progresso-numeros">
              <PlacaDeNumero nome="Revisados" valor={`${inteiro(revisados)} de ${inteiro(atribuidos)}`} />
              <PlacaDeNumero
                nome="Faltam"
                valor={inteiro(restantes)}
                estado={restantes === 0 ? "ok" : undefined}
                nota={restantes === 0 ? "A sua fatia está completa." : undefined}
              />
            </div>
          </div>
        </Cartao>

        <Cartao titulo="O tempo">
          <div className="sen-consequencia">
            <PlacaDeNumero nome="Horas feitas" valor={formatarHoras(horas_feitas)} />
            <PlacaDeNumero
              nome="Horas restantes"
              valor={formatarHoras(horas_restantes)}
              nota={restantes === 0 ? "Nada pendente." : `No ritmo previsto para ${inteiro(restantes)} documentos.`}
            />
          </div>
        </Cartao>
      </div>

      {(feitas.data?.length ?? 0) > 0 && (
        <Cartao titulo="O que você respondeu, por tipo">
          <MeusTipos feitas={feitas.data ?? []} />
        </Cartao>
      )}
    </div>
  );
}
