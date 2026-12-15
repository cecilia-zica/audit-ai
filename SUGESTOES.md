# Registro de sugestões — Dona Norma

Toda sugestão feita por qualquer agente ou por mim fica aqui, **aplicada ou não**.
Quando uma é recusada, o motivo fica junto. Quando duas se contradizem, a decisão e
quem decidiu ficam junto.

Estado: `aplicada` · `pendente` · `recusada` · `em conflito`

Atualizado em 15/12/2026.

---

## A · Arquitetura e organização

| # | Sugestão | Quem | Estado |
|---|---|---|---|
| A1 | `dominio/retornos.py` com 15 dataclasses de 4 famílias → `plano.py`, `medidas.py`, `revisao.py` | arquiteta | aplicada |
| A2 | `adaptadores/db.py` juntava motor e ORM → `db.py` (39 linhas) + `tabelas.py` | arquiteta | aplicada |
| A3 | `aplicacao/configuracao.py` era persistência pura → virou adaptador | arquiteta | aplicada |
| A4 | SQL cru dentro de `aplicacao/metricas.py` → foi para `adaptadores/documentos.py` | arquiteta | aplicada |
| A5 | `aplicacao/casos.py` (nome vago) → `predicoes.py` | arquiteta | aplicada |
| A6 | Três "ingestão" com três significados → `espelho.py`, `baixar.py`, `jobs/ingerir.py` | arquiteta | aplicada |
| A7 | `PADRAO` servindo a duas ideias → `POLITICA_PADRAO` e `PONTO_PADRAO` | arquiteta | aplicada |
| A8 | `adaptadores/consultas.py` (mecanismo) → `documentos.py` (assunto) | arquiteta | aplicada |
| A9 | `tests/` chapado → `tests/dominio`, `adaptadores`, `api` | arquiteta | aplicada |
| A10 | Apagar `Deriva`, `Cenario`, `LinhaDoRelatorio`, `Relatorio` (zero referências) | arquiteta | aplicada |
| A11 | Apagar `agente/`, `painel/` vazios e o `docker-compose.yml` obsoleto | arquiteta | aplicada |
| A12 | Fundir `AlocacaoDoEstrato` com `LinhaDoPlano` e `PlanoAmostral` com `PlanoDaSemana` | arquiteta | **recusada**: uma é resultado de aritmética, a outra é contrato de API com `braco` e `horas`. Fundir muda a resposta de `GET /plano` — é refatoração, não reorganização. As duas foram postas no mesmo arquivo para a escolha ficar visível |
| A13 | Fundir `ia_auditada/` com `ia_gemini/` num pacote só | arquiteta | **recusada**: a separação é o que prova a tese do produto. Fundir reduziria a fronteira a uma pasta e mexeria no `make dados` dois dias antes da demo |
| A14 | `api.py` virar pacote com `rotas/` | arquiteta | **recusada por ora**: 118 linhas, 8 rotas finas. Camada sem sustento hoje. Revisar se passar de ~15 rotas |
| A15 | Tirar `streamlit` e `plotly` do `pyproject.toml` | arquiteta | **pendente**: tirar regenera o `uv.lock`, que tem índice próprio para o torch. Não é hora |
| A16 | `BRACO_COM_PISO`/`PISO_DO_BRACO` duplicam `RegraDeAmostra` | arquiteta | **pendente**: exige decidir se política depende de fórmula ou o contrário. Decisão de desenho |
| A17 | `stg_app__predicao` assume que `saida`/`decisao` são as grandezas de `origem_decisao` | arquiteta | **pendente**: as tabelas do app estavam vazias quando ela escreveu. Conferir no primeiro sorteio |

---

## B · Backend, estatística e dados

