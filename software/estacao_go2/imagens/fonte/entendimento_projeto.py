import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle, Circle, FancyBboxPatch
plt.rcParams.update({"font.family": "DejaVu Sans"})
INK, MUTED, VERDE, LAR, AZUL, VERM, ROXO, CINZA = "#1f2430", "#5b6170", "#1f8a4c", "#d9661f", "#2f6db5", "#c0392b", "#7a3fb0", "#9aa1ad"
PET, MDF, CORPO, TAMPA = "#f08a3c", "#e2c9a3", "#c9ced6", "#b8bec8"
BZ, BX, YF, BW, BH = 98.0, 18.5, 93.0, 10.97, 17.43     # medidas reais
TR = 253.0                                               # comprimento do tronco
HIP, ZHIP = 193.4, 75.0                                  # motores (modelo) e altura ≈ deitado

fig = plt.figure(figsize=(23, 17), dpi=90)
fig.text(0.01, 0.985, "O que entendi do projeto com as suas medidas (estação de liga/desliga)", fontsize=27, fontweight="bold", color=INK, va="top")
fig.text(0.01, 0.958, "Medidas reais em VERDE.  Projeto antigo (modelo 3D) em CINZA tracejado.  Medidas em mm.  Desenho esquemático (o corpo é simplificado).",
         fontsize=14.5, color=MUTED, va="top")

def stadium(ax, cx, cz, w, h, **k):
    ax.add_patch(FancyBboxPatch((cx - w / 2, cz - h / 2), w, h, boxstyle=f"round,pad=0,rounding_size={w / 2}", **k))
def cota(ax, p0, p1, txt, cor, off=(0, 0), fs=11.5, ha="center", va="center", rot=0):
    ax.annotate("", p0, p1, arrowprops=dict(arrowstyle="<|-|>", color=cor, lw=2, shrinkA=0, shrinkB=0))
    ax.text((p0[0] + p1[0]) / 2 + off[0], (p0[1] + p1[1]) / 2 + off[1], txt, color=cor, fontsize=fs, fontweight="bold", ha=ha, va=va,
            rotation=rot, bbox=dict(boxstyle="round,pad=0.2", fc="white", ec="none", alpha=0.9))

# ---------------- 1) de lado (lado ESQUERDO do robô; cabeça à esquerda) ----------------
a = fig.add_axes([0.01, 0.53, 0.47, 0.40]); a.set_aspect("equal"); a.axis("off"); a.set_xlim(-300, 300); a.set_ylim(-40, 215)
a.set_title("1) De lado — lado ESQUERDO do robô (cabeça à esquerda)", fontsize=15, fontweight="bold", color=INK, loc="left")
a.add_patch(Rectangle((-300, -12), 600, 12, fc=MDF, ec="none")); a.text(290, -8, "chapa (MDF)", ha="right", fontsize=10.5, color=INK)
a.add_patch(FancyBboxPatch((-TR / 2, 40), TR, 110, boxstyle="round,pad=0,rounding_size=12", fc=CORPO, ec="#6b7280", lw=1.5))
for sx in (-1, 1):
    a.add_patch(Circle((sx * HIP, ZHIP), 34, fc="#d6dae0", ec="#6b7280", lw=1.5))
    a.add_patch(Circle((sx * HIP, ZHIP), 6, fc="#6b7280"))
a.text(0, 20, "(pernas dobradas: não desenhadas)", ha="center", fontsize=9.5, color=MUTED)
a.text(-HIP, ZHIP - 55, "motor da frente", ha="center", fontsize=10.5, color=AZUL, fontweight="bold")
a.text(HIP, ZHIP - 55, "motor de trás", ha="center", fontsize=10.5, color=AZUL, fontweight="bold")
a.add_patch(FancyBboxPatch((-30, 52), 150, 70, boxstyle="round,pad=0,rounding_size=8", fc=TAMPA, ec="#6b7280", lw=1.2))
a.text(45, 58, "tampa da bateria", ha="center", fontsize=9.5, color=MUTED)
stadium(a, BX, BZ, BW, BH, fc="#e5e7eb", ec=VERM, lw=2.5)
a.text(BX, BZ, "⚡", ha="center", va="center", fontsize=12, color=MUTED)
stadium(a, 70, 125, 11, 17, fc="none", ec=CINZA, lw=2, ls="--"); a.text(70, 140, "antigo:\n70 para trás, 125 de altura", ha="center", fontsize=9.5, color=CINZA)
a.plot([0, 0], [-5, 200], color=AZUL, lw=1.6, ls=(0, (6, 4)))
a.text(0, 203, "centro do robô (meio entre os motores)", ha="center", fontsize=11, color=AZUL, fontweight="bold")
cota(a, (-TR / 2, 180), (TR / 2, 180), "tronco 253", MUTED, off=(0, 8))
cota(a, (0, 160), (BX, 160), "18,5 p/ trás", VERDE, off=(55, 0), ha="left")
a.plot([BX, BX], [BZ + 10, 165], color=VERDE, lw=1, ls=":")
cota(a, (BX + 40, 0), (BX + 40, BZ), "A = 98", VERDE, off=(30, 0))
a.plot([BX + 7, BX + 45], [BZ, BZ], color=VERDE, lw=1, ls=":")
a.annotate("botão 10,97 × 17,43\n(rente à tampa)", (BX - 6, BZ), (-250, 135), fontsize=11, color=VERM, fontweight="bold",
           arrowprops=dict(arrowstyle="-|>", color=VERM, lw=1.8))
