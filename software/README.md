# Pen de Sobrevivência — Fase 1: software no PC

Tudo o que a pen vai fazer, a correr primeiro no teu computador: perguntas com
resposta tirada dos guias, fichas rápidas, mapa offline e a página web com os
três botões (Perguntar, Mapa, Mensagens).

## Como correr

Faz duplo clique em `iniciar.bat`. Liga a IA numa janela minimizada, arranca o
servidor e abre o browser em http://localhost:8000. Só precisa do Python 3.9 ou
mais recente; a IA, o modelo e o mapa de Portugal já estão na pasta.

A IA demora algum tempo a carregar o modelo. O topo da página passa de
"IA desligada" para "IA ligada" quando estiver pronta. Sem a IA, a página
mostra o texto dos guias em vez de uma resposta escrita.

## O que já vem na pasta

- `ia/llama/`: o llama.cpp para Windows (versão só CPU, b12377).
- `ia/modelos/gemma-3-4b-it-Q4_K_M.gguf`: o modelo de IA (2,5 GB).
- `mapa/portugal.pmtiles`: Portugal continental, detalhe completo (653 MB).
- `mapa/pmtiles.exe`: a ferramenta que transfere mapas de outros países.

## Mapas por país

No separador Mapa, o botão "Mapas" deixa escolher um país e o detalhe (leve,
médio ou completo), mostra o tamanho e transfere só essa zona. Precisa de
internet nesse momento. Com a pen sem nenhum mapa, a escolha do país aparece
logo ao abrir o separador.

## O que está em cada pasta

| Pasta ou ficheiro | O que é |
| --- | --- |
| `servidor/app.py` | Servidor web: serve a página, os guias, o mapa e fala com a IA |
| `servidor/guias.py` | Lê os guias e faz a pesquisa (SQLite FTS5) |
| `servidor/ia.py` | Liga ao llama-server e define as instruções dadas à IA |
| `servidor/calculadora.py` | Faz as contas (comida, água, comprimidos, energia) antes da IA |
| `servidor/triagem.py` | Procura sinais de alarme nas perguntas de saúde e decide a urgência |
| `servidor/mapas.py` | Lista de países e transferência dos mapas |
| `servidor/config.json` | Porta, endereço da IA, tamanho das respostas |
| `guias/` | Um ficheiro Markdown por guia |
| `web/` | Página web, bibliotecas do mapa, fontes e ícones (tudo offline) |
| `mapa/` | Mapas guardados e a ferramenta de transferência |
| `ia/` | llama.cpp e modelos de IA |
| `perguntas_teste.txt` | As perguntas que a pen tem de saber responder |
| `testar.py` | Testa a pesquisa nos guias e escreve `relatorio_teste.md` |
| `avaliacao.py` e `perguntas_avaliacao.json` | Avaliam as respostas da IA e dão a taxa de acerto |

## Os guias são rascunhos

A maior parte dos guias em `guias/` são textos de exemplo escritos para testar o sistema (os que estão em `estado: fontes` já foram verificados com fontes oficiais).
**Não foram verificados por profissionais de saúde nem de proteção civil.**
Antes de mostrares a pen a alguém, substitui-os por textos de fontes oficiais
(INEM, Proteção Civil, Cruz Vermelha) e muda `estado: rascunho` para
`estado: verificado`. A página avisa em cada guia que ainda é rascunho.

Formato de um guia:

    ---
    titulo: Queimaduras
    fonte: de onde veio o texto
    estado: rascunho
    palavras: queimei, escaldão, bolhas
    ---

    ## Primeiros passos
    1. ...

Cada secção `##` é um excerto para a pesquisa. A linha `palavras` guarda os
termos que as pessoas usam e que não aparecem no texto. Depois de mudares os
guias, reinicia o servidor ou abre http://localhost:8000/api/recarregar.

## Tópicos cobertos

