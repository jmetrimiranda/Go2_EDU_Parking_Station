import math, numpy as np, trimesh, matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle, Circle, Polygon, FancyArrowPatch, Arc

plt.rcParams.update({"font.family": "DejaVu Sans"})
INK, MUTED, VERDE, LAR, AZUL, ROXO = "#1f2430", "#5b6170", "#1f8a4c", "#d9661f", "#2f6db5", "#7a3fb0"
PET, ALU, OURO, SERVO, PARAF = "#4c9be8", "#c9ced6", "#d4a63a", "#2b2f38", "#8a8f99"

fig = plt.figure(figsize=(21, 9.8), dpi=100)
fig.text(0.015, 0.975, "Como montar: pinhão + horn, e pinhão + cremalheira", fontsize=28, fontweight="bold", color=INK, va="top")
fig.text(0.015, 0.915, "Azul = peças impressas (PETG).  Cinza claro = horn de metal.  Dourado = eixo do servo.", fontsize=14.5, color=MUTED, va="top")

# ================= painel 1: pinhão + horn (vista de lado, em corte, peças separadas) =================
a = fig.add_axes([0.0, 0.03, 0.48, 0.86]); a.set_aspect("equal"); a.axis("off"); a.set_xlim(-98, 66); a.set_ylim(-4, 100)
a.set_title("1) PINHÃO + HORN — vista de lado, cortada ao meio (peças afastadas para ver a ordem)", fontsize=14.5, fontweight="bold", color=INK, loc="left")
R = lambda x0, z0, w, h, **k: a.add_patch(Rectangle((x0, z0), w, h, **k))
# servo (só a parte de cima, corpo cortado)
R(-11.5, 22, 45.4, 12.9, fc=SERVO, ec="none")
zz = [(-11.5 + k * 45.4 / 10, 22 + (1.5 if k % 2 else -1.5)) for k in range(11)]
a.add_patch(Polygon([(-11.5, 34.9), (33.9, 34.9)] + zz[::-1], fc=SERVO, ec="#111"))
a.text(11, 28.5, "SERVO STS3215 (corpo cortado)", color="white", ha="center", va="center", fontsize=11, fontweight="bold")
R(-3, 34.9, 6, 4, fc=OURO, ec="#7a5a10"); a.text(4.5, 37, "eixo dourado", fontsize=10.5, color="#7a5a10", fontweight="bold", va="center")
# horn (z 45..48.2) + cubo embaixo
R(-10, 45, 20, 3.2, fc=ALU, ec="#7d8594", lw=1.5); R(-4.5, 42, 9, 3, fc=ALU, ec="#7d8594", lw=1.5)
for x in (-6.7, 6.7):
    R(x - 1.2, 45, 2.4, 3.2, fc="white", ec="#7d8594", lw=0.8, hatch="////")
R(-1.6, 45, 3.2, 3.2, fc="white", ec="#7d8594", lw=0.8)
# parafuso central
R(-2.8, 57, 5.6, 2.5, fc=PARAF, ec="#333"); R(-1.5, 50, 3, 7, fc=PARAF, ec="#333")
# pinhão em corte: corpo 51 x 8, rebaixo Ø19,6 x 5 em cima, furo central Ø6,4, furos M3 na aba de 3 mm
P0 = 66.0
pts = [(-25.5, 0), (-6.7 - 1.65, 0), (-6.7 - 1.65, 3), (-9.8, 3), (-9.8, 8), (-25.5, 8)]
a.add_patch(Polygon([(x, P0 + z) for x, z in pts], fc=PET, ec="#1d4f82", lw=1.2))
a.add_patch(Polygon([(-x, P0 + z) for x, z in pts], fc=PET, ec="#1d4f82", lw=1.2))
for s_ in (1, -1):   # aba entre o furo M3 e o furo central
    xs = sorted([s_ * (6.7 - 1.65), s_ * 3.2]); R(xs[0], P0, xs[1] - xs[0], 3, fc=PET, ec="#1d4f82", lw=1.2)
