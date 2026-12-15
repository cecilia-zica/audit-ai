# Sentinela — arquitetura do painel

Documento de arquitetura do `frontend/`, escrito antes da primeira linha de código.
Manda sobre o painel; o que for visual (cor, tipografia, espaçamento, nome de classe)
mora em `DESIGN.md` e `src/estilo/tokens.css`, que são de outra pessoa. Aqui não há
nenhuma cor.

Três telas: **Plano e revisão**, **Métricas**, **Cenários**. A fila de revisão é às
cegas, e isso é a afirmação central do produto, não um detalhe de tela.

---

## 1. Stack mínima

| Peça | Escolha | Por quê | O que ela substitui |
| --- | --- | --- | --- |
| Build | Vite + React 18 + TypeScript | tsc em watch, HMR, build de um comando, zero config além do proxy | CRA, Next (não há servidor, não há rota pública, não há SEO) |
| Roteador | **nenhum** | três abas sem URL pública: `useState<Aba>` com sincronia para `location.hash`, 6 linhas | react-router (3 pacotes para uma variável) |
| Gráfico | **SVG na mão** | o gráfico principal é dot-and-whisker por tipo (ponto, banda, linha da meta) e nenhuma biblioteca faz banda de incerteza categórica sem briga; a escala de uma proporção em [0,1] é uma multiplicação | Recharts (ErrorBar só em scatter, eixo categórico atravessado), Plotly (~1 MB, vira terceiro risco ao vivo), Victory/nivo (idem) |
| Estado de servidor | TanStack Query v5 | 7 rotas, dois POST que invalidam leituras; dá carregando/erro/invalidação e mata a corrida de resposta velha de graça | `useEffect` + `useState` + refetch manual em cada tela (~40 linhas que erram a corrida) |
| Estado de cliente | `useState` | o que é de cliente é "qual aba" e "rascunho da revisão atual" | Zustand, Redux, Context de estado |
| Tipos do contrato | openapi-typescript (devDependency) | gera `esquema.d.ts` do `openapi.json`; o contrato tem um dono só, o backend | escrever à mão as interfaces e deixá-las apodrecer |
| Biblioteca de UI | **nenhuma** | o design system Softplan é da outra agente, por token; MUI/shadcn entrariam brigando com `tokens.css` | MUI, Chakra, shadcn |
| HTTP | `fetch` nativo + wrapper de 25 linhas | 7 rotas, sem interceptor, sem retry, sem auth | axios |

Total de dependências de runtime: **react, react-dom, @tanstack/react-query**. Três.

Proxy no `vite.config.ts`: `/api` → `http://localhost:8000`. Com isso não há CORS para
configurar no FastAPI, e a imagem do documento sai pela mesma origem.

---

## 2. Árvore de arquivos

