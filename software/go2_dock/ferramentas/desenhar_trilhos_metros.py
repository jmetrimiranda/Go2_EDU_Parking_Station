"""Montagem dos trilhos na chapa (corredor de 0.390 m), vista de cima em pé, medidas em metros.
Para os lados: do CENTRO da fita azul até a FACE DE DENTRO do trilho. Para a frente: da BORDA DE TRÁS da chapa."""
import math
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle, Polygon, Circle

plt.rcParams.update({"font.family": "DejaVu Sans"})
INK, MUTED = "#1f2430", "#5b6170"
AZUL, VERDE, LAR, ROXO, RISCO = "#2f6db5", "#1f8a4c", "#d9661f", "#7a3fb0", "#c0392b"
MDF, TRILHO, TRILHO_B = "#e2c9a3", "#3d4350", "#6a7180"
LARG, COMP = 835, 1600            # largura medida pelo usuário (0.835 m, 01/12/2026); comprimento nominal
X_Y, POSTE_Y = 540, 1480
FACE, RW = 195, 20                # face de dentro a 0.195 do centro da fita; trilho de 20 mm
RC = FACE + RW / 2                # centro do trilho (0.205)
INI, FIM = 260, 860
ANG = math.atan2(130, 240); SA, CA = math.sin(ANG), math.cos(ANG)
def ao_longo(p, d):               # (lateral, longitudinal), andando pelo funil em direção à boca
    return (p[0] + d * SA, p[1] - d * CA)
S = (RC, INI); J, M = ao_longo(S, 200), ao_longo(S, 283)
S_in = (S[0] - 10 * CA, S[1] - 10 * SA); M_in = ao_longo(S_in, 283)
TAG = "%.3f"

fig = plt.figure(figsize=(22, 17), dpi=100)
fig.text(0.02, 0.975, "Onde colocar os trilhos na chapa — medidas em METROS", fontsize=28, fontweight="bold", color=INK, va="top")
fig.text(0.02, 0.937, "Para os LADOS: do CENTRO (meio) da fita azul até a FACE DE DENTRO do trilho.     "
         "Para a FRENTE: da BORDA DE TRÁS da chapa (por onde o robô entra).", fontsize=15.5, color=INK, va="top")

ax = fig.add_axes([0.0, 0.02, 0.56, 0.9]); ax.set_aspect("equal"); ax.axis("off")
ax.set_xlim(-860, 920); ax.set_ylim(-300, 1700)

# chapa, fita, X, poste
ax.add_patch(Rectangle((-LARG / 2, 0), LARG, COMP, fc=MDF, ec=INK, lw=2.5, zorder=1))
ax.add_patch(Rectangle((-18, 0), 36, COMP, fc=AZUL, ec="none", zorder=2))
ax.plot([0, 0], [0, COMP], color="white", lw=1.2, ls=(0, (6, 4)), zorder=3)
for s in (1, -1):
    ax.plot([-45 * s, 45 * s], [X_Y - 45, X_Y + 45], color=LAR, lw=8, solid_capstyle="round", zorder=5)
ax.add_patch(Rectangle((-50, POSTE_Y - 50), 100, 100, fc="#e8833a", ec=INK, lw=1.5, zorder=4))
ax.add_patch(Rectangle((-100, POSTE_Y - 56), 200, 8, fc="white", ec=INK, lw=1.2, zorder=5))

# patas do robô parado no X (cinemática do Go2: ±0.142 para o lado, ±0.193 para frente/trás)
for sx in (1, -1):
    for sy in (1, -1):
        ax.add_patch(Circle((sx * 142, X_Y + sy * 193), 22, fc="white", ec=MUTED, lw=1.5, ls="--", alpha=0.9, zorder=4))

def trilho(p0, p1, cor, rot):
    dx, dy = p1[0] - p0[0], p1[1] - p0[1]; n = math.hypot(dx, dy); ux, uy = -dy / n * RW / 2, dx / n * RW / 2
    ax.add_patch(Polygon([(p0[0] + ux, p0[1] + uy), (p1[0] + ux, p1[1] + uy), (p1[0] - ux, p1[1] - uy), (p0[0] - ux, p0[1] - uy)],
                         fc=cor, ec="white", lw=1.2, zorder=6))
    for t in (30 / n, 1 - 30 / n):
        ax.add_patch(Circle((p0[0] + dx * t, p0[1] + dy * t), 4.5, fc="white", ec="none", zorder=7))
    ax.text(p0[0] + dx / 2, p0[1] + dy / 2, rot, ha="center", va="center", fontsize=8, color="white", fontweight="bold",
            rotation=math.degrees(math.atan2(dy, dx)) - (180 if dx < 0 else 0), zorder=8)

