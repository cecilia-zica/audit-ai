# QA — Dona Norma

Sessão de teste exploratório no produto rodando: API em `localhost:8000`, painel em
`localhost:5173`, navegador real dirigido pelo Playwright. Testei nas três pessoas
(Cecilia/gestor, Ezequiel/analista, Alessandra/auditor) e nas três larguras (1440, 1024, 390).

## Antes de ler a lista

**O processo da API está velho.** O uvicorn de `localhost:8000` subiu às 01:01 e não tem
`--reload`. `src/norma/aplicacao/revisar.py` foi alterado às 07:02 e o processo não enxergou a
mudança. Subi uma segunda instância do código atual (porta 8011, já encerrada) para separar o
que é defeito vivo do que é só servidor velho. Onde a diferença importa, está marcado.

**Antes da demo: reiniciar a API.** Sem reinício, a tela de revisão mostra "Documento 79 de 48".

Outra agente estava editando `frontend/src/telas/TelaFila.tsx` e `src/norma/aplicacao/revisar.py`
durante a sessão (duas edições saíram entre 07:02 e 07:03, enquanto eu testava). Por isso só
mexi num arquivo que ninguém estava tocando. O resto está aqui descrito, não corrigido.

---

## O que eu corrigi

### 1. O balão da Dona Norma engolia o clique dos campos da Admin

- **O que fiz**: abri `#admin` em 1440×900, abri a seção Custos, cliquei na Dona Norma para
  ela falar e tentei clicar no campo "Minutos por documento".
- **O que esperava**: o clique chegar no campo.
- **O que acontecia**: `document.elementFromPoint` no centro do campo devolvia `.dn-balao`. O
  balão fica por cima dos campos Custos e, com `.dn-palco > * { pointer-events: auto }`,
  recebia o clique no lugar deles. Em Modo Demonstração o balão é permanente, então os dois
  campos ficavam inclicáveis o tempo todo.
- **Gravidade**: atrapalha.
- **Arquivo**: `frontend/src/estilo/painel.css` — acrescentei `pointer-events: none` em
  `.dn-balao`. O balão é lido, nunca clicado; só o botão da Norma é interativo.
- **Conferido depois**: com o balão aberto, o `elementFromPoint` passou a devolver o `INPUT`.

Nada mais foi alterado. Nenhum commit.

---

## O que ficou

### 2. `GET /semanas` devolve lista vazia, e o seletor de semana só oferece a atual

- **O que fiz**: `curl localhost:8000/semanas` e olhei o seletor "Semana" no painel.
- **O que esperava**: as duas semanas ingeridas (48 e 49).
- **O que aconteceu**: `[]`. O seletor só tem "Semana atual (49)". A semana 48 existe, tem 300
  documentos auditáveis e plano válido — só dá para chegar nela digitando `#plano/48` na barra
  de endereço.
- **Causa**: `listar_semanas()` conta a tabela `predicao`, que tem 0 linhas desde que a IA passou
  a escrever no banco dela. Quem sabe as semanas é `fct_documento_semana` (via
  `documentos.semanas_ingeridas()`, que `/semanas/atual` já usa).
- **Gravidade**: impede a demonstração, se a história incluir comparar duas semanas.
- **Arquivo**: `src/norma/aplicacao/predicoes.py:58`.
- **Por que não corrigi**: `Semana` carrega estratos por tipo e braço; decidir de onde vêm
  (`fct_estrato_semana`? `fct_documento_semana` agrupado?) é escolha de desenho, não conserto.

### 3. Os tetos da política não chegam às taxas condicionais

- **O que fiz**: comparei a tela Admin com a tela Métricas, em Dados reais.
- **O que esperava**: a Taxa de escape mostrar "Teto 5,0%" e a Taxa de recusa indevida "Teto
  10,0%" — que é o que está gravado em `/config` (`teto_escape: 0.05`,
  `teto_recusa_indevida: 0.1`) e editável na Admin.
- **O que aconteceu**: as três taxas dizem **"Sem teto definido na política."**. A API manda
  `meta: null` e `status: null` nas três.
