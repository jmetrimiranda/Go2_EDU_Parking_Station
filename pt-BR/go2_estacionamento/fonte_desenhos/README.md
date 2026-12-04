# Fonte dos desenhos da vaga

Código Python que gera os desenhos com medidas e os renders 3D da pasta [`../imagens`](../imagens). Use quando uma medida da vaga mudar (por exemplo, a distância do X até o poste).

| Arquivo | O que gera |
|---|---|
| `desenhos.py` | Os desenhos que dependem da posição do X e do poste: `d0_visao_geral_cima.png`, `d2_centro_da_vaga.png`, `d3_posicao_do_poste.png` e `d6_placa_no_poste.png`. As medidas estão no topo do arquivo |
| `renders.py` | Os renders 3D `r1_vaga_vazia.png`, `r2_robo_estacionado.png`, `r3_robo_deitado.png` e `r4_chegando.png`. Usa as medidas de `desenhos.py` e as STLs de `../parte1_construcao_apriltag/stl` |
| `go2_pose.py` | O Go2 oficial (MuJoCo Menagerie) deitado e em pé, para as silhuetas cinzas e os renders |

Os outros desenhos (`d1`, `d4`, `d4b`, `d5` e `d7`) não dependem da posição do X e não são gerados aqui.

## Medidas mais prováveis de mudar (`desenhos.py`)

| Parâmetro | Padrão | Significado |
|---|---|---|
| `X_DA_TRAS` | 540 mm | X (centro da vaga) a partir da borda de trás |
| `P_DA_FRENTE` | 120 mm | Centro do poste (P) a partir da borda da frente |
| `PREPARACAO` | 1100 mm | Ponto de preparação, no chão, atrás do X |
| `TAG_Z` | 300 mm | Centro da tag acima do topo do MDF |
| `CHAPA_COMP`, `CHAPA_LARG` | 1600 / 840 mm | Chapa de MDF |

As outras medidas são calculadas: do X até o P = 1600 − 540 − 120 = 940 mm (94 cm); do X até a face da tag = 940 − 19 = 921 mm (92,1 cm), porque a face da tag fica 19 mm (1,9 cm) mais perto do X que o centro do poste.

## Como rodar

```bash
pip install trimesh numpy mujoco matplotlib pillow fast-simplification
# precisa do modelo do Go2 do MuJoCo Menagerie e da imagem da AprilTag (repositório apriltag-imgs)
python3 desenhos.py <mujoco_menagerie>/unitree_go2/go2.xml ./saida
MUJOCO_GL=egl python3 renders.py <mujoco_menagerie>/unitree_go2/go2.xml <apriltag-imgs>/tag36h11/tag36_11_00000.png ./saida
```

Sem placa de vídeo, use `MUJOCO_GL=osmesa`. Confira as imagens em `./saida` e copie para `../imagens`.
