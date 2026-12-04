import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, Rectangle, Polygon, Circle, FancyArrowPatch
import numpy as np

plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 12})
INK, MUTED = "#1f2430", "#5b6170"
AZUL, LARANJA, VERDE, CINZA, AMARELO = "#2f6db5", "#d9661f", "#2e8b57", "#e9ecf1", "#f2c14e"

fig = plt.figure(figsize=(18, 13.2), dpi=110)
ax = fig.add_axes([0, 0, 1, 1]); ax.set_xlim(0, 180); ax.set_ylim(0, 132); ax.axis("off")

def caixa(x, y, w, h, titulo, texto="", cor=AZUL, fundo="white", ts=14, fs=11.5):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.4,rounding_size=1.6", fc=fundo, ec=cor, lw=2.2))
    ax.text(x + w / 2, y + h - 2.6, titulo, ha="center", va="top", fontsize=ts, fontweight="bold", color=cor)
    if texto:
        ax.text(x + w / 2, y + h - 7.2, texto, ha="center", va="top", fontsize=fs, color=INK, linespacing=1.45)

def seta(p, q, texto="", cor=INK, dy=1.8, fs=11, estilo="-|>", ls="-"):
    ax.add_patch(FancyArrowPatch(p, q, arrowstyle=estilo, mutation_scale=22, lw=2.2, color=cor, linestyle=ls))
    if texto:
        ax.text((p[0] + q[0]) / 2, (p[1] + q[1]) / 2 + dy, texto, ha="center", va="bottom", fontsize=fs, color=cor, linespacing=1.35)

def numero(x, y, n, cor=LARANJA, r=2.1):
    ax.add_patch(Circle((x, y), r, fc=cor, ec="white", lw=1.5, zorder=5))
    ax.text(x, y, str(n), ha="center", va="center", fontsize=12, fontweight="bold", color="white", zorder=6)

# ---------------- título ----------------
ax.text(4, 128.5, "Calibração da câmera do Go2: o que está acontecendo", fontsize=24, fontweight="bold", color=INK, va="top")
ax.text(4, 123.2, "Nesta etapa o robô NÃO se mexe. Só a câmera é lida. O objetivo é medir a lente para depois saber a distância até a tag em milímetros.",
        fontsize=13, color=MUTED, va="top")

# ---------------- parte 1: caminho dos dados ----------------
ax.text(4, 116.5, "1. Por onde a imagem passa", fontsize=17, fontweight="bold", color=INK, va="top")
caixa(4, 84, 36, 27, "Câmera frontal do Go2", "na cabeça do robô\n\nfilma o tabuleiro\n(depois, a AprilTag)", cor=INK, fundo=CINZA)
caixa(60, 80, 52, 31, "Jetson Orin (dentro do robô)",
      "contêiner Docker  go2_dock\n(isolado: não mexe na navegação)\n\n①  recebe o vídeo\n②  acha o tabuleiro nos quadros\n③  guarda 25 vistas boas\n④  calcula a lente  →  go2_frontal.yaml", cor=AZUL, fundo="#eef4fb")
caixa(134, 84, 42, 27, "Seu celular ou PC", "navegador aberto em\nhttp://<IP do robô>:8095\n\nvê a câmera ao vivo\ne a contagem de vistas", cor=VERDE, fundo="#eef8f1")
seta((40.8, 97.5), (59.2, 97.5), "vídeo H.264\n(rede interna do robô)")
seta((112.8, 97.5), (133.2, 97.5), "página web\n(Wi-Fi local)", cor=VERDE)
# PC do Claude
caixa(64, 63.5, 44, 11, "Este PC (Claude)", "liga o programa e confere os números (SSH)", cor=MUTED, fundo="white", ts=12.5, fs=10.5)
seta((86, 75), (86, 79.2), "", cor=MUTED, ls="--")

# ---------------- parte 2: o que você faz ----------------
ax.text(4, 57.5, "2. O que você faz: mostrar o tabuleiro em posições diferentes", fontsize=17, fontweight="bold", color=INK, va="top")
# moldura = imagem da câmera
X0, Y0, W, H = 6, 8, 74, 41.6
ax.add_patch(Rectangle((X0, Y0), W, H, fc="#20242c", ec=INK, lw=2))
ax.text(X0 + W / 2, Y0 + H + 1.2, "o que a câmera vê (imagem de 1280 × 720)", ha="center", va="bottom", fontsize=11.5, color=MUTED)