for s in (1, -1):
    for k in range(3):
        trilho((s * RC, INI + 200 * k), (s * RC, INI + 200 * (k + 1)), TRILHO, "07")
    trilho((s * S[0], S[1]), (s * J[0], J[1]), TRILHO, "07")
    trilho((s * J[0], J[1]), (s * M[0], M[1]), TRILHO_B, "07b")
    # risco a lápis: a face de dentro do trilho encosta nele
    ax.plot([s * FACE, s * FACE], [INI - 25, FIM + 25], color=RISCO, lw=2, ls=(0, (5, 3)), zorder=9)
    ax.plot([s * FACE, s * M_in[0]], [INI, M_in[1]], color=RISCO, lw=2, ls=(0, (5, 3)), zorder=9)
    ax.add_patch(Circle((s * FACE, INI), 13, fc="none", ec=VERDE, lw=3, zorder=10))
    ax.add_patch(Circle((s * M_in[0], M_in[1]), 13, fc="none", ec=ROXO, lw=3, zorder=10))

SETA = dict(arrowstyle="<|-|>,head_width=0.4,head_length=0.8", lw=2.2, shrinkA=0, shrinkB=0)
def rotulo(x, y, num, legenda, cor, fs=20):
    t = num if not legenda else f"{num}\n{legenda}"
    tx = ax.text(x, y, t, ha="center", va="center", fontsize=fs, color=cor, fontweight="bold", linespacing=1.15, zorder=12,
                 bbox=dict(boxstyle="round,pad=0.25", fc="white", ec=cor, lw=1.5))
    if legenda:   # legenda menor que o número
        tx.set_text(""); ax.text(x, y + 14, num, ha="center", va="bottom", fontsize=fs, color=cor, fontweight="bold", zorder=12,
                                 bbox=dict(boxstyle="round,pad=0.2", fc="white", ec=cor, lw=1.5))
        ax.text(x, y - 4, legenda, ha="center", va="top", fontsize=11.5, color=cor, fontweight="bold", zorder=12,
                bbox=dict(boxstyle="round,pad=0.15", fc="white", ec="none", alpha=0.9))

def cota_h(x0, x1, y, num, legenda, cor, ext=(), fs=20, acima=0):
    ax.annotate("", (x0, y), (x1, y), arrowprops=dict(SETA, color=cor), zorder=11)
    for (x, yo) in ext:
        ax.plot([x, x], [yo, y + (12 if y > yo else -12)], color=cor, lw=1, ls=":", zorder=11)
    rotulo((x0 + x1) / 2, y + acima, num, legenda, cor, fs)

def cota_v(x, y0, y1, num, legenda, cor, ext=(), fs=20, yt=None):
    ax.annotate("", (x, y0), (x, y1), arrowprops=dict(SETA, color=cor), zorder=11)
    for (xo, y) in ext:
        ax.plot([xo, x + (12 if x > xo else -12)], [y, y], color=cor, lw=1, ls=":", zorder=11)
    rotulo(x, (y0 + y1) / 2 if yt is None else yt, num, legenda, cor, fs)

# para os lados (do centro da fita)
cota_h(-FACE, FACE, 990, TAG % (2 * FACE / 1000), "entre as faces de dentro", VERDE, ext=[(-FACE, FIM), (FACE, FIM)])
cota_h(0, FACE, 1130, TAG % (FACE / 1000), "", VERDE, ext=[(FACE, 1000)], acima=45)
cota_h(-FACE, 0, 1130, TAG % (FACE / 1000), "", VERDE, ext=[(-FACE, 1000)], acima=45)
ax.plot([0, 0], [1115, 1255], color=VERDE, lw=1, ls=":", zorder=11)
ax.text(0, 1265, "do CENTRO da fita até a FACE DE DENTRO", ha="center", va="bottom", fontsize=12.5, color=VERDE, fontweight="bold",
        zorder=12, bbox=dict(boxstyle="round,pad=0.2", fc="white", ec="none"))
cota_h(0, M_in[0], -85, TAG % (M_in[0] / 1000), "", ROXO, ext=[(M_in[0], M_in[1])])
cota_h(-M_in[0], 0, -85, TAG % (M_in[0] / 1000), "", ROXO, ext=[(-M_in[0], M_in[1])])
ax.text(0, -135, "boca do funil (do centro da fita até a face de dentro)", ha="center", va="top", fontsize=11.5, color=ROXO, fontweight="bold")
cota_h(-LARG / 2, LARG / 2, -235, TAG % (LARG / 1000), "", INK, ext=[(-LARG / 2, 0), (LARG / 2, 0)])
ax.text(0, -275, "largura da chapa (medida por você)", ha="center", va="top", fontsize=11.5, color=INK, fontweight="bold")

# para a frente (da borda de trás)
cota_v(-560, 0, INI, TAG % (INI / 1000), "começo dos\ntrilhos retos", VERDE, ext=[(-FACE - RW, INI)])
cota_v(-560, INI, FIM, TAG % ((FIM - INI) / 1000), "trilhos retos\n(3 × 07)", VERDE, ext=[(-FACE - RW, FIM)])
cota_v(-760, 0, COMP, TAG % (COMP / 1000), "comprimento", MUTED, ext=[(-LARG / 2, COMP), (-LARG / 2, 0)], fs=17, yt=1250)
cota_v(560, 0, X_Y, TAG % (X_Y / 1000), "borda de trás\n→ centro do X", LAR, ext=[(45, X_Y)])
ax.plot([-LARG / 2, -775], [0, 0], color=MUTED, lw=1, ls=":"); ax.plot([LARG / 2, 575], [0, 0], color=LAR, lw=1, ls=":")