- **Prova de que é a API**: em **Modo Demonstração** a mesma tela mostra "Teto 10,0%" e a pílula
  ATENÇÃO, porque a fixture traz `meta`. Dados reais perde o teto; dado inventado tem.
- **Gravidade**: erro silencioso, atrapalha. A tela afirma que não há limite onde há.
- **Arquivo**: `src/norma/aplicacao/metricas.py` (quem monta `escape`, `descoberta_falsa`,
  `recusa_indevida`).

### 4. O selo diz "Semana medida" quando só a fatia de uma pessoa fechou

- **O que fiz**: como Cecilia, fechei as 48 revisões da fatia dela na semana 48 (Ezequiel segue
  com 47 pendentes). Abri `#plano/48` e depois `#metricas/48`.
- **O que esperava**: um selo sobre a fatia dela, do tipo "sua fatia está completa".
- **O que aconteceu**:
  - Plano/Fila: `◉ SEMANA 48 MEDIDA · 48 de 48 · 2,38 h`
  - Métricas, mesma semana: `AMOSTRA REVISADA · ATENÇÃO · 50,5% · n = 48 de 95`
- A semana não está medida: faltam 47 documentos. Duas telas do mesmo painel afirmam coisas
  opostas sobre a mesma semana.
- **Gravidade**: erro silencioso, impede a demonstração. É exatamente o número que o produto
  vende.
- **Arquivo**: `frontend/src/telas/TelaFila.tsx` (`completa`) e
  `frontend/src/componentes/SeloDaSemana.tsx`.

### 5. As horas na tela do analista são as da semana inteira, ou zero

Três lugares, a mesma origem (`horasDaAmostra`):

- Em `#fila` (aba "Minha fila" do analista) a prop não é passada e vale `0`. A Dona Norma diz
  "Você tem 47 documentos e **0,00 h** de trabalho" e o selo mostra "47 de 47 · **0,00 h**".
  `GET /semanas/49/meu-trabalho?responsavel=ezequiel` devolve `horas_feitas: 1.175`.
- Em `#plano` o valor passado é `plano.horas_amostra`, que é a hora da **semana** (2,38 h), não
  da fatia. O selo de Cecilia mostra "48 de 48 · 2,38 h" para 1,20 h de trabalho dela.
- **O que esperava**: a hora da pessoa, que o endpoint `meu-trabalho` já devolve e o componente
  já busca.
- **Gravidade**: erro silencioso, atrapalha.
- **Arquivo**: `frontend/src/telas/TelaFila.tsx:35,131` e `frontend/src/App.tsx:162`.

### 6. Ela não fala sozinha nos marcos (80% e 100%)

- **O que fiz**: deixei a fatia de Cecilia em 39 de 48 (81,3%) e recarreguei `#plano/48`. Depois
  fechei as 48 e recarreguei de novo. Esperei 7 s em cada caso.
- **O que esperava**: "Faltam 9. Os últimos 9 compram 1,0% de margem." e "Acabou. A semana 48
  está medida."
- **O que aconteceu**: ela só disse a saudação — "Oi, Cecilia. Semana 48: 48 sorteados, 39 já
  revisados." A fala do marco **existe** e está certa: clicando nela duas vezes aparece "Faltam
  9. Os últimos 9 compram 1,0% de margem.". O palco só oferece `falas[0]` por conta própria, e a
  saudação ganha da lista de marcos.
- **Gravidade**: atrapalha. É o momento da demo em que ela deveria falar.
- **Arquivo**: `frontend/src/dominio/fala.ts` (ordem de `falasDoEstado`) e
  `frontend/src/componentes/PalcoDaNorma.tsx`.

### 7. "Sortear lote" numa semana já sorteada não diz nada

- **O que fiz**: em `#plano/48`, com o lote já sorteado, cliquei em "Sortear lote".
- **O que esperava**: uma frase dizendo que a semana já foi sorteada.
- **O que aconteceu**: nada na tela. A API respondeu `400 {"erro":"EntradaInvalida","detalhe":"a
  semana 48 ja foi sorteada"}` e a tela ignorou. O dado está protegido (o lote não foi refeito e
  as revisões continuaram lá — isso passou), mas o usuário fica sem resposta.
