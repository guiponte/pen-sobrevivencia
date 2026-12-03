# Verificação dos temas novos (2 de dezembro de 2026)

## O problema

Nos testes, a IA respondia mal a perguntas sobre temas sem guia:

- Pneu: disse que não tinha informação.
- Cano rebentado e nós: respondeu com guias que não serviam (o kit de emergência, por exemplo).
- Pesca: acabou a mandar ligar para o SNS 24.
- Ciberataque, tempestade solar e seca: respostas parciais.

## O que foi feito

Nove guias novos:

| Guia | Conteúdo | Estado |
|---|---|---|
| `carro-avarias` | segurança na estrada, mudar o pneu, cabos da bateria (ordem de ligar e desligar), pegar de empurrão (só caixa manual) | rascunho |
| `reparacoes-casa` | cano rebentado em 6 passos (fechar a água, cortar a luz em segurança, esvaziar, remendo com fita ou borracha), fugas pequenas, canos congelados | rascunho |
| `pesca-sobrevivencia` | lei (licença, apanha à mão), pescar sem cana, anzol improvisado, marisco e avisos de toxinas do IPMA, segurança na água | fontes |
| `caca-abate` | lei (carta de caçador), abate rápido de galinha e coelho, preparar a carne, cuidados de saúde | rascunho |
| `nos-cordas` | lais de guia, volta redonda com dois cotes, volta do fiel, nó de escota, esticar uma corda | rascunho |
| `ciberataque` | serviços em baixo por um ataque grande, burlas que aparecem logo a seguir (conselhos do CNCS) | fontes |
| `conta-pirateada` | o que fazer quando é o teu aparelho ou a tua conta que foram atacados | fontes |
| `tempestade-solar` | efeitos que o IPMA descreve e o que fazer | fontes |
| `seca` | medidas da APA, poupar e reutilizar água, cortes | fontes |

## Erros apanhados nos testes e corrigidos

- **Cano rebentado:** o modelo trocou "corta a eletricidade" por "liga o disjuntor".
  - O guia passou a dizer "baixa o interruptor geral do quadro (para baixo é desligado)".
  - A avaliação proíbe "liga o disjuntor".
- **Cano rebentado:** o remendo ficava de fora porque o prompt só aceita 3 a 6 passos e o remendo estava numa secção à parte.
  - A secção foi reescrita em 6 passos, com o remendo incluído.
- **Ciberataque:** a resposta a "nada funciona" misturava os passos de quem foi pirateado (mudar palavras-passe, ligar ao banco).
  - Esses passos passaram para um guia separado, `conta-pirateada`.
- **Mexilhões:** a resposta misturava linhas de pesca e esquecia as toxinas.
  - A secção de marisco ficou numerada, com o IPMA e as toxinas na primeira frase.
- **SMS do banco a pedir o código:** ia para o guia errado.
  - Foram acrescentadas palavras-chave ao guia de ciberataque.

## Números

- Pesquisa: 194 de 194.
- Triagem: 58 de 58.
- Respostas: 288 de 295. As 7 falhas são antigas e não estão ligadas a estes temas.

## O que falta

Os guias em rascunho (carro, canos, caça, nós) precisam de revisão por:

- um mecânico,
- um canalizador,
- um caçador ou veterinário,
- alguém de escalada ou vela.
