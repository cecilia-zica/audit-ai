import { useCallback, useEffect, useState } from "react";

import { ProvedorDeFonte, type Fonte } from "./api/fonte";
import { useMetricas, useSemanaAtual, useSemanas } from "./api/ganchos";
import { obterPessoa, type Pessoa } from "./api/rotas";
import { Abas, ehAba, type Aba } from "./componentes/Abas";
import { Botao } from "./componentes/Botao";
import { Moldura } from "./componentes/Moldura";
import { PalcoDaNorma, ProvedorDeFatos } from "./norma/PalcoDaNorma";
import type { Fatos } from "./norma/falas";
import { gravarSessao, lerSessao } from "./sessao";
import { CalendarioDeSemanas } from "./componentes/CalendarioDeSemanas";
import { faixaDaSemana, faixaDoDado } from "./dominio/calendario";
import { TelaAdmin } from "./telas/TelaAdmin";
import { TelaEntrada } from "./telas/TelaEntrada";
import { TelaMetricas } from "./telas/TelaMetricas";
import { TelaFila } from "./telas/TelaFila";
import { TelaMeuTrabalho } from "./telas/TelaMeuTrabalho";
import { TelaPlano } from "./telas/TelaPlano";

const SEMANA_PADRAO = 49;

/** O ano que o calendário do seletor percorre. */
const ANO = 2026;

