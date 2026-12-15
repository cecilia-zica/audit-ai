# Plano de implementação em 3 dias: Dona Norma (Softplan Futures)

Dec 14, 2026 · @Ceci

## Resumo

Meta: na quinta 17/12 você mostra ao CEO uma demo funcional da Dona Norma rodando no seu notebook, nas suas contas pessoais. Os documentos são reais e públicos, puxados por API, e a IA auditada é um modelo treinado de verdade. Não é deploy de produção.

- **Regra de ouro:** todo número na tela sai de código real rodando sobre documentos reais. O que não foi construído aparece como próximo passo num slide, nunca como tela falsa.
- **Tempo:** cerca de 14 h de código (seg à noite, ter, qua), mais 2 h se o agente entrar, e quinta só para ensaio.
- **Quem revisou:** um forward deployed engineer (corte de escopo, cronograma, demo) e um especialista de infra (ambiente, plano B, checklists). Onde os dois discordaram, a decisão está marcada.
- **Base:** o Plano do projeto. Este documento diz o que construir até quinta; o Plano do projeto continua sendo o produto completo.

## A narrativa GCP e Vertex AI faz sentido?

Faz, desde que ela seja contada como **arquitetura-alvo**, não como algo que já roda. A Dona Norma foi desenhado para não depender da IA nem da nuvem (o contrato de entrada é a única dependência), então mostrar onde cada peça ficaria na GCP reforça o desenho em vez de enfraquecer.

O cuidado é com a frase. Diga só o que você de fato fez e pode contar.

| Use | Evite |
| --- | --- |
| "Na empresa onde estagio a gente usa GCP. O que eu trouxe é uma versão adaptada, que roda fora de lá com documentos públicos e um modelo aberto. Em produção ela iria para o Vertex AI assim." | "Eu fiz isto no Vertex da empresa", se não fez. O CEO pode pedir para ver, e qualquer detalhe pode virar pergunta sobre dado de empresa. |
| Mostrar o diagrama de serviços da seção "Como seria no Vertex AI" | Nome de cliente, de sistema interno, número ou print do ambiente da empresa |
| "A demo roda local para não depender de rede" | Dizer que está em produção |

Se quiser que o agente rode no Vertex AI de verdade, troque a chave do AI Studio pelo Vertex do seu projeto pessoal da GCP. Isso tem custo e pede conta com faturamento, então para quinta eu não recomendo.

## Dados por API e uma IA de verdade

Com dado inventado e IA simulada a demo fica frágil. A troca abaixo deixa tudo real sem sair das suas contas pessoais nem do prazo.

| Peça | Antes | Agora |
| --- | --- | --- |
| Documentos | gerados por script | imagens reais de documentos escaneados, puxadas da API pública de datasets do Hugging Face (rota /rows) |
| IA auditada | classificador simulado | DiT, modelo da Microsoft já treinado em 400 mil documentos escaneados de 16 tipos, licença MIT, rodando na CPU do seu notebook atrás de uma API própria |
| Gabarito | erro simulado | o rótulo verdadeiro que vem com cada documento do dataset |
| Os três braços | regra inventada | a confiança do modelo: aceito acima de 0,90, encaminhado entre 0,60 e 0,90, recusado abaixo; os limiares são o ponto de operação e ficam na configuração |
| Semana 49 com problema | deriva fabricada | a mesma API, mas com 30% das imagens borradas e giradas antes de entrar no modelo, simulando um scanner com defeito; o acerto cai de verdade e a Dona Norma tem que pegar |

Como o dataset traz o rótulo certo de todos os documentos, a demo ganha a prova mais forte: a Dona Norma estima o acerto revisando só a amostra, e o acerto real, calculado sobre todos, aparece ao lado.

**O fluxo**

1. **ingestao.py** chama GET /rows em páginas de até 100 linhas, baixa as imagens e guarda em data/docs/. Os links de imagem do Hugging Face são assinados e expiram, a mesma ideia do link com prazo da Dona Norma.
2. **ia\_auditada/servico.py** é uma FastAPI na porta 8001 com POST /classificar: recebe a imagem e devolve tipo, confiança, braço, previsão-sombra e versão do modelo.
3. **enviar.py** manda cada documento para /classificar e entrega o resultado à Dona Norma por POST /predicoes. A Dona Norma não sabe que modelo é: só lê o contrato.
4. **Na demo**, as semanas 48 e 49 já estão no banco, classificadas em lote na segunda. Ao vivo você classifica 2 ou 3 documentos novos para mostrar a chamada acontecendo.

**Cuidados**

