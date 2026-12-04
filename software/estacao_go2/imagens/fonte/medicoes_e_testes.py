import numpy as np, mujoco, matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.collections import PolyCollection
from matplotlib.patches import Circle, Rectangle, FancyBboxPatch
from PIL import Image
plt.rcParams.update({"font.family": "DejaVu Sans"})
INK, MUTED, VERDE, LAR, AZUL, VERM, ROXO = "#1f2430", "#5b6170", "#1f8a4c", "#d9661f", "#2f6db5", "#c0392b", "#7a3fb0"

fig = plt.figure(figsize=(22, 16), dpi=100)
fig.text(0.012, 0.985, "Amanhã: medidas do botão da bateria + teste das pontas", fontsize=28, fontweight="bold", color=INK, va="top")
fig.text(0.012, 0.955, "Robô DEITADO na chapa (de preferência DESLIGADO). Anote os números na tabela de baixo e tire as 2 fotos.",
         fontsize=15, color=MUTED, va="top")

def caixa(ax, txt, pos, cor, fs=12, ha="left", alvo=None):
    kw = dict(fontsize=fs, color="white", fontweight="bold", ha=ha, va="center",
              bbox=dict(boxstyle="round,pad=0.35", fc=cor, ec="none", alpha=0.95), zorder=20)
    if alvo is None:
        ax.text(pos[0], pos[1], txt, **kw)
    else:
        ax.annotate(txt, alvo, pos, arrowprops=dict(arrowstyle="-|>", color=cor, lw=2.2), **kw)

# ---------- 1) foto da tampa da bateria ----------
a = fig.add_axes([0.01, 0.47, 0.40, 0.46]); a.axis("off")
im = Image.open("/s/foto_bateria.jpg")  # = fotos/originais/tampa_bateria_regua.jpg.convert("RGB"); a.imshow(im); a.set_xlim(90, 690); a.set_ylim(720, 230)
a.set_title("1) O botão (sua foto)", fontsize=16, fontweight="bold", color=INK, loc="left")
a.annotate("", (342, 395), (342, 300), arrowprops=dict(arrowstyle="<|-|>", color=VERDE, lw=2.5))
caixa(a, "M3b: ALTURA do botão\n(supõe ~17 mm)", (250, 262), VERDE, ha="center")
a.annotate("", (330, 405), (392, 405), arrowprops=dict(arrowstyle="<|-|>", color=VERDE, lw=2.5))
caixa(a, "M3a: LARGURA (frente-trás)\n(supõe ~11 mm)", (205, 440), VERDE, alvo=(330, 405))
caixa(a, "A = 98 mm ✓ (já medido)", (520, 700), AZUL, ha="center")
caixa(a, "M4: o botão fica SALIENTE, RENTE ou\nAFUNDADO? Quantos mm? (foto 2: de lado, rente)", (560, 262), LAR, ha="center", alvo=(372, 330))

# ---------- 2) vista de cima com o robô deitado ----------
m = mujoco.MjModel.from_xml_path("/m/go2.xml"); d = mujoco.MjData(m)
d.qpos[:] = 0; d.qpos[3] = 1.0; d.qpos[7:19] = [0.0, 1.36, -2.65] * 4; mujoco.mj_forward(m, d)
tris, cols = [], []
for g in range(m.ngeom):
    if m.geom_type[g] != mujoco.mjtGeom.mjGEOM_MESH or m.geom_contype[g] or m.geom_conaffinity[g]:
        continue
    mid = m.geom_dataid[g]
    v = m.mesh_vert[m.mesh_vertadr[mid]:m.mesh_vertadr[mid] + m.mesh_vertnum[mid]]
    f = m.mesh_face[m.mesh_faceadr[mid]:m.mesh_faceadr[mid] + m.mesh_facenum[mid]]
    tris.append((v @ d.geom_xmat[g].reshape(3, 3).T + d.geom_xpos[g])[f])
    matid = m.geom_matid[g]; rgba = m.mat_rgba[matid] if matid >= 0 else m.geom_rgba[g]
    cols.append(np.repeat([rgba], len(f), axis=0))
T = np.concatenate(tris); C = np.concatenate(cols)
n = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]); n /= np.linalg.norm(n, axis=1, keepdims=True) + 1e-12
cor = np.clip(C[:, :3] * (np.abs(n[:, 2]) * 0.5 + 0.5)[:, None], 0, 1)
b = fig.add_axes([0.43, 0.47, 0.56, 0.46]); b.set_aspect("equal"); b.axis("off")
b.set_title("2) De cima (frente para a DIREITA) — robô deitado em cima da fita", fontsize=16, fontweight="bold", color=INK, loc="left")
b.add_patch(Rectangle((-0.62, -0.30), 1.24, 0.60, fc="#e2c9a3", ec="none", zorder=0))
b.plot([-0.62, 0.62], [0, 0], color="#2f6db5", lw=6, zorder=1); b.text(-0.60, 0.012, "fita azul (centro)", fontsize=11, color="#2f6db5", fontweight="bold")
o = np.argsort(T[:, :, 2].mean(axis=1))
b.add_collection(PolyCollection(np.stack([T[o, :, 0], T[o, :, 1]], axis=2), facecolors=cor[o], edgecolors="none", zorder=2))
b.set_xlim(-0.64, 0.64); b.set_ylim(-0.33, 0.36)
HIP, XB, YF = 0.1934, -0.070, 0.097
for sx in (1, -1):
    b.add_patch(Circle((sx * HIP, 0.142), 0.018, fc="none", ec=AZUL, lw=2.5, zorder=6))
