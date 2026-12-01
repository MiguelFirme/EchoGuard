# EchoGuard — radar ultrassônico com Arduino Uno

Sentinela ultrassônico didático: o servo varre o ambiente, procura objetos a até 20 cm e, ao encontrar um, faz uma varredura curta ao redor dele para acompanhar sua posição. Quando perde o objeto, volta à busca ampla. Um LCD 16×2 I²C mostra o estado mesmo sem o computador.

## Componentes

- 1 Arduino Uno e cabo USB
- 1 sensor ultrassônico HC-SR04
- 1 servo posicional de aproximadamente 180° (por exemplo, SG90)
- 1 LCD 16×2 com adaptador I²C (endereço 0x27)
- 1 LED e 1 resistor de 220 Ω para indicar objeto próximo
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
| LCD I²C | VCC | 5 V |
| LCD I²C | GND | GND comum |
| LCD I²C | SDA | A4 |
| LCD I²C | SCL | A5 |
| LED | Ânodo (perna longa) | D6 através do resistor de 220 Ω |
| LED | Cátodo (perna curta) | GND comum |

O servo pode puxar corrente suficiente para reiniciar o Uno. Use uma fonte de 5 V apropriada para ele e mantenha **todos os GNDs em comum**. Não conecte o servo a uma tensão acima da especificada pelo fabricante. Confira a pinagem e a polaridade do seu modelo antes de energizar.

## Arquivos

| Caminho | Função |
| --- | --- |
| `EchoGuard.ino` | Inicializa a comunicação serial e executa a sentinela. |
| `src/Config.h` | Pinos, ângulos, limite de detecção e tempos de operação. |
| `src/RadarScanner.h/.cpp` | Controla a busca, o acompanhamento, o servo e o ultrassom. |
| `src/LcdDisplay.h/.cpp` | Mostra o resumo do estado no LCD 16×2. |
| `diagram.json`, `wokwi.toml`, `libraries.txt` | Circuito e configuração da simulação Wokwi. |
| `visualizador/` | Tela do sonar para o PC, feita com HTML, CSS e JavaScript. |
| `desktop/` | Versão de desktop em Python, com acesso direto à porta COM. |

## Compilar e executar

1. Abra `EchoGuard.ino` na Arduino IDE. A pasta do projeto precisa continuar com o nome `EchoGuard`.
2. Selecione a placa **Arduino Uno** e a porta serial correspondente.
3. Instale as bibliotecas **Servo** e **LiquidCrystal I2C** pelo Gerenciador de Bibliotecas da Arduino IDE. Esta versão do LCD usa `LiquidCrystal_I2C.h`.
4. Envie o sketch para a placa e abra o Monitor Serial em **115200 baud**.

Também é possível compilar pelo Arduino CLI, se instalado:

```sh
arduino-cli compile --fqbn arduino:avr:uno .
arduino-cli upload --fqbn arduino:avr:uno --port PORTA .
```

Substitua `PORTA` pela porta identificada no seu computador (por exemplo, `COM3`).

## Como funciona

O sensor mede a distância a cada passo do servo. Na busca, confirma um possível alvo com uma segunda leitura no mesmo ângulo; ambas precisam estar a até 20 cm. No acompanhamento, o servo varre uma janela de 18° para cada lado do ângulo estimado e recentraliza essa janela nos ângulos que detectaram o objeto. Após duas passagens sem detecção, volta a buscar no arco inteiro.

O LED de alerta acende assim que uma leitura válida fica **abaixo de 20 cm** e apaga quando a leitura é de 20 cm ou mais, ou quando não há eco válido. Ele responde a cada medição, independentemente do estado de busca/rastreamento e do modo da saída serial.

O Monitor Serial mostra apenas um resumo por segundo, em **115200 baud**:

```text
Sentinela iniciado | Alcance do alvo: 20 cm
BUSCANDO | Angulo: 84 graus | Distancia: sem leitura valida
RASTREANDO | Alvo: 96 graus | Distancia: 18.2 cm
```

`sem leitura valida` significa que não houve eco dentro do tempo limite ou que a distância ficou fora da faixa configurada (2 a 400 cm). `kAngleStepDeg` controla o passo do servo, `kSettleTimeMs` define quanto ele espera antes de medir e `kStatusIntervalMs` controla apenas a frequência das mensagens. O limite de detecção está em `kDetectionRangeCm`.

O código preserva os limites de 0° a 180° ajustados no projeto. Se o seu servo fizer força nos extremos, reduza esses limites em `src/Config.h` (por exemplo, para 15° a 165°). O HC-SR04 tem feixe largo e pode confundir objetos próximos ou perder um alvo que se mova rápido; o acompanhamento é uma estimativa horizontal, não uma identificação individual de objetos.

## LCD 16×2 I²C

O LCD apresenta o mesmo resumo do Monitor Serial, adaptado às duas linhas de 16 caracteres. Durante a busca, a primeira linha mostra `BUSCANDO A:84` e a segunda mostra `Dist: 18.2 cm` ou `Sem eco valido`. Durante o rastreio, mostra `RASTREANDO A:96` e a última distância do alvo. A tela é atualizada a cada segundo mesmo quando a saída serial está no modo visual (`V`), portanto o sonar do PC continua funcionando.

