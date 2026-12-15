import { useEffect, useRef, useState } from "react";

import type { ItemDaFila, Revisavel } from "../api/cego";
import { useCriterios, useEnviarRevisao, useFila, useMetricas, useMeuTrabalho, useRevisoesFeitas } from "../api/ganchos";
import type { Pessoa } from "../api/rotas";
import { Botao } from "../componentes/Botao";
import { CorpoDaNorma } from "../norma/CorpoDaNorma";
import { Cartao } from "../componentes/Cartao";
import { Estado } from "../componentes/Estado";
import { FormularioRevisao, type RespostaDaRevisao } from "../componentes/FormularioRevisao";
import { MinhasRevisoes } from "../componentes/MinhasRevisoes";
import { useRelatarFatos } from "../norma/PalcoDaNorma";
import { RevelacaoIA } from "../componentes/RevelacaoIA";
import { SeloDaSemana } from "../norma/SeloDaSemana";
import { VisorDocumento } from "../componentes/VisorDocumento";
import { margemPlanejada } from "../dominio/estimativa";
import { horas as formatarHoras, inteiro, proporcao } from "../dominio/formato";

type Props = {
  semana: number;
  pessoa: Pessoa;
  /** Hours the whole sample costs, used only to price what is left. */
  /** The seed hash, when this session drew the lot. It is the seal's proof. */
  hashSemente?: string | undefined;
};

/**
 * The blind queue, and the reveal that only exists after an answer is recorded.
 *
 * The slice is this reviewer's own: two people landing on the same document would
 * destroy the double review, which is the only thing that measures the reviewer's
 * own error.
 */
