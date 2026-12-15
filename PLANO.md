# Plano de execução — Dona Norma

> Cópia do plano aprovado em 14/12/2026, salva aqui para não se perder.
> O original vive em `~/.claude/plans/hidden-waddling-melody.md`.
> O estado do que já fechou fica em `~/.claude/worklog/norma.md`.

---

## Contexto

Demo ao vivo na **quinta 17/12** para a etapa final do Softplan Futures. Hoje é segunda à
noite; restam terça (~5 h) e quarta (~4,5 h, com mentoria no meio) e o congelamento é
quarta às 21h.

**O que já roda:** 600 documentos escaneados reais do RVL-CDIP, o DiT classificando a
0,12 s por página, o contrato Pydantic, `POST /predicoes`, `GET /semanas`, e a pasta
`ia_gemini/` com uma segunda IA atrás da mesma rota.

**O que falta e por quê:** hoje a ingestão supõe que a IA faz `POST` para a Dona Norma. A
realidade é outra — a IA grava no banco dela e a auditoria lê de lá. Essa correção é o
coração do projeto, porque modelagem de dados é a competência que a Cecília exerce de
fato e é o que a demo precisa mostrar. Em cima disso falta o painel, sem o qual a
estatística continua invisível.

**Decisões já tomadas** (não reabrir): dbt entra; nomenclatura canônica dbt
(`stg_` / `int_` / `fct_` / `dim_`); React é o painel de quinta.

**Risco declarado, uma vez só:** a soma honesta deste plano é ~11 h contra ~9,5 h
disponíveis. Por isso ele é sequenciado para degradar com elegância — cada fase termina
com algo demonstrável, e há uma linha de corte explícita no fim. O que nunca se corta é o
ensaio de quarta à noite.

---

## Fase 0 — Os contratos de saída (30 min) · DESBLOQUEIA TUDO

Hoje `predicoes.listar_semanas()` devolve `list[dict[str, object]]`, que no OpenAPI não
descreve campo nenhum e no TypeScript vira `Record<string, unknown>`. Enquanto isso não
mudar, o React não tem tipo e o backend não tem contrato.

Criar os tipos de dominio com dataclasses `frozen` (hoje em `dominio/plano.py`,
`dominio/medidas.py` e `dominio/revisao.py`), e declarar
`response_model` nas rotas. Seguir a decisão já registrada em `docs/desenho-do-codigo.md`
seção 5: resposta de API usa a dataclass do domínio, não um schema Pydantic espelho.

```
Estrato, LinhaDoPlano, PlanoDaSemana, Intervalo, Estimativa,
PainelDaSemana, ItemDaFila, Revelacao, Deriva, Cenario, Relatorio
```

`ItemDaFila` nasce **sem** `saida`, `decisao` ou `confianca` — nem opcionais. É assim que
a revisão às cegas vira garantia de tipo, conforme `frontend/ARQUITETURA.md` seção 5.

**Fecha quando:** `/openapi.json` descreve os campos de `GET /semanas`.

---

## Fase 1 — Os dois bancos (1 h)

- `ia_auditada/banco.py` — a IA grava em `ia.db`: tabelas `analise` (leitor) e `decisao`
  (motor), versionadas separadamente porque evoluem com donos diferentes.
- `ia_auditada/enviar.py` — reaproveitar `data/predicoes.json` que já existe (as 600
  classificações já foram feitas, não reclassificar) e popular `ia.db`.
- `src/norma/adaptadores/espelho.py` — lê a semana de `ia.db`, congela em
  `origem_decisao` dentro de `norma.db`, com `ingerido_em` e hash por linha.

`POST /predicoes` **permanece** como segunda porta, para o caso de uma IA sem banco
acessível. A porta principal passa a ser a ingestão.

**Fecha quando:** `ia.db` tem 600 decisões e `norma.db` tem o espelho congelado.

---

