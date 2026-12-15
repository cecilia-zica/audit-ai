import { useEffect, useRef, useState } from "react";

import type { Braco } from "../api/cego";
import { useConfig, usePlano, useSalvarConfig } from "../api/ganchos";
import type { ConfiguracaoAuditoria, ModoDeAmostra } from "../api/rotas";
import { Cartao } from "../componentes/Cartao";
import { Estado } from "../componentes/Estado";
import { CurvaDeMargem } from "../componentes/CurvaDeMargem";
import { Notas } from "../componentes/Notas";
import { PlacaDeNumero } from "../componentes/PlacaDeNumero";
import { useRelatarFatos } from "../norma/PalcoDaNorma";
import { margemPlanejada } from "../dominio/estimativa";
import { delta, horas as formatarHoras, inteiro, proporcao } from "../dominio/formato";
import { EXPLICACAO_DO_MODO, TIPOS, rotuloDoBraco, rotuloDoModo, rotuloDoTipo } from "../dominio/rotulos";

const BRACOS: readonly Braco[] = ["aceito_auto", "revisao_humana", "recusado_auto"];
const MODOS: readonly ModoDeAmostra[] = ["percentual", "margem", "joelho"];
const ESPERA_MS = 400;

/**
 * The screen that sets the policy, and shows what each control costs.
 *
 * Every edit is a real PUT to /config, so the plan the panel redraws underneath is
 * the plan the weekly job would actually run. There is no local preview that could
 * disagree with the server.
 */