b.plot([0, 0], [-0.25, 0.30], color=AZUL, lw=2, ls=(0, (6, 4)), zorder=5)
caixa(b, "meio entre os 2 motores\n= CENTRO do robô", (0.0, 0.31), AZUL, fs=11, ha="center")
b.add_patch(Circle((XB, YF + 0.004), 0.012, fc=VERM, ec="white", lw=2, zorder=8))
caixa(b, "botão (lado ESQUERDO? → M1)", (-0.60, 0.25), VERM, fs=11.5, alvo=(XB - 0.01, YF + 0.01))
b.annotate("", (0, 0.205), (XB, 0.205), arrowprops=dict(arrowstyle="<|-|>", color=LAR, lw=2.5), zorder=9)
b.plot([XB, XB], [YF + 0.015, 0.215], color=LAR, lw=1.2, ls=":", zorder=9)
caixa(b, "M2 = B: do centro até o botão, na\nhorizontal (para FRENTE ou para TRÁS?)", (-0.61, 0.14), LAR, fs=11, alvo=(XB / 2, 0.205))
b.annotate("", (XB + 0.035, 0), (XB + 0.035, YF), arrowprops=dict(arrowstyle="<|-|>", color=ROXO, lw=2.5), zorder=9)
caixa(b, "M5: do centro da fita até a FACE da\ntampa da bateria (supõe ~97 mm)", (0.30, -0.20), ROXO, fs=11, alvo=(XB + 0.035, YF / 2))
caixa(b, "FRENTE ▶", (0.56, 0.31), INK, fs=12, ha="center")
caixa(b, "M6: o robô está centrado na fita? (meça\nda fita até as 2 laterais do corpo)", (-0.30, -0.27), MUTED, fs=10.5, ha="center")

# ---------- 3) tabela de medidas ----------
med = ("MEDIDAS (anote)\n"
       "A   altura do MDF ao centro do botão ........ 98 mm ✓\n"
       "M1  lado do botão, olhando por TRÁS ......... esquerdo / direito\n"
       "M2  B: centro do robô → botão (horizontal) ... ____ mm  para frente / para trás\n"
       "M3  botão: largura (frente-trás) × altura ..... ____ × ____ mm (paquímetro)\n"
       "M4  botão saliente (+) / rente (0) / afundado (−): ____ mm\n"
       "M5  centro da fita → face da tampa da bateria . ____ mm\n"
       "M6  centro da fita → lateral esquerda / direita do corpo: ____ / ____ mm\n"
       "FOTOS: 1) de frente para a tampa, com régua (já tem)   2) de LADO, rente à tampa (mostra o M4)")
fig.text(0.012, 0.44, med, fontsize=13.5, color=INK, va="top", linespacing=1.6, family="DejaVu Sans Mono",
         bbox=dict(boxstyle="round,pad=0.7", fc="#f6f7f9", ec="#cccccc"))

# ---------- 4) teste das pontas ----------
c = fig.add_axes([0.52, 0.02, 0.47, 0.42]); c.axis("off"); c.set_xlim(0, 100); c.set_ylim(0, 60)
c.text(0, 59, "TESTE DAS PONTAS (arquivo pontas_teste_A1_PETG.3mf)", fontsize=15, fontweight="bold", color=INK, va="top")
c.text(0, 54.5, "Encaixe a ponta no nariz da cremalheira. Segure a cremalheira deitada, reta, perpendicular à tampa.\n"
       "Dê UM toque CURTO (~0,3 s) no botão: se os LEDs da bateria acenderem, a ponta apertou o botão.\n"
       "NÃO segure apertado (toque curto + longo liga/desliga). Repita deslocando a ponta para frente/trás.",
       fontsize=11.5, color=INK, va="top", linespacing=1.5)
colunas = ["ponta", "centrada", "1 cm\nfrente", "1 cm\ntrás", "2 cm\nfrente", "2 cm\ntrás"]
linhas = ["T1 redonda Ø8 (sem riscos)", "T2 barra 30×10 (2 riscos)", "T3 barra 50×10 (3 riscos)", "T4 barra 50×6 (4 riscos)", "04b redonda Ø20 (já tem)"]
xs = [0, 34, 47, 60, 73, 86, 99]
y0, h = 38, 6.5
for j, t in enumerate(colunas):
    c.text((xs[j] + xs[j + 1]) / 2, y0 + 3.5, t, ha="center", va="center", fontsize=11, fontweight="bold", color=INK)
for i, nome in enumerate(linhas):
    y = y0 - (i + 1) * h
    c.add_patch(Rectangle((0, y - h / 2 + 0.3), 99, h - 0.6, fc="#f6f7f9" if i % 2 else "white", ec="#cccccc"))
    c.text(1, y, nome, va="center", fontsize=11, color=INK)
    for j in range(1, 6):
        c.text((xs[j] + xs[j + 1]) / 2, y, "□ acendeu", ha="center", va="center", fontsize=10, color=MUTED)
c.text(0, 0.5, "Imprimir: PETG, camada 0,16 mm, preenchimento 100%, sem suporte (~15 min). Face lisa = face de contato.",
       fontsize=11, color=VERDE, fontweight="bold")
fig.savefig("/out/medicoes_e_testes_amanha.png", facecolor="white")
print("ok")
