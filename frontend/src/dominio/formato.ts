/** Numbers as the panel prints them, always in pt-BR. */

const PROPORCAO = new Intl.NumberFormat("pt-BR", {
  minimumFractionDigits: 1,
  maximumFractionDigits: 1,
});
const INTEIRO = new Intl.NumberFormat("pt-BR", { maximumFractionDigits: 0 });
const DECIMAL = new Intl.NumberFormat("pt-BR", {
  minimumFractionDigits: 2,
  maximumFractionDigits: 2,
});

/** Format a proportion in [0,1] as a percentage with one decimal place. */
export function proporcao(valor: number): string {
  return `${PROPORCAO.format(valor * 100)}%`;
}

/** Format an interval as `[94,1% a 97,3%]`. */
export function intervalo(inferior: number, superior: number): string {
  return `[${proporcao(inferior)} a ${proporcao(superior)}]`;
}

/** Format a count with a thousands separator. */
export function inteiro(valor: number): string {
  return INTEIRO.format(valor);
}

/** Format a number of hours with two decimal places. */
export function horas(valor: number): string {
  return `${DECIMAL.format(valor)} h`;
}

/** Format a signed difference, so a consequence reads as a movement. */
export function delta(valor: number, unidade: (v: number) => string): string {
  if (valor === 0) return "sem mudança";
  return `${valor > 0 ? "+" : "−"}${unidade(Math.abs(valor))}`;
}
