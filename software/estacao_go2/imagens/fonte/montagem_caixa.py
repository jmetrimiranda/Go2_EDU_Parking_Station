import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle, Circle, FancyBboxPatch, Polygon
plt.rcParams.update({"font.family": "DejaVu Sans"})
INK, MUTED, VERDE, LAR, AZUL, VERM, ROXO = "#1f2430", "#5b6170", "#1f8a4c", "#d9661f", "#2f6db5", "#c0392b", "#7a3fb0"
PET, PCB_E, PCB_W = "#f08a3c", "#1d3557", "#16181b"
W, BX, BY, BZ = 2.4, 120.0, 66.0, 44.0

fig = plt.figure(figsize=(22, 13.5), dpi=100)
fig.text(0.012, 0.978, "Montagem da caixa da eletrônica (peças 10 e 11)", fontsize=28, fontweight="bold", color=INK, va="top")
fig.text(0.012, 0.94, "Medidas reais do modelo 3D, em mm. Laranja = caixa impressa. Os números em círculo são a ordem de montagem.",
         fontsize=15, color=MUTED, va="top")

def R(ax, x0, y0, x1, y1, **k):
    ax.add_patch(Rectangle((x0, y0), x1 - x0, y1 - y0, **k))
def num(ax, n, x, y):
    ax.text(x, y, str(n), fontsize=15, fontweight="bold", color="white", ha="center", va="center", zorder=20,
            bbox=dict(boxstyle="circle,pad=0.25", fc=VERDE, ec="none"))
def nota(ax, txt, alvo, pos, cor=INK, fs=11.5, ha="left"):
    ax.annotate(txt, alvo, pos, fontsize=fs, color=cor, fontweight="bold", ha=ha, va="center", zorder=19,
                bbox=dict(boxstyle="round,pad=0.25", fc="white", ec=cor, alpha=0.95),
                arrowprops=dict(arrowstyle="-|>", color=cor, lw=1.6))

# ================= vista de cima =================
a = fig.add_axes([0.0, 0.27, 0.62, 0.62]); a.set_aspect("equal"); a.axis("off"); a.set_xlim(-42, 160); a.set_ylim(-34, 96)
a.set_title("Vista de cima, sem a tampa", fontsize=16, fontweight="bold", color=INK, loc="left")
R(a, 0, 0, BX, BY, fc="#fde3cf", ec="none")
for x0, y0, x1, y1 in ((0, 0, BX, W), (0, BY - W, BX, BY), (0, 0, W, BY), (BX - W, 0, BX, BY)):
    R(a, x0, y0, x1, y1, fc=PET, ec="#b35a1e")
for x0, y0, x1, y1, nome in ((-0.1, 30, W + 0.1, 46, "usb"), (71, -0.1, 95, W + 0.1, "p4"), (75, BY - W - 0.1, 89, BY + 0.1, "servo")):
    R(a, x0, y0, x1, y1, fc="white", ec="none")   # aberturas
for k in range(6):
    R(a, 64 + 6 * k, BY - W, 66 + 6 * k, BY, fc="#fde3cf", ec="none")  # ventilação (parede de trás)
for x in (10, BX - 10):
    a.add_patch(Circle((x, 12), 2.3, fc="white", ec="#b35a1e", lw=1.2))
# apoios do ESP32 (altos) + cercas
for x0, x1 in ((W, 3.9 + 5.0), (3.9 + 53 - 6, 3.9 + 53 + 3)):
    R(a, x0, 24.7, x1, 51.3, fc="#e07a2e", ec="#b35a1e")
    R(a, x0, 21.3, x1, 23.3, fc="#c86420", ec="none"); R(a, x0, 52.7, x1, 54.7, fc="#c86420", ec="none")
# pinos da Waveshare
for x, y in ((74.5, 7.9), (111.5, 7.9), (74.5, 35.9), (111.5, 35.9)):
    a.add_patch(Circle((x, y), 3.0, fc="#e07a2e", ec="#b35a1e", lw=1, zorder=2))
