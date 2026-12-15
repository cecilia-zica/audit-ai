# Checklist — Dona Norma

Atualizado em 15/12/2026, 10h20. Este arquivo é autocontido: dá para entregar a
alguém que nunca viu o projeto.

Quando um pedido novo chega enquanto outra coisa está em andamento, ele entra aqui
**antes** de qualquer outra resposta.

---

## 1. O que é o projeto

**Dona Norma** é um produto que **audita a qualidade de uma IA de documentos de
terceiros**. A IA não é o projeto: ela é o objeto auditado.

- **Alvo**: demo ao vivo na **quinta, 17/12/2026**, etapa final do Softplan Futures.
- **Pasta**: `~/repos/github/sentinela` (o nome antigo; a renomeação está em aberto).
- **Regra de ouro**: todo número na tela sai de código real rodando sobre documentos
  reais. O que não foi construído vira slide de próximo passo, nunca tela falsa.

### A tese, em uma frase

Trocar a IA auditada não muda o painel — porque o painel mede a saída dela, não
conhece o modelo por dentro.

---

## 2. Arquitetura, em quatro parágrafos

**Os documentos.** 600 digitalizações reais do RVL-CDIP em `data/docs/*.jpg`. Os
identificadores têm **três prefixos** (`Dte`, `Dtr`, `Dva`) herdados da divisão do
corpus, então um id **não é calculável** a partir de um número: tem que vir de lista.

**Os dois bancos.** A IA auditada (`ia_auditada/`, modelo DiT) classifica e grava no
**banco dela**, `data/ia.db` (tabelas `analise` e `decisao`). O `make ingerir` lê esse
banco e **congela** uma cópia em `sentinela.db`, com hash por linha e por lote. Nada
bate em API externa. Uma segunda IA auditada (`ia_gemini/`, porta 8002) existe atrás
da mesma forma de resposta, para provar a tese acima.

**A transformação.** `transformacao/` é um projeto dbt (dbt-core + dbt-duckdb, com
DuckDB dando `ATTACH` no SQLite). Camadas canônicas: `stg_` → `int_` → `fct_`/`dim_`.
O grão declarado de `fct_documento_semana` é **documento × semana, decisão vigente**, e
existe teste de grão. As tabelas que o app escreve (`amostra`, `revisao`, `lote_semanal`)
são **sources**, nunca modelos.

**O app.** Python 3.12 + FastAPI + SQLAlchemy 2, camadas `api → aplicacao → adaptadores
→ dominio`, com **import-linter quebrando o build** se alguém violar. Cada fórmula
existe uma vez em `dominio/estatistica.py`. O painel é React 18 + Vite + TypeScript +
TanStack Query, sem roteador, sem biblioteca de gráfico (SVG na mão), sem biblioteca
de UI. A imagem do documento vem de `GET /documentos/{id}`.

### Comandos

```bash
make dados      # uma vez: baixa os documentos e classifica as semanas 48 e 49
make ingerir    # lê o banco da IA e congela a semana
make subir      # esquema + ingestão + dbt + API num comando
make api        # só a API (:8000)
make ia         # a IA auditada DiT (:8001)
make ia-gemini  # a segunda IA auditada (:8002)
make test       # pytest
cd frontend && npm run dev   # o painel (:5173)
```

### Gate verde atual

`ruff` limpo · `mypy` limpo em 26 arquivos · **4 contratos de camada** mantidos ·
**183 testes** passando · `npm run build` em ~256 kB (80 kB gzip).

**Nenhum commit foi feito.** Ela commita no fim, com a skill `/commit`.

---

## 3. Vocabulário que o código usa

- **Braço**: o que a IA decidiu fazer com o documento — `aceito_auto`,
  `revisao_humana`, `recusado_auto`.
- **Estrato**: tipo previsto × braço da decisão.
- **Precisão** é **incondicional** e se compara entre semanas.
- **Escape**, **descoberta falsa do encaminhamento** e **recusa indevida** são
  **condicionais** ao ponto de operação. Nunca se chamam precisão e nunca se comparam
  entre semanas em que o limiar mudou.