```text
frontend/
├─ ARQUITETURA.md              # este documento
├─ DESIGN.md                   # tokens, classes e identidade visual (outra agente)
├─ index.html                  # casca; carrega tokens.css e main.tsx
├─ package.json                # 3 deps, scripts: dev, build, tipos
├─ tsconfig.json               # strict: true, noUncheckedIndexedAccess: true
├─ vite.config.ts              # proxy /api -> :8000
└─ src/
   ├─ main.tsx                 # monta o App dentro do QueryClientProvider
   ├─ App.tsx                  # estado da aba (+ hash) e as três telas
   │
   ├─ estilo/                  # da outra agente; o painel só consome
   │  └─ tokens.css            # custom properties; nenhum componente define cor
   │
   ├─ api/
   │  ├─ esquema.d.ts          # GERADO do openapi.json; nunca editado à mão
   │  ├─ cliente.ts            # baseUrl, fetch tipado, erro de domínio da API
   │  ├─ rotas.ts              # uma função por rota, nada mais
   │  ├─ ganchos.ts            # um useQuery/useMutation por rota, com as invalidações
   │  └─ cego.ts               # os tipos da revisão às cegas e o filtro que os garante
   │
   ├─ dominio/
   │  ├─ rotulos.ts            # ROTULO_PT dos 6 tipos, nome dos braços, nome dos estimandos
   │  └─ formato.ts            # proporção, intervalo e horas em pt-BR
   │
   ├─ telas/
   │  ├─ TelaPlano.tsx         # plano da semana, botão de sortear, fila às cegas
   │  ├─ TelaMetricas.tsx      # as quantidades nomeadas com banda, meta e status
   │  └─ TelaCenarios.tsx      # os três cenários: horas, custo, erros que passam
   │
   └─ componentes/
      ├─ Abas.tsx              # as três abas, burro
      ├─ Estado.tsx            # carregando, erro, vazio e inexistente (são diferentes)
      ├─ TabelaEstratos.tsx    # tipo x braço: N, n, horas
      ├─ CartaoQuantidade.tsx  # nome do estimando, ponto, intervalo, status
      ├─ GraficoBanda.tsx      # SVG: ponto + banda por tipo, linha da meta
      ├─ GraficoDeriva.tsx     # SVG: distribuição da semana contra a anterior
      ├─ VisorDocumento.tsx    # a imagem e só o que é neutro; não tem prop da IA
      ├─ FormularioRevisao.tsx # os 6 tipos como escolha, burro
      └─ RevelacaoIA.tsx       # o que a IA disse; só existe depois da resposta
```

Não existem `utils/`, `helpers/`, `services/` nem `hooks/` genérico. `formato.ts` e
`rotulos.ts` têm nome do que são; `utils` é onde o DRY morre.

Não há pasta de teste. Em 2,5 h não cabe suíte de front, e a regra que importa (a cega)
é verificada pelo compilador, não por teste — ver a seção 5.

---

## 3. A camada de acesso à API

### Os tipos chegam gerados, não copiados

O FastAPI já expõe `openapi.json`. O script é um só:

```json
"tipos": "openapi-typescript http://localhost:8000/openapi.json -o src/api/esquema.d.ts"
```

Roda com a API de pé, o arquivo entra no git, e `esquema.d.ts` nunca é editado à mão.
`rotas.ts` lê dele:

```ts
import type { components } from "./esquema";
export type Estrato = components["schemas"]["Estrato"];
```

**Dependência dura, e ela é real:** hoje as rotas devolvem `list[dict[str, object]]`
(`listar_semanas` em `aplicacao/casos.py`). Isso gera `Record<string, unknown>` no
TypeScript, que é o mesmo que não ter tipo. O `desenho-do-codigo.md` já decidiu o certo —
"as rotas declaram `response_model` apontando para a dataclass do domínio" — e são ~30 min
de backend declarar as dataclasses de saída (`Estrato`, `LinhaDoPlano`, `Estimativa`,
`ItemDaFila`, `Revelacao`, `Deriva`, `Cenario`). Sem isso o painel volta a escrever tipo à
mão e o contrato passa a ter dois donos. Isso é pré-requisito do painel, não enfeite.

### Onde mora o fetch

Em `cliente.ts`, uma função:

```ts
/** Perform one request against the API and surface domain errors as a typed throw. */
async function pedir<T>(caminho: string, init?: RequestInit): Promise<T>
```

Ela monta a URL com `/api`, serializa JSON, e converte o corpo de erro do backend
(`{erro, detalhe}`, que vem do `tratar` em `api.py`) num `ErroDaApi` com o status. Ninguém
mais no painel escreve `fetch`.

### Uma função por rota, em `rotas.ts`