| # | Sugestão | Quem | Estado |
|---|---|---|---|
| B1 | Uma função `estimar()` para as seis métricas, com pares de indicador | arquiteta | aplicada |
| B2 | Bootstrap sai do caminho quente, fica só para validar no Monte Carlo | arquiteta | aplicada |
| B3 | Porta `FonteIA` cortada — uma implementação, zero variação | arquiteta | aplicada |
| B4 | Tabela `tipo_documento` cortada; tipo é texto validado no contrato | arquiteta | aplicada |
| B5 | Tabela `devolutiva` fundida em `predicao` | arquiteta | aplicada |
| B6 | CUSUM escolhido, SPRT e janela móvel viram ADR adiada | arquiteta | **pendente**: nenhum dos três foi implementado |
| B7 | Status `atenção` descritivo no MVP, sem gasto de α | arquiteta | aplicada |
| B8 | MkDocs só na fase 7 | arquiteta | **pendente** |
| B9 | Sessão vira token de ator, não autenticação | arquiteta | **superada**: virou papéis com mock de login |
| B10 | Reimplementar `norm.ppf` e gama incompleta à mão para satisfazer o import-linter | estatística | **recusada**: o contrato estava mal configurado. Corrigi com `allow_indirect_imports` e o módulo voltou a usar scipy, caindo de 950 para 800 linhas |
| B11 | Colapsar estratos singulares em vez de pulá-los | eu | aplicada — era bug: erro padrão saía zero, afirmando certeza absoluta |
| B12 | Variância sobre resíduos **ponderados** | eu | aplicada — era bug de escala: 23 unidades em 6 estratos davam erro padrão 2,5× maior que em 1 estrato |
| B13 | `n = 95` para N=300, estratificado por tipo (6) e não por tipo×braço (18) | estatística | aplicada |
| B14 | Piso de 30 só em `aceito_auto` | estatística | aplicada |
| B15 | Braço vira domínio de análise, não estrato de desenho | estatística | aplicada |
| B16 | Neyman fica para quando houver 10 semanas de histórico | estatística | **pendente** |
| B17 | Não estimar escape por amostra; contar escape confirmado em janela acumulada | estatística | **pendente** — vale discutir: taxa rara é cara de estimar |
| B18 | `criar_esquema` adiciona colunas que faltam | eu | aplicada — o mesmo bug me pegou 3 vezes |
| B19 | `make subir` com dbt obrigatório antes da API | eu | aplicada — achou 2 bugs latentes no primeiro uso |
| B20 | Limiar sai do domínio e vai para `ia_auditada/` | eu | aplicada — o limiar é da IA, não do produto |
| B21 | Fila pessoal por `responsavel`, fatias disjuntas | eu | aplicada |
| B22 | Analista não vê métrica da IA — validade de medição, não privilégio | eu | aplicada |
| B23 | `GET /semanas/{s}/matriz` — matriz de confusão ponderada | eu | aplicada |
| B24 | `GET /semanas/atual` — o painel abre em algo real | eu | aplicada |


### B25 a B31 · Os cinco defeitos que a cobertura de testes encontrou

A agente de testes escreveu 108 testes e achou cinco defeitos reais, cada um com um
teste que falhava. **Os cinco foram corrigidos**, e os testes viraram regressão.

| # | Defeito | Consequência | Correção |
|---|---|---|---|
| B25 | `populacao_dos_estratos` fazia `DISTINCT` sobre o tamanho, então dois estratos do mesmo tamanho viravam um | A taxa de amostra passava de 100% — no fixture da demo dava **600%** | `DISTINCT` passou a ser sobre `(tipo, tamanho)` |
| B26 | `posicao` vinha da ordem global do sorteio, não da fatia da pessoa | Quem tinha 12 documentos via **"documento 24 de 12"** | A posição conta dentro da fatia, somando o que já foi feito |
| B27 | Estrato singular só era colapsado quando havia **dois ou mais**; sobrando um, voltava a ser descartado | Quatro revisões, uma discordante: estimativa 0,43 com **erro padrão 0,0** e p = 0,0 — alerta com certeza absoluta | Um singular sozinho entra no maior grupo cheio |
| B28 | O estrato colapsado usava o `fpc` da **primeira** unidade | Se ela viesse de um estrato censitário, o `fpc` 0 apagava a incerteza real das outras | Passou a usar o **maior** `fpc` do grupo |
| B29 | O modo `percentual` tirava a **média** das taxas e repartia proporcional à população | `invoice: 100%` e o resto `0%` dava 16 para cada um | A taxa é aplicada por tipo; teto e piso continuam valendo sobre o total |
| B30 | `minimo_por_tipo` não era lido em lugar nenhum | Taxa de 1% sobre 20 documentos deixava 1 por estrato | Lido no modo percentual, onde a taxa pode arredondar para zero |
| B31 | `levantar_pelo_piso` estava embutida em `planejar_amostra` | A regra do piso ficaria duplicada ao aplicar no modo percentual | Extraída para o domínio, chamada pelos dois caminhos |

