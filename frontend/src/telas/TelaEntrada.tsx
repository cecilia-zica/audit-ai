import type { Pessoa } from "../api/rotas";
import { usePessoas } from "../api/ganchos";
import { Botao } from "../componentes/Botao";
import { Estado } from "../componentes/Estado";

/**
 * Who is at the keyboard, and therefore which screens exist and which slice of the
 * queue belongs to them.
 *
 * The roles come from the server already resolved into a list of screens. Nothing
 * here decides a permission: the panel renders what it was handed.
 */
/**
 * Two letters standing for a person.
 *
 * Dona Norma is the product speaking, not the people using it. Giving the three
 * reviewers her face made the choice of who to enter as read like three copies of
 * the same person.
 */
function iniciais(nome: string): string {
  const partes = nome.trim().split(/\s+/);
  const primeira = partes[0]?.[0] ?? "";
  const ultima = partes.length > 1 ? (partes[partes.length - 1]?.[0] ?? "") : "";
  return (primeira + ultima).toUpperCase();
}

export function TelaEntrada({ aoEntrar }: { aoEntrar: (pessoa: Pessoa) => void }) {
  const pessoas = usePessoas();

  return (
    <main className="dn-entrada">
      <section className="dn-entrada-cartao">
        <header className="dn-entrada-marca">
          <img className="dn-logo dn-logo--g" src="/norma/logo-192.png" alt="" width={192} height={192} />
          <div>
            <h1 className="dn-entrada-nome">
              Dona <b>Norma</b>
            </h1>
            <p className="sen-apoio">Mede a qualidade de uma IA de documentos, com a incerteza declarada.</p>
          </div>
        </header>

        <div className="dn-entrada-google">
          <Botao disabled aria-describedby="proximo-passo">
            Entrar com Google
          </Botao>
          <span className="sen-pilula sen-pilula--informacao" id="proximo-passo">
            Próximo passo
          </span>
        </div>

        <div className="dn-entrada-lista">
          <span className="sen-etiqueta">Entrar como</span>
          {pessoas.isPending && <Estado variante="carregando" mensagem="Buscando quem pode entrar." />}
          {pessoas.isError && <Estado variante="erro" mensagem={pessoas.error.message} />}
          <ul className="dn-pessoas">
            {(pessoas.data ?? []).map((p) => (
              <li key={p.id}>
                <button type="button" className="dn-pessoa" onClick={() => aoEntrar(p)}>
                  <span className="dn-iniciais" aria-hidden="true" data-papel={p.papel}>
                    {iniciais(p.nome)}
                  </span>
                  <span className="dn-pessoa-texto">
                    <strong>{p.nome}</strong>
                    <span className="sen-etiqueta">{p.papel}</span>
                    <span className="sen-apoio">{p.descricao}</span>
                  </span>
                </button>
              </li>
            ))}
          </ul>
        </div>
      </section>
    </main>
  );
}
