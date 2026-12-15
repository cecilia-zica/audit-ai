/**
 * Weeks as dates, because nobody remembers what week 49 covers.
 *
 * The range of a week that has documents comes from the documents themselves. For
 * a week with none, there is nothing to read, so the dates are derived from the ISO
 * calendar instead and the week is marked as having no data. The two cases must
 * stay apart on screen: "this week is empty" and "this week was never loaded" send
 * someone to fix different things.
 */

const MESES = ["jan", "fev", "mar", "abr", "mai", "jun", "jul", "ago", "set", "out", "nov", "dez"];

/** The Monday of an ISO week, in the given year. */
export function segundaDaSemana(ano: number, semana: number): Date {
  // 4 de janeiro cai sempre na primeira semana ISO, entao ele ancora a contagem.
  const quatroDeJaneiro = new Date(Date.UTC(ano, 0, 4));
  const diaDaSemana = (quatroDeJaneiro.getUTCDay() + 6) % 7;
  const primeiraSegunda = new Date(quatroDeJaneiro);
  primeiraSegunda.setUTCDate(quatroDeJaneiro.getUTCDate() - diaDaSemana);
  const segunda = new Date(primeiraSegunda);
  segunda.setUTCDate(primeiraSegunda.getUTCDate() + (semana - 1) * 7);
  return segunda;
}

/** How many ISO weeks the year has, 52 or 53. */
export function semanasDoAno(ano: number): number {
  const ultima = segundaDaSemana(ano, 53);
  return ultima.getUTCFullYear() === ano ? 53 : 52;
}

/** "1 a 7 de dez", the way someone says it out loud. */
export function faixaDaSemana(ano: number, semana: number): string {
  const inicio = segundaDaSemana(ano, semana);
  const fim = new Date(inicio);
  fim.setUTCDate(inicio.getUTCDate() + 6);
  const mesInicio = MESES[inicio.getUTCMonth()];
  const mesFim = MESES[fim.getUTCMonth()];
  return mesInicio === mesFim
    ? `${inicio.getUTCDate()} a ${fim.getUTCDate()} de ${mesFim}`
    : `${inicio.getUTCDate()} de ${mesInicio} a ${fim.getUTCDate()} de ${mesFim}`;
}

/** The same range, from the dates the documents actually carry. */
export function faixaDoDado(inicio: string, fim: string): string {
  const de = new Date(`${inicio}T00:00:00Z`);
  const ate = new Date(`${fim}T00:00:00Z`);
  if (Number.isNaN(de.getTime()) || Number.isNaN(ate.getTime())) return "";
  const mesDe = MESES[de.getUTCMonth()];
  const mesAte = MESES[ate.getUTCMonth()];
  return mesDe === mesAte
    ? `${de.getUTCDate()} a ${ate.getUTCDate()} de ${mesAte}`
    : `${de.getUTCDate()} de ${mesDe} a ${ate.getUTCDate()} de ${mesAte}`;
}

/** The ISO week number a date falls in. */
export function semanaDaData(data: Date): number {
  const alvo = new Date(Date.UTC(data.getUTCFullYear(), data.getUTCMonth(), data.getUTCDate()));
  // A quinta-feira da semana decide a que ano e a que número ela pertence.
  const diaDaSemana = (alvo.getUTCDay() + 6) % 7;
  alvo.setUTCDate(alvo.getUTCDate() - diaDaSemana + 3);
  const primeiraQuinta = new Date(Date.UTC(alvo.getUTCFullYear(), 0, 4));
  const deslocamento = (primeiraQuinta.getUTCDay() + 6) % 7;
  primeiraQuinta.setUTCDate(primeiraQuinta.getUTCDate() - deslocamento + 3);
  return 1 + Math.round((alvo.getTime() - primeiraQuinta.getTime()) / (7 * 86400000));
}

/** The days of one month's grid, padded to whole weeks, Monday first. */
export function diasDoMes(ano: number, mes: number): Date[] {
  const primeiro = new Date(Date.UTC(ano, mes, 1));
  const inicio = new Date(primeiro);
  inicio.setUTCDate(primeiro.getUTCDate() - ((primeiro.getUTCDay() + 6) % 7));
  const ultimo = new Date(Date.UTC(ano, mes + 1, 0));
  const fim = new Date(ultimo);
  fim.setUTCDate(ultimo.getUTCDate() + (6 - ((ultimo.getUTCDay() + 6) % 7)));

  const dias: Date[] = [];
  for (let d = new Date(inicio); d <= fim; d.setUTCDate(d.getUTCDate() + 1)) dias.push(new Date(d));
  return dias;
}

export const NOME_DO_MES = [
  "janeiro",
  "fevereiro",
  "março",
  "abril",
  "maio",
  "junho",
  "julho",
  "agosto",
  "setembro",
  "outubro",
  "novembro",
  "dezembro",
];
