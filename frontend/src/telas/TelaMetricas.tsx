import { type CSSProperties, useState } from "react";

import type { Estimativa } from "../api/rotas";
import {
  useConfig,
  useCriteriosDaSemana,
  usePlano,
  useMatriz,
  useMetricas,
  usePessoas,
  useReprovacoes,
  useRevisores,
  useSemanas,
  useSerie,
} from "../api/ganchos";
import { BarraDeComposicao } from "../componentes/BarraDeComposicao";
import { CaminhoDaAmostra } from "../componentes/CaminhoDaAmostra";
import { Cartao } from "../componentes/Cartao";
import { Estado } from "../componentes/Estado";
import { FaixaDeSecao } from "../componentes/FaixaDeSecao";
import { FatiaPorRevisor } from "../componentes/FatiaPorRevisor";
import { FormasDeReprovar, OndeReprova } from "../componentes/OndeReprova";
import { GraficoBanda, type SerieDaBanda } from "../componentes/GraficoBanda";
import { Notas } from "../componentes/Notas";
import {
  type Celula,
  type Confusao,
  MatrizDeConfusao,
  concordanciaDaMatriz,
  confusoesDaMatriz,
} from "../componentes/MatrizDeConfusao";
import { Pilula } from "../componentes/Pilula";
import { PlacaDeNumero } from "../componentes/PlacaDeNumero";
import { TabelaDoPlano } from "../componentes/TabelaDoPlano";
import { ReguaDeTaxa } from "../componentes/ReguaDeTaxa";
import { SerieComBanda } from "../componentes/SerieComBanda";
import { SerieDeComposicao } from "../componentes/SerieDeComposicao";
import { useRelatarFatos } from "../norma/PalcoDaNorma";
import { composicaoPorTipo, deltaEntre, resolvidoSozinho, serieDeBracos } from "../dominio/censo";
import { anteriorDe, mudouDeVerdade, ondeOLimiarMudou, serieDe, todasAcimaDoTeto } from "../dominio/serie";
import { ORDEM_DO_ESTADO, estadoDaApi } from "../dominio/estimativa";
import { horas as formatarHoras, intervalo as formatarIntervalo, inteiro, proporcao } from "../dominio/formato";
import { rotuloDoTipo } from "../dominio/rotulos";

/**
 * What was measured this week, read in the order someone decides in:
 * what am I looking at, which type is worst, and can I trust the number.
 *
 * Every figure here is estimated and tested in `dominio/estatistica.py` and arrives
 * ready from `GET /semanas/{s}/metricas`. This screen does no statistics of its own.
 */
/** Nomes de tipo em texto corrido, com "e" antes do ultimo. */
function listarTipos(tipos: readonly string[]): string {
  if (tipos.length <= 1) return tipos[0] ?? "";
  return `${tipos.slice(0, -1).join(", ")} e ${tipos[tipos.length - 1]}`;
}

/**
 * The census block: what the AI did with every document, before any estimate.
 *
 * It is drawn from `GET /semanas`, which counts all the documents rather than the
 * sampled ones, so the figures are exact and carry no interval. That is why it sits
 * in its own card with its own scope mark: a reader who takes these for sampled
 * numbers would think the audit is far more certain than it is, and a reader who
 * takes the sampled ones for a census would think the opposite.
 */
function CartaoDeCenso({ semana }: { semana: number }) {
  const semanas = useSemanas();
  if (semanas.isPending || semanas.isError || !semanas.data) return null;

  const indice = semanas.data.findIndex((s) => s.semana === semana);
  const atual = semanas.data[indice];
  if (!atual) return null;

  const anterior = indice > 0 ? semanas.data[indice - 1] : undefined;
  const linhas = composicaoPorTipo(atual);
  const sozinho = resolvidoSozinho(atual);
  const deltas = anterior ? deltaEntre(anterior, atual) : undefined;

  return (
    <Cartao
      titulo="O que a IA fez com a semana"
      acao={<span className="dn-escopo">censo · {inteiro(atual.total)} documentos</span>}
    >
      <div className="dn-censo">
        <div className="dn-veredito-numeros">
          <div className="dn-veredito-item">
            <span className="sen-etiqueta">A IA resolveu sozinha</span>
            <span className="dn-veredito-valor sen-tabular">{proporcao(sozinho)}</span>
            <span className="sen-apoio">aceitou ou recusou sem passar por ninguém</span>
          </div>
        </div>

        <BarraDeComposicao linhas={linhas} deltas={deltas} />

        <Notas
          itens={[
            anterior
              ? `Variação em pontos percentuais da fatia que foi para a mesa, contra a semana ${anterior.semana}.`
              : "Não há semana anterior para comparar.",
          ]}
        />
      </div>
    </Cartao>
  );
}