- **Tipos:** o dataset tem 16 tipos em inglês. Use 6 para a tela caber: nota fiscal (invoice), formulário (form), carta (letter), memorando (memo), currículo (resume) e orçamento (budget). Diga ao CEO que são tipos genéricos públicos e que na empresa entrariam os tipos de lá.
- **Subconjunto:** comece pelo jordyvl/rvl\_cdip\_100\_examples\_per\_class (1.600 documentos, 100 por tipo). Com 6 tipos isso dá 300 documentos por semana, então o sorteio revisa boa parte da semana; se a rota responder para um subconjunto maior, como o de 300 por tipo, prefira ele. Confira a licença na página do dataset antes de mostrar.
- **Não testei daqui:** o ambiente onde eu trabalho bloqueia a API do Hugging Face. Teste na segunda, antes de tudo. Se a rota /rows falhar, baixe o mesmo dataset com a biblioteca huggingface\_hub, que lê os arquivos parquet direto; continua sendo dado público puxado por API.
- **Velocidade:** classifique tudo uma vez, em lote, e guarde o resultado. Ao vivo, só 2 ou 3 chamadas.
- **Treinar um modelo próprio:** fora do escopo para quinta, porque pede dias e GPU. O DiT já é um modelo treinado; o seu projeto é auditar, não treinar. Se perguntarem: "a próxima versão pode trocar o DiT por um modelo ajustado aos documentos da empresa, e a Dona Norma continua igual".

## O agente investigador (stretch)

Faz sentido, no papel certo: o agente não decide nem calcula número. Ele investiga um alerta.

- **O que faz:** quando um tipo entra em alerta, você clica em Investigar. O agente chama a API da Dona Norma com três ferramentas (ler o alerta, listar as revisões discordantes, matriz de confusão do tipo) e escreve um diagnóstico curto: com quais tipos a IA confunde, em que braço, e que ajuste testar, por exemplo subir o limiar de aceite daquele tipo.
- **Modelo:** Gemini pela API do Google AI Studio, no plano gratuito, com chamada de função (gemini-2.5-flash-lite ou gemini-2.5-flash). Combina com a narrativa: na versão completa é o mesmo Gemini, no Vertex AI.
- **Regras:** todo número no texto vem das ferramentas, nunca do modelo; o texto aparece marcado como gerado por IA; no plano gratuito o Google pode usar o conteúdo para melhorar produtos, então só dados públicos, nunca dados da empresa.
- **Custo e plano B:** zero no plano gratuito, com cotas que aparecem no AI Studio. Guarde a resposta de um ensaio para mostrar se a internet ou a cota falhar.
- **Tempo:** cerca de 2 h. Entra só se quarta às 21h o resto estiver verde. Sem ele a demo continua completa.