# placa Waveshare (P4 virado para a frente, D V G para trás)
R(a, 72, 5.4, 114.5, 38.8, fc=PCB_W, ec="black", alpha=0.92, zorder=3)
R(a, 72.5, 5.4, 81.5, 15, fc="#050505", ec="#777", zorder=4); a.text(77, 16.5, "P4", color="white", fontsize=9, ha="center", zorder=5)
R(a, 84.5, 5.4, 92, 10.5, fc="#3aa35a", ec="none", zorder=4); a.text(88.2, 12, "DC+ DC−", color="white", fontsize=7.5, ha="center", zorder=5)
R(a, 95, 5.4, 103, 10.5, fc="#9ca3af", ec="none", zorder=4)
R(a, 74, 32.5, 83, 38.8, fc="#f3efe6", ec="none", zorder=4); R(a, 86, 32.5, 95, 38.8, fc="#f3efe6", ec="none", zorder=4)
a.text(78.5, 30, "DVG", color="white", fontsize=8, ha="center", zorder=5); a.text(90.5, 30, "DVG", color="white", fontsize=8, ha="center", zorder=5)
R(a, 101, 33.5, 110.5, 37.5, fc="#2b2d31", ec="#9ca3af", zorder=4); a.text(105.7, 30.6, "TX RX GND", color="white", fontsize=6.5, ha="center", zorder=5)
R(a, 100, 19, 106, 25, fc="#facc15", ec="none", zorder=4); a.text(103, 17, "A", color="#facc15", fontsize=8, ha="center", fontweight="bold", zorder=5)
# capacitor deitado por cima da placa
a.add_patch(FancyBboxPatch((79, 16), 26, 12.5, boxstyle="round,pad=0,rounding_size=5", fc="#1d1f24", ec="#9ca3af", lw=1.5, ls="--", alpha=0.85, zorder=6))
a.text(92, 22.2, "capacitor\n(deitado por cima)", color="white", fontsize=7.5, ha="center", va="center", zorder=7)
# ESP32 (pinos para baixo, USB-C para a abertura lateral)
R(a, 3.9, 23.7, 55.6, 52.3, fc=PCB_E, ec="black", alpha=0.85, zorder=8)
R(a, 34, 26.5, 55.6, 49.5, fc="#b9bec6", ec="#777", alpha=0.9, zorder=9); a.text(44.8, 38, "ESP-32", fontsize=8, ha="center", va="center", zorder=10)
R(a, 2.0, 34, 9.5, 42, fc="#9ca3af", ec="#555", zorder=10)
pinos = {"3V3": 13.4, "GND": 15.94, "D15": 18.5, "D2": 21.0, "D4": 23.6, "RX2": 26.1, "TX2": 28.6}
for k in range(15):
    for y in (25.0, 51.0):
        a.add_patch(Circle((13.4 + 2.54 * k, y), 0.7, fc="#d4d4d8", ec="none", zorder=10))
for nome, x in (("GND", pinos["GND"]), ("RX2", pinos["RX2"]), ("TX2", pinos["TX2"])):
    cor = {"GND": "#111", "RX2": "#16a34a", "TX2": "#eab308"}[nome]
    a.add_patch(Circle((x, 25.0), 1.3, fc=cor, ec="white", lw=1, zorder=11))
# fios (por baixo do ESP32)
for cor, x_esp, x_ws, dy in (("#eab308", pinos["TX2"], 103, 0), ("#16a34a", pinos["RX2"], 105.7, 1.4), ("#111", pinos["GND"], 108.4, 2.8)):
    a.plot([x_ws, x_ws, 64 + dy, 64 + dy, x_esp, x_esp], [35.5, 44 + dy, 44 + dy, 18 - dy, 18 - dy, 25], color=cor, lw=2.2, zorder=12,
           ls=(0, (4, 2)))
# cotas principais
a.annotate("", (0, -12), (BX, -12), arrowprops=dict(arrowstyle="<|-|>", color=MUTED, lw=1.3)); a.text(BX / 2, -14, "120 (por fora)", ha="center", va="top", fontsize=11, color=MUTED)
a.annotate("", (BX + 6, 0), (BX + 6, BY), arrowprops=dict(arrowstyle="<|-|>", color=MUTED, lw=1.3)); a.text(BX + 8, BY / 2, "66", va="center", fontsize=11, color=MUTED)
a.text(BX / 2, -4.5, "FRENTE da caixa", ha="center", va="top", fontsize=11, color=INK, fontweight="bold")
# setas de cabos e notas
nota(a, "USB-C do ESP32 sai pela abertura lateral:\nPC agora; conversor 5 V depois", (1, 38), (-41, 70), AZUL)
nota(a, "plugue P4 (12 V) entra\npela abertura da frente", (77, 0), (40, -26), LAR)
nota(a, "cabo do servo sai\npela abertura de trás", (82, BY), (95, 88), ROXO)
nota(a, "ESP32: pinos PARA BAIXO, apoiado\nnas 2 bordas altas, entre as cercas", (30, 52.3), (-15, 88), AZUL)
nota(a, "Waveshare sobre os 4 pinos\n(fita dupla face)", (111.5, 7.9), (124, 20), INK)
nota(a, "fios por BAIXO do ESP32:\npreto GND, verde RX2, amarelo TX2", (40, 18), (-41, 2), VERDE)
nota(a, "jumpers amarelos em A", (103, 22), (124, 44), "#a16207")
nota(a, "furo para parafusar no MDF\n(só na estação, depois)", (10, 12), (-41, -24), MUTED, fs=10.5)
for n, (x, y) in enumerate(((93, 0.5), (112, 22), (84, 60), (21, 14), (30, 38), (4, 46)), 1):
    num(a, n, x, y)