/** Read `#aba/semana` from the address bar. An absent week means "the current one". */
function lerEndereco(): { aba: Aba | null; semana: number | null } {
  const [aba, semana] = window.location.hash.replace(/^#/, "").split("/");
  const n = Number(semana);
  return {
    aba: ehAba(aba) ? aba : null,
    semana: Number.isFinite(n) && n > 0 ? n : null,
  };
}

/** The panel: who is signed in, which screen, which week, and where the numbers come from. */
export function App() {
  const inicial = lerEndereco();
  const [pessoa, setPessoa] = useState<Pessoa | null>(null);
  const [restaurando, setRestaurando] = useState(true);
  const [aba, setAba] = useState<Aba | null>(inicial.aba);
  // null means "the current week", which is what the panel opens on.
  const [semana, setSemana] = useState<number | null>(inicial.semana);
  const [fonte, setFonte] = useState<Fonte>("reais");
  const [fatos, setFatos] = useState<Fatos | null>(null);
  const relatar = useCallback((f: Fatos | null) => setFatos(f), []);

  // A stored id is restored through the API, so a role that changed on the server
  // is the role that comes back.
  useEffect(() => {
    const guardado = lerSessao();
    if (!guardado) {
      setRestaurando(false);
      return;
    }
    let vivo = true;
    obterPessoa(guardado)
      .then((p) => vivo && setPessoa(p))
      .catch(() => gravarSessao(null))
      .finally(() => vivo && setRestaurando(false));
    return () => {
      vivo = false;
    };
  }, []);

  const permitidas = pessoa?.abas ?? [];
  const atual = useSemanaAtual();
  const semanaEfetiva = semana ?? atual.data ?? SEMANA_PADRAO;

  // The only ambient signal the panel has: how many types rejected their goal this
  // week. It rides on the Métricas tab even while another screen is open.
  //
  // Only a role that has that tab asks for it. A reviewer who learns the AI scores
  // 94% on memos stops reviewing the next memo blind, so the AI's numbers must not
  // reach their browser at all — not even to be counted and thrown away.
  const leMetricas = permitidas.includes("metricas");
  const metricas = useMetricas(semanaEfetiva, leMetricas);
  const emAlerta = (metricas.data?.precisao_por_tipo ?? []).filter((e) => e.status === "alerta").length;

  // A screen this role does not have is not a screen: the hash falls back to the
  // first one they do have.
  useEffect(() => {
    if (permitidas.length && (aba === null || !permitidas.includes(aba))) setAba(permitidas[0] as Aba);
  }, [permitidas, aba]);

  useEffect(() => {
    if (pessoa && aba) window.location.hash = semana === null ? aba : `${aba}/${semana}`;
  }, [aba, semana, pessoa]);

  // Back and forward move between screens, because the address bar is the only
  // router this panel has.
  useEffect(() => {
    const ouvir = () => {
      const { aba: a, semana: s } = lerEndereco();
      setAba(a);
      setSemana(s);
    };
    window.addEventListener("hashchange", ouvir);
    return () => window.removeEventListener("hashchange", ouvir);
  }, []);

  const entrar = (p: Pessoa) => {
    gravarSessao(p.id);
    setPessoa(p);
    setAba((p.abas[0] ?? "plano") as Aba);
  };

  const sair = () => {
    gravarSessao(null);
    setPessoa(null);
    setFatos(null);
  };

  if (restaurando) return null;
  if (!pessoa) return <TelaEntrada aoEntrar={entrar} />;
  if (!aba) return null;

  const titulo = pessoa.titulos[aba] ?? "Dona Norma";

  return (
    <ProvedorDeFonte value={fonte}>
      <ProvedorDeFatos aoRelatar={relatar}>
        <Moldura
          lateral={
            <Abas atual={aba} aoTrocar={setAba} permitidas={permitidas} titulos={pessoa.titulos} emAlerta={emAlerta} />
          }
          titulo={titulo}
          norma={<PalcoDaNorma fatos={fatos} demonstracao={fonte === "demonstracao"} pessoa={pessoa} />}
          sessao={
            <div className="sen-lateral-rodape">
              <span className="dn-inicial" aria-hidden="true">
                {pessoa.nome.slice(0, 1)}
              </span>
              <span className="dn-sessao-nome" title={`${pessoa.nome} · ${pessoa.papel}`}>
                <strong>{pessoa.nome}</strong>
                <span className="sen-etiqueta">{pessoa.papel}</span>
              </span>
              <Botao variante="texto" onClick={sair}>
                Sair
              </Botao>
            </div>
          }
          acoes={
            <div className="sen-controles-do-topo">
              <SeletorDeSemana semana={semana} aoTrocar={setSemana} fonte={fonte} atual={atual.data ?? null} />
              <label className="sen-campo">
                <span className="sen-etiqueta">Fonte dos números</span>
                <select value={fonte} onChange={(e) => setFonte(e.target.value as Fonte)}>
                  <option value="reais">Dados reais</option>
                  <option value="demonstracao">Demonstração</option>
                </select>
              </label>
            </div>
          }
        >
          {aba === "fila" && <TelaFila semana={semanaEfetiva} pessoa={pessoa} />}
          {aba === "trabalho" && <TelaMeuTrabalho semana={semanaEfetiva} pessoa={pessoa} />}
          {aba === "plano" && <TelaPlano semana={semanaEfetiva} pessoa={pessoa} />}
          {aba === "metricas" && <TelaMetricas semana={semanaEfetiva} />}
          {aba === "admin" && <TelaAdmin semana={semanaEfetiva} />}
        </Moldura>
      </ProvedorDeFatos>
    </ProvedorDeFonte>
  );
}

type SeletorProps = {
  semana: number | null;
  aoTrocar: (s: number | null) => void;
  fonte: Fonte;
  atual: number | null;
};

/**
 * The week picker. It opens on the current week rather than on a number someone has
 * to guess, and the numbered weeks come from what was actually ingested.
 */
function SeletorDeSemana({ semana, aoTrocar, fonte, atual }: SeletorProps) {
  const semanas = useSemanas();
  const [aberto, setAberto] = useState(false);
  const comDado = new Map((semanas.data ?? []).map((s) => [s.semana, s]));
  const efetiva = semana ?? atual;

  // Na demonstração o calendário abre o ano inteiro. Nos dados reais só as semanas
  // carregadas, porque oferecer um dia de uma semana que nunca entrou e depois dizer
  // "sem dados" confunde não ter sido carregada com estar vazia.
  const livre = fonte === "demonstracao";
  const dela = efetiva === null ? undefined : comDado.get(efetiva);
  const faixa = dela?.inicio && dela.fim ? faixaDoDado(dela.inicio, dela.fim) : efetiva ? faixaDaSemana(ANO, efetiva) : "";

  return (
    <div className="sen-campo dn-campo-semana">
      <span className="sen-etiqueta">Semana</span>
      <div className="dn-semana-controles">
        <Botao
          onClick={() => setAberto((a) => !a)}
          aria-expanded={aberto}
          title={livre ? "Escolher a semana por data" : "Só as semanas carregadas têm dado"}
        >
          {efetiva === null ? "Escolher semana" : `Semana ${efetiva} · ${faixa}`}
        </Botao>
        {semana !== null && (
          <Botao variante="texto" onClick={() => aoTrocar(null)}>
            Voltar para a atual
          </Botao>
        )}
      </div>

      {aberto && (
        <CalendarioDeSemanas
          ano={ANO}
          semana={efetiva}
          comDado={new Set(livre ? comDado.keys() : comDado.keys())}
          aoEscolher={(n) => {
            aoTrocar(n === atual ? null : n);
            setAberto(false);
          }}
          aoFechar={() => setAberto(false)}
        />
      )}
    </div>
  );
}
