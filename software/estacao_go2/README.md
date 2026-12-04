# Software da estação de liga/desliga do Go2

Firmware do ESP32 e programa do PC da **Parte 4** (especificação em
[`pt-BR/estacao_go2/parte4_software_mecanismo`](../../pt-BR/estacao_go2/parte4_software_mecanismo/README.md)).
Tudo roda em contêiner Docker: nada é instalado no sistema do PC.

| Pasta / arquivo | O que é |
|---|---|
| `firmware_estacao/` | Firmware (PlatformIO, Arduino). A lógica do mecanismo fica em `lib/nucleo/` e é testada no PC |
| `cliente_pc/` | `estacao_go2.py`: comandos `status`, `ligar`, `desligar`, `calibrar`… |
| `pio.sh` | PlatformIO no contêiner: compilar, gravar, console serial, testes |
| `cliente.sh` | Programa do PC no contêiner |

---

## 1. Bancada: montagem para a primeira gravação

Na primeira gravação, o ESP32 é alimentado **pelo cabo USB do PC**, e não pelo conversor. Os 12 V vão direto
para a placa Waveshare:

![Esquema da 1ª gravação: ESP32 alimentado pelo USB do PC](imagens/esquema_primeira_gravacao.png)

Depois da primeira gravação, monte como no [esquema elétrico final](../../pt-BR/estacao_go2/imagens/esquema_eletrico.png):
o conversor 12 V → 5 V passa a alimentar o ESP32 pela USB-C, e as próximas gravações são pelo Wi-Fi.

1. **Placa Waveshare:** os **2 jumpers amarelos na fileira A**. Capacitor no borne verde: perna longa no **DC+**, lado da faixa clara no **DC−** (passo a passo na seção 1.2).
2. **12 V:** nobreak (ou fonte de 12 V) → entrada P4 "DC 9~12.6V" da Waveshare.
3. **Servo:** cabo do servo na porta **D V G** da Waveshare.
4. **Jumpers ESP32 → Waveshare:** **TX2 (GPIO17) → TX**, **RX2 (GPIO16) → RX**, **GND → GND**. É "TX com TX", como pede a Waveshare.
5. **ESP32 → PC:** cabo USB-C. O conversor de 5 V fica **desconectado do ESP32**. Nunca ligue os dois juntos no ESP32.
6. **Mecânica:** pinhão + horn montados no servo; servo preso (fita ou morsa); cremalheira solta ao lado. Mantenha os dedos longe do pinhão.

Confira com `ls /dev/ttyUSB*`: deve aparecer `/dev/ttyUSB0`. Se não aparecer, o cabo é só de carga.

### 1.1 Fotos de exemplo (montagem conferida)

Montagem real, conferida ligação por ligação. **Verde** = ligado e conferido; **laranja** = falta encaixar;
**azul** = cabo da primeira gravação.

![Bancada montada e conferida: fonte em 12 V, placa Waveshare e pinos do ESP32](imagens/fotos/bancada_conferida.jpg)

O que conferir na sua montagem, igual às fotos:

| Onde | Certo |
|---|---|
| Fonte (nobreak) | chave em **12V** (não 9V) |
| Waveshare, UART | amarelo → **TX**, verde → **RX**, preto → **GND** |
| Waveshare, jumpers | os 2 jumpers amarelos no lado **A** (UART → SERVO) |
| Waveshare, servo | cabo do servo numa porta **D V G** |
| Waveshare, borne verde | capacitor com a faixa "−" do lado do **DC−** (perto do USB-C) |
| ESP32 (coluna de pinos com 3V3, GND, D15…) | preto → **GND**, verde → **RX2**, amarelo → **TX2**; nada no **3V3** |
| USB-C da Waveshare | sem uso |

### 1.2 Como ligar o capacitor

![Como ligar o capacitor de 2200 µF no borne verde](imagens/fotos/capacitor_como_ligar.jpg)

O capacitor tem lado certo. Ligado ao contrário, ele esquenta e pode estufar ou estourar.

1. **Desligue os 12 V** (tire o plugue P4).
2. **DC+ e DC−:** na placa V1.1 a marcação está impressa logo acima do borne: **DC+** é o parafuso do lado do
   **plugue P4**; **DC−** é o do lado do **USB-C**. Para confirmar com o multímetro: 12 V no P4, escala 20 V DC,
   ponta vermelha num parafuso e preta no outro; **+12 V** = a vermelha está no DC+. Desligue os 12 V de novo.
