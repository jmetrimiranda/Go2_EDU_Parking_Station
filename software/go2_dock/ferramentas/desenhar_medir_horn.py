import math
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Circle, FancyBboxPatch, Rectangle

plt.rcParams.update({"font.family": "DejaVu Sans"})
INK, MUTED, VERDE, LAR, AZUL = "#1f2430", "#5b6170", "#1f8a4c", "#d9661f", "#2f6db5"
ALU, ALU_E, OURO = "#c9ced6", "#7d8594", "#d4a63a"
fig = plt.figure(figsize=(20, 11.5), dpi=100)
fig.text(0.02, 0.965, "Horn do servo STS3215: onde medir", fontsize=28, fontweight="bold", color=INK, va="top")
fig.text(0.02, 0.915, "O horn é o disco de metal que se parafusa em cima da engrenagem dourada do servo "
         "(se não estiver montado, vem no saquinho junto com o servo).", fontsize=15, color=MUTED, va="top")

# --- painel 1: onde fica
a1 = fig.add_axes([0.01, 0.06, 0.3, 0.8]); a1.set_aspect("equal"); a1.axis("off"); a1.set_xlim(-20, 20); a1.set_ylim(-34, 30)
a1.set_title("1. Onde fica (servo visto de frente)", fontsize=16, fontweight="bold", color=INK, loc="left")
a1.add_patch(FancyBboxPatch((-12.5, -27), 25, 45.4, boxstyle="round,pad=0,rounding_size=2.5", fc="#2b2f38", ec="#111"))
for x, y in ((-10, 15.5), (10, 15.5), (-10, -24.5), (10, -24.5)):
    a1.add_patch(Circle((x, y), 1.3, fc="#555", ec="#888"))
a1.add_patch(Circle((0, 6.5), 10, fc=ALU, ec=ALU_E, lw=2, alpha=0.95, zorder=3))
a1.add_patch(Circle((0, 6.5), 2.2, fc="#666", ec="#333", zorder=4))
for k in range(4):
    ang = math.pi / 4 + k * math.pi / 2
    a1.add_patch(Circle((8 * math.cos(ang) * 0.75, 6.5 + 8 * math.sin(ang) * 0.75), 0.9, fc="#444", zorder=4))
a1.annotate("HORN (disco de metal)\nØ ≈ 20 mm — você mediu 19.91 ✔", (7, 13), (-19, 26), fontsize=12.5, color=VERDE, fontweight="bold",
            arrowprops=dict(arrowstyle="-|>", color=VERDE, lw=1.5))
a1.annotate("parafuso central\n(prende o horn na\nengrenagem dourada)", (1.5, 5.5), (-9, -14), fontsize=11.5, color=INK, fontweight="bold",
            bbox=dict(boxstyle="round,pad=0.3", fc="white", ec="none"), arrowprops=dict(arrowstyle="-|>", color="white", lw=1.5))
a1.text(0, -31, "corpo do servo 45.4 × 24.9 mm", ha="center", fontsize=11.5, color=MUTED)

# --- painel 2: o que medir (horn ampliado)
a2 = fig.add_axes([0.31, 0.06, 0.38, 0.8]); a2.set_aspect("equal"); a2.axis("off"); a2.set_xlim(-15, 15); a2.set_ylim(-16.5, 15)
a2.set_title("2. O que medir (horn ampliado, visto de cima)", fontsize=16, fontweight="bold", color=INK, loc="left")
a2.add_patch(Circle((0, 0), 10, fc=ALU, ec=ALU_E, lw=3))
a2.add_patch(Circle((0, 0), 1.6, fc="#666", ec="#333", lw=1.5))
a2.add_patch(Circle((0, 0), 8, fc="none", ec=AZUL, lw=1.5, ls=(0, (5, 4))))
furos = []
for k in range(4):
    ang = math.pi / 4 + k * math.pi / 2
    p = (8 * math.cos(ang), 8 * math.sin(ang)); furos.append(p)
    a2.add_patch(Circle(p, 1.0, fc="#3a3f4a", ec="#222", lw=1))
    a2.plot([p[0] - 1.6, p[0] + 1.6], [p[1], p[1]], color=LAR, lw=1.2); a2.plot([p[0], p[0]], [p[1] - 1.6, p[1] + 1.6], color=LAR, lw=1.2)
p0, p2 = furos[0], furos[2]
a2.annotate("", p0, p2, arrowprops=dict(arrowstyle="<|-|>,head_width=0.5,head_length=1.0", color=LAR, lw=3))
a2.text(-0.8, 1.6, "A", fontsize=26, color=LAR, fontweight="bold", ha="center", rotation=45,
        bbox=dict(boxstyle="round,pad=0.2", fc="white", ec=LAR))
a2.text(0, -12.0, "A = do CENTRO de um furo pequeno até o CENTRO\ndo furo OPOSTO (em diagonal, passando pelo meio)",
        ha="center", fontsize=13, color=LAR, fontweight="bold")
a2.text(0, -15.2, "o projeto supõe A = 16 mm  (círculo tracejado azul)", ha="center", fontsize=13, color=AZUL, fontweight="bold")
a2.annotate("furo pequeno\n(rosqueado)", furos[1], (-14.5, 11.5), fontsize=12, color=INK, fontweight="bold",
            arrowprops=dict(arrowstyle="-|>", color=INK, lw=1.2))

# --- painel 3: como medir com paquímetro
a3 = fig.add_axes([0.70, 0.06, 0.29, 0.8]); a3.set_aspect("equal"); a3.axis("off"); a3.set_xlim(-7, 13); a3.set_ylim(-13, 12)
a3.set_title("3. Com o paquímetro", fontsize=16, fontweight="bold", color=INK, loc="left")
for x in (0, 8):
    a3.add_patch(Circle((x, 4), 1.6, fc="#3a3f4a", ec="#222"))
    a3.plot([x, x], [1.6, 6.4], color=LAR, lw=1, ls=":")
a3.annotate("", (1.6, 7.6), (6.4, 7.6), arrowprops=dict(arrowstyle="<|-|>", color=VERDE, lw=2.2))
a3.text(4, 8.2, "B", fontsize=20, color=VERDE, fontweight="bold", ha="center")
a3.annotate("", (-1.6, -0.6), (1.6, -0.6), arrowprops=dict(arrowstyle="<|-|>", color=AZUL, lw=2.2))
a3.text(0, -2.6, "d", fontsize=20, color=AZUL, fontweight="bold", ha="center")
a3.annotate("", (0, 11), (8, 11), arrowprops=dict(arrowstyle="<|-|>", color=LAR, lw=2.2))
a3.text(4, 11.4, "A", fontsize=20, color=LAR, fontweight="bold", ha="center")
a3.text(3, -6, "B = borda de DENTRO de um furo até\na borda de DENTRO do outro\n(pontas finas do paquímetro)\n"
        "d = diâmetro de um furo\n\nA = B + d", ha="center", va="top", fontsize=13, color=INK, fontweight="bold", linespacing=1.4,
        bbox=dict(boxstyle="round,pad=0.5", fc="#f6f7f9", ec="#cccccc"))
fig.text(0.02, 0.02, "Se o horn tiver mais de 4 furos pequenos (duas rodas de furos), meça o A das duas rodas e mande as duas.",
         fontsize=13.5, color=MUTED)
fig.savefig("/out/medir_horn_sts3215.png", facecolor="white")
print("ok")
