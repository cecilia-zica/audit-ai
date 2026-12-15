# Design do Sentinela

Guia visual do painel. A fonte é o Brandbook Softplan de outubro de 2025. Os tokens ficam em
`src/estilo/tokens.css` e são a única forma de consumir cor, tipo, espaço e raio. Componente
que escreve hex na mão está errado, mesmo que o hex seja o certo.

O Sentinela audita uma IA de documentos. A tela existe para alguém decidir se confia no número,
então o visual trabalha a favor da leitura: fundo neutro, números alinhados por dígito, cor só
onde ela significa alguma coisa.

## 1. Paleta por papel

A identidade da Softplan é sóbria, dominada por cinzas, com o roxo aplicado pontualmente em
pontos de destaque. O painel segue isso ao pé da letra: o roxo é o acento, não o tema.

### Superfície e texto

| Papel | Token | Claro | Escuro |
| --- | --- | --- | --- |
| Fundo da página | `--sen-cor-fundo-base` | `#F1F2F7` Cinza 20 | `#181A27` Cinza 100 |
| Cartão, tabela, painel | `--sen-cor-fundo-superficie` | `#FFFFFF` | `#1F2233` |
| Diálogo, popover | `--sen-cor-fundo-elevado` | `#FFFFFF` + sombra | `#2B2F47` Cinza 80 |
| Zebra de tabela, poço do preview | `--sen-cor-fundo-afundado` | `#F1F2F7` | `#181A27` |
| Régua de tabela, contorno de cartão | `--sen-cor-borda-sutil` | `#DCDEEA` Cinza 40 | `#2B2F47` |
| Campo em repouso | `--sen-cor-borda-media` | `#B5BACB` | `#3C4160` |
| Texto principal | `--sen-cor-texto-forte` | `#181A27` | `#F1F2F7` |
| Texto secundário | `--sen-cor-texto-medio` | `#2B2F47` | `#C2C6D8` |
| Rótulo, legenda, unidade | `--sen-cor-texto-suave` | `#63688A` | `#A6ABC2` |

Os tons `#63688A`, `#B5BACB`, `#3C4160`, `#1F2233`, `#A6ABC2` e `#C2C6D8` são misturas de dois
cinzas da rampa oficial. Eles existem porque seis degraus não cobrem borda de campo e texto
terciário, e nenhum deles inventa matiz nova.

O Cinza 60 `#9196AD` dá 2,93:1 sobre branco, então ele nunca carrega texto no tema claro. Ele
fica como ícone desabilitado e traço decorativo.

### Marca

| Papel | Token | Claro | Escuro |
| --- | --- | --- | --- |
| Preenchimento (botão primário, barra, seleção) | `--sen-cor-marca` | `#5C5CFF` | `#5C5CFF` |
| Texto e link em cima do acento | `--sen-cor-marca-texto` | `#4A4AD6` | `#9D9DFF` |
| Lavagem de fundo (linha selecionada) | `--sen-cor-marca-tenue` | `#F0F0FF` | `#232447` |
| Texto por cima do preenchimento | `--sen-cor-marca-sobre` | `#FFFFFF` | `#FFFFFF` |

O Pantone 2125 C fica intacto no preenchimento. Para texto pequeno em fundo claro ele entrega
4,74:1, que passa raspando, então o token de texto escurece para `#4A4AD6` (6,48:1). No tema
escuro o `#5C5CFF` cai para 3,32:1 contra a superfície e por isso o texto usa `#9D9DFF`.

## 2. Cores de estado: ok, atenção e alerta

O Brandbook não define semântica de estado. Ele define cores proprietárias por vertical, e a
decisão abaixo reaproveita essas cores em vez de trazer uma paleta de fora.

| Estado | Origem | Marca (claro / escuro) | Texto (claro / escuro) |
| --- | --- | --- | --- |
| ok | Turquesa da vertical Justiça | `#04818A` / `#00BEBE` | `#0A6E75` / `#2ED9D9` |
| atenção | Laranja da vertical Infraestrutura e Obras | `#CE5A28` / `#FF7C2F` | `#A8461E` / `#FF9759` |
| alerta | Vermelho fora da paleta | `#B82F36` / `#E4484D` | `#B82F36` / `#FF6B70` |
| informação | Azul da vertical Processos Digitais | `#0059DB` / `#3399FF` | `#0059DB` / `#4DA6FF` |

Por que turquesa e laranja: a referência visual já usava os dois, eles são oficiais, e o par
turquesa contra laranja separa bem também para quem tem deficiência de vermelho e verde, o que
um par verde contra vermelho não faria.