/**
 * The AI's behaviour across the weeks, on the census side.
 *
 * It answers a different question from the quality trend further down: not whether
 * the AI is right more often, but whether it is deciding more often and where the
 * work is landing. Exact counts, so no band and no interval.
 */
function CartaoDaCompos() {
  const semanas = useSemanas();
  const serie = serieDeBracos(semanas.data ?? []);
  if (serie.length < 2) return null;

  return (
    <Cartao
      titulo="Semana a semana, onde os documentos caíram"
      acao={<span className="dn-escopo">censo · contagem exata</span>}
    >
      <div className="dn-censo">
        <SerieDeComposicao semanas={serie} />
        <Notas itens={["A largura da barra é o volume da semana. O percentual é quanto a IA resolveu sozinha."]} />
      </div>
    </Cartao>
  );
}

/**
 * The same quantity across the weeks, with the one rule that keeps it honest.
 *
 * A difference between two weeks is only called a change when the intervals do not
 * touch. Overlapping intervals are consistent with nothing having moved, and a panel
 * that announced every wobble would train its reader to act on noise.
 */
function CartaoDaTendencia({ semana }: { semana: number }) {
  const serie = useSerie();
  const paineis = serie.data ?? [];

  // A recusa indevida e a taxa que a politica da um teto e que decide a semana; as
  // outras duas sao lidas na regua da semana corrente, onde cabem melhor.
  const pontos = serieDe(paineis, (p) => p.recusa_indevida);
  if (pontos.length < 2) return null;

  const atual = pontos.find((p) => p.semana === semana) ?? pontos[pontos.length - 1]!;
  const anterior = anteriorDe(pontos, atual.semana);
  const teto = atual.teto ?? undefined;
  const limiarMudou = ondeOLimiarMudou(pontos).includes(atual.semana);

  return (
    <Cartao titulo="A recusa indevida, semana a semana">
      <SerieComBanda pontos={pontos} meta={teto} nomeDoEstimando="recusa indevida" />
      <Notas
        itens={[
          todasAcimaDoTeto(pontos)
            ? "Todas as semanas passam do teto com a faixa inteira, não só com o ponto."
            : "Nem toda semana passa do teto com a faixa inteira.",
          // Tres estados, nao dois: "nao mudou" e "nao havia com o que comparar" sao
          // coisas diferentes, e dizer a primeira no lugar da segunda e afirmar uma
          // comparacao que nunca aconteceu.
          !anterior
            ? `A semana ${inteiro(atual.semana)} é a primeira medida da série, então não há semana anterior para comparar com ela.`
            : mudouDeVerdade(anterior, atual)
              ? `A semana ${inteiro(atual.semana)} mudou de verdade em relação à ${inteiro(anterior.semana)}: as faixas das duas não se encostam.`
              : `Entre a semana ${inteiro(anterior.semana)} e a ${inteiro(atual.semana)} as faixas se sobrepõem, então a diferença não é uma mudança: é a amostra se mexendo.`,
          ...(limiarMudou ? ["O losango marca onde o corte mudou. Dali para trás não se compara."] : []),
        ]}
      />
    </Cartao>
  );
}

/**
 * Each reviewer's own slice, which the week's total cannot show.
 *
 * "95 de 95" reads the same whether the work was split evenly or one person
 * carried all of it, and only one of those needs a manager to do something.
 */
function CartaoDosRevisores({ semana }: { semana: number }) {
  const revisores = useRevisores(semana);
  const pessoas = usePessoas();
  if (!revisores.data || revisores.data.length === 0) return null;

  const nomeDe = (id: string) => pessoas.data?.find((p) => p.id === id)?.nome ?? id;

  return (
    <Cartao titulo="Quanto cada revisor já respondeu">
      <FatiaPorRevisor revisores={revisores.data} nomeDe={nomeDe} />
    </Cartao>
  );
}

