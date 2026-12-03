# Verificação dos 18 guias vitais (29 de novembro de 2026)

Os 18 guias marcados com `urgencia: vital` foram comparados com as fontes
abaixo. Os erros e as faltas foram corrigidos e cada guia passou para
`estado: fontes`. A página mostra «Verificado com fontes oficiais; ainda
falta a revisão por um profissional» e a lista de fontes.

**Isto não é uma revisão médica.** Antes de vender a pen, um médico ou
enfermeiro (de preferência com formação de formador INEM ou ERC) tem de ler
estes guias e as respostas da IA sobre estes temas. Quando o fizer, muda o
estado para `verificado`.

## Fontes usadas

- European Resuscitation Council, Guidelines 2025: Adult Basic Life Support
  (Resuscitation 2025;215:110771) e First Aid (Resuscitation 2025;215:110752).
  Resumos lidos em https://www.resus.org.uk/professional-library/2025-resuscitation-guidelines/adult-basic-life-support-guidelines
  e https://www.resus.org.uk/library/2025-resuscitation-guidelines/first-aid-guidelines
- AHA Guidelines 2025 (asfixia em grávidas e pessoas obesas): https://www.heart.org/en/affiliates/updated-cpr-guidelines-aim-to-save-more-lives
- Linha 1411: https://portugal.gov.pt/gc25/comunicacao/noticias/nova-linha-de-prevencao-do-suicidio-entra-em-funcionamento
- Linha SNS Grávida (808 24 24 24): https://portugal.gov.pt/gc24/comunicacao/noticias/linha-sns-gravida-ja-esta-disponivel
- E-REDES, distância a cabos caídos: https://www.e-redes.pt/en/prevent-electrical-hazards-in-public-places
- INEM e Centro de Informação Antivenenos (800 250 250)

## O que mudou em cada guia

| Guia | Mudanças |
| --- | --- |
| inconsciente-reanimacao | Ligar 112 logo que a pessoa não responde, sem esperar por confirmar a respiração (ERC 2025). Compressões de 5 a 6 cm, 100 a 120 por minuto. Ruídos e "suspiros" não contam como respirar. 30:2 para quem sabe; só compressões para quem não sabe. Posição lateral não se usa em traumatismos. Crianças e bebés. |
| engasgamento | Ordem ERC 2025: tossir, até 5 pancadas nas costas, até 5 compressões na barriga, ligar 112 e alternar. Grávidas e pessoas obesas: compressões no peito. Não meter os dedos às cegas. Ver o médico depois das compressões na barriga. |
| hemorragia | Ordem ERC 2025: pressão direta, compressa (hemostática se houver), ligadura, torniquete se a pressão não chegar. Torniquete 5 a 7 cm acima da ferida, nunca numa articulação, anotar a hora, não aliviar. Saiu a frase «não uses o torniquete como primeira opção». |
| alergia-grave | Adrenalina logo, segurar o tempo indicado na caneta; deitada, ou sentada com as pernas esticadas se lhe custar respirar; segunda dose aos 5 minutos na outra coxa; ir sempre ao hospital. |
| avc-enfarte | Ajudar a tomar o medicamento da angina, se for receitado. Aspirina de cerca de 300 mg mastigada em adultos sem alergia (ERC 2025), conforme o 112 disser. |
| afogamento | 5 insuflações e depois 30:2; secar o peito antes do desfibrilhador; evitar o arrefecimento; não carregar na barriga. |
| desmaio-choque | Manobras de contrapressão para evitar o desmaio (cruzar e apertar as pernas, pôr-se de cócoras, apertar as mãos). |
| choque-eletrico | Pelo menos 10 metros de um cabo caído (E-REDES); tratar qualquer cabo como se tivesse corrente; avisar a E-REDES. |
| queimaduras | Manter o resto do corpo quente durante o arrefecimento, sobretudo em crianças. |
| intoxicacao | Cáusticos: passar água pela boca e cuspir, não dar nada a beber sem indicação do CIAV ou do 112, nunca neutralizar. Sinais de sobredosagem de opioides. |
| saude-mental-crise | 1411 confirmado (24 horas, gratuito, desde 10 set 2025). Tirado o «opção 4» do SNS 24, que não foi possível confirmar. |
| criancas-doentes | Bebé com menos de 3 meses: nenhum medicamento sem falar com um médico. |
| gravidez-sinais | Linha SNS Grávida pelo 808 24 24 24 confirmada. Sem mudanças no texto. |
| convulsoes, monoxido-carbono, fuga-gas-quimico, falta-ar-tosse, sintomas-triagem | Sem erros encontrados; registadas as fontes. |

## Outras mudanças

- `servidor/triagem.py`: regra nova para «não respira» (começar logo as
  compressões); o texto da linha de apoio deixou de dizer «opção 4».
- `web/app.js`: mostra o estado e as fontes de cada guia.
- 9 perguntas novas na avaliação (grupo «27 Guias vitais (ERC 2025)»).

## O que o revisor profissional deve confirmar

1. Reanimação de crianças e bebés (15:2, 5 insuflações iniciais).
2. Compressões no peito do bebé engasgado: dois dedos (ERC) ou a base da mão
   (AHA 2025).
3. A frase sobre a aspirina na dor no peito, para uso por leigos em Portugal.
4. O que dizer sobre beber água depois de engolir um cáustico.
5. Os critérios de «liga 112» e «liga SNS 24» em `sintomas-triagem`,
   `criancas-doentes` e `gravidez-sinais`, e as regras de `servidor/triagem.py`.