Por que existe um vermelho fora da paleta: alerta no Sentinela significa que o teste unilateral
rejeitou a meta depois do Benjamini-Hochberg, ou seja, suspender encaminhamento automático e
revisar 100% do tipo. Isso precisa de um degrau acima de atenção. O laranja 80 e o vermelho 40
ficam perto demais no escuro se eu usar laranja para os dois, e as outras verticais (amarelo da
Educação, ciano da Saúde, roxo da IA) ou conflitam com a marca ou não leem como severidade. Então
assumo o débito: `#E4484D` entra declarado como `--sen-fora-paleta-vermelho-*`, com o nome dizendo
que ele é exceção, e aparece só em alerta. Se o time de marca definir um vermelho oficial, a troca
é em três linhas do `tokens.css`.

Regra dos três tons por estado: `-marca` para pontos, barras e traços de gráfico, que precisam de
3:1 contra o fundo; `-texto` para rótulo e número, que precisa de 4,5:1; `-tenue` com `-borda` para
a lavagem atrás da pílula. No tema claro a marca usa o tom 80 do Brandbook, no escuro o tom 40. É a
mesma lógica do manual, que já entrega as verticais em duas tonalidades.

Estado nunca aparece só por cor. Pílula de estado sempre leva a palavra escrita, e linha de tabela
em alerta ganha também o traço de 3px na borda esquerda.

## 3. Tipografia

Sora, Google Font, nos três pesos que o Brandbook usa. Fallback para Segoe UI, como o manual manda.

| Estilo | Token de tamanho | Peso | Uso |
| --- | --- | --- | --- |
| Display | `--sen-tipo-display-tam` 32px / 1.15 | ExtraLight 200 | título da tela, uma vez por tela |
| Título 1 | `--sen-tipo-titulo-1-tam` 24px / 1.2 | ExtraLight 200 | abertura de bloco grande |
| Título 2 | `--sen-tipo-titulo-2-tam` 20px / 1.3 | SemiBold 600 | cabeçalho de cartão e de seção |
| Título 3 | `--sen-tipo-titulo-3-tam` 16px / 1.4 | SemiBold 600 | subtítulo dentro do cartão |
| Corpo | `--sen-tipo-corpo-tam` 14px / 1.5 | Regular 400 | texto e célula de tabela |
| Apoio | `--sen-tipo-apoio-tam` 13px / 1.45 | Regular 400 | legenda, nota de rodapé do número |
| Etiqueta | `--sen-tipo-etiqueta-tam` 11px / 1.2 | SemiBold 600, caixa alta, `0.08em` | cabeçalho de coluna, tag, botão |
| Número grande | `--sen-tipo-numero-g-tam` 28px | ExtraLight 200 | placa de número |
| Número médio | `--sen-tipo-numero-m-tam` 18px | Regular 400 | célula em destaque |
| Número pequeno | `--sen-tipo-numero-p-tam` 14px | Regular 400 | corpo da tabela |

Regras:

- ExtraLight só a partir de 24px. Abaixo disso ele some em tela e quebra contraste percebido.
- SemiBold em caixa alta é para botão, tag e cabeçalho de coluna. Nunca para parágrafo.
- Todo número usa `font-variant-numeric: tabular-nums` e alinha à direita. A classe utilitária
  `.sen-numero` já faz as duas coisas.
- Porcentagem com uma casa decimal, sempre a mesma quantidade de casas dentro da mesma coluna.
  O símbolo `%` vem junto do número, no mesmo tamanho, com `--sen-cor-texto-suave`.

## 4. Espaçamento e raio

Escala de 4px: `--sen-esp-1` 2, `-2` 4, `-3` 8, `-4` 12, `-5` 16, `-6` 24, `-7` 32, `-8` 48,
`-9` 64. Tabela densa usa só `-2` e `-3` no padding de célula. Respiro entre blocos é `-6`.
Margem interna de cartão é `-5` no mobile e `-6` daqui para cima.

### A regra do raio assimétrico

A forma proprietária da Softplan é um retângulo com dois cantos arredondados opostos e dois cantos
retos, com arredondamento grande. No painel ela entra assim:

```css
border-radius: var(--sen-forma-marca-m); /* 24px 0 24px 0 */
```

O par arredondado é sempre superior esquerdo e inferior direito, a mesma diagonal do Brandbook.
Tamanhos: `--sen-forma-marca-g` 40px para massa de abertura, `-m` 24px para cartão de destaque,
`-p` 12px para elemento pequeno.

