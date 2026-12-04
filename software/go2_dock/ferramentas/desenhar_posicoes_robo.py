"""Onde o robô fica: ponto de preparação (começo) e parado no X (fim). Vista de cima, medidas em metros, até a FACE da placa."""
import math
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle, Polygon, Circle, FancyBboxPatch

plt.rcParams.update({"font.family": "DejaVu Sans"})
INK, MUTED = "#1f2430", "#5b6170"
AZUL, VERDE, LAR, ROXO = "#2f6db5", "#1f8a4c", "#d9661f", "#7a3fb0"
MDF, CHAO, TRILHO = "#e2c9a3", "#eceef1", "#3d4350"
LARG, COMP = 835, 1600
X_Y = 540
PLACA = X_Y + 921                 # face da placa (tag), 0.921 à frente do X
PREP = X_Y - 1100                 # centro do robô no ponto de preparação
CABECA, CAMERA, TRAS = 332, 300, 370   # frente da cabeça, câmera e traseira, a partir do centro do robô (mm)
FACE, RW, INI, FIM = 195, 20, 260, 860
ANG = math.atan2(130, 240); SA, CA = math.sin(ANG), math.cos(ANG)
def ao_longo(p, d): return (p[0] + d * SA, p[1] - d * CA)
S = (FACE + RW / 2, INI); M = ao_longo(S, 283)

fig = plt.figure(figsize=(20, 20.6), dpi=100)
fig.text(0.02, 0.982, "Onde o robô fica: COMEÇO (ponto de preparação) e FIM (no X)", fontsize=28, fontweight="bold", color=INK, va="top")
fig.text(0.02, 0.95, "Vista de cima. Medidas em METROS, sempre até a FACE DA PLACA (o lado da tag). "
         "O robô fica sempre em cima da linha da fita, olhando para o poste.", fontsize=15, color=INK, va="top")
ax = fig.add_axes([0.0, 0.005, 0.63, 0.925]); ax.set_aspect("equal"); ax.axis("off")
ax.set_xlim(-1010, 930); ax.set_ylim(-1080, 1760)

ax.add_patch(Rectangle((-1010, -1080), 1940, 2840, fc=CHAO, ec="none", zorder=0))
ax.text(-400, -1040, "CHÃO", fontsize=14, color=MUTED, fontweight="bold", ha="center")
ax.add_patch(Rectangle((-LARG / 2, 0), LARG, COMP, fc=MDF, ec=INK, lw=2.5, zorder=1))
ax.add_patch(Rectangle((-18, 0), 36, COMP, fc=AZUL, ec="none", zorder=2))
ax.plot([0, 0], [-1000, 0], color=AZUL, lw=2.5, ls=(0, (10, 6)), zorder=2)
for s in (1, -1):
    ax.plot([-45 * s, 45 * s], [X_Y - 45, X_Y + 45], color=LAR, lw=8, solid_capstyle="round", zorder=3)
# trilhos
def barra(p0, p1):
    dx, dy = p1[0] - p0[0], p1[1] - p0[1]; n = math.hypot(dx, dy); ux, uy = -dy / n * RW / 2, dx / n * RW / 2
    ax.add_patch(Polygon([(p0[0] + ux, p0[1] + uy), (p1[0] + ux, p1[1] + uy), (p1[0] - ux, p1[1] - uy), (p0[0] - ux, p0[1] - uy)],
                         fc=TRILHO, ec="white", lw=1, zorder=3))
for s in (1, -1):
    barra((s * S[0], INI), (s * S[0], FIM)); barra((s * S[0], S[1]), (s * M[0], M[1]))
# poste e placa
ax.add_patch(Rectangle((-20, PLACA + 6), 40, 40, fc="#e8833a", ec=INK, lw=1.5, zorder=4))
ax.add_patch(Rectangle((-100, PLACA), 200, 6, fc="white", ec=INK, lw=1.5, zorder=5))
ax.plot([-130, 130], [PLACA, PLACA], color="#c0392b", lw=2.5, zorder=6)

def robo(c, cor, nome):
    ax.add_patch(Rectangle((-155, c - TRAS), 310, TRAS + CABECA, fc="none", ec=cor, lw=1.5, ls=(0, (4, 3)), zorder=6))
    for sx in (1, -1):
        for sy in (1, -1):
            ax.plot([sx * 90, sx * 142], [c + sy * 193, c + sy * 193], color="#4a4f5c", lw=9, solid_capstyle="round", zorder=6)
            ax.add_patch(Circle((sx * 142, c + sy * 193), 22, fc="#2b2f38", ec="white", lw=1, zorder=7))
    ax.add_patch(FancyBboxPatch((-95, c - 270), 190, 520, boxstyle="round,pad=0,rounding_size=40", fc="#9aa1ad", ec="#2b2f38", lw=1.5, zorder=7))
    ax.add_patch(FancyBboxPatch((-70, c + 240), 140, 92, boxstyle="round,pad=0,rounding_size=30", fc="#5b6170", ec="#2b2f38", lw=1.5, zorder=8))
    ax.add_patch(Circle((0, c + CAMERA), 11, fc="#58a6ff", ec="white", lw=1.2, zorder=9))
    ax.plot([-30, 30], [c, c], color=INK, lw=2.5, zorder=9); ax.plot([0, 0], [c - 30, c + 30], color=INK, lw=2.5, zorder=9)
    ax.text(0, c - 70, nome, ha="center", va="top", fontsize=13, fontweight="bold", color="white", zorder=10,
            bbox=dict(boxstyle="round,pad=0.3", fc=cor, ec="none"))

