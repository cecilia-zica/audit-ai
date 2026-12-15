/** Plausible figures for the demonstration mode.
 *
 * None of this is a measurement, and the panel never shows it without the banner
 * that says so. It exists so a week with nothing ingested can still be walked
 * through from end to end, and its shapes are the API's own types, so a route that
 * changes breaks this file at compile time instead of drifting away from it.
 */

import type { ItemDaFila, Revelacao } from "../api/cego";
import { segundaDaSemana } from "../dominio/calendario";
import { fpc, margemPlanejada } from "../dominio/estimativa";
import type {
  ConfiguracaoAuditoria,
  CriterioDaSemana,
  Intervalo,
  Estimativa,
  MatrizDeConfusao,
  MeuTrabalho,
  PainelDaSemana,
  PlanoDaSemana,
  ReprovacaoDoTipo,
  Semana,
} from "../api/rotas";

// A ordem em que a API devolve os tipos (`dominio/contrato.py`), que não é a ordem
// alfabética de `dominio/rotulos.ts`: esta mimetiza a resposta, aquela é a da fila cega.
const TIPOS_DA_API = ["invoice", "form", "letter", "memo", "resume", "budget"] as const;
const POPULACAO = [44, 58, 36, 55, 53, 54];
const AMOSTRA = [14, 18, 11, 18, 17, 17];
const PRECISAO = [0.93, 0.89, 0.72, 0.95, 0.91, 0.87];
const ESTADO = ["ok", "atencao", "alerta", "ok", "ok", "atencao"];

const MINUTOS = 1.5;
const NIVEL = 0.95;
const Z_DO_NIVEL = 1.96;

/** The sampling plan a week of this size would produce. */
export function planoDeExemplo(semana: number): PlanoDaSemana {
  const linhas = TIPOS_DA_API.map((tipo, i) => {
    const N = POPULACAO[i] ?? 0;
    const n = AMOSTRA[i] ?? 0;
    return {
      tipo,
      n_populacao: N,
      n_amostra: n,
      peso: n ? N / n : 0,
      fpc: fpc(N, n),
      horas: (n * MINUTOS) / 60,
    };
  });
  const n_populacao = linhas.reduce((t, l) => t + l.n_populacao, 0);
  const n_amostra = linhas.reduce((t, l) => t + l.n_amostra, 0);
  return {
    semana,
    linhas,
    braco_do_piso: "aceito_auto" as const,
    n_populacao,
    n_amostra,
    horas_censo: (n_populacao * MINUTOS) / 60,
    horas_amostra: (n_amostra * MINUTOS) / 60,
    economia: 1 - n_amostra / n_populacao,
  };
}

function estimativaDeExemplo(
  quantidade: string,
  estrato: string | null,
  valor: number,
  n: number,
  N: number,
  meta: number | null,
  status: string | null,
  condicional: boolean,
): Estimativa {
  const margem = margemPlanejada(valor, Math.max(1, n), N, NIVEL);
  return {
    quantidade,
    estrato,
    valor,
    erro_padrao: margem / Z_DO_NIVEL,
    intervalo: {
      inferior: Math.max(0, valor - margem),
      superior: Math.min(1, valor + margem),
      nivel: NIVEL,
    },
    n_amostra: n,
    n_populacao: N,
    condicional,
    meta,
    p_ajustado: status === "alerta" ? 0.004 : 0.21,
    status,
  };
}

