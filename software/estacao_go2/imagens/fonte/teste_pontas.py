import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle, Circle, FancyBboxPatch, Polygon
from PIL import Image
plt.rcParams.update({"font.family": "DejaVu Sans"})
INK, MUTED, VERDE, LAR, AZUL, VERM = "#1f2430", "#5b6170", "#1f8a4c", "#d9661f", "#2f6db5", "#c0392b"
PET, VERDE_P = "#f08a3c", "#2fae4f"

fig = plt.figure(figsize=(22, 15.5), dpi=90)
fig.text(0.012, 0.982, "Teste das pontas no botão da bateria (à mão, robô DESLIGADO e deitado)", fontsize=26, fontweight="bold", color=INK, va="top")
fig.text(0.012, 0.952, "Objetivo: descobrir até quantos mm fora do centro a ponta ainda aperta o botão (os LEDs da bateria acendem com um toque curto).",
         fontsize=14.5, color=MUTED, va="top")

def R(ax, x0, y0, w, h, **k): ax.add_patch(Rectangle((x0, y0), w, h, **k))

# ---------- 1) montar a ponta na cremalheira (vista de lado) ----------
a = fig.add_axes([0.01, 0.55, 0.40, 0.36]); a.set_aspect("equal"); a.axis("off"); a.set_xlim(-70, 75); a.set_ylim(-28, 40)
a.set_title("1) Encaixe a ponta no nariz da cremalheira", fontsize=15, fontweight="bold", color=INK, loc="left")
R(a, 0, -6, 70, 12, fc=PET, ec="#b35a1e")                                   # corpo da cremalheira
for k in range(12):
    a.add_patch(Polygon([(8 + 5 * k, 6), (10 + 5 * k, 9.4), (11.5 + 5 * k, 9.4), (13.5 + 5 * k, 6)], fc=PET, ec="#b35a1e", lw=0.8))
R(a, -12, -6, 12.5, 12, fc=PET, ec="#b35a1e")                               # nariz Ø12
R(a, -13, -2.6, 8, 5.2, fc="white", ec="#b35a1e", ls="--")                  # furo Ø5,2 × 8
a.text(-9, 9, "furo Ø5,2", ha="center", fontsize=10, color="#b35a1e", fontweight="bold")
a.text(35, -12, "cremalheira (dentes para cima)", ha="center", fontsize=11, color="#b35a1e", fontweight="bold")
# ponta T1 afastada, com seta de encaixe
R(a, -50, -4, 6, 8, fc=VERDE_P, ec="#166534")                                # disco Ø8 × 6 (de lado)
R(a, -44, -2.5, 7, 5, fc=VERDE_P, ec="#166534")                              # pino Ø5 × 7
a.annotate("", (-14, 0), (-36, 0), arrowprops=dict(arrowstyle="-|>", color=INK, lw=2.5))
a.text(-47, -9, "ponta (ex.: T1 Ø8)\nface lisa = encosta no botão", ha="center", va="top", fontsize=11, color="#166534", fontweight="bold")
a.text(-26, 4, "empurre o pino\naté o fim", ha="center", va="bottom", fontsize=10.5, color=INK)
a.text(-68, 34, "Pino justo demais: lixa fina.  Frouxo: uma volta de fita crepe no pino.", fontsize=11.5, color=MUTED)

# ---------- 2) foto: marcar os mm na tampa com fita crepe ----------
b = fig.add_axes([0.42, 0.50, 0.57, 0.405]); b.axis("off")
im = Image.open("/s/foto_bateria.jpg").convert("RGB"); b.imshow(im)
cx, cy, s = 366, 347, 4.0          # centro do botão (px) e px/mm na foto
b.set_xlim(cx - 130, cx + 150); b.set_ylim(cy + 95, cy - 90)
b.set_title("2) Cole uma fita crepe logo ACIMA do botão e marque os mm", fontsize=15, fontweight="bold", color=INK, loc="left")
T0, T1_ = cy - 16 * s, cy - 10 * s      # fita: de 16 a 10 mm acima do centro do botão
R(b, cx - 30 * s, T0, 60 * s, 6 * s, fc="#f3e6b3", ec="#c8b36a", alpha=0.97, zorder=5)
for mm in range(-6, 7, 2):
    x = cx + mm * s
    b.plot([x, x], [T1_, T1_ - 2.5 * s], color=INK, lw=2.5 if mm == 0 else 1.5, zorder=6)
    b.text(x, T0 + 1.6 * s, ("0" if mm == 0 else f"{mm:+d}"), ha="center", va="center", fontsize=9.5, color=INK, fontweight="bold", zorder=6)
b.text(cx - 30 * s - 3, (T0 + T1_) / 2, "frente", ha="right", va="center", fontsize=11, color=INK, fontweight="bold",
       bbox=dict(boxstyle="round,pad=0.2", fc="white", ec="none"), zorder=6)
b.text(cx + 30 * s + 3, (T0 + T1_) / 2, "trás", ha="left", va="center", fontsize=11, color=INK, fontweight="bold",
       bbox=dict(boxstyle="round,pad=0.2", fc="white", ec="none"), zorder=6)
