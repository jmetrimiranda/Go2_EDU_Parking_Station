# Gera imagens/fotos/bancada_conferida.jpg e capacitor_como_ligar.jpg a partir das fotos de fotos/originais.
# Rodar no contêiner de desenho (matplotlib + Pillow), com /f = fotos/originais e /out = fotos:
#   docker run --rm -v "$PWD/fotos/originais:/f:ro" -v "$PWD/fonte:/s:ro" -v "$PWD/fotos:/out" <imagem> python3 /s/fotos_anotadas.py
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, Rectangle
from PIL import Image

plt.rcParams.update({"font.family": "DejaVu Sans"})
OK, AV, INK, AZ, CINZA, VERM = "#1f8a4c", "#d9661f", "#1f2430", "#2f6db5", "#5b6170", "#c0392b"
F = "/f"
ORIG = {
    "geral": "visao_geral_fonte_12v", "esp32": "esp32_pinos",
    "waveshare": "waveshare_capacitor_ligado", "lado": "waveshare_de_lado_capacitor",
}


def foto(ax, chave, box, titulo):
    im = Image.open(f"{F}/{ORIG[chave]}.jpg").convert("RGB")
    ax.imshow(im)
    ax.set_xlim(box[0], box[2])
    ax.set_ylim(box[3], box[1])
    ax.axis("off")
    ax.set_title(titulo, fontsize=15, fontweight="bold", color=INK, loc="left")


def seta(ax, txt, alvo, texto, cor=OK, fs=12, ha="left"):
    ax.annotate(txt, alvo, texto, fontsize=fs, color="white", fontweight="bold", ha=ha, va="center",
                bbox=dict(boxstyle="round,pad=0.35", fc=cor, ec="none", alpha=0.95),
                arrowprops=dict(arrowstyle="-|>", color=cor, lw=2.5, shrinkA=0, shrinkB=2))


def nota(ax, txt, pos, cor, fs=12, ha="left"):
    ax.text(pos[0], pos[1], txt, fontsize=fs, color="white", fontweight="bold", ha=ha, va="center",
            bbox=dict(boxstyle="round,pad=0.35", fc=cor, ec="none", alpha=0.95))


# ================= 1) bancada conferida =================
fig = plt.figure(figsize=(24, 13), dpi=90)
fig.text(0.012, 0.975, "Bancada montada e conferida (exemplo real)", fontsize=28, fontweight="bold", color=INK, va="top")
fig.text(0.012, 0.935, "Verde = ligado e conferido.  Laranja = ainda falta encaixar.  Azul = cabo da 1ª gravação.",
         fontsize=15, color=CINZA, va="top")
a = fig.add_axes([0.005, 0.02, 0.33, 0.87])
foto(a, "geral", (0, 120, 762, 997), "1) Visão geral")
seta(a, "chave em 12V ✓ (não 9V)", (172, 200), (15, 135))
seta(a, "liga / desliga", (345, 200), (430, 135), cor=CINZA, fs=11)
seta(a, "P4 da fonte → entrada 12 V\nda Waveshare (falta encaixar)", (192, 738), (10, 930), cor=AV)
seta(a, "USB-C do ESP32 → PC\n(cabo de dados)", (497, 575), (530, 860), cor=AZ)
seta(a, "capacitor no borne ✓", (262, 880), (345, 975))
seta(a, "servo + pinhão", (545, 440), (560, 300), cor=CINZA, fs=11)

b = fig.add_axes([0.34, 0.02, 0.32, 0.87])
foto(b, "waveshare", (150, 330, 600, 1000), "2) Placa Waveshare")
seta(b, "servo na porta D V G ✓", (261, 448), (160, 355))
seta(b, "UART: amarelo → TX,\nverde → RX, preto → GND ✓", (440, 442), (330, 345), fs=11.5)
seta(b, "os 2 jumpers em A ✓", (470, 522), (595, 600), ha="right")
seta(b, "entrada P4 (12 V)", (255, 630), (160, 560), cor=AV, fs=11)
seta(b, "DC+ (lado do P4)", (336, 664), (160, 760))
seta(b, "DC− (lado do USB-C)", (371, 664), (595, 760), ha="right")
seta(b, "faixa clara '−' do capacitor\nvirada para o DC− ✓", (408, 845), (595, 940), ha="right", fs=11.5)
seta(b, "USB-C da placa: não usar", (432, 652), (595, 690), cor=CINZA, fs=11, ha="right")

c = fig.add_axes([0.67, 0.02, 0.325, 0.87])
foto(c, "esp32", (0, 150, 762, 900), "3) ESP32: pinos da esquerda")
seta(c, "3V3: nada ligado ✓", (214, 212), (330, 168))
seta(c, "preto → GND ✓", (250, 258), (15, 330))
seta(c, "verde → RX2 (GPIO16) ✓", (250, 437), (15, 560))
seta(c, "amarelo → TX2 (GPIO17) ✓", (250, 480), (15, 640))
fig.savefig("/out/bancada_conferida.jpg", facecolor="white", pil_kwargs={"quality": 88})
plt.close(fig)

