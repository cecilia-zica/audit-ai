/** What Dona Norma has to say, decided from facts alone.
 *
 * Every line is built from a number the screen already holds, interpolated at the
 * moment it is said. There is no greeting, no encouragement and no line that would
 * still be true on any other screen: if the state carries no fact, she says nothing
 * and the caller renders her quiet. That is the whole difference between a
 * character and an assistant that interrupts.
 *
 * This module is pure. It knows no React, no network and no component.
 */

import { horas as formatarHoras, inteiro, proporcao } from "../dominio/formato";

export type Expressao = "serena" | "contente" | "atenta" | "satisfeita";

export type Fala = {
  /** Identity of the line, so the same one is never said twice in a session. */
  chave: string;
  expressao: Expressao;
  texto: string;
  /** The demonstration warning stays up; everything else fades on its own. */
  permanente?: boolean;
};

export type Fatos =
  | {
      tela: "plano";
      semana: number;
      /** Auditable documents in the week, or null when the reader may not see them. */
      populacao: number | null;
      sorteada: boolean;
      total: number;
      revisados: number;
      /** Hours still ahead of THIS person, not of the week. */
      horas: number;
      /** Margin points the documents still in the queue would buy. */
      ganhoRestante?: number;
      ultima?: "acertou" | "discordou";
    }
  | {
      tela: "metricas";
      revisados: number;
      largura: number | null;
      emAlerta: readonly string[];
      emAtencao: readonly string[];
      concluida: boolean;
    }
  | {
      tela: "admin";
      n: number;
      horas: number;
      margem: number;
      modo: string;
      piso: number;
      bracoDoPiso: string;
      meta: number;
      mudou: boolean;
    };

/** The mark every line carries while the panel is reading illustrative numbers. */
const MARCA_ILUSTRATIVA = " (dado ilustrativo)";

/**
 * Say the same thing the real numbers would say, and declare what they are.
 *
 * Replacing every line with "these numbers are illustrative" made her mute for the
 * whole demonstration, which is where she is most needed: nobody watching a live
 * demo has the real panel to compare against. She reads the illustrative week as
 * she would read a real one, and the parenthesis keeps the claim honest without
 * costing her the sentence.
 */
function comoIlustrativa(fala: Fala): Fala {
  return { ...fala, texto: `${fala.texto.replace(/\s*$/, "")}${MARCA_ILUSTRATIVA}` };
}

/**
 * Everything she could truthfully say about the current state, most relevant first.
 *
 * The first entry is what she volunteers on her own; the rest is what a click walks
 * through. The last entry is always a plain summary of the screen, so a click never
 * has to invent a sentence to have something to show.
 *
 * Args:
 *     fatos: What the open screen knows right now.
 *     demonstracao: Whether the panel is reading illustrative numbers.
 *
 * Returns:
 *     The ordered lines, possibly empty.
 */
export type QuemFala = { id: string; nome: string; papel: string };

export function falasDoEstado(fatos: Fatos | null, demonstracao: boolean, quem?: QuemFala | null): Fala[] {
  if (!fatos) return [];

  const gatilho =
    fatos.tela === "plano"
      ? falaDoPlano(fatos)
      : fatos.tela === "metricas"
        ? falaDasMetricas(fatos)
        : falaDoAdmin(fatos);

  const resumo = resumoDoEstado(fatos);
  const lista = [saudacao(quem, fatos), gatilho, resumo].filter((f): f is Fala => f !== null);
  const unicas = lista.filter((f, i) => lista.findIndex((o) => o.chave === f.chave) === i);
  return demonstracao ? unicas.map(comoIlustrativa) : unicas;
}

/**
 * She greets by name and says what that person has in front of them.
 *
 * An analyst hears about their own slice of the queue; whoever reads the whole
 * panel hears the state of the week. Both come from numbers the screen already has.
 */
