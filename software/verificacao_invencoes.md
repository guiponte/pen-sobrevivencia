# Respostas inventadas: o que se corrigiu (2 dez 2026)

## O problema

Numa sonda de 120 perguntas novas sobre 14 áreas, a IA respondeu mal a 15 de 18 perguntas sobre temas fracos. Quando a pen não tinha guia sobre o assunto, a pesquisa encontrava sempre algum guia parecido nas palavras, e o modelo inventava a partir dele. Exemplos:

| Pergunta | O que a IA disse | Porquê |
| --- | --- | --- |
| Que plantas selvagens posso comer? | Ruibarbo, açafrão, amor-perfeito | Usou o calendário da horta |
| Posso comer bolotas? | O texto sobre venenos para cães | Não havia guia |
| A água cheira a ovo podre | Uma dose de lixívia inventada | Usou o guia de doenças das plantas |
| Ficou alguém soterrado | Tirar os escombros com uma pá | Não havia guia |
| Um morcego mordeu-me | Não falou de raiva | O guia não falava de raiva |
| Trabalho de parto sem ambulância | Só "liga 112" | Não encontrou o guia do parto |
| Sem os comprimidos da tensão | "Repõe os comprimidos" | Foi parar ao guia de inventário |
| Devo tomar iodeto de potássio? | Falou de hipotiroidismo | Foi parar ao guia de pragas da horta |
| O que é o estado de emergência? | "Quando a pessoa perde a consciência" | Usou o guia do desmaio |
| Como mudo um pneu? | "Se tiveres falta de ar, liga 112" | Usou o guia da falta de ar |
| Como uso a pen sem telemóvel? | Inventou como funciona | Não havia manual |

## O que se fez

1. **Guias novos com fontes:**
   - `plantas-silvestres`: a regra "só com certeza absoluta"; embude, cicuta e dedaleira; cogumelos; bolotas e como tirar os taninos; CIAV 800 250 250.
   - `qualidade-agua`: água branca, castanha, com cheiro a cloro, a ovo podre e a combustível; quando não beber.
   - `resgate-escombros`: o que fazer, o que não tirar, o membro esmagado (síndrome de esmagamento), e se és tu que estás preso.
   - `usar-a-pen`: o manual da própria pen.
   - Secção nova sobre cães desconhecidos, morcegos e raiva em `picadas-mordeduras`.
2. **Pesquisa corrigida** para o parto, os comprimidos da tensão e da epilepsia, o iodeto de potássio, as mordeduras e os cogumelos comidos.
3. **Verificação do tema** (`notas_servem` em `servidor/ia.py`):
   - Quando nada garante o tema (nem a triagem, nem a calculadora, nem uma palavra-chave de duas ou mais palavras), o modelo vê os títulos, as palavras-chave e as secções dos guias e diz se a pergunta é sobre aquele assunto. Se não for, a pen responde em modo geral, com o aviso de que não há guia.
   - Foram testadas duas versões:

     | Versão | Perguntas sem guia apanhadas | Perguntas com guia que perdiam o guia |
     | --- | --- | --- |
     | Severa | 17 de 20 | 8 % |
     | Escolhida | 9 de 18 | 0 de 85 |

     Escolheu-se a que nunca tira o guia a uma pergunta boa.
4. **Regras novas no modo geral:**
   - nunca dizer que uma planta, um cogumelo, um fruto ou um animal selvagem se pode comer, nem que uma água se pode beber sem tratar;
   - não dar doses de medicamentos nem quantidades de lixívia;
   - dizer quando não sabe.

## O que ainda falta

- Metade das perguntas sem guia continua a passar a verificação e a ser respondida a partir de um guia que não serve (por exemplo, o cano rebentado e os nós). Não são temas de perigo de vida, mas a resposta pode não fazer sentido.
- Continua sem guia: carro (pneu, bateria), reparações em casa, pesca, caça e armadilhas, nós e cordas, assuntos legais (estado de emergência, requisição de bens, apoios, seguros, óbitos), ciberataques e tempestades solares.
- A lista de plantas fáceis de reconhecer e as partes da água de poço e do cheiro a ovo podre precisam de revisão por um especialista.

## Resultados (2 dez 2026)

- Grupo 31 da avaliação (temas onde inventava): 15 de 18. Falham a água castanha (passos certos, sem dizer que é ferro), o cano rebentado e os nós (a verificação deixou passar e a resposta usou um guia que não serve).
- Perguntas sem guia que agora vão para o modo geral: pneu (passos razoáveis), pesca e estado de emergência (respostas vagas mas sem perigo).
- Avaliação inteira: 271 de 280. Pesquisa: 170 de 170. Triagem: 58 de 58.

