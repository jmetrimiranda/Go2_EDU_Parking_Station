"""Desenhos com medidas da vaga de estacionamento (pasta ../imagens).

Gera os desenhos que dependem da geometria da vaga:
  d0_visao_geral_cima.png, d2_centro_da_vaga.png, d3_posicao_do_poste.png, d6_placa_no_poste.png
As silhuetas cinzas são o Go2 oficial (MuJoCo Menagerie) deitado, posado por go2_pose.py.

uso: python3 -I desenhos.py <mujoco_menagerie>/unitree_go2/go2.xml <pasta_de_saida>
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))  # go2_pose.py fica ao lado (funciona com -I)
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle, Circle
from matplotlib.collections import PolyCollection
from go2_pose import posed_meshes

# ------------------------------------------------------------------ geometria da vaga (mm)
CHAPA_COMP, CHAPA_LARG = 1600, 840   # chapa de MDF
X_DA_TRAS = 540                      # X (centro da vaga) medido a partir da borda de TRÁS
P_DA_FRENTE = 120                    # P (centro do poste) medido a partir da borda da FRENTE
PREPARACAO = 1100                    # ponto de preparação (no chão), atrás do X
FACE_ANTES_DO_P = 19                 # face da tag fica 19 mm antes do centro do poste (placa 5 mm + encaixe)
TAG_Z = 300                          # centro da tag acima do topo do MDF
PLACA, PAPEL, PRETO = 200, 180, 144  # placa, papel impresso e quadrado preto da tag
POSTE_ALT, POSTE_LADO, PE_LADO = 420, 20, 100
QUADRIS = 386                        # distância entre os motores dos quadris (texto do passo 2)

X_DA_FRENTE = CHAPA_COMP - X_DA_TRAS             # 1060
X_P = X_DA_FRENTE - P_DA_FRENTE                  # 940
X_FACE = X_P - FACE_ANTES_DO_P                   # 921

DEC = ","   # separador decimal


def n(v):
    s = f"{v:.1f}".rstrip("0").rstrip(".")
    return s.replace(".", DEC)


def mm(v):
    return f"{n(v)} mm ({n(v / 10)} cm)"


# ------------------------------------------------------------------ textos
TXT = {
    "tras": "◀ TRÁS (entrada do robô)",
    "frente": "FRENTE (lado da tag) ▶",
    "d0": ("Visão geral, de cima", "A vaga de estacionamento",
           "Medidas em mm (e cm). A frente da vaga é o lado da tag; o robô entra pelo lado oposto, andando de frente."),
    "d0_x": "X = centro da vaga (o centro do robô para aqui)",
    "d0_poste": "Poste com a tag, virada para o X",
    "d0_linha": "Linha de centro (fita)",
    "d0_prep": "Ponto de preparação (no chão)\nde onde o robô começa a aproximação",
    "d0_entra": "robô entra\nde frente",
    "d0_face": f"{mm(X_FACE)} até a face da tag",
    "d2": ("Passo 2", "O X: centro da vaga",
           f"Marque um X com fita sobre a linha de centro, a {mm(X_DA_TRAS)} da borda de trás. "
           "É ali que o centro do robô vai parar."),
    "d2_x": f"X sobre a linha de centro\n({n(X_DA_TRAS)} mm / {n(X_DA_TRAS / 10)} cm da borda de TRÁS)",
    "d2_lado": "Robô visto de lado (deitado). Frente à direita.",
    "d2_quadris": "entre os quadris",
    "d2_centro": f"centro do robô:\n{mm(QUADRIS / 2)}\nde cada quadril",
    "d2_titulo_dir": "Onde fica o centro do robô?",
    "d2_texto_dir": ("É o ponto no meio entre o motor do\nquadril DIANTEIRO e o motor do\nquadril TRASEIRO (os motores\n"
                     "redondos grandes da lateral).\n\n"
                     f"Eles ficam a ~{mm(QUADRIS)} um\ndo outro: o centro fica a {n(QUADRIS / 2)} mm\n"
                     f"({n(QUADRIS / 20)} cm) de cada um.\n\n"
                     "Para estacionar, o software só\nprecisa que esse ponto fique\nmais ou menos sobre o X\n"
                     "(± 20 mm / 2 cm) na hora de\ngravar a posição de referência."),
    "d3": ("Passo 3", "Posição do poste", "Meça a partir da borda da FRENTE (o lado oposto à entrada do robô)."),
    "d3_p": f"P = centro do poste, sobre a linha de centro:\n{mm(P_DA_FRENTE)} da borda da FRENTE",
    "d3_confira": f"Confira: do X até o P deve dar {mm(X_P)}.",
    "d6": ("Passo 6", "Placa no poste",
           f"Centro da tag a {mm(TAG_Z)} do MDF; tag virada para o X; placa em esquadro com a linha de centro."),
    "d6_lado": "Vista de lado (medidas a partir do topo do MDF)",
    "d6_dist": f"{mm(X_FACE)} do X até a face da tag",
    "d6_face": "Face com a tag virada para o X",
    "d6_centro": "centro da tag",
    "d6_cima": "Vista de cima",
    "d6_parax": "para o X",
    "d6_90": "Placa a 90° da linha\nde centro (use esquadro)",
}
ARQ = {"d0": "d0_visao_geral_cima.png", "d2": "d2_centro_da_vaga.png", "d3": "d3_posicao_do_poste.png",
       "d6": "d6_placa_no_poste.png"}

# ------------------------------------------------------------------ estilo (o mesmo dos desenhos anteriores)
W, H, DPI = 1760, 1012, 110
INK, DIM, MUTED = "#1d2430", "#c2410c", "#5b6573"
MDF, AZUL, AMARELO, IMPRESSO = "#e3c9a4", "#1d4ed8", "#d97706", "#e8692c"
MADEIRA, ROBO = "#c9a77a", "#cfd4db"
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 12})


class Vista:
    """mm -> pixels da figura (y do desenho para cima, y da figura para baixo)."""

    def __init__(self, ox, oy, s):
        self.ox, self.oy, self.s = ox, oy, s

    def __call__(self, x, y=0.0):
        return self.ox + self.s * x, self.oy - self.s * y

    def x(self, x):
        return self.ox + self.s * x

    def y(self, y):
        return self.oy - self.s * y

    def pts(self, P):
        P = np.asarray(P, float)
        return np.column_stack([self.ox + self.s * P[:, 0], self.oy - self.s * P[:, 1]])

    def rect(self, x0, y0, x1, y1, **kw):
        return Rectangle((self.x(x0), self.y(y1)), self.s * (x1 - x0), self.s * (y1 - y0), **kw)


def canvas(kicker, title, sub):
    fig = plt.figure(figsize=(W / DPI, H / DPI), dpi=DPI)
    ax = fig.add_axes([0, 0, 1, 1])
    ax.set_xlim(0, W)
    ax.set_ylim(H, 0)
    ax.axis("off")
    ax.text(35, 52, kicker, fontsize=14, fontweight="bold", color=DIM, va="baseline")
    ax.text(35, 100, title, fontsize=20, fontweight="bold", color=INK, va="baseline")
    ax.text(35, 141, sub, fontsize=12.5, color=MUTED, va="baseline")
    return fig, ax


def save(fig, out, key):
    fig.savefig(os.path.join(out, ARQ[key]), dpi=DPI, facecolor="white")
    plt.close(fig)
    print("ok", ARQ[key])


def dim(ax, p1, p2, text, fs=12, rot=0, z=8, ms=12, at=0.5, dx=0):
    ax.annotate("", xy=p2, xytext=p1, zorder=z,
                arrowprops=dict(arrowstyle="<|-|>", color=DIM, lw=1.3, shrinkA=0, shrinkB=0, mutation_scale=ms))
    ax.text(p1[0] + at * (p2[0] - p1[0]) + dx, p1[1] + at * (p2[1] - p1[1]), text, color=DIM, fontsize=fs, fontweight="bold",
            ha="center", va="center", rotation=rot, zorder=z + 1,
            bbox=dict(boxstyle="round,pad=0.25", fc="white", ec="none", alpha=0.95))


def ext(ax, x0, y0, x1, y1, lw=0.9, ls=(0, (1, 2))):
    ax.plot([x0, x1], [y0, y1], color=DIM, lw=lw, ls=ls, zorder=4)


def callout(ax, xy, xytext, text, fs=12.5, ha="center", z=12):
    ax.annotate(text, xy=xy, xytext=xytext, fontsize=fs, color=INK, ha=ha, va="center", multialignment="left",
                zorder=z, arrowprops=dict(arrowstyle="-|>", color=INK, lw=1.0, shrinkA=0, shrinkB=1, mutation_scale=11),
                bbox=dict(boxstyle="round,pad=0.3", fc="white", ec=INK, lw=0.8))


def box(ax, xy, text, fs=12.5, ha="left"):
    ax.text(*xy, text, fontsize=fs, color=INK, ha=ha, va="center", zorder=12,
            bbox=dict(boxstyle="round,pad=0.3", fc="white", ec=INK, lw=0.8))


def x_mark(ax, c, r, lw=5, z=6):
    for sx in (-1, 1):
        ax.plot([c[0] - r, c[0] + r], [c[1] - sx * r, c[1] + sx * r], color=AMARELO, lw=lw, solid_capstyle="round", zorder=z)


def plus_mark(ax, c, r, lw=5, z=6):
    ax.plot([c[0] - r, c[0] + r], [c[1], c[1]], color=AMARELO, lw=lw, zorder=z)
    ax.plot([c[0], c[0]], [c[1] - r, c[1] + r], color=AMARELO, lw=lw, zorder=z)


def silhouette(ax, mesh, plane, vista, x0, alpha=1.0, z=3):
    """projeta as faces da malha do robô (m) no plano xy (de cima) ou xz (de lado); centro do robô em x0 (mm)."""
    v = mesh.vertices * 1000.0
    P = v[:, [0, 1]] if plane == "xy" else v[:, [0, 2]]
    P = P + [x0, 0]
    polys = vista.pts(P)[mesh.faces]
    ax.add_collection(PolyCollection(polys, fc=ROBO, ec=ROBO, lw=0.3, alpha=alpha, zorder=z))


def post_top(ax, v, xp):
    """pé + poste + placa vistos de cima; xp = centro do poste (mm, eixo x da chapa)."""
    h = PE_LADO / 2
    ax.add_patch(v.rect(xp - h, -h, xp + h, h, fc=IMPRESSO, ec=INK, lw=1.0, zorder=5))
    q = POSTE_LADO / 2
    ax.add_patch(v.rect(xp - q, -q, xp + q, q, fc=MADEIRA, ec=INK, lw=0.9, zorder=6))
    xf = xp - FACE_ANTES_DO_P
    ax.add_patch(v.rect(xf, -PLACA / 2, xf + 5, PLACA / 2, fc="white", ec=INK, lw=0.6, zorder=7))
    ax.plot([v.x(xf) - 1.5] * 2, [v.y(-PAPEL / 2), v.y(PAPEL / 2)], color="black", lw=3.2, solid_capstyle="butt", zorder=8)


# ================================================================== d0: visão geral de cima
def d0(rob, out):
    fig, ax = canvas(*TXT["d0"])
    x_left, x_right = 150.0, 1600.0          # ponto de preparação ... borda da frente (px)
    s = min(0.6706, (x_right - x_left) / (CHAPA_COMP + PREPARACAO - X_DA_TRAS))
    v = Vista(x_right - CHAPA_COMP * s, 587, s)
    L2 = CHAPA_LARG / 2
    ax.add_patch(v.rect(0, -L2, CHAPA_COMP, L2, fc=MDF, ec=INK, lw=1.5, zorder=1))
    ax.plot([v.x(0), v.x(CHAPA_COMP)], [v.y(0)] * 2, color=AZUL, lw=2.6, zorder=2, solid_capstyle="butt")
    mesh, info = rob["deitado"]
    silhouette(ax, mesh, "xy", v, X_DA_TRAS, alpha=0.9)
    xX, xP, xF = v.x(X_DA_TRAS), v.x(CHAPA_COMP - P_DA_FRENTE), v.x(CHAPA_COMP - P_DA_FRENTE - FACE_ANTES_DO_P)
    x_mark(ax, (xX, v.y(0)), 50 * s)
    post_top(ax, v, CHAPA_COMP - P_DA_FRENTE)
    # ponto de preparação
    xs = v.x(X_DA_TRAS - PREPARACAO)
    plus_mark(ax, (xs, v.y(0)), 50 * s)
    ax.annotate("", xy=(xs + 155, v.y(0)), xytext=(xs + 30, v.y(0)),
                arrowprops=dict(arrowstyle="-|>", color=INK, lw=2.0, mutation_scale=16), zorder=6)
    ax.text(xs + 93, v.y(0) + 46, TXT["d0_entra"], fontsize=11, color=INK, ha="center", va="center", linespacing=1.3)
    callout(ax, (xs, v.y(0) + 6), (48, 868), TXT["d0_prep"], ha="left")
    # cotas
    yt, y1100, yface = v.y(300), v.y(-260), v.y(-340)
    dim(ax, (v.x(0), yt), (xX, yt), mm(X_DA_TRAS))
    dim(ax, (xX, yt), (xP, yt), mm(X_P))
    dim(ax, (xP, yt), (v.x(CHAPA_COMP), yt), mm(P_DA_FRENTE), fs=10.5)
    ext(ax, xX, yt - 20, xX, yface + 14)
    ext(ax, xP, yt - 20, xP, v.y(PLACA / 2) - 4)
    ext(ax, xF, v.y(-PLACA / 2) + 4, xF, yface + 14)
    dim(ax, (xs, y1100), (xX, y1100), mm(PREPARACAO), at=(v.x(0) - xs) / 2 / (xX - xs))
    dim(ax, (xX, yface), (xF, yface), TXT["d0_face"])
    yb, xr = v.y(-L2), v.x(CHAPA_COMP)
    for xx in (v.x(0), xr):
        ext(ax, xx, yb + 3, xx, yb + 54, lw=0.8, ls="-")
    dim(ax, (v.x(0), yb + 47), (xr, yb + 47), mm(CHAPA_COMP))
    for yy in (v.y(L2), yb):
        ext(ax, xr + 3, yy, xr + 68, yy, lw=0.8, ls="-")
    dim(ax, (xr + 60, v.y(L2)), (xr + 60, yb), mm(CHAPA_LARG), rot=90)
    # chamadas
    callout(ax, (xX - 2, v.y(0) - 6), (xX - 112, 271), TXT["d0_x"])
    callout(ax, (xF + 3, v.y(PLACA / 2) + 2), (xP - 105, 271), TXT["d0_poste"])
    nose = X_DA_TRAS + info["nose_x"] * 1000
    xl = v.x((nose + CHAPA_COMP - P_DA_FRENTE - FACE_ANTES_DO_P) / 2)
    callout(ax, (xl + 40, v.y(0) - 5), (xl - 20, v.y(0) - 108), TXT["d0_linha"])
    save(fig, out, "d0")


# ================================================================== d2: o X
def d2(rob, out):
    fig, ax = canvas(*TXT["d2"])
    s = 0.515
    v = Vista(169, 450, s)
    L2 = CHAPA_LARG / 2
    ax.add_patch(v.rect(0, -L2, CHAPA_COMP, L2, fc=MDF, ec=INK, lw=1.5, zorder=1))
    ax.plot([v.x(0), v.x(CHAPA_COMP)], [v.y(0)] * 2, color=AZUL, lw=2.6, zorder=2, solid_capstyle="butt")
    ax.text(v.x(0), 210, TXT["tras"], fontsize=12.5, fontweight="bold", color=INK, ha="left", va="center")
    ax.text(v.x(CHAPA_COMP), 210, TXT["frente"], fontsize=12.5, fontweight="bold", color=INK, ha="right", va="center")
    xX = v.x(X_DA_TRAS)
    x_mark(ax, (xX, v.y(0)), 50 * s)
    yt = v.y(250)
    ext(ax, xX, yt - 16, xX, v.y(0) - 20)
    dim(ax, (v.x(0), yt), (xX, yt), mm(X_DA_TRAS))
    dim(ax, (xX, yt), (v.x(CHAPA_COMP), yt), mm(X_DA_FRENTE))
    callout(ax, (xX + 6, v.y(0) + 16), (626, 605), TXT["d2_x"], ha="left")
    # robô de lado, centro sob o X da chapa
    ax.text(161, 693, TXT["d2_lado"], fontsize=11, color=MUTED, ha="left", va="center")
    s2 = 0.777
    mesh, info = rob["deitado"]
    tail = xX + info["tail_x"] * 1000 * s2
    g = Vista(xX, 945, s2)
    ax.add_patch(Rectangle((min(145, tail - 25), 945), 1017 - min(145, tail - 25), 14, fc=MDF, ec=INK, lw=1.0, zorder=1))
    silhouette(ax, mesh, "xz", g, 0.0, z=2)
    hx, hz = info["hip_x"] * 1000, info["hip_z"] * 1000
    for sx in (-1, 1):
        ax.add_patch(Circle(g(sx * hx, hz), 35 * s2, fc="none", ec=DIM, lw=2.6, zorder=5))
        ext(ax, g.x(sx * hx), g.y(hz) - 40, g.x(sx * hx), 722)
    ax.plot([g.x(-hx), g.x(hx)], [g.y(hz)] * 2, color=DIM, lw=1.5, ls=(0, (4, 3)), zorder=5)
    ax.plot([xX, xX], [g.y(hz), 945], color=DIM, lw=1.5, ls=(0, (4, 3)), zorder=5)
    x_mark(ax, (xX, 952), 19, lw=4.5, z=6)
    dim(ax, (g.x(-hx), 730), (g.x(hx), 730), mm(QUADRIS), fs=10.5)
    ax.text(g.x(hx) + 10, 730, TXT["d2_quadris"], fontsize=11, fontweight="bold", color=DIM, ha="left", va="center")
    callout(ax, (xX + 6, 898), (xX + 266, 898), TXT["d2_centro"], fs=11, ha="left")
    # coluna da direita
    ax.text(1162, 233, TXT["d2_titulo_dir"], fontsize=15, fontweight="bold", color=INK, ha="left", va="center")
    ax.text(1162, 281, TXT["d2_texto_dir"], fontsize=12.5, color=INK, ha="left", va="top", linespacing=1.5)
    save(fig, out, "d2")


# ================================================================== d3: posição do poste
def d3(out):
    fig, ax = canvas(*TXT["d3"])
    s = 0.7225
    v = Vista(302, 587, s)
    L2 = CHAPA_LARG / 2
    ax.add_patch(v.rect(0, -L2, CHAPA_COMP, L2, fc=MDF, ec=INK, lw=1.5, zorder=1))
    ax.plot([v.x(0), v.x(CHAPA_COMP)], [v.y(0)] * 2, color=AZUL, lw=2.6, zorder=2, solid_capstyle="butt")
    ax.text(v.x(0), 254, TXT["tras"], fontsize=12.5, fontweight="bold", color=INK, ha="left", va="center")
    ax.text(v.x(CHAPA_COMP), 254, TXT["frente"], fontsize=12.5, fontweight="bold", color=INK, ha="right", va="center")
    xX, xP = v.x(X_DA_TRAS), v.x(CHAPA_COMP - P_DA_FRENTE)
    x_mark(ax, (xX, v.y(0)), 48 * s)
    ax.add_patch(Circle((xP, v.y(0)), 11, fc=DIM, ec=INK, lw=1.0, zorder=7))
    ax.text(xP, v.y(0) - 39, "P", fontsize=15, fontweight="bold", color=DIM, ha="center", va="center")
    yd, y120 = v.y(-250), v.y(252)
    ext(ax, xX, v.y(0) + 5, xX, yd + 22)
    ext(ax, xP, y120 - 20, xP, yd + 22)
    dim(ax, (xX, yd), (xP, yd), mm(X_P))
    dim(ax, (xP, y120), (v.x(CHAPA_COMP), y120), mm(P_DA_FRENTE), fs=10.5)
    callout(ax, (xP - 4, v.y(0) - 4), (xP - 340, 334), TXT["d3_p"], ha="left")
    box(ax, (v.x(0) + 29, v.y(-L2) - 42), TXT["d3_confira"])
    save(fig, out, "d3")


# ================================================================== d6: placa no poste
def d6(rob, out):
    fig, ax = canvas(*TXT["d6"])
    mesh, info = rob["deitado"]
    ground, x_l, x_r = 761, 35, 1125         # linha do MDF (px)
    tras = -info["tail_x"] * 1000 + 40       # mm à esquerda do X: cauda do robô + folga
    s = (x_r - x_l) / (tras + X_FACE + 190)  # 190 mm à direita da face: pé e cotas de altura
    v = Vista(x_l + tras * s, ground, s)     # x = 0 no X
    ax.add_patch(Rectangle((x_l, ground), x_r - x_l, 15, fc=MDF, ec=INK, lw=1.0, zorder=1))
    silhouette(ax, mesh, "xz", v, 0.0, z=2)
    xX, xF, xP = v.x(0), v.x(X_FACE), v.x(X_P)
    # pé, poste, placa e tag
    h, q = PE_LADO / 2, POSTE_LADO / 2
    ax.add_patch(v.rect(X_P - h, 0, X_P + h, 6, fc=IMPRESSO, ec=INK, lw=0.9, zorder=4))
    ax.add_patch(v.rect(X_P - 14.5, 0, X_P + 14.5, 46, fc=IMPRESSO, ec=INK, lw=0.9, zorder=4))
    ax.add_patch(v.rect(X_P - q, 3, X_P + q, 3 + POSTE_ALT, fc=MADEIRA, ec=INK, lw=0.9, zorder=5))
    ax.add_patch(v.rect(X_FACE, TAG_Z - PLACA / 2, X_FACE + 5, TAG_Z + PLACA / 2, fc="white", ec=INK, lw=0.8, zorder=5))
    xt = xF - 2.5
    ax.plot([xt, xt], [v.y(TAG_Z - PAPEL / 2), v.y(TAG_Z + PAPEL / 2)], color="#bbbbbb", lw=4.5, solid_capstyle="butt", zorder=6)
    ax.plot([xt, xt], [v.y(TAG_Z - PRETO / 2), v.y(TAG_Z + PRETO / 2)], color="black", lw=4.5, solid_capstyle="butt", zorder=7)
    ax.plot([xt], [v.y(TAG_Z)], marker="o", ms=9, mfc=DIM, mec=DIM, zorder=9)
    ax.text(xt - 16, v.y(TAG_Z), TXT["d6_centro"], fontsize=11, fontweight="bold", color=DIM, ha="right", va="center", zorder=9)
    # cotas de altura
    x300, x200 = v.x(X_P + h) + 22, v.x(X_P + h) + 68
    ext(ax, xt, v.y(TAG_Z), x300 + 8, v.y(TAG_Z))
    for zz in (TAG_Z - PLACA / 2, TAG_Z + PLACA / 2):
        ext(ax, v.x(X_FACE + 5), v.y(zz), x200 + 4, v.y(zz))
    dim(ax, (x300, v.y(0)), (x300, v.y(TAG_Z)), mm(TAG_Z), rot=90)
    dim(ax, (x200, v.y(TAG_Z - PLACA / 2)), (x200, v.y(TAG_Z + PLACA / 2)), mm(PLACA), fs=10.5, rot=90, dx=13)   # texto ao lado: a cota é curta
    # distância X -> face da tag
    yt = v.y(3 + POSTE_ALT) - 40
    ax.plot([xX, xX], [yt, ground], color=MUTED, lw=1.0, ls=(0, (5, 3)), zorder=3)
    ext(ax, xF, yt, xF, v.y(TAG_Z + PLACA / 2))
    dim(ax, (xX, yt), (xF, yt), TXT["d6_dist"])
    ax.text(44, yt - 26, TXT["d6_lado"], fontsize=12, color=MUTED, ha="left", va="center")
    callout(ax, (xF - 8, v.y(TAG_Z + 40)), (xX + 190, yt + 57), TXT["d6_face"])
    x_mark(ax, (xX, ground + 7), 20, lw=4.5, z=6)
    ax.text(xX, ground + 36, "X", fontsize=13, fontweight="bold", color=AMARELO, ha="center", va="center")
    # vista de cima (direita)
    ax.add_patch(Rectangle((1162, 234), 537, 666, fc=MDF, ec="none", zorder=0))
    ax.text(1430, 253, TXT["d6_cima"], fontsize=12, color=MUTED, ha="center", va="center")
    t = Vista(1545, 567, 1.28)   # x = 0 no centro do poste
    ax.plot([1162, 1699], [567, 567], color=AZUL, lw=2.6, zorder=1, solid_capstyle="butt")
    post_top(ax, t, 0.0)
    ax.annotate("", xy=(1280, 567), xytext=(1505, 567), zorder=9,
                arrowprops=dict(arrowstyle="-|>", color=INK, lw=2.0, mutation_scale=14))
    ax.text(1315, 612, TXT["d6_parax"], fontsize=12, color=INK, ha="center", va="center")
    ax.plot([1467, 1467, t.x(-FACE_ANTES_DO_P) - 1.5], [567, 516, 516], color=INK, lw=2.0, zorder=9)
    ax.text(1437, 481, "90°", fontsize=13, fontweight="bold", color=INK, ha="center", va="center")
    ax.text(1187, 805, TXT["d6_90"], fontsize=12, color=INK, ha="left", va="center", linespacing=1.35)
    save(fig, out, "d6")


if __name__ == "__main__":
    xml, out = sys.argv[1], sys.argv[2]
    os.makedirs(out, exist_ok=True)
    # malha simplificada: as silhuetas são as faces projetadas, 14 mil bastam
    rob = {pose: (mesh.simplify_quadric_decimation(face_count=14000), info)
           for pose, (mesh, info) in posed_meshes(xml).items()}
    d0(rob, out)
    d2(rob, out)
    d3(out)
    d6(rob, out)