## Fase 2 — dbt (2 h)

Viabilidade **já comprovada por spike**: `dbt-core 1.12.8` + `dbt-duckdb 1.12.0`, com
DuckDB em memória dando `ATTACH` no SQLite, materializam modelos dentro do `.db` e o
`sqlite3` puro lê o resultado. Armadilha encontrada e resolvida: o schema precisa ser
`main` no profile e **não** repetido em `dbt_project.yml`, senão o dbt gera `main_main` e
o adaptador recusa.

```
transformacao/
  dbt_project.yml · profiles.yml
  models/
    staging/        stg_ia__analise · stg_ia__decisao
                    stg_app__amostra · stg_app__revisao
    intermediate/   int_decisao_vigente      ← a vírgula do grão, com nome próprio
    marts/          dim_tipo · dim_braco · dim_versao · dim_semana · dim_usuario
                    fct_documento_semana     grão: documento × semana, decisão vigente
                    fct_revisao              grão: uma resposta de revisão
                    fct_unidade_amostrada    grão: um documento sorteado → o estimador lê
                    fct_estrato_semana       grão: tipo × braço × semana → o N dos pesos
```

Fronteira que o plano respeita: `lote_semanal`, `amostra`, `revisao`, `alerta` são
escritas pelo app, então para o dbt são **sources**, nunca modelos. Não levam `fct_`.

Testes em `schema.yml`, sendo o primeiro o que mais importa:

```
fct_documento_semana:
  unique:          documento_id || semana     ← prova o grão declarado
  not_null:        tipo_sk, braco_sk, confianca
  relationships:   tipo_sk → dim_tipo
  accepted_values: braco em [aceito_auto, revisao_humana, recusado_auto]
```

**Fecha quando:** `dbt build` verde e `fct_documento_semana` tem 600 linhas, uma por
documento × semana.

---

## Fase 3 — Estatística (2 h)

`src/norma/dominio/estatistica.py`, funções puras, sem I/O. Uma fórmula existe uma vez
— o import-linter já proíbe `numpy`/`scipy`/`statsmodels` na camada `aplicacao`.

- `wilson(k, n, nivel)` — intervalo dentro de um estrato
- `estimar(unidades, numerador, denominador)` — razão ponderada com variância delta e fpc
- `tamanho_por_potencia(p0, queda_minima, alfa, potencia)`
- `benjamini_hochberg(ps, alfa)`
- `qui_quadrado_com_cramer(base, atual, limite_v, alfa)`
- `classificar_status(estimativa, meta, p_ajustado, alfa)`

As seis métricas do painel saem todas de `estimar()` com pares de indicador diferentes,
conforme `docs/desenho-do-codigo.md`.

**Fecha quando:** `pytest` verde, com Wilson e BH conferidos contra `statsmodels` e
hypothesis provando que o intervalo contém p̂ e fica em [0, 1].

---

## Fase 4 — As rotas que faltam (1,5 h)

Cinco rotas novas, cada uma fina, chamando um caso de uso:

| Rota | Lê de | Observação |
|---|---|---|
| `GET /semanas/{s}/plano` | `fct_estrato_semana` | N × n por estrato, horas, capacidade |
| `POST /jobs/semanal` | — | sorteio com semente, hash gravado **antes** |
| `GET /semanas/{s}/fila` | `amostra` | devolve `ItemDaFila`, nunca a saída da IA |
| `POST /revisoes` | — | grava e só então devolve `Revelacao`; 409 em repetida |
| `GET /semanas/{s}/metricas` | `fct_unidade_amostrada` | as quatro quantidades nomeadas |

`GET /documentos/{id}` serve a imagem de `data/docs/` com prazo.

**Fecha quando:** teste provando que a fila nunca devolve `saida` nem `decisao`, e que
revisão repetida dá 409.

---

## Fase 5 — Painel React (4 h)