a.text(-290, 205, "◀ FRENTE", fontsize=12, color=INK, fontweight="bold"); a.text(290, 205, "TRÁS ▶", fontsize=12, color=INK, fontweight="bold", ha="right")

# ---------------- 2) de cima (cabeça à esquerda; lado esquerdo do robô EMBAIXO) ----------------
b = fig.add_axes([0.50, 0.53, 0.49, 0.40]); b.set_aspect("equal"); b.axis("off"); b.set_xlim(-330, 330); b.set_ylim(-300, 150)
b.set_title("2) De cima — torre do lado ESQUERDO do robô", fontsize=15, fontweight="bold", color=INK, loc="left")
b.add_patch(Rectangle((-330, -300), 660, 450, fc=MDF, ec="none"))
b.plot([-330, 330], [0, 0], color=AZUL, lw=5); b.text(-325, 6, "fita (centro)", fontsize=10.5, color=AZUL, fontweight="bold")
b.add_patch(FancyBboxPatch((-TR / 2, -YF), TR, 2 * YF, boxstyle="round,pad=0,rounding_size=15", fc=CORPO, ec="#6b7280", lw=1.5))
for sx in (-1, 1):
    for sy in (-1, 1):
        b.add_patch(Rectangle((sx * HIP - 40, sy * 100 - 22), 80, 44, fc="#d6dae0", ec="#6b7280"))
# torre e êmbolo (do lado esquerdo = embaixo na tela)
b.add_patch(Rectangle((BX - 45, -205 - 90), 90, 90, fc=PET, ec="#b35a1e", lw=1.5)); b.text(BX, -255, "TORRE\n(servo + pinhão)", ha="center", va="center", fontsize=10.5, fontweight="bold", color="white")
b.add_patch(Rectangle((BX - 6, -205), 12, 112, fc="#e8a36a", ec="#b35a1e")); b.add_patch(Circle((BX, -YF - 3), 5, fc=VERM, ec="white", zorder=5))
cota(b, (BX + 35, 0), (BX + 35, -YF), "93", VERDE, off=(18, 0))
cota(b, (0, 40), (BX, 40), "18,5", VERDE, off=(0, 14))
b.plot([BX, BX], [40, -YF], color=VERDE, lw=1, ls=":"); b.plot([0, 0], [-5, 45], color=AZUL, lw=1, ls=":")
b.annotate("dedo avança ~112 mm\naté o botão", (BX + 8, -150), (110, -200), fontsize=11, color=LAR, fontweight="bold",
           arrowprops=dict(arrowstyle="-|>", color=LAR, lw=1.6))
b.add_patch(Circle((70, -97), 6, fc="none", ec=CINZA, lw=2, ls="--")); b.text(80, -110, "antigo", fontsize=9.5, color=CINZA)
b.text(-320, 135, "◀ FRENTE", fontsize=12, color=INK, fontweight="bold"); b.text(-320, -290, "lado ESQUERDO do robô", fontsize=11, color=INK, fontweight="bold")

# ---------------- 3) de frente (corte no botão) ----------------
c = fig.add_axes([0.01, 0.20, 0.36, 0.31]); c.set_aspect("equal"); c.axis("off"); c.set_xlim(-140, 330); c.set_ylim(-20, 190)
c.set_title("3) De frente (corte na altura do botão)", fontsize=15, fontweight="bold", color=INK, loc="left")
c.add_patch(Rectangle((-140, -12), 470, 12, fc=MDF, ec="none"))
c.add_patch(FancyBboxPatch((-YF, 40), 2 * YF, 110, boxstyle="round,pad=0,rounding_size=14", fc=CORPO, ec="#6b7280", lw=1.5))
c.text(0, 125, "robô deitado\n(corte)", ha="center", fontsize=10.5, color=MUTED)
for sx in (-1, 1):
    c.add_patch(Rectangle((sx * 99 if sx > 0 else -124, 0), 25, 85, fc="#30343c", ec="none"))