3. Afrouxe os 2 parafusos de cima. As pernas entram pelos furos do lado do borne virado para **fora** da placa:
   - **perna longa** (lado **sem** a faixa) no furo do **DC+**;
   - **perna curta** (lado da **faixa clara com "−"**) no furo do **DC−**.
4. Aperte os parafusos e puxe cada perna de leve: tem que ficar firme. As duas pernas não podem encostar uma na outra.
5. Pode cortar as pernas para ficarem do mesmo tamanho (deixe pelo menos 1,5 cm). Depois de cortar, quem diz o lado
   é a **faixa**: a perna do lado da faixa é o −.
6. Dobre as pernas para o capacitor ficar deitado, longe dos jumpers amarelos e do USB-C da placa.

### 1.3 Ordem para ligar

1. **Primeiro os 12 V** no P4 da Waveshare (o LED **PWR** da placa acende).
2. **Depois o USB do PC** no ESP32 (o LED vermelho do ESP32 acende).

Para desligar, o contrário: primeiro o USB, depois os 12 V. Nos primeiros segundos, se sentir cheiro de queimado,
ver o capacitor estufar ou algo esquentar, tire os 12 V na hora. O servo **não se mexe** ao ligar.

### 1.4 Montagem na caixa impressa (peças 10 e 11)

![Montagem da caixa da eletrônica](imagens/montagem_caixa_eletronica.png)

Os fios dupont entram nos pinos do ESP32 **antes** de apoiá-lo na caixa, porque os pinos ficam virados para baixo.
O capacitor fica deitado por cima da placa Waveshare. Na bancada, o USB-C do ESP32 vai no PC; na estação, vai no
conversor de 5 V.

### 1.5 Medir o botão da bateria do Go2 (libera o desenho da torre)

![Como medir o botão da bateria do Go2](imagens/medir_botao_bateria.png)

Com o robô deitado, meça: **de que lado** fica o botão (olhando por trás), **A** = altura do chão até o centro do
botão, **B** = distância na horizontal do centro do robô (meio entre os dois motores do mesmo lado) até o botão,
para frente ou para trás, e **C** = diâmetro do botão. Tire uma foto de lado com a régua encostada.

**Medido até agora:** A = **98 mm** (trena a laser, robô deitado na chapa); o botão é alongado na vertical
(~11 × 17 mm pela foto). Lista completa do que falta medir e o teste das pontas, numa imagem só:
[`imagens/medicoes_e_testes_amanha.png`](imagens/medicoes_e_testes_amanha.png). Pontas de teste para imprimir
(todas num arquivo para a A1): [`pecas_teste/pontas_teste_A1_PETG.3mf`](pecas_teste/pontas_teste_A1_PETG.3mf).

Como montar as pontas e o que testar com elas:

![Teste das pontas no botão da bateria](imagens/teste_pontas_como_fazer.png)

### 1.6 Fotos do teste no robô (04/12/2026)

Mecanismo de bancada (servo, pinhão e cremalheira) ao lado do robô deitado na placa da estação, apontando para o
botão da bateria, com a eletrônica na caixa impressa.

| Visão geral | Mecanismo ao lado da bateria | Eletrônica |
|---|---|---|
| ![Robô deitado na placa, mecanismo ao lado](imagens/fotos/originais/teste_robo_01.jpeg) | ![Cremalheira apontando para o botão da bateria](imagens/fotos/originais/teste_robo_05.jpeg) | ![ESP32 e placa Waveshare na caixa](imagens/fotos/originais/teste_robo_07.jpeg) |

As outras fotos estão em [`imagens/fotos/originais/`](imagens/fotos/originais/).

## 2. Senhas (fora do git)

```bash
cp firmware_estacao/include/secrets.example.h firmware_estacao/include/secrets.h
```

Abra o `secrets.h` e preencha: nome e senha do Wi-Fi (rede de **2,4 GHz**), um **token** (qualquer texto) e uma
senha para a gravação pelo Wi-Fi (OTA). O `secrets.h` está no `.gitignore` e nunca vai para o GitHub.

## 3. Gravar e abrir o console