Este circuito usa um módulo LCD **com adaptador I²C no endereço 0x27**. Alguns módulos reais usam outro endereço (por exemplo, 0x3F); nesse caso, altere `kLcdI2cAddress` em `src/Config.h`. No Uno, SDA é A4 e SCL é A5. Para a montagem física, mantenha os GNDs em comum e alimente o servo com uma fonte de 5 V capaz de fornecer sua corrente. A ligação do servo ao 5 V do Uno em `diagram.json` serve apenas para a simulação.

## Simular no Wokwi

`diagram.json` contém Uno, HC-SR04, servo, LCD, LED e resistor com todas as ligações; `wokwi.toml` aponta para o firmware compilado. Para executar **este projeto com seus arquivos `src/`**, abra a pasta `EchoGuard` no VS Code com a extensão Wokwi instalada:

1. Compile na pasta do projeto com `arduino-cli compile --fqbn arduino:avr:uno --output-dir build .`. Instale antes as bibliotecas `Servo` e `LiquidCrystal I2C` no Arduino IDE/CLI.
2. Abra `diagram.json` no VS Code e clique em **Start Simulator**. O Wokwi usa `build/EchoGuard.ino.hex` indicado em `wokwi.toml`; recompilhe após alterar o código.
3. Clique no HC-SR04 simulado e ajuste o controle de distância. Use menos de 20 cm para acender o LED e observar a mudança para rastreamento; com 20 cm ou mais, o LED apaga. A distância configurada no simulador é global para o sensor: ela não modela a direção real de um objeto conforme o servo gira.

O Wokwi mostra o LCD e o Monitor Serial da simulação. O aplicativo Python em `desktop/` usa uma porta COM física e deve ser usado com o Uno conectado por USB.

## Visualizador no computador

### Versão Python para desktop

1. Confira os interpretadores com `py -0p`. Neste computador, o Python 3.11 está instalado, mas o registro padrão do 3.14 aponta para um arquivo inexistente. Por isso, use `py -3.11` nos comandos abaixo.
2. Se o Python 3.11 não aparecer, instale-o pelo site oficial [python.org](https://www.python.org/downloads/windows/).
3. Abra o PowerShell na pasta do projeto e instale a única dependência externa:

   ```powershell
   py -3.11 -m pip install -r desktop\requirements.txt
   ```

   No **Git Bash**, use barras `/`: `py -3.11 -m pip install -r desktop/requirements.txt`.

4. Execute `iniciar_sonar.cmd` com dois cliques ou rode `py -3.11 desktop\sonar.py` no PowerShell (`py -3.11 desktop/sonar.py` no Git Bash).
5. Com o sketch atual carregado no Uno, **feche a Arduino IDE por completo**, escolha a porta do Arduino na janela e clique em **Conectar**.

O programa lista as portas disponíveis, mostra um erro específico se a porta não abrir e avisa quando ela abre mas o sketch não envia dados. O botão **Demonstração** funciona sem Arduino. Se a COM estiver ocupada ou inacessível no Windows, a versão Python também não conseguirá abri-la; nesse caso, retire e recoloque o USB, atualize a lista e tente novamente com a IDE fechada.

Para executar os testes do parser Python: `py -3.11 -m unittest discover -s desktop`.

### Versão pelo navegador

1. **Carregue a versão atual de `EchoGuard.ino`** no Arduino pela IDE.
2. Feche o Monitor Serial e o Plotter Serial; só um programa pode usar a porta COM por vez.
3. Abra `visualizador/index.html` no **Chrome ou Edge para computador**.
4. Clique em **Conectar Arduino** e escolha a porta COM do Uno. Espere alguns segundos; a abertura da porta pode reiniciar a placa.

A tela ocupa a janela inteira e imita um sonar clássico: grade verde, rastro da varredura e raios vermelhos para os ecos detectados. Uma pequena linha no rodapé mostra estado, ângulo e distância. O seletor muda a escala para 100, 200 ou 400 cm. O botão **Demonstração** permite conferir a interface com dados simulados.

O visualizador usa Web Serial diretamente no navegador; não há servidor, conta ou biblioteca para instalar. **No Brave, Web Serial vem desativado por padrão**; use o Edge ou Chrome para a conexão USB. O modo de demonstração pode ser visto no Brave. A permissão para acessar a porta é solicitada pelo próprio navegador.

Quando a tela se conecta, ela envia o comando `V` ao Arduino. O sketch passa a enviar cada medida no formato `DATA,angulo,distancia,modo,alvo`, por exemplo `DATA,96,35.2,TRACK,93`. A distância `-1.0` indica ausência de eco válido. Ao desconectar, a tela envia `H` para voltar às mensagens humanas, uma vez por segundo. O monitor da IDE e o visualizador não podem usar a mesma porta ao mesmo tempo.

Para verificar o parser do visualizador, com Node.js instalado, execute `node --test visualizador/protocol.test.js`.