Fontes, lidas em 14/12/2026: [rota /rows do Hugging Face](https://huggingface.co/docs/dataset-viewer/rows), [modelo DiT](https://huggingface.co/microsoft/dit-base-finetuned-rvlcdip), [subconjunto de 100 por tipo](https://huggingface.co/datasets/jordyvl/rvl_cdip_100_examples_per_class), [preços e plano gratuito do Gemini](https://ai.google.dev/gemini-api/docs/pricing).

## Corte de escopo

O Plano do projeto inteiro cabe em 6 a 8 semanas. Para quinta, fica assim.

| Faixa | O quê |
| --- | --- |
| Real, entra na demo | documentos reais puxados pela API do Hugging Face; IA auditada real (DiT) atrás da própria API, com os três braços pela confiança, previsão-sombra e versão; contrato Pydantic e POST /predicoes; sorteio por tipo × braço com tamanho por potência, mínimo por estrato e semente com hash; fila às cegas que só revela a IA depois da resposta; as quatro quantidades nomeadas com intervalo de desenho (logit estratificado com fpc); teste unilateral com Benjamini-Hochberg e status; deriva com qui-quadrado e V de Cramér; relatório dos três cenários; e-mail como página HTML só com o endereço da fila; script "estimado × real" |
| Simulado, e dito em voz alta | a maior parte das revisões (você revisa 1 ou 2 ao vivo; um botão completa o resto com o rótulo verdadeiro do dataset e 2% de erro humano simulado); o defeito de scanner na semana 49; o job semanal é um botão que chama o mesmo caso de uso que o agendador chamaria |
| Stretch, só se quarta às 21h estiver tudo verde | agente investigador de alertas com Gemini; link com prazo (token assinado que expira, 40 min); aceite de versão v1 × v2 por não inferioridade; estimador de Tenenbein no braço humano |
| Próximo passo, em slide | Postgres, Docker e Alembic; agendador; login real; log por objeto completo; dupla revisão com kappa; CUSUM ou SPRT com MDE; ponto de operação; semanas 50 a 52; vários arquivos por documento; Monte Carlo; design Vuexy; tudo da seção do Vertex |

## Stack da versão adaptada

Tudo nas suas contas pessoais. A internet só é usada na segunda, para puxar os documentos e baixar o modelo; na hora da demo tudo roda local, menos o agente, se ele entrar.

| Peça | Escolha para quinta | Na versão completa |
| --- | --- | --- |
| Ambiente | uv, Python 3.12 | igual |
| API | FastAPI + Pydantic v2 | igual |
| Banco | SQLite com SQLAlchemy 2.0 (create\_all) | Postgres (Cloud SQL na GCP) |
| Dados | API /rows do Hugging Face, com requests | documentos da empresa no Cloud Storage |
| IA auditada | transformers + torch na CPU, modelo DiT, atrás de FastAPI na porta 8001 | endpoint no Vertex AI |
| Estatística | numpy, scipy, statsmodels | igual |
| Painel | Streamlit + Plotly, consumindo a API | front com Vuexy |
| E-mail | página HTML (GET /semanas/{s}/email) | provedor de e-mail |
| Agente (stretch) | Gemini pela API do AI Studio, plano gratuito | Gemini no Vertex AI |
| Código | repositório no seu GitHub pessoal, com CI no GitHub Actions | igual |

Decisão entre os agentes: o de infra queria Postgres no Docker Compose; o de FDE, SQLite sem Docker. Fica SQLite, porque você disse que não precisa estar em produção e cada serviço a menos é um risco a menos ao vivo. O código lê só DATABASE\_URL e usa tipos portáveis, então trocar para Postgres depois é uma linha.

## Cronograma

Os horários supõem que você programa depois do estágio. Mude o relógio, mantenha os cortes.

**Segunda à noite (cerca de 4 h): fundação, dados e a IA de verdade**

1. **Repositório (1 h):** uv init, dependências, ruff, pre-commit, /health e os modelos predicao, lote, amostra e revisao. Pronto quando /docs abre.
2. **Dados e IA de verdade (3 h):** primeiro teste a rota /rows; depois ingestao.py puxa os 6 tipos e guarda; ia\_auditada/servico.py sobe o DiT na porta 8001; enviar.py classifica em lote e manda as semanas 48 e 49 por POST /predicoes, com o defeito de scanner em 30% da 49. Pronto quando GET /semanas mostra a contagem por tipo × braço.
3. **Corte:** se às 22h30 a rota /rows não respondeu, baixe o parquet pela huggingface\_hub; se o modelo não rodar até as 23h, volte ao classificador do protótipo sobre os documentos reais e siga.

**Terça (cerca de 5 h): estatística, sorteio e revisão**

1. **Estatística (2 h):** tamanho por potência, alocação, estimador ponderado com intervalo logit estratificado e fpc, Wilson dentro do estrato, teste unilateral, BH e qui-quadrado com V de Cramér. Pronto quando 6 testes passam (Wilson e BH contra o statsmodels; potência perto de 0,80 em 2.000 sorteios).
2. **Sorteio e e-mail (1 h):** POST /jobs/semanal, GET /semanas/{s}/plano e o e-mail como página HTML (GET /semanas/{s}/email), só com o endereço da fila e o hash da semente.
3. **Revisão (1,5 h):** fila às cegas, GET /documentos/{id} com a imagem, POST /revisoes e o botão de completar revisões, que usa o rótulo verdadeiro do dataset com 2% de erro humano simulado. Pronto quando há teste de que a fila nunca devolve a saída da IA nem o braço, e de 409 para revisão repetida.
4. **CI (15 min):** ruff, pytest e mypy só no domínio.
5. **Corte:** se às 22h30 a estatística não fechou, o V de Cramér sai da demo e vira próximo passo; o resto segue.

**Quarta (cerca de 4,5 h, antes e depois da mentoria das 17h): métricas, painel e ensaio**

1. **Métricas (2 h):** GET /semanas/{s}/metricas, /deriva e /relatorio, mais o script checar\_demo.py, que põe lado a lado o acerto estimado pela amostra e o acerto real sobre todos os documentos. Pronto quando o script imprime as duas colunas para as duas semanas. Se numa semana o real cair fora do intervalo, isso acontece cerca de 1 vez em 20 com 95% de confiança, e é uma boa resposta se perguntarem.
2. **Painel (2,5 h):** Streamlit com três abas: Plano e revisão; Métricas (precisão com banda, linha da meta, status e o nome de cada estimando ao lado do número); Cenários.
3. **21h, congelamento:** o que estiver verde entra. Stretch só se sobrar, nesta ordem: o agente investigador (2 h) e depois o link com prazo.
4. **Fechamento (1 h):** make demo do zero, cópia do banco pronto (demo\_backup.db), vídeo de 5 min e prints do plano B, git tag demo-v1.

**Quinta (antes do compromisso das 8h e depois dele): nada de código novo**

1. Dois ensaios cronometrados.
2. Slides: implementado × próximo passo, e o diagrama do Vertex AI.
3. Plano B testado com a internet desligada.

## Estrutura do repositório

```
dona-norma/
  pyproject.toml  Makefile  .env.example
  src/dona-norma/dominio/estatistica.py   # só funções puras
  src/dona-norma/dominio/contrato.py      # Pydantic
  src/dona-norma/aplicacao/casos.py       # ingerir, sortear_lote, revisar, metricas, deriva, relatorio
  src/dona-norma/adaptadores/db.py
  src/dona-norma/adaptadores/email_html.py
  src/dona-norma/api.py
  ia_auditada/ingestao.py   # GET /rows do Hugging Face -> data/docs/
  ia_auditada/servico.py    # FastAPI :8001, POST /classificar com o DiT
  ia_auditada/enviar.py     # classifica em lote e faz POST /predicoes
  agente/investigar.py      # stretch: Gemini com ferramentas que chamam a API
  painel/app.py
  scripts/checar_demo.py
  tests/
```

## Comandos

```make
dados:       ## segunda, uma vez só: puxa os documentos e classifica as semanas 48 e 49
	uv run python -m ia_auditada.ingestao --tipos invoice form letter memo resume budget
	uv run python -m ia_auditada.enviar --semanas 48 49 --defeito-49 0.3
demo:        ## sobe a IA auditada, a API e o painel
	uv run uvicorn ia_auditada.servico:app --port 8001 &
	uv run uvicorn norma.api:app --port 8000 &
	uv run streamlit run painel/app.py
semana:      ## sorteio + e-mail
	curl -fsX POST localhost:8000/jobs/semanal
checar:      ## só fale na demo os números que isto imprimir
	uv run python scripts/checar_demo.py
restaurar:   ## plano B em 5 segundos
	cp demo_backup.db demo.db
test:
	uv run pytest -q
```

No Windows, rode pelo WSL2.

## Como seria no Vertex AI

A versão adaptada troca cada peça da nuvem por uma local. Na GCP, o desenho fica assim. A documentação da Google hoje chama o Vertex AI de Gemini Enterprise Agent Platform em várias páginas; o nome Vertex AI continua sendo o mais reconhecido.

*Diagram: Dona Norma na GCP (A Dona Norma na GCP: a IA auditada à esquerda, o projeto no meio)*

| Peça da Dona Norma | Na demo | Na GCP |
| --- | --- | --- |
| IA auditada | DiT rodando local atrás de POST /classificar | modelo no Vertex AI atrás de um endpoint (um Gemini multimodal ou um classificador próprio) |
| Arquivos dos documentos | pasta local, preenchida pela API do Hugging Face | Cloud Storage |
| Link com prazo | token assinado (stretch) | URL assinada V4 do Cloud Storage, que aceita até 7 dias; a Dona Norma usa de 15 min a 24 h |
| Entrada das previsões | POST /predicoes | a mesma rota, ou previsões gravadas no BigQuery e lidas pelo contrato |
| API da Dona Norma | uvicorn no notebook | Cloud Run |
| Banco | SQLite | Cloud SQL para Postgres |
| Job semanal | botão | Cloud Scheduler chamando a rota no Cloud Run |
| Versões do leitor | campo no contrato | Vertex AI Model Registry; a versão do motor de regras vem do repositório |
| Agente investigador | Gemini pela API do AI Studio (stretch) | Gemini no Vertex AI, com as mesmas ferramentas |
| Segredos | .env | Secret Manager |
| Trilha de acesso | log\_auditoria | log\_auditoria + Cloud Audit Logs |

O que a GCP já oferece e onde a Dona Norma entra:

- **Model Monitoring:** acompanha deriva e skew das entradas de modelos tabulares e alerta quando passam de um limiar. É o equivalente da nossa deriva sem rótulo.
- **Gen AI evaluation service:** avalia um modelo contra um conjunto fixo. É a bancada, o laboratório.
- **O que falta e a Dona Norma traz:** o acerto em produção, estimado por amostra às cegas com intervalo; os três braços da decisão; a correção do rótulo do fluxo; e o aceite de versão por não inferioridade. Frase para o CEO: "o Vertex diz se a entrada mudou; a Dona Norma diz se a IA continua acertando, com prova".

Fontes, lidas em 14/12/2026: [URL assinada, validade máxima](https://docs.cloud.google.com/storage/docs/access-control/signed-urls), [Model Monitoring](https://docs.cloud.google.com/vertex-ai/docs/model-monitoring/overview), [Gen AI evaluation service](https://docs.cloud.google.com/vertex-ai/generative-ai/docs/models/evaluation-overview).

## Roteiro da demo (5 min)

1. **A dor (40 s):** os dois fluxos de hoje, em slide.
2. **A origem (20 s):** a automação no n8n que virou produto.
3. **Ao vivo (1 min 20 s):** a IA auditada, um modelo de verdade, classifica 2 documentos novos pela API; aba Plano com N × n por tipo × braço e as horas; botão Sortear e enviar; o e-mail só com o link da fila e o hash da semente; você revisa 1 documento às cegas e só então a IA aparece; botão de completar revisões.
4. **A prova (1 min 10 s):** na semana do defeito de scanner, um tipo em alerta com intervalo e p ajustado por BH; a deriva marcada antes de qualquer revisão; a taxa de escape com o nome do estimando; a linha "estimado pela amostra × real sobre todos". Se o agente entrou, um clique em Investigar.
5. **O ganho (50 s):** horas do manual × horas da amostra, sempre ao lado dos erros que passam.
6. **Próximo passo (40 s):** o diagrama do Vertex AI e a frase "troco a IA, o painel não muda".

Os números do roteiro (volume da semana, tipo em alerta, horas) saem das semanas que você montar na segunda com os documentos reais. Na quarta, fale só o que o checar\_demo.py imprimir. O formato e a duração da etapa final ainda não foram confirmados; o roteiro supõe 5 minutos.

## Riscos ao vivo e plano B

| Risco | Plano B |
| --- | --- |
| Ambiente quebra (porta ocupada, venv, atualização) | tudo no seu notebook, offline; vídeo de 5 min aberto numa aba |
| A API do Hugging Face ou o modelo falham ao vivo | tudo já baixado e classificado na segunda; ao vivo são só 2 ou 3 chamadas locais; se falharem, siga com as semanas prontas |
| O sorteio muda o resultado e o alerta some | semente fixa na demo (o hash continua aparecendo) e demo\_backup.db pronto |
| O agente não responde (internet ou cota) | resposta salva de um ensaio, mostrada como "exemplo de ontem" |
| Pergunta sobre o que não foi feito | slide implementado × próximo passo e a tabela de perguntas do Plano do projeto; responder com o método, sem inventar número |
| Estourar o tempo | abas abertas antes, botão de completar revisões; se passar de 2 min 20 s no ao vivo, pular para Métricas |
| Internet do local | só o agente usa internet; o resto, gráficos e fontes ficam locais |

## Checklists

**Quarta à noite**

- [ ] make demo do zero e um ensaio cronometrado, duas vezes
- [ ] checar\_demo.py verde e números do roteiro anotados
- [ ] git tag demo-v1 e CI verde
- [ ] plano B testado sem internet
- [ ] vídeo e prints gravados
- [ ] atualizações do sistema adiadas e carregador na mochila

**Uma hora antes**

- [ ] notebook na tomada e não perturbe ligado
- [ ] make demo rodando; abas abertas: painel, /docs da Dona Norma, /docs da IA auditada, terminal com fonte grande
- [ ] zoom do navegador em 125% e teste na tela compartilhada
- [ ] wifi desligado e o fluxo inteiro uma vez
- [ ] vídeo do plano B aberto e minimizado

## O que reaproveitar do protótipo

Copie para o repositório novo, sem mexer na pasta original.

- **classificador.py:** sai como IA, porque o DiT entra no lugar. Fica a regra de braço por confiança e a previsão-sombra, e ele vira o plano B se o modelo não rodar.
- **gerar\_dados.py:** sai, porque os documentos vêm da API. Aproveite só a ideia de deriva, agora como defeito de scanner na semana 49.
- **Wilson já testado** e o truque de embaralhar uma vez por estrato e pegar o prefixo, que garante a amostra menor dentro da maior.
- **semanal.py:** o texto do e-mail, agora renderizado como página HTML.
- **A página do documento e os testes da API.**
- **Descartar:** Cochran, a versão da API no navegador e o painel HTML antigo; o Streamlit sai mais rápido.