Seguir `frontend/ARQUITETURA.md` como está — ele já foi desenhado para isto. Três
dependências de runtime: `react`, `react-dom`, `@tanstack/react-query`. Sem roteador, sem
biblioteca de gráfico, sem biblioteca de UI. Consome `frontend/src/estilo/tokens.css`,
que já existe, com contraste medido nos dois temas.

Ordem, que é também a ordem de corte de trás para frente:

1. Scaffold Vite + TS, `npm run tipos` gerando `esquema.d.ts` do `openapi.json`
2. `cliente.ts` + `rotas.ts` + `ganchos.ts`
3. **TelaPlano** com a fila às cegas — é a tela que conta a história
4. **TelaMetricas** com `GraficoBanda` em SVG
5. TelaCenarios

### A direção visual — MasterX × Softplan

A referência chegou como projeto Figma Make (React 19 + Tailwind 4, tudo num `App.tsx` de
32 KB, extraído em `scratchpad/mx/`). Dele se aproveita a **gramática de layout**, não o
código: Tailwind, o arquivo único, os sprites e o dark mode feito com
`invert hue-rotate-180` ficam de fora.

O gesto que vale copiar é a moldura:

```
moldura colorida, raio grande          →  Softplan: #181A27
  └ dashboard claro flutuando dentro   →  superfície + raio assimétrico da marca
     ├ sidebar ~18%                    →  navegação, item ativo em #5C5CFF
     └ conteúdo: header + grade        →  cartões com sombra quase imperceptível
```

Densidade a herdar do MasterX: cartão com borda de 1px quase invisível e sombra
`0 4px 20px` a 3% de opacidade, alvos de toque de 44px, e `clamp()` para escalar fluido
em vez de breakpoints duros.

O que vem da Softplan e sobrepõe o MasterX: a paleta inteira, a Sora, e o **raio
assimétrico** (`--sen-forma-marca-*`) no lugar do `rounded-xl` uniforme deles. É esse
detalhe que impede o painel de parecer um template genérico.

**Fecha quando:** a semana 49 carrega com `budget` em alerta, com banda de incerteza, e a
fila revela a IA só depois do clique.

---

## Linha de corte, em ordem

Se quarta às 21h não estiver tudo verde, cortar nesta ordem e **não** mexer no ensaio:

1. `TelaCenarios` → número estático no slide
2. `GET /semanas/{s}/deriva` → próximo passo
3. Comparação Gemini ao vivo → resposta gravada de ensaio
4. `dbt docs` polido → o DAG cru já serve

O que nunca se corta: os dois ensaios cronometrados, o `demo_backup.db` e a git tag.

---

## Fora do caminho crítico

- Atualizar o artefato de modelagem (`claude.ai/artifact/Wy9bnKPH1YyH3eUdNbJzMd`): a pilha
  3D estoura por cima do título e precisa de espaço reservado. Trocar por isométrico
  chapado mais o DAG de linhagem — que o `dbt docs` agora dá de graça.
- Corrigir contraste do primeiro artefato (`#9196AD` dá 2,93:1 no tema claro).
- Subir o repo para o GitHub. **Caminho crítico separado:** sem isso o PC pessoal não
  clona, e a demo roda lá.

---

## Verificação ponta a ponta

```bash
make dados                      # ia.db com 600 decisões
uv run python -m norma.jobs.ingerir --semana 48 --semana 49
cd transformacao && dbt build   # modelos + testes de grão
cd .. && make test              # pytest, incluindo a estatística
make api                        # :8000
cd frontend && npm run dev      # :5173
```

Prova final, que é a da demo: abrir a semana 49, ver `budget` em alerta com o intervalo
inteiro abaixo da meta, revisar um documento às cegas e ver a IA aparecer só depois.
Conferir contra os números já medidos: semana 48 em 95,7%, semana 49 em 87,7%, recusa
automática de 4,0% para 18,3%, escape em zero nas duas.
