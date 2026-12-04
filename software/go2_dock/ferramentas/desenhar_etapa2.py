import sys, math
sys.path.insert(0, "/fd")
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle, Circle, Polygon, FancyBboxPatch, Wedge
from matplotlib.collections import PolyCollection
from go2_pose import posed_meshes

plt.rcParams.update({"font.family": "DejaVu Sans"})
INK, MUTED, AZUL, LAR, VERDE, AMAR, CINZA = "#1f2430", "#5b6170", "#2f6db5", "#d9661f", "#1f8a4c", "#f2c14e", "#c9ced6"
POSTE_X, FACE = 940.0, 921.0            # mm, a partir do X
CAM_X = 315.0                           # câmera ~31,5 cm à frente do centro (modelo oficial: frente da cabeça a 332 mm)
QUADRIL = 193.4                         # meia distância entre quadris (modelo oficial: 386,8 mm)

mesh, info = posed_meshes("/dl/go2.xml")["em_pe"]
mesh = mesh.simplify_quadric_decimation(face_count=14000)

fig = plt.figure(figsize=(20, 12.6), dpi=110)
ax = fig.add_axes([0.03, 0.04, 0.94, 0.80]); ax.set_aspect("equal"); ax.axis("off")
ax.set_xlim(-760, 1300); ax.set_ylim(-560, 600)
fig.text(0.03, 0.965, "Etapa 2 no chão: como montar e alinhar (vista de cima)", fontsize=26, fontweight="bold", color=INK, va="top")
fig.text(0.03, 0.915, "Medidas em mm (e cm). O robô fica EM PÉ com o centro sobre o X, olhando para a tag. Depois, deita no mesmo lugar.",
         fontsize=14, color=MUTED, va="top")

# chão
ax.add_patch(Rectangle((-740, -520), 2020, 1060, fc="#f4f1ec", ec="none", zorder=0))
# linha de centro (fita azul)
ax.plot([-700, POSTE_X], [0, 0], color=AZUL, lw=5, solid_capstyle="butt", zorder=1)
# robô (silhueta do modelo oficial, em pé)
v = mesh.vertices * 1000.0
polys = v[:, [0, 1]][mesh.faces]
ax.add_collection(PolyCollection(polys, fc=CINZA, ec=CINZA, lw=0.3, alpha=0.95, zorder=3))
# motores do quadril (laterais) e marcas no chão
for sx in (+1, -1):
    xq = sx * QUADRIL
    ax.plot([xq, xq], [-70, 70], color=VERDE, lw=7, solid_capstyle="butt", alpha=0.9, zorder=6)
    for sy in (+1, -1):
        ax.add_patch(Circle((xq, sy * 142), 34, fc="none", ec=VERDE, lw=2.5, ls="--", zorder=6))
# X
for a in (1, -1):
    ax.plot([-45, 45], [-45 * a, 45 * a], color=LAR, lw=7, solid_capstyle="round", zorder=7)
# câmera e campo de visão
ax.add_patch(Wedge((CAM_X, 0), 560, -38, 38, fc=AMAR, ec="none", alpha=0.18, zorder=2))
ax.add_patch(Circle((CAM_X, 0), 14, fc=INK, ec="white", lw=1.5, zorder=8))
# poste: pé, poste, placa e papel
ax.add_patch(Rectangle((POSTE_X - 50, -50), 100, 100, fc=LAR, ec=INK, lw=1.2, zorder=4))
ax.add_patch(Rectangle((POSTE_X - 10, -10), 20, 20, fc="#8a6a45", ec=INK, lw=1, zorder=5))
ax.add_patch(Rectangle((FACE, -100), 6, 200, fc="white", ec=INK, lw=1, zorder=6))
ax.plot([FACE - 2, FACE - 2], [-90, 90], color="black", lw=4, zorder=7)
ax.add_patch(Rectangle((POSTE_X + 2, -70), 70, 140, fc="#9aa3ad", ec=INK, lw=1, hatch="///", alpha=0.6, zorder=5))