a.text(0, P0 + 9.3, "rebaixo (5 mm)", ha="center", fontsize=10.5, color="#1d4f82", fontweight="bold")
a.text(-18, P0 + 4, "pinhão Ø51", ha="center", va="center", fontsize=10, color="white", fontweight="bold")
# parafusos M3x6
for x in (-6.7, 6.7):
    R(x - 2.75, 87, 5.5, 3, fc=PARAF, ec="#333"); R(x - 1.5, 81, 3, 6, fc=PARAF, ec="#333")
    a.annotate("", (x, P0 + 3.3), (x, 80.5), arrowprops=dict(arrowstyle="-|>", color=VERDE, lw=1.8, ls="--"))
a.annotate("", (0, 48.6), (0, 49.6), arrowprops=dict(arrowstyle="-|>", color=VERDE, lw=1.8))
a.annotate("", (0, 39.3), (0, 41.6), arrowprops=dict(arrowstyle="-|>", color=VERDE, lw=1.8))
a.annotate("", (-22, 49), (-22, 65.5), arrowprops=dict(arrowstyle="-|>", color=VERDE, lw=1.8, ls="--"))
def passo(n, z, txt):
    a.text(-94, z, f"{n}", fontsize=17, fontweight="bold", color="white", ha="center", va="center",
           bbox=dict(boxstyle="circle,pad=0.25", fc=VERDE, ec="none"))
    a.text(-90, z, txt, fontsize=12, color=INK, va="center", fontweight="bold")
passo(1, 43.5, "horn no eixo dourado\n(lado do cubo para baixo)")
passo(2, 55, "parafuso central do horn\n(vem com o servo)")
passo(3, 70, "pinhão: face LISA para baixo,\nencostando no horn;\nrebaixo para cima")
passo(4, 87.5, "4 parafusos M3 × 6\npor cima, no rebaixo")
a.annotate("aba de 3 mm", (8.2, P0 + 1.5), (30, 63), fontsize=11, color="#1d4f82", fontweight="bold",
           arrowprops=dict(arrowstyle="-|>", color="#1d4f82", lw=1.2))
a.annotate("furos com ROSCA M3\n(círculo de 13,4 mm)", (6.7, 46.5), (30, 48), fontsize=11, color=MUTED, fontweight="bold",
           arrowprops=dict(arrowstyle="-|>", color=MUTED, lw=1.2))
a.text(-94, 16, "• Gire o pinhão até os 4 furos dele ficarem em cima dos 4 furos do horn.\n"
       "• O M3 × 6 pega 3 mm na aba do pinhão + 3 mm na rosca do horn.\n"
       "• A ponta do parafuso NÃO pode passar do horn (rasparia no servo).\n"
       "• Na bancada pode montar nesta ordem. Na torre (depois) o servo fica de\n   cabeça para baixo: a ordem está no guia da Parte 3.",
       fontsize=11.5, color=INK, va="top", ha="left", linespacing=1.45, bbox=dict(boxstyle="round,pad=0.5", fc="#f6f7f9", ec="#cccccc"))

# ================= painel 2: pinhão + cremalheira (vista de cima, geometria real) =================
b = fig.add_axes([0.49, 0.06, 0.5, 0.83]); b.set_aspect("equal"); b.axis("off")
b.set_title("2) PINHÃO + CREMALHEIRA — vista de cima (medidas reais das peças)", fontsize=14.5, fontweight="bold", color=INK, loc="left")
def secao(caminho, z, T):
    m = trimesh.load(caminho); s = m.section(plane_origin=[0, 0, z], plane_normal=[0, 0, 1]); out = []
    for ent in s.entities:
        p = s.vertices[ent.points][:, :2]; out.append(T(p))
    return out
# cremalheira: eixo ao longo de y (local); no desenho X = y_local, Y = x_local (dentes para cima)
Tr = lambda p: np.c_[p[:, 1], p[:, 0]]
for e in secao("/out/pt/02_cremalheira_dedo.stl", 0.0, Tr):
    b.fill(e[:, 0], e[:, 1], fc=PET, ec="#1d4f82", lw=0.6, zorder=2)
