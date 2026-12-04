import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle, FancyBboxPatch

plt.rcParams.update({"font.family": "DejaVu Sans"})
INK, MUTED, AZUL, LAR, VERDE, MDF = "#1f2430", "#5b6170", "#2f6db5", "#d9661f", "#1f8a4c", "#e2c9a3"
L, W = 1600, 840                      # chapa (mm); x=0 na borda de TRÁS, x=1600 na borda da FRENTE
X, P, Q = 540, 1480, 193              # X, centro do poste, meia distância entre quadris

fig = plt.figure(figsize=(20, 15.2), dpi=110)
ax = fig.add_axes([0.03, 0.20, 0.94, 0.68]); ax.set_aspect("equal"); ax.axis("off")
ax.set_xlim(-700, 1850); ax.set_ylim(-700, 760)
fig.text(0.03, 0.972, "Marcação na chapa de MDF (vista de cima)", fontsize=27, fontweight="bold", color=INK, va="top")
fig.text(0.03, 0.93, "Medidas em mm (e cm). Meça tudo a partir das bordas da chapa, com a trena acertada. Fita azul = linha de centro; X laranja; fitas verdes = quadris.",
         fontsize=14, color=MUTED, va="top")

ax.add_patch(Rectangle((0, -W / 2), L, W, fc=MDF, ec=INK, lw=2, zorder=1))
ax.plot([0, L], [0, 0], color=AZUL, lw=6, solid_capstyle="butt", zorder=2)                 # linha de centro
for xq in (X - Q, X + Q):
    ax.plot([xq, xq], [-80, 80], color=VERDE, lw=8, solid_capstyle="butt", zorder=3)        # marcas dos quadris
for s in (1, -1):
    ax.plot([X - 55, X + 55], [-55 * s, 55 * s], color=LAR, lw=8, solid_capstyle="round", zorder=4)   # X
ax.add_patch(Rectangle((P - 50, -50), 100, 100, fc="#e8833a", ec=INK, lw=1.5, zorder=3))      # pé do poste
ax.add_patch(Rectangle((P - 10, -10), 20, 20, fc="#7a5a3a", ec=INK, lw=1, zorder=4))           # poste
ax.add_patch(Rectangle((P - 19 - 6, -100), 6, 200, fc="white", ec=INK, lw=1, zorder=5))       # placa (face para o X)
ax.annotate("", (P - 140, -150), (P - 40, -150), arrowprops=dict(arrowstyle="-|>", color=INK, lw=2))
ax.text(P - 90, -185, "tag virada\npara o X", ha="center", va="top", fontsize=12, color=INK)
# ponto de preparação (no chão, fora da chapa)
xp = X - 1100
for s in (1, -1):
    ax.plot([xp - 40, xp + 40], [-40 * s, 40 * s], color=MUTED, lw=4, zorder=4)
ax.plot([xp, 0], [0, 0], color=AZUL, lw=2, ls="--", zorder=1)
ax.text(xp, -80, "ponto de preparação\n(no chão, fora da chapa)", ha="center", va="top", fontsize=12, color=MUTED)

def cota(x0, x1, y, txt, cor=LAR, fs=14, z=9, dy=14):
    ax.annotate("", (x0, y), (x1, y), arrowprops=dict(arrowstyle="<|-|>", color=cor, lw=1.8, shrinkA=0, shrinkB=0), zorder=z)
    ax.text((x0 + x1) / 2, y + dy, txt, ha="center", va="bottom", fontsize=fs, color=cor, fontweight="bold",
            bbox=dict(boxstyle="round,pad=0.15", fc="white", ec="none"), zorder=z + 1)
    for x in (x0, x1):
        ax.plot([x, x], [y - 18, y + 18], color=cor, lw=1.2, zorder=z)

def cota_v(x, y0, y1, txt, cor=INK, fs=13):
    ax.annotate("", (x, y0), (x, y1), arrowprops=dict(arrowstyle="<|-|>", color=cor, lw=1.6, shrinkA=0, shrinkB=0), zorder=9)
    ax.text(x + 18, (y0 + y1) / 2, txt, ha="left", va="center", fontsize=fs, color=cor, fontweight="bold", rotation=90,
            bbox=dict(boxstyle="round,pad=0.15", fc="white", ec="none"), zorder=10)

# cotas de cima (a partir da borda de trás)
cota(0, X, 560, "540 mm (54 cm): borda de TRÁS → X")
cota(X, P, 560, "940 mm (94 cm): X → centro do poste")
cota(P, L, 560, "120 mm", fs=13)
cota(0, L, 680, "1600 mm (160 cm)", cor=INK)
# quadris
cota(X - Q, X, 230, "193", cor=VERDE, fs=13, dy=8)
cota(X, X + Q, 230, "193", cor=VERDE, fs=13, dy=8)
cota(0, X - Q, 330, "347 mm: borda de trás → fita verde de trás", cor=VERDE, fs=12)
cota(0, X + Q, 430, "733 mm: borda de trás → fita verde da frente", cor=VERDE, fs=12)
for x in (X - Q, X, X + Q, P):
    ax.plot([x, x], [90, 700 if x in (X, P) else 440], color="#999", lw=0.8, ls=":", zorder=1)
# cotas de baixo (conferência a partir da frente) e largura
cota(X, L, -620, "1060 mm (106 cm): X → borda da FRENTE (para conferir)", cor=MUTED, fs=13)
cota(xp, X, -330, "1100 mm (110 cm)", cor=MUTED, fs=13)
cota_v(L + 60, -W / 2, 0, "420 mm (42 cm)")
cota_v(L + 60, 0, W / 2, "420 mm (42 cm)")
cota_v(L + 190, -W / 2, W / 2, "840 mm (84 cm)")
for y in (-W / 2, 0, W / 2):
    ax.plot([L, L + 220], [y, y], color="#999", lw=0.8, ls=":", zorder=1)

ax.text(-20, -W / 2 - 30, "BORDA DE TRÁS\n(o robô entra por aqui)", ha="left", va="top", fontsize=13, color=INK, fontweight="bold")
ax.text(L, -W / 2 - 30, "BORDA DA FRENTE\n(lado do poste)", ha="right", va="top", fontsize=13, color=INK, fontweight="bold")

passos = ("Como marcar:\n"
          "1. Linha de centro: em cada borda curta, marque 420 mm a partir de um canto (confira do outro: 420). Ligue as marcas com fita azul.\n"
          "2. X: na linha, 540 mm a partir da borda de TRÁS (confira: 1060 mm até a frente).\n"
          "3. Fitas verdes: na linha, a 347 mm e a 733 mm da borda de trás (193 mm de cada lado do X).\n"
          "4. Poste: centro do pé na linha, a 120 mm da borda da FRENTE (940 mm do X). Parafuse o pé.\n"
          "5. Tag: centro a 300 mm do TOPO do MDF, face virada para o X, placa a 90° da linha. Cole o papel inteiro.")
fig.text(0.03, 0.025, passos, fontsize=13.5, color=INK, va="bottom", linespacing=1.55,
         bbox=dict(boxstyle="round,pad=0.6", fc="#f6f7f9", ec="#cccccc"))
fig.savefig("/out/marcacao_chapa_mdf.png", facecolor="white")
print("ok")