**Recusei uma correção que eu mesma tinha feito**: aplicar `minimo_por_tipo` também nos
modos `margem` e `joelho`. Isso furava o teto que a política pediu e quebrou três testes
que passavam. O mínimo é garantia do modo percentual, onde a taxa de um tipo pequeno
arredonda para zero; nos outros o total vem de uma conta e o piso por estrato não cabe.

### Observações da agente de testes que NÃO viraram defeito

| # | Observação | Estado |
|---|---|---|
| B32 | Campos de política que ninguém lê: `teto_escape`, `teto_recusa_indevida`, `semanas_para_alarme`, `limite_v_cramer`, `custo_hora`, `horas_disponiveis_semana` | **resolvida no K4** — consequência visível: escape, descoberta falsa e recusa indevida chegam na tela com `status=None` enquanto a precisão vem classificada |
| B33 | `errado`, `ia_certa` e `documento_bom` saem todos de `previsto == resposta`. Para recusa indevida é proxy: "a IA acertou o tipo" não é "o documento era bom" | **pendente** — pode ser escolha de desenho, mas o nome promete outra coisa |
| B34 | Política salva por versão **mais nova** faz `ler()` levantar `TypeError`, e `ler()` roda em quase toda requisição | **pendente** — só importa em rollback de deploy |
| B35 | `CLAUDE.md` diz "Estrato = tipo previsto x braço"; o código diz seis estratos, não dezoito, com justificativa | **pendente** — o código está coerente; o documento é que destoa |

---

## C · O painel: cortes de texto (auditoria anti-slop)

Medição: **3.013 caracteres de prosa hoje → 735 depois dos cortes, −76%.**

| # | Sugestão | Estado |
|---|---|---|
| C1 | Cenários: apagar o cartão "Lado a lado" — repete valor por valor os três cartões acima | pendente |
| C2 | Métricas: apagar a coluna "Banda" — o mesmo intervalo aparece 3 vezes na tela | pendente |
| C3 | Admin: Elegibilidade, Custos e Metas viram `<details>` com uma linha de resumo | pendente |
| C4 | Apagar o parágrafo de introdução das 4 abas quando o bloco já tem título | pendente |
| C5 | `TelaPlano`: apagar a nota "A revelação é a resposta do POST /revisoes" — é nota de implementação | pendente |
| C6 | `TelaPlano`: o selo do lote vira "Lote 4821 · semente comprometida ✓" + `<details>` com hash e semente | pendente |
| C7 | `TabelaEstratos` inteira em `<details>`; Peso e FPC só dentro dela | pendente |
| C8 | Migalhas das 4 abas: trocar descrição por estado ("Semana 49 · lote sorteado") | pendente |
| C9 | Métricas: título "Precisão por tipo, pior primeiro" → "Precisão por tipo" | pendente |
| C10 | Métricas: o parágrafo sobre bandas vira legenda dentro do SVG + ícone "?" | pendente |
| C11 | Cenários: os 9 bullets de "O que muda" → só o decisivo de cada, resto em `<details>` | pendente |
| C12 | Admin: notas de grupo viram ícone "?" nos títulos | pendente |
| C13 | Estados vazios longos → uma linha + botão de ação | pendente |
| — | **Não cortar**: nome do estimando junto do número, aviso de condicionalidade, "incondicional", "a taxa nunca é calculada sobre o que ainda não voltou" | regra |

