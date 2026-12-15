# Dona Norma — desenho de código

Documento de arquitetura produzido antes da primeira linha de código, a partir de
`docs/plano-do-projeto.md`. O que estiver aqui vale sobre o plano no que for código.

## Três decisões que atravessam tudo

1. **Uma unidade amostrada, um estimador.** Precisão incondicional, taxa de escape, taxa
   de descoberta falsa do encaminhamento, taxa de recusa indevida, recall e especificidade
   são a mesma conta: razão ponderada entre dois indicadores, com variância estratificada
   por método delta e fpc. Existe **uma** função `estimar()`. As métricas são pares de nomes
   de indicador, não fórmulas diferentes.
2. **Duas representações, nunca três** (entidade de domínio e modelo ORM; o Pydantic só
   existe na borda de entrada, e é um objeto diferente, não uma cópia).
3. **Casos de uso são funções, não classes.** Portas entram como parâmetros nomeados.
   A composição mora em `api/dependencias.py`. Sem framework de injeção.

## Árvore de arquivos

```text
dona-norma/
├─ Makefile                         # demo, up, test, lint, migrar, seed, validar
├─ docker-compose.yml               # api, worker, db(pg16), mailpit, (web na fase 8)
├─ CLAUDE.md                        # as regras do projeto, para a máquina e para a pessoa
├─ .pre-commit-config.yaml          # ruff, ruff-format, mypy, import-linter
├─ .github/workflows/ci.yml         # lint + mypy + import-linter + pytest(pg) + docker build
├─ .env.example                     # tudo que configuracao.py lê
│
├─ backend/
│  ├─ pyproject.toml                # uv, deps, ruff, mypy, pytest, [tool.importlinter]
│  ├─ alembic.ini
│  ├─ Dockerfile                    # imagem única; api e worker mudam só o comando
│  ├─ alembic/
│  │  ├─ env.py                     # URL de configuracao.py, metadata de adaptadores/db/modelos.py
│  │  └─ versions/0001_esquema_inicial.py
│  │
│  ├─ src/auditoria/
│  │  ├─ configuracao.py            # pydantic-settings: banco, SMTP, storage, prazos, token. Só infraestrutura.
│  │  ├─ portas.py                  # os Protocol num arquivo só: Relogio, Storage, Email, Repositorio
│  │  │
│  │  ├─ dominio/
│  │  │  ├─ tipos.py                # Braco, EscopoAmostra, Status, Estrato, UnidadeAmostrada, Estimativa, Intervalo, ResultadoTeste
│  │  │  ├─ erros.py                # ErroDominio e filhas
│  │  │  ├─ entidades.py            # dataclasses frozen: Documento, Predicao, LoteSemanal, Sorteado, Revisao, Adjudicacao, VersaoModelo, Usuario, Alerta, ParametrosAuditoria
│  │  │  ├─ politicas.py            # classificar_status, acao_para, exige_escopo_completo, comparavel_no_tempo
│  │  │  ├─ cenarios.py             # aritmética dos três cenários: horas, custo, erros que passam
│  │  │  └─ estatistica/
│  │  │     ├─ pesos.py             # peso de desenho, fpc, variância de estrato
│  │  │     ├─ estimadores.py       # razão ponderada, variância delta, estimar(), matriz ponderada
│  │  │     ├─ intervalos.py        # logit (padrão), wilson (um estrato só), limitar
│  │  │     ├─ desenho.py           # potência, Neyman com custo, planejar, sortear, fatia cega, hash da semente
│  │  │     ├─ dupla_amostragem.py  # Tenenbein restrito
│  │  │     ├─ testes.py            # contra meta, não inferioridade, permutação pareada, união-interseção
│  │  │     ├─ multiplicidade.py    # Benjamini-Hochberg
│  │  │     ├─ deriva.py            # qui-quadrado + V de Cramér + materialidade
│  │  │     ├─ monitoramento.py     # CUSUM de Bernoulli e MDE semanal
│  │  │     ├─ operacao.py          # reponderação por configuração candidata
│  │  │     ├─ concordancia.py      # kappa de Cohen
│  │  │     └─ reamostragem.py      # bootstrap estratificado, só para validar.py e testes
│  │  │
│  │  ├─ aplicacao/                 # um arquivo por caso de uso, mais trilha.py
│  │  ├─ adaptadores/               # db/, entrada_csv.py, email_smtp.py, armazenamento_local.py, relogio.py
│  │  ├─ api/                       # app.py, dependencias.py, erros_http.py, esquemas.py, rotas/
│  │  └─ jobs/                      # cli.py (Typer), worker.py (APScheduler)
│  │
│  └─ tests/                        # falsos.py + unidade/, aplicacao/, api/, integracao/
│
├─ simulador/                       # a IA SOB AUDITORIA (simulada). Fora do produto.
├─ analise/                         # validar.py (Monte Carlo), analise.py → resultados/
├─ frontend/                        # fase 8
└─ docs/                            # plano, guias, arquitetura, runbook, limites-e-lgpd, adr/
```

