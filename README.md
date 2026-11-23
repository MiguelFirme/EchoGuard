# EchoGuard — radar ultrassônico com Arduino Uno

Sentinela ultrassônico didático: o servo varre o ambiente, procura objetos a até 50 cm e, ao encontrar um, faz uma varredura curta ao redor dele para acompanhar sua posição. Quando perde o objeto, volta à busca ampla.

## Componentes

- 1 Arduino Uno e cabo USB
- 1 sensor ultrassônico HC-SR04
- 1 servo posicional de aproximadamente 180° (por exemplo, SG90)
- Fonte de 5 V adequada à corrente do servo, fios e suporte para fixar o sensor ao braço

> **Premissa:** “motor” aqui significa servo posicional. Um motor DC ou motor de passo precisa de outro circuito de acionamento e de outro código.

## Ligações

| Componente | Terminal | Arduino / alimentação |
| --- | --- | --- |
| HC-SR04 | VCC | 5 V |
| HC-SR04 | GND | GND |
| HC-SR04 | TRIG | D8 |
| HC-SR04 | ECHO | D7 |
| Servo | Sinal | D9 |
| Servo | Alimentação | 5 V da fonte do servo |
| Servo | GND | GND da fonte do servo **e** GND do Arduino |

O servo pode puxar corrente suficiente para reiniciar o Uno. Use uma fonte de 5 V apropriada para ele e mantenha **todos os GNDs em comum**. Não conecte o servo a uma tensão acima da especificada pelo fabricante. Confira a pinagem e a polaridade do seu modelo antes de energizar.

## Arquivos

| Caminho | Função |
| --- | --- |
| `EchoGuard.ino` | Inicializa a comunicação serial e executa a sentinela. |
| `src/Config.h` | Pinos, ângulos, limite de detecção e tempos de operação. |
| `src/RadarScanner.h/.cpp` | Controla a busca, o acompanhamento, o servo e o ultrassom. |

## Compilar e executar

1. Abra `EchoGuard.ino` na Arduino IDE. A pasta do projeto precisa continuar com o nome `EchoGuard`.
2. Selecione a placa **Arduino Uno** e a porta serial correspondente.
3. A biblioteca **Servo** faz parte das bibliotecas padrão da Arduino IDE; instale-a pelo Gerenciador de Bibliotecas caso sua instalação não a inclua.
4. Envie o sketch para a placa e abra o Monitor Serial em **115200 baud**.

Também é possível compilar pelo Arduino CLI, se instalado:

```sh
arduino-cli compile --fqbn arduino:avr:uno .
arduino-cli upload --fqbn arduino:avr:uno --port PORTA .
```

Substitua `PORTA` pela porta identificada no seu computador (por exemplo, `COM3`).

## Como funciona

O sensor mede a distância a cada passo do servo. Na busca, confirma um possível alvo com uma segunda leitura no mesmo ângulo; ambas precisam estar a até 50 cm. No acompanhamento, o servo varre uma janela de 18° para cada lado do ângulo estimado e recentraliza essa janela nos ângulos que detectaram o objeto. Após duas passagens sem detecção, volta a buscar no arco inteiro.

O Monitor Serial mostra apenas um resumo por segundo, em **115200 baud**:

```text
Sentinela iniciado | Alcance do alvo: 50 cm
BUSCANDO | Angulo: 84 graus | Distancia: sem leitura valida
RASTREANDO | Alvo: 96 graus | Distancia: 35.2 cm
```

`sem leitura valida` significa que não houve eco dentro do tempo limite ou que a distância ficou fora da faixa configurada (2 a 400 cm). `kAngleStepDeg` controla o passo do servo, `kSettleTimeMs` define quanto ele espera antes de medir e `kStatusIntervalMs` controla apenas a frequência das mensagens. O limite de detecção está em `kDetectionRangeCm`.

O código preserva os limites de 0° a 180° ajustados no projeto. Se o seu servo fizer força nos extremos, reduza esses limites em `src/Config.h` (por exemplo, para 15° a 165°). O HC-SR04 tem feixe largo e pode confundir objetos próximos ou perder um alvo que se mova rápido; o acompanhamento é uma estimativa horizontal, não uma identificação individual de objetos.