/**
 * What the week's audit costs, and where the hours go.
 *
 * This used to be a tab of its own, built around a curve comparing the sample
 * against a census nobody was ever going to run. The question a manager actually
 * asks is narrower and belongs beside the coverage: does this week fit the hours
 * there are, and which type is eating them.
 */
function CartaoDoCusto({ semana }: { semana: number }) {
  const plano = usePlano(semana);
  const config = useConfig();
  if (!plano.data || !config.data) return null;

  const orcamento = config.data.custos.horas_disponiveis_semana;
  const horas = plano.data.horas_amostra;
  const cabe = orcamento <= 0 || horas <= orcamento;

  return (
    <Cartao
      titulo="O que esta semana custa"
      acao={<span className="dn-escopo">plano da semana</span>}
    >
      <div className="dn-censo">
        <div className="dn-veredito-numeros">
          <PlacaDeNumero
            nome="Horas de revisão"
            valor={formatarHoras(horas)}
            estado={cabe ? "ok" : "alerta"}
            barra={orcamento > 0 ? { valor: Math.min(1, horas / orcamento), estado: cabe ? "ok" : "alerta" } : undefined}
            nota={
              orcamento > 0
                ? `de ${formatarHoras(orcamento)} disponíveis na semana`
                : "sem orçamento de horas definido"
            }
          />
          <PlacaDeNumero
            nome="Economia sobre o censo"
            valor={proporcao(plano.data.economia)}
            nota={`revisar tudo custaria ${formatarHoras(plano.data.horas_censo)}`}
          />
        </div>

        <TabelaDoPlano plano={plano.data} />
      </div>
    </Cartao>
  );
}

/**
 * What the review refuses on, which the acceptance rate cannot say.
 *
 * The rate says how much was refused; the checklist says what for, and only the
 * second is something anyone can fix. The two shapes of refusal sit beside it
 * because they call for opposite responses: ask the client for the missing piece,
 * or block a document that is not there.
 */
function CartaoDeReprovacao({ semana }: { semana: number }) {
  const criterios = useCriteriosDaSemana(semana);
  const formas = useReprovacoes(semana);
  const comFalha = (criterios.data ?? []).filter((c) => c.n_reprovado > 0);
  if (comFalha.length === 0) return null;

  return (
    <Cartao
      titulo="Onde a revisão reprova"
      acao={<span className="dn-escopo">amostra, com intervalo</span>}
    >
      <div className="dn-censo">
        <OndeReprova criterios={criterios.data ?? []} />
        <FormasDeReprovar linhas={formas.data ?? []} />
        <Notas
          itens={[
            "A banda é o intervalo da taxa: vários destes critérios foram vistos poucas vezes.",
            "Falhar um critério é documento que existe e precisa de correção; falhar todos é documento que não está ali.",
          ]}
        />
      </div>
    </Cartao>
  );
}