export function TelaAdmin({ semana }: { semana: number }) {
  const config = useConfig();
  const plano = usePlano(semana);
  const salvar = useSalvarConfig(semana);
  const [rascunho, setRascunho] = useState<ConfiguracaoAuditoria | null>(null);
  const anterior = useRef<{ n: number; horas: number; margem: number } | null>(null);
  const atual = useRef<{ n: number; horas: number; margem: number } | null>(null);

  useEffect(() => {
    if (config.data && rascunho === null) setRascunho(config.data);
  }, [config.data, rascunho]);

  useEffect(() => {
    if (!rascunho || !config.data || rascunho === config.data) return;
    const id = window.setTimeout(() => salvar.mutate(rascunho), ESPERA_MS);
    return () => window.clearTimeout(id);
    // The draft is the only trigger: the mutation and the query are stable identities.
  }, [rascunho]);

  // The consequence is measured before any early return, so the hook below is never
  // called conditionally.
  if (plano.data && rascunho) {
    const regra = rascunho.amostra;
    const medida = {
      n: plano.data.n_amostra,
      horas: plano.data.horas_amostra,
      margem: margemPlanejada(regra.p_esperado, plano.data.n_amostra, plano.data.n_populacao, regra.nivel),
    };
    if (!atual.current || atual.current.n !== medida.n || atual.current.horas !== medida.horas) {
      anterior.current = atual.current;
      atual.current = medida;
    }
  }

  const agora = atual.current;
  const antes = anterior.current;
  useRelatarFatos(
    agora && rascunho
      ? {
          tela: "admin",
          n: agora.n,
          horas: agora.horas,
          margem: agora.margem,
          modo: rotuloDoModo(rascunho.amostra.modo),
          piso: rascunho.amostra.piso,
          bracoDoPiso: rotuloDoBraco(rascunho.amostra.braco_do_piso),
          meta: rascunho.metas.precisao,
          mudou: antes !== null,
        }
      : null,
  );

  if (config.isPending || !rascunho) {
    return <Estado variante="carregando" mensagem="Buscando a política de auditoria vigente." />;
  }
  if (config.isError) {
    return <Estado variante="erro" mensagem={config.error.message} />;
  }

  const { amostra, metas, custos, elegibilidade: eleg } = rascunho;
  const bracos = eleg.bracos ?? [];
  const mudar = (parte: Partial<ConfiguracaoAuditoria>) => setRascunho({ ...rascunho, ...parte });

  return (
    <div className="sen-grade">
      <Cartao
        titulo="A consequência da regra"
        assinatura
        acao={<span className="sen-apoio">{salvar.isPending ? "Aplicando…" : "Política aplicada"}</span>}
      >
        {plano.isError || !agora ? (
          <Estado
            variante="inexistente"
            mensagem={`Sob esta política a semana ${semana} não tem documentos auditáveis, então não há plano a mostrar. Volte a incluir um braço na elegibilidade.`}
          />
        ) : (
          <div className="sen-consequencia">
            <PlacaDeNumero
              nome="Documentos sorteados"
              valor={inteiro(agora.n)}
              nota={antes ? `antes ${inteiro(antes.n)} · ${delta(agora.n - antes.n, inteiro)}` : undefined}
            />
            <PlacaDeNumero
              nome="Margem de erro"
              valor={`± ${proporcao(agora.margem)}`}
              nota={
                antes
                  ? `antes ± ${proporcao(antes.margem)} · ${delta(agora.margem - antes.margem, proporcao)}`
                  : `ao nível ${proporcao(amostra.nivel)}`
              }
            />
            <PlacaDeNumero
              nome="Horas de revisão"
              valor={formatarHoras(agora.horas)}
              nota={
                antes
                  ? `antes ${formatarHoras(antes.horas)} · ${delta(agora.horas - antes.horas, formatarHoras)}`
                  : `de ${formatarHoras(custos.horas_disponiveis_semana)} disponíveis`
              }
            />
            <PlacaDeNumero nome="População auditável" valor={inteiro(plano.data?.n_populacao ?? 0)} />
          </div>
        )}
        {plano.data && rascunho && (
          <>
          <CurvaDeMargem
            n_populacao={plano.data.n_populacao}
            n_atual={plano.data.n_amostra}
            p={rascunho.amostra.p_esperado}
            nivel={rascunho.amostra.nivel}
          />
          <Notas
            itens={[
              "Cada documento a mais estreita a margem, e estreita cada vez menos: é por isso que a curva cai rápido e depois quase deita.",
              "O ponto marcado é onde a política em vigor está. Puxá-lo para a direita custa horas e devolve pouca margem.",
            ]}
          />
          </>
        )}
      </Cartao>

      <div className="sen-tiras">
        <details className="sen-recolhivel">
          <summary>
            <span className="sen-recolhivel-titulo">Custos</span>
            <span className="sen-apoio">{`${custos.minutos_por_documento} min por documento · ${formatarHoras(custos.horas_disponiveis_semana)} por semana`}</span>
          </summary>
          <div className="sen-grupo">
            <p className="sen-grupo-nota">É daqui que sai toda hora que aparece no painel.</p>
            <Numero
              id="minutos"
              rotulo="Minutos por documento"
              valor={custos.minutos_por_documento}
              passo={0.1}
              aoMudar={(v) => mudar({ custos: { ...custos, minutos_por_documento: v } })}
            />
            <Numero
              id="horas_disponiveis"
              rotulo="Horas por semana"
              valor={custos.horas_disponiveis_semana}
              passo={0.5}
              aoMudar={(v) => mudar({ custos: { ...custos, horas_disponiveis_semana: v } })}
              dica="O orçamento contra o qual a conta de horas do topo é lida."
            />
          </div>
          {salvar.isError && <Estado variante="erro" mensagem={salvar.error.message} />}
        </details>
        <details className="sen-recolhivel">
          <summary>
            <span className="sen-recolhivel-titulo">Elegibilidade</span>
            <span className="sen-apoio">{`${bracos.length} de 3 braços auditáveis`}</span>
          </summary>
          <div className="sen-grupo">
            <h3 className="sen-grupo-titulo">Braços auditáveis</h3>
            <p className="sen-grupo-nota">
              É este filtro que faz um percentual pequeno ser suficiente: o que não pode mudar uma decisão sai do
              denominador.
            </p>
            {BRACOS.map((braco) => (
              <label key={braco} className="sen-caixa">
                <input
                  type="checkbox"
                  checked={bracos.includes(braco)}
                  onChange={(e) =>
                    mudar({
                      elegibilidade: {
                        ...eleg,
                        bracos: e.target.checked ? [...bracos, braco] : bracos.filter((b: Braco) => b !== braco),
                      },
                    })
                  }
                />
                {rotuloDoBraco(braco)}
              </label>
            ))}
          </div>
        </details>
        <details className="sen-recolhivel">
          <summary>
            <span className="sen-recolhivel-titulo">Metas</span>
            <span className="sen-apoio">{`precisão ${proporcao(metas.precisao)} · alfa ${metas.alfa}`}</span>
          </summary>
          <div className="sen-grupo">
            <h3 className="sen-grupo-titulo">O que conta como bom</h3>
            <Numero
              id="precisao"
              rotulo="Precisão mínima"
              valor={metas.precisao}
              passo={0.01}
              aoMudar={(v) => mudar({ metas: { ...metas, precisao: v } })}
              dica="Incondicional. É a linha tracejada da tela de Métricas."
            />
            <Numero
              id="teto_escape"
              rotulo="Teto do escape"
              valor={metas.teto_escape}
              passo={0.01}
              aoMudar={(v) => mudar({ metas: { ...metas, teto_escape: v } })}
              dica="Condicional ao ponto de operação da semana. Nunca se chama precisão."
            />
            <Numero
              id="teto_recusa"
              rotulo="Teto da recusa indevida"
              valor={metas.teto_recusa_indevida}
              passo={0.01}
              aoMudar={(v) => mudar({ metas: { ...metas, teto_recusa_indevida: v } })}
              dica="Também condicional ao ponto de operação."
            />
          </div>
          <div className="sen-grupo">
            <h3 className="sen-grupo-titulo">Como uma queda é declarada</h3>
            <p className="sen-grupo-nota">
              Uma semana sozinha não separa 87,7% de 90%; a evidência se acumula ao longo das semanas.
            </p>
            <Numero
              id="alfa"
              rotulo="Alfa"
              valor={metas.alfa}
              passo={0.01}
              aoMudar={(v) => mudar({ metas: { ...metas, alfa: v } })}
              dica="Nível do teste unilateral contra a meta."
            />
            <label className="sen-caixa" title="Benjamini-Hochberg sobre os seis tipos testados na mesma semana.">
              <input
                type="checkbox"
                checked={metas.corrigir_multiplicidade}
                onChange={(e) =>
                  mudar({
                    metas: {
                      ...metas,
                      corrigir_multiplicidade: e.target.checked,
                    },
                  })
                }
              />
              Corrigir multiplicidade
            </label>
          </div>
        </details>
      </div>

      <Cartao titulo="Tamanho da amostra">
        <div className="sen-grupo">
          <div className="sen-campo" style={{ gridColumn: "1 / -1" }}>
            <label className="sen-etiqueta" htmlFor="modo">
              Modo
            </label>
            <select
              id="modo"
              value={amostra.modo}
              onChange={(e) =>
                mudar({
                  amostra: {
                    ...amostra,
                    modo: e.target.value as ModoDeAmostra,
                  },
                })
              }
            >
              {MODOS.map((m) => (
                <option key={m} value={m}>
                  {rotuloDoModo(m)}
                </option>
              ))}
            </select>
            <p className="sen-apoio">{EXPLICACAO_DO_MODO[amostra.modo]}</p>
          </div>

          {amostra.modo === "margem" && (
            <Numero
              id="margem_alvo"
              rotulo="Margem alvo"
              valor={amostra.margem_alvo}
              passo={0.005}
              aoMudar={(v) => mudar({ amostra: { ...amostra, margem_alvo: v } })}
              dica="Quanto menor a margem, maior a amostra e maior a conta de horas."
            />
          )}
          {amostra.modo === "joelho" && (
            <Numero
              id="ganho_minimo"
              rotulo="Ganho mínimo"
              valor={amostra.ganho_minimo}
              passo={0.0001}
              aoMudar={(v) => mudar({ amostra: { ...amostra, ganho_minimo: v } })}
              dica="Onde o próximo documento deixa de comprar precisão suficiente para valer a hora."
            />
          )}
          <Numero
            id="nivel"
            rotulo="Nível"
            valor={amostra.nivel}
            passo={0.01}
            aoMudar={(v) => mudar({ amostra: { ...amostra, nivel: v } })}
            dica="Nível de confiança do intervalo."
          />
          <Numero
            id="p_esperado"
            rotulo="Proporção esperada"
            valor={amostra.p_esperado}
            passo={0.01}
            aoMudar={(v) => mudar({ amostra: { ...amostra, p_esperado: v } })}
            dica="A proporção em torno da qual a margem é calculada."
          />
        </div>

        {amostra.modo === "percentual" && (
          <div className="sen-grupo">
            <h3 className="sen-grupo-titulo">Taxa por tipo</h3>
            {TIPOS.map((tipo) => (
              <Numero
                key={tipo}
                id={`taxa-${tipo}`}
                rotulo={rotuloDoTipo(tipo)}
                valor={amostra.taxa_por_tipo?.[tipo] ?? 0.1}
                passo={0.01}
                aoMudar={(v) =>
                  mudar({
                    amostra: {
                      ...amostra,
                      taxa_por_tipo: {
                        ...(amostra.taxa_por_tipo ?? {}),
                        [tipo]: v,
                      },
                    },
                  })
                }
              />
            ))}
          </div>
        )}

        <div className="sen-grupo">
          <h3 className="sen-grupo-titulo">Limites</h3>
          <Numero
            id="piso"
            rotulo={`Mínimo em ${rotuloDoBraco(amostra.braco_do_piso).toLowerCase()}`}
            valor={amostra.piso}
            passo={1}
            aoMudar={(v) => mudar({ amostra: { ...amostra, piso: Math.round(v) } })}
            dica={`A amostra tira pelo menos esse tanto do braço ${rotuloDoBraco(amostra.braco_do_piso).toLowerCase()}, mesmo que a conta peça menos. É onde um erro vira decisão sem ninguém olhar.`}
          />
          <Numero
            id="minimo_por_tipo"
            rotulo="Mínimo por tipo"
            valor={amostra.minimo_por_tipo}
            passo={1}
            aoMudar={(v) =>
              mudar({
                amostra: { ...amostra, minimo_por_tipo: Math.round(v) },
              })
            }
            dica="Nenhum tipo fica abaixo disso, por menor que seja seu volume."
          />
          <Numero
            id="teto"
            rotulo="Teto da amostra"
            valor={amostra.teto}
            passo={5}
            aoMudar={(v) => mudar({ amostra: { ...amostra, teto: Math.round(v) } })}
            dica="O máximo que a semana pode pedir nos modos por taxa e por joelho. No modo por margem o tamanho sai da conta da margem e este teto não entra."
          />
        </div>
      </Cartao>
    </div>
  );
}

type NumeroProps = {
  id: string;
  rotulo: string;
  valor: number;
  passo: number;
  aoMudar: (valor: number) => void;
  dica?: string;
};

/** One numeric control. It commits on change, and the panel redraws underneath. */
function Numero({ id, rotulo, valor, passo, aoMudar, dica }: NumeroProps) {
  return (
    <div className="sen-campo">
      <label className="sen-etiqueta" htmlFor={id} title={dica}>
        {rotulo}
      </label>
      <input
        id={id}
        type="number"
        step={passo}
        value={valor}
        title={dica}
        onChange={(e) => {
          const v = Number(e.target.value);
          if (!Number.isNaN(v)) aoMudar(v);
        }}
      />
    </div>
  );
}
