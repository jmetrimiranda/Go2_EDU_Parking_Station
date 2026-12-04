# Gera imagens/fotos/bancada_conferida.jpg e capacitor_como_ligar.jpg a partir das fotos de fotos/originais.
# Rodar no contêiner de desenho (matplotlib + Pillow), com /f = fotos/originais e /out = fotos:
#   docker run --rm -v "$PWD/fotos/originais:/f:ro" -v "$PWD/fonte:/s:ro" -v "$PWD/fotos:/out" <imagem> python3 /s/fotos_anotadas.py
# Versão em inglês (bench_checked.jpg, capacitor_wiring.jpg), com /out = en/go2_power_station/images/photos:
#   ... python3 /s/fotos_anotadas.py en
import sys

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, Rectangle
from PIL import Image

plt.rcParams.update({"font.family": "DejaVu Sans"})
OK, AV, INK, AZ, CINZA, VERM = "#1f8a4c", "#d9661f", "#1f2430", "#2f6db5", "#5b6170", "#c0392b"
F = "/f"
LANG = sys.argv[1] if len(sys.argv) > 1 else "pt"   # "pt" (padrão) ou "en"
EN = {'Bancada montada e conferida (exemplo real)': 'Bench assembled and checked (real example)', 'Verde = ligado e conferido.  Laranja = ainda falta encaixar.  Azul = cabo da 1ª gravação.': 'Green = connected and checked.  Orange = still to be plugged in.  Blue = cable for the first flashing.', '1) Visão geral': '1) Overview', 'chave em 12V ✓ (não 9V)': 'switch on 12V ✓ (not 9V)', 'liga / desliga': 'on / off', 'P4 da fonte → entrada 12 V\nda Waveshare (falta encaixar)': 'supply P4 → Waveshare 12 V\ninput (still to plug in)', 'USB-C do ESP32 → PC\n(cabo de dados)': 'ESP32 USB-C → PC\n(data cable)', 'capacitor no borne ✓': 'capacitor in the terminal ✓', 'servo + pinhão': 'servo + pinion', '2) Placa Waveshare': '2) Waveshare board', 'servo na porta D V G ✓': 'servo on a D V G port ✓', 'UART: amarelo → TX,\nverde → RX, preto → GND ✓': 'UART: yellow → TX,\ngreen → RX, black → GND ✓', 'os 2 jumpers em A ✓': 'both jumpers on A ✓', 'entrada P4 (12 V)': 'P4 input (12 V)', 'DC+ (lado do P4)': 'DC+ (P4 side)', 'DC− (lado do USB-C)': 'DC− (USB-C side)', "faixa clara '−' do capacitor\nvirada para o DC− ✓": "capacitor's light '−' stripe\nfacing DC− ✓", 'USB-C da placa: não usar': 'board USB-C: not used', '3) ESP32: pinos da esquerda': '3) ESP32: left-hand pins', '3V3: nada ligado ✓': '3V3: nothing connected ✓', 'preto → GND ✓': 'black → GND ✓', 'verde → RX2 (GPIO16) ✓': 'green → RX2 (GPIO16) ✓', 'amarelo → TX2 (GPIO17) ✓': 'yellow → TX2 (GPIO17) ✓', 'Como ligar o capacitor de 2200 µF no borne verde da Waveshare': 'How to connect the 2200 µF capacitor to the Waveshare green terminal', 'Ele segura os picos de corrente do servo. Tem lado certo: ao contrário, esquenta e pode estufar ou estourar.': "It absorbs the servo's current peaks. It has a right way round: reversed, it heats up and may bulge or burst.", 'a) Qual perna é qual': 'a) Which leg is which', '+  perna LONGA': '+  LONG leg', "−  perna curta\n(lado da faixa\nclara com '−')": "−  short leg\n(side of the light\nstripe with '−')", 'b) Ligado certo (placa V1.1)': 'b) Connected correctly (board V1.1)', 'DC+ (lado do plugue P4):\nperna do lado SEM faixa': 'DC+ (P4 plug side):\nleg on the side WITHOUT stripe', "DC− (lado do USB-C):\nperna do lado da faixa '−'": "DC− (USB-C side):\nleg on the '−' stripe side", "faixa clara '−'": "light '−' stripe", 'a marcação DC+ / DC− está\nimpressa logo acima do borne': 'the DC+ / DC− marking is\nprinted just above the terminal', 'c) Vista de lado: as pernas entram de frente': 'c) Side view: the legs go in from the front', 'furos do borne: uma perna em cada': 'terminal holes: one leg in each', 'parafusos em cima': 'screws on top', 'capacitor': 'capacitor'}
FALTOU = []