# pinhão: eixo em (Xc, 31.875); seção na aba (z=6.5 no STL original)
Xc, Yc = 62.0, 31.875
for e in secao("/out/pt/03_pinhao_m1.5_z32.stl", 6.5, lambda p: p + [Xc, Yc]):
    b.fill(e[:, 0], e[:, 1], fc=PET, ec="#1d4f82", lw=0.6, alpha=0.95, zorder=3)
b.add_patch(Circle((Xc, Yc), 24.0, fc="none", ec=LAR, lw=1.2, ls=(0, (4, 3)), zorder=4))
# ponta larga 04b no nariz (frente, y_local −18..−12 → X −18..−12)
b.add_patch(Rectangle((-18, -10), 6, 20, fc=PET, ec="#1d4f82", lw=1, zorder=2))
b.add_patch(Rectangle((-12, -2.5), 7, 5, fc=PET, ec="#1d4f82", lw=0.6, ls="--", zorder=1))
b.set_xlim(-48, 200); b.set_ylim(-48, 78)
# setas de movimento
b.add_patch(Arc((Xc, Yc), 62, 62, theta1=200, theta2=340, color=VERDE, lw=2.5, zorder=5))
b.annotate("", (Xc - 29, Yc - 11), (Xc - 26.5, Yc - 15.5), arrowprops=dict(arrowstyle="-|>", color=VERDE, lw=2.5), zorder=5)
b.annotate("", (-30, -24), (60, -24), arrowprops=dict(arrowstyle="-|>,head_width=0.6,head_length=1.2", color=VERDE, lw=3))
b.text(15, -30, "AVANÇA: a ponta vai até o botão", ha="center", va="top", fontsize=12.5, color=VERDE, fontweight="bold")
b.annotate("", (160, -24), (100, -24), arrowprops=dict(arrowstyle="-|>,head_width=0.6,head_length=1.2", color=ROXO, lw=3))
b.text(130, -30, "RECUA (gira ao contrário)", ha="center", va="top", fontsize=12.5, color=ROXO, fontweight="bold")
# rótulos
b.annotate("pinhão (32 dentes)", (Xc + 20, Yc + 22), (110, 66), fontsize=12, color="#1d4f82", fontweight="bold",
           arrowprops=dict(arrowstyle="-|>", color="#1d4f82", lw=1.2))
b.annotate("círculo primitivo (laranja): é onde os\ndentes se encostam; fica bem em cima\ndos dentes da cremalheira", (Xc + 23.5, Yc - 5),
           (110, 40), fontsize=11, color=LAR, fontweight="bold", arrowprops=dict(arrowstyle="-|>", color=LAR, lw=1.2))
b.annotate("cremalheira: os dentes ficam virados\npara o pinhão", (140, 8), (118, 18), fontsize=11, color="#1d4f82", fontweight="bold",
           arrowprops=dict(arrowstyle="-|>", color="#1d4f82", lw=1.2))
b.annotate("ponta larga 04b\n(pino encaixa no furo\nde 5,2 mm do nariz)", (-15, 9), (-46, 40), fontsize=11, color="#1d4f82", fontweight="bold",
           arrowprops=dict(arrowstyle="-|>", color="#1d4f82", lw=1.2))
b.annotate("furo M3 para o batente\n(no fim do curso)", (170, 0), (150, -44), fontsize=10.5, color=MUTED, fontweight="bold",
           arrowprops=dict(arrowstyle="-|>", color=MUTED, lw=1.0))
b.text(-46, 74, "1 volta do pinhão = 150,8 mm de curso  |  o mecanismo usa 121 mm (~289° do servo)", fontsize=12, color=INK, fontweight="bold")
b.text(-46, -40, "TESTE NA MÃO: engrene os dois e gire o pinhão devagar. A cremalheira tem que andar\n"
       "lisa, sem travar e sem pular dente. Se travar, me diga em que ponto (pode ter rebarba).",
       fontsize=11.5, color=INK, va="top", bbox=dict(boxstyle="round,pad=0.5", fc="#f6f7f9", ec="#cccccc"))
fig.savefig("/img/montagem_pinhao_horn_cremalheira.png", facecolor="white")
print("ok")