def tabuleiro(cx, cy, w, h, ang=0, alpha=1):
    cols, lin = 10, 7
    R = np.array([[np.cos(ang), -np.sin(ang)], [np.sin(ang), np.cos(ang)]])
    for j in range(lin):
        for i in range(cols):
            x = -w / 2 + i * w / cols; y = -h / 2 + j * h / lin
            pts = np.array([[x, y], [x + w / cols, y], [x + w / cols, y + h / lin], [x, y + h / lin]]) @ R.T + [cx, cy]
            ax.add_patch(Polygon(pts, fc="white" if (i + j) % 2 else "#111", ec="none", alpha=alpha, zorder=3))
    borda = np.array([[-w / 2, -h / 2], [w / 2, -h / 2], [w / 2, h / 2], [-w / 2, h / 2]]) @ R.T + [cx, cy]
    ax.add_patch(Polygon(borda, fc="none", ec=AMARELO, lw=1.6, zorder=4))

pos = [(0.5, 0.5), (0.16, 0.8), (0.84, 0.8), (0.16, 0.2), (0.84, 0.2), (0.5, 0.82), (0.5, 0.18), (0.13, 0.5), (0.87, 0.5)]
for k, (u, v) in enumerate(pos, 1):
    cx, cy = X0 + u * W, Y0 + v * H
    tabuleiro(cx, cy, 15, 10.5, alpha=0.95)
    numero(cx, cy, k)
ax.text(X0 + W + 3, Y0 + H - 1, "Perto da câmera (≈ 40 cm):\n o tabuleiro enche boa parte da imagem\n\nLonge (≈ 1,5 m):\n o tabuleiro fica pequeno;\n passe pelas posições 1 a 9\n\nEm cada posição:\n segure parado ~2 segundos\n até a página dizer\n \"VISTA GUARDADA\"",
        fontsize=11.5, color=INK, va="top", linespacing=1.4)

# inclinações
ax.text(122, 51, "Também incline uns 30°:", fontsize=12.5, fontweight="bold", color=INK, va="top")
def inclinado(cx, cy, tipo, rot):
    w, h = 13, 9
    if tipo == "lado":   # perspectiva: um lado menor
        pts = np.array([[-w / 2, -h / 2], [w / 2, -h / 2 + 1.8], [w / 2, h / 2 - 1.8], [-w / 2, h / 2]])
    else:
        pts = np.array([[-w / 2 + 2.2, -h / 2], [w / 2 - 2.2, -h / 2], [w / 2, h / 2], [-w / 2, h / 2]])
    if rot: pts = pts * [-1, 1] if tipo == "lado" else pts * [1, -1]
    pts = pts + [cx, cy]
    ax.add_patch(Polygon(pts, fc="#ddd", ec=INK, lw=1.5))
    for t in np.linspace(0.2, 0.8, 4):
        a = pts[0] + (pts[3] - pts[0]) * t; b = pts[1] + (pts[2] - pts[1]) * t
        ax.plot([a[0], b[0]], [a[1], b[1]], color="#888", lw=0.8)
inclinado(130, 38, "lado", False); ax.text(130, 31.5, "para a esquerda", ha="center", fontsize=10.5, color=MUTED)
inclinado(160, 38, "lado", True);  ax.text(160, 31.5, "para a direita", ha="center", fontsize=10.5, color=MUTED)
inclinado(130, 21, "cima", False); ax.text(130, 14.5, "para cima", ha="center", fontsize=10.5, color=MUTED)
inclinado(160, 21, "cima", True);  ax.text(160, 14.5, "para baixo", ha="center", fontsize=10.5, color=MUTED)
ax.text(122, 10.5, "Pontos azuis na página = partes da imagem\njá cobertas. O alvo é 25 vistas.", fontsize=11.5, color=AZUL, va="top", linespacing=1.4)

# ---------------- parte 3: onde estamos ----------------
ax.text(124, 116.5, "", fontsize=1)
caixa(120, 57, 56, 22, "3. Onde estamos no projeto", "", cor=INK, fundo="white", ts=14)
etapas = [("1  Câmera + calibração", "AGORA", LARANJA), ("2  Gravar a posição de referência", "depois", MUTED), ("3  Robô estaciona sozinho", "depois", MUTED)]
for k, (t, s, c) in enumerate(etapas):
    y = 70 - k * 5.2
    ax.add_patch(Circle((124.5, y), 1.3, fc=c, ec="none"))
    ax.text(127.5, y, t, va="center", fontsize=12, color=INK, fontweight="bold" if k == 0 else "normal")
    ax.text(173, y, s, va="center", ha="right", fontsize=11, color=c, fontweight="bold")

fig.savefig(__import__("sys").argv[1] if len(__import__("sys").argv) > 1 else "diagrama_calibracao.png", facecolor="white")
print("ok")