| Função | Rota | Devolve |
| --- | --- | --- |
| `listarSemanas()` | `GET /semanas` | `Semana[]` (total e estratos tipo × braço) |
| `obterPlano(semana)` | `GET /semanas/{s}/plano` | `Plano` (N, n e horas por estrato, hash da semente) |
| `obterMetricas(semana)` | `GET /semanas/{s}/metricas` | `Metricas` (as quantidades nomeadas, com intervalo, p ajustado e status) |
| `obterFila(semana)` | `GET /semanas/{s}/fila` | `ItemDaFila[]` — **sem saída e sem braço** |
| `obterDocumento(id)` | `GET /documentos/{id}` | `Documento` — passa pelo filtro cego |
| `enviarRevisao(corpo)` | `POST /revisoes` | `Revelacao` — a única fonte da revelação |
| `rodarJobSemanal()` | `POST /jobs/semanal` | `{semana, hash_semente}` |
| `obterRelatorio()` | `GET /relatorio` | `Relatorio` (os três cenários) |

`ganchos.ts` envolve cada uma num `useQuery` com chave estável
(`["metricas", semana]`). As duas mutações declaram o que derrubam:

- `enviarRevisao` invalida `["fila", semana]` e `["metricas", semana]`;
- `rodarJobSemanal` invalida `["plano", semana]`, `["fila", semana]` e `["semanas"]`.

É a única razão de a TanStack Query estar aqui, e ela paga sozinha: na demo você revisa
ao vivo e as métricas precisam se mexer sem F5.

---

## 4. Componentes

**Espertos (buscam dados): quatro.** `App` e as três telas. Mais nada chama gancho de
dados — se um componente de `componentes/` importar de `api/`, a regra foi quebrada.

### Telas

```ts
function TelaPlano({ semana }: { semana: number }): JSX.Element
function TelaMetricas({ semana }: { semana: number }): JSX.Element
function TelaCenarios(): JSX.Element
```

`TelaPlano` é a única que guarda estado local além da aba: a `Revisavel` corrente (seção 5).

### Burros

```ts
type Aba = "plano" | "metricas" | "cenarios";
function Abas(p: { atual: Aba; aoTrocar: (a: Aba) => void }): JSX.Element

function Estado(p: {
  variante: "carregando" | "erro" | "vazio" | "inexistente";
  mensagem: string;
}): JSX.Element

function TabelaEstratos(p: {
  linhas: readonly LinhaDoPlano[];   // tipo, braco, N, n, horas
  total: { N: number; n: number; horas: number };
}): JSX.Element

function CartaoQuantidade(p: {
  nome: string;                      // "taxa de escape", nunca "precisão"
  estimativa: Estimativa;            // { ponto, inferior, superior }
  meta?: number;
  status: "ok" | "atencao" | "alerta";
  pAjustado?: number;                // BH
}): JSX.Element

function GraficoBanda(p: {
  series: readonly {
    rotulo: string;                  // o tipo em português
    ponto: number;
    inferior: number;
    superior: number;
    status: "ok" | "atencao" | "alerta";
  }[];
  meta: number;
  dominio: [number, number];         // normalmente [0, 1]
}): JSX.Element

function GraficoDeriva(p: {
  categorias: readonly { rotulo: string; atual: number; anterior: number }[];
  v: number;                         // V de Cramér
}): JSX.Element

function VisorDocumento(p: {
  docId: string;
  urlImagem: string;
  posicao: number;
  total: number;
}): JSX.Element

function FormularioRevisao(p: {
  ocupado: boolean;
  aoResponder: (resposta: TipoDocumento) => void;
}): JSX.Element

function RevelacaoIA(p: {
  revelacao: Revelacao;              // obrigatório, nunca opcional
  resposta: TipoDocumento;
}): JSX.Element
```

Nenhum deles define cor: usam as classes declaradas em `DESIGN.md` e, quando precisam de
um valor numérico no SVG (altura de barra, posição de eixo), leem a custom property
correspondente. Se uma classe ainda não existir, o componente renderiza sem estilo e
continua correto.