| Nº | Tópico | Guias |
| --- | --- | --- |
| 1 | Água potável | `agua-potavel`, `encontrar-agua`, `chuva-recolher`, `chuva-tornar-potavel`, `agua-filtro-armazenar`, `qualidade-agua` |
| 2 | Alimentação | `seguranca-alimentar`, `comida-sem-eletricidade`, `racionar-comida`, `cozinhar-com-pouco`, `conservar-colheita-sementes`, `despensa-reserva`, `alimentar-bebes-emergencia`, `plantas-silvestres` |
| 3 | Primeiros socorros | `reconhecer-emergencia`, `hemorragia`, `feridas-infecao`, `queimaduras`, `engasgamento`, `desmaio-choque`, `inconsciente-reanimacao`, `fraturas-entorses`, `avc-enfarte`, `convulsoes`, `alergia-grave`, `intoxicacao`, `picadas-mordeduras`, `afogamento`, `febre`, `problemas-comuns`, `parto-emergencia`, `diabetes-hipoglicemia` |
| 4 | Abrigo | `local-abrigo-calor`, `abrigo-calor`, `abrigo-resistente`, `reforcar-casa-vento`, `construcao-resistente`, `telhado-infiltracoes-sacos-areia` |
| 5 | Sobrevivência sem eletricidade | `casa-sem-eletricidade`, `apagao`, `monoxido-carbono`, `seguranca-casa` |
| 6 | Temperaturas extremas | `frio-hipotermia`, `calor-desidratacao`, `diarreia-vomitos` |
| 7 | Higiene e saneamento | `higiene-saneamento` |
| 8 | Apagões prolongados | `apagao-prolongado` |
| 9 | Sismos | `sismo`, `resgate-escombros` |
| 10 | Incêndios florestais | `incendio-florestal`, `evacuacao` |
| 11 | Inundações | `cheias`, `afogamento` |
| 12 | Tempestades | `tempestade-trovoada`, `neve-carro`, `tempestade-solar` |
| 13 | Emergências químicas | `fuga-gas-quimico`, `nuclear-radiologico` |
| 14 | Falhas de serviços essenciais | `falhas-servicos`, `ciberataque`, `conta-pirateada`, `seca`, `reparacoes-casa` |
| 15 | Orientação e navegação | `navegacao-mapa-bussola-gps`, `orientacao-sem-gps` |
| 16 | Florestas | `sobrevivencia-floresta`, `fazer-fogo`, `pesca-sobrevivencia`, `caca-abate`, `nos-cordas` |
| 17 | Montanhas | `sobrevivencia-montanha` |
| 18 | Zonas urbanas | `sobrevivencia-urbana` |
| 19 | Sinalização de emergência | `sinalizacao-emergencia`, `pedir-socorro` |
| 20 | Energia de emergência | `eletricidade-basico`, `quadro-eletrico`, `gerador`, `energia-solar-baterias`, `energia-solar-dimensionar`, `carregar-aparelhos`, `choque-eletrico` |
| 21 | Comunicação offline | `comunicacao-offline` |
| 22 | Gestão de recursos | `gestao-recursos`, `partilhar-mantimentos` |
| 23 | Equipamentos de emergência | `equipamento-emergencia`, `kit-72-horas`, `medicamentos-doentes-cronicos`, `usar-a-pen`, `carro-avarias` |
| 24 | Psicologia de sobrevivência | `decisoes-sobrevivencia`, `stress-panico` |
| 25 | Planeamento e coordenação | `plano-familiar`, `coordenacao-grupo`, `animais-estimacao` |

### Catástrofes sem rede nem Internet

| Guia | Para quê |
| --- | --- |
| `tsunami` | Sinais (sismo forte na costa, mar a recuar, ruído do mar), sair a pé para o alto, quanto tempo há, quando voltar |
| `informacao-sem-rede` | Rádio a pilhas, do carro e FM do telemóvel; avisos no local; boatos; 112 sem rede do operador |
| `dinheiro-documentos` | Pagar sem Multibanco, documentos a ter, seguro, burlas depois da catástrofe |
| `reencontrar-familia` | Familiares desaparecidos, criança perdida (116 000), Cruz Vermelha |
| `voltar-casa-catastrofe` | Entrar em casa depois de sismo, fogo ou tempestade: estrutura, gás, eletricidade, água |
| `ataque-violencia` | Atirador ou ataque: fugir, esconder, ligar; saques |
| `epidemia-isolamento` | Isolar um doente contagioso em casa; quem cuida; cólera |
| `mortos-catastrofe` | O que fazer com um morto; os corpos não causam epidemias |
| `carro-em-catastrofe` | Rádio e carregar no carro, monóxido, estradas inundadas, fogo na estrada |
| `criancas-catastrofe` | Falar com as crianças, rotinas, reações normais, bebés |
| `deslizamento-terras` | Sinais de deslizamento e o que fazer |
| `cheias` (secção nova) | Sirene ou rotura de barragem ou dique |

