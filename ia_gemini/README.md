# ia_gemini — a segunda IA sob auditoria

Esta pasta **não faz parte da Dona Norma**. Ela é uma segunda IA de documentos, igual
à da pasta `ia_auditada/`, só que atrás da API do Gemini em vez de um modelo local.

Ela existe por um motivo só: provar a tese do produto.

> Troco a IA, o painel não muda.

## Por que uma pasta separada

A Dona Norma audita uma IA de terceiros. Se a segunda IA morasse dentro do produto,
a frase acima viraria propaganda. Morando fora, com rota própria, ela é demonstrável:

```
ia_auditada/  →  POST :8001/classificar  →  {tipo, confianca, versao_leitor, versao_motor}
ia_gemini/    →  POST :8002/classificar  →  {tipo, confianca, versao_leitor, versao_motor}
                                                        │
                                   a Dona Norma lê os dois do mesmo jeito,
                                   porque a resposta tem a mesma forma
```

Mesma rota, mesmos campos, porta diferente. A Dona Norma não tem como saber qual
das duas respondeu — e é justamente isso que o contrato de entrada garante.

## Os três arquivos

| Arquivo | O que faz | Por que é separado |
| --- | --- | --- |
| `cliente.py` | A chamada HTTP crua ao Gemini | É o único módulo que fala com a rede. Trocar de provedor mexe só aqui. |
| `classificador.py` | Traduz a resposta do Gemini para a forma que a Dona Norma entende | É onde mora a decisão de produto: o que conta como resposta válida. |
| `servico.py` | FastAPI na porta 8002 | Espelho do serviço do DiT. Dez linhas. |

Nenhuma dependência nova: `requests` já estava no projeto. Não uso o SDK oficial
porque a chamada REST tem quinze linhas, e um SDK seria mais uma biblioteca para
manter atualizada em troca de nada.

## Como rodar

```bash
export GEMINI_API_KEY="sua-chave"          # https://aistudio.google.com/apikey
uv run uvicorn ia_gemini.servico:app --port 8002
```

Para comparar as duas IAs no mesmo documento:

```bash
curl -sF arquivo=@data/docs/Dte00241.jpg localhost:8001/classificar   # DiT local
curl -sF arquivo=@data/docs/Dte00241.jpg localhost:8002/classificar   # Gemini
```

O modelo padrão é `gemini-2.5-flash-lite`, do plano gratuito. Para trocar:
`export GEMINI_MODELO=gemini-2.5-flash`.

## O cuidado que não pode ser esquecido

**A confiança do DiT e a confiança do Gemini não são a mesma quantidade.**

| | DiT | Gemini |
| --- | --- | --- |
| De onde vem a confiança | softmax sobre as classes do treino | o modelo escreve um número porque foi perguntado |
| É probabilidade calibrada? | aproximadamente sim | **não** |
| Dá para usar o mesmo limiar? | — | **não** |

Por isso `versao_motor` grava `confianca-autorrelatada-v1`, e não o mesmo valor do
DiT. Na Dona Norma isso tem consequência direta: o ponto de operação de um leitor
nunca vale para o outro, e a comparação entre os dois roda no **incondicional**
— a precisão sobre a população inteira pontuada — nunca nas taxas por braço, que
são condicionais ao limiar vigente.

Essa é a diferença entre dizer "o Gemini é melhor" e conseguir provar.

## Limites declarados

- **Não testado contra a API ao vivo.** O código foi escrito para o formato
  documentado da API; a primeira chamada real ainda não foi feita. Rode o `curl`
  acima antes de contar com ele numa demonstração.
- **Plano gratuito guarda o conteúdo.** No tier gratuito o Google pode usar o que
  é enviado para melhorar produtos. Por isso aqui só entram documentos públicos do
  dataset RVL-CDIP, nunca documento de cliente.
- **Depende de internet.** O DiT roda local; este não. Numa demonstração ao vivo,
  ele é o item que cai primeiro se a rede falhar — tenha uma resposta salva.