function saudacao(quem: QuemFala | null | undefined, fatos: Fatos): Fala | null {
  if (!quem) return null;
  const primeiroNome = quem.nome.split(" ")[0] ?? quem.nome;

  if (fatos.tela === "plano") {
    if (!fatos.sorteada) {
      return {
        chave: `saudacao-${quem.id}`,
        expressao: "serena",
        texto:
          fatos.populacao === null
            ? `Oi, ${primeiroNome}. A semana ${fatos.semana} ainda não foi sorteada, então você não tem fatia.`
            : `Oi, ${primeiroNome}. A semana ${fatos.semana} tem ${inteiro(fatos.populacao)} documentos auditáveis e ainda não foi sorteada.`,
      };
    }
    const faltam = Math.max(0, fatos.total - fatos.revisados);
    if (quem.papel === "analista") {
      return {
        chave: `saudacao-${quem.id}`,
        expressao: faltam === 0 ? "satisfeita" : "serena",
        texto:
          faltam === 0
            ? `Oi, ${primeiroNome}. Sua fatia desta semana está revisada por inteiro, não sobrou nada na fila.`
            : `Oi, ${primeiroNome}. Você tem ${inteiro(faltam)} ${faltam === 1 ? "documento" : "documentos"} e ${formatarHoras(fatos.horas)} de trabalho.`,
      };
    }
    const auditaveis = fatos.populacao === null ? "" : `${inteiro(fatos.populacao)} auditáveis, `;
    return {
      chave: `saudacao-${quem.id}`,
      expressao: "serena",
      texto: `Oi, ${primeiroNome}. Semana ${fatos.semana}: ${auditaveis}${inteiro(fatos.total)} sorteados, ${inteiro(fatos.revisados)} já revisados.`,
    };
  }
  return null;
}

/** The state of the open screen, said plainly. Always available to a click. */
function resumoDoEstado(fatos: Fatos): Fala | null {
  switch (fatos.tela) {
    case "plano": {
      const auditaveis = fatos.populacao === null ? "" : `${inteiro(fatos.populacao)} documentos auditáveis, `;
      // "sorteados" sozinho se le como a semana inteira, e o numero e a fatia de quem
      // esta olhando. As horas restantes tambem sao dela.
      const cabecalho = `Semana ${fatos.semana}: ${auditaveis}${inteiro(fatos.total || 0)} na sua fatia, ${formatarHoras(fatos.horas)} pela frente.`;
      if (!fatos.sorteada) {
        return {
          chave: `resumo-plano-${fatos.semana}-sem-sorteio`,
          expressao: "serena",
          texto:
            fatos.populacao === null
              ? `Semana ${fatos.semana}: nada sorteado para você ainda.`
              : `Semana ${fatos.semana}: ${inteiro(fatos.populacao)} documentos auditáveis e nenhum sorteado ainda. O botão Sortear lote abre a fila.`,
        };
      }
      const faltam = Math.max(0, fatos.total - fatos.revisados);
      return {
        chave: `resumo-plano-${fatos.semana}-${fatos.revisados}-${fatos.total}`,
        expressao: faltam === 0 ? "satisfeita" : "serena",
        texto:
          faltam === 0
            ? `${cabecalho} A fila está vazia: as ${inteiro(fatos.total)} revisões foram feitas.`
            : `${cabecalho} ${faltam === 1 ? "Falta 1 na fila" : `Faltam ${inteiro(faltam)} na fila`}.`,
      };
    }
    case "metricas": {
      if (!fatos.revisados) {
        return {
          chave: "resumo-metricas-vazio",
          expressao: "serena",
          texto: "Ainda não há revisão nesta semana, e a fila fica na aba Plano e revisão.",
        };
      }
      const partes = [
        `${inteiro(fatos.revisados)} ${fatos.revisados === 1 ? "revisão concluída" : "revisões concluídas"}.`,
      ];
      if (fatos.emAlerta.length) {
        partes.push(`${listar(fatos.emAlerta)} ${fatos.emAlerta.length === 1 ? "está" : "estão"} em alerta.`);
      } else {
        partes.push("Nenhum tipo em alerta.");
      }
      if (fatos.emAtencao.length) {
        partes.push(`${listar(fatos.emAtencao)} em atenção.`);
      }
      return {
        chave: `resumo-metricas-${fatos.revisados}-${fatos.emAlerta.length}-${fatos.emAtencao.length}`,
        expressao: fatos.emAlerta.length ? "atenta" : fatos.concluida ? "satisfeita" : "serena",
        texto: partes.join(" "),
      };
    }
    case "admin":
      return {
        chave: `resumo-admin-${fatos.n}-${fatos.modo}-${fatos.piso}-${fatos.meta}`,
        expressao: "serena",
        texto: `A política em vigor: modo ${fatos.modo.toLowerCase()}, margem ± ${proporcao(fatos.margem)}, piso de ${inteiro(fatos.piso)} no braço ${fatos.bracoDoPiso.toLowerCase()}, meta de ${proporcao(fatos.meta)}.`,
      };
  }
}

/**
 * The milestones of a queue, each one a fact about the measurement being built.
 *
 * The 80% line is the knee of the curve said out loud at the moment it matters: it
 * names how little margin the remaining documents actually buy, which is a thing
 * only something that knows the subject would say.
 */