/** A week where the audit has already run and one type is in trouble. */
export function metricasDeExemplo(semana: number): PainelDaSemana {
  return {
    semana,
    limiar_vigente: "aceite>=0.90;recusa<0.60",
    // As duas taxas sao derivadas das contagens tambem aqui, para a demonstracao
    // nunca mostrar uma proporcao que nao fecha com os numeros ao lado dela.
    cobertura: {
      recebidos: 300,
      auditaveis: 300,
      amostra: 95,
      concluidos: 95,
      taxa_amostra: 95 / 300,
      conclusao: 95 / 95,
    },
    precisao_por_tipo: TIPOS_DA_API.map((tipo, i) =>
      estimativaDeExemplo(
        "precisao_incondicional",
        tipo,
        PRECISAO[i] ?? 0.9,
        AMOSTRA[i] ?? 1,
        POPULACAO[i] ?? 1,
        0.9,
        ESTADO[i] ?? "ok",
        false,
      ),
    ),
    escape: estimativaDeExemplo("taxa_escape", null, 0.041, 95, 300, 0.05, "ok", true),
    descoberta_falsa: estimativaDeExemplo("taxa_descoberta_falsa", null, 0.067, 95, 300, null, null, true),
    recusa_indevida: estimativaDeExemplo("taxa_recusa_indevida", null, 0.082, 31, 96, 0.1, "atencao", true),
  };
}

/** One reviewer's own progress, part way through. */
export function trabalhoDeExemplo(semana: number, pessoa: string): MeuTrabalho {
  const atribuidos = 47;
  const revisados = 19;
  return {
    semana,
    pessoa,
    atribuidos,
    revisados,
    progresso: revisados / atribuidos,
    restantes: atribuidos - revisados,
    horas_feitas: (revisados * MINUTOS) / 60,
    horas_restantes: ((atribuidos - revisados) * MINUTOS) / 60,
  };
}

/** What the AI said against what the reviewers found, with the confusions a demo needs. */
export function matrizDeExemplo(): MatrizDeConfusao {
  const cruas = [
    [13, 0, 0, 0, 0, 1],
    [3, 14, 0, 0, 1, 0],
    [0, 0, 8, 2, 1, 0],
    [0, 0, 0, 17, 1, 0],
    [1, 0, 0, 0, 16, 0],
    [0, 4, 0, 0, 1, 12],
  ];
  return {
    tipos: [...TIPOS_DA_API],
    cruas,
    celulas: cruas.map((linha, i) => linha.map((n) => (n * (POPULACAO[i] ?? 1)) / Math.max(1, AMOSTRA[i] ?? 1))),
    n_revisado: cruas.reduce((t, l) => t + l.reduce((a, b) => a + b, 0), 0),
  };
}

/** The criteria a reviewer ticks for each type, in the shape of the real worksheet. */

/** As tres semanas que a demonstracao oferece, a ultima sendo a atual. */
export const SEMANAS_DE_EXEMPLO = [47, 48, 49] as const;

/**
 * Real document ids, taken one in every eight from `data/docs`.
 *
 * The files are not a single numbered run: they carry three prefixes (`Dte`, `Dtr`,
 * `Dva`) inherited from the corpus split, so an id cannot be computed from a number
 * and has to be picked from the list that exists.
 */
const ACERVO = [
  "Dte00000", "Dte00008", "Dte00016", "Dte00025", "Dte00033", "Dte00041", "Dte00250", "Dte00258",
  "Dte00266", "Dte00275", "Dte00283", "Dte00291", "Dte00350", "Dte00358", "Dte00366", "Dte00375",
  "Dte00383", "Dte00391", "Dtr00000", "Dtr00008", "Dtr00016", "Dtr00025", "Dtr00033", "Dtr00041",
  "Dtr00050", "Dtr00058", "Dtr00066", "Dtr00075", "Dtr00083", "Dtr00091", "Dtr00500", "Dtr00508",
  "Dtr00516", "Dtr00525", "Dtr00533", "Dtr00541", "Dtr00550", "Dtr00558", "Dtr00566", "Dtr00575",
  "Dtr00583", "Dtr00591", "Dtr00700", "Dtr00708", "Dtr00716", "Dtr00725", "Dtr00733", "Dtr00741",
  "Dtr00750", "Dtr00758", "Dtr00766", "Dtr00775", "Dtr00783", "Dtr00791", "Dva00000", "Dva00008",
  "Dva00016", "Dva00025", "Dva00033", "Dva00041", "Dva00250", "Dva00258", "Dva00266", "Dva00275",
  "Dva00283", "Dva00291", "Dva00350", "Dva00358", "Dva00366", "Dva00375", "Dva00383", "Dva00391",
] as const;

