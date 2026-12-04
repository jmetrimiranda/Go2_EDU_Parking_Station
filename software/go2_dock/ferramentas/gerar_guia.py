#!/usr/bin/env python3
"""Gera as figuras do guia da calibração (uma por posição: vista_01.jpg ... vista_25.jpg).

Cada figura mostra como o tabuleiro deve aparecer na câmera do robô, desenhado sobre uma foto
de fundo qualquer. Precisa do matplotlib (roda no PC, não no robô).
Uso: python3 gerar_guia.py <foto_de_fundo> <pasta_de_saida>
A foto de fundo não vem no repositório: use uma foto sua (ou uma imagem da própria câmera do robô).
"""
import math
import os
import sys

import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.patches import Polygon  # noqa: E402
from PIL import Image  # noqa: E402

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from go2_dock.guia_calibracao import SEQUENCIAS  # noqa: E402
PASSOS = [p for seq in SEQUENCIAS.values() for p in seq]

INK, MUTED, LARANJA = "#1f2430", "#5b6170", "#d9661f"
APOIO, FOLHA = (0.320, 0.230), (0.297, 0.210)   # placa de apoio e folha A4 (m)
Q, NC, NL = 0.025, 10, 7                          # quadrados de 25 mm, 10 x 7
ONDE = {"meio": (0.5, 0.5), "ce": (0, 0), "cd": (1, 0), "be": (0, 1), "bd": (1, 1),
        "e": (0, 0.5), "d": (1, 0.5), "c": (0.5, 0), "b": (0.5, 1)}
CANTO_ICONE = {17: "be", 24: "ce", 25: "cd"}       # onde o desenho pequeno não cobre o tabuleiro


def main(fundo_path, saida):
    fundo = np.asarray(Image.open(fundo_path).convert("RGB"))
    H, W = fundo.shape[:2]
    f = W * 900 / 1280          # lente estimada do Go2 (~70 graus na horizontal), na escala da foto
    cx, cy = W / 2, H / 2
    gx0, gy0 = -NC * Q / 2, -FOLHA[1] / 2 + 0.014

    def projetar(pts, c, g, a):
        out = []
        for x, y in pts:
            X, Y, Z = x * math.cos(g) + c[0], y * math.cos(a) + c[1], x * math.sin(g) - y * math.sin(a) + c[2]
            out.append((cx + f * X / Z, cy + f * Y / Z))
        return np.array(out)

    def ret(x0, y0, w, h):
        return [(x0, y0), (x0 + w, y0), (x0 + w, y0 + h), (x0, y0 + h)]

    def centro(onde, Z, margem=0.035):
        hw, hh = f * APOIO[0] / 2 / Z, f * APOIO[1] / 2 / Z
        u, v = ONDE[onde]
        px = hw + margem * W + u * (W - 2 * hw - 2 * margem * W) if u in (0, 1) else cx
        py = hh + margem * W + v * (H - 2 * hh - 2 * margem * W) if v in (0, 1) else cy
        return ((px - cx) * Z / f, (py - cy) * Z / f, Z)

    def icone(ax, tipo, ang, canto):
        pos = {"bd": [0.765, 0.03], "be": [0.015, 0.03], "ce": [0.015, 0.60], "cd": [0.765, 0.60]}[canto]
        ia = ax.inset_axes(pos + [0.22, 0.37])
        ia.set_xlim(-1, 1); ia.set_ylim(-0.15, 1.25); ia.set_xticks([]); ia.set_yticks([])
        ia.set_facecolor((1, 1, 1, 0.9))
        r = math.radians(ang)
        if tipo == "porta":
            ia.add_patch(Polygon([(-0.12, 0), (0.12, 0), (0, 0.18)], fc=INK))
            x, dz = 0.55 * math.cos(r), 0.55 * math.sin(r)
            ia.plot([-x, x], [0.95 - dz, 0.95 + dz], color=LARANJA, lw=4, solid_capstyle="round")
            ia.plot([-0.55, 0.55], [0.95, 0.95], color="#bbb", lw=1, ls="--")
            ia.text(0, 0.30, "visto de cima", ha="center", fontsize=9, color=MUTED)
        else:
            ia.add_patch(Polygon([(-0.85, 0.48), (-0.85, 0.72), (-0.62, 0.6)], fc=INK))
            dz, y = 0.5 * math.sin(r), 0.5 * math.cos(r)
            ia.plot([0.45 + dz, 0.45 - dz], [0.6 + y, 0.6 - y], color=LARANJA, lw=4, solid_capstyle="round")
            ia.plot([0.45, 0.45], [0.1, 1.1], color="#bbb", lw=1, ls="--")
            ia.text(-0.05, 0.02, "visto de lado", ha="center", fontsize=9, color=MUTED)

    os.makedirs(saida, exist_ok=True)
    esc = 1.5
    for p in PASSOS:
        fig = plt.figure(figsize=(W * esc / 100, H * esc / 100), dpi=100)
        ax = fig.add_axes([0, 0, 1, 1])
        ax.imshow(fundo, extent=(0, W, H, 0))
        c = centro(p["onde"], p["distancia_cm"] / 100)
        g, a = math.radians(p["guinada"]), math.radians(p["arfagem"])
        ax.add_patch(Polygon(projetar(ret(-APOIO[0] / 2, -APOIO[1] / 2, *APOIO), c, g, a), fc="#b98b5a", ec="#5a4026", lw=1))
        ax.add_patch(Polygon(projetar(ret(-FOLHA[0] / 2, -FOLHA[1] / 2, *FOLHA), c, g, a), fc="white", ec="#999", lw=0.5))
        for j in range(NL):
            for i in range(NC):
                if (i + j) % 2 == 0:
                    ax.add_patch(Polygon(projetar(ret(gx0 + i * Q, gy0 + j * Q, Q, Q), c, g, a), fc="#111", ec="none"))
        ax.set_xlim(0, W); ax.set_ylim(H, 0); ax.axis("off")
        canto = CANTO_ICONE.get(p["n"], "bd")
        if p["guinada"]:
            icone(ax, "porta", p["guinada"], canto)
        elif p["arfagem"]:
            icone(ax, "lado", p["arfagem"], canto)
        ax.text(0.012 * W, 0.03 * H, f" {p['n']} ", fontsize=20, fontweight="bold", color="white", va="top",
                bbox=dict(boxstyle="round,pad=0.25", fc=LARANJA, ec="none"))
        fig.savefig(os.path.join(saida, p["imagem"]), pil_kwargs={"quality": 85})
        plt.close(fig)
    print(f"{len(PASSOS)} figuras em {saida}")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
