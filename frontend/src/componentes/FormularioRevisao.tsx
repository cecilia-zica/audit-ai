import { useState } from "react";

import { TIPOS, rotuloDoTipo } from "../dominio/rotulos";
import { Botao } from "./Botao";

export type Veredito = "ok" | "nao_ok";

export type RespostaDaRevisao = {
  tipo: string;
  criterios: Record<string, Veredito>;
  veredito: Veredito;
  comentario: string;
};

type Props = {
  ocupado: boolean;
  /** The criteria for the type under review, empty when the API has none. */
  criterios: Record<string, readonly string[]>;
  aoResponder: (resposta: RespostaDaRevisao) => void;
  aoPular: () => void;
};

/**
 * The review, in the shape of the worksheet this audit was run on for months:
 * the classification first, then the criteria, then a verdict, then a comment that
 * only exists when something failed.
 *
 * The list of types is fixed and alphabetical. An order that depended on anything
 * the AI said would suggest the answer before it is recorded.
 */
export function FormularioRevisao({ ocupado, criterios, aoResponder, aoPular }: Props) {
  const [tipo, setTipo] = useState("");
  const [marcas, setMarcas] = useState<Record<string, Veredito>>({});
  const [veredito, setVeredito] = useState<Veredito | "">("");
  const [comentario, setComentario] = useState("");

  // Os criterios sao os do tipo que a pessoa acabou de escolher. Antes disso a
  // fila e cega e nao existe lista que faca sentido mostrar.
  const criteriosDoTipo = tipo ? (criterios[tipo] ?? []) : [];

  return (
    <form
      onSubmit={(e) => {
        e.preventDefault();
        if (tipo && veredito) aoResponder({ tipo, criterios: marcas, veredito, comentario });
      }}
    >
      <fieldset className="sen-escolhas">
        <legend className="dn-passo">
          <span className="dn-passo-n">1</span> Que documento é este?
        </legend>
        {TIPOS.map((t) => (
          <label key={t} className="sen-escolha">
            <input type="radio" name="resposta" value={t} checked={tipo === t} onChange={() => setTipo(t)} />
            {rotuloDoTipo(t)}
          </label>
        ))}
      </fieldset>

      {criteriosDoTipo.length > 0 && (
        <fieldset className="dn-criterios">
          <legend className="dn-passo">
            <span className="dn-passo-n">2</span> Critérios de {rotuloDoTipo(tipo)}
          </legend>
          {criteriosDoTipo.map((criterio) => (
            <div key={criterio} className="dn-criterio">
              <span className="dn-criterio-texto">{criterio}</span>
              <span className="dn-criterio-botoes">
                {(["ok", "nao_ok"] as const).map((v) => (
                  <label key={v} className={`dn-marca dn-marca--${v}`}>
                    <input
                      type="radio"
                      name={`criterio-${criterio}`}
                      checked={marcas[criterio] === v}
                      onChange={() => setMarcas((m) => ({ ...m, [criterio]: v }))}
                    />
                    {v === "ok" ? "Ok" : "Não Ok"}
                  </label>
                ))}
              </span>
            </div>
          ))}
        </fieldset>
      )}

      <fieldset className="dn-veredito-doc">
        <legend className="dn-passo">
          <span className="dn-passo-n">{criteriosDoTipo.length > 0 ? "3" : "2"}</span> Veredito do documento
        </legend>
        <div className="dn-criterio-botoes">
          {(["ok", "nao_ok"] as const).map((v) => (
            <label key={v} className={`dn-marca dn-marca--grande dn-marca--${v}`}>
              <input type="radio" name="veredito" checked={veredito === v} onChange={() => setVeredito(v)} />
              {v === "ok" ? "Ok" : "Não Ok"}
            </label>
          ))}
        </div>

        {/* O comentario pertence ao veredito, entao mora dentro dele. Solto do lado
            de fora ele aparecia como um campo avulso, sem dono. */}
        {veredito === "nao_ok" && (
          <div className="sen-campo dn-veredito-porque">
            <label className="sen-etiqueta" htmlFor="comentario">
              O que reprovou
            </label>
            <textarea
              id="comentario"
              rows={2}
              value={comentario}
              onChange={(e) => setComentario(e.target.value)}
              placeholder="opcional"
            />
          </div>
        )}
      </fieldset>

      <div className="sen-acoes">
        <Botao variante="primario" type="submit" disabled={!tipo || !veredito || ocupado}>
          {ocupado ? "Registrando…" : "Registrar"}
        </Botao>
        <Botao onClick={aoPular} disabled={ocupado}>
          Pular
        </Botao>
      </div>
    </form>
  );
}
