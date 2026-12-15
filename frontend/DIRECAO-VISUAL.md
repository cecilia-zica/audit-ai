# Direção visual do Sentinela

Este arquivo é direção, não implementação. Ele vale junto com `DESIGN.md` e `src/estilo/tokens.css`,
e não revoga nada dos dois: paleta Softplan, Sora nos três pesos e raio assimétrico continuam como
estão. O que muda é a forma de organizar a tela.

A regra de leitura: cada linha numerada abaixo é conferível olhando a tela ou lendo um arquivo. Se
uma regra só pode ser julgada por gosto, ela não é regra e eu tirei.

---

## 1. Diagnóstico: o que está dando cara de IA

Cada item cita o componente real e a fonte onde o padrão está descrito como tell.

| # | Onde | O tell | Fonte |
| --- | --- | --- | --- |
| D1 | `TelaCenarios.tsx`, `div.sen-grade-3` com três `<Cartao>` iguais | "três cartões idênticos lado a lado, um número grande em cada" é o tell mais citado de interface gerada | [lucadidomenico](https://lucadidomenico.studio/en/blog/ai-generated-ui-6-signs-ai-slop), [booplex](https://booplex.com/blog/what-is-ai-design-slop), [unslop-ui U23](https://github.com/felipebasurto/unslop-ui) |
| D2 | `TelaMetricas.tsx`, segundo `div.sen-grade-3` com três `<Cartao><PlacaDeNumero></Cartao>` | KPI tile repetindo o que a tabela logo abaixo já diz | [dev.to/aranshayan](https://dev.to/aranshayan/stop-the-generic-ai-dashboard-a-checkable-ui-contract-for-data-heavy-interfaces-222n) |
| D3 | `p.sen-lead` no topo de `TelaMetricas`, `TelaPlano`, `TelaCenarios` | botsplaining: parágrafo que explica a tela em vez de a tela se explicar | [unslop-ui U4](https://github.com/felipebasurto/unslop-ui) |
| D4 | `Cartao titulo="Horas por semana · …"` em volta do `<GraficoBarras>`, e `titulo="A matriz de confusão"` | título de gráfico que repete o eixo, e moldura decorativa em volta do gráfico | [unslop-ui U12, U15](https://github.com/felipebasurto/unslop-ui) |
| D5 | `cenarios[].muda`, renderizado em `ul.sen-lista-limpa` | três itens de bullet por cartão, sempre três, sempre do mesmo tamanho | [sailop](https://sailop.com/blog/what-is-ai-slop-7-dimensions-of-generic-design) |
| D6 | `p.sen-apoio` sob a `MatrizDeConfusao` e sob "As taxas condicionais" | instruções de leitura embaixo do gráfico ("a diagonal é concordância", "cada célula tem nome nos dois eixos") | [unslop-ui U13](https://github.com/felipebasurto/unslop-ui) |
| D7 | `.sen-cartao` com `--sen-sombra-1` em tudo, `--assinatura` com sombra 2 | sombra uniforme de baixa opacidade em toda superfície, sem hierarquia | [superdesign](https://superdesign.dev/blog/how-to-make-ai-ui-look-less-generic) |
| D8 | `GraficoBarras`, `rect rx={4}`; `MatrizDeConfusao`, `rect rx={6}` | canto arredondado aplicado indiscriminadamente, inclusive em marca de dado | [superdesign](https://superdesign.dev/blog/how-to-make-ai-ui-look-less-generic) |
| D9 | `PlacaDeNumero` usada 4 vezes em `TelaPlano`, 3 em `TelaMetricas`, 6 em `TelaCenarios` | o mesmo objeto repetido como se fosse layout; nada domina, tudo tem o mesmo peso | [Grafana/Datadog via DESIGN.md](https://designmd.app/library/data-dense-dashboard) |
| D10 | `TelaCenarios`: `GraficoBarras` de horas, depois os três cartões repetindo as mesmas horas | dizer duas vezes: valor no ponto, no eixo e no rótulo | [unslop-ui U14](https://github.com/felipebasurto/unslop-ui) |

O diagnóstico de fundo é um só: a tela tem oito objetos do mesmo tamanho e nenhum que mande. É
exatamente o que separa um painel de observabilidade de verdade de um template, porque num painel
denso a hierarquia vem de tamanho e posição, não de cartão
([Grafana best practices](https://grafana.com/blog/2024/07/03/getting-started-with-grafana-best-practices-to-design-your-first-dashboard/),
[Matt Strom, UI Density](https://mattstromawn.com/writing/ui-density/)).

---

## 2. A direção, em regras conferíveis

### Hierarquia

1. Toda aba tem exatamente **um objeto dominante**, que ocupa no mínimo 60% da largura do conteúdo e
   no mínimo 40% da altura visível. Nenhum outro objeto da aba passa de 40% da largura.
2. O objeto dominante é sempre um gráfico ou uma tabela, nunca uma placa de número e nunca um
   parágrafo.
3. Sombra em dois níveis apenas: `--sen-sombra-1` para superfície de apoio e `--sen-sombra-3` para o
   objeto dominante. `--sen-sombra-2` sai do uso em componente (fica no arquivo, sem consumidor).
4. A forma assimétrica `--sen-forma-marca-m` entra uma vez por aba, no objeto dominante. Em
   `TelaCenarios` isso significa: a fronteira usa, os cartões não existem mais.

### Superfície

5. Cartão branco só quando há mais de um objeto na região. Objeto dominante único desenha direto
   sobre `--sen-cor-fundo-base`, sem `.sen-cartao` em volta (mata D4 e D15 do contrato do dev.to).
6. Raio uniforme é para superfície e controle. **Marca de dado tem canto reto**: `rx={0}` em barra,
   célula de matriz e banda. O único arredondamento permitido em dado é `--sen-raio-barra` (2px) nas
   pontas da barra de intervalo, que já está no `DESIGN.md`.
7. Borda de cartão e régua de tabela usam o mesmo `--sen-cor-borda-sutil` em 1px. Não existe borda
   de 2px decorativa. Os 3px de `--sen-traco-destaque` são só estado de alerta na borda esquerda.

### Número

8. Todo número que é estimativa carrega, imediatamente abaixo, a régua de incerteza (regra 29). Um
   número sem régua na tela significa contagem exata, e isso é verificável olhando.
9. Nenhuma placa de número repete valor que já está no objeto dominante da mesma aba. Se o valor
   está no gráfico, ele não está também numa placa.
10. `tabular-nums` em tudo que é dígito, inclusive dentro de SVG. `GraficoBarras` já faz; a
    `MatrizDeConfusao` e a `CurvaDeMargem` precisam do mesmo.

### Cor

11. Cor de estado só aparece em três lugares: pílula, borda esquerda de linha em alerta, e marcador
    de ponto num gráfico cujo assunto é o estado. Não entra em fundo de cartão, nem em barra, nem
    em célula de matriz.
12. Roxo é a série sob auditoria e a ação primária. Nada mais. Um segundo roxo na tela é erro.
13. A matriz de confusão deixa de usar `--sen-viz-serie-1` roxo fora da diagonal. Fora da diagonal
    é cinza em rampa de opacidade; a diagonal é a única que recebe `--sen-viz-serie-2`. Confusão é
    volume, não estado.

### Movimento

14. Nenhuma transição acima de 180ms, nenhuma animação de contagem de número, nenhum `transition:
    all`. Propriedade nomeada ou nada ([unslop-ui U20](https://github.com/felipebasurto/unslop-ui)).
15. Interação abaixo de 100ms não anima, porque a animação só atrapalha a percepção de simultaneidade
    ([UI Density](https://mattstromawn.com/writing/ui-density/)).

### Ícone

16. Ícone só existe se removê-lo tira informação. Ícone ao lado de rótulo que diz a mesma coisa sai.
17. Um peso só: traço de 1,5px, caixa de 16px, `currentColor`, sem preenchimento, sem duotone dentro
    do produto. Emoji é proibido em qualquer lugar.
18. Os únicos ícones do produto são os seis tipos de documento (regra 31) e as três setas de braço
    (aceito, revisão, recusado). Nada além disso ganha ícone.

---

## 3. A aba Cenários, redesenhada

### O argumento

Três mundos não são três coisas comparáveis item a item. São três pontos numa **fronteira de custo
contra certeza**, e o ponto da aba é que um deles é dominado. Na literatura de Pareto a forma
canônica disso é o plano de dois eixos com a fronteira traçada e as alternativas dominadas em cinza,
e a inclinação da fronteira é o que mostra o retorno decrescente de cada hora a mais
([Pareto fronts](https://pvfarm.substack.com/p/beyond-best-how-pareto-fronts-reveal),
[risk-utility maps](https://arxiv.org/pdf/2510.23500)).

Nós já temos essa curva no código: `CurvaDeMargem` desenha margem contra tamanho da amostra, e
`margemPlanejada` é a função dela. Falta trocar o eixo x de documentos para horas e colocar os três
mundos em cima.

### O objeto: `FronteiraDeCenarios`

Um SVG único, `viewBox="0 0 880 420"`, que substitui o `GraficoBarras`, os três `<Cartao>` e a
tabela "Lado a lado" inteiros.

- **Eixo x: horas humanas por semana.** Linear, de 0 até `horas_censo`. É o preço.
- **Eixo y: margem da medição**, invertido, com 0 no topo. Alto é certo, baixo é incerto. É o que se
  compra. Eixo y recortado em `margem(n=5)`, com o recorte escrito no topo do eixo, como o
  `DESIGN.md` já exige.
- **A curva**: `margemPlanejada` avaliada em cada n de 5 até `n_populacao`, com x = n × horas por
  documento. Traço de 2px em `--sen-viz-serie-1`. É a fronteira: todo ponto possível de política.
- **Faixa cega**: uma coluna hachurada em `--sen-viz-vazio` colada ao eixo y, de x=0 até x=0,15h,
  cobrindo a altura inteira. "Sem auditoria" mora ali, abaixo do eixo, **fora da região mensurável**.
  Esse é o argumento visual: o mundo sem auditoria não está na fronteira, ele não tem coordenada y.
- **Faixa que não cabe**: de `horas_disponiveis_semana` até o fim do eixo, fundo
  `--sen-cor-fundo-afundado`, com uma linha vertical tracejada `--sen-viz-meta` no limite e o rótulo
  `7,5h disponíveis`. O censo cai dentro dessa faixa, e isso se vê sem ler.
- **Os três marcadores**, rotulados direto no desenho, sem legenda
  ([unslop-ui U16](https://github.com/felipebasurto/unslop-ui)):
  - Amostra: círculo de 7px cheio em `--sen-viz-serie-1`, no joelho.
  - Censo: losango de 8px vazado em `--sen-viz-serie-6`, sobre y=0.
  - Sem auditoria: quadrado vazado de 7px na faixa hachurada, na altura da base.
- **O colchete do ganho**: um colchete horizontal entre a abscissa da amostra e a do censo, abaixo
  do eixo, com um rótulo só: `−5,12 h`. É a forma de dumbbell, usada quando o tamanho do vão é o
  assunto ([Domo, dumbbell](https://www.domo.com/learn/charts/dumbbell-plot-chart)).

### O desenho

```
  margem                                                    semana 34 · 1.240 docs
  ┊cego┊
  ┊░░░░┊  0% ┤                                           ░░░░░░░░░░░░░░░░░░░░░░░░
  ┊░░░░┊     │                                           ░░░░░░░░░░░░░░░░░░░░░░◇
  ┊░░░░┊     │                                           ░░░ não cabe na semana ░
  ┊░░░░┊ ±3% ┤                                           ░░░░░░░░░░░░░░░░░ Censo ░
  ┊░░░░┊     │             ╲____                         ░░░░░░░░░░░░░░░░░░░░░░░░
  ┊░░░░┊ ±5% ┤              ●  ‾‾‾‾‾———_____             ░░░░░░░░░░░░░░░░░░░░░░░░
  ┊░░░░┊     │           Amostra            ‾‾‾‾‾‾———____░░░░░░░░░░░░░░░░░░░░░░░░
  ┊░░░░┊     │         ╲                                 ░░░░░░░░░░░░░░░░░░░░░░░░
  ┊░░░░┊±10% ┤          ╲                                ┊                       
  ┊░░░░┊     │ ╲_________╱                               ┊                       
  ┊░░░░┊±20% ┤                                           ┊ 7,5h disponíveis      
  ┊ □  ┊     ├────┬──────┬──────┬──────┬──────┬──────┬───┴──┬──────┬─────────────
  ┊nao ┊     0h  1h    2h  2,38h 3h    4h     5h     6h    7h   7,50h
  ┊mede┊                 └──────────── −5,12 h ───────────────────┘
```

Legenda do que cada coisa diz, e nenhuma delas vira texto na tela:

| Visto na tela | O que significa |
| --- | --- |
| O quadrado está fora do plano | sem auditoria não tem número de qualidade, não é "qualidade zero" |
| O círculo está no cotovelo | a amostra compra quase toda a certeza antes do retorno virar plano |
| O losango está na faixa cinza | o censo custa mais horas do que a semana tem |
| A curva é quase horizontal entre eles | as 5,12h a mais compram 5 pontos de margem |

### Interação, que é onde o "fácil de mexer" entra

- A curva é **arrastável**. Pegar o círculo e arrastar ao longo dela muda n, e os dois números do
  rodapé mudam junto. É o controle da política, não uma ilustração.
- Teclas: seta esquerda e direita movem 1 documento, `Shift` move 10, `Home` vai para o joelho,
  `End` vai para o censo. Alvo de arraste com 36px de área, como o `DESIGN.md` manda.
- Clicar num dos três marcadores ancora o círculo nele. Não abre modal, não troca de aba.
- Enquanto arrasta, só o círculo, o colchete e a linha do rodapé mudam. A curva não se redesenha e o
  eixo não re-escala, porque eixo que pula destrói a comparação.

### O rodapé do objeto, linha única

Uma linha só, de 40px, abaixo do colchete, com três grandezas em `tabular-nums` separadas por ponto
médio, e cada uma com a régua de incerteza embaixo quando for estimativa:

```
312 de 1.240 sorteados  ·  2,38 h  ·  ± 5,0%
▓▓▓▓▓▓▓▓░░░░░░░░░░░░░░░    ▌           ▌▌▌▌▌
```

A primeira régua é a malha da amostra (regra 30). A terceira é a largura do intervalo. Nada mais
desce da tela.

---

## 4. Densidade por aba

A conta: **no máximo 4 objetos acima da dobra** em 1280×800, contando gráfico, tabela, bloco de
controles e barra de progresso. Placa de número não conta como objeto se estiver dentro do rodapé do
dominante. Parágrafo de prosa não é objeto porque não pode existir (regra 22).

| Aba | Objetos acima da dobra | Quem domina |
| --- | --- | --- |
| Plano e revisão | 3: malha da amostra, tabela de estratos, botão de sorteio | a tabela de estratos |
| Fila às cegas | 2: o visor do documento, o formulário de resposta | o visor, com 70% da largura |
| Métricas | 3: gráfico de bandas por tipo, tabela de tipos, matriz | o gráfico de bandas |
| Cenários | 1: a fronteira, com seu rodapé | a fronteira, sozinha |
| Meu trabalho | 2: progresso pessoal, lista de documentos | a lista |
| Admin | 4: política vigente, custos, amostragem, perigo | o formulário de amostragem |

Regra que fecha a conta: se um objeto novo precisa entrar numa aba, outro sai ou a aba se divide. A
densidade do Datadog funciona porque quem usa passa horas ali e perde mais tempo rolando do que
varrendo; isso vale para a Fila e para Métricas, não para Cenários, que é uma decisão de uma vez por
semana ([UI Density](https://mattstromawn.com/writing/ui-density/)).

---

## 5. O que entra no lugar de cada texto que sai

| Sai | Entra | Por quê |
| --- | --- | --- |
| `p.sen-lead` de `TelaCenarios` | nada. O eixo y rotulado `margem` e o eixo x rotulado `horas por semana` dizem o assunto | o gráfico é o argumento |
| `p.sen-lead` de `TelaMetricas` ("a semana tem X de Y revisados…") | a malha da amostra no cabeçalho da aba: 1.240 quadradinhos, os revisados preenchidos | contagem vira coisa contável |
| `p.sen-lead` de `TelaPlano` ("a fila abaixo é às cegas") | o cadeado de 16px ao lado do título da fila, e o fundo afundado do visor sem nenhuma cor de estado | a ausência de cor é a prova de que está às cegas |
| `cenarios[].muda` bullets de "Sem auditoria" | a posição do quadrado fora do plano | "não existe número para decidir" é uma coordenada que falta |
| `cenarios[].muda` bullets de "Censo" | a faixa cinza "não cabe na semana" atrás do losango | custo inviável é área, não frase |
| `cenarios[].muda` bullets de "Amostra" | o cotovelo da curva e o colchete `−5,12 h` | economia é um vão medido |
| `PlacaDeNumero nome="Qualidade medida" valor="não"` | o marcador fora da região mensurável | um "não" num campo de número é um estado vazio disfarçado |
| `Cartao titulo="A matriz de confusão"` + parágrafo abaixo | a matriz sem cartão, com os eixos já rotulados `IA DISSE` e `REVISÃO ENCONTROU` e os seis ícones de tipo nos dois eixos | o título repete o eixo |
| `p.sen-apoio` "a diagonal é concordância: X de Y" | a diagonal com borda de 2px e, à direita da matriz, uma barra vertical de concordância na mesma altura da matriz | proporção é comprimento |
| `p.sen-apoio` das taxas condicionais ("condicionais ao ponto de operação…") | uma tarja de 24px no topo do bloco com `aceite ≥ 0,90 · recusa < 0,60` em etiqueta caixa alta | a condição é um cabeçalho de contexto, não uma nota |
| `nota` de `PlacaDeNumero` com explicação de método | o `title` e o `aria-label`, que o `DESIGN.md` já exige | a explicação fica disponível sem ocupar a tela |
| `GraficoBarras` de horas em `TelaCenarios` | o eixo x da fronteira | a mesma grandeza, desenhada uma vez |
| `descricao` passada ao SVG como texto visível | continua, mas só em `aria-label` | acessibilidade sim, instrução de leitura não |

Regra geral que fecha a seção:

19. Nenhum parágrafo de mais de uma linha dentro de `.sen-cartao`. Se precisa de dois períodos para
    explicar o objeto, o objeto está errado.
20. Nenhuma frase que comece explicando o que a tela faz.
21. Número no texto corrido é proibido. Número mora em placa, célula, eixo ou rótulo de marcador.
22. `.sen-lead` sai do `painel.css` e de todas as telas. O estado vazio continua com texto, e com os
    dois textos distintos que o `DESIGN.md` já define: "não existe" nunca vira "sem dado".

---

## 6. Proibido neste projeto

Com o porquê, e sem contradizer o `DESIGN.md`.

23. **Três (ou quatro) cartões iguais em `auto-fit`**. `.sen-grade-3` sai do CSS. Quando houver três
    coisas comparáveis, elas vão num objeto só, com eixo compartilhado (small multiples ou fronteira),
    porque painel repetido com escala comum é o que permite comparar
    ([Tufte, small multiples](https://skills.lc/jpoindexter/tufte-skills/jpoindexter-tufte-skills-skills-tufte-small-multiples-skill-md)).
24. **Tabela "Lado a lado" que repete o gráfico de cima**. Uma grandeza aparece uma vez por tela.
25. **Gradiente de qualquer tipo**, inclusive roxo para roxo. O `DESIGN.md` já proíbe gradiente sobre
    o roxo; aqui a proibição vale para toda a tela.
26. **Sombra colorida, brilho, blur de fundo, vidro**. Elevação é `--sen-sombra-1` ou `--sen-sombra-3`.
27. **Cor de estado em superfície grande**. A lavagem `-tenue` só preenche pílula e linha de tabela.
    Cartão inteiro em laranja é proibido.
28. **Raio assimétrico em mais de um elemento por região, em linha de tabela, pílula, campo, célula
    de matriz ou marca de gráfico**. Já está no `DESIGN.md` e continua valendo literalmente.
29. **Fonte que não seja Sora.** Nada de mono "para dar cara de terminal". A densidade do Bloomberg
    vem de quantidade de dado por pixel, não de monoespaçada; `tabular-nums` já resolve alinhamento.
30. **ExtraLight abaixo de 24px**, incluindo dentro de SVG. A `CurvaDeMargem` e a `MatrizDeConfusao`
    escrevem com `fontSize` de 11 a 14: peso regular ali, sempre.
31. **Textura atrás de tabela, gráfico, número ou célula.** O Brandbook da Softplan proíbe grafismo
    atrás de conteúdo e o `DESIGN.md` repete. Textura só onde a regra 35 permite.
32. **Ícone decorativo ao lado de rótulo**, badge "novo", ponto pulsante, seta depois de link, string
    de status encadeada ([unslop-ui U1, U9, U10, U21, U6](https://github.com/felipebasurto/unslop-ui)).
33. **Emoji em qualquer lugar do produto.**
34. **Skeleton piscante.** Carregando é bloco cinza de altura fixa, como o `DESIGN.md` define.
35. **Qualquer pista da resposta da IA na fila às cegas**, incluindo ícone de tipo no item da fila
    antes do registro. O ícone de tipo é a maior tentação nova que esta direção cria, e ele entra na
    fila só na variante `revelada`.

---

## 7. Três movimentos de assinatura

Baratos, derivados do assunto, e nenhum deles existe em template de SaaS.

### 7.1 A malha da amostra

Uma grade de `n_populacao` quadradinhos de 4px com 1px de vão, em ordem de tipo de documento. Os
sorteados ficam preenchidos em `--sen-viz-serie-1`; os revisados ganham o quadrado cheio e os
pendentes ficam com o contorno; os não sorteados ficam em `--sen-cor-borda-sutil`.

É um icon array, e a literatura de comunicação de risco mostra que enquadrar em frequência natural é
o que faz leigo entender proporção, porque ele conta em vez de estimar área
([icon arrays, Galesic/Gigerenzer](https://www.ncbi.nlm.nih.gov/pmc/articles/PMC2576054/),
[unit charts](https://www.storytellingwithdata.com/blog/what-is-a-unit-chart)). É a mesma família de
raciocínio do quantile dotplot do grupo do Matthew Kay, que troca densidade por contagem
([Kay et al.](https://users.eecs.northwestern.edu/~jhullman/busUncertaintyVis.pdf)).

Onde aparece: cabeçalho da aba Métricas, rodapé da fronteira, progresso da fila, e em 2px de lado na
lateral como marca viva da semana. Custo: um `<svg>` com um `<rect>` por documento, ou uma CSS grid.

Por que é dela e não de qualquer um: o produto é uma amostra sorteada de uma população finita com
semente comprometida. A malha é literalmente o lote.

### 7.2 Os seis tipos de documento como uma família de ícones

Seis ícones de 16px, traço 1,5px, todos com **o mesmo retângulo externo de proporção de página**
(10×13), diferindo só por uma marca interna:

| Tipo | Marca interna |
| --- | --- |
| Nota fiscal | três linhas curtas à esquerda e uma linha grossa de total embaixo, à direita |
| Formulário | duas caixas vazias empilhadas |
| Carta | uma linha de saudação em cima e uma rubrica curva embaixo |
| Memorando | tarja cheia no topo, ocupando toda a largura |
| Currículo | coluna estreita à esquerda com um ponto no alto |
| Orçamento | três linhas com valores alinhados à direita e uma régua vertical separando |

Teste da regra 16: tirando o ícone, os eixos da `MatrizDeConfusao` exigem ler seis rótulos duas
vezes para achar uma célula. Com ele, a célula se acha pela silhueta. O ícone carrega informação,
então fica.

Onde aparece: primeira coluna da `TabelaEstratos` e da tabela de tipos, nos dois eixos da matriz, no
`GraficoBanda` ao lado de cada rótulo, e na fila **só depois do registro** (regra 35).

Por que é dela: nenhum painel genérico tem seis tipos de documento; este tem, e são sempre os mesmos
seis, em ordem alfabética fixa.

### 7.3 A régua de incerteza debaixo de todo número

Abaixo de cada número que é estimativa, uma régua de 2px de altura e domínio fixo de 120px, com a
banda do intervalo desenhada no comprimento real e o ponto como traço de 2px. Mesma escala em toda a
tela, então as réguas se comparam entre si de relance.

Isso é o `BarraIntervalo` promovido a regra universal: a incerteza deixa de ser uma coluna da tabela
e vira o material de que todo número é feito. Gráfico de intervalo é mais expressivo que ponto
isolado e as pessoas entendem melhor a incerteza quando ela tem forma
([Padilla, Kay, Hullman](https://friendly.github.io/6135/papers/Uncertainty_Visualization_Padilla_Kay_Hullman_2020.pdf)).

Efeito colateral que eu quero: um número sem régua fica visivelmente nu. Isso transforma a regra do
`DESIGN.md` ("ponto sem intervalo não entra em tela") em algo que se fiscaliza olhando.

---

## 8. Textura e ícone, as duas travas

36. **Textura só em três lugares**: o fundo de `.sen-moldura` (a moldura escura externa), a
    `TelaEntrada`, e a tarja do `.sen-cabecalho`. Em nenhum outro.
37. **Receita**: grão branco de ruído fino, tile de 180×180 gerado uma vez em SVG `feTurbulence`,
    `background-repeat` e `background-size: 180px`. Opacidade 0,03 no tema claro e 0,06 no escuro,
    com `mix-blend-mode: soft-light` no escuro, porque `overlay` sobre quase preto vira lama
    ([grain em dark mode](https://codefronts.com/design-styles/css-grain-texture/grain-opacity-and-mix-blend-mode-scale/)).
38. **Nunca acima de 0,08.** Acima disso o grão aparece antes do dado, e o critério é esse: se a
    pessoa percebe o efeito antes de perceber o número, está alto demais.
39. A textura fica em `::before` com `pointer-events: none` e `aria-hidden`, nunca em `background` de
    elemento que contenha texto, e nunca dentro de `.sen-cartao`.
40. O grafismo de linha da forma proprietária continua como o `DESIGN.md` define: cabeçalho e rodapé,
    nunca atrás de conteúdo.

---

## 9. Ordem de aplicação

Para quem for implementar, na ordem que não quebra nada no meio:

1. Remover `.sen-lead` das telas e do CSS, e as listas `muda`.
2. Construir `FronteiraDeCenarios` e trocar o corpo inteiro de `TelaCenarios` por ele.
3. Remover `.sen-grade-3` do CSS e os blocos que a usam em `TelaMetricas`.
4. Criar os seis ícones e plugá-los em tabela, matriz e gráfico de bandas.
5. Promover `BarraIntervalo` a régua universal sob `PlacaDeNumero`.
6. Criar a malha da amostra e usá-la nos três lugares.
7. Aplicar as regras de superfície: sombra em dois níveis, `rx=0` em marca de dado, cartão só quando
   há mais de um objeto.
8. Textura por último, porque é a única coisa aqui que não é informação.