Não existem `servicos/`, `utils/` nem `common/`. `utils` é onde o DRY morre.

## O truque central: `UnidadeAmostrada.indicadores`

Cada revisão vira um dicionário de 0/1 (`unidade`, `acerto`, `escape`, `no_tipo_real`,
`vai_ao_humano`…). Quem monta esse dicionário é `aplicacao/calcular_metricas.py`, uma vez.
Toda métrica é um par de chaves passado para `estimar()`:

| Quantidade | numerador | denominador | filtro |
| --- | --- | --- | --- |
| precisão incondicional por tipo | `acerto` | `unidade` | previsto == tipo, todos os braços |
| recall por tipo real | `acerto` | `no_tipo_real` | todas |
| acurácia geral | `acerto` | `unidade` | todas |
| especificidade por tipo | `vn` | `negativo` | todas |
| taxa de escape | `errado` | `unidade` | braço = aceito_auto |
| taxa de descoberta falsa do encaminhamento | `ia_estava_certa` | `unidade` | braço = revisao_humana |
| taxa de recusa indevida | `documento_bom` | `unidade` | braço = recusado_auto |
| volume humano (ponto de operação) | `vai_ao_humano` | `unidade` | todas, reponderadas |

Oito números do painel, uma fórmula.

## Entidade ⇄ ORM ⇄ Pydantic

**Duas representações, e elas não se sobrepõem 1 para 1.**

| Conceito | Domínio (dataclass frozen) | ORM | Pydantic |
| --- | --- | --- | --- |
| Predição / contrato de entrada | `Predicao` | `PredicaoORM` | `ContratoPredicao` (entrada) |
| Documento, Arquivo, Usuário | sim | sim | não |
| Lote, Sorteado | sim | sim | não |
| Revisão, Adjudicação | sim | sim | `RespostaDeRevisao` (entrada) |
| VersaoModelo, Alerta, EntradaDeLog | sim | sim | não |
| ParametrosAuditoria | sim | `ConfigORM` | `ParametrosEntrada` (PUT /config) |
| Estimativa, PainelDaSemana, PontoOperacao, Relatorio | sim | não (derivados) | não |
| Configuração de infraestrutura | não | não | `Configuracoes` (pydantic-settings) |

A triplicação só existiria em três conceitos (predição, revisão, parâmetros), e neles o
Pydantic é um objeto diferente: tem os campos crus do contrato externo (`versao_leitor` como
string, `previsto_em` como texto ISO, `saida` como JSON livre), enquanto a entidade tem os
campos resolvidos e as invariantes validadas. São dois contratos com donos diferentes: um é
com o mundo, outro é com a regra.

**A tradução mora em exatamente dois lugares, cada um com teste:**

- `adaptadores/db/mapeadores.py` — ORM ⇄ entidade, um par de funções por agregado.
  Nada mais no projeto toca `PredicaoORM`. Teste de ida e volta:
  `entidade == para_dominio(para_orm(entidade))`.
- `ContratoPredicao.para_dominio(...)` — o mundo externo ⇄ domínio, na borda.

**Saída da API não tem schema próprio.** As rotas declaram `response_model` apontando para a
dataclass do domínio. Pydantic v2 serializa dataclass nativamente e o FastAPI gera o OpenAPI
a partir dela. Esses tipos não são entidades persistidas: são resultados calculados cujo
formato *é* o contrato do painel. Duplicá-los criaria ~15 classes espelho que mudam sempre
juntas — a definição de rework. E não acopla o domínio a framework: a dataclass é stdlib,
quem sabe do Pydantic é a rota.

Rejeitadas: SQLModel (acopla o domínio ao SQLAlchemy e mata o import-linter no primeiro
arquivo); entidade em Pydantic (troca a dependência por uma pior e não remove camada
nenhuma); imperative mapping (seria o mais DRY, mas exige entidade mutável com identidade
de sessão, e perde `frozen=True`; é a opção a reconsiderar se o modelo crescer muito).

## Contrato import-linter

Mora em `backend/pyproject.toml` e é verificado pela máquina:

- camadas `api | jobs → adaptadores → aplicacao → portas → dominio`;
- domínio não importa framework nem `os`/`pathlib`/`logging` — é assim que "sem I/O" vira
  verificável em vez de boa vontade;
- portas não importam implementação;
- **aplicação não importa numpy, scipy nem statsmodels** — é assim que "cada fórmula existe
  uma vez" vira verificável;
- o ORM só existe dentro do adaptador de banco (contrato comentado até a fase 3, quando o
  módulo nasce);
- o simulador não entra no produto (entra na fase 3).

## Oito fases

