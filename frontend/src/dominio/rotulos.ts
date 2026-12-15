/** The names the panel shows. Nothing here computes; it only names. */

import type { Braco } from "../api/cego";

/** The six document types, in the fixed alphabetical order the blind queue needs. */
export const TIPOS: readonly string[] = ["budget", "form", "invoice", "letter", "memo", "resume"];

const TIPO_PT: Record<string, string> = {
  budget: "Orçamento",
  form: "Formulário",
  invoice: "Nota fiscal",
  letter: "Carta",
  memo: "Memorando",
  resume: "Currículo",
};

const BRACO_PT: Record<Braco, string> = {
  aceito_auto: "Aceito automático",
  revisao_humana: "Revisão humana",
  recusado_auto: "Recusado automático",
};

const MODO_PT: Record<string, string> = {
  percentual: "Percentual por tipo",
  margem: "Margem de erro alvo",
  joelho: "Joelho da curva",
};

/** Return the Portuguese label of a document type, or the raw value if unknown. */
export function rotuloDoTipo(tipo: string): string {
  return TIPO_PT[tipo] ?? tipo;
}

/** Return the Portuguese label of a decision arm. */
export function rotuloDoBraco(braco: Braco): string {
  return BRACO_PT[braco] ?? braco;
}

/** Return the Portuguese label of a sampling mode. */
export function rotuloDoModo(modo: string): string {
  return MODO_PT[modo] ?? modo;
}

/** The one-line explanation of each sampling mode, shown next to the control. */
export const EXPLICACAO_DO_MODO: Record<string, string> = {
  percentual: "Uma taxa fixa por tipo, com amostragem estratificada fixa.",
  margem: "A forma fechada que resolve para a margem de erro alvo, com correção de população finita.",
  joelho: "Para onde o próximo documento deixa de comprar precisão.",
};

const ESTIMANDO_PT: Record<string, string> = {
  precisao_incondicional: "Precisão do leitor",
  taxa_escape: "Taxa de escape",
  taxa_descoberta_falsa: "Taxa de descoberta falsa do encaminhamento",
  taxa_recusa_indevida: "Taxa de recusa indevida",
};

/** Return the estimand's full name, which always travels next to its number. */
export function rotuloDoEstimando(quantidade: string): string {
  return ESTIMANDO_PT[quantidade] ?? quantidade;
}