def t(texto):
    if LANG != "en":
        return texto
    if texto not in EN:
        FALTOU.append(texto)
    return EN.get(texto, texto)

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
fig.text(0.012, 0.975, t("Bancada montada e conferida (exemplo real)"), fontsize=28, fontweight="bold", color=INK, va="top")
fig.text(0.012, 0.935, t("Verde = ligado e conferido.  Laranja = ainda falta encaixar.  Azul = cabo da 1ª gravação."),
         fontsize=15, color=CINZA, va="top")
a = fig.add_axes([0.005, 0.02, 0.33, 0.87])
foto(a, "geral", (0, 120, 762, 997), t("1) Visão geral"))
seta(a, t("chave em 12V ✓ (não 9V)"), (172, 200), (15, 135))
seta(a, t("liga / desliga"), (345, 200), (430, 135), cor=CINZA, fs=11)
seta(a, t("P4 da fonte → entrada 12 V\nda Waveshare (falta encaixar)"), (192, 738), (10, 930), cor=AV)
seta(a, t("USB-C do ESP32 → PC\n(cabo de dados)"), (497, 575), (530, 860), cor=AZ)
seta(a, t("capacitor no borne ✓"), (262, 880), (345, 975))
seta(a, t("servo + pinhão"), (545, 440), (560, 300), cor=CINZA, fs=11)

b = fig.add_axes([0.34, 0.02, 0.32, 0.87])
foto(b, "waveshare", (150, 330, 600, 1000), t("2) Placa Waveshare"))
seta(b, t("servo na porta D V G ✓"), (261, 448), (160, 355))
seta(b, t("UART: amarelo → TX,\nverde → RX, preto → GND ✓"), (440, 442), (330, 345), fs=11.5)
seta(b, t("os 2 jumpers em A ✓"), (470, 522), (595, 600), ha="right")
seta(b, t("entrada P4 (12 V)"), (255, 630), (160, 560), cor=AV, fs=11)
seta(b, t("DC+ (lado do P4)"), (336, 664), (160, 760))
seta(b, t("DC− (lado do USB-C)"), (371, 664), (595, 760), ha="right")
seta(b, t("faixa clara '−' do capacitor\nvirada para o DC− ✓"), (408, 845), (595, 940), ha="right", fs=11.5)
seta(b, t("USB-C da placa: não usar"), (432, 652), (595, 690), cor=CINZA, fs=11, ha="right")

c = fig.add_axes([0.67, 0.02, 0.325, 0.87])
foto(c, "esp32", (0, 150, 762, 900), t("3) ESP32: pinos da esquerda"))
seta(c, t("3V3: nada ligado ✓"), (214, 212), (330, 168))
seta(c, t("preto → GND ✓"), (250, 258), (15, 330))
seta(c, t("verde → RX2 (GPIO16) ✓"), (250, 437), (15, 560))
seta(c, t("amarelo → TX2 (GPIO17) ✓"), (250, 480), (15, 640))
fig.savefig("/out/" + ("bench_checked.jpg" if LANG == "en" else "bancada_conferida.jpg"), facecolor="white", pil_kwargs={"quality": 88})
plt.close(fig)

# ================= 2) como ligar o capacitor =================
fig = plt.figure(figsize=(21, 12.5), dpi=100)
fig.text(0.015, 0.978, t("Como ligar o capacitor de 2200 µF no borne verde da Waveshare"), fontsize=26, fontweight="bold",
         color=INK, va="top")
fig.text(0.015, 0.94, t("Ele segura os picos de corrente do servo. Tem lado certo: ao contrário, esquenta e pode estufar ou estourar."),
         fontsize=14.5, color=CINZA, va="top")
d0 = fig.add_axes([0.01, 0.30, 0.22, 0.6])
d0.set_xlim(0, 10); d0.set_ylim(0, 16); d0.axis("off"); d0.set_aspect("equal")
d0.set_title(t("a) Qual perna é qual"), fontsize=15, fontweight="bold", color=INK, loc="left")
d0.add_patch(FancyBboxPatch((2.5, 7), 5, 7.5, boxstyle="round,pad=0,rounding_size=0.8", fc="#1d1f24", ec="black"))
d0.add_patch(Rectangle((5.9, 7), 1.6, 7.5, fc="#c9ced6", ec="none"))
for y in (8.3, 10.2, 12.1, 13.6):
    d0.text(6.7, y, "−", fontsize=22, color="#1d1f24", ha="center", va="center", fontweight="bold")