ax.annotate("patas do robô parado no X\nfolga ≈ 0.03 de cada lado", (164, X_Y + 200), (470, 800), fontsize=12, color=MUTED,
            fontweight="bold", arrowprops=dict(arrowstyle="-|>", color=MUTED, lw=1.2), zorder=12)
ax.annotate("poste + tag (não mexe)", (55, POSTE_Y), (470, POSTE_Y), fontsize=12, color=INK, fontweight="bold", va="center",
            arrowprops=dict(arrowstyle="-|>", color=INK, lw=1.2), zorder=12)
ax.annotate("fita azul", (10, 1360), (470, 1340), fontsize=12, color=AZUL, fontweight="bold", va="center",
            arrowprops=dict(arrowstyle="-|>", color=AZUL, lw=1.2), zorder=12)
ax.text(0, COMP + 30, "BORDA DA FRENTE (poste)", ha="center", va="bottom", fontsize=14, color=INK, fontweight="bold")
ax.text(LARG / 2 + 10, -30, "BORDA DE TRÁS\n(entrada do robô)", ha="left", va="top", fontsize=12, color=INK, fontweight="bold")

# ---- detalhe: de onde medir para os lados
dx = fig.add_axes([0.57, 0.555, 0.415, 0.33]); dx.set_aspect("equal"); dx.axis("off")
dx.set_xlim(-95, 290); dx.set_ylim(-75, 150)
FITA = 48
dx.add_patch(Rectangle((-95, -40), 385, 160, fc=MDF, ec="none"))
dx.add_patch(Rectangle((-FITA / 2, -40), FITA, 160, fc=AZUL, ec="none"))
dx.plot([0, 0], [-40, 120], color="white", lw=2, ls=(0, (6, 4)))
dx.add_patch(Rectangle((FACE, -40), RW, 160, fc=TRILHO, ec="white", lw=1.2))
dx.plot([FACE, FACE], [-40, 120], color=RISCO, lw=2.5, ls=(0, (5, 3)))
dx.text(FACE + RW / 2, 95, "trilho", rotation=90, ha="center", va="center", color="white", fontsize=12, fontweight="bold")
def dcota(x0, x1, y, txt, cor, fs):
    dx.annotate("", (x0, y), (x1, y), arrowprops=dict(SETA, color=cor))
    dx.text((x0 + x1) / 2, y + 5, txt, ha="center", va="bottom", fontsize=fs, color=cor, fontweight="bold",
            bbox=dict(boxstyle="round,pad=0.2", fc="white", ec="none"))
dcota(0, FACE, 85, "0.195  ← use esta", VERDE, 19)
dcota(FITA / 2, FACE, 5, "se medir da BEIRADA da fita:\n0.195 − metade da largura da fita\n(ex.: fita de 0.048 → 0.171)", MUTED, 11.5)
dx.text(0, -48, "centro\nda fita", ha="center", va="top", fontsize=12, color=AZUL, fontweight="bold")
dx.text(FACE, -48, "face de\ndentro", ha="center", va="top", fontsize=12, color=RISCO, fontweight="bold")
dx.set_title("DETALHE: de onde medir para os lados (vista de cima)", fontsize=16, fontweight="bold", color=INK, loc="left")

passos = (
    "PASSO A PASSO\n"
    "1. Risque a lápis a 0.195 do CENTRO da fita, dos dois lados,\n"
    "    de 0.260 até 0.860 da borda de trás (tracejado vermelho).\n"
    "2. Encoste a FACE DE DENTRO dos 3 trilhos 07 no risco\n"
    "    (o trilho fica do lado de fora do risco, longe da fita).\n"
    "3. Confira 0.390 entre as faces de dentro no começo, no meio\n"
    "    e no fim. Deu 0.390 nos três? Parafuse (furo-guia antes).\n"
    "4. Funil: risque do círculo verde (0.195 / 0.260) até o\n"
    "    círculo roxo: 0.331 do centro da fita, rente à borda de trás.\n"
    "    Encoste o 07 e depois o 07b nesse risco (o 07b na boca).\n"
    "\n"
    "OBSERVAÇÕES\n"
    "• A largura de 0.835 não muda nada: os trilhos seguem a fita,\n"
    "   não as bordas da chapa.\n"
    "• Já riscou a 0.205 pela imagem anterior? Também está certo:\n"
    "   0.205 é o MEIO do trilho, que dá a face de dentro em 0.195.\n"
    "• O X tem que estar a 0.540 da borda de trás. Se não estiver,\n"
    "   me avise antes de parafusar."
)
fig.text(0.575, 0.53, passos, fontsize=15, color=INK, va="top", linespacing=1.55,
         bbox=dict(boxstyle="round,pad=0.7", fc="#f6f7f9", ec="#cccccc"))
fig.savefig("/out/montagem_trilhos_metros.png", facecolor="white")
print("boca face de dentro", [round(v, 1) for v in M_in], "boca centro", [round(v, 1) for v in M])
