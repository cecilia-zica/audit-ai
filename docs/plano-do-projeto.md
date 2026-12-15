# Plano do projeto: auditoria de IA de documentos (Softplan Futures)

Dec 13, 2026 · @Ceci

Nome provisório do produto: **Dona Norma**, auditoria contínua da qualidade de qualquer IA de documentos.

## Resumo em 1 minuto

Uma IA de terceiros lê e classifica documentos (holerite, RG, certidões). **Essa IA não é o projeto.** O projeto é a Dona Norma: um produto em Python que mede, toda semana, quanto essa IA acerta, com que certeza, e avisa quando ela começa a errar. A decisão da IA tem três saídas (aceita sozinha, manda ao humano ou recusa sozinha), e a auditoria mede as três.

- **Problema:** conferir tudo à mão custa caro, e não conferir nada deixa a IA errar em silêncio.
- **Como funciona:** a Dona Norma recebe as previsões e as decisões da IA, sorteia uma amostra aleatória por tipo de documento e por braço da decisão (aceito, encaminhado ao humano, recusado), um analista confere às cegas pelo link do documento e o painel mostra cada taxa com intervalo e teste contra a meta.
- **Quando algo piora:** alerta, revisão de 100% do tipo afetado e um relatório com evidência e rótulos para o dono da IA. Versão nova da IA só entra se passar no teste de aceite.
- **O que o CEO vê:** o par escape e horas humanas nos três cenários, e onde a IA deveria estar regulada, não só se ela está boa.

No protótipo (dados sintéticos), uma semana de 2.250 documentos pede 56 h de conferência manual e 13 h com amostra. Esse número veio da regra antiga de tamanho de amostra; com a regra por potência estatística ele será recalculado.

**Por que encaixa na Softplan:** ela já usa IA para triagem (Fila Inteligente no SAJ). A Dona Norma não concorre com ela: é a camada que mede se ela, ou qualquer outra IA, continua confiável.

## Fronteira: a IA auditada e o produto

|  | IA auditada (de terceiros) | Dona Norma (o projeto) |
| --- | --- | --- |
| O que faz | lê o documento (extrai texto ou descreve a imagem) e classifica o tipo | sorteia, organiza a revisão, mede, alerta e aceita versões |
| Quem mantém | o fornecedor ou o time da IA | você |
| Retreino | é com o dono da IA | entrega rótulos revisados e faz o teste de aceite da versão nova |
| Na demo | um simulador simples, em pasta separada, marcado como IA sob auditoria (simulada) | o produto inteiro |

**Contrato de entrada:** a única coisa que a Dona Norma exige da IA. Serve para qualquer modelo (classificador, OCR com LLM, modelo de visão).

| Campo | Obrigatório | Exemplo |
| --- | --- | --- |
| doc\_id | sim | D03601 |
| link | sim | /documentos/D03601 |
| versao\_leitor, versao\_motor | sim | leitor v3, regras v12 |
| previsto\_em | sim | 2026-12-07T10:42 |
| tipo\_saida | sim | rotulo, campos ou descricao |
| saida | sim | Holerite, um JSON de campos ou um texto |
| decisao | sim quando a IA decide | aceito\_auto, revisao\_humana, recusado\_auto |
| confianca | sim, em todos os braços | 0,93 |
| previsao\_sombra | sim nos encaminhados e recusados | o rótulo que a IA teria dado |
| limiar\_vigente | sim | o corte, ou a configuração de regras, usado naquele documento |

Sem previsão-sombra e confiança nos encaminhados, o escopo por braço e o ponto de operação não rodam. Quando a IA se abstém sem produzir rótulo, a taxa de descoberta falsa do encaminhamento é indefinida, e isso é limite declarado, não número estimado. Quando a IA não decide nada, `decisao`, `previsao_sombra` e `limiar_vigente` ficam vazios e o produto roda no escopo `so_classificacao`, igual ao plano original.

As previsões chegam por POST /predicoes ou por CSV. Frase da demo: troco a IA, o painel não muda.

## Como funciona uma IA de documentos em produção

Vale descrever o que normalmente está do outro lado do contrato de entrada, porque é isso que explica por que o escopo da amostra importa. O desenho abaixo é o de um serviço de análise documental que eu acompanhei de perto.

*Diagram: Uma IA de documentos em produção decide em três braços (o que costuma estar do outro lado do contrato de entrada)*

- **Leitor:** serviço externo orquestrado por máquina de estados, um grafo sobre um LLM multimodal com um classificador, um analisador de qualidade, um analisador por tipo de documento e um agregador. Devolve um JSON com os campos extraídos, a confiança da classificação e notas de qualidade.
- **Motor de regras:** biblioteca pura e determinística dentro do sistema de pedidos, com as regras declaradas em arquivo: documento obrigatório, validade, consistência de CPF entre documentos, qualidade e autenticidade. Devolve o veredito: aprovado, recusado ou revisão manual.
- **Sistema de pedidos:** traduz o veredito no estado do documento.

A parte probabilística é só o leitor. O motor de regras é código comum, versionado, e decide por **ordem de severidade**, não por nota: achado crítico que bloqueia aprovação recusa, achado alto ou médio manda para revisão manual, e o resto aprova. Pontuação ponderada foi considerada e descartada por quem desenhou.

Quatro coisas desse desenho mudam o projeto de auditoria.

**São duas versões, não uma.** O leitor e o motor evoluem separados e costumam ter donos diferentes. Uma piora pode nascer em qualquer um dos dois, e o painel precisa saber qual versão de cada um produziu cada previsão. Nos dois casos que eu vi, as duas versões ficam gravadas em cada arquivo analisado, o que torna a separação possível.

**O veredito não é binário.** O documento termina em um de três lugares:

| Braço | Quando acontece | O que o cliente sente |
| --- | --- | --- |
| Aceito automático | o veredito aprova e todos os arquivos passaram | segue sem humano |
| Encaminhado ao humano | aprovação parcial, falha de processamento ou recusa sem orientação | espera a mesa |
| Recusado automático | há orientação de recusa para devolver ao cliente | é mandado reenviar o documento |

**Existe nota de confiança, e ela não decide nada.** O leitor devolve confiança e notas de qualidade por arquivo, e o motor calcula uma confiança do caso. Nenhuma é comparada com um limiar: as regras de limiar existem no arquivo de configuração e estão desligadas. Então o ponto de operação, hoje, é a lista de regras ativas e a severidade de cada uma, não um corte contínuo.

**Já existe medição, de outro tipo.** É comum haver uma bancada de avaliação que roda uma versão contra um padrão-ouro e compara campo a campo. Ela responde se esta versão é melhor que aquela no conjunto fixo, sem incerteza. Ela não responde se a qualidade da semana passada caiu, que é a pergunta da Dona Norma. As duas convivem: a bancada é o laboratório, a auditoria é o termômetro em produção.