c.text(111, 40, "aba do\nberço\n85", ha="center", va="center", fontsize=9, color="white", fontweight="bold")
c.add_patch(Rectangle((205, 0), 90, 150, fc=PET, ec="#b35a1e", lw=1.5)); c.text(250, 120, "TORRE", ha="center", fontsize=11, fontweight="bold", color="white")
c.add_patch(Rectangle((YF + 3, BZ - 6), 205 - YF - 3, 12, fc="#e8a36a", ec="#b35a1e"))
c.add_patch(Rectangle((YF, BZ - 4), 3, 8, fc=VERM, ec="none"))
c.text(150, BZ + 12, "dedo (cremalheira)", ha="center", fontsize=10, color="#b35a1e", fontweight="bold")
cota(c, (-133, 0), (-133, BZ), "98", VERDE, off=(0, 8))
c.plot([-135, YF], [BZ, BZ], color=VERDE, lw=1, ls=":")
c.annotate("passa 7 mm acima da aba (92 > 85)", (150, BZ - 6), (170, 30), fontsize=10, color=INK, fontweight="bold",
           arrowprops=dict(arrowstyle="-|>", color=INK, lw=1.2))

# ---------------- 4) o problema e a proposta ----------------
d = fig.add_axes([0.38, 0.20, 0.61, 0.31]); d.axis("off"); d.set_xlim(0, 100); d.set_ylim(0, 50)
d.text(0, 49, "4) O que sobrou de problema — e o que proponho", fontsize=15, fontweight="bold", color=INK, va="top")
# desenho do botão vs pontas, em escala real (eixo próprio, proporção 1:1)
e = fig.add_axes([0.385, 0.235, 0.17, 0.22]); e.set_aspect("equal"); e.axis("off"); e.set_xlim(-16, 22); e.set_ylim(-17, 15)
e.add_patch(Rectangle((-16, -17), 38, 32, fc="#f6f7f9", ec="#cccccc"))
stadium(e, 0, 0, BW, BH, fc="#e5e7eb", ec=VERM, lw=2.5)
e.add_patch(Circle((0, 0), 3, fc="none", ec=VERDE, lw=2.5)); e.add_patch(Circle((10, 0), 3, fc="none", ec=LAR, lw=2, ls="--"))
e.text(0, 11.5, "botão 10,97 × 17,43 (escala real)", ha="center", fontsize=9.5, color=VERM, fontweight="bold")
e.text(10, -5.5, "fora:\nnão aperta", ha="center", va="top", fontsize=8.5, color=LAR, fontweight="bold")
e.text(0, -11, "Ø6 dentro: aperta (±2,5 mm)", ha="center", va="top", fontsize=9, color=VERDE, fontweight="bold")
d.text(34, 37, "• O botão é RENTE à tampa: barra comprida não aperta (encosta na tampa em volta).\n"
       "• Uma ponta pequena (Ø6–8) aperta, mas só se cair dentro do botão: folga de ~±2 a ±3 mm.\n"
       "• O estacionamento para com o robô ~±2 cm para frente/trás. ⇒ falta CENTRALIZAR em x.",
       fontsize=11.5, color=INK, va="top", linespacing=1.6)
d.text(34, 21.5, "PROPOSTA (escolhemos depois do teste das pontas):", fontsize=12.5, color=INK, fontweight="bold", va="top")
d.text(34, 18.5, "A) TECLA GRANDE na bateria (recomendo): peça que encaixa na tampa e cobre o botão com uma\n"
       "    placa de ~50 mm; apertar em qualquer ponto da placa aperta o botão. Aceita os ±2 cm. Removível.\n"
       "B) BERÇO com batentes para frente/trás: o robô se encaixa ao deitar. Sem nada no robô, mas é\n"
       "    mais difícil de acertar (os motores e as pernas se mexem ao deitar).",
       fontsize=11, color=INK, va="top", linespacing=1.55)
d.text(34, 3, "Nos dois casos: torre a 98 mm de altura, 18,5 mm atrás do centro, folga maior para o servo.", fontsize=11, color=VERDE, fontweight="bold")

falta = ("O QUE FALTA\n"
         "1. Você: imprimir o kit de pontas (pontas_teste_A1_PETG.3mf) e testar: com a T5 (Ø6) e a T1 (Ø8), até quantos mm fora do centro os LEDs acendem\n"
         "    (toque curto, robô desligado). Teste também uma barra para confirmar que NÃO aperta.\n"
         "2. Nós: escolher A (tecla grande) ou B (berço com batentes).  Se for A: medir a tampa em volta do botão (alças, bordas) — mando a lista.\n"
         "3. Eu: gerar a torre nova + a peça da solução escolhida + o berço, e mandar UM arquivo com tudo o que falta imprimir.")
fig.text(0.01, 0.012, falta, fontsize=13.2, color=INK, va="bottom", linespacing=1.6, bbox=dict(boxstyle="round,pad=0.7", fc="#eef6f0", ec=VERDE))
fig.savefig("/out/entendimento_projeto_estacao.png", facecolor="white")
print("ok")