b.add_patch(Circle((cx, cy), 3 * s, fc="none", ec=VERDE, lw=3))
b.add_patch(Circle((cx + 4 * s, cy), 3 * s, fc="none", ec=LAR, lw=3, ls="--"))
b.annotate("T5 centrada (0)", (cx - 3 * s, cy + 2 * s), (cx - 120, cy + 70), fontsize=12, color=VERDE, fontweight="bold",
           bbox=dict(boxstyle="round,pad=0.25", fc="white", ec=VERDE), arrowprops=dict(arrowstyle="-|>", color=VERDE, lw=2))
b.annotate("T5 deslocada 4 mm para trás", (cx + 6 * s, cy + 2 * s), (cx + 20, cy + 80), fontsize=12, color=LAR, fontweight="bold",
           bbox=dict(boxstyle="round,pad=0.25", fc="white", ec=LAR), arrowprops=dict(arrowstyle="-|>", color=LAR, lw=2))
b.text(cx + 145, cy + 30, "a marca 0 fica bem em cima\ndo MEIO do botão (5,5 mm\nde cada borda)\n\n(a régua transparente é\nsó da foto da medição)", ha="right", va="top", fontsize=11.5,
       color=INK, fontweight="bold", bbox=dict(boxstyle="round,pad=0.3", fc="white", ec="#cccccc"))

# ---------- 3) como segurar (vista de cima) ----------
c = fig.add_axes([0.01, 0.17, 0.40, 0.36]); c.set_aspect("equal"); c.axis("off"); c.set_xlim(-90, 120); c.set_ylim(-40, 120)
c.set_title("3) Como segurar (vista de cima)", fontsize=15, fontweight="bold", color=INK, loc="left")
R(c, -90, -40, 210, 30, fc="#c9ced6", ec="#6b7280"); c.text(15, -25, "lateral do robô (tampa da bateria)", ha="center", fontsize=11, color=INK, fontweight="bold")
R(c, 9, -10, 12, 3, fc="#e5e7eb", ec=VERM, lw=2); c.text(23, -8.5, "botão", ha="left", va="center", fontsize=10, color=VERM, fontweight="bold")
R(c, 11, -7, 8, 6, fc=VERDE_P, ec="#166534")                                  # ponta encostada
R(c, 9, -1, 12, 80, fc=PET, ec="#b35a1e")                                     # cremalheira perpendicular
c.add_patch(FancyBboxPatch((-8, 40), 46, 34, boxstyle="round,pad=0,rounding_size=10", fc="#f2c9a8", ec="#a0522d", alpha=0.85))
c.text(15, 57, "mão", ha="center", va="center", fontsize=12, color="#7a3e12", fontweight="bold")
c.plot([-40, -40], [-10, 70], color=AZUL, lw=1.5, ls="--"); c.plot([-48, -32], [-10, -10], color=AZUL, lw=1.5)
c.text(-42, 72, "90°", ha="center", fontsize=12, color=AZUL, fontweight="bold")
c.text(45, 30, "• cremalheira RETA, a 90° da tampa\n• na altura do botão (98 mm do MDF)\n• empurre só pela cremalheira,\n  sem torcer", fontsize=11.5,
       color=INK, va="center", linespacing=1.5)

# ---------- 4) passo a passo + tabela ----------
txt = ("PASSO A PASSO\n"
       "1. Robô DESLIGADO e deitado na chapa. Fita crepe com as marcas −6 … +6 mm acima do botão.\n"
       "2. Ponta T5 (Ø6) na cremalheira, centrada na marca 0. UM toque CURTO (~0,3 s, como clicar).\n"
       "   → os LEDs da bateria acendem (mostram a carga)? Anote ✓ ou ✗.\n"
       "3. Repita na marca +2, +4, +6 (para trás) e −2, −4, −6 (para frente).\n"
       "4. Repita tudo com a T1 (Ø8).   5. Faça um toque com a barra T3 (50 mm) centrada: deve dar ✗.\n"
       "NUNCA segure apertado: toque curto + toque longo LIGA o robô.")
fig.text(0.42, 0.455, txt, fontsize=12.8, color=INK, va="top", linespacing=1.55,
         bbox=dict(boxstyle="round,pad=0.6", fc="#f6f7f9", ec="#cccccc"))
d = fig.add_axes([0.42, 0.03, 0.57, 0.19]); d.axis("off"); d.set_xlim(0, 100); d.set_ylim(0, 30)
cols = ["ponta", "−6", "−4", "−2", "0", "+2", "+4", "+6"]
xs = [0, 26, 36.5, 47, 57.5, 68, 78.5, 89, 99.5]
for j, t in enumerate(cols):
    d.text((xs[j] + xs[j + 1]) / 2, 27, t + (" mm" if j else ""), ha="center", va="center", fontsize=12, fontweight="bold", color=INK)
for i, nome in enumerate(["T5  Ø6 mm", "T1  Ø8 mm", "T3  barra 50 (só no 0)"]):
    y = 20 - i * 8
    d.add_patch(Rectangle((0, y - 3.6), 99.5, 7.2, fc="#f6f7f9" if i % 2 else "white", ec="#cccccc"))
    d.text(1.5, y, nome, va="center", fontsize=12, color=INK, fontweight="bold")
    for j in range(1, 8):
        if i == 2 and j != 4:
            continue
        d.text((xs[j] + xs[j + 1]) / 2, y, "✓ / ✗", ha="center", va="center", fontsize=11, color=MUTED)
fig.savefig("/out/teste_pontas_como_fazer.png", facecolor="white")
print("ok")
