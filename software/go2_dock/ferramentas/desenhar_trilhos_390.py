import math
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle, Polygon, Circle

plt.rcParams.update({"font.family": "DejaVu Sans"})
INK, MUTED, AZUL, LAR, VERDE, MDF, TRILHO = "#1f2430", "#5b6170", "#2f6db5", "#d9661f", "#1f8a4c", "#e2c9a3", "#3d4350"
L, W = 1600, 840
X, P = 540, 1480
RY, RW = 205, 20                        # centro do trilho a ±205 mm (face interna a ±195: corredor de 390)
RETO_INI, RETO_FIM = 260, 860           # 3 trilhos 07 por lado
# funil = 07 (200) + 07b (83) em linha, saindo do início do reto e abrindo para trás
ANG = math.atan2(130, 240)              # abre 130 mm para o lado em 240 mm (mesma boca larga)
def ponto(d):                            # ponto a d mm ao longo do funil, a partir do início do reto
    return RETO_INI - d * math.cos(ANG), RY + d * math.sin(ANG)
JUNTA, BOCA = ponto(200), ponto(283)

fig = plt.figure(figsize=(20, 15), dpi=110)
ax = fig.add_axes([0.03, 0.2, 0.94, 0.68]); ax.set_aspect("equal"); ax.axis("off")
ax.set_xlim(-200, 1900); ax.set_ylim(-660, 720)
fig.text(0.03, 0.972, "Onde parafusar os trilhos (corredor LARGO de 390 mm — 1ª etapa)", fontsize=25, fontweight="bold", color=INK, va="top")
fig.text(0.03, 0.93, "Vista de cima. Medidas em mm: na horizontal a partir da BORDA DE TRÁS da chapa; na vertical a partir da LINHA AZUL (centro).",
         fontsize=14, color=MUTED, va="top")

ax.add_patch(Rectangle((0, -W / 2), L, W, fc=MDF, ec=INK, lw=2, zorder=1))
ax.plot([0, L], [0, 0], color=AZUL, lw=4, zorder=2)
for s in (1, -1):
    ax.plot([X - 45, X + 45], [-45 * s, 45 * s], color=LAR, lw=7, solid_capstyle="round", zorder=5)
ax.add_patch(Rectangle((P - 50, -50), 100, 100, fc="#e8833a", ec=INK, lw=1.5, zorder=3))
ax.add_patch(Rectangle((P - 25, -100), 6, 200, fc="white", ec=INK, lw=1, zorder=4))

def trilho(x0, y0, x1, y1, cor=TRILHO, rot=None):
    dx, dy = x1 - x0, y1 - y0; n = math.hypot(dx, dy); ux, uy = -dy / n * RW / 2, dx / n * RW / 2
    ax.add_patch(Polygon([(x0 + ux, y0 + uy), (x1 + ux, y1 + uy), (x1 - ux, y1 - uy), (x0 - ux, y0 - uy)], fc=cor, ec="white", lw=1.2, zorder=4))
    for t in (30 / n, 1 - 30 / n):       # furos a 30 mm das pontas
        ax.add_patch(Circle((x0 + dx * t, y0 + dy * t), 4.5, fc="white", ec="none", zorder=6))
    if rot:
        ax.text(x0 + dx * 0.5, y0 + dy * 0.5 + (0 if abs(dy) > 1 else 0), rot, ha="center", va="center", fontsize=9, color="white",
                fontweight="bold", zorder=7, rotation=math.degrees(math.atan2(dy, dx)) if abs(dy) > 1 else 0,
                bbox=dict(boxstyle="round,pad=0.1", fc=cor, ec="none"))

for s in (1, -1):
    for k in range(3):
        trilho(RETO_INI + 200 * k, s * RY, RETO_INI + 200 * (k + 1), s * RY, rot="07")
    trilho(RETO_INI, s * RY, JUNTA[0], s * JUNTA[1], rot="07")
    trilho(JUNTA[0], s * JUNTA[1], BOCA[0], s * BOCA[1], cor="#5d6472", rot="07b")
    for (px, py), cor in (((RETO_INI, RY), VERDE), ((BOCA[0], BOCA[1]), LAR)):
        ax.add_patch(Circle((px, s * py), 11, fc="none", ec=cor, lw=2.5, zorder=8))

for s_ in (1, -1):
    ax.add_patch(Circle((JUNTA[0], s_ * JUNTA[1]), 9, fc="none", ec="#2f6db5", lw=2, zorder=8))
ax.annotate(f"junta 07/07b: {JUNTA[0]:.0f} mm da borda de trás,\n{JUNTA[1]:.0f} mm da linha", (JUNTA[0], JUNTA[1] - 12), (30, 95),
            fontsize=11, color="#2f6db5", fontweight="bold", arrowprops=dict(arrowstyle="-|>", color="#2f6db5", lw=1.2))

