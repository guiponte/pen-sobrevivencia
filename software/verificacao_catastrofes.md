# Catástrofes sem rede nem Internet: guias novos e fontes (29 nov 2026)

## Pontos críticos analisados

Coisas que as pessoas precisam de saber quando não há rede, Internet, Multibanco
nem quem atenda, e que a pen ainda não cobria (ou cobria só de passagem):

| Ponto crítico | O que faltava | Onde ficou |
| --- | --- | --- |
| Tsunami depois de um sismo na costa | Só uma linha no guia do sismo | `tsunami` (novo, vital) |
| Saber o que se passa sem Internet, boatos | Só "ouve a rádio" espalhado | `informacao-sem-rede` (novo) |
| Pagar sem Multibanco, documentos, burlas | Só uma linha no kit | `dinheiro-documentos` (novo) |
| Família separada, criança perdida, desaparecidos | Só o ponto de encontro | `reencontrar-familia` (novo) |
| Voltar a casa depois de sismo, fogo ou tempestade | Só depois da cheia | `voltar-casa-catastrofe` (novo) |
| Ataque, atirador, saques | Nada | `ataque-violencia` (novo, vital) |
| Epidemia e doente contagioso em casa | Nada | `epidemia-isolamento` (novo) |
| Mortos numa catástrofe | Nada (e o mito das epidemias) | `mortos-catastrofe` (novo) |
| O carro como rádio, carregador e abrigo; água na estrada | Disperso | `carro-em-catastrofe` (novo) |
| Crianças assustadas | Só uma palavra no stress | `criancas-catastrofe` (novo) |
| Deslizamentos e derrocadas | Nada | `deslizamento-terras` (novo) |
| Rotura de barragem ou dique | Nada | secção nova em `cheias` |

## Estado de cada guia

| Guia | Estado | Fontes usadas |
| --- | --- | --- |
| `tsunami` | fontes | Folheto de tsunami ANEPC/Proteção Civil (2025); perguntas frequentes de tsunami da CM Lisboa; Caderno Técnico PROCIV 28 |
| `informacao-sem-rede` | fontes | DECO Proteste depois do apagão de 2025 (Renascença, RTP); Governo, PTRR (3 mar 2026) sobre o papel da rádio; notícias sobre o 112 sem SIM |
| `dinheiro-documentos` | fontes | DECO Proteste (kit, abr 2026); reportagens do apagão de 28 abr 2025 (Correio da Manhã, DN) |
| `reencontrar-familia` | fontes | CICV, Restabelecimento de Laços Familiares; contacto da Cruz Vermelha Portuguesa na rede Family Links; gov.pt sobre o 116 000 |
| `ataque-violencia` | fontes | PSP, "Fugir, proteger, ligar" (Renascença, Observador) |
| `epidemia-isolamento` | fontes | DGS, orientação 010/2020 e recomendações de 2022 para infeções respiratórias; folheto "Como ficar em casa" (CIG) |
| `mortos-catastrofe` | fontes | OMS (riscos dos cadáveres; perguntas frequentes), OPAS, comunicado CICV/FICV/OMS, manual de gestão de cadáveres |
| `voltar-casa-catastrofe` | rascunho | Folhetos ANEPC de sismos e de gás; Proteção Civil de Loures. Falta uma fonte oficial para o regresso depois de incêndio |
| `carro-em-catastrofe` | rascunho | Recomendações gerais (ANEPC, FEMA). Falta fonte portuguesa para a água na estrada e para o carro cercado pelo fogo |
| `criancas-catastrofe` | rascunho | Princípios gerais de primeiros socorros psicológicos (Cruz Vermelha, UNICEF, OMS). Falta fonte |
| `deslizamento-terras` | rascunho | Defesa Civil (Brasil) e FICV. Falta fonte da ANEPC |
| `cheias`, secção da barragem | (guia ainda rascunho) | Guia de PEI de barragens da ANEPC (zona de autossalvamento); curso LNEC/ANA (chegada em menos de meia hora) |

## Para o revisor confirmar

1. Tsunami: a frase "mais de um minuto" e os 35 a 45 minutos até ao Bugio vêm da CM Lisboa para um sismo como o de 1755; noutros sítios pode ser menos.
2. 112: o texto diz que funciona sem saldo e sem SIM através de qualquer operador com rede no local, mas não sem rede nenhuma. Confirmar com a ANACOM ou o MAI.
3. Ataque: a PSP diz "fugir, proteger, ligar"; o guia usa "esconder" para a segunda fase, por ser mais claro.
4. Carro na água: "cerca de 30 cm põem muitos carros a flutuar" é da FEMA (12 polegadas). Confirmar se há número português.
5. Carro cercado pelo fogo: confirmar com a ANEPC se a recomendação é a mesma (deitar no chão do carro, tapado com manta de lã ou algodão).
6. Cruz Vermelha Portuguesa: o telefone 213 913 925 vem da página Family Links do CICV; confirmar se é o do serviço de Restabelecimento de Laços Familiares.

## Mudanças na IA

- **Ações imediatas na triagem** (`servidor/triagem.py`): tsunami (mar a recuar, sismo forte na costa, aviso), sismo a acontecer, cheiro a gás, água a subir em casa, fogo a chegar, ataque, sirene ou rotura de barragem e deslizamento. A pen escreve a primeira frase (o que fazer já, não um número de telefone) e dá os passos seguintes à IA. As regras de saúde continuam primeiro: um ferido grave vem antes. Padrões com "!" excluem preparação e regresso ("como me preparo", "depois do tsunami"). 54 casos no autoteste.
- **Regra de escrita nova**: a pessoa pode estar sem rede nem Internet, por isso a IA não manda a sites nem a aplicações; manda ouvir a rádio e seguir as autoridades.
- **Escrita real na pesquisa** (`CORRECOES` em `servidor/guias.py`): grafia antiga (electricidade, infecção), erros comuns (hemoragia, convulcao, infarto, queimadora), escrita de mensagem (tou, q, pq, n), sinónimos (maremoto, enchente, garrote, net, caixa multibanco) e termos do Brasil (celular, geladeira).
- Os exemplos de saúde (AVC, febre) já não entram nas ações de catástrofe, e a linha em que o modelo repete a frase da pen é cortada.
- **Engasgamento por pessoa**: três regras de triagem (grávida ou pessoa muito forte, bebé, adulto ou criança), que vêm antes da regra "não respira". Numa urgência sem bebé, a secção dos bebés sai das notas. Na avaliação, o modelo tinha mandado fazer compressões com dois dedos a uma grávida engasgada; agora as três perguntas de engasgamento passam.
- **Regressão apanhada**: uma regra de ação imediata que estava sempre no prompt fazia o modelo saltar os passos em perguntas sem nada a ver (por exemplo, a lona). Agora esse bloco só entra no prompt quando há uma ação imediata.

## Resultados (30 nov 2026)

- Triagem: 54 de 54 casos (`python servidor/triagem.py`).
- Pesquisa: 146 de 146 (`python testar.py`).
- Respostas: 220 de 226 (`relatorio_avaliacao.md`). Grupo 28 (catástrofes sem rede): 19 de 22. Grupo 29 (escrita real): 7 de 7.