Um cuidado que vale declarar: quando parte do padrão-ouro é a própria saída do serviço em documentos que a mesa aprovou, o esperado herda o comportamento, e a nota mede estabilidade entre versões, não acerto. Separar as origens da resposta esperada resolve, desde que o relatório as reporte separadas.

## Fluxos: hoje e com a Dona Norma

*Diagram: Hoje, sem IA, ninguém confere quem classifica (as-is 1 · manual, sem IA)*

Hoje o analista classifica tudo à mão e ninguém mede a qualidade do que ele faz.

*Diagram: Com IA e sem auditoria, a qualidade é suposta (as-is 2 · com IA de terceiros, sem auditoria)*

Com a IA, o trabalho fica rápido, mas o erro só aparece quando alguém reclama. A piora pode nascer na leitura ou na classificação, e ninguém vê.

*Diagram: Com a auditoria, a qualidade da IA é medida toda semana (to-be · IA de terceiros + o projeto de auditoria)*

Com a Dona Norma, a IA continua igual. O que muda é que a qualidade dela passa a ser medida, com prova, toda semana.

| Por semana | 1. Manual (as-is) | 2. IA sem auditoria | 3. IA + Dona Norma (to-be) |
| --- | --- | --- | --- |
| Quem classifica | analista, 100% | IA, 100% | IA, 100%; analista confere a amostra |
| Horas de analista | N × t ÷ 60 | perto de 0 | n × t ÷ 60 |
| Protótipo, semana 49 | 2.250 docs: 56,3 h | 0 h | 535 docs: 13,4 h |
| Qualidade é medida? | não | não | sim, por tipo, com intervalo |
| Erros que passam | N × (1 − acerto humano) | todos os erros da IA | erros fora da amostra até a correção |
| Quando a piora aparece | não se aplica | quando alguém reclama | na mesma semana, no painel |
| Custo | horas × custo-hora | custo da IA | horas da amostra × custo-hora + IA |

N = documentos da semana · n = tamanho da amostra · t = minutos por documento.

Economia de horas = 1 − n ÷ N (semana 49: 76%). A economia nunca aparece sozinha: ao lado dela vão os erros que passam em cada cenário e as horas de alerta e correção. O acerto humano entra como faixa (ex.: 95% a 99%), com o ponto em que a auditoria deixa de compensar. Num órgão pequeno a amostra chega perto do total e a economia some; o painel mostra isso em vez de esconder.

Premissas ajustáveis na configuração: minutos por documento (1,5, estimativa a trocar por medição), custo da hora do analista (dado da empresa), acerto humano (faixa, depois medido por dupla checagem) e horas de auditoria por semana (8, decisão da gestão).

## Métricas e método