**Estado vazio tem duas versões e elas não se confundem**: `inexistente` é "a semana 49
ainda não foi sorteada"; `vazio` é "a semana foi sorteada e não sobrou documento no
estrato". Dizer "sem dados" para as duas esconde a primeira.

---

## 5. A revisão às cegas, garantida pelo tipo

Três camadas, e a primeira já basta para o compilador.

### a) A saída da IA não é campo de nada que a fila conhece

```ts
/** One queued document, exactly as the blind queue may know it. */
export type ItemDaFila = {
  amostra_id: number;
  doc_id: string;
  url_imagem: string;
  posicao: number;
  total: number;
};

/** What the AI said. It exists only as the response of POST /revisoes. */
export type Revelacao = {
  saida: TipoDocumento;
  decisao: Braco;
  confianca: number;
  previsao_sombra: TipoDocumento;
  versao_leitor: string;
};
```

`ItemDaFila` não tem `saida?`, `decisao?` nem `confianca?`. Não existe campo opcional para
esquecer de checar: o acesso simplesmente não compila.

### b) A união discriminada torna a revelação inalcançável antes da hora

```ts
export type Revisavel =
  | { estado: "cega"; item: ItemDaFila }
  | { estado: "revelada"; item: ItemDaFila; resposta: TipoDocumento; revelacao: Revelacao };
```

Para ler `.revelacao` o código tem que estreitar em `estado === "revelada"`, e o único
lugar do painel que constrói esse braço é o `onSuccess` da mutação `enviarRevisao` — ou
seja, depois de a resposta estar gravada no servidor. `RevelacaoIA` recebe `Revelacao`
obrigatória, então não existe render dela com dado vazio.

### c) O filtro, para o caso de o backend vazar

```ts
/** Keep only the fields the blind queue is allowed to see. */
export function apenasCego(bruto: unknown): ItemDaFila
```

`obterFila` e `obterDocumento` passam por essa função. Ela copia cinco chaves nomeadas e
descarta o resto. Se amanhã alguém acrescentar `decisao` ao `GET /documentos/{id}`, o campo
morre na borda da rede e nunca entra no estado do React. É uma função, uma linha por chave,
e é o único ponto do painel que precisa de disciplina — todo o resto é o compilador.

### d) A revelação não entra no cache

A `Revelacao` fica em `useState` dentro de `TelaPlano`, nunca numa chave da TanStack Query.
Cache é coisa que se reaquece; se ela vivesse lá, um refetch poderia trazê-la de volta para
a tela de um documento ainda não respondido. Ao avançar para o próximo item, o estado volta
a `{ estado: "cega" }` e a revelação anterior some.

---

## 6. Ordem de construção (uma tarde, ~2,5 h)

Com a API de pé e `npm run tipos` já rodado.

| Tempo | O quê | Fecha quando |
| --- | --- | --- |
| 0:00–0:20 | scaffold Vite, proxy, `tokens.css` importado, `npm run tipos` | a página abre e `GET /semanas` responde pelo proxy |
| 0:20–0:45 | `cliente.ts`, `rotas.ts`, `ganchos.ts`, `cego.ts` | as 8 funções existem e `tsc` passa |
| 0:45–1:25 | **TelaPlano**: tabela do plano, botão de sortear, fila às cegas, revelação | você responde 1 documento e a IA aparece só depois |
| 1:25–2:00 | **TelaMetricas**: `CartaoQuantidade` + `GraficoBanda` com meta e status | a semana 49 mostra um tipo em alerta com banda |
| 2:00–2:20 | **TelaCenarios**: tabela dos três cenários do `/relatorio` | horas e erros que passam lado a lado |
| 2:20–2:30 | estados vazio/erro, ensaio do fluxo inteiro | o roteiro de 5 min roda sem F5 |

**Entra primeiro:** a Tela Plano. Ela é a prova do produto — a fila às cegas é a única
coisa que a plateia não vê em nenhum painel de IA. Se só ela existir, a demo ainda se
sustenta.