# ================= corte de lado =================
b = fig.add_axes([0.63, 0.40, 0.36, 0.48]); b.set_aspect("equal"); b.axis("off"); b.set_xlim(-8, 168); b.set_ylim(-22, 62)
b.set_title("Corte de lado (alturas)", fontsize=16, fontweight="bold", color=INK, loc="left")
R(b, 0, 0, BX, W, fc=PET, ec="#b35a1e"); R(b, 0, 0, W, BZ, fc=PET, ec="#b35a1e"); R(b, BX - W, 0, BX, BZ, fc=PET, ec="#b35a1e")
R(b, 0, BZ, BX, BZ + 2, fc=PET, ec="#b35a1e", alpha=0.6); b.text(BX / 2, BZ + 3.5, "tampa (11) por cima", ha="center", fontsize=10.5, color="#b35a1e", fontweight="bold")
R(b, W, W, 8.9, 26, fc="#e07a2e", ec="#b35a1e"); R(b, 50.9, W, 59.9, 26, fc="#e07a2e", ec="#b35a1e")
R(b, 3.9, 26, 55.6, 27.6, fc=PCB_E, ec="black")
for k in range(15):
    xx = 13.4 + 2.54 * k
    b.plot([xx, xx], [26, 18], color="#9ca3af", lw=1)
for xx, cor in ((pinos["GND"], "#111"), (pinos["RX2"], "#16a34a"), (pinos["TX2"], "#eab308")):
    R(b, xx - 1.2, 12, xx + 1.2, 19.5, fc="#222", ec="none"); b.plot([xx, xx, 64], [12, 7, 7], color=cor, lw=2)
b.annotate("conectores dos fios ficam\nno vão embaixo do ESP32", (20, 14), (30, -14), fontsize=10, color=VERDE, ha="center", fontweight="bold",
           arrowprops=dict(arrowstyle="-|>", color=VERDE, lw=1.4))
for x in (74.5, 111.5):
    R(b, x - 3, W, x + 3, W + 5, fc="#e07a2e", ec="#b35a1e")
R(b, 72, W + 5, 114.5, W + 6.6, fc=PCB_W, ec="black")
R(b, 72.5, W + 6.6, 81.5, W + 17, fc="#050505", ec="#777"); R(b, 84.5, W + 6.6, 92, W + 14, fc="#3aa35a", ec="none")
b.add_patch(FancyBboxPatch((80, 22), 26, 12.5, boxstyle="round,pad=0,rounding_size=5", fc="#1d1f24", ec="#9ca3af"))
b.text(93, 28, "capacitor", color="white", fontsize=8, ha="center", va="center")
for z, txt in ((26, "26: ESP32 apoiado"), (W + 5, "7,4: Waveshare nos pinos")):
    b.plot([BX + 1, BX + 5], [z, z], color=MUTED, lw=1); b.text(BX + 6, z, txt, fontsize=9.5, color=MUTED, va="center")
b.text(BX + 6, BZ, "44: borda", fontsize=9.5, color=MUTED, va="center")

passos = ("ORDEM DE MONTAGEM\n"
          "1  Waveshare: fita dupla face nos 4 pinos; P4 virado para a abertura da FRENTE, D V G para TRÁS; jumpers em A.\n"
          "2  Capacitor: já no borne; dobre as pernas e deite por cima da placa, sem encostar nos jumpers amarelos.\n"
          "3  Cabo do servo na porta D V G, saindo pela abertura de trás.\n"
          "4  Fios no ESP32 ANTES de apoiá-lo (os pinos ficam por baixo): preto → GND, verde → RX2, amarelo → TX2;\n"
          "    as outras pontas na Waveshare: amarelo → TX, verde → RX, preto → GND.\n"
          "5  ESP32 com os pinos para baixo, apoiado nas 2 bordas altas, entre as cercas; fita nas pontas.\n"
          "6  USB-C do ESP32 pela abertura lateral; tampa por cima (as aberturas da tampa coincidem com as da caixa).")
fig.text(0.012, 0.015, passos, fontsize=13.5, color=INK, va="bottom", linespacing=1.55,
         bbox=dict(boxstyle="round,pad=0.7", fc="#f6f7f9", ec="#cccccc"))
fig.savefig("/out/montagem_caixa_eletronica.png", facecolor="white")
print("ok")