export function TelaFila({ semana, pessoa, hashSemente }: Props) {
  const fila = useFila(semana, pessoa.id);
  const trabalho = useMeuTrabalho(semana, pessoa.id);
  // The week's coverage is the AI's panel, so only a role that already reads it asks
  // for it. It feeds the margin remark and nothing the queue needs to work.
  const leMetricas = pessoa.abas.includes("metricas");
  const metricas = useMetricas(semana, leMetricas);
  const revisar = useEnviarRevisao(semana, pessoa.id);
  const feitas = useRevisoesFeitas(semana, pessoa.id);
  const [corrente, setCorrente] = useState<Revisavel | null>(null);
  const [pulados, setPulados] = useState<readonly number[]>([]);
  const focoDaRevelacao = useRef<HTMLDivElement>(null);

  // So move o foco quando a revelacao acaba de abrir, nunca durante a leitura dela.
  useEffect(() => {
    if (corrente?.estado === "revelada") focoDaRevelacao.current?.focus();
  }, [corrente?.estado, corrente?.item.amostra_id]);

  const itens = fila.data ?? [];
  const primeiro = itens[0];

  // An empty queue says nothing on its own: it is "not drawn yet" or "all done", and
  // telling someone to draw a lot that already ran is the wrong instruction. The
  // person's own slice is what separates the two, and it is also the only count that
  // may be shown here: the week's sample belongs to the week, not to this reviewer.
  const totalDaFatia = trabalho.data?.atribuidos ?? primeiro?.total ?? 0;
  const sorteada = totalDaFatia > 0;
  const revisados = trabalho.data?.revisados ?? (primeiro ? primeiro.posicao - 1 : 0);
  const auditaveis = metricas.data?.cobertura.auditaveis ?? null;
  // As horas sao as da pessoa, nao as da semana: quem tem 48 de 95 documentos gasta
  // metade do tempo da semana, e o backend ja soube dizer quanto em `meu-trabalho`.
  const horasFeitas = trabalho.data?.horas_feitas ?? 0;
  const horasRestantes = trabalho.data?.horas_restantes ?? 0;

  useRelatarFatos(
    fila.data && trabalho.data
      ? {
          tela: "plano",
          semana,
          populacao: auditaveis,
          horas: horasRestantes,
          sorteada,
          total: totalDaFatia,
          revisados,
          ...(auditaveis !== null
            ? {
                ganhoRestante: Math.max(
                  0,
                  margemPlanejada(0.9, Math.max(1, revisados), auditaveis, 0.95) -
                    margemPlanejada(0.9, Math.max(1, totalDaFatia), auditaveis, 0.95),
                ),
              }
            : {}),
          ...(corrente?.estado === "revelada"
            ? { ultima: corrente.revelacao.acertou ? ("acertou" as const) : ("discordou" as const) }
            : {}),
        }
      : null,
  );

  // The checklist comes from the API, which is also what validates it, so the person
  // can never answer a criterion the server would refuse.
  const criterios = useCriterios();
  const criteriosDoTipo = criterios.data ?? {};

  const proximo: ItemDaFila | undefined =
    corrente?.estado === "cega" ? corrente.item : itens.find((i) => !pulados.includes(i.amostra_id));

  const avancar = () => {
    setCorrente(null);
    revisar.reset();
  };

  const progresso = trabalho.data?.progresso ?? 0;
  const completa = sorteada && totalDaFatia > 0 && revisados >= totalDaFatia;

  const corpo = (
    <>
      {fila.isPending && <Estado variante="carregando" mensagem="Buscando os próximos documentos da sua fatia." />}
      {fila.isError && <Estado variante="erro" mensagem={fila.error.message} />}
      {fila.data && itens.length === 0 && completa && (
        <SeloDaSemana
          semana={semana}
          revisados={revisados}
          total={totalDaFatia}
          horas={horasFeitas}
          hashSemente={hashSemente}
        />
      )}
      {fila.data && itens.length === 0 && !completa && (
        <Estado variante="inexistente" mensagem={`A semana ${semana} ainda não foi sorteada, então não existe fila.`} />
      )}

      {corrente?.estado === "revelada" ? (
        <div
          className="sen-grade sen-grade-revisao"
          // A revelacao e a resposta a uma acao da pessoa: quem ouve a tela precisa
          // receber o resultado sem ir procurar, e o foco precisa de um lugar para
          // pousar — senao ele cai no body a cada documento, 48 vezes numa fila.
          ref={focoDaRevelacao}
          tabIndex={-1}
          role="status"
          aria-live="polite"
        >
          <VisorDocumento
            docId={corrente.item.doc_id}
            urlImagem={corrente.item.url_imagem}
            posicao={corrente.item.posicao}
            total={corrente.item.total}
            paginas={corrente.item.paginas}
          />
          <div>
            <RevelacaoIA revelacao={corrente.revelacao} resposta={corrente.resposta} />
            <div className="sen-acoes" style={{ marginTop: "var(--sen-esp-5)" }}>
              <Botao variante="primario" onClick={avancar}>
                Próximo documento
              </Botao>
            </div>
          </div>
        </div>
      ) : (
        proximo && (
          <div className="sen-grade sen-grade-revisao">
            <VisorDocumento
              docId={proximo.doc_id}
              urlImagem={proximo.url_imagem}
              posicao={proximo.posicao}
              total={proximo.total}
            />
            <div>
              <FormularioRevisao
                ocupado={revisar.isPending}
                criterios={criteriosDoTipo}
                aoPular={() => {
                  setPulados((p) => [...p, proximo.amostra_id]);
                  setCorrente(null);
                }}
                aoResponder={(preenchida: RespostaDaRevisao) => {
                  revisar.mutate(
                    {
                      amostra_id: proximo.amostra_id,
                      resposta: preenchida.tipo,
                      corpo: {
                        veredito: preenchida.veredito,
                        comentario: preenchida.comentario,
                        criterios: preenchida.criterios,
                      },
                    },
                    {
                      onSuccess: (revelacao) => {
                        setCorrente({ estado: "revelada", item: proximo, resposta: preenchida.tipo, revelacao });
                      },
                    },
                  );
                }}
              />
              {revisar.isError && <Estado variante="erro" mensagem={revisar.error.message} />}
            </div>
          </div>
        )
      )}
      {/* A lista do que ela ja decidiu, fechada por padrao: e consulta, nao e o
          trabalho. Voltar nela abre em leitura, nunca em edicao. */}
      {(feitas.data?.length ?? 0) > 0 && <MinhasRevisoes feitas={feitas.data ?? []} />}

      {totalDaFatia > 0 && (
        /* O documento e o numero um da tela; isto e o rodape que diz onde a pessoa
           esta. A Norma fica pequena e os numeros ficam ao lado dela, no lugar do
           vao que sobrava. */
        <div className="dn-rodape-fila">
          {!completa && <CorpoDaNorma progresso={progresso} tamanho={84} />}
          <div className="dn-progresso-medida">
            <div className="sen-entre" style={{ marginBottom: "var(--sen-esp-2)" }}>
              <span className="sen-etiqueta">
                {completa
                  ? `Sua fatia: ${inteiro(revisados)} revisões viraram medida`
                  : `${inteiro(revisados)} de ${inteiro(totalDaFatia)} revisados`}
              </span>
              <span className="sen-apoio sen-tabular">{proporcao(progresso)}</span>
            </div>
            <div
              className={completa ? "dn-barra dn-barra--banda" : "dn-barra"}
              role="progressbar"
              aria-valuenow={revisados}
              aria-valuemin={0}
              aria-valuemax={totalDaFatia}
              aria-label="Progresso da sua fatia"
            >
              <div className="dn-barra-preenchida" style={{ width: `${progresso * 100}%` }} />
            </div>
            <dl className="dn-fila-numeros">
              <div>
                <dt>Revisados</dt>
                <dd className="sen-tabular">{inteiro(revisados)}</dd>
              </div>
              <div>
                <dt>Restam</dt>
                <dd className="sen-tabular">{inteiro(Math.max(0, totalDaFatia - revisados))}</dd>
              </div>
              <div>
                <dt>Feitas</dt>
                <dd className="sen-tabular">{formatarHoras(horasFeitas)}</dd>
              </div>
              <div>
                <dt>Pela frente</dt>
                <dd className="sen-tabular">{formatarHoras(horasRestantes)}</dd>
              </div>
            </dl>
          </div>
        </div>
      )}
    </>
  );

  return <Cartao titulo="Fila de revisão às cegas">{corpo}</Cartao>;
}