robo(X_Y, VERDE, "2. FIM")
for s in (1, -1):
    ax.plot([-45 * s, 45 * s], [X_Y - 45, X_Y + 45], color=LAR, lw=6, solid_capstyle="round", zorder=9.5, alpha=0.9)
ax.text(60, X_Y + 25, "X", fontsize=15, color=LAR, fontweight="bold", zorder=10)
robo(PREP, ROXO, "1. COMEÇO")
ax.annotate("", (0, X_Y - TRAS - 25), (0, PREP + CABECA + 25),
            arrowprops=dict(arrowstyle="-|>,head_width=0.6,head_length=1.2", color=VERDE, lw=4, ls=(0, (4, 2))), zorder=11)
ax.text(40, -110, "ESTACIONAR:\nele anda sozinho\nguiado pela tag", fontsize=13, color=VERDE, fontweight="bold", va="center", zorder=11,
        bbox=dict(boxstyle="round,pad=0.25", fc="white", ec="none", alpha=0.9))

SETA = dict(arrowstyle="<|-|>,head_width=0.4,head_length=0.8", lw=2.3, shrinkA=0, shrinkB=0)
def cota_v(x, y0, y1, num, leg, cor, ext=(), yt=None, fs=21):
    ax.annotate("", (x, y0), (x, y1), arrowprops=dict(SETA, color=cor), zorder=12)
    for (xo, y) in ext:
        ax.plot([xo, x + (14 if x > xo else -14)], [y, y], color=cor, lw=1.1, ls=":", zorder=12)
    yt = (y0 + y1) / 2 if yt is None else yt
    ax.text(x, yt + 12, num, ha="center", va="bottom", fontsize=fs, color=cor, fontweight="bold", zorder=13,
            bbox=dict(boxstyle="round,pad=0.22", fc="white", ec=cor, lw=1.6))
    ax.text(x, yt - 6, leg, ha="center", va="top", fontsize=11.5, color=cor, fontweight="bold", zorder=13, linespacing=1.15,
            bbox=dict(boxstyle="round,pad=0.15", fc="white", ec="none", alpha=0.92))

# FIM (direita)
cota_v(560, X_Y + CABECA, PLACA, "0.59", "cabeça\n→ placa", VERDE, ext=[(70, X_Y + CABECA), (130, PLACA)])
cota_v(770, X_Y, PLACA, "0.921", "centro do robô\n(no X) → placa", VERDE, ext=[(30, X_Y)], yt=900)
# COMEÇO (esquerda)
cota_v(-560, PREP, 0, "0.560", "centro do robô\n→ borda de trás\nda chapa", ROXO, ext=[(-30, PREP), (-LARG / 2, 0)])
cota_v(-730, PREP + CABECA, PLACA, "1.69", "cabeça\n→ placa", ROXO, ext=[(-70, PREP + CABECA), (-130, PLACA)], yt=850)
cota_v(-900, PREP, PLACA, "2.021", "centro do robô\n→ placa", ROXO, ext=[(-560, PREP)], yt=300)

ax.annotate("FACE DA PLACA (tag):\nmeça até aqui", (100, PLACA + 3), (300, PLACA + 150), fontsize=13, color="#c0392b", fontweight="bold",
            arrowprops=dict(arrowstyle="-|>", color="#c0392b", lw=1.4), zorder=13)
ax.annotate("câmera", (-12, PREP + CAMERA), (-360, PREP + 420), fontsize=12, color="#2f6db5", fontweight="bold",
            arrowprops=dict(arrowstyle="-|>", color="#2f6db5", lw=1.2), zorder=13)
ax.annotate("continuação da linha da fita\n(imaginária, no chão)", (0, -850), (180, -880), fontsize=12, color=AZUL, fontweight="bold",
            va="center", arrowprops=dict(arrowstyle="-|>", color=AZUL, lw=1.2), zorder=13)
ax.annotate("+ = centro do robô", (30, PREP), (180, PREP - 120), fontsize=12, color=INK, fontweight="bold",
            arrowprops=dict(arrowstyle="-|>", color=INK, lw=1.2), zorder=13)
ax.text(LARG / 2 - 10, 15, "borda de trás", ha="right", va="bottom", fontsize=11.5, color=INK, fontweight="bold", zorder=4)

painel = (
    "1. COMEÇO — ponto de preparação\n"
    "  • centro do robô a 0.560 ATRÁS da borda de trás\n"
    "     (fora da chapa, com as 4 patas no chão)\n"
    "  • em cima da continuação da linha da fita,\n"
    "     de frente para o poste\n"
    "  • cabeça → placa ≈ 1.69\n"
    "  • a página mostra ≈ 1721 mm\n"
    "  • ± 5 cm está bom: quem acerta é a tag\n"
    "\n"
    "2. FIM — parado no X (o software leva sozinho)\n"
    "  • centro do robô no X: 0.921 até a placa\n"
    "  • cabeça → placa ≈ 0.59\n"
    "  • a página mostra ≈ 621 mm em pé\n"
    "     e ≈ 704 mm deitado\n"
    "\n"
    "COMO MEDIR COM A TRENA LASER\n"
    "  • apoie a trena na placa e mire na frente\n"
    "     da cabeça (1.69 no começo, 0.59 no fim)\n"
    "  • confira se ela mede a partir do fundo\n"
    "     do aparelho (foi o erro de 12 cm de antes)"
)
fig.text(0.635, 0.86, painel, fontsize=15, color=INK, va="top", linespacing=1.6,
         bbox=dict(boxstyle="round,pad=0.8", fc="#f6f7f9", ec="#cccccc"))
fig.savefig("/out/posicoes_robo_comeco_fim.png", facecolor="white")
print("ok")
