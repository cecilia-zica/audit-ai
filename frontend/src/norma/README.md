# A personagem

Tudo que faz a Dona Norma existir na tela mora aqui. Antes estava espalhado entre
`componentes/` e `dominio/`, e quem mexia numa fala tinha que adivinhar em qual dos
dois procurar.

## O que é cada arquivo

| arquivo | o que faz |
|---|---|
| `falas.ts` | **O que ela diz.** Puro: não conhece React, rede nem componente. Recebe os fatos de uma tela e devolve as falas |
| `DonaNorma.tsx` | **O rosto.** Quatro quadros, animação de boca, repouso sempre serena ou satisfeita |
| `CorpoDaNorma.tsx` | **O corpo inteiro**, escolhido pelo progresso da fila |
| `PalcoDaNorma.tsx` | **O gatilho.** `useRelatarFatos` é como cada tela entrega os seus números; o palco decide quando ela fala |
| `SeloDaSemana.tsx` | O selo que fecha uma fatia revisada |

## As regras que valem aqui

**Ela nunca inventa número.** As falas recebem os fatos que a tela já tinha, nunca
buscam nada. Se um número não está na tela, ela não fala dele.

**Em repouso ela é serena ou satisfeita, nunca atenta.** Boca redonda parada se lê como
careta, não como preocupação. Quando uma linha é alerta, a seriedade está nas palavras,
e os dois quadros de boca aberta só são alcançáveis pelo ciclo de fala.

**Sem zoom e sem mudar enquadramento enquanto fala.** A boca para antes do balão sumir.

**Ela pode falar no modo ilustrativo**, e nesse caso diz que os números são ilustrativos.

## Onde os desenhos ficam

`public/norma/` tem os quatro quadros de rosto, e `public/norma/corpo/` as quatro poses
de corpo inteiro. Os recortes saem direto da folha de poses, com o alfa que ela já traz:
passar por remoção de fundo comeu o rosto na pose comemorando, e o backup do que havia
antes está em `public/norma/_backup-corpo-15dez/`.