def cota(x0, x1, y, txt, cor=LAR, fs=13, dy=12):
    ax.annotate("", (x0, y), (x1, y), arrowprops=dict(arrowstyle="<|-|>", color=cor, lw=1.6, shrinkA=0, shrinkB=0), zorder=9)
    ax.text((x0 + x1) / 2, y + dy, txt, ha="center", va="bottom", fontsize=fs, color=cor, fontweight="bold",
            bbox=dict(boxstyle="round,pad=0.15", fc="white", ec="none"), zorder=10)
    for x in (x0, x1):
        ax.plot([x, x], [y - 16, y + 16], color=cor, lw=1.1, zorder=9)

def cota_v(x, y0, y1, txt, cor=INK, fs=12):
    ax.annotate("", (x, y0), (x, y1), arrowprops=dict(arrowstyle="<|-|>", color=cor, lw=1.5, shrinkA=0, shrinkB=0), zorder=9)
    ax.text(x + 14, (y0 + y1) / 2, txt, ha="left", va="center", fontsize=fs, color=cor, fontweight="bold", rotation=90,
            bbox=dict(boxstyle="round,pad=0.12", fc="white", ec="none"), zorder=10)

cota(0, RETO_INI, 640, "260: início dos trilhos retos", cor=VERDE)
cota(RETO_INI, RETO_FIM, 560, "600: 3 trilhos 07 em linha (2 lados)", cor=VERDE)
cota(0, X, 470, "540: borda de trás → X", cor=LAR, fs=12)
cota(0, BOCA[0], 380, f"{BOCA[0]:.0f}", cor=LAR, fs=11.5)
for x in (BOCA[0], RETO_INI, X, RETO_FIM):
    ax.plot([x, x], [-560, 660], color="#999", lw=0.7, ls=":", zorder=1)
cota(RETO_FIM, L, 560, "740 até a borda da frente", cor=MUTED, fs=12)
cota_v(RETO_FIM + 70, 0, 195, "195: linha → face interna", cor=VERDE)
cota_v(RETO_FIM + 190, -195, 195, "390 entre as faces internas", cor=VERDE)
cota_v(RETO_FIM + 310, 0, RY, "205: linha → centro do trilho", cor=MUTED, fs=11)
cota_v(-60, 0, BOCA[1], f"{BOCA[1]:.0f}: linha → centro da boca", cor=LAR)
cota_v(L + 70, -W / 2, 0, "420"); cota_v(L + 70, 0, W / 2, "420")
ax.annotate(f"BOCA do funil: {BOCA[0]:.0f} mm da borda de trás,\n{BOCA[1]:.0f} mm da linha azul (centro do trilho)", (BOCA[0] + 8, -BOCA[1] - 12), (60, -580),
            fontsize=12, color=LAR, fontweight="bold", arrowprops=dict(arrowstyle="-|>", color=LAR, lw=1.3))
ax.annotate("INÍCIO do reto: 260 mm da borda de trás,\n205 mm da linha (centro do trilho)", (RETO_INI + 8, -RY - 12), (420, -470),
            fontsize=12, color=VERDE, fontweight="bold", arrowprops=dict(arrowstyle="-|>", color=VERDE, lw=1.3))
ax.text(-150, -210, "BORDA DE TRÁS (entrada do robô)", ha="center", va="center", fontsize=12.5, color=INK, fontweight="bold", rotation=90)
ax.text(L, -W / 2 - 25, "BORDA DA FRENTE (poste)", ha="right", va="top", fontsize=12.5, color=INK, fontweight="bold")

txt = ("Peças: 8 × trilho 07 (200 mm) + 2 × trilho 07b (83 mm); 2 parafusos 4 × 20 mm por peça (faça um furo-guia fino antes).\n"
       "1. Trilhos retos (3 de cada lado): centro a 205 mm da linha azul (a face de DENTRO fica a 195 mm), do 260 ao 860 mm da borda de trás.\n"
       f"2. Marque a BOCA do funil de cada lado: {BOCA[0]:.0f} mm da borda de trás e {BOCA[1]:.0f} mm da linha azul (centro do trilho).\n"
       f"3. Funil: 07 + 07b em linha, do início do trilho reto (círculo verde) até a boca (círculo laranja); a junta 07/07b fica a {JUNTA[0]:.0f} mm da borda de trás e {JUNTA[1]:.0f} mm da linha. Lados espelhados.\n"
       "4. Confira: entre as faces de dentro dos trilhos retos, 390 mm em toda a extensão. O X, a linha e o poste não mudam.")
fig.text(0.03, 0.025, txt, fontsize=13, color=INK, va="bottom", linespacing=1.6, bbox=dict(boxstyle="round,pad=0.6", fc="#f6f7f9", ec="#cccccc"))
fig.savefig("/out/montagem_trilhos_390mm.png", facecolor="white")
print("boca", [round(v, 1) for v in BOCA], "junta", [round(v, 1) for v in JUNTA])
