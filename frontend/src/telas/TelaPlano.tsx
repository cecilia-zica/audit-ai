import { ErroDaApi } from "../api/cliente";
import { useApagarLote, usePlano, useRodarJobSemanal } from "../api/ganchos";
import type { Pessoa } from "../api/rotas";
import { Botao } from "../componentes/Botao";
import { Cartao } from "../componentes/Cartao";
import { Estado } from "../componentes/Estado";
import { PlacaDeNumero } from "../componentes/PlacaDeNumero";
import { TabelaEstratos } from "../componentes/TabelaEstratos";
import { horas as formatarHoras, inteiro, proporcao } from "../dominio/formato";
import { rotuloDoBraco } from "../dominio/rotulos";
import { TelaFila } from "./TelaFila";

/**
 * Tell "this week has nothing" apart from "the panel could not ask".
 *
 * Only the API saying 404 means the week is empty. Everything else — a 500, a
 * server that is down, a network that dropped — is a failure to read, and
 * reporting it as an empty week sends the person to fix the wrong thing.
 */
function naoExiste(erro: unknown): boolean {
  return erro instanceof ErroDaApi && erro.status === 404;
}

/**
 * Tell "the week already has a draw" apart from a failure.
 *
 * Refusing a second draw is the product working: the seed was committed before the
 * first one ran, and redrawing would swap documents people already reviewed. Saying
 * "não foi possível carregar" about it reports correct behaviour as a breakage.
 */
function jaSorteada(erro: unknown): boolean {
  return erro instanceof ErroDaApi && erro.status === 400 && /j[áa] foi sorteada/i.test(erro.message);
}

/** The plan for the week and the blind queue. This screen is the product's claim. */
export function TelaPlano({ semana, pessoa }: { semana: number; pessoa: Pessoa }) {
  const plano = usePlano(semana);
  const sortear = useRodarJobSemanal(semana);
  const apagar = useApagarLote(semana);
  // O controle de ensaio so aparece depois que a semana recusou um segundo sorteio:
  // antes disso nao ha nada para refazer, e um botao destrutivo ocioso convida ao erro.
  const podeRefazer = jaSorteada(sortear.error);

  return (
    <div className="sen-grade">
      {/* A fila vem primeiro: quem abre esta tela vem revisar, e o plano e a conta
          por tras disso, que se le depois ou nem se le. */}
      <TelaFila
        semana={semana}
        pessoa={pessoa}
        hashSemente={sortear.data?.hash_semente}
      />

      <Cartao
        titulo={`Plano da semana ${semana}`}
        acao={
          <Botao variante="primario" onClick={() => sortear.mutate(undefined)} disabled={sortear.isPending}>
            {sortear.isPending ? "Sorteando…" : "Sortear lote"}
          </Botao>
        }
      >
        {sortear.isError &&
          (jaSorteada(sortear.error) ? (
            /* Nao e falha: a semana ja tem sorteio, e a fila abaixo e ele. Uma
               tela de vazio aqui dizia "nenhum documento sorteado" logo acima de
               uma fila cheia, que e o contrario do que esta acontecendo. */
            <div className="dn-ja-sorteada">
              <p>
                <strong>A semana {semana} já foi sorteada.</strong> A fila abaixo é esse sorteio.
              </p>
              {podeRefazer && (
                <div className="dn-ja-sorteada-ensaio">
                  <Botao
                    variante="secundario"
                    /* Apagar e sortear de novo sao a mesma intencao: ninguem apaga
                       um lote para deixar a semana vazia. Em dois passos, o erro de
                       "ja sorteada" ficava velho na tela entre um e outro e convidava
                       a um clique que falharia. */
                    onClick={() =>
                      apagar.mutate(undefined, {
                        onSuccess: () => {
                          sortear.reset();
                          sortear.mutate(undefined);
                        },
                      })
                    }
                    disabled={apagar.isPending}
                  >
                    {apagar.isPending || sortear.isPending ? "Refazendo…" : "Refazer o sorteio"}
                  </Botao>
                  <span className="sen-apoio">
                    Só para ensaio: descarta as revisões já respondidas e sorteia de novo.
                  </span>
                </div>
              )}
              {apagar.isSuccess && (
                <p className="sen-apoio">
                  Sorteio refeito, com {inteiro(apagar.data.revisoes_apagadas)}{" "}
                  {apagar.data.revisoes_apagadas === 1 ? "revisão descartada" : "revisões descartadas"}.
                </p>
              )}
              {apagar.isError && <Estado variante="erro" mensagem={apagar.error.message} />}
            </div>
          ) : (
            <Estado variante="erro" mensagem={sortear.error.message} />
          ))}
        {plano.isPending && <Estado variante="carregando" mensagem="Buscando o plano desta semana." />}
        {plano.isError &&
          (naoExiste(plano.error) ? (
            <Estado
              variante="inexistente"
              mensagem={`A semana ${semana} não tem documentos auditáveis sob a política vigente.`}
            />
          ) : (
            <Estado variante="erro" mensagem={plano.error.message} />
          ))}
        {plano.data && (
          <>
            <div className="sen-consequencia">
              <PlacaDeNumero nome="População auditável" valor={inteiro(plano.data.n_populacao)} />
              <PlacaDeNumero nome="Amostra da semana" valor={inteiro(plano.data.n_amostra)} />
              <PlacaDeNumero nome="Horas de revisão" valor={formatarHoras(plano.data.horas_amostra)} />
              <PlacaDeNumero
                nome="Economia sobre o censo"
                valor={proporcao(plano.data.economia)}
                nota={`Censo custaria ${formatarHoras(plano.data.horas_censo)}.`}
              />
            </div>
            <p className="sen-apoio">
              O piso da política protege o braço{" "}
              <strong>{rotuloDoBraco(plano.data.braco_do_piso)}</strong>, que é onde um erro
              segue adiante sem ninguém ver.
            </p>
            <TabelaEstratos
              linhas={plano.data.linhas}
              total={{
                n_populacao: plano.data.n_populacao,
                n_amostra: plano.data.n_amostra,
                horas: plano.data.horas_amostra,
              }}
            />
            {sortear.data && (
              <p className="sen-apoio">
                Lote {sortear.data.lote_id} sorteado em {sortear.data.gerado_em} · hash da semente{" "}
                <code>{sortear.data.hash_semente}</code> · semente {sortear.data.semente} · n ={" "}
                {inteiro(sortear.data.n_amostra)}
              </p>
            )}
          </>
        )}
      </Cartao>

    </div>
  );
}