- **Gravidade**: atrapalha; ao vivo, com o botão na mão, é pior.
- **Arquivo**: `frontend/src/telas/TelaPlano.tsx` — `sortear.isError` não é renderizado em lugar
  nenhum (só `sortear.data`).

### 8. Qualquer falha ao carregar o plano vira "não tem documentos auditáveis"

- **O que fiz**: abri `#plano/12` (semana inexistente).
- **O que esperava**: a tela de "não existe" (que de fato aparece, e com instrução — isso passou).
- **O que incomoda**: a mensagem é montada assim:
  `A semana 12 não tem documentos auditáveis sob a política vigente. ${plano.error.message}`.
  Duas coisas:
  1. o texto sai duplicado e com o segundo pedaço sem acento, direto do backend — "A semana 12
     não tem documentos auditáveis sob a política vigente. a semana 12 nao tem documentos
     auditaveis";
  2. **qualquer** erro cai nesse texto. Se a API estiver fora do ar ou devolver 500, a tela
     afirma que a semana não tem documentos auditáveis. É o caso dos dois vazios ao contrário:
     "não deu para carregar" virando "não existe".
- **Gravidade**: o texto duplicado é cosmético; a mensagem errada em falha de rede atrapalha.
- **Arquivo**: `frontend/src/telas/TelaPlano.tsx:30`.
- **Por que não corrigi**: separar os dois casos é decisão (olhar o status do `ErroDaApi`?
  distinguir 400 de 5xx?), não troca de rótulo.

### 9. A pílula da revelação mostra "Dentro da meta" para um documento só

- **O que fiz**: respondi um documento e li a revelação.
- **O que esperava**: "Concordou com a revisão" — que é exatamente o texto que
  `RevelacaoIA` passa em `titulo`.
- **O que aconteceu**: o texto visível é "Dentro da meta" (vem de `palavraDoEstado(estado)`); o
  "Concordou com a revisão" fica só no `title`/`aria-label`. Quando a IA discorda, a pílula diz
  "Alerta". Falar de meta na conferência de um documento único mistura dois níveis.
- **Gravidade**: cosmético, mas é a tela que a demo mostra de perto.
- **Arquivo**: `frontend/src/componentes/Pilula.tsx` + `componentes/RevelacaoIA.tsx`.
- **Por que não corrigi**: `Pilula` é compartilhada e outros pontos passam `titulo` como
  complemento; trocar o texto visível por `titulo` muda o comportamento dos outros.

### 10. Acessibilidade: o foco some depois de cada "Registrar"

- **O que fiz**: fiz uma revisão inteira só com teclado (Tab → setas → Espaço → Tab → Enter).
  Funcionou. Depois conferi onde o foco parou.
- **O que esperava**: o foco no "Próximo documento", ou num container com `tabindex="-1"` que
  anuncie a revelação.
- **O que aconteceu**: `document.activeElement` é o `<body>`, e a revelação não está em região
  viva (`aria-live`/`role=status`). Quem navega por teclado perde a posição e não ouve o
  resultado — 48 vezes seguidas numa fila.
- **Gravidade**: atrapalha.
- **Arquivo**: `frontend/src/telas/TelaFila.tsx` (o `onSuccess` que troca o formulário pela
  revelação).

### 11. A API aceita um revisor respondendo o documento de outro

- **O que fiz**: `POST /revisoes?amostra_id=97&resposta=memo&autor=cecilia`, sendo que a amostra
  97 é da fatia do Ezequiel.
- **O que esperava**: 403/400 — a fatia é pessoal, e é a fatia que garante a dupla revisão.
- **O que aconteceu**: 200, revisão gravada no nome da Cecilia. (Desfiz a linha.)
- **Gravidade**: atrapalha. O painel nunca faz isso, mas a garantia está só na UI.
- **Arquivo**: `src/norma/aplicacao/revisar.py`, `registrar_revisao`.