**Corte, nesta ordem, se o tempo acabar:**

1. `GraficoDeriva` — o V de Cramér vira número no cartão, sem desenho.
2. `TelaCenarios` vira uma tabela crua do JSON do `/relatorio`, sem formatação.
3. O painel de classificar ao vivo sai do front; a chamada acontece no `/docs` do FastAPI,
   que já está aberto numa aba pelo checklist.
4. A troca de semana vira um `<select>` sem memória no hash.

**Não se corta:** a fila às cegas e a banda de incerteza nas métricas. São as duas únicas
afirmações do painel que o resto do mercado não faz.

---

## 7. Onde eu discordo do plano

O plano de 3 dias escolheu Streamlit e mandou React para próximo passo. Trocar agora tem
preço, e ele não é 2,5 h.

**O custo real.** Streamlit são 2,5 h para quem escreve Python o dia inteiro, sem build,
sem sincronia de tipo, sem terceiro processo. React, honestamente, são **4 a 6 h**:
scaffold e proxy (0,5 h), camada de API e geração de tipos (0,5 h), três telas (3 h),
gráfico SVG na mão (0,5 h), e o imprevisto que sempre aparece entre o navegador e o
uvicorn. Some **~0,5 h de backend** declarando os `response_model` das dataclasses de
saída, sem o que a geração de tipos não entrega nada. E some um risco novo ao vivo: um
terceiro processo no `make demo`, a porta 5173, e a tela branca que um erro de TypeScript
produz sem avisar.

No cronograma de quarta — 4,5 h no total, com mentoria no meio — React no lugar do
Streamlit **come o fechamento inteiro**: `checar_demo.py`, `git tag`, vídeo do plano B e os
dois ensaios cronometrados. Para uma demo de 5 minutos com o CEO, o ensaio é o item de
maior retorno da semana. Perder o ensaio para ganhar front é trocar risco baixo por risco
alto.

**O que se ganha, e não é pouco.** A regra da revisão às cegas deixa de ser disciplina e
passa a ser compilador: em Streamlit a revelação é um `if` sobre `session_state`, e o jeito
de provar que ela não vaza é confiar. No React é um tipo que não tem o campo. Numa
apresentação cujo argumento é *rigor de medição*, o painel que impõe a própria regra é
coerente com o discurso; o painel que pede confiança, não. Além disso, `tokens.css` e a
identidade Softplan só existem de verdade no front — em Streamlit o design system da outra
agente não tem onde entrar —, e o slide "próximo passo: front com Vuexy" vira "o front já
está aqui".

**Minha recomendação: faça o React, mas pague com o stretch, não com o ensaio.** O agente
investigador custa 2 h e é explicitamente stretch; o link com prazo, mais. React ≈ as 2,5 h
do painel + as 2 h do agente. Escolha um dos dois, e o painel é o que fica 3 dos 5 minutos
na tela — o agente é um clique bonito. Então:

- **agente investigador: fora.** Guarde a resposta de ensaio como slide, se quiser citá-lo.
- **painel React: dentro**, começando **terça à noite**, assim que `POST /revisoes` e
  `GET /semanas/{s}/fila` existirem — não na tarde de quarta.
- **quarta às 21h o congelamento é literal.** Se às 19h a Tela Métricas não estiver
  mostrando número real vindo da API, o corte é a Tela Cenários e a Tela Métricas crua, não
  o ensaio.
- **nada de manter dois painéis.** Streamlit como plano B significa escrever e manter os
  dois; o plano B do painel é o vídeo de 5 min que o checklist já manda gravar, mais o
  `/docs` do FastAPI aberto, onde todo número aparece em JSON.

Se não der para começar terça à noite, a resposta honesta é: **fique no Streamlit** e leve o
React como próximo passo. Um painel feio que roda duas vezes ensaiado ganha de um painel
bonito que você vê pela primeira vez às 20h50 de quarta.