```bash
./pio.sh run -t upload        # compila e grava pela USB (a 1ª vez baixa as ferramentas, ~2 min)
./pio.sh device monitor       # console serial; sair com Ctrl+C
```

Ao ligar, o firmware **não move nada**: desliga o torque, lê o servo e mostra o passo, a tensão e a temperatura.
Digite `ajuda` para ver os comandos.

## 4. Testes na bancada (nesta ordem)

Para a cremalheira não cair do pinhão, imprima o **suporte de bancada**
([`pecas_teste/suporte_bancada_A1_PETG.3mf`](pecas_teste/suporte_bancada_A1_PETG.3mf): suporte + calços de 1, 2 e
4 mm; PETG, 0,20 mm, 15% de preenchimento, sem suporte, ~50 g). Ele segura o servo com a mesma distância entre
centros da torre. O "botão" do teste é o da **bateria do Go2 fora do robô**, apoiada na frente (centro do botão a
52,9 mm da mesa). Pelo manual da bateria (Go2 Battery and Charger User Manual V1.0, Unitree), fora do robô a bateria
**não liga** (proteção de detecção de carga) e o toque curto só mostra o nível nos LEDs; deixe a bateria desligada,
sobre madeira ou papelão (nunca sobre metal) e sem nada metálico perto do conector. Gerado por
[`pecas_teste/gerar_suporte_bancada.py`](pecas_teste/gerar_suporte_bancada.py).

![Montagem do suporte de bancada](imagens/suporte_bancada_montagem.png)

Para a cremalheira chegar à altura do botão com o robô deitado na chapa, o suporte vai em cima de um **elevador
oco de 50 mm** ([`pecas_teste/elevador_bancada_A1_PETG.3mf`](pecas_teste/elevador_bancada_A1_PETG.3mf), ~120 g,
gerado por [`pecas_teste/gerar_elevador_bancada.py`](pecas_teste/gerar_elevador_bancada.py)). Parafusos: chipboard
cabeça panela Phillips **3,5 × 16 mm** (8 peças), 4 do suporte nas torres do elevador e 4 das abas no MDF.

![Elevador de 50 mm parafusado](imagens/elevador_bancada_montagem.png)

| # | Comando no console | Esperado |
|---|---|---|
| 1 | `status` | `servo_responde: true`, `tensao_V` ≈ 12 |
| 2 | `scan` | Mostra o ID do servo (de fábrica: 1). Se só houver um, o firmware passa a usá-lo |
| 3 | `posicionar 400` | O pinhão gira devagar até o passo 400 e fica firme (torque ligado) |
| 4 | `jog 20` e depois `jog -20` | Gira o equivalente a 20 mm de cremalheira para um lado e volta |
| 5 | `status` durante um `jog` | `corrente_mA` < 500 |
| 6 | `parar` | Solta o torque na hora (dá para girar o pinhão com a mão) |
| 7 | Engrene a cremalheira no pinhão com a mão, em cima da mesa; `posicionar 400`; `calibrar recolhido` | Grava o recolhido |
| 8 | Segure um papelão a ~5 cm da ponta; `encostar` | Anda devagar, **para ao tocar no papelão**, mostra o passo e recolhe |
| 9 | Bloco de madeira firme a ~2–3 cm da ponta; `forca` (página: **Teste de força**) | Encosta, empurra 3,5 s e mostra a força máx e no fim (≈ N), a corrente e a tensão mín; recolhe |

Se `servo_responde` der `false`: confira os 12 V, os jumpers em A e os fios. Se estiver tudo certo, rode
`set uart_trocado 1` e reinicie o ESP32 (botão EN). Isso troca TX/RX no firmware, sem mexer nos fios.

O **sentido** (`calibrar sentido`) e o **contato** (`calibrar contato`) só valem com a torre montada e o robô
deitado: ficam para depois.

## 5. Wi-Fi e programa do PC

Quando o Wi-Fi conectar, o console mostra `Wi-Fi ok: http://estacao-go2.local (IP …)`. No navegador, esse endereço
abre uma página com o status e um botão **PARAR**.

```bash
cp cliente_pc/config.example.yaml cliente_pc/config.yaml   # preencha url (IP do ESP32), token e robo.ip
./cliente.sh status
./cliente.sh jog 10
./cliente.sh parar
```