---

## D · O painel: defeitos

| # | Defeito | Quem viu | Estado |
|---|---|---|---|
| D1 | Ponto de alerta na aba Métricas existe no componente e o `App` nunca passa a prop — o único sinal de ambiente está desligado | auditoria | corrigida: `App.tsx:131` passa a prop; a agente do painel resolveu e nao anotou |
| D2 | Conteúdo furando o cartão (Censo). Causa provável: `1fr` onde devia ser `minmax(0,1fr)`, e falta de `min-width:0` em item flex | ela | pendente |
| D3 | Buraco de ~700px na Admin: colapsados em coluna ao lado de um editor alto | ela | pendente |
| D4 | Perfil flutuando no meio da sidebar: falta `height:100dvh` + flex column | ela | pendente |
| D5 | Dona Norma cobrindo o perfil na sidebar | ela | pendente |
| D6 | Matriz destaca a diagonal (o esperado) e apaga os erros (o que interessa) | eu | pendente |
| D7 | Buraco à direita da matriz | ela | pendente |
| D8 | Contagem crua só no `title` — não chega em teclado nem leitor de tela | eu | pendente |
| D9 | Imagem da personagem espremida por `aspect-ratio` errado | ela | corrigida na origem |
| D10 | Frames deslizando 38px entre si, lendo como zoom | eu | corrigida: agora variam 4px |
| D11 | Animação de boca não roda | ela, 3× | pendente |
| D12 | Repouso com biquinho (`atenta`) em vez de sorriso | ela | pendente |
| D13 | Login com sobrecarga textual e sem espaçamento | ela | pendente |

---

## E · O painel: elevação visual

Fonte: `frontend/DIRECAO-VISUAL.md`, 367 linhas, com pesquisa.

| # | Sugestão | Estado |
|---|---|---|
| E1 | **Cenários vira um objeto só**: `FronteiraDeCenarios`, SVG 880×420. x = horas, y = certeza. Censo depois das 7,5 h disponíveis; Amostra no cotovelo; Sem auditoria fora do gráfico, sem coordenada y | pendente |
| E2 | Sombra em dois níveis só: apoio e o cartão que decide | pendente |
| E3 | Raio zero em marca de dado (hoje `rx=4`/`rx=6` em barra) | pendente |
| E4 | Um objeto dominante com 60% da largura por aba; máximo 4 objetos acima da dobra | pendente |
| E5 | Cor de estado só em três lugares | pendente |
| E6 | Assinatura 1: malha da amostra — icon array dos documentos, sorteados preenchidos | pendente |
| E7 | Assinatura 2: seis ícones de tipo, mesmo retângulo de página, variando a marca interna | pendente |
| E8 | Assinatura 3: régua de incerteza universal sob todo número estimado | pendente |
| E9 | Textura: `feTurbulence`, tile 180px, 0,03 claro / 0,06 escuro, `soft-light`, teto 0,08. Só moldura, login e tarja. Nunca em `.sen-cartao` nem atrás de número | pendente |
| E10 | **Ícone de tipo proibido na fila antes do registro** — seria pista da resposta | regra |
| E11 | Lista "as confusões desta semana" ao lado da matriz, ordenada por tamanho | pendente |
| E12 | Barra de horas da amostra contra horas disponíveis | pendente |
| E13 | Curva n × margem na Admin com marcador no ponto atual | pendente |
| E14 | Série temporal da precisão por semana com banda | pendente |
| E15 | Barra de progresso revisados/total na fila | pendente |

---

## F · A personagem