/**
 * A deterministic shuffle, so the same week always draws the same documents.
 *
 * The demonstration has to behave like the audit it demonstrates: a draw that
 * changes on every render would contradict the whole point of a committed seed.
 * This is a linear congruential step, which is enough to scatter an index and
 * costs nothing — it decides which picture to show, never a number on screen.
 */
function docDaSemana(semana: number, posicao: number): string {
  const semente = (semana * 7919 + posicao * 104729) >>> 0;
  return ACERVO[((semente * 1664525 + 1013904223) >>> 0) % ACERVO.length]!;
}

/**
 * A queue of real scanned documents to walk through.
 *
 * The pictures are the same files the API serves in `Dados reais` — only the
 * numbers around them are illustrative. Showing a placeholder here made the demo
 * claim the product cannot display a document, which is the opposite of true.
 */
export function filaDeExemplo(semana: number): ItemDaFila[] {
  const total = 47;
  const feitos = 19;
  return Array.from({ length: 6 }, (_, i) => {
    const posicao = feitos + i + 1;
    const doc = docDaSemana(semana, posicao);
    // Um em cada tres traz duas paginas, emendando o scan seguinte. Com todos de
    // uma pagina so, o trocador de pagina nunca e exercitado e ninguem descobre
    // que ele quebrou.
    const segunda = i % 3 === 1 ? docDaSemana(semana, posicao + 100) : null;
    return {
      amostra_id: -(i + 1),
      doc_id: doc,
      url_imagem: `/api/documentos/${doc}`,
      posicao,
      total,
      paginas: segunda ? [`/api/documentos/${doc}`, `/api/documentos/${segunda}`] : undefined,
    };
  });
}

/** What the AI "had said" about a demonstration document. */
export function revelacaoDeExemplo(resposta: string): Revelacao {
  const errou = resposta === "letter";
  return {
    saida: errou ? "memo" : resposta,
    decisao: "aceito_auto",
    confianca: errou ? 0.63 : 0.94,
    previsao_sombra: resposta,
    versao_leitor: "leitor-2.4.1",
    versao_motor: "motor-0.9.3",
    acertou: !errou,
  };
}

/** The policy the other examples were built under. */
export function configDeExemplo(): ConfiguracaoAuditoria {
  return {
    elegibilidade: {
      bracos: ["aceito_auto", "revisao_humana", "recusado_auto"],
      excluir_ja_auditado: true,
      apenas_decisao_vigente: true,
    },
    amostra: {
      modo: "margem",
      margem_alvo: 0.05,
      nivel: 0.95,
      p_esperado: 0.9,
      ganho_minimo: 0.0005,
      taxa_por_tipo: Object.fromEntries(TIPOS_DA_API.map((t) => [t, 0.1])),
      piso: 30,
      braco_do_piso: "aceito_auto",
      minimo_por_tipo: 5,
      teto: 140,
    },
    metas: {
      precisao: 0.9,
      teto_escape: 0.05,
      teto_recusa_indevida: 0.1,
      alfa: 0.05,
      corrigir_multiplicidade: true,
      semanas_para_alarme: 2,
      limite_v_cramer: 0.1,
    },
    custos: {
      minutos_por_documento: MINUTOS,
      custo_hora: 0,
      horas_disponiveis_semana: 8,
    },
  };
}


/**
 * The three weeks the demonstration offers, the last one being the current one.
 *
 * One week is not a demonstration of a weekly audit: the point is that the measure
 * repeats and can be compared, and a selector with a single entry hides that.
 */