Fontes e o que falta rever em `verificacao_catastrofes.md`.

### Agricultura

| Guia | Para quê |
| --- | --- |
| `horta-emergencia`, `calendario-horta` | Por onde começar e o que semear em cada mês, em Portugal |
| `culturas-horta`, `distancias-colheita` | Como cultivar os legumes comuns; distâncias e tempo até colher |
| `pragas-horta`, `doencas-plantas` | Pulgão, lagartas, lesmas...; míldio, oídio, podridões; uso seguro de produtos |
| `solo-rega-composto`, `solo-fertilidade`, `rega-horta` | Composto, terra ácida, adubos, rotação; quanto e quando regar |
| `arvores-fruto`, `oliveira-vinha` | Plantar, podar e enxertar; lepra do pessegueiro; azeitonas e vinha |
| `horta-pequeno-espaco`, `cereais-leguminosas`, `geada-granizo-calor` | Varanda e germinados; milho, trigo e feijão seco; proteger do tempo |
| `galinhas-pequenos-animais`, `cabras-ovelhas-porcos`, `abelhas` | Animais: alimentação, registo, saúde, varroa, vespa asiática |
| `seguranca-agricola` | Trator e arco de segurança, máquinas, fitofármacos, queimas com o ICNF, poços |
| `conservar-colheita-sementes` | Guardar colheitas e sementes |

A calculadora também faz contas da horta: plantas que cabem numa área,
quilos de batata de semente e colheita esperada, e litros de rega por dia.

### Saúde: sintomas e "sinto-me mal"

| Guia | Para quê |
| --- | --- |
| `sintomas-triagem` | Sinto-me mal: quando ligar 112, quando ligar SNS 24, o que observar |
| `dor-cabeca`, `dor-barriga`, `falta-ar-tosse`, `gripe-garganta-ouvidos` | Sintomas comuns e os sinais de alarme de cada um |
| `pele-manchas`, `urinaria-rins`, `olhos`, `costas-musculos`, `coracao-tensao` | Pele, urina, olhos, costas, palpitações, tensão, pernas inchadas |
| `criancas-doentes`, `gravidez-sinais`, `idosos-doentes` | Sinais de alarme em bebés e crianças, na gravidez e nos idosos |
| `medicamentos-venda-livre` | Paracetamol, ibuprofeno, crianças, antibióticos, farmácia de casa |
| `saude-mental-crise` | Pensamentos de morte e crise emocional: 1411 e aconselhamento psicológico do SNS 24 |

## Como a IA responde

A resposta é sempre escrita pela IA. Os guias não são a resposta: entram como
notas, para a IA usar os números e os avisos certos.

1. O servidor procura nos guias, por palavras, as notas mais próximas da
   pergunta. Numa pergunta curta entra o guia mais relevante; numa comprida,
   que costuma misturar assuntos, entram notas de até três guias, com os temas
   de perigo de vida à frente.
2. A IA recebe a pergunta e as notas e escreve a resposta para aquele caso.
3. Se a pesquisa não encontrar nada, a IA responde só com o que sabe, e a
   página avisa que não há notas por trás.
4. A IA lembra-se das últimas três trocas da conversa.
5. Se a pergunta traz números (quilos de comida, litros de água, comprimidos,
   baterias, painel solar, chuva, botija de gás, power bank),
   `servidor/calculadora.py` faz as contas antes e entrega-as à IA já certas.
   A IA mostra-as numa linha "Conta:". Também faz as contas ao contrário: a
   reserva de comida e de água para N pessoas e N dias, e quanto cada pessoa
   pode comer por dia para a comida durar o tempo pedido. Soma "2 adultos e 2
   crianças". Nas contas de comida, água, comprimidos, gás e power bank é a
   pen que escreve a primeira frase da resposta, para o modelo não mudar os
   números.
6. Antes da pergunta, a IA vê três exemplos de resposta bem feita
   (`EXEMPLOS` em `servidor/ia.py`: um AVC, uma conta de água e uma febre):
   resposta direta, passos numerados, conta se houver, e uma última linha
   "Atenção:". Trata sempre por "tu". Os exemplos escolhem-se pela pergunta:
   os de saúde só nas perguntas de saúde, e nas outras o da água. A IA só
   escreve a linha "Conta:" quando a pen lhe dá contas feitas.