| # | Sugestão | Estado |
|---|---|---|
| F1 | Fixa no canto inferior esquerdo, balão quando tem fato a dizer | pendente |
| F2 | Clicar faz falar | pendente |
| F3 | Trocar de aba faz resumir a aba | pendente |
| F4 | Ciclo de boca 140–190 ms, sorteando entre os três frames abertos | pendente |
| F5 | A boca para antes do balão sumir: 45 ms/caractere, teto 1,8 s | pendente |
| F6 | Repouso sempre `serena` ou `satisfeita` | pendente |
| F7 | Sem zoom ou escala durante a fala | pendente |
| F8 | Pode falar no modo ilustrativo | pendente |
| F9 | Marcos: 1ª revisão, 50%, **80% com a curva do joelho**, discordância, **100% com selo** | pendente |
| F10 | A barra de progresso vira a banda de incerteza ao fechar a fila | pendente |
| F11 | Selo "SEMANA 49 MEDIDA" com o hash da semente, estampando | pendente |
| F12 | Cada marco uma vez por semana e por pessoa, em `localStorage` | pendente |
| F13 | Pasta `frontend/src/norma/` com `falas.ts`, `gatilhos.ts`, visual e README | pendente |
| F14 | **Sem LLM na fala**: template com número interpolado. LLM só no agente investigador, com ferramentas | decidida |

---

## G · Login, papéis e camadas

| # | Sugestão | Estado |
|---|---|---|
| G1 | Mock de login em vez de Google OAuth na demo — offline, zero risco | aplicada (backend) |
| G2 | Botão do Google desabilitado com etiqueta "próximo passo", não botão morto | pendente |
| G3 | Três papéis: analista, gestor, auditor | aplicada |
| G4 | Abas e títulos vindos do backend, nunca decididos no cliente | aplicada (backend) |
| G5 | Aba "Meu trabalho" do analista, sem nada da IA | aplicada (backend) |
| G6 | Perfil fixo no rodapé da sidebar, igual nas 4 abas, discreto | pendente |
| G7 | Seletor "Semana atual" primeiro, depois os números | pendente |
| G8 | Formulário de revisão no formato da planilha real: critérios por tipo, veredito `Doc`, comentário condicional, status | pendente |

---

## H · Decisões em aberto, que precisam dela

| # | Questão | Opções |
|---|---|---|
| H1 | ~~**A prova da demonstração.** Com n=95 nenhum tipo entra em alerta~~ | **resolvida pelo J4**: ligar o teto da política às taxas condicionais fez a *recusa indevida* da semana 49 entrar em alerta sozinha — 47,4%, intervalo [28,4%; 67,1%], teto 10%. O intervalo inteiro acima do teto, sobre 55 documentos recusados. A cena de prova existe sem mexer em n |
| H2 | React na quinta, contra Streamlit | ela decidiu React |
| H3 | Renomear a pasta do repo e subir ao GitHub | pendente |

---

## Como resolver conflito entre sugestões

Quando duas sugestões se contradizem e eu não tiver base para decidir, a regra que
ela pediu: **votação entre agentes**, cada um com o argumento, e a decisão fica
registrada aqui com quem votou o quê. Conflito conhecido até agora: nenhum — A12,
A13 e A14 foram recusas minhas, com motivo, não empate.

---

## I · Revisão cruzada backend × painel (15/12)

Revisão de todo o código procurando o que as duas agentes fizeram em desacordo.
Gate depois de cada mudança: 179 testes, 4 contratos, mypy limpo, `npm run build` ok.

### Aplicadas