- **Fila cega**: o tipo `ItemDaFila` **não tem campo** para a saída da IA. A garantia
  é a forma do tipo, não lembrar de filtrar.
- **Fatia pessoal**: cada revisor recebe um pedaço da amostra. Desde 15/12 isso é
  regra de domínio (`ForaDoEscopo`, HTTP 403), não arranjo de tela.

---

## 4. Aberto — o que falta fazer

### 4.1 Caminho crítico para quinta

- [ ] **Renomear a pasta** `~/repos/github/sentinela` → `~/repos/github/dona-norma`.
      Atenção: derruba a API e o Vite rodando; parar os dois antes.
- [x] **Criar o repositório no GitHub e subir.** Feito em 15/12: `audit-ai`, branch `feat/dona-norma`, história reescrita do zero em 8 commits. Sem isso o PC pessoal não clona, e a
      demo roda lá (o PC do trabalho não tem acesso à IA).
- [ ] **Ensaio cronometrado**, duas vezes, na quarta à noite. Nunca cortar.
- [ ] Garantir `demo_backup.db` e a git tag antes do congelamento.

### 4.1.1 Gemini — achados de 15/12 ao testar ao vivo

- [ ] **ROTACIONAR A CHAVE `GEMINI_API_KEY`.** O código parou de mandá-la na URL em 15/12, mas a que vazou continua válida até ela girar. Ela vai na *query string* da URL, e
      `raise_for_status()` coloca a URL inteira na mensagem da exceção. Qualquer erro
      HTTP escreve a chave no log. Além de rotacionar, mandar a chave no cabeçalho
      `x-goog-api-key` em vez da query string, e truncar a URL no erro
- [ ] **`gemini-2.5-flash-lite` está aposentado para chaves novas.** A API responde 404
      dizendo para usar `gemini-3.5-flash-lite`. O modelo aparece em `ListModels`, mas
      não aceita `generateContent`. Trocar o padrão em `ia_gemini/cliente.py`
- [ ] **Nada carrega o `.env`.** Não há `load_dotenv` nem `BaseSettings(env_file=...)`,
      e o Makefile não exporta. Hoje só funciona com `set -a && source .env && set +a`
- [ ] **Falta repetição em 503.** O Google devolve `Service Unavailable` de vez em
      quando; uma chamada solta falha a demo. Três tentativas com espera resolvem
- [ ] Só `v1beta` serve: em `v1` o `gemini-flash-lite-latest` não existe

### 4.2 Os dois documentos finais (ela pediu explicitamente para o fim)

Saem **depois do código fechado**, para refletirem o que existe e não o que foi
planejado.

- [ ] **Artefato visual de negócio.** Apresentação que cativa sem ser chata, em ordem
      de apresentação, para leigo entender rápido. Tem que cobrir:
      - a modelagem do dbt e dos dados
      - método do cotovelo × amostragem estratificada com 5pp
      - o funil da Franq que só pegava estado auditável
      - matriz de confusão em 2D **e** 3D, com foco no falso positivo