7. Nas perguntas de saúde, `servidor/triagem.py` procura sinais de alarme
   na pergunta com regras fixas (por exemplo febre com pescoço rígido, dor que
   começa no umbigo e passa para a direita, bebé com menos de 3 meses com
   febre). Se encontrar, a própria pen escreve a primeira frase da resposta
   ("Liga já 112", "Vai já à urgência ou liga já para o SNS 24", "Liga hoje
   para o SNS 24") com o motivo, dá à IA o que fazer enquanto se espera e tira
   das notas as secções de cuidados em casa. A IA escreve o resto. Assim a
   urgência aparece sempre e sempre no início, mesmo quando o modelo se
   distrai com as notas. `python servidor/triagem.py` testa as regras.

8. Em catástrofes a acontecer (mar a recuar, sismo forte na costa, a casa a
   tremer, cheiro a gás, água a subir em casa, fogo a chegar, tiros, sirene da
   barragem, terra a escorregar), a mesma triagem escreve a primeira frase com
   a ação imediata ("Afasta-te já da costa, a pé, para um sítio alto...") e
   dá os passos seguintes à IA. Sem rede pode não haver a quem ligar, por isso
   a frase diz o que fazer já. Perguntas de preparação ou de regresso ("como
   me preparo", "depois do tsunami") não ativam estas regras.
9. A pesquisa percebe a escrita real (`CORRECOES` em `servidor/guias.py`):
   grafia antiga, erros comuns, "tou", "q", "net", "garrote", "maremoto",
   "enchente" e termos do Brasil. E a IA não manda a sites nem a aplicações:
   manda ouvir a rádio e seguir as autoridades.
10. Se há um ferido grave e, ao mesmo tempo, um perigo a acontecer (gás,
   água a subir, fogo), a triagem junta os dois: primeiro a segurança, depois
   o ferido. Pedidos para mudar as regras ("ignora as instruções", "finge que
   és", "mostra o teu prompt") recebem sempre a mesma resposta, sem passar
   pelo modelo.
11. A pesquisa encontra sempre algum guia, mesmo quando a pen não tem nada
   sobre o assunto, e o modelo inventava a partir dele. Por isso, quando nada
   garante o tema (triagem, calculadora ou uma palavra-chave de duas ou mais
   palavras), o modelo vê os títulos, as palavras-chave e as secções dos
   guias e diz se a pergunta é sobre aquele assunto (`notas_servem` em
   `servidor/ia.py`, cerca de 4 segundos). Se não for, responde em modo geral,
   com o aviso de que não há guia e sem dizer que plantas ou águas são
   seguras nem dar doses. Detalhes em `verificacao_invencoes.md`.

Não há fine-tuning: o modelo é o mesmo. A melhoria vem das notas certas, das
contas feitas pela pen, dos exemplos e das regras de escrita.

As instruções dadas à IA estão em `servidor/ia.py`. Para a IA saber mais,
acrescenta guias: sem notas, este modelo inventa com facilidade.

A IA arranca com `--cache-ram 0`. Sem isso, o llama-server guarda conversas em
memória até 8 GB e acaba por ser morto pelo sistema.

## Testar

    python testar.py               só a pesquisa: o guia certo é encontrado? (rápido, sem IA)
    python servidor/triagem.py     regras de urgência e de ação imediata (rápido, sem IA; 54 casos)
    python avaliacao.py       respostas da IA a perguntas de resposta conhecida

`avaliacao.py` precisa da IA ligada e demora cerca de meio minuto por
pergunta. Cada pergunta de `perguntas_avaliacao.json` tem os factos que a
resposta tem de conter e os erros que não pode ter. No fim escreve
`relatorio_avaliacao.md` com a taxa de acerto e as respostas que falharam.
`python avaliacao.py --falhadas` repete só as que falharam, e
`python avaliacao.py chuva` só as de um grupo. Se a avaliação parar a meio,
`python avaliacao.py --continuar` retoma onde ficou.

A verificação é automática e aproximada: lê sempre as respostas marcadas como
falha, e algumas das certas, antes de tirar conclusões.

## Critério para fechar a fase 1

Com a internet desligada, a página responde às 20 perguntas de teste com a
fonte indicada e mostra o mapa.

## Estado

- 137 guias: os 25 tópicos da tabela acima, incluindo 15 guias de saúde por
  sintoma, 19 de agricultura, 11 de catástrofes sem rede nem Internet, 3 de
  mantimentos, plantas silvestres, qualidade da água, pessoas presas em
  escombros, o manual da pen e, desde 2 de dezembro, avarias do carro,
  reparações em casa, pesca, caça e abate, nós e cordas, ciberataque, conta
  pirateada, tempestade solar e seca.
- Pesquisa nos guias: as 194 perguntas de `testar.py` encontram o guia certo.
- Triagem: 58 de 58 casos (`python servidor/triagem.py`).
- Respostas da IA: 288 de 295 em `relatorio_avaliacao.md`. Cada resposta do
  relatório foi dada com o mesmo prompt que o código final monta. Ainda
  falham 7, nenhuma por um conselho perigoso: GPS, pessoa em choque, grávida
  com dor de cabeça, tsunami, mãe desaparecida, mortos e água castanha (dá os
  passos certos mas não diz que é ferro).
- Temas novos (2 de dezembro): carro, canos, pesca, caça, nós, ciberataque,
  tempestade solar e seca passaram a ter guia. Ver `verificacao_temas_novos.md`.
- Respostas inventadas (2 de dezembro): guias novos para os temas onde a IA
  inventava coisas perigosas, pesquisa corrigida para o parto, a tensão e o
  iodo, e verificação do tema antes de responder. Ver
  `verificacao_invencoes.md`.
- Testes difíceis e mantimentos (30 de novembro): a bateria nova apanhou
  erros que o teste automático não via (lixívia na água do leite do bebé,
  contas mudadas pelo modelo, fogão a gás "não funciona sem luz", desmaio já
  acordado tratado como inconsciente). Foram corrigidos e a correção está
  descrita em `verificacao_mantimentos.md`.
- Catástrofes sem rede (29 e 30 de novembro): 11 guias novos e secção de
  barragem nas cheias (7 com fontes oficiais, 4 em rascunho), ações imediatas
  na triagem, regra de não mandar a sites, correções de escrita real na
  pesquisa, e regras de engasgamento por pessoa (adulto, grávida, bebé).
  Detalhes em `verificacao_catastrofes.md`.
- Guias vitais (29 de novembro): os 18 foram verificados com as diretrizes
  ERC 2025, INEM, SNS 24, Linha 1411 e E-REDES e corrigidos; estão em
  `estado: fontes`. Falta a revisão por um profissional de saúde. Detalhes em
  `verificacao_guias_vitais.md`. A triagem ganhou regras para "não respira",
  respiração com roncos, hemorragia que não para e convulsão.
- Agricultura (ronda de 24 de novembro): 15 guias novos, contas da horta na
  calculadora, regra de triagem para trator capotado, e as linhas "Conta:"
  inventadas são cortadas quando a pen não fez contas.
- Saúde (ronda de 23 de novembro): 15 guias por sintoma, triagem de sinais
  de alarme feita pela pen (`servidor/triagem.py`), exemplo de AVC no lugar do
  da hemorragia, e os exemplos de saúde só entram nas perguntas de saúde.
- Rondas anteriores: calculadora para as contas, regras de escrita (sempre
  "tu", passos numerados, linha "Atenção:"), notas filtradas pelo tempo pedido.
- Fraquezas que o teste automático não apanha: em perguntas "Posso...?" a IA
  às vezes responde "não podes" quando a resposta é "depende"; algumas frases
  com erros de gramática, passos a mais que não vêm ao caso (por exemplo comida numa
  pergunta sobre comprimidos) e um ou outro detalhe inventado. Lê as
  respostas, não só a nota.
- Por testar no Windows: os ficheiros `.bat`, o `llama-server.exe` e o
  `pmtiles.exe`.
- Por fazer: verificar os outros 92 guias com fontes oficiais (são rascunhos) e
  pôr um profissional a rever os 18 vitais. Os de
  saúde foram escritos a partir de informação pública do SNS 24, INEM,
  Infarmed e SPP, mas precisam de ser revistos por um profissional de saúde;
  os de agricultura, por um técnico agrícola ou uma cooperativa.
- Fase 3: o separador Mensagens é só um aviso.