O que fazer:

- No máximo uma forma assimétrica por região da tela. Ela é assinatura, não textura.
- Usar na placa de número de maior peso, no cartão de cenário recomendado, no poço do preview do
  documento e na massa de fundo do cabeçalho.
- Manter o mesmo valor de raio em todos os cantos arredondados da mesma composição, como o manual
  pede no mosaico.

O que não fazer:

- Nunca em linha de tabela, campo de formulário, checkbox, pílula, menu ou qualquer coisa que se
  repita em lista. Vira ruído e atrapalha a varredura dos números.
- Nunca em dois elementos adjacentes, porque as diagonais brigam.
- Nunca inverter a diagonal para "encaixar" num layout.

Fora da forma proprietária vale o arredondamento uniforme de 8 a 20px que o próprio Brandbook
recomenda para sistemas: `--sen-raio-cartao` 16px, `--sen-raio-controle` 10px, `--sen-raio-campo`
10px, `--sen-raio-pilula` 999px.

## 5. Como a marca se comporta na interface

| Faça | Não faça |
| --- | --- |
| Roxo pontual: ação primária, série sob auditoria, linha selecionada | Roxo como cor de fundo de tela ou de cabeçalho inteiro |
| Massa em lavanda (`#DCDEEA`, `#F0F0FF`) para separar regiões sem traço | Gradiente, sombra colorida ou brilho em cima do roxo |
| Linha fina da forma proprietária como grafismo de cabeçalho e rodapé | Grafismo atrás de tabela, gráfico ou texto corrido |
| Assinatura "Vidas transformadas pela tecnologia." no rodapé e na tela de abertura, em ExtraLight | Assinatura repetida dentro do produto ou em caixa alta |
| Ícone preenchido em duotone, roxo com detalhe branco, só em marketing e abertura | Ícone duotone na barra de ferramentas; ali o ícone é de traço, monocromático |
| Logo Softplan só no cabeçalho e no relatório exportado | Logo dentro de cartão, gráfico ou e-mail de fila |

O roxo e o estado nunca competem na mesma peça. Se a linha está em alerta, a seleção dela perde a
lavagem roxa e fica só com a lavagem de alerta.

## 6. Componentes

Anatomia, variantes e estados. Sem código: a arquitetura React é de outro agente.

### 6.1 Pílula de estado

- Anatomia: ponto de 6px na cor `-marca` + palavra em etiqueta (11px, SemiBold, caixa alta) +
  fundo `-tenue` + borda 1px `-borda` + `--sen-raio-pilula` + padding `2px 8px`.
- Variantes: `ok`, `atenção`, `alerta`, `informação`, `neutro` (sem dado ainda).
- Estados: repouso; com foco ganha o anel de foco quando for clicável e levar ao detalhe do teste;
  não tem hover quando é só rótulo.
- Regra: o texto da pílula é a palavra, nunca só a cor. A pílula de `alerta` traz o p ajustado no
  `title` e no `aria-label`, no formato `p ajustado 0,004`.

### 6.2 Placa de número

- Anatomia: etiqueta em caixa alta com o nome do estimando; número grande (28px, ExtraLight,
  tabular) alinhado à direita; abaixo, em apoio 13px, o intervalo no formato `[94,1% a 97,3%]` e
  o denominador (`n = 312 de 1.240`); pílula de estado no canto superior direito.
- Variantes: `destaque` (forma proprietária `-m`, um por tela), `padrão` (`--sen-raio-cartao`),
  `comparada` (ganha segunda linha com o valor da semana anterior e a diferença).
- Estados: carregando (esqueleto cinza, altura fixa, sem número piscando); sem dado; indefinido
  (quando o estimando não existe naquele recorte, mostra travessão e a frase curta do porquê);
  erro de cálculo.
- Regra: a placa nunca mostra só o ponto. Ponto sem intervalo não entra em tela.

### 6.3 Tabela de métricas densa

- Anatomia: cabeçalho fixo em etiqueta caixa alta; linha de 36px; primeira coluna com o tipo do
  documento, alinhada à esquerda; colunas de número alinhadas à direita com tabular; coluna de
  barra de intervalo; coluna de estado; régua horizontal de 1px `--sen-cor-borda-sutil`, sem régua
  vertical; zebra em `--sen-cor-fundo-afundado`.
- Agrupamento: as linhas vêm agrupadas por braço da decisão (aceito automático, revisão humana,
  recusado automático), com um cabeçalho de grupo que nomeia o braço e o estimando daquele grupo.
