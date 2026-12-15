import { createContext, useCallback, useContext, useEffect, useMemo, useRef, useState } from "react";
import type { ReactNode } from "react";

import { falasDoEstado, type Fala, type Fatos, type QuemFala } from "./falas";
import { DonaNorma } from "./DonaNorma";

const VISIVEL_MS = 6000;
const INTERVALO_MINIMO_MS = 1500;

/** How long the mouth runs: roughly the time it takes to say the line out loud. */
const MS_POR_CARACTERE = 45;
const BOCA_MINIMA_MS = 700;
const BOCA_MAXIMA_MS = 1800;

function duracaoDaBoca(texto: string): number {
  return Math.min(BOCA_MAXIMA_MS, Math.max(BOCA_MINIMA_MS, texto.length * MS_POR_CARACTERE));
}

type Relato = (fatos: Fatos | null) => void;

const ContextoDeFatos = createContext<Relato>(() => undefined);

/**
 * Lets the open screen publish what it knows, so one character can speak for the
 * whole panel instead of one per screen.
 */
export function ProvedorDeFatos({ children, aoRelatar }: { children: ReactNode; aoRelatar: Relato }) {
  return <ContextoDeFatos.Provider value={aoRelatar}>{children}</ContextoDeFatos.Provider>;
}

/** Report this screen's facts. Pass null while the screen has nothing loaded. */
export function useRelatarFatos(fatos: Fatos | null): void {
  const relatar = useContext(ContextoDeFatos);
  const serializado = JSON.stringify(fatos);
  useEffect(() => {
    relatar(fatos ? (JSON.parse(serializado) as Fatos) : null);
    // The serialised facts are the identity: a new object with the same numbers is
    // the same state and must not make her say the same thing again.
  }, [serializado, relatar]);
}

/**
 * Dona Norma, parked in the bottom-left corner, speaking only when the state gives
 * her a fact.
 *
 * She owns the timing — one line at a time, never the same line twice in a session,
 * gone after a few seconds — and nothing else. What to say was decided in
 * `norma/falas.ts`, from numbers the screen already had.
 */
export function PalcoDaNorma({
  fatos,
  demonstracao,
  pessoa,
}: {
  fatos: Fatos | null;
  demonstracao: boolean;
  pessoa?: QuemFala | null;
}) {
  const falas = useMemo(() => falasDoEstado(fatos, demonstracao, pessoa), [fatos, demonstracao, pessoa]);
  const [aberta, setAberta] = useState<Fala | null>(null);
  const [bocaAtiva, setBocaAtiva] = useState(false);
  const jaDito = useRef<Set<string>>(new Set());
  const ultimaEm = useRef(0);
  const telaAnterior = useRef<string | null>(null);

  const mostrar = useCallback((fala: Fala) => {
    jaDito.current.add(fala.chave);
    ultimaEm.current = Date.now();
    setAberta(fala);
    setBocaAtiva(true);
  }, []);

  // The mouth stops long before the sentence does: she says it, then it stays up to
  // be read. Keeping the two tied together is what made her look like she was
  // talking for six seconds straight.
  useEffect(() => {
    if (!aberta || !bocaAtiva) return;
    const id = window.setTimeout(() => setBocaAtiva(false), duracaoDaBoca(aberta.texto));
    return () => window.clearTimeout(id);
  }, [aberta, bocaAtiva]);

  // Changing screen is always worth a sentence: she sums up what is on it, even if
  // she has said that same line before.
  useEffect(() => {
    const tela = fatos?.tela ?? null;
    if (tela === telaAnterior.current) return;
    telaAnterior.current = tela;
    for (const f of falas) jaDito.current.delete(f.chave);
  }, [fatos, falas]);

  // She volunteers the first line only when it is new and she has been quiet for a
  // moment. Two sentences in a row read as chatter, not as a remark.
  useEffect(() => {
    // A primeira que ainda nao foi dita, e nao a primeira da lista: com a saudacao
    // tendo chave estavel, olhar so para `falas[0]` fazia ela calar o resto da fila
    // assim que cumprimentava — o marco de 80% existia e nunca chegava a aparecer.
    const candidata = falas.find((f) => f.permanente || !jaDito.current.has(f.chave));
    if (!candidata) return;
    const espera = Math.max(0, INTERVALO_MINIMO_MS - (Date.now() - ultimaEm.current));
    const id = window.setTimeout(() => mostrar(candidata), espera);
    return () => window.clearTimeout(id);
  }, [falas, mostrar]);

  // Everything but the demonstration warning goes away on its own.
  useEffect(() => {
    if (!aberta || aberta.permanente) return;
    const id = window.setTimeout(() => {
      setAberta(null);
      setBocaAtiva(false);
    }, VISIVEL_MS);
    return () => window.clearTimeout(id);
  }, [aberta]);

  // Trocar a fonte dos numeros troca o que ela tem a dizer, entao a fala que estava
  // aberta ficou velha: ela carrega "(dado ilustrativo)" quando nao deveria, ou
  // deixa de carregar quando deveria. Fecha e deixa a tela oferecer a proxima.
  useEffect(() => {
    setAberta(null);
    setBocaAtiva(false);
    jaDito.current.clear();
  }, [demonstracao]);

  // A click always answers. When the screen has a single line to offer, she says it
  // again rather than going quiet, which would read as a broken button.
  const aoClicar = () => {
    if (falas.length === 0) return;
    const atual = falas.findIndex((f) => f.chave === aberta?.chave);
    const proxima = falas[(atual + 1) % falas.length];
    if (!proxima) return;
    setAberta(null);
    setBocaAtiva(false);
    window.setTimeout(() => mostrar(proxima), 0);
  };

  const expressao = aberta?.expressao ?? "serena";

  return (
    <div className="dn-palco">
      {aberta && (
        <p className="dn-balao" role="status" aria-live="polite">
          {aberta.texto}
        </p>
      )}
      <button type="button" className="dn-palco-botao" aria-label="Falar com a Dona Norma" onClick={aoClicar}>
        <DonaNorma
          expressao={expressao}
          tamanho="canto"
          falando={bocaAtiva}
          descricao={aberta?.texto ?? "Dona Norma, em silêncio"}
        />
      </button>
    </div>
  );
}