| # | O quê | Arquivo | Por quê |
|---|---|---|---|
| I1 | Analista não pede mais `GET /metricas` | `App.tsx`, `TelaFila.tsx`, `api/ganchos.ts` | B22 era regra de backend; o painel baixava a precisão por tipo para quem revisa às cegas |
| I2 | A fatia da pessoa vem de `GET /meu-trabalho` | `TelaFila.tsx` | o fallback usava `cobertura.amostra` da semana: quem tinha 48 via o selo "95 de 95" |
| I3 | `fpc()` exportado e usado nos 3 pontos do painel | `dominio/estimativa.ts`, `demonstracao/exemplos.ts` | a correção estava escrita à mão 3 vezes, uma delas dando `NaN` com n ≥ N |
| I4 | Fixture usa `margemPlanejada` | `demonstracao/exemplos.ts` | 4ª cópia da fórmula da margem, com `1.96` digitado |
| I5 | `TIPOS` da fixture → `TIPOS_DA_API` | `demonstracao/exemplos.ts` | dois `TIPOS` no painel com ordens diferentes e o mesmo nome |
| I6 | Apagados `GraficoBarras.tsx` e `BarraIntervalo.tsx` | `componentes/` | zero importações; `GraficoBanda` os substituiu (e resolve o resto do E3) |
| I7 | Apagada `falaDoEstado` | `dominio/fala.ts` | substituída por `falasDoEstado`, sem chamador |
| I8 | Apagados `marcoJaVisto`/`marcarVisto` | `sessao.ts` | escritos para o F12, que está pendente: zero uso hoje |
| I9 | Apagados `comCartao` e `aoVerMetricas` | `TelaFila.tsx`, `SeloDaSemana.tsx` | nunca passados; o botão "Ver as métricas" do selo era inalcançável |
| I10 | Apagados `rotulo()` e `ROTULO_PT` | `aplicacao/revisar.py`, `dominio/contrato.py` | tabela de rótulos sem chamador, duplicando o `TIPO_PT` do painel |
| I11 | Coluna "Braço" → "Braço com piso" | `TabelaEstratos.tsx` | `planejar.py` põe `braco_do_piso` em toda linha: a tela dizia que os 6 tipos eram aceito automático |

### Achadas e não corrigidas

| # | O quê | Por que não | Opções |
|---|---|---|---|
| I12 | `margemPlanejada` reimplementa `margem_para_tamanho` + `_z` + `fpc` do domínio | fura a invariante do `CLAUDE.md`, mas tirar exige contrato novo | (a) `PlanoDaSemana` passa a trazer `margem` e a curva vem de `curva_de_joelho` numa rota; (b) assumir a cópia por escrito no `CLAUDE.md`, já que a Admin recalcula a cada tecla |
| I13 | `LinhaDoPlano.braco` é constante na linha | o campo é do plano, não do estrato; mover muda a resposta de `GET /plano` | (a) subir para `PlanoDaSemana.braco_do_piso` e regerar `esquema.d.ts`; (b) deixar e manter o cabeçalho honesto |
| I14 | `Cobertura.conclusao`, `Cobertura.taxa_amostra` e `MeuTrabalho.progresso` são `@property`: não entram no JSON | o painel recalcula as três à mão | (a) virar campo e regerar `esquema.d.ts`; (b) apagar as properties e assumir que a conta é da tela |
| I15 | `teto_escape`, `teto_recusa_indevida`, `semanas_para_alarme`, `limite_v_cramer`, `custo_hora` editáveis na Admin e lidos por ninguém | é o B32, com consequência: controles que não mudam número | resolvida no K4: (a) para os tetos, (b) para os dois sem leitor |
| I16 | `qui_quadrado_com_cramer` e `ResultadoDeriva` só têm chamador em teste | é o consumidor de `limite_v_cramer` que nunca nasceu | (a) ligar numa rota de deriva; (b) adiar junto com o B6 |
| I17 | `ContratoPredicao` é Pydantic dentro de `dominio/` | o `desenho-do-codigo.md` diz que Pydantic só vive na borda, e o contrato do import-linter chamado "Dominio nao conhece framework" não lista `pydantic` | (a) mover para `api/`; (b) acrescentar `pydantic` ao contrato e aceitar a exceção por escrito |
| I18 | `ia_gemini/` não é citado pelo Makefile, pelo `subir.sh` nem por código nenhum | segunda IA sem uso hoje; o A13 recusou fundir, mas a tese só se prova rodando | (a) entrar no `make dados`; (b) virar slide de próximo passo |
| I19 | `TelaFila` importa `CRITERIOS_POR_TIPO` de `demonstracao/` e fixa `"invoice"` | tela de produção lendo a fixture, e mostrando critério de nota fiscal para todo documento — é pista do tipo, que o E10 proíbe | (a) a API publica os critérios; (b) esconder a seção até lá |
| I20 | `Pessoa.pode()` só tem chamador em teste | apagar levaria 3 testes junto | (a) usar na API para barrar a aba; (b) deixar |
| I21 | O D1 ("App nunca passa `emAlerta`") já está corrigido no `App.tsx` | o registro é que está velho | marcar como corrigido |
| I22 | `CLAUDE.md` não cita `make subir`, que o B19 tornou obrigatório antes da API | é arquivo dela, não mexo | ela atualiza a linha "Rodar" |