- Variantes: `por tipo`, `por tipo x braço`, `comparação entre semanas`.
- Estados: linha em alerta recebe traço de 3px na borda esquerda em `--sen-cor-alerta-marca` e
  fundo `--sen-cor-alerta-tenue`; linha selecionada recebe `--sen-cor-marca-tenue`; linha sem
  observação no estrato mostra travessão e a contagem zero, e não some da tabela.
- Ordenação: ao clicar no cabeçalho, a seta fica à direita do rótulo. A ordem padrão é alerta,
  atenção e ok, e dentro de cada bloco o maior volume primeiro.
- Regra: estrato sem observação nunca é apagado nem somado a outro. Ele aparece com a célula vazia
  declarada.

### 6.4 Barra de intervalo de confiança

- Anatomia: trilha horizontal de 4px em `--sen-cor-borda-sutil` cobrindo o domínio da coluna;
  banda do intervalo em `--sen-viz-banda` com borda `--sen-viz-banda-borda` e cantos
  `--sen-raio-barra`; ponto estimado como traço vertical de 2px em `--sen-viz-ponto`; linha da meta
  como traço vertical tracejado em `--sen-viz-meta`.
- Variantes: `em célula` (largura fixa de 120px, sem eixo) e `expandida` (com eixo e rótulos nas
  pontas), usada no detalhe do tipo.
- Estados: banda inteira acima da meta; banda cruzando a meta; banda inteira abaixo da meta; banda
  larga demais para o espaço, que recorta com um chevron na ponta e mantém os valores no texto;
  intervalo indefinido, que mostra a trilha vazia hachurada em `--sen-viz-vazio`.
- Regra: a cor da banda não muda com o estado. Quem comunica estado é a pílula. Se a banda também
  mudasse de cor, a largura dela, que é a informação, perderia a vez.

### 6.5 Fila de revisão às cegas

- Anatomia: cabeçalho com o progresso (`documento 7 de 24`) e o hash da semente; poço do preview do
  documento ocupando a maior parte, em `--sen-cor-fundo-afundado`, com forma proprietária `-m`;
  controles de zoom e rotação na barra abaixo do poço; painel de resposta à direita com a lista de
  tipos; botões `Registrar` (primário) e `Pular`.
- Variantes: `às cegas` (padrão) e `revelada`, que só existe depois do registro.
- Estados: carregando a imagem; imagem indisponível; resposta escolhida sem confirmar; registrando;
  registrada, quando a saída da IA aparece ao lado da resposta humana, com concordância ou
  discordância; já revisada, que devolve 409 e mostra aviso em `informação`.
- Regra dura: na variante `às cegas` a tela não mostra tipo previsto, confiança, braço nem nenhuma
  cor de estado. Nada na interface pode sugerir a resposta da IA antes do registro, incluindo
  ordem da lista de tipos, que é alfabética e fixa.

### 6.6 Cartão de cenário

- Anatomia: título do cenário; par obrigatório de números lado a lado, cada um com seu intervalo,
  no formato "taxa de escape" e "horas humanas"; lista curta do que muda; pílula de estado.
- Variantes: `recomendado` (forma proprietária `-m` e borda `--sen-cor-marca`), `comparado`,
  `inviável` (texto em `--sen-cor-texto-suave`, com o motivo).
- Estados: repouso, hover (sombra 2), selecionado, desabilitado.
- Regra: economia de horas nunca aparece sozinha. Ao lado dela vão os erros que passam naquele
  cenário, pela mesma razão que a meta de um braço isolado é gamificável.

### 6.7 Botão

- Variantes: `primário` (fundo `--sen-cor-marca`, texto branco), `secundário` (contorno
  `--sen-cor-borda-forte`, texto `--sen-cor-texto-forte`), `texto` (só rótulo em
  `--sen-cor-marca-texto`), `perigo` (fundo `--sen-cor-perigo-fundo`, texto branco, 6,00:1 nos dois temas).
- Anatomia: altura 36px, padding `0 16px`, `--sen-raio-controle`, rótulo em etiqueta caixa alta
  SemiBold.
- Estados: repouso, hover (`--sen-cor-marca-forte`), pressionado, foco visível com o anel de foco,
  carregando (rótulo fica e um indicador entra à esquerda, a largura não muda), desabilitado.
- Regra: um primário por região. Ação destrutiva, como suspender encaminhamento automático, usa
  `perigo` e pede confirmação escrita.