def cota(x0, x1, y, txt, cor=LAR, fs=13.5, dy=16):
    ax.annotate("", (x0, y), (x1, y), arrowprops=dict(arrowstyle="<|-|>", color=cor, lw=1.8, shrinkA=0, shrinkB=0), zorder=9)
    ax.text((x0 + x1) / 2, y + dy, txt, ha="center", va="bottom", fontsize=fs, color=cor, fontweight="bold",
            bbox=dict(boxstyle="round,pad=0.2", fc="white", ec="none"), zorder=10)
    for x in (x0, x1):
        ax.plot([x, x], [y - 14, y + 14], color=cor, lw=1.2, zorder=9)

cota(0, POSTE_X, -330, "940 mm (94 cm): do X até o CENTRO DO POSTE  →  é esta que você marca")
cota(0, FACE, -440, "921 mm (92,1 cm): do X até a face da tag", cor=MUTED, fs=12.5)
cota(CAM_X, FACE, 250, "≈ 605 mm: câmera até a placa (a página deve mostrar uns 600 mm)", cor=INK, fs=12.5)
cota(-QUADRIL, 0, 175, "193 mm", cor=VERDE, fs=12.5, dy=10)
cota(0, QUADRIL, 175, "193 mm", cor=VERDE, fs=12.5, dy=10)
for x in (-QUADRIL, 0, QUADRIL):
    ax.plot([x, x], [70, 175], color=VERDE, lw=0.8, ls=":", zorder=2)
for x in (0, CAM_X, FACE, POSTE_X):
    ax.plot([x, x], [-470, 250], color="#999", lw=0.7, ls=":", zorder=1)

def nota(xy, xytext, n, txt, ha="left"):
    ax.annotate("", xy, xytext, arrowprops=dict(arrowstyle="-|>", color=INK, lw=1.2, shrinkA=2, shrinkB=4), zorder=11)
    ax.text(xytext[0], xytext[1], f" {n} ", fontsize=14, fontweight="bold", color="white", ha="right" if ha == "left" else "left",
            va="center", bbox=dict(boxstyle="round,pad=0.25", fc=LAR, ec="none"), zorder=12)
    ax.text(xytext[0] + (8 if ha == "left" else -8), xytext[1], txt, fontsize=12.5, color=INK, ha=ha, va="center", linespacing=1.35,
            bbox=dict(boxstyle="round,pad=0.35", fc="white", ec="#cccccc"), zorder=12)

nota((POSTE_X + 30, 50), (880, 420), 1, "Poste com a tag virada para o robô.\nCentro da tag a 30 cm do chão.\nPESO em cima do pé (não pode mexer).", ha="left")
nota((-500, 0), (-700, 330), 2, "Fita reta no chão (linha de centro),\nsaindo do centro do poste.", ha="left")
nota((30, -30), (-160, -250), 3, "X: a 94 cm do centro do poste\n(trena acertada).", ha="right")
nota((-QUADRIL, -60), (-430, -160), 4, "Duas fitas a 19,3 cm à frente e atrás do X:\nficam embaixo dos motores do quadril.", ha="right")
nota((-QUADRIL - 20, 160), (-640, 470), 5, "Robô EM PÉ: motores do quadril (círculos)\nsobre as fitas verdes, costas sobre a linha azul,\nolhando reto para a tag.", ha="left")
nota((CAM_X + 5, 10), (430, 470), 6, "Câmera (frente da cabeça).\nNa página: \"AGORA\" ~600 mm,\nlateral perto de 0, guinada perto de 0.", ha="left")

ax.text(1290, -520, "Na página do robô:  1. Gravar EM PÉ  →  deitar pelo controle  →  2. Gravar DEITADO  →  3. Salvar",
        ha="right", va="bottom", fontsize=14, color=INK, fontweight="bold",
        bbox=dict(boxstyle="round,pad=0.5", fc="#eef8f1", ec=VERDE))
ax.text(-740, -520, "lado de onde o robô vem", ha="left", va="bottom", fontsize=11.5, color=MUTED)
ax.annotate("", (-560, -470), (-740, -470), arrowprops=dict(arrowstyle="-|>", color=MUTED, lw=1.5))
fig.savefig("/out/etapa2_vista_de_cima.png", facecolor="white")
print("ok", info if isinstance(info, dict) and len(str(info)) < 300 else "")