## J · QA funcional (15/12)

Sessão exploratória nas três pessoas e em 1440, 1024 e 390. Relatório completo em `QA.md`.

| # | O que é | Quem viu | Estado |
|---|---|---|---|
| J1 | A API aceita um revisor respondendo o documento de outro: `POST /revisoes` com `amostra_id` alheio e `autor` próprio devolve 200. A fatia pessoal só existia na tela | QA | corrigida: `ForaDoEscopo` no dominio, 403 na API, com teste |
| J2 | O selo diz "SEMANA 48 MEDIDA · 48 de 48" na fila enquanto Métricas diz "n = 48 de 95" — duas telas da mesma semana afirmando coisas opostas | QA | corrigida: o selo fala da fatia, nao da semana |
| J3 | `GET /semanas` devolve `[]`: lê a tabela `predicao`, vazia desde que a IA passou a escrever no banco dela. O seletor só oferece a semana atual | QA | corrigida: `listar_semanas` le os marts, nao a tabela `predicao` |
| J4 | Os tetos da política (`teto_escape`, `teto_recusa_indevida`) não chegam às Métricas: a API manda `meta: null` e a tela diz "Sem teto definido". Em Demonstração a fixture traz a meta, então dado inventado tem teto e dado real não | QA | corrigida: o teto viaja com a estimativa, com `classificar_contra_teto` |
| J5 | As horas da pessoa saem zeradas na fala ("47 documentos e 0,00 h" com `meu-trabalho` em 1,18 h) e o selo do Plano mostra as horas da semana inteira no lugar das dela | QA | corrigida: as horas vem de `meu-trabalho`, nao da semana |
| J6 | A Norma não fala sozinha nos marcos de 80% e 100%: a fala existe e está certa, mas o palco só oferece `falas[0]` e a saudação ganha | QA, ela pediu o marco | corrigida: o palco pega a primeira fala ainda nao dita |
| J7 | "Sortear lote" numa semana já sorteada não diz nada: a API responde 400 com mensagem clara e a tela não renderiza `sortear.isError` | QA | corrigida: `sortear.isError` renderizado |
| J8 | Qualquer erro ao carregar o plano vira "não tem documentos auditáveis", inclusive 500 e API fora do ar — os dois vazios trocados, com o erro cru colado no fim | QA | corrigida: so 404 vira "semana vazia"; o resto vira erro |
| J9 | Depois de cada "Registrar" o foco cai no `<body>` e a revelação não está em região viva, 48 vezes numa fila | QA | corrigida: a revelacao recebe foco e e regiao viva |
| J10 | O denominador das taxas condicionais se move entre semanas (157/107 na 48 parcial, 300 nas três da 49) e o rótulo "n = X de Y" não se sustenta assim | QA | corrigida: o denominador passa a ser a populacao do braco |
| J11 | O balão da Norma engolia o clique dos campos da Admin em 1440: herdava `pointer-events: auto` do palco | QA | corrigida pela QA: `pointer-events: none` em `.dn-balao` |
| J12 | As três pessoas aparecem no login com a foto da Dona Norma | QA | corrigida: iniciais por pessoa no lugar do rosto da Norma |
| J13 | O seletor de semana não acompanha quando a URL é `#plano/48` | QA | corrigida junto com J3: com as semanas de volta, o seletor acompanha o hash |
| J14 | Cenários ignora o Modo Demonstração | QA | nao reproduzida: `usePlano` e `useConfig` ja respeitam o modo |
| J16 | A Dona Norma ficava por cima da tabela no meio da rolagem: duas agentes a empurraram em direções opostas e o comentário ficou duplicado no CSS | eu, na verificação | corrigida: ela mora no vão da lateral, acima da assinatura, fora da coluna que rola |
| J17 | O marco de 100% dizia "a semana está medida" — a mesma troca do J2 | eu, na verificação | corrigida: "acabou a sua fatia da semana N" |
| J15 | "sorteados" na fala conta a fatia da pessoa e não a semana | QA | corrigida: a fala diz "na sua fatia" |