### 6.8 Abas de tela

Plano e revisão, Métricas, Cenários. Aba ativa recebe sublinhado de 2px em `--sen-cor-marca` e
texto `--sen-cor-texto-forte`; as inativas ficam em `--sen-cor-texto-suave`. Sem fundo colorido.
A aba com algum tipo em alerta ganha um ponto de 6px em `--sen-cor-alerta-marca` à direita do
rótulo, com texto alternativo dizendo quantos tipos estão em alerta.

### 6.9 Os dois estados vazios

Eles não podem se confundir, e o texto deixa claro qual é qual.

| Situação | O que a tela diz |
| --- | --- |
| O recorte não existe | "Este estrato não existe nesta semana." Mais a razão em uma linha. |
| O recorte existe e não teve observação | "Nenhum documento sorteado neste estrato." Com a contagem `n = 0`. |

Nenhum dos dois vira zero no gráfico nem desaparece da tabela.

## 7. Regra de dataviz

Duas regras valem em qualquer tela, gráfico ou tabela do Sentinela.

**Toda proporção aparece com banda de incerteza.** Ponto estimado sozinho não entra. Isso vale para
tabela, placa de número, gráfico de linha e gráfico de barras. Em barra, a banda é um bigode em
`--sen-viz-banda-borda`; em linha, é uma área em `--sen-viz-banda`. Se não houver intervalo
calculado, a tela mostra a razão e não mostra o ponto.

**Todo número condicional carrega o nome do estimando ao lado.** Precisão é incondicional. Taxa de
escape, taxa de descoberta falsa do encaminhamento e taxa de recusa indevida são condicionais ao
ponto de operação da semana, e o nome completo fica junto do número, não só no cabeçalho da coluna,
porque o número viaja em print e em slide. Junto do grupo condicional vai a linha de contexto
`condicional ao ponto de operação aceite ≥ 0,90, recusa < 0,60`. Chamar qualquer uma das três de
"precisão" é erro de estimando.

Além dessas duas:

- A meta é traço tracejado neutro, nunca uma cor de estado, para não dobrar o sinal da pílula.
- Série sob auditoria é `--sen-viz-serie-1`. As demais séries entram na ordem dos tokens, e nenhuma
  série usa cor de estado.
- Eixo de proporção começa em 0 quando a barra é de comprimento. Em gráfico de intervalo o eixo
  pode recortar, e aí o recorte vem escrito no eixo.
- Texto gerado pelo agente investigador aparece em caixa com `--sen-cor-ia-*` e a etiqueta
  "Gerado por IA". Número dentro desse texto vem das ferramentas, então ele é formatado igual ao
  resto do painel.

## 8. Acessibilidade

Todos os pares abaixo foram medidos nos dois temas. Mínimo adotado: 4,5:1 para texto, 3:1 para
traço e marca de gráfico.

| Par | Claro | Escuro |
| --- | --- | --- |
| texto forte sobre a página | 15,45 | 15,45 |
| texto médio sobre superfície | 13,12 | 9,26 |
| texto suave sobre superfície | 5,42 | 6,91 |
| marca texto sobre superfície | 6,48 | 6,52 |
| branco sobre preenchimento roxo | 4,74 | 4,74 |
| ok texto | 6,00 | 9,02 |
| atenção texto | 5,90 | 7,36 |
| alerta texto | 6,00 | 5,69 |
| informação texto | 6,08 | 5,35 |
| ok marca de gráfico | 4,16 | 6,82 |
| atenção marca de gráfico | 4,10 | 6,12 |
| alerta marca de gráfico | 6,00 | 4,00 |

Os valores de estado sobre a própria lavagem também passam: ok 5,51, atenção 5,41, alerta 5,37 no
claro; 7,93, 6,96 e 5,61 no escuro.

Pontos de atenção que o código precisa respeitar:

- Foco sempre visível, com anel de 2px em `--sen-foco-cor` e deslocamento de 2px. Nunca
  `outline: none` sem substituto.
- Alvo de toque mínimo de 36x36px. A pílula de estado, que é menor, só é clicável se houver um
  alvo maior em volta.
- Estado nunca depende só de cor: palavra, ícone ou traço acompanham.
- `prefers-reduced-motion` já está tratado no `tokens.css`; nenhuma transição passa de 180ms.
- Tabela usa `<th scope>` de verdade, e a barra de intervalo tem texto alternativo no formato
  `estimativa 95,7%, intervalo de 94,1% a 97,3%, meta 95%`.