Depois da primeira gravação, o conversor de 5 V pode voltar para a USB-C do ESP32. As próximas gravações são pelo Wi-Fi:

```bash
ESTACAO_OTA_SENHA='sua-senha-ota' ./pio.sh run -e esp32_ota -t upload --upload-port <IP do ESP32>
```

## 6. Testes sem hardware

```bash
./pio.sh test -e native     # protocolo do servo + mecanismo com servo e botão simulados (28 testes)
docker run --rm -v "$PWD/cliente_pc:/c" -w /c estacao-cliente:1 python -m pytest -q -p no:cacheprovider tests
```

Os testes do mecanismo simulam: sequência completa (toque curto ~0,3 s + toque longo ~3 s), botão mais perto
que o calibrado, botão ausente, tensão baixa, temperatura alta, servo travado, timeout, PARAR no meio, servo sem
resposta, calibração do contato e sentido invertido.

## 7. Diferenças em relação à especificação

- **`POST /api/sequencia/liga_desliga` responde na hora (202)**, em vez de só no fim. O servidor web do ESP32 atende
  um pedido por vez; se segurasse a resposta por ~6 s, o **PARAR** ficaria bloqueado durante a sequência. O programa
  do PC acompanha por `/api/status` e lê o fim em `/api/resultado`, então para quem usa o comando é igual.
- **`/api/parar` não exige token** (parar tem de ser fácil). As rotas que movem exigem o cabeçalho `X-Token`
  quando `EXIGIR_TOKEN` = 1 em `src/main.cpp`. **Na fase de testes está 0:** a página não pede token e qualquer
  um na rede move a estação. Volte para 1 e grave de novo antes de levar para o local definitivo.
- **Na aproximação**, se encostar mais de 15 mm antes do contato calibrado, o firmware trata como erro (êmbolo
  travado ou algo no caminho) e recolhe, em vez de apertar.
- **O tempo dos toques conta a partir do momento em que a ponta encosta** no botão.
- **Leituras ruins do servo:** com o motor girando, o STS3215 às vezes devolve uma temperatura absurda por uma
  única leitura (vistos 77, 92 e 150 °C com o servo a 40 °C). O firmware descarta leituras impossíveis e só aborta
  por temperatura alta ou tensão baixa com **3 leituras seguidas** fora do limite. O `status` mostra
  `leituras_ruins` e `falhas_comunicacao`.
- **`desligar`:** o programa ainda não manda o `StandDown` + `Damp` sozinho. Ele pede para você confirmar que o robô
  está deitado e com os motores soltos, ou roda o comando que estiver em `comando_soltar_motores` no `config.yaml`.
  A automação pelo Orin vem na integração com o estacionamento.
- **Torque limitado a 40%** (`limite_torque` 400, ≈ 49 N na ponta), não 25%: com 25% a força ficou fraca na
  bancada. Com o servo travado no botão, ele puxa ~1,1 A do nobreak de 1 A; a tensão é vigiada (aborta abaixo de
  10,5 V). Para mudar: `set limite_torque 500` no console ou `POST /api/config`.
- **Proteções do próprio servo** (lidas nos registradores do STS3215): se a carga passar de **80% por 2 s**, ele cai
  para **20%**; acima de **2 A por 2 s**, também corta. Por isso o `limite_torque` fica em **700 (70%, ≈ 86 N)**: com
  100% o toque longo seria cortado aos 2 s. O toque longo é de **3,5 s** (manual da bateria: "more than 3 seconds").
  Jog e posicionar andam a `vel_manual` (1000 passos/s ≈ 37 mm/s); a aproximação e os toques, a `vel_lenta`.
- **Faixa segura de passos 150–3950.** Perto de 0/4095 o servo passa pela virada da volta e se perde (um jog até
  4095 seguiu girando e estourou o tempo). `jog`, `posicionar` e `calibrar recolhido` fora da faixa são recusados
  sem mover. O curso útil (recolhido ~400 + 121 mm ≈ 3700) cabe nela; se o recolhido cair fora, gire o horn no eixo
  do servo e monte de novo.
- **Página travando em "enviando…":** a biblioteca WebServer espera até 5 s por uma conexão aberta e calada (o
  Chrome e o celular abrem conexões assim). O firmware fecha essas conexões depois de 0,5 s.
- O nó ROS 2 opcional não foi feito (escolha: só linha de comando).