## K · Os 7 pontos que a revisão deixou para decisão (15/12)

| # | O que era | Decisão e porquê |
|---|---|---|
| K1 | `margemPlanejada` reimplementa a fórmula do domínio no painel | **mantida, e presa**: `CurvaDeMargem` recalcula a margem a cada ponto enquanto se arrasta o controle, e uma ida ao servidor por pixel não se sustenta. A duplicação é legítima; a divergência não. `tests/contrato/test_margem_nas_duas_linguas.py` roda as duas sobre a mesma grade (os cinco níveis, o censo, a amostra mínima) e quebra o build se discordarem. Conferi que ele pega: trocando o z de 0,99 na versão TS, falha |
| K2 | `LinhaDoPlano.braco` é do plano, não do estrato — a coluna dizia "Aceito automático" nos seis tipos | **corrigida na raiz**: `braco` saiu da linha e virou `braco_do_piso` no `PlanoDaSemana`. A coluna sumiu e o fato aparece uma vez, em texto, abaixo das placas |
| K3 | Três `@property` nunca chegam ao JSON e o painel refaz a divisão | **corrigidas**: viraram campos com fábrica (`Cobertura.de_contagens`, `MeuTrabalho.de_contagens`). `field(init=False)` não serializa no pydantic tampouco — testei. O painel passou a ler `conclusao`, `taxa_amostra` e `progresso` |
| K4 | B32: campos de política editáveis que ninguém lê | **dividida**: `teto_escape` e `teto_recusa_indevida` foram ligados (J4); `horas_disponiveis_semana` já é lido pelos Cenários; `custo_hora` e `semanas_para_alarme` tiveram o controle **removido** da Admin — um controle que não muda número é a tela mentindo. Os campos continuam na política. `limite_v_cramer` só terá leitor quando a rota de deriva existir: fica como próximo passo declarado |
| K5 | `ContratoPredicao` é pydantic dentro de `dominio/`, e o contrato de camadas não citava pydantic | **corrigida**: o modelo mudou para `adaptadores/contrato_entrada.py`, que é onde mora a forma da borda, e `pydantic` entrou na lista proibida do domínio. Conferi que a regra pega |
| K6 | `ia_gemini/` não está em nenhum caminho de execução | **corrigida**: alvo `make ia-gemini` na porta 8002, citado no CLAUDE.md. A pasta segue fora do produto, como o contrato exige |
| K7 | `TelaFila` importava os critérios de `demonstracao/` e travava em `"invoice"` | **corrigida**: os critérios são conteúdo do produto e foram para `dominio/criterios.ts`; o formulário indexa pelo tipo que a pessoa escolheu, porque antes da resposta a fila é cega |
| K8 | A barra da fila dizia "A semana sabe: 48 revisões viraram medida" contando a fatia | eu, na verificação: virou "Sua fatia" |