export function semanasDeExemplo(): Semana[] {
  return SEMANAS_DE_EXEMPLO.map((semana) => ({
    semana,
    total: 300,
    inicio: diaDaSemana(semana, 0),
    fim: diaDaSemana(semana, 6),
    estratos: TIPOS_DA_API.flatMap((tipo, i) =>
      (["aceito_auto", "revisao_humana", "recusado_auto"] as const).map((braco, b) => ({
        tipo,
        braco,
        n: [34, 11, 5][b]! + ((semana + i) % 4),
      })),
    ),
  }));
}

/**
 * The two reviewers mid-week, deliberately uneven.
 *
 * An even split would make the per-reviewer card look like decoration. The point
 * of it is the week where one person is nearly done and the other has barely
 * started, which the week's own total reports as perfectly healthy.
 */
export function revisoresDeExemplo(semana: number): MeuTrabalho[] {
  const fatias = [
    { pessoa: "ezequiel", atribuidos: 48, revisados: 41 },
    { pessoa: "simone", atribuidos: 47, revisados: 12 },
  ];
  return fatias.map(({ pessoa, atribuidos, revisados }) => ({
    semana,
    pessoa,
    atribuidos,
    revisados,
    progresso: revisados / atribuidos,
    restantes: atribuidos - revisados,
    horas_feitas: (revisados * MINUTOS) / 60,
    horas_restantes: ((atribuidos - revisados) * MINUTOS) / 60,
  }));
}

/**
 * Where the review refuses, in the illustrative week.
 *
 * Built so the two failure shapes are both visible: a criterion that fails often
 * across documents that otherwise hold up, and documents that fail everything at
 * once. A clean demo week would make the card look like it has nothing to say.
 */
export function criteriosDeExemplo(): CriterioDaSemana[] {
  const linhas: [string, string, number, number][] = [
    ["invoice", "Discriminação dos itens completa", 14, 5],
    ["budget", "Validade da proposta declarada", 17, 5],
    ["form", "Assinatura presente", 18, 4],
    ["invoice", "Valor total presente", 14, 2],
    ["resume", "Sem período em branco maior que um ano", 17, 2],
    ["memo", "Numeração interna presente", 18, 1],
    ["letter", "Data presente", 11, 0],
  ];
  return linhas
    .map(([tipo, criterio, n, ruins]) => ({
      tipo,
      criterio,
      n_revisado: n,
      n_reprovado: ruins,
      taxa: ruins / n,
      intervalo: faixaDeWilson(ruins, n),
    }))
    .sort((a, b) => b.taxa - a.taxa);
}

export function reprovacoesDeExemplo(): ReprovacaoDoTipo[] {
  return [
    { tipo: "invoice", n_revisado: 14, n_reprovado: 6, por_um_criterio: 5, por_todos: 1, sem_criterio: 0 },
    { tipo: "budget", n_revisado: 17, n_reprovado: 5, por_um_criterio: 4, por_todos: 1, sem_criterio: 0 },
    { tipo: "form", n_revisado: 18, n_reprovado: 4, por_um_criterio: 4, por_todos: 0, sem_criterio: 0 },
    { tipo: "resume", n_revisado: 17, n_reprovado: 2, por_um_criterio: 1, por_todos: 1, sem_criterio: 0 },
  ];
}

/** Wilson, the same shape the API returns, so the demo card draws the same bands. */
function faixaDeWilson(acertos: number, n: number, nivel = 0.95): Intervalo {
  const z = 1.959963984540054;
  const p = acertos / n;
  const d = 1 + (z * z) / n;
  const centro = (p + (z * z) / (2 * n)) / d;
  const meia = (z * Math.sqrt((p * (1 - p)) / n + (z * z) / (4 * n * n))) / d;
  return { inferior: Math.max(0, centro - meia), superior: Math.min(1, centro + meia), nivel };
}

/** The day a demonstration week starts or ends, so the picker can show real dates. */
function diaDaSemana(semana: number, deslocamento: number): string {
  const segunda = segundaDaSemana(2026, semana);
  segunda.setUTCDate(segunda.getUTCDate() + deslocamento);
  return segunda.toISOString().slice(0, 10);
}