function marcoDaFila(f: Extract<Fatos, { tela: "plano" }>): Fala | null {
  if (!f.sorteada || f.total <= 0) return null;
  const fracao = f.revisados / f.total;
  const faltam = f.total - f.revisados;

  if (faltam === 0) {
    return {
      chave: `marco-100-${f.semana}`,
      expressao: "satisfeita",
      texto: `Você terminou a sua fatia da semana ${f.semana}, obrigada.`,
    };
  }
  if (fracao >= 0.8) {
    const ganho =
      f.ganhoRestante !== undefined && f.ganhoRestante > 0
        ? ` Os últimos ${inteiro(faltam)} compram ${proporcao(f.ganhoRestante)} de margem.`
        : " Daqui para frente cada documento quase não muda o intervalo, porque a curva já achatou.";
    return {
      chave: `marco-80-${f.semana}`,
      expressao: "contente",
      texto: `Faltam ${inteiro(faltam)}.${ganho}`,
    };
  }
  if (fracao >= 0.5) {
    return {
      chave: `marco-50-${f.semana}`,
      expressao: "serena",
      texto: "Metade da fatia, e o intervalo já encolheu quase pela metade junto.",
    };
  }
  if (f.revisados === 1) {
    return { chave: `marco-1-${f.semana}`, expressao: "contente", texto: "Primeira revisão respondida, então o painel já tem um número." };
  }
  return null;
}

function falaDoPlano(f: Extract<Fatos, { tela: "plano" }>): Fala | null {
  if (f.ultima === "acertou") {
    return { chave: `acertou-${f.revisados}`, expressao: "contente", texto: "Nessa aqui a IA acertou." };
  }
  if (f.ultima === "discordou") {
    return {
      chave: `discordou-${f.revisados}`,
      expressao: "atenta",
      texto: "Essa a IA errou, e é justamente disso que a medição se alimenta.",
    };
  }
  const marco = marcoDaFila(f);
  if (marco) return marco;
  if (!f.sorteada) {
    return {
      chave: "sem-sorteio",
      expressao: "serena",
      texto: "Esta semana ainda não foi sorteada, e o botão Sortear lote resolve isso.",
    };
  }
  return null;
}

function falaDasMetricas(f: Extract<Fatos, { tela: "metricas" }>): Fala | null {
  const pior = f.emAlerta[0];
  if (pior) {
    return {
      chave: `alerta-${pior}`,
      expressao: "atenta",
      texto: `${pior} caiu, e o intervalo inteiro dela ficou abaixo da meta, então dá para afirmar que piorou mesmo.`,
    };
  }
  if (f.concluida && f.revisados > 0) {
    // Semana fechada sem alerta ainda tem dois desfechos: ou todo tipo passou com o
    // intervalo inteiro, ou algum cruza a meta e a semana nao decide. Dizer a segunda
    // nas duas contradiz o que a tela mostra ao lado.
    const indecisa = f.emAtencao.length > 0;
    return {
      chave: "semana-medida",
      expressao: "satisfeita",
      texto: indecisa
        ? `${inteiro(f.revisados)} revisões e a semana fechou, mas ${listar(f.emAtencao)} ${f.emAtencao.length === 1 ? "cruza" : "cruzam"} a meta, então ela ainda não decide sozinha.`
        : `${inteiro(f.revisados)} revisões e a semana fechou, com todos os tipos acima da meta e o intervalo inteiro junto.`,
    };
  }
  if (f.revisados > 0 && f.largura !== null) {
    return {
      chave: "abertura-metricas",
      expressao: "serena",
      texto: `${inteiro(f.revisados)} ${f.revisados === 1 ? "revisão" : "revisões"} nesta semana, e o intervalo está largo porque a semana é pequena, não porque a medição esteja ruim.`,
    };
  }
  return null;
}

/** Join names the way a sentence does, with "e" before the last one. */
function listar(nomes: readonly string[]): string {
  if (nomes.length <= 1) return nomes[0] ?? "";
  return `${nomes.slice(0, -1).join(", ")} e ${nomes[nomes.length - 1]}`;
}

function falaDoAdmin(f: Extract<Fatos, { tela: "admin" }>): Fala | null {
  if (!f.mudou) return null;
  return {
    chave: `admin-${f.n}-${f.margem.toFixed(4)}`,
    expressao: "atenta",
    texto: `Agora são ${inteiro(f.n)} documentos e ${formatarHoras(f.horas)}, e com isso a margem fechou para ± ${proporcao(f.margem)}.`,
  };
}
