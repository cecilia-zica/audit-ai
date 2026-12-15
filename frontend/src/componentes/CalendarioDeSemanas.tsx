import { useEffect, useRef, useState } from "react";

import { NOME_DO_MES, diasDoMes, faixaDaSemana, semanaDaData } from "../dominio/calendario";
import { inteiro } from "../dominio/formato";
import { Botao } from "./Botao";

const DIAS = ["S", "T", "Q", "Q", "S", "S", "D"];

/**
 * Pick a week by pointing at a day of it.
 *
 * Week 49 means nothing to anyone, and a list of week numbers asks the person to
 * translate before they can choose. The calendar lets them point at the date they
 * remember, and the panel resolves which week that is.
 *
 * Weeks with data are marked. The ones without stay clickable on purpose: landing
 * on an empty week and being told so is a real answer, and hiding them would make
 * the gap invisible.
 */
export function CalendarioDeSemanas({
  ano,
  semana,
  comDado,
  aoEscolher,
  aoFechar,
}: {
  ano: number;
  semana: number | null;
  comDado: ReadonlySet<number>;
  aoEscolher: (semana: number) => void;
  aoFechar: () => void;
}) {
  const hoje = new Date();
  const [mes, setMes] = useState(semana ? mesDaSemana(ano, semana) : hoje.getUTCMonth());
  const caixa = useRef<HTMLDivElement>(null);

  useEffect(() => {
    const aoTeclar = (e: KeyboardEvent) => {
      if (e.key === "Escape") aoFechar();
    };
    const aoClicarFora = (e: MouseEvent) => {
      if (caixa.current && !caixa.current.contains(e.target as Node)) aoFechar();
    };
    window.addEventListener("keydown", aoTeclar);
    window.addEventListener("mousedown", aoClicarFora);
    return () => {
      window.removeEventListener("keydown", aoTeclar);
      window.removeEventListener("mousedown", aoClicarFora);
    };
  }, [aoFechar]);

  const dias = diasDoMes(ano, mes);

  return (
    <div className="dn-calendario" ref={caixa} role="dialog" aria-label="Escolher a semana por data">
      <div className="dn-calendario-topo">
        <Botao onClick={() => setMes((m) => Math.max(0, m - 1))} disabled={mes === 0} aria-label="Mês anterior">
          ←
        </Botao>
        <strong>
          {NOME_DO_MES[mes]} de {ano}
        </strong>
        <Botao onClick={() => setMes((m) => Math.min(11, m + 1))} disabled={mes === 11} aria-label="Próximo mês">
          →
        </Botao>
      </div>

      <div className="dn-calendario-grade">
        {DIAS.map((d, i) => (
          <span className="dn-calendario-cabecalho" key={`${d}-${i}`} aria-hidden="true">
            {d}
          </span>
        ))}
        {dias.map((dia) => {
          const n = semanaDaData(dia);
          const doMes = dia.getUTCMonth() === mes;
          return (
            <button
              type="button"
              key={dia.toISOString()}
              className="dn-calendario-dia"
              data-fora={doMes ? undefined : "sim"}
              data-escolhida={n === semana ? "sim" : undefined}
              data-tem-dado={comDado.has(n) ? "sim" : undefined}
              onClick={() => aoEscolher(n)}
              title={`Semana ${n} · ${faixaDaSemana(ano, n)}${comDado.has(n) ? "" : " · sem dado"}`}
            >
              {dia.getUTCDate()}
            </button>
          );
        })}
      </div>

      <p className="dn-calendario-nota sen-apoio">
        Clique num dia para abrir a semana dele. {inteiro(comDado.size)}{" "}
        {comDado.size === 1 ? "semana tem dado" : "semanas têm dado"}, marcadas com o ponto.
      </p>
    </div>
  );
}

/** The month a week mostly falls in, so the calendar opens where the person is. */
function mesDaSemana(ano: number, semana: number): number {
  const quinta = new Date(Date.UTC(ano, 0, 4));
  quinta.setUTCDate(quinta.getUTCDate() - ((quinta.getUTCDay() + 6) % 7) + 3 + (semana - 1) * 7);
  return quinta.getUTCMonth();
}