| # | Fase | Teste que fecha | Roda no fim |
| --- | --- | --- | --- |
| 1 | Fundação | `test_saude.py` → 200; `lint-imports` verde no esqueleto | `make up`, `curl /health`, `make lint` |
| 2 | Domínio estatístico | cada função contra statsmodels ou conta à mão; hypothesis (IC contém p̂, IC ⊂ [0,1], amostra menor ⊂ maior) | `make test` sem banco nenhum |
| 3 | Contrato e simulador | `test_predicoes.py` (JSON e CSV, 400 em contrato inválido); ida e volta ORM⇄entidade; `test_simulador.py` | `auditoria migrar && simulador gerar --semana 48..52` |
| 4 | Sorteio e e-mail | hash gravado antes da semente, amostra aninhada, e-mail sem dado pessoal | job roda, e-mail no Mailpit só com o endereço da fila |
| 5 | Revisão e métricas | fila nunca devolve saída nem braço; 409 em revisão repetida; 401 sem sessão; alerta nasce na semana 49 | as 4 quantidades com intervalo e status |
| 6 | Operação, aceite e relatório | 409 fora do escopo completo; v2 aprovada na 51 e versão pior num só tipo reprovada | pontos de operação + aceite + relatório |
| 7 | Validação e docs | fluxo semanal ponta a ponta; Monte Carlo (`@pytest.mark.lento`) com cobertura entre 93% e 97% | `make validar` grava em `analise/resultados/` |
| 8 | Front e design | painel carrega a semana 49 com banda de incerteza em toda proporção | `make demo` completo |

As fases 2 e 3 dependem só da 1 e podem andar em paralelo. A 5 é a maior: se o tempo
apertar, é ela que se fatia (revisão primeiro, Tenenbein e adjudicação depois), nunca a 2.

## Simplificações propostas sobre o plano

Oito cortes, nenhum deles tira um número da demo. Pendentes de decisão: ver
`docs/adr/` quando cada um for aceito ou recusado.

1. **Bootstrap estratificado sai do caminho quente.** O IC logit com erro-padrão
   estratificado é fechado, instantâneo e determinístico; o bootstrap fica em
   `reamostragem.py`, usado pelo `validar.py` para *provar* no Monte Carlo que o logit cobre
   95%. A mesma frase na apresentação, metade do código no caminho crítico.
2. **Porta `FonteIA`: cortar.** A ingestão é push; nada no produto puxa da IA. Uma porta com
   uma implementação e zero pontos de variação é abstração sem variação. `ler_csv(arquivo)`
   chamada direto pela rota e pelo CLI. A porta nasce quando houver o segundo caso real.
3. **Tabela `tipo_documento`: cortar.** `tipo` é `text` em `predicao` e `revisao`, e a lista
   válida vive em `ParametrosAuditoria.tipos`, já validada no contrato de entrada. As
   consultas de métrica e o seed simplificam; "Outro/incerto" vira só mais um valor.
4. **Tabela `devolutiva`: fundir em `predicao`.** São dois campos nuláveis numa relação
   1-para-0..1. `predicao.devolutiva_orientacao` e `predicao.devolutiva_motivo`. A
   auditabilidade do braço recusado fica idêntica.
5. **CUSUM, e parar.** O plano deixa três opções (CUSUM, SPRT, janela móvel); três opções no
   plano viram três implementações ou duas dívidas. CUSUM de Bernoulli responde "a queda
   apareceu" com um gráfico que a plateia entende, e o MDE semanal declarado dá a
   honestidade. SPRT entra numa ADR como considerado e adiado.
6. **Status `atenção` é descritivo no MVP.** O próprio plano admite as duas saídas. Gasto de
   α correto exige função de spending e rastreamento de α consumido por estrato por semana —
   dias de trabalho para um caminho que a demo não percorre. O painel declara o limite em vez
   de fingir.
7. **MkDocs só na fase 7.** Os `.md` são escritos desde a fase 1 (eles são o ADR, e valem
   muito); o `mkdocs.yml` é uma hora de trabalho quando o conteúdo já existe.
8. **Sessão: token de ator, não autenticação.** Header `X-Ator` com um token vindo de
   `configuracao.py`, resolvendo para um `usuario_id`; o seed cria `analista` e `ia`. Isso
   satisfaz inteiro o requisito de rastreabilidade (`revisao.origem`, o que a máquina fez
   separado do que a pessoa fez), que é o que o Tribunal de Contas pergunta. Identificação de
   ator não é autenticação.

**O que não se corta:** a amostragem dupla com Tenenbein. É a parte mais cara do domínio e a
mais fácil de cortar "pelo MVP", mas é a única resposta ao "dá para usar a conferência que o
time já faz?" — a pergunta do CEO com mais dinheiro atrás. Sem ela o produto é uma auditoria
a mais; com ela, ele mede o viés da própria fonte de rótulo.