d0.text(4.1, 10.8, "2200µF\n25V", fontsize=11, color="white", ha="center", va="center")
d0.plot([3.8, 3.8], [7, 0.6], color="#9aa1ad", lw=4)
d0.plot([6.4, 6.4], [7, 2.6], color="#9aa1ad", lw=4)
d0.text(3.8, 0.0, t("+  perna LONGA"), fontsize=13, color=VERM, ha="center", fontweight="bold")
d0.text(7.4, 2.2, t("−  perna curta\n(lado da faixa\nclara com '−')"), fontsize=12, color=INK, ha="left", va="top", fontweight="bold")

e = fig.add_axes([0.24, 0.30, 0.37, 0.6])
foto(e, "waveshare", (180, 560, 560, 1000), t("b) Ligado certo (placa V1.1)"))
seta(e, t("DC+ (lado do plugue P4):\nperna do lado SEM faixa"), (336, 664), (185, 760), cor=VERM)
seta(e, t("DC− (lado do USB-C):\nperna do lado da faixa '−'"), (371, 664), (555, 760), cor=INK, ha="right")
seta(e, t("faixa clara '−'"), (408, 845), (555, 930), cor=CINZA, ha="right")
nota(e, t("a marcação DC+ / DC− está\nimpressa logo acima do borne"), (185, 590), AZ, fs=11.5)

g = fig.add_axes([0.62, 0.30, 0.37, 0.6])
foto(g, "lado", (170, 40, 520, 470), t("c) Vista de lado: as pernas entram de frente"))
seta(g, t("furos do borne: uma perna em cada"), (332, 393), (175, 455), cor=AV, fs=12)
g.annotate("", (357, 393), (300, 455), arrowprops=dict(arrowstyle="-|>", color=AV, lw=2.5))
seta(g, t("parafusos em cima"), (343, 362), (420, 330), cor=AZ, fs=11)
seta(g, t("entrada P4 (12 V)"), (240, 360), (175, 300), cor=CINZA, fs=11)
seta(g, t("capacitor"), (430, 95), (300, 70), cor=CINZA, fs=11)

txt_en = ("STEP BY STEP\n"
          "1. TURN OFF the 12 V (unplug the P4).\n"
          "2. On board V1.1 the marking is printed: DC+ is the screw on the P4 plug side; DC− is the one on the USB-C side.\n"
          "     (To confirm with a multimeter: 12 V on the P4, red probe on one screw and black on the other; +12 V = red on DC+.)\n"
          "3. Loosen both screws. Leg on the side WITHOUT stripe (the long one) into DC+; leg on the '−' stripe side (the short one) into DC−.\n"
          "4. Tighten and pull each leg gently: it must be firm. The legs must not touch each other.\n"
          "5. You may trim the legs to the same length (leave ≥ 1.5 cm); after that, the stripe tells you which side is which.")
txt = ("PASSO A PASSO\n"
       "1. DESLIGUE os 12 V (tire o plugue P4).\n"
       "2. Na placa V1.1 a marcação está impressa: DC+ é o parafuso do lado do plugue P4; DC− é o do lado do USB-C.\n"
       "     (Para confirmar com o multímetro: 12 V no P4, ponta vermelha num parafuso e preta no outro; +12 V = vermelho no DC+.)\n"
       "3. Afrouxe os 2 parafusos. Perna do lado SEM faixa (a longa) no DC+; perna do lado da faixa '−' (a curta) no DC−.\n"
       "4. Aperte e puxe de leve cada perna: tem que ficar firme. As pernas não podem encostar uma na outra.\n"
       "5. Pode cortar as pernas para ficarem do mesmo tamanho (deixe ≥ 1,5 cm); depois disso, quem diz o lado é a faixa.")
fig.text(0.015, 0.02, txt_en if LANG == "en" else txt, fontsize=14, color=INK, va="bottom", linespacing=1.55,
         bbox=dict(boxstyle="round,pad=0.7", fc="#f6f7f9", ec="#cccccc"))
fig.savefig("/out/" + ("capacitor_wiring.jpg" if LANG == "en" else "capacitor_como_ligar.jpg"), facecolor="white", pil_kwargs={"quality": 88})
assert not FALTOU, ("faltou traduzir", FALTOU)
print("ok", LANG)