- [ ] **Documento pessoal de explicação técnica**, para ela entender a fundo e depois
      explicar. Storytelling técnico, fluidez humana, sem sobrecarga textual,
      diagramas, e fonte com **capítulo e página** quando houver (O'Reilly e afins).
      Tem que cobrir **tudo**, inclusive o que não é estatística:
      - intervalo de **Wilson**, e por que não o clássico (Wald)
      - amostragem **estratificada**, peso de desenho, **fpc**
      - potência e tamanho de amostra; a **curva do joelho**
      - **Benjamini-Hochberg**, qui-quadrado e **V de Cramér**
      - estimando **condicional × incondicional**
      - **como funciona a API do Gemini no mock dela**: a chamada REST crua, por que
        não o SDK, o `responseSchema`, de onde vem a chave, e principalmente a
        diferença entre a confiança do **DiT** (softmax, calibrada) e a do **Gemini**
        (auto-relatada, não calibrada) — e por que isso **proíbe** usar o mesmo limiar
      - o modo fictício do painel e onde ele é declarado
      - os dois bancos, a ingestão congelada e o **hash da semente**
      - o dbt: as camadas, o grão declarado e os testes de grão
      - por que a fila é pessoal, e por que o analista não vê a métrica da IA

### 4.3 Painel — polimento que sobrou

- [ ] **Varrer overflow**: conteúdo furando o cartão. Já corrigido no cartão Censo;
      falta varrer as outras abas.
- [ ] **Espaçamento revisado aba por aba**, com respiro entre blocos.
- [ ] **Admin com menos texto**, melhor agrupada.
- [ ] **Cortar texto** onde ainda houver prosa. O que for explicação legítima vira
      toggle (`<details>`, ícone de ajuda). Menos prosa, mais número e gráfico.
- [ ] **Mais gráfico onde hoje tem parágrafo.**
- [x] Pasta `frontend/src/norma/` reunindo a personagem: `falas.ts`, `gatilhos.ts`,
      visual e README. Hoje está espalhado entre `componentes/` e `dominio/`.
- [x] Atualizar o artefato **"Guia do Sentinela"** (versão 3, 15/12) → Dona Norma. Além do nome, os
      números estão velhos: diz amostra **166** e **52%** da semana; hoje é **95** e
      **31,7%**. E a nota de que "o painel entra em seguida" caducou: o painel existe.

### 4.4 Dívidas técnicas registradas, sem urgência

- [x] `limite_v_cramer` ganhou leitor com a rota de deriva. Só terá quando existir a
      rota de deriva (`GET /semanas/{s}/deriva`). É próximo passo declarado, não campo
      fantasma. (Os campos `custo_hora` e `semanas_para_alarme` tiveram o **controle
      removido** da Admin em 15/12, porque controle que não muda número é tela mentindo.)
- [x] `GET /semanas/{s}/deriva` — qui-quadrado + V de Cramér. A função existe no
      domínio (`qui_quadrado_com_cramer`), falta a rota.

---

## 5. Fechado — o que já está feito

### 5.1 Base

- [x] Fases 0 a 4: contratos de saída, dois bancos, dbt, estatística, rotas
- [x] `make subir`: esquema + ingestão + dbt + API num comando
- [x] Rename para Dona Norma no backend, dbt, docs e artefatos
- [x] Logo em 512/192/64 + favicon; logo no topo esquerdo do painel
- [x] Login/papéis no backend, com fila repartida (48 + 47, interseção zero)
- [x] `GET /semanas/{s}/matriz` — matriz de confusão ponderada pelo desenho
- [x] `GET /semanas/atual` — o painel abre em algo real
- [x] `GET /semanas/{s}/meu-trabalho` — progresso do revisor, sem métrica da IA

### 5.2 Login, papéis e camadas

- [x] Tela de login antes do painel, com "Entrar com Google" desabilitado e
      etiquetado como próximo passo
- [x] "Entrar como" lendo `GET /pessoas`; cada pessoa com suas iniciais (antes as
      três apareciam com o rosto da Dona Norma)
- [x] Abas e títulos vindos de `pessoa.abas` / `pessoa.titulos`, nunca decididos no
      cliente
- [x] Fila pessoal via `?responsavel={id}`; `autor` da revisão = quem está logado
- [x] Área de sair **fixa no rodapé da sidebar**, com inicial, nome e papel, no mesmo
      lugar em todas as abas
- [x] Aba **Meu trabalho** do analista: progresso, quanto falta, em quanto tempo — e
      **nada** sobre a IA
- [x] Seletor de semana com "Semana atual" primeiro, depois os números

### 5.3 A personagem

- [x] Quatro frames de rosto alinhados (variação de 4px), animação de boca ~1,6 s
- [x] Repouso sempre `serena` ou `satisfeita`, nunca de biquinho
- [x] Sem zoom nem mudança de enquadramento durante a fala
- [x] Clicar nela faz falar; trocar de aba faz ela resumir a aba
- [x] Ela pode falar no modo ilustrativo
- [x] **Marcos de 80% e 100%** finalmente aparecem sozinhos (o palco só olhava
      `falas[0]`, e a saudação, de chave estável, bloqueava o resto)
- [x] **Corpo inteiro por progresso**: `tristinha` <30%, `neutra` 30–75%,
      `animadinha` >75%, `comemorando` 100%, em `public/norma/corpo/`
- [x] Posicionada no vão da barra lateral, fora da coluna que rola

### 5.4 Correções da revisão crítica de código (15/12)

- [x] **A analista estava baixando as métricas da IA.** A aba era escondida por CSS,
      mas a requisição saía e a resposta chegava no navegador. Agora `useMetricas`
      recebe `habilitado`, vindo do papel
- [x] Fila vazia caía para `cobertura.amostra`: quem tinha 48 via "95 de 95"
- [x] `fpc` escrita à mão em 3 lugares e margem em 4, uma com `1.96` cravado
- [x] Coluna "Braço" mostrava "Aceito automático" nos seis tipos. Corrigido na raiz:
      `braco` saiu de `LinhaDoPlano` e virou `braco_do_piso` de `PlanoDaSemana`
- [x] Código morto removido: `GraficoBarras`, `BarraIntervalo`, `falaDoEstado`,
      `marcoJaVisto`, `rotulo()`, `ROTULO_PT`
- [x] Três `@property` nunca chegavam ao JSON (`taxa_amostra`, `conclusao`,
      `progresso`) e o painel refazia a divisão. Viraram campos com fábrica
      (`Cobertura.de_contagens`, `MeuTrabalho.de_contagens`). Nota: `field(init=False)`
      **também** não serializa no pydantic
- [x] `ContratoPredicao` era pydantic dentro de `dominio/`. Mudou para
      `adaptadores/contrato_entrada.py`, e **`pydantic` entrou na lista proibida** do
      domínio — a regra agora vale no build, não só no texto
- [x] `ia_gemini/` não estava em nenhum caminho de execução. Ganhou `make ia-gemini`
- [x] Critérios de revisão saíram de `demonstracao/` para `dominio/criterios.ts` e
      passaram a seguir o tipo que a pessoa escolheu (estavam travados em `"invoice"`)
- [x] `margemPlanejada` continua duplicada no painel **de propósito** (a curva
      recalcula a cada ponto do controle deslizante), mas agora presa por
      `tests/contrato/test_margem_nas_duas_linguas.py`, que roda as duas versões sobre
      a mesma grade e quebra o build se divergirem

### 5.5 Correções do QA funcional (15/12)

- [x] **A API aceitava um revisor respondendo o documento de outro** (`POST /revisoes`
      com `amostra_id` alheio devolvia 200). Agora `ForaDoEscopo` → HTTP 403, com teste
- [x] O selo dizia "SEMANA 48 MEDIDA · 48 de 48" enquanto Métricas dizia "n = 48 de 95"
- [x] `GET /semanas` devolvia `[]`: lia a tabela `predicao`, vazia desde que a IA passou
      a escrever no banco dela. Agora lê os marts
- [x] Os tetos da política não chegavam às Métricas (`meta: null`). Agora viajam com a
      estimativa, com `classificar_contra_teto`
- [x] Horas da pessoa saíam zeradas; o selo mostrava as horas da semana inteira
- [x] "Sortear lote" numa semana já sorteada não dizia nada
- [x] Qualquer erro ao carregar o plano virava "não tem documentos auditáveis",
      inclusive 500 e API fora do ar — os dois estados vazios trocados
- [x] Foco caía no `<body>` depois de cada "Registrar", 48 vezes numa fila. A revelação
      agora recebe foco e é região viva
- [x] **O denominador das taxas condicionais estava errado**: somava população por
      tipo e dava 300 nas três. Agora cada uma lê o seu braço (173 aceitos, 72 em
      revisão, 55 recusados — somam 300)
- [x] O balão engolia o clique dos campos da Admin (`pointer-events`)

### 5.6 Rodada visual de 15/12, ao vivo

- [x] **A moldura.** A página inteira rolava enquanto a moldura ficava parada, então o
      conteúdo passava por fora e era fatiado na borda, e o cabeçalho translúcido
      deixava ver texto fantasma. Agora a casca ocupa a tela exata e só a coluna de
      conteúdo rola; o cabeçalho é opaco
- [x] **Matriz de confusão** com grade (toda célula desenhada, inclusive vazia), canto
      arredondado, diagonal discreta em turquesa, confusões crescendo em cor
- [x] **Destaque cruzado**: passar o mouse ou chegar pelo teclado numa confusão acende
      a célula na matriz e faz as outras recuarem
- [x] **A lista de confusões** virou barra ordenada, na mesma escala da matriz, com os
      dois números rotulados ("≈10 · na semana · 3 vistos"). Antes a matriz contava
      população e a lista contava amostra, sem avisar
- [x] Subtítulo removido de todas as abas
- [x] Notas de leitura em bullets com ✦, uma afirmação por linha
- [x] Dica do modo percentual: "amostragem estratificada fixa"
- [x] "Piso do braço" virou **"Mínimo em aceito automático"**, com a explicação na dica
- [x] Taxas condicionais viraram **régua contra o teto**: a banda do intervalo e a
      linha tracejada do teto na mesma escala
- [x] Topo das Métricas virou **veredito**: uma frase que responde "dá para ler esta
      semana, e tem algo errado nela?", com três barras rotuladas ao lado
- [x] **Modo Demonstração mostra documentos reais**, sorteados de forma determinista
      (a mesma semana sempre tira os mesmos), em **três semanas**
- [x] A fila com **o documento em primeiro lugar**; Norma pequena no rodapé, com
      Revisados / Restam / Feitas / Pela frente ao lado
- [x] A cara cinza da pose comemorando: o modelo de recorte confundia o confete com
      fundo e comia o rosto. Resolvido tirando o fundo **por cor**, com a regra de que
      a personagem é o maior pedaço e fica inteira

### 5.7 Bugs estatísticos corrigidos antes

- [x] Estrato singular com variância zero (dava certeza absoluta sobre 3 documentos)
- [x] Estrato colapsado herdava o fpc da primeira unidade (censo com fpc=0 apagava a
      incerteza real); agora usa o **maior** do grupo
- [x] `DISTINCT` no tamanho do estrato dava taxa de amostragem de 600%
- [x] `posicao` vinha da ordem global: quem tinha 12 documentos via "documento 24 de 12"
- [x] `modo="percentual"` fazia média das taxas em vez de aplicar por tipo
- [x] Auditoria anti-AI-slop: 3.013 → 735 caracteres de prosa

---

## 6. Decisão que estava pendente — **resolvida em 15/12**

Com a amostra corrigida para n=95, **nenhum tipo entra em alerta**: o intervalo do
Orçamento, [61,5; 93,2], cruza a meta de 90%. Não é defeito — é o que a matemática já
dizia: uma semana não separa 87,7% de 90%.

**A cena de prova apareceu sozinha** quando os tetos da política foram ligados às taxas
condicionais: a **recusa indevida** da semana 49 ficou em **47,4%**, intervalo
**[28,4%; 67,1%]**, contra um teto de **10%** — o intervalo inteiro acima do teto, sobre
55 documentos recusados.

A narrativa da demo é essa: a IA passou a recusar sozinha (4,0% → 18,3% dos documentos)
e **quase metade dessas recusas estava errada**. Não precisa de nenhum tipo em alerta, e
não precisa mexer no tamanho da amostra.

---

## 7. Como ela trabalha — regras que valem para quem pegar isso

- **Nunca commitar.** Ela commita no fim, com a skill `/commit`. Nunca
  `Co-Authored-By`.
- **Nunca trabalhar na main**; sempre branch remota.
- **uv, nunca pip.**
- Nomes de módulos e entidades em **português**; docstrings e comentários em **inglês**.
- Comentário **explica o código**; nunca carrega métrica, data ou incidente, e nunca
  ensina regra de plataforma.
- **DRY, KISS, clean code** desde o primeiro arquivo, com camadas separadas.
- **Menos texto, mais visual.** Gráfico, matriz, número. Explicação longa vira toggle.
- **Dois estados vazios**: "não existe" nunca vira "sem dados no período".
- **Reportar resultado individualmente**, não em resumo agregado.
- **Decidir sem perguntar** no operacional; só parar quando a resposta muda o trabalho.
- Quando pedir algo no meio de outra tarefa, **anotar aqui antes de responder**.