### 12. Cenários ignora o Modo Demonstração

- **O que fiz**: abri `#cenarios` em Demonstração e em Dados reais e comparei.
- **O que esperava**: números diferentes, ou a tela fora do modo.
- **O que aconteceu**: idênticos nos dois ("Amostra da Dona Norma 2,38 h · 95 docs", "Censo
  7,50 h · 300 docs"), enquanto o aviso permanente diz "Estes números são ilustrativos". A tela
  rotula de ilustrativo um número real.
- **Gravidade**: cosmético, com risco de narrativa.
- **Arquivo**: `frontend/src/telas/TelaCenarios.tsx`.

### 13. O denominador das taxas condicionais muda conforme o quanto foi revisado

- **O que fiz**: comparei `GET /semanas/48/metricas` (20 de 95 revisados na hora) com
  `GET /semanas/49/metricas` (95 de 95).

  | semana | escape | descoberta falsa | recusa indevida |
  |---|---|---|---|
  | 48 (parcial) | n = 13 de **157** | n = 4 de **107** | n = 3 de **107** |
  | 49 (fechada) | n = 53 de **300** | n = 23 de **300** | n = 19 de **300** |

- **O que me incomoda**: as duas semanas têm 300 documentos auditáveis. O "de Y" de uma taxa
  condicional deveria ser a população do braço que condiciona, que não depende de quanto já foi
  revisado — e três taxas condicionadas a braços diferentes não deveriam compartilhar o mesmo
  157/107/300. Não afirmo que a conta está errada: afirmo que o rótulo "n = X de Y" na tela não
  é defensável do jeito que está, porque Y se move.
- **Gravidade**: atrapalha; é número de tela que alguém vai perguntar na demo.
- **Arquivo**: `src/norma/aplicacao/metricas.py`.

### 14. Cosméticos

- **Login**: as três pessoas usam a mesma foto, a da Dona Norma
  (`/norma/serena.png`, alt "Dona Norma, serena"). O Ezequiel aparece com o rosto dela.
  `frontend/src/telas/TelaEntrada.tsx`.
- **Seletor de semana dessincronizado**: abrindo `#plano/48` o cartão diz "Plano da semana 48" e
  o seletor continua em "Semana atual (49)". `frontend/src/App.tsx:194`.
- **Curva da Admin com marcador velho**: tirando os três braços da elegibilidade, o painel mostra
  o vazio certo ("Volte a incluir um braço na elegibilidade") mas o gráfico segue com o marcador
  do último plano válido ("120 · ± 4,2%").
- **"A política em vigor"**: com margem alvo 10% a frase diz "margem ± 7,3%" — que é a margem
  alcançada, não a da política. Misturar alvo e alcançado na frase que descreve a política
  confunde.
- **"sorteados" na fala da Norma é a fatia, não a semana**: em `#plano` da semana 49 ela diz
  "Semana 49: 300 auditáveis, **48** sorteados, 48 já revisados", enquanto o cartão ao lado
  mostra "Amostra da semana **95**". O 48 é a fatia da Cecilia. `frontend/src/dominio/fala.ts`.
- **Todos os tipos em ATENÇÃO**: na semana 49 os seis tipos saem com `status: "atencao"`,
  inclusive Memorando a 94,4% com meta de 90%. O intervalo cruza a meta, então é coerente com o
  desenho, mas um tipo acima da meta marcado "ATENÇÃO" ao lado do cartão "TIPOS EM ALERTA 0" vai
  gerar pergunta na demo.

### 15. Só servidor velho (já corrigido no código, falta reiniciar)

- **"DOCUMENTO 79 DE 48"**. Com a fatia da Cecilia em 39 de 48, a tela mostrava "Documento 79 de
  48"; a barra de progresso e o contador já diziam 39 de 48 corretamente. O `posicao` do
  `/fila` do processo em pé é a ordem global do sorteio (1, 3, 5, 7…, até 95); o código atual já
  devolve a posição dentro da fatia (conferido na instância 8011: 2, 3, 4). **Reiniciar a API
  resolve.**
- O contador "N de 48 revisados" também estava errado mais cedo na sessão (dizia 2 com 1 revisão
  gravada) e foi corrigido em `TelaFila.tsx` durante a sessão — agora lê de `meu-trabalho`.

---

## O que testei e passou

**Sessão**

- Entrar como as três pessoas pela lista. Recarregar a página mantém a sessão
  (`localStorage: dona-norma.pessoa`).
- "Sair" limpa o `localStorage` e volta para o login.
- Sair com `#metricas` na URL e entrar como Ezequiel: cai em `#fila`, não em métricas.
- Entrar só pelo teclado (Tab → Enter), com anel de foco visível.

**Revisão às cegas**

- `GET /fila` devolve só `amostra_id`, `doc_id`, `url_imagem`, `posicao`, `total`. Varri o HTML
  da página antes de responder procurando `confianca`, `decisao`, `previsto`, `saida`,
  `aceito_auto`: nada. Nenhum campo da IA chega antes da resposta.
- Depois do POST, a revelação aparece com saída da IA, decisão, confiança, previsão sombra e
  versões.
- Repetir a mesma revisão: `409 {"erro":"JaRevisado"}`, sem duplicar linha no banco.
- `amostra_id` inexistente: `404 NaoEncontrado`. Tipo fora da lista: `400 EntradaInvalida`.
- "Pular" avança para o próximo documento (num primeiro teste pareceu travado, mas era o
  hot-reload do Vite reiniciando o estado no meio do clique; com a página estável, funciona).
- Fazer a revisão inteira pelo teclado: Tab, setas no grupo de tipo, Espaço no veredito, Enter
  em Registrar.

**A fila é pessoal**

- Semana 48: Cecilia 48 itens, Ezequiel 47, interseção **0**. Alessandra (auditor) recebe 0.
  Um responsável inexistente recebe lista vazia, não erro.
- `total` na fila bate com `atribuidos` de `meu-trabalho` para cada pessoa.
- "Meu trabalho" do Ezequiel mostra 47 de 47 e 1,18 h — os números da pessoa, corretos.

**Permissão por papel**

- Ezequiel em `#admin` → `#fila`. Abas visíveis: só "Minha fila" e "Meu trabalho".
- Alessandra em `#admin`, `#plano`, `#fila`, `#trabalho` e `#inexistente` → todos caem em
  `#metricas`. Abas: só Métricas e Cenários. Nenhuma tela quebrada, nenhuma Admin exposta.

**Admin**

- Margem alvo 0,05 → 0,1: amostra 95 → 53, margem ± 5,0% → ± 7,3%, horas 2,38 → 1,33, com o
  "antes/depois" em cada placa.
- Troca de modo (margem → percentual) revela os campos de taxa por tipo.
- Taxa por tipo 0,1 → 0,4 em todos: amostra 53 → 120, margem ± 4,2%, horas 3,00 h.
- Tudo grava por conta própria (`PUT /config`) e sobrevive ao recarregar: a margem 0,1 continuou
  lá, e `/config` confirmou.
- Tirando os três braços da elegibilidade a tela explica o que fazer, não quebra.
- Devolvi a política original no fim da sessão (margem, modo, taxas, tetos, custos conferidos
  contra o `GET /config` do começo).

**Semana sem dado**

- `#plano/12`: "Este recorte não existe nesta semana" + explicação, nas duas regiões (plano e
  fila). Não virou "sem dado no período".
- `#plano/48` antes do sorteio: "A semana 48 ainda não foi sorteada, então não existe fila" —
  diferente da mensagem de semana inexistente. Os dois vazios estão separados aqui.
- `#plano/abc` cai na semana atual sem quebrar.
- API: semana 0, -1 e 999999 devolvem `400 EntradaInvalida` com mensagem; `abc` e `1e9` devolvem
  422 do Pydantic.

**Modo Demonstração**

- Liga pelo seletor e os números mudam de verdade (pior tipo passa de Formulário 77,8% para
  Carta 72,0% ALERTA).
- O aviso "Estes números são ilustrativos" fica no balão permanente: sobrevive a clique na
  Norma, sobrevive a troca de aba (Métricas → Cenários), e some ao voltar para Dados reais.
  (Efeito colateral: em Demonstração ela só tem essa fala, então clicar nela repete a mesma
  frase.)

**Dona Norma**

- Clicar faz falar, e cicla entre as falas da tela.
- A boca anima: amostrando o `src` de 200 em 200 ms, ela alterna contente/atenta/satisfeita por
  ~1,6 s e volta para `serena.png`, onde fica. Não fica falando os 6 s da frase.
- Em repouso ela está sorrindo (`serena.png` é boca fechada sorrindo). O quadro de biquinho
  (`atenta.png`) só é alcançável pelo ciclo de fala: a revelação de discordância e o estado de
  erro pedem "atenta" mas renderizam `serena`, porque `repouso()` segura.
- Ela fala ao trocar de aba (conferido Métricas → Cenários).
- Depois da correção do item 1, não cobre o clique de nenhum controle em nenhuma das três
  larguras.

**Números da tela contra a API** (semana 49, `GET /semanas/49/metricas` e `/matriz`)

- Precisão por tipo: Formulário 77,8% [57,3–90,1] n=18, Nota fiscal 92,9%, Carta 90,9%,
  Memorando 94,4%, Currículo 94,1%, Orçamento 82,4% — todos batem com o JSON.
- Pior tipo e cobertura (95 de 95) batem.
- Matriz: célula ponderada 40,86 → "41" com "n=13" cru; 3,14 → "3" com "n=1". Confere.
- "A diagonal é concordância: 88,4% das 95 revisões": diagonal crua 13+14+10+17+16+14 = 84;
  84/95 = 88,4%. Confere.
- A lista "as confusões desta semana" lê a matriz na direção certa (linha = IA disse, coluna =
  revisão encontrou): `cruas[1][0] = 3` aparece como "3 Formulário → era Nota fiscal".
- Plano da semana 49: as seis linhas (população, amostra, peso, FPC, horas) e o total batem com
  `/semanas/49/plano`.
- Semana parcialmente revisada (48, com 20 de 95): a tela mostra só os três tipos com dado,
  marca a cobertura 21,1% como ALERTA e não inventa linha vazia.

**Proteção de dado**

- Sortear um lote numa semana já sorteada: `400`, o lote não é refeito e as 20 revisões
  continuaram intactas (conferido no banco).

**Larguras**

- 1440, 1024 e 390, nas quatro telas da gestora e na fila do analista: **nenhum scroll
  horizontal de página** (`scrollWidth == clientWidth` em todas).
- Em 390 as tabelas (592 px no Plano, 480 px nas Métricas) ficam dentro de `.sen-rolagem` com
  `overflow-x: auto` — rolam na própria caixa, não furam o container.
- Nenhum elemento de `main` ultrapassando a viewport fora dessas caixas de rolagem.

---

## O estado em que deixei a máquina

- **API**: só a original na 8000 (a instância de teste na 8011 foi encerrada). **Ela continua
  velha — reinicie antes da demo.**
- **Política**: devolvida ao original (modo margem, margem 0,05, taxas 0,1, piso 30, teto 140,
  tetos de escape 0,05 e recusa 0,1).
- **Banco**: a semana 48 foi sorteada (lote 2) e a fatia da Cecilia foi revisada inteira — 48 de
  95, com o tipo verdadeiro do `data/manifesto.json`. A fatia do Ezequiel segue intacta, com 47
  documentos. Dá uma semana meio feita, útil para demonstrar a fila; se preferir a máquina como
  estava:

  ```
  cp /tmp/claude-1001/-home-ceciliacamargo/2b6ea125-11e5-40f7-b56b-1d3aa7b90b6b/scratchpad/demo.db.bak \
     /home/ceciliacamargo/repos/github/sentinela/demo.db
  ```

- **Arquivos**: `QA.md` (este) e uma linha em `frontend/src/estilo/painel.css`. Nenhum commit.
