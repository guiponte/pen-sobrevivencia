---
titulo: Dimensionar um sistema solar pequeno
fonte: Rascunho de exemplo, por verificar. Substituir por texto de fonte técnica ou oficial.
estado: rascunho
palavras: quantos painéis, watts de painel, painel solar preciso, que bateria preciso, dimensionar, mppt, pwm, controlador de carga, inversor, horas de sol, secção do cabo, fusível, sistema solar, kit solar, autonomia
---

# Dimensionar um sistema solar pequeno

## 1. Somar o consumo diário
Para cada aparelho, multiplica os watts pelas horas de uso por dia e soma tudo. Exemplo: 3 lâmpadas LED de 10 W durante 5 horas (150 Wh), 2 telemóveis (30 Wh) e um rádio (20 Wh) dão 200 Wh por dia.

## 2. Escolher a bateria
Bateria (Wh) = consumo diário × dias de autonomia ÷ parte utilizável. Parte utilizável: 0,5 nas de chumbo e 0,8 nas LiFePO4. Para 200 Wh por dia e dois dias sem sol, com chumbo: 200 × 2 ÷ 0,5 = 800 Wh, ou seja, uma bateria de 12 V com cerca de 70 Ah.

## 3. Escolher o painel
Em Portugal conta com 4 a 5 horas de sol útil por dia no verão e 2 a 3 no inverno. Painel (W) = consumo diário ÷ horas de sol ÷ 0,7, para contar com as perdas. Para 200 Wh no inverno: 200 ÷ 2,5 ÷ 0,7, cerca de 115 W. Um painel de 120 a 150 W chega.

## 4. Controlador de carga
É obrigatório entre o painel e a bateria. Corrente do controlador = potência do painel ÷ tensão da bateria, com 25 % de folga: 150 W ÷ 12 V = 12,5 A, logo um controlador de 20 A. O tipo MPPT aproveita mais 15 a 30 % do painel do que o PWM, sobretudo com frio e com painéis de tensão alta.

## 5. Inversor
Só é preciso para aparelhos de 230 V. Escolhe-o pela soma dos watts ligados ao mesmo tempo, com folga. Os de onda sinusoidal pura servem para tudo; os de onda modificada podem estragar motores e eletrónica. Um inversor ligado gasta energia mesmo sem carga: desliga-o quando não for preciso.

## 6. Fusíveis e cabos
Põe um fusível no fio positivo, junto à bateria, em cada circuito. Fusível = corrente máxima × 1,25. Em 12 V as correntes são altas e os cabos têm de ser grossos e curtos: até 3 metros, 2,5 mm² para 10 A, 6 mm² para 20 A e 16 mm² para 50 A. Um inversor de 1000 W puxa mais de 80 A da bateria.

## Orientação do painel
Virado a sul, inclinado cerca de 30 a 35 graus, sem sombras. Uma sombra pequena numa célula corta muito a produção do painel inteiro.