Base: *Estatística Prática para Cientistas de Dados* (Bruce, Bruce e Gedeck, O'Reilly; 2ª edição da Alta Books). Cada métrica responde uma pergunta de gestão e tem o conceito do livro por trás.

| Métrica ou método | Pergunta que responde | Conceito no livro | Como calcula |
| --- | --- | --- | --- |
| Amostra aleatória estratificada por tipo previsto × braço da decisão, revisão às cegas | a amostra representa a semana nos três braços, sem viés? | cap. 2: amostragem aleatória, viés de amostra, viés de seleção | sorteio dentro de cada estrato; o analista não vê a saída da IA |
| Tamanho da amostra por potência, com mínimo por estrato | quantos conferir para pegar uma queda que importa? | cap. 3: potência e tamanho da amostra | meta, queda mínima, α e potência de 80%, por simulação; excedente alocado por Neyman com custo, n\_h ∝ N\_h · S\_h / √c\_h |
| Precisão por tipo, com intervalo de desenho | quando a IA diz holerite, ela acerta? | cap. 5: matriz de confusão, precisão; cap. 2: intervalo de confiança | estimador ponderado; intervalo logit com erro-padrão estratificado, com fpc; bootstrap estratificado como método principal |
| Recall por tipo real e acurácia geral | quantos de cada tipo a IA deixa escapar? quanto acerta no total? | cap. 1: média ponderada; cap. 5: revocação | peso N\_h ÷ n\_h; o recall é uma razão, então o intervalo vem do método delta ou do bootstrap estratificado |
| Matriz ponderada e especificidade | com o que a IA confunde cada tipo? | cap. 5: matriz de confusão, especificidade | contagens × peso; especificidade = VN ÷ (VN + FP) |
| Taxa de escape | do que a IA aceitou sozinha, quanto estava errado? | cap. 5: matriz de confusão | proporção no braço aceito, com intervalo de desenho |
| Taxa de descoberta falsa do encaminhamento | do que a IA mandou ao humano, quanto estava certo? | cap. 5: precisão e o problema da classe rara | proporção no braço humano, corrigida por dupla amostragem |
| Taxa de recusa indevida | do que a IA recusou sozinha, quanto estava bom? | cap. 5: especificidade | proporção no braço recusado, com intervalo de desenho |
| Rótulo do fluxo corrigido | o rótulo barato do dia a dia pode ser usado? | não está no livro | amostragem dupla com validação interna, estimador de Tenenbein |
| Classe rara | a acurácia alta esconde um tipo pequeno ruim? | cap. 5: o problema da classe rara | decisão sempre por tipo, nunca só pela acurácia geral |
| Teste unilateral contra a meta | a IA está abaixo da meta neste tipo? | cap. 3: teste unilateral, valor-p, erros tipo 1 e 2 | H0: precisão ≥ meta; alerta se o p ajustado < α |
| Correção para testes múltiplos | olhar vários estratos por semana gera alarme falso? | cap. 3: testagem múltipla | Benjamini-Hochberg sobre os estratos da semana; taxa real medida na simulação |
| Monitoramento de evento raro | a queda no escape apareceu, se ela é pequena? | cap. 3: erros tipo 1 e 2 | CUSUM ou SPRT de Bernoulli, ou janela móvel de 4 a 8 semanas, com o poder semanal declarado |
| Deriva sem rótulo | as saídas da IA mudaram de perfil? | cap. 3: teste qui-quadrado | na população pontuada inteira, com V de Cramér e limite de materialidade |
| Versão nova x atual | a versão nova é melhor e não piora nenhum tipo? | cap. 3: teste A/B, teste de permutação | no incondicional; permutação pareada no total e não inferioridade com margem por tipo, cada teste a α cheio |
| Concordância entre analistas | qual o teto de acerto do próprio sistema? | fora do livro: kappa | subamostra com dupla revisão e adjudicação |

**Status por tipo:** ok se o intervalo inteiro está acima da meta; atenção se o intervalo cruza a meta; alerta se o teste rejeita a meta depois do Benjamini-Hochberg. Em atenção, a amostra não cresce até decidir, porque parar quando convém invalida a cobertura e o α: ou o segundo estágio já está pré-especificado, com gasto de α, ou ele é declarado descritivo.

**Onde o método segue o livro e onde sai dele:**

- **Intervalo de desenho**: o livro trata proporção simples. Com estratos de peso desigual, a variância é a soma ponderada por estrato, então o intervalo vem do logit com erro-padrão estratificado, e o bootstrap passa a ser estratificado. Wilson fica para proporção dentro de um estrato só.
- **Correção finita (fpc)**: entra nos estratos pequenos, senão o intervalo fica largo à toa.
- **Estimador de dupla amostragem (Tenenbein)**: não está no livro. Entra para corrigir o rótulo do fluxo normal, que é medida substituta com erro dependente da própria saída da IA.
- **Benjamini-Hochberg no lugar de Holm**: Holm controla a chance de qualquer alarme falso e, com tipos vezes braços toda semana, cega o sistema. Em monitoramento contínuo o controle certo é o da taxa de falsas descobertas.
- **União-interseção no aceite de versão**: "não piorar em nenhum tipo" é um teste por tipo com margem de não inferioridade, cada um a α cheio. Corrigir multiplicidade aqui é erro conservador: facilitaria a entrada de uma versão pior.
- **CUSUM ou SPRT de Bernoulli**: o livro não cobre monitoramento sequencial. Entra porque escape é evento raro e a potência semanal por tipo não fecha.
- **Kappa volta**: o plano tinha tirado, porque o analista era a referência. Com a dupla revisão e a adjudicação entrando no MVP, ele volta no lugar certo, medindo o erro do próprio revisor.
- **Fórmula de Cochran**: sai. O tamanho vem da potência (cap. 3), com mínimo por estrato.
- **McNemar**: troca pela permutação pareada (cap. 3).
- **Alocação de Neyman com custo e método delta**: também vêm de fora do livro, da literatura de amostragem; o guia de métricas cita a fonte de cada método.

**Nomes certos e limites declarados.** Os quatro estimandos têm nome e aparecem com o nome no painel: precisão incondicional por tipo, taxa de escape, taxa de descoberta falsa do encaminhamento e taxa de recusa indevida. As três últimas são condicionais ao ponto de operação da semana. Chamar qualquer uma delas de "precisão da IA" é erro de estimando, não imprecisão de linguagem.

Métrica condicional não se compara entre semanas com pontos de operação diferentes, nem entre versões: a população condicionada muda junto. Por isso o teste de aceite de versão nova e a deriva rodam no incondicional, sobre a população pontuada inteira. A deriva passa a reportar tamanho de efeito (V de Cramér) com limite de materialidade, porque com N grande o qui-quadrado rejeita por diferença que não muda decisão nenhuma.

O produto usa teste unilateral e declara o α (um intervalo bilateral de 95% numa decisão unilateral equivale a α de 2,5%). O erro do próprio analista é medido pela dupla revisão, que é o teto do sistema. O alarme falso acumulado ao longo das semanas é medido na simulação.

**Quando a IA lê e descreve imagens em vez de classificar:** tudo vira proporção de aprovado, e a estatística acima vale igual. O livro não cobre métricas de texto; a rubrica sim ou não reduz o problema a proporções, que ele cobre.

- Campos extraídos: o analista digita o valor às cegas; a métrica é o acerto exato por campo, com normalização.
- Texto livre: o analista lê o documento antes de ver a descrição e marca fiel, omitiu algo crítico, inventou algo. Cada critério vira uma taxa com intervalo.
- Deriva sem rótulo: tamanho do texto e campos vazios em relação à semana base.

## Escopo da amostra e os três braços

A auditoria que eu vi sorteia só o braço aceito automático. Isso mede uma coisa só, o escape, e deixa dois erros sem medida: o trabalho humano criado à toa e o documento bom devolvido ao cliente.

**O estrato** deixa de ser o tipo previsto e passa a ser **tipo previsto × braço da decisão**. Isso é legítimo como desenho amostral: o braço é conhecido para todas as unidades do cadastro antes do sorteio, então é variável de desenho, e não há viés de seleção enquanto todo estrato tiver probabilidade de sorteio maior que zero.

**As quantidades, com o nome certo.** Declarar o nome evita a confusão mais cara do painel, que é chamar uma quantidade condicional de precisão da IA.

| Quantidade | Definição | Comparável no tempo? |
| --- | --- | --- |
| Precisão incondicional por tipo | acerto da classificação na população inteira pontuada | sim |
| Taxa de escape | chance de estar errado, dado que foi aceito automático | só com o mesmo ponto de operação |
| Taxa de descoberta falsa do encaminhamento | chance de a IA estar certa, dado que foi encaminhado ao humano | só com o mesmo ponto de operação |
| Taxa de recusa indevida | chance de o documento estar bom, dado que foi recusado automático | só com o mesmo ponto de operação |

As três últimas são condicionais ao limiar vigente. Se o limiar muda, a população condicionada muda junto, e comparar semanas vira comparar coisas diferentes. Por isso **o teste de aceite de versão nova e a deriva rodam sempre no incondicional**, sobre a população pontuada inteira.

**O escopo vira configuração, com um limite.**

| Escopo | O que sorteia | O que entrega |
| --- | --- | --- |
| completo (padrão) | os três braços | as quatro quantidades acima |
| so\_classificacao | tudo, ignorando o braço | precisão e recall por tipo |
| aceitos | só o braço aceito | **só escape condicional** |

O escopo aceitos deixa de ser um escopo de medição e vira um recorte de painel, rotulado escape condicional. Ele existe porque às vezes a empresa não libera o resto, e o produto precisa dizer isso em vez de fingir que mediu a IA.

**Metas em par, nunca sozinhas.** Meta de um braço isolado é gamificável: encaminhar menos melhora a taxa de descoberta falsa do encaminhamento e piora o escape, ao mesmo tempo. Então a meta é conjunta: minimizar o volume humano, sujeito a escape ≤ a meta, com teto para a taxa de recusa indevida.

## O rótulo do fluxo normal não é de graça

O documento encaminhado ao humano vai ser conferido de qualquer jeito, e o resultado fica registrado. É tentador usar esse rótulo como medida do braço inteiro, a custo zero. Esse é um **rótulo substituto com erro de classificação diferencial**: quem confere sabe que a IA desistiu daquele documento, e o erro do rótulo depende da própria saída sob medição.

O desenho correto é **amostragem dupla com validação interna**:

| Fase | O quê | Custo |
| --- | --- | --- |
| 1 | censo do braço com o rótulo do fluxo normal | zero |
| 2 | subamostra **aleatória** desse braço, revisada às cegas | revisões pagas |
| 3 | estimador de dupla amostragem corrige a fase 1 pela fase 2 | zero |

O estimador é o de Tenenbein para dado binário mal classificado, equivalente a um estimador de calibração em dois estágios. Diferença simples de proporções não serve: ela só valeria se o viés fosse aditivo e constante, e o viés real é governado pela sensibilidade e pela especificidade do rótulo substituto, que não se cancelam. Perto das bordas a correção por matriz de erro pode sair de \[0, 1\], então o produto usa o estimador de máxima verossimilhança restrito.

O painel mostra os dois números, a diferença, e a sensibilidade e a especificidade estimadas do rótulo do fluxo. Medir o viés da própria fonte de rótulo é o que torna o produto honesto.

Se um destes requisitos cair, o estimador não vale:

- a fatia cega é subamostra aleatória da fase 1, nunca conveniência;
- o revisor cego é no mínimo tão bom quanto o do fluxo;
- a fatia não pode ser identificável pelo revisor.

**O censo reduz a variância, não o custo.** A variância do estimador corrigido é dominada pelo tamanho da fatia cega.

## Ponto de operação

Com os três braços amostrados e a confiança gravada para todos, varrer o limiar é reponderação dentro do suporte observado, não extrapolação. A curva liga o limiar ao par (escape, volume humano).

Antes da curva vem uma pergunta de desenho: **o que é ajustável na decisão?**

| A decisão sai de | O que se varre | O que o produto entrega |
| --- | --- | --- |
| um limiar sobre uma quantidade contínua | o limiar | curva contínua, com banda |
| uma ordem de severidade sobre regras ligadas e desligadas | o conjunto de configurações | pontos discretos, um por configuração, cada um com seu intervalo |

O segundo caso é o que eu encontrei em produção. Aí o produto não desenha uma curva lisa: mostra, por configuração candidata, o par (escape, volume humano) com intervalo, e deixa a escolha explícita. E passa a existir o número que justifica ligar um limiar de confiança, que é o que falta hoje para essa decisão ser tomada com evidência em vez de intuição.

| Estimável | Não estimável |
| --- | --- |
| limiares dentro da faixa de confiança observada | limiar fora dessa faixa |
| faixas com unidade sorteada | faixas vazias, só com suavização monótona e banda larga |
| volume de documentos por braço | horas, que supõem custo humano constante por documento |

A curva vale para uma versão fixa do leitor e do motor, e só se a regra de produção for de fato um limiar sobre a confiança; senão valem os pontos discretos, nunca uma curva interpolada entre configurações. Sob o escopo aceitos ela seria extrapolação fora do suporte, então fica **bloqueada em código**, não escondida na interface. Banda de incerteza é obrigatória: curva lisa sem banda é o gráfico que não sobrevive a uma pergunta.

## O que isso corrigiu no método

| Onde | Estava | Fica |
| --- | --- | --- |
| Intervalo | Wilson na precisão por tipo | Wilson só dentro de um estrato; com tipo atravessando braços, intervalo de desenho: logit com erro-padrão estratificado, método delta para razões como o recall e bootstrap estratificado como método principal |
| Correção finita | ausente | correção para população finita nos estratos pequenos, senão o intervalo fica largo à toa |
| Deriva | qui-quadrado | qui-quadrado na população pontuada inteira, com V de Cramér e limite de materialidade, porque com N grande ele rejeita por diferença irrelevante |
| Multiplicidade no monitoramento | Holm sobre os tipos da semana | Benjamini-Hochberg, controlando a taxa de falsas descobertas; com tipos × braços, Holm cega o sistema |
| Multiplicidade no aceite de versão | Holm | nenhuma correção: não piorar em nenhum tipo é união-interseção, com margem de não inferioridade por tipo e cada teste a α cheio |
| Status atenção | ampliava a amostra e decidia | parada opcional invalida cobertura e α; vira segundo estágio pré-especificado com gasto de α, ou descritivo |
| Tamanho de amostra | potência por tipo, por semana | para escape raro não fecha: detectar 2% → 4%, unilateral, 80% de potência, pede cerca de 390 revisões cegas por tipo por semana; o escape passa a ser monitorado por CUSUM, SPRT ou janela móvel, com o MDE semanal no painel: esta semana só detecta queda maior que X |
| Alocação | Neyman | mínimo por estrato pela potência e excedente por Neyman com custo; Neyman puro esvazia justamente o estrato de escape, onde a variabilidade é menor |
| Erro do analista | premissa, dupla checagem depois | entra no MVP como subamostra com dupla revisão e adjudicação; é o teto do sistema, e o kappa volta aqui |

## O grão: arquivo, documento e decisão

Essa decisão muda a conta da amostra, então fica declarada aqui.

| Unidade | O que é | Quantidade |
| --- | --- | --- |
| Arquivo | o PDF ou a imagem que a pessoa subiu | vários por documento |
| Documento | o item do checklist, com um estado | um por item exigido |
| Decisão | cada vez que a IA se pronunciou sobre o documento | mais de uma, com reenvio |

No sistema real o aceite automático só acontece quando **todos** os arquivos do documento passam, e um reenvio depois de recusa gera um ciclo novo, que vai para a mesa. Então as três unidades dão três números diferentes para a mesma semana, e uma economia medida em um grão não se compara com um erro medido em outro.

**A unidade da amostra é o documento**, porque é nele que a decisão acontece e é ele que o analista confere. O arquivo entra como detalhe da revisão, e a decisão entra como histórico. O painel declara o grão em cada número, e o Monte Carlo simula mais de um arquivo por documento, senão a simulação fica mais fácil que a realidade.

## Regras de qualidade, rastreabilidade e LGPD

Cada resultado da auditoria leva a uma ação registrada, para que ela valha como prova.

| Situação | O que acontece |
| --- | --- |
| Erro achado na amostra | o documento é corrigido e a correção fica registrada |
| Recusa automática auditada e revertida | o documento volta ao fluxo sem novo pedido ao cliente, e a reversão fica registrada com autor, data e motivo |
| Tipo em alerta | revisar 100% do tipo na semana, inclusive os que já seguiram, e suspender o encaminhamento automático até uma versão corrigida passar no teste de aceite |
| Braço recusado automático em alerta | suspender a recusa automática do tipo afetado e mandar tudo para a mesa até uma versão corrigida passar no teste de aceite |
| Tipo em atenção | segundo estágio só se estiver pré-especificado, com gasto de α; senão o resultado fica descritivo até a semana seguinte |
| Escape subindo no monitoramento | alerta do CUSUM ou do SPRT, com o MDE da semana no painel |
| Documento fora dos tipos conhecidos | vai para Outro/incerto, sempre revisado |

O braço recusado automático tem regra própria porque o erro dele sai de casa: chega ao cliente como um pedido de reenvio, então o tempo até a correção conta diferente dos outros dois.

**Rastreabilidade e acesso**

- **O arquivo não viaja, o identificador viaja.** O banco guarda a chave do arquivo no armazenamento, não o arquivo nem uma URL pública. `documento.caminho_arquivo` é essa chave, e a rota `/documentos/{id}` exige sessão e resolve a chave na hora. O e-mail semanal leva só o identificador do documento e o endereço da fila, nunca o arquivo nem um endereço que funcione sozinho.
- **Quando o link precisa sair, ele nasce com prazo.** URL pré-assinada com validade curta, gerada no momento do uso: de 15 minutos, quando vai para fora, a 24 horas, em uso interno. Nunca link permanente. A porta `Storage` emite esse link, e o prazo fica na configuração, porque é decisão de política e não de código.
- **A trilha é log por objeto, com ator.** Documento, revisão, lote e configuração gravam ator, ação, data e o que mudou campo a campo, e o histórico é consultável por objeto. Abrir um documento também entra no log.
- **Revisão nunca é apagada.** A correção é um registro novo que aponta para o anterior, com autor, data e motivo. Mudança de configuração também entra no log com o ator, porque ela muda o resultado da semana.
- **A IA tem identidade própria.** O que a IA faz fica marcado numa coluna do próprio registro e num usuário fixo no log, para separar o que a máquina fez do que a pessoa fez. O campo `revisao.origem` distingue o rótulo do fluxo normal do rótulo da revisão cega; sem essa separação o estimador de dupla amostragem não tem como ser calculado.
- **A devolutiva ao cliente é um objeto com orientação**, não texto solto. É o que torna o braço recusado automático auditável: dá para ler o motivo registrado e julgar se ele procede, em vez de só ver que foi recusado.
- **Semente com compromisso.** A semente é sorteada na hora e só o hash dela é gravado antes do sorteio; ela é revelada depois. O sorteio continua reprodutível, mas ninguém sabe antes quais documentos serão auditados. A amostra menor continua contida na maior.

**LGPD** (vale para dados reais; no MVP os dados são fictícios)

- Nenhum dado pessoal no corpo do e-mail, e o acesso ao documento segue o desenho de rastreabilidade e acesso acima.
- Nenhum dado de documento sai do ambiente: o produto não usa LLM externo.
- Finalidade e base legal do uso dos rótulos, prazo de retenção e relatório de impacto (RIPD) definidos com o órgão.
- Se a classificação afetar o cidadão, ele pode pedir revisão humana (art. 20 da LGPD).

**Teste de aceite de versão nova**

- Um conjunto de referência fixo, revisado por humanos, nunca é entregue para treino.
- O aceite roda no incondicional, sobre a população pontuada inteira, nunca nas taxas por braço.
- A versão nova é aceita se não piorar em nenhum tipo: um teste de não inferioridade por tipo, com margem declarada e α cheio cada um (união-interseção, sem correção), mais a permutação pareada no total.
- Leitor e motor de regras são versionados separados, e o aceite diz qual dos dois mudou.
- O resultado fica registrado em versao\_modelo.

## Escopo do MVP

**Entra**

- [ ] Simulador da IA (pasta separada): leitor e motor de regras, três braços, confiança e previsão-sombra em todos, rótulo do fluxo com sensibilidade e especificidade conhecidas, mais de um arquivo por documento e uma mudança de layout que causa deriva
- [ ] Contrato com os três braços e a previsão-sombra: ingestão por POST /predicoes e CSV, com validação
- [ ] Job semanal em Python: sorteio estratificado por tipo × braço, com mínimo por estrato e alocação por custo, e e-mail só com o endereço da fila
- [ ] Revisão às cegas pelo link do documento, com sessão e link com prazo
- [ ] Amostragem dupla no braço humano, com a fatia cega e o estimador de Tenenbein
- [ ] Dupla revisão com adjudicação numa subamostra, para medir o erro do revisor
- [ ] Log de auditoria por objeto, com ator, e a IA com usuário próprio
- [ ] Métricas: as quatro quantidades nomeadas e o status, com intervalo de desenho
- [ ] Monitoramento do escape com MDE declarado
- [ ] Deriva sem rótulo
- [ ] Ponto de operação, bloqueado fora do escopo `completo`
- [ ] Teste de aceite de versão nova em união-interseção
- [ ] Relatório dos três cenários
- [ ] Configuração: escopo da amostra, metas, α, potência, fatia cega, janela, MDE, prazo dos links, minutos por documento, custo-hora
- [ ] API documentada (Swagger) e testes

**Fica para depois:** login e perfis, OCR de documentos reais, auditoria de descrições em texto livre na tela (o contrato já aceita), curva contínua de limiar quando a decisão passar a ser por limiar, deploy em nuvem e o design final (você faz por último).

**Critério de pronto:** make demo sobe tudo; o e-mail chega no Mailpit; a revisão às cegas funciona; o painel mostra o alerta na semana 49 e o teste de aceite aprova a versão nova na semana 51.

## Arquitetura

Camadas com portas (ports & adapters): o que muda (a IA auditada, o e-mail, o armazenamento) fica na borda, e a estatística é testável sem banco.

| Camada | Responsabilidade | Depende de |
| --- | --- | --- |
| dominio/estatistica | funções puras: desenho e alocação da amostra, intervalos de desenho, estimadores ponderados e de dupla amostragem, testes, CUSUM e SPRT | só numpy, scipy, statsmodels |
| dominio/modelos | entidades (Predicao, Lote, Revisao, Adjudicacao, VersaoModelo, Devolutiva) e regras de status | estatistica |
| aplicacao | casos de uso: ingerir\_predicoes, sortear\_lote, registrar\_revisao, adjudicar, corrigir\_rotulo\_fluxo, calcular\_metricas, monitorar\_escape, detectar\_deriva, avaliar\_operacao, aceitar\_versao; cada um grava o log de auditoria com o ator | dominio e portas |
| portas | interfaces (Protocol): Repositorio, FonteIA, Email, Storage (resolve a chave do arquivo e emite link com prazo, com o prazo vindo da configuração), Relogio | dominio |
| adaptadores | Postgres (SQLAlchemy), entrada JSON e CSV, SMTP, armazenamento local com URL pré-assinada | portas |
| api e jobs | FastAPI fina; comando de terminal (Typer) e worker com APScheduler | aplicacao |

Regra de dependência: api e jobs → aplicacao → dominio. O domínio não importa framework nenhum, e o import-linter quebra o build se alguém violar.

## Stack

Backend 100% Python, sem n8n e sem LLM.

| Camada | Escolha | Por quê |
| --- | --- | --- |
| Linguagem | Python 3.12 | estatística e backend no mesmo lugar |
| API | FastAPI + Pydantic v2 | /docs automático e validação do contrato |
| Banco | PostgreSQL 16 | relacional; SQL é sua área |
| ORM e migração | SQLAlchemy 2.0 + Alembic | separa banco de API |
| Estatística | numpy, scipy, statsmodels | potência, testes múltiplos e binomial prontos e conferíveis |
| Job semanal | APScheduler num worker + comando auditoria job semanal | Python puro; roda uma vez por semana sem duplicar |
| E-mail | Jinja2 + smtplib; Mailpit em desenvolvimento | caixa de e-mail falsa com tela, boa para a demo |
| Testes | pytest, hypothesis, httpx, pytest-cov | estatística, propriedades e rotas |
| Qualidade de código | ruff, mypy, import-linter, pre-commit | código limpo garantido pela máquina |
| Pacotes | uv, pyproject, layout src | rápido e reproduzível |
| Subir tudo | Docker Compose: api, worker, db, mailpit, web | um comando |

O front só consome a API; você escolhe React ou Python depois, e o visual fica para o fim.

## Padrões de código: clean e DRY

- **Uma fonte de verdade por regra:** cada fórmula existe uma vez, em dominio/estatistica. API, job, relatório e testes chamam a mesma função.
- **Configuração num lugar só:** pydantic-settings lê o .env; meta, α e potência vêm da config, nunca de número solto no código.
- **Schemas reaproveitados:** o contrato de entrada é um modelo Pydantic usado pela rota, pelo CSV e pelo simulador.
- **Rotas finas:** a rota valida, chama um caso de uso e devolve. Regra de negócio nunca fica na rota.
- **Funções pequenas e puras:** sem I/O no domínio, nomes que dizem o que fazem e tipos em tudo (mypy estrito no domínio).
- **Erros explícitos:** exceções de domínio viram 400, 404 ou 409 num único tratador.
- **SQL num lugar:** consultas ficam no repositório; caso de uso não monta SQL.
- **Testes como especificação:** cada função estatística é testada contra o valor de referência do statsmodels.

## Modelo de dados

| Tabela | Campos principais | Para quê |
| --- | --- | --- |
| tipo\_documento | id, nome | os tipos (Holerite, RG, CNH…) e Outro/incerto |
| documento | id, semana, caminho\_arquivo (chave no armazenamento), chegou\_em | a unidade da amostra; o arquivo não fica no banco |
| arquivo | id, documento\_id, chave\_armazenamento, enviado\_em | os PDFs ou imagens do documento, detalhe da revisão |
| versao\_modelo | id, componente (leitor ou motor), versao, registrada\_em, status\_aceite, metricas\_aceite | versões de cada parte da IA auditada e o resultado do aceite |
| predicao | documento\_id, ciclo, versao\_leitor\_id, versao\_motor\_id, tipo\_saida, saida (JSON), confianca, decisao, previsao\_sombra, limiar, ator\_id | cada decisão da IA; um reenvio gera um ciclo novo |
| devolutiva | predicao\_id, orientacao, motivo | o que foi devolvido ao cliente no braço recusado |
| lote\_semanal | id, semana, gerado\_em, config (JSON), hash\_semente, semente, email\_enviado\_em | a foto do sorteio |
| amostra | lote\_id, documento\_id, estrato (tipo e braço), peso, fpc, fase (principal ou fatia\_cega), ordem | quem foi sorteado, de onde e quanto pesa |
| revisao | amostra\_id, autor\_id, resposta, origem (fluxo ou cega), revisado\_em, corrige\_revisao\_id | respostas; a correção é registro novo que aponta para o anterior |
| adjudicacao | documento\_id, revisao\_a\_id, revisao\_b\_id, resposta\_final, adjudicador\_id | a dupla revisão e quem desempatou |
| usuario | id, nome, tipo (pessoa ou ia) | quem age; a IA tem um usuário fixo |
| config | escopo\_amostra, meta, meta\_escape, teto\_encaminhamento, teto\_recusa\_indevida, alfa, potencia, queda\_minima, fatia\_cega, janela\_monitoramento, mde\_declarado, link\_prazo\_externo, link\_prazo\_interno, min\_por\_doc, horas\_semana, custo\_hora | o painel de configuração |
| alerta | lote\_id, tipo, braco, quantidade, estimativa, ic\_inf, ic\_sup, p\_ajustado, acao, criado\_em | histórico de alertas e ações |
| log\_auditoria | objeto, objeto\_id, ator\_id, acao, em, diff (JSON) | trilha por objeto, inclusive abertura de documento e mudança de configuração |

O tipo verdadeiro dos documentos existe só no simulador, nunca na Dona Norma.

## Contrato da API

| Método | Rota | Faz |
| --- | --- | --- |
| POST | /predicoes | recebe previsões no contrato (ou CSV) |
| GET | /semanas | semanas e tipos |
| GET / PUT | /config | lê e salva a configuração |
| GET | /semanas/{s}/plano | volume x amostra por tipo × braço, horas, capacidade |
| POST | /jobs/semanal | sorteia o lote e envia o e-mail (o worker chama aqui) |
| GET | /semanas/{s}/fila | próximos documentos: id e endereço na fila, sem a saída da IA nem o braço |
| GET | /documentos/{id} | exige sessão; resolve a chave do arquivo na hora e entrega link com prazo |
| POST | /revisoes | grava a resposta e só então revela a IA |
| POST | /revisoes/{id}/correcao | corrige com autor, data e motivo, num registro novo |
| POST | /adjudicacoes | resolve a dupla revisão |
| GET | /semanas/{s}/metricas | as quatro quantidades nomeadas, com intervalo, p ajustado, status e o grão declarado |
| GET | /semanas/{s}/matriz | matriz ponderada |
| GET | /semanas/{s}/escape | monitoramento do escape e MDE da semana |
| GET | /semanas/{s}/deriva | qui-quadrado e V de Cramér x semana base |
| GET | /semanas/{s}/operacao | pontos de operação com intervalo; só sob o escopo completo |
| POST | /versoes/{id}/aceite | teste de aceite em união-interseção |
| GET | /log/{objeto}/{id} | trilha de auditoria do objeto, com ator |
| GET | /relatorio | os três cenários por semana e acumulado |
| GET | /health | vivo ou não |

Erros: 400 para entrada inválida, 404 para o que não existe, 409 para documento já revisado e para operação pedida fora do escopo completo.

## Dados e experimento

O simulador gera cinco semanas de documentos fictícios (LGPD: nada real), com ruído de digitalização, variações de layout em todos os tipos e mais de um arquivo por documento.

| Semana | O que acontece | Versão da IA |
| --- | --- | --- |
| 48 | semana normal | v1 |
| 49 | um fornecedor muda o layout do holerite e parte dele chega parecendo extrato | v1 |
| 50 | a deriva continua | v1 |
| 51 | o dono da IA entrega a v2, que passa no teste de aceite; a semana traz uma variação que a v2 não viu | v2 |
| 52 | o ponto de operação muda (uma regra de severidade é desligada): as taxas condicionais deixam de ser comparáveis com as semanas anteriores, e a precisão incondicional continua | v2 |

**Para o experimento ser justo**

- v1 e v2 nos mesmos documentos da semana 51, com permutação pareada, e a v2 também em documentos no estilo da semana 48, para pegar piora nos outros tipos.
- O simulador gera a decisão de cada documento, nos três braços, e um rótulo do fluxo normal com sensibilidade e especificidade conhecidas, diferentes das do revisor cego. É isso que permite verificar se o estimador de dupla amostragem recupera a verdade. Erro humano simulado nos rótulos cegos (ex.: 2%).
- Cada documento pode ter mais de um arquivo, e o aceite automático só acontece quando todos passam, senão a simulação fica mais fácil que a realidade.
- Monte Carlo: repetir as cinco semanas com 200 sementes e medir a cobertura dos intervalos de desenho (deve ficar perto de 95%), o alarme falso na semana 48 e a chance de pegar a deriva na semana 49.
- O Monte Carlo mede também a cobertura do estimador de dupla amostragem, variando a qualidade do rótulo substituto; quantas semanas o monitoramento sequencial leva para pegar a deriva, contra o teste semanal; e a taxa de falsas descobertas acumulada ao longo das semanas sob BH.
- Semana 52: o painel marca as taxas condicionais como não comparáveis com as semanas anteriores, e a precisão incondicional segue comparável.

**O que medir:** horas e custo; precisão real (o simulador sabe a resposta) x estimada, com intervalo; erros que chegam ao processo nos três cenários; semana e número de revisões até o primeiro alerta; v1 x v2.

**Resultados do protótipo (versão antiga, duas semanas):** semana 48 com 99,4% de precisão na amostra e semana 49 com 93,7%, com alerta em Extrato bancário. O resto será medido. Tudo que for para a apresentação sai do analise.py, que grava em resultados/.

## Estrutura do repositório

```text
dona-norma/
├─ backend/
│  ├─ src/auditoria/
│  │  ├─ dominio/        # estatistica/ e modelos/, sem I/O
│  │  ├─ aplicacao/      # casos de uso
│  │  ├─ portas/         # interfaces
│  │  ├─ adaptadores/    # db, entrada, email, storage
│  │  ├─ api/            # FastAPI
│  │  └─ jobs/           # CLI e worker
│  ├─ tests/             # unit, integracao, simulacao
│  └─ alembic/
├─ simulador/            # a IA sob auditoria (simulada), fora do produto
├─ analise/              # analise.py e validar.py → resultados/
├─ frontend/             # React ou Python, depois
├─ docs/
├─ docker-compose.yml
├─ Makefile
└─ CHANGELOG.md
```

## Documentação do produto

| Documento | O que responde |
| --- | --- |
| README | o que é, um print e make demo |
| guia-do-usuario | o fluxo semanal do analista e do gestor |
| contrato-de-entrada | como qualquer IA se conecta, com exemplos |
| guia-de-metricas | cada métrica com exemplo numérico, o capítulo do livro e quando decidir; para cada estimando, a definição condicional explícita e o exemplo numérico de quando ele não vale; o grão de cada número |
| arquitetura | camadas, regra de dependência e os fluxos |
| adr/ | uma decisão por arquivo: camadas com portas, SQLAlchemy, sem LLM, sem retreino, potência no lugar de Cochran, escopo da amostra e os três braços, intervalo de desenho no lugar de Wilson no agregado, amostragem dupla para o rótulo do fluxo normal, BH no monitoramento e união-interseção no aceite, documento como unidade da amostra |
| referencia-da-api | /docs e openapi.json versionado |
| runbook | subir, job que falhou, reenviar e-mail, backup |
| limites-e-lgpd | o que o produto não mede, retenção, acesso e prazo dos links |
| resultados | o que o experimento mostrou, gerado pelo analise.py |
| CHANGELOG | versões no padrão Keep a Changelog |

Tudo publicado num site de documentação com MkDocs Material.

## Qualidade de engenharia

- **Testes:** estatística contra o statsmodels; propriedades com hypothesis (o intervalo contém p̂; a amostra menor fica contida na maior; o estimador corrigido fica em \[0, 1\]); estimador de dupla amostragem contra o valor verdadeiro do simulador; casos de uso com adaptadores em memória; API (a fila nunca devolve a saída da IA; revisão repetida dá 409; a rota de operação recusa fora do escopo completo); Monte Carlo marcado como lento.
- **CI no GitHub Actions:** ruff, mypy, import-linter, pytest com Postgres e docker build.
- **Dados de demo:** o comando auditoria seed roda o simulador das semanas 48 a 51 pelo contrato.
- **Um comando:** make demo.

## Plano de execução no VS Code

Cada fase termina com algo que roda e um teste passando, então dá para parar em qualquer uma.

1. **Fundação:** repositório, pyproject com uv, ruff, mypy, pre-commit, Docker Compose (api, db, mailpit) e /health.
2. **Domínio estatístico:** desenho estratificado por tipo × braço, alocação (mínimo por potência e Neyman com custo), intervalos de desenho com correção finita, Benjamini-Hochberg, qui-quadrado com V de Cramér, permutação e não inferioridade, todos com teste.
3. **Contrato e simulador:** contrato com decisão, confiança, previsão-sombra e versões do leitor e do motor; POST /predicoes; simulador dos três braços nas cinco semanas, com mais de um arquivo por documento.
4. **Sorteio e e-mail:** sortear\_lote com semente e hash, worker com APScheduler, e-mail só com o endereço da fila chegando no Mailpit.
5. **Revisão e métricas:** fila às cegas com sessão e link com prazo pela porta Storage, POST /revisoes, log de auditoria por objeto, amostragem dupla do braço encaminhado, dupla revisão com adjudicação, métricas, monitoramento do escape, deriva e alertas.
6. **Operação, aceite e relatório:** pontos de operação por configuração, aceite em união-interseção e o relatório dos três cenários.
7. **Validação e docs:** validar.py (Monte Carlo), analise.py, documentação e CI.
8. **Front e design:** por último, com você.

Sugestão de CLAUDE.md para a raiz do repositório:

```markdown
# Dona Norma
Produto que audita a qualidade de uma IA de documentos de terceiros. A IA não é o projeto.
- Backend Python 3.12, FastAPI, SQLAlchemy 2, Postgres, APScheduler. Sem n8n, sem LLM.
- Camadas: api/jobs -> aplicacao -> dominio. Domínio sem I/O e sem framework.
- Cada fórmula existe uma vez em dominio/estatistica. Não duplicar.
- Estrato = tipo previsto x braço da decisão. Precisão é incondicional; escape, descoberta falsa e recusa indevida são condicionais e nunca se chamam precisão.
- Aceite e deriva rodam sempre no incondicional. Ponto de operação só sob escopo completo.
- Métricas seguem Estatística Prática para Cientistas de Dados (O'Reilly); o que sai do livro está em docs/guia-de-metricas.md.
- Rodar: make demo. Testes: make test. Lint: make lint.
```

## Roteiro da apresentação

Cinco minutos, contados como história.

1. **Dor (40 s):** os dois fluxos de hoje. Sem IA, ninguém confere; com IA, o erro só aparece quando alguém reclama.
2. **Origem (20 s):** comecei com uma automação no n8n que sorteava a amostra para análise manual. Depois vi uma auditoria real que olhava um braço de três, e o braço que ninguém media era o que devolve documento ao cliente.
3. **Ao vivo (80 s):** previsões chegando pelo contrato, o plano da semana por tipo e braço, o e-mail no Mailpit, a revisão às cegas e a IA revelada só depois da resposta.
4. **Prova (60 s):** precisão incondicional com intervalo; Extrato bancário em alerta; a deriva aparece antes da revisão; o rótulo da mesa corrigido pela fatia cega; a v2 passa no teste de aceite.
5. **Ganho e regulação (50 s):** o par escape e horas humanas, e os pontos de operação com banda.
6. **Próximos passos (30 s):** auditoria de texto livre, curva contínua quando a decisão passar a ser por limiar, e uso com a Fila Inteligente.

**Gráfico principal:** a precisão incondicional semanal com a faixa do intervalo, a linha da meta e as marcas da deriva e da versão nova. Ao lado, o par (escape, horas humanas) por configuração do ponto de operação, cada ponto com seu intervalo. A pergunta nova que você responde é onde a IA deveria estar regulada, não só se ela está boa.

| Pergunta provável do CEO | Resposta curta |
| --- | --- |
| Onde está a IA no seu projeto? | A IA auditada é de terceiros. O meu projeto é a engenharia de qualidade dela: medir sem viés, detectar deriva e decidir se uma versão nova pode entrar. |
| Onde a IA deveria estar regulada? | O painel mostra o par escape e volume humano para cada configuração de regras, com intervalo. A escolha fica explícita e com evidência. |
| Por que auditar o que a IA já mandou para o humano? | Porque é lá que está o custo. Sem medir esse braço não dá para saber se a IA está sendo cautelosa demais, e é isso que decide quanto humano o processo precisa. |
| E o documento que a IA recusou sozinha? | É o braço mais sensível, porque o erro sai de casa e vira pedido de reenvio ao cliente. Ele é auditado como os outros, e em alerta a recusa automática é suspensa. |
| Dá para usar a conferência que o time já faz, em vez de pagar revisão nova? | Dá, e é o que o produto faz, com uma correção: essa conferência não é cega, então uma fatia pequena é revisada às cegas para medir o quanto ela desvia, e o número final sai corrigido. |
| Qual a diferença para a Fila Inteligente? | Não concorre com ela: é a camada que mede se ela, ou qualquer outra IA, continua acertando. |
| Quanto isso economiza? | Na simulação, 76% das horas numa semana de 2.250 documentos, sempre mostrado junto dos erros que passam. |
| Por que não conferir 10% fixo? | 10% é demais para tipos grandes e pouco para os pequenos; a amostra por potência, com mínimo por estrato, dá a certeza necessária com menos revisões. |
| E se o analista errar? | A revisão é às cegas e uma subamostra tem dupla revisão com adjudicação, que mede o teto do próprio sistema. |
| Quem responde quando um erro passa? | O órgão, com prova: cada semana tem amostra, revisão às cegas, intervalo e decisão registrados. Em alerta, o tipo é revisado inteiro. |
| Como provar isso ao Tribunal de Contas? | Trilha completa: semente revelada, configuração do dia, log por objeto com ator, revisões que só acrescentam registro e relatório semanal. |
| Os dados são reais? | Não, são fictícios de propósito (LGPD); o método é o mesmo com dados reais. |

## Riscos e limites

O maior risco é apresentar mais do que o projeto mede; a regra é só mostrar números que o analise.py produz.

| Risco | Como tratar |
| --- | --- |
| Dados sintéticos parecem fáceis demais | ruído de digitalização, variações de layout, mais de um arquivo por documento e uma deriva que a versão nova não viu; dizer que são sintéticos |
| Ler métrica condicional como se fosse da IA | o nome do estimando aparece no painel, e a comparação entre semanas com pontos de operação diferentes é bloqueada |
| Rótulo do fluxo normal pior do que se supõe | a sensibilidade e a especificidade dele são estimadas e mostradas; se caírem demais, o braço volta a depender só da fatia cega |
| Escape raro demais para detectar na semana | o poder semanal é declarado no painel, e a detecção vai para a janela móvel |
| Ampliar a amostra ao ver o resultado | a ampliação é estágio pré-especificado com gasto de α, nunca decisão no meio da semana |
| Empresa só libera o braço aceito | o escopo aceitos vira recorte rotulado escape condicional, e o ponto de operação fica bloqueado |
| Padrão-ouro herda a saída da IA | separar a origem da resposta esperada e reportar separado |
| Alarme falso por olhar tipos × braços toda semana | Benjamini-Hochberg, decisão só com amostra completa e taxa medida no Monte Carlo |
| Link do e-mail expor documento | o e-mail leva só o identificador e o endereço da fila; abrir exige sessão, e link que sai nasce com prazo |
| Demo falhar ao vivo | tudo local no Docker, sem internet |
| Escopo crescer e não fechar | cada fase já é demonstrável; parar na que estiver pronta |
| História diferente da inscrição | contar a evolução: automação no n8n virou produto em Python |

Em aberto: o formato e o prazo da etapa final do Futures ainda não foram confirmados.

## Design do front (para o fim)

O design fica com você, na última fase. Um designer de front avaliou os design systems da lista da Coded Themes e sugeriu um ponto de partida.

- **Escolha: Vuexy.** Já traz tabelas, gráficos, formulários e wizards, que cobrem o painel de métricas, a configuração e o teste de aceite. É o único da lista com kit em React (MUI) no mesmo visual do Figma.
- **Alternativa: Rocketboard.** Mais focado em gráficos, só em Figma; você montaria o React por conta própria.
- **Os outros ficam de fora:** kits mobile ou de marketing, dashboards temáticos com poucas telas e sem código, e opções desatualizadas ou em Vue.
- **Preço:** no ThemeForest, em 14/12/2026, o Figma sozinho custava US$ 29 e o pacote com código US$ 39. Preço muda; confira antes.
- **Não confirmado:** se o React é em TypeScript e o nível de acessibilidade. O kit é em Next.js; com Vite, dá para usar o MUI direto e aproveitar só o visual.

Para não parecer gerado por IA: base cinza com uma cor de destaque só, verde, amarelo e vermelho reservados para ok, atenção e alerta, sem gradientes nem ilustrações do template, tabelas compactas com números alinhados à direita e dados realistas na demo.

**Requisito dos gráficos.** Toda proporção aparece com banda de incerteza, todo número condicional aparece com o nome do estimando ao lado, e o poder da semana é mostrado como texto declarado, não como nota de rodapé. Se o Vuexy não desenhar banda de confiança nativamente, isso se resolve na biblioteca de gráfico, não na troca de template.

## Como este plano foi revisado

Quatro especialistas revisaram o plano: um engenheiro de IA (fronteira e contrato de entrada), uma analista de qualidade (fluxos e regras), uma cientista de dados (métricas alinhadas ao livro) e um engenheiro de software (arquitetura e código clean e DRY). Por último, um designer de front sugeriu o design system. Depois você acrescentou o funcionamento da IA em produção, o escopo da amostra por braço da decisão, a amostragem dupla do rótulo do fluxo e o ponto de operação, com as correções de método que isso pede.
