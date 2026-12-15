import type { ReactNode } from "react";

/**
 * The reading notes under a chart, one claim per line.
 *
 * These used to run together in a paragraph, where two separate facts — what the
 * diagonal means and what an `n=1` cell does not mean — had to be pulled apart by
 * the reader. One line each, with a marker, so a glance finds the one it needs.
 *
 * Each note is wrapped in a single span. The row is a grid of marker plus text, and
 * a note written as several pieces (`texto <code>n=1</code> texto`) would otherwise
 * hand the grid one item per piece and break mid-sentence.
 */
export function Notas({ itens }: { itens: readonly ReactNode[] }) {
  return (
    <ul className="sen-notas">
      {itens.map((nota, i) => (
        // A ordem e fixa e cada nota e escrita a mao na tela, entao o indice serve.
        // eslint-disable-next-line react/no-array-index-key
        <li key={i}>
          <span>{nota}</span>
        </li>
      ))}
    </ul>
  );
}