export function TelaMetricas({ semana }: { semana: number }) {
  const metricas = useMetricas(semana);
  const matriz = useMatriz(semana);
  const config = useConfig();
  const semanasCarregadas = useSemanas();
  // A celula que a lista de confusoes esta apontando, compartilhada com a matriz.
  const [apontada, setApontada] = useState<Celula | null>(null);
  const painel = metricas.data ?? null;
  const alertas = (painel?.precisao_por_tipo ?? [])
    .filter((e) => estadoDaApi(e.status) === "alerta")
    .map((e) => rotuloDoTipo(e.estrato ?? ""));
  const atencoes = (painel?.precisao_por_tipo ?? [])
    .filter((e) => estadoDaApi(e.status) === "atencao")
    .map((e) => rotuloDoTipo(e.estrato ?? ""));
  const maisLarga = (painel?.precisao_por_tipo ?? []).reduce(
    (m, e) => Math.max(m, e.intervalo.superior - e.intervalo.inferior),
    0,
  );
  useRelatarFatos(
    painel
      ? {
          tela: "metricas",
          revisados: painel.cobertura.concluidos,
          largura: painel.precisao_por_tipo.length ? maisLarga : null,
          emAlerta: alertas,
          emAtencao: atencoes,
          concluida: painel.cobertura.amostra > 0 && painel.cobertura.concluidos >= painel.cobertura.amostra,
        }
      : null,
  );

  if (metricas.isPending) {
    return <Estado variante="carregando" mensagem="Buscando as medições desta semana." />;
  }
  if (metricas.isError || !metricas.data) {
    // Tres situacoes diferentes, e so uma delas pede acao de quem esta olhando: a
    // semana nunca foi carregada, foi carregada e nao sorteada, ou sorteada e ainda
    // sem resposta. Dizer "sem dados" nas tres mandaria a pessoa consertar a coisa
    // errada nas outras duas.
    // Enquanto a lista de semanas nao chegou nao da para saber qual dos dois e, e
    // chutar faz a tela piscar "nao foi ingerida" numa semana que foi.
    if (semanasCarregadas.isPending) {
      return <Estado variante="carregando" mensagem="Buscando as medições desta semana." />;
    }
    const carregada = (semanasCarregadas.data ?? []).some((s) => s.semana === semana);
    return carregada ? (
      <Estado
        variante="inexistente"
        mensagem={`A semana ${semana} ainda não tem medição. Sorteie o lote na tela Plano e revisão e responda ao menos um documento; o número aparece aqui assim que a primeira revisão é gravada.`}
      />
    ) : (
      <Estado
        variante="sem-carga"
        mensagem={`A semana ${semana} não foi ingerida, então não há o que medir nela. Rode a ingestão dessa semana e ela passa a aparecer aqui.`}
      />
    );
  }

  const { cobertura, precisao_por_tipo, escape, descoberta_falsa, recusa_indevida, limiar_vigente } = metricas.data;

  const linhas = [...precisao_por_tipo].sort((a, b) => {
    const ordem = ORDEM_DO_ESTADO[estadoDaApi(a.status)] - ORDEM_DO_ESTADO[estadoDaApi(b.status)];
    // Dentro do mesmo estado, o pior e o de menor piso de intervalo, nao o maior tipo:
    // media alta com intervalo largo esconde um caso pior que media um pouco menor e
    // intervalo apertado, e ordenar por populacao respondia uma pergunta que ninguem fez.
    return ordem !== 0 ? ordem : a.intervalo.inferior - b.intervalo.inferior;
  });
  const pior = linhas[0];
  const emAlerta = linhas.filter((l) => estadoDaApi(l.status) === "alerta");
  // A meta e politica, nao preferencia de tela: vem da configuracao vigente, e o
  // fallback de 0.9 que morava aqui fazia o painel afirmar uma meta que a politica
  // podia nunca ter definido.
  const meta = linhas.find((l) => l.meta != null)?.meta ?? config.data?.metas?.precisao;

  // A meta em texto, escrita uma vez: sem politica definida a frase diz isso, em vez
  // de inventar um numero que ninguem configurou.
  const alvo = meta != null ? proporcao(meta) : "a meta, que a política não define";

  const series: SerieDaBanda[] = linhas.map((l) => ({
    rotulo: rotuloDoTipo(l.estrato ?? ""),
    ponto: l.valor,
    inferior: l.intervalo.inferior,
    superior: l.intervalo.superior,
    estado: estadoDaApi(l.status),
  }));

  const condicionais = [escape, descoberta_falsa, recusa_indevida].filter((e): e is Estimativa => e !== null);

  if (cobertura.concluidos === 0) {
    return (
      <div className="sen-grade">
        <Estado
          variante="vazio"
          mensagem={`A semana ${semana} tem ${inteiro(cobertura.amostra)} documentos sorteados e nenhum revisado. Abra a tela Plano e revisão, responda um documento na fila às cegas e volte aqui: o primeiro número aparece imediatamente.`}
        />
      </div>
    );
  }

  return (
    <div className="sen-grade">
      {/* Volume antes de qualidade: quanto trabalho chegou numa pessoa e composicao
          por tipo sao censo, e respondem a pergunta que vem antes de "acerta quanto". */}
      <FaixaDeSecao de="ia" />
      <CartaoDeCenso semana={semana} />
      <CartaoDaCompos />

      {/* O veredito da semana antes dos graficos: da para ler esta semana, e tem algo
          errado nela? Tres numeros soltos em unidades diferentes nao respondiam isso. */}
      <FaixaDeSecao de="auditoria" />
      <Cartao titulo="O caminho da amostra desta semana">
        <CaminhoDaAmostra cobertura={cobertura} />
      </Cartao>

      <CartaoDosRevisores semana={semana} />
      <CartaoDoCusto semana={semana} />
      <CartaoDeReprovacao semana={semana} />

      <FaixaDeSecao de="comparacao" />
      <div className="dn-veredito" data-estado={emAlerta.length ? "alerta" : atencoes.length ? "atencao" : "ok"}>
        <div className="dn-veredito-frase">
          <span className="dn-escopo">amostra, com intervalo</span>
          <strong>
            {emAlerta.length
              ? `${inteiro(emAlerta.length)} ${emAlerta.length === 1 ? "tipo" : "tipos"} em alerta`
              : atencoes.length
                ? `${inteiro(atencoes.length)} ${atencoes.length === 1 ? "tipo cruza" : "tipos cruzam"} a meta`
                : "Todos os tipos dentro da meta"}
          </strong>
          <span className="sen-apoio">
            {emAlerta.length
              ? `${listarTipos(alertas)} ${alertas.length === 1 ? "ficou" : "ficaram"} abaixo de ${alvo} com o intervalo inteiro.`
              : atencoes.length
                ? `${inteiro(atencoes.length)} ${atencoes.length === 1 ? "tipo cruza" : "tipos cruzam"} a meta de ${alvo}: a amostra não decide.`
                : `Todos acima de ${alvo}, com o intervalo inteiro.`}
          </span>
        </div>

        <div className="dn-veredito-numeros">
          {/* Todo tipo em alerta aparece, e nao so o pior: a frase ao lado conta
              quantos sao, e mostrar um so deixava os outros sem rosto. Sem alerta
              nenhum, o pior tipo segue como a leitura da semana. */}
          {(emAlerta.length > 0 ? emAlerta : pior ? [pior] : []).map((linha) => (
            <PlacaDeNumero
              key={linha.estrato ?? "sem-tipo"}
              nome={`${emAlerta.length > 0 ? "Alerta" : "Pior tipo"} · ${rotuloDoTipo(linha.estrato ?? "")}`}
              valor={proporcao(linha.valor)}
              estado={estadoDaApi(linha.status)}
              barra={{
                valor: linha.valor,
                estado: estadoDaApi(linha.status),
                faixa: linha.intervalo,
                meta,
              }}
              nota={
                meta != null
                  ? `${formatarIntervalo(linha.intervalo.inferior, linha.intervalo.superior)} · meta ${proporcao(meta)}`
                  : formatarIntervalo(linha.intervalo.inferior, linha.intervalo.superior)
              }
            />
          ))}
        </div>
      </div>

      <CartaoDaTendencia semana={semana} />

      <Cartao titulo="Precisão por tipo, pior primeiro">
        <GraficoBanda series={series} meta={meta} nomeDoEstimando="precisão do leitor" />
        <div className="sen-rolagem">
          <table className="sen-tabela">
            <thead>
              <tr>
                <th scope="col">Tipo</th>
                <th scope="col" className="sen-numero">
                  Revisados
                </th>
                <th scope="col" className="sen-numero">
                  Precisão
                </th>
                <th scope="col" className="sen-numero">
                  Intervalo
                </th>
                <th scope="col">Estado</th>
              </tr>
            </thead>
            <tbody>
              {linhas.map((l) => {
                const estado = estadoDaApi(l.status);
                return (
                  <tr key={l.estrato ?? l.quantidade} className={estado === "alerta" ? "sen-linha--alerta" : undefined}>
                    <th scope="row">{rotuloDoTipo(l.estrato ?? "")}</th>
                    <td className="sen-numero">{inteiro(l.n_amostra)}</td>
                    <td className="sen-numero">{proporcao(l.valor)}</td>
                    <td className="sen-numero">{formatarIntervalo(l.intervalo.inferior, l.intervalo.superior)}</td>
                    <td>
                      <Pilula
                        estado={estado}
                        titulo={l.p_ajustado != null ? `p ajustado ${l.p_ajustado.toFixed(3)}` : undefined}
                      />
                    </td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
      </Cartao>

      <Cartao
        titulo="A matriz de confusão"
        acao={
          matriz.data && matriz.data.n_revisado > 0 ? (
            <span className="dn-escopo">
              estimado para {inteiro(cobertura.auditaveis)}, a partir de {inteiro(matriz.data.n_revisado)} revisados
            </span>
          ) : undefined
        }
      >
        {matriz.data && matriz.data.n_revisado > 0 ? (
          <div className="dn-matriz-area">
            <MatrizDeConfusao
              tipos={matriz.data.tipos}
              celulas={matriz.data.celulas}
              cruas={matriz.data.cruas}
              destaque={apontada}
            />
            <div className="dn-confusoes">
              <span className="sen-etiqueta">As confusões desta semana</span>
              <ListaDeConfusoes
                confusoes={confusoesDaMatriz(matriz.data.tipos, matriz.data.celulas, matriz.data.cruas)}
                apontada={apontada}
                aoApontar={setApontada}
              />
              <Notas
                itens={[
                  <>
                    A diagonal é concordância: {concordanciaDaMatriz(matriz.data.cruas)} das{" "}
                    {inteiro(matriz.data.n_revisado)} revisões.
                  </>,
                  <>Célula tracejada foi vista uma vez só: é caso, não padrão.</>,
                ]}
              />
            </div>
          </div>
        ) : (
          <Estado
            variante="vazio"
            mensagem="A matriz aparece depois da primeira revisão: ela cruza o que a IA disse com o que a revisão encontrou."
          />
        )}
      </Cartao>

      {condicionais.length > 0 && (
        <Cartao
          titulo="As taxas condicionais"
          acao={<span className="dn-escopo">corte {limiar_vigente}</span>}
        >
          <div className="dn-reguas">
            {condicionais.map((e) => (
              <ReguaDeTaxa key={e.quantidade} estimativa={e} />
            ))}
          </div>
          <Notas itens={["Se o corte mudar, estas três não se comparam com as semanas anteriores."]} />
        </Cartao>
      )}
    </div>
  );
}

/**
 * The off-diagonal cells as a ranked bar chart, biggest confusion first.
 *
 * It used to be a list of sentences with a tick on the left, which gave eight rows
 * the same weight however different the counts were. The bar is the row's own
 * background, so the size of a confusion reads before the number does.
 */
function ListaDeConfusoes({
  confusoes,
  apontada,
  aoApontar,
}: {
  confusoes: readonly Confusao[];
  apontada: Celula | null;
  aoApontar: (c: Celula | null) => void;
}) {
  const maior = Math.max(1, ...confusoes.map((c) => c.ponderado));
  const mesma = (c: Confusao) => apontada?.previsto === c.previsto && apontada?.revisado === c.revisado;

  return (
    <ul className="dn-confusoes-lista">
      {confusoes.map((c) => (
        <li key={`${c.previsto}-${c.revisado}`} style={{ "--parte": `${(c.crua / maior) * 100}%` } as CSSProperties}>
          {/* Botao, e nao so um `li` com `onMouseEnter`: assim a mesma ligacao com a
              matriz existe pelo teclado, e nao so para quem usa o mouse. */}
          <button
            type="button"
            className="dn-confusao-botao"
            aria-pressed={mesma(c)}
            onMouseEnter={() => aoApontar(c)}
            onMouseLeave={() => aoApontar(null)}
            onFocus={() => aoApontar(c)}
            onBlur={() => aoApontar(null)}
            onClick={() => aoApontar(mesma(c) ? null : c)}
          >
            <span className="dn-confusao-texto">
              {rotuloDoTipo(c.previsto)}{" "}
              <span className="dn-confusao-seta" aria-hidden="true">
                →
              </span>{" "}
              <span className="dn-confusao-era">era</span> {rotuloDoTipo(c.revisado)}
            </span>
            {/* Os dois numeros sao escalas diferentes e precisam dizer qual e qual:
                "10" com "n=3" embaixo se le como "3 documentos e 10 confusoes". */}
            <span className="dn-confusao-numeros">
              <strong className="sen-tabular">
                ≈{inteiro(Math.round(c.ponderado))} <span className="dn-confusao-unidade">estimados</span>
              </strong>
              <span className="dn-confusao-n">
                a partir de <span className="sen-tabular">{inteiro(c.crua)}</span>{" "}
                {c.crua === 1 ? "revisado" : "revisados"}
              </span>
            </span>
          </button>
        </li>
      ))}
    </ul>
  );
}
