# go2_dock — software do estacionamento com AprilTag

Roda no **Jetson Orin do Go2 EDU**, sempre dentro do contêiner Docker `go2-dock:dev`. Nada é instalado no sistema do robô, e a stack de navegação não é alterada.

> **Situação:** etapa 1 de 3 (câmera, detector e calibração). Esta etapa **não move o robô**.

| Etapa | O que faz | Situação |
|---|---|---|
| 1. Câmera e calibração | Lê a câmera frontal, acha a AprilTag, calibra a lente com um tabuleiro de xadrez | Em teste |
| 2. Referência gravada | Grava como a tag aparece com o robô em pé e deitado sobre o X | Ainda não implementado |
| 3. Aproximação | Leva o robô do ponto de preparação até o X | Ainda não implementado |

## Como a imagem chega

A placa principal do Go2 transmite a câmera frontal em H.264 por multicast na rede interna do robô (`230.1.1.1:1720`). O contêiner usa a rede do host (`--network host`) e lê esse fluxo pela interface `eth0` com o GStreamer. Resolução medida: 1280 × 720.

## Uso (no Orin, na pasta `~/go2_dock`)

```bash
./rodar.sh construir     # monta a imagem go2-dock:dev (só na primeira vez ou quando o Dockerfile mudar)
./rodar.sh ver           # câmera + AprilTag
./rodar.sh calibrar      # calibração com o tabuleiro
./rodar.sh registro      # saída do programa
./rodar.sh parar
```

A página fica em `http://<IP do robô>:8095`, aberta em qualquer navegador da mesma rede.

## Calibração da câmera

![Diagrama da calibração](calibracao/diagrama_calibracao.png)

1. Imprima `calibracao/tabuleiro_9x6_25mm_A4.pdf` em **100%** (sem "ajustar à página").
2. Meça com régua: 4 quadrados têm que dar 100 mm. Se der diferente, passe o lado medido: `./rodar.sh calibrar --quadrado 0.0249`.
3. Cole numa placa rígida e plana.
4. Rode `./rodar.sh calibrar`, abra a página e mova o tabuleiro na frente da câmera: perto e longe (40 a 150 cm), nos cantos e nas bordas da imagem, inclinado uns 30°. O programa guarda sozinho uma vista quando o tabuleiro está parado numa posição nova.
5. Com 25 vistas, ele calcula a lente pelos modelos pinhole e olho de peixe e grava o melhor em `dados/calibracao/go2_frontal.yaml` (formato `camera_info` do ROS). As vistas usadas ficam em `dados/calibracao/vistas/`.

Depois disso, `./rodar.sh ver` passa a mostrar a distância da câmera até a placa em milímetros.

## Arquivos

| Arquivo | O que é |
|---|---|
| `Dockerfile` | Imagem baseada em `ros:foxy-ros-base`, com GStreamer e OpenCV |
| `rodar.sh` | Atalhos para montar e rodar o contêiner |
| `go2_dock/camera.py` | Recebe o vídeo da câmera frontal |
| `go2_dock/tag.py` | Detecta a tag36h11 e calcula a pose |
| `go2_dock/calibracao.py` | Lê e grava a calibração (YAML do ROS) |
| `go2_dock/painel.py` | Página web com a imagem e o estado |
| `ferramentas/ver_camera.py` | Ferramenta de visualização |
| `ferramentas/calibrar.py` | Ferramenta de calibração |
| `ferramentas/gerar_tabuleiro.py` | Gera o PDF do tabuleiro |
| `ferramentas/desenhar_diagrama.py` | Gera o diagrama da calibração (precisa do matplotlib) |