# ================= 2) como ligar o capacitor =================
fig = plt.figure(figsize=(21, 12.5), dpi=100)
fig.text(0.015, 0.978, "Como ligar o capacitor de 2200 µF no borne verde da Waveshare", fontsize=26, fontweight="bold",
         color=INK, va="top")
fig.text(0.015, 0.94, "Ele segura os picos de corrente do servo. Tem lado certo: ao contrário, esquenta e pode estufar ou estourar.",
         fontsize=14.5, color=CINZA, va="top")
d0 = fig.add_axes([0.01, 0.30, 0.22, 0.6])
d0.set_xlim(0, 10); d0.set_ylim(0, 16); d0.axis("off"); d0.set_aspect("equal")
d0.set_title("a) Qual perna é qual", fontsize=15, fontweight="bold", color=INK, loc="left")
d0.add_patch(FancyBboxPatch((2.5, 7), 5, 7.5, boxstyle="round,pad=0,rounding_size=0.8", fc="#1d1f24", ec="black"))
d0.add_patch(Rectangle((5.9, 7), 1.6, 7.5, fc="#c9ced6", ec="none"))
for y in (8.3, 10.2, 12.1, 13.6):
    d0.text(6.7, y, "−", fontsize=22, color="#1d1f24", ha="center", va="center", fontweight="bold")
d0.text(4.1, 10.8, "2200µF\n25V", fontsize=11, color="white", ha="center", va="center")
d0.plot([3.8, 3.8], [7, 0.6], color="#9aa1ad", lw=4)
d0.plot([6.4, 6.4], [7, 2.6], color="#9aa1ad", lw=4)
d0.text(3.8, 0.0, "+  perna LONGA", fontsize=13, color=VERM, ha="center", fontweight="bold")
d0.text(7.4, 2.2, "−  perna curta\n(lado da faixa\nclara com '−')", fontsize=12, color=INK, ha="left", va="top", fontweight="bold")

e = fig.add_axes([0.24, 0.30, 0.37, 0.6])
foto(e, "waveshare", (180, 560, 560, 1000), "b) Ligado certo (placa V1.1)")
seta(e, "DC+ (lado do plugue P4):\nperna do lado SEM faixa", (336, 664), (185, 760), cor=VERM)
seta(e, "DC− (lado do USB-C):\nperna do lado da faixa '−'", (371, 664), (555, 760), cor=INK, ha="right")
seta(e, "faixa clara '−'", (408, 845), (555, 930), cor=CINZA, ha="right")
nota(e, "a marcação DC+ / DC− está\nimpressa logo acima do borne", (185, 590), AZ, fs=11.5)

g = fig.add_axes([0.62, 0.30, 0.37, 0.6])
foto(g, "lado", (170, 40, 520, 470), "c) Vista de lado: as pernas entram de frente")
seta(g, "furos do borne: uma perna em cada", (332, 393), (175, 455), cor=AV, fs=12)
g.annotate("", (357, 393), (300, 455), arrowprops=dict(arrowstyle="-|>", color=AV, lw=2.5))
seta(g, "parafusos em cima", (343, 362), (420, 330), cor=AZ, fs=11)
seta(g, "entrada P4 (12 V)", (240, 360), (175, 300), cor=CINZA, fs=11)
seta(g, "capacitor", (430, 95), (300, 70), cor=CINZA, fs=11)

txt = ("PASSO A PASSO\n"
       "1. DESLIGUE os 12 V (tire o plugue P4).\n"
       "2. Na placa V1.1 a marcação está impressa: DC+ é o parafuso do lado do plugue P4; DC− é o do lado do USB-C.\n"
       "     (Para confirmar com o multímetro: 12 V no P4, ponta vermelha num parafuso e preta no outro; +12 V = vermelho no DC+.)\n"
       "3. Afrouxe os 2 parafusos. Perna do lado SEM faixa (a longa) no DC+; perna do lado da faixa '−' (a curta) no DC−.\n"
       "4. Aperte e puxe de leve cada perna: tem que ficar firme. As pernas não podem encostar uma na outra.\n"
       "5. Pode cortar as pernas para ficarem do mesmo tamanho (deixe ≥ 1,5 cm); depois disso, quem diz o lado é a faixa.")
fig.text(0.015, 0.02, txt, fontsize=14, color=INK, va="bottom", linespacing=1.55,
         bbox=dict(boxstyle="round,pad=0.7", fc="#f6f7f9", ec="#cccccc"))
fig.savefig("/out/capacitor_como_ligar.jpg", facecolor="white", pil_kwargs={"quality": 88})
print("ok")
