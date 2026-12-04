"""Elevador OCO de 50 mm para o suporte de bancada (gerar_suporte_bancada.py).

Levanta o suporte para a cremalheira chegar à altura do botão da bateria com o robô deitado na chapa.
Moldura aberta em cima e embaixo, com nervuras (imprime sem suporte). O suporte encaixa dentro de uma borda de 4 mm
e é parafusado em 4 torres alinhadas com os furos que ele já tem. Abas laterais com 4 furos para parafusar no MDF
(nas laterais, para não ocupar espaço do lado do robô; furos longe das paredes para caber a parafusadeira).

Parafusos (os mesmos nos dois lugares): chipboard / aglomerado, cabeça panela, Phillips, 3,5 × 16 mm — 8 peças.
  - suporte → elevador: atravessa a base do suporte (4 mm) e entra 12 mm no furo-guia de 2,8 mm da torre;
  - elevador → MDF: atravessa a aba (4 mm) e entra 12 mm no MDF (serve para MDF de 15 mm ou mais).

Rodar: python3 gerar_elevador_bancada.py <pasta_saida>  →  E1_elevador_50mm.stl + elevador_bancada_A1_PETG.3mf
"""
import sys, zipfile
import numpy as np
import trimesh
from manifold3d import Manifold as M, set_circular_segments

import gerar_suporte_bancada as S

set_circular_segments(64)
OUT = sys.argv[1] if len(sys.argv) > 1 else "."

ALTURA = 50.0          # o suporte apoia aqui
BORDA = 4.0            # borda acima do apoio (o suporte encaixa dentro)
FOLGA = 0.4            # folga em volta da base do suporte
PAREDE = 2.0
NERVURA = 2.0
ABA_LARG, ABA_ESP, ABA_COMP = 30.0, 4.0, 40.0
FURO_ABA_R = 2.1       # Ø4,2 para parafuso 3,5
DIST_FURO_PAREDE = 17.0  # cabe o mandril da parafusadeira (~Ø30) sem bater na parede
TORRE_R, GUIA_R = 5.0, 1.4   # furo-guia Ø2,8 para parafuso 3,5 em PETG
FUROS_SUPORTE = ((-16.0, 48.0), (49.0, 48.0), (-16.0, -55.0), (49.0, -55.0))

# contorno interno = base do suporte + folga
IX0, IX1 = S.X_BASE0 - FOLGA, S.X_BASE1 + FOLGA
IY0, IY1 = S.Y_BASE0 - FOLGA, S.Y_BASE1 + FOLGA
OX0, OX1, OY0, OY1 = IX0 - PAREDE, IX1 + PAREDE, IY0 - PAREDE, IY1 + PAREDE


def caixa(x0, x1, y0, y1, z0, z1):
    return M.cube((x1 - x0, y1 - y0, z1 - z0)).translate((x0, y0, z0))


def cil(cx, cy, z0, z1, r):
    return M.cylinder(z1 - z0, r).translate((cx, cy, z0))


def elevador():
    e = caixa(OX0, OX1, OY0, OY1, 0, ALTURA + BORDA) - caixa(IX0, IX1, IY0, IY1, -1, ALTURA + BORDA + 1)
    # nervuras internas (o suporte apoia nelas e nas torres, a 50 mm)
    for x in (16.0,):
        e += caixa(x - NERVURA / 2, x + NERVURA / 2, IY0 - 0.5, IY1 + 0.5, 0, ALTURA)
    for y in (-4.0,):
        e += caixa(IX0 - 0.5, IX1 + 0.5, y - NERVURA / 2, y + NERVURA / 2, 0, ALTURA)
    # torres dos parafusos, ligadas à parede mais próxima por uma nervura curta
    for cx, cy in FUROS_SUPORTE:
        e += cil(cx, cy, 0, ALTURA, TORRE_R)
        e += caixa(cx - NERVURA / 2, cx + NERVURA / 2, min(cy, IY0 if cy < 0 else IY1) - 0.5,
                   max(cy, IY0 if cy < 0 else IY1) + 0.5, 0, ALTURA)
        e += caixa(min(cx, IX0 if cx < 0 else IX1) - 0.5, max(cx, IX0 if cx < 0 else IX1) + 0.5,
                   cy - NERVURA / 2, cy + NERVURA / 2, 0, ALTURA)
    for cx, cy in FUROS_SUPORTE:
        e -= cil(cx, cy, -1, ALTURA + 1, GUIA_R)
    # 4 abas (2 de cada lado, ±x), cada uma com 1 furo longe da parede
    furos_aba = []
    for xa, xb, xf in ((OX0 - ABA_LARG, OX0 + 0.5, OX0 - DIST_FURO_PAREDE), (OX1 - 0.5, OX1 + ABA_LARG, OX1 + DIST_FURO_PAREDE)):
        for yf in (OY0 + ABA_COMP / 2, OY1 - ABA_COMP / 2):
            e += caixa(xa, xb, yf - ABA_COMP / 2, yf + ABA_COMP / 2, 0, ABA_ESP)
            furos_aba.append((xf, yf))
    for xf, yf in furos_aba:
        e -= cil(xf, yf, -1, ABA_ESP + 1, FURO_ABA_R)
    return e, furos_aba


if __name__ == "__main__":
    e, furos_aba = elevador()
    assert str(e.status()).endswith("NoError") and e.volume() > 20000, (e.status(), e.volume())
    # o suporte encaixa: a base dele (4 mm) cabe dentro da borda e não bate em nada acima de 50 mm
    base_suporte = caixa(S.X_BASE0, S.X_BASE1, S.Y_BASE0, S.Y_BASE1, ALTURA + 0.01, ALTURA + 4.0)
    assert (e ^ base_suporte).volume() < 1e-6, "a base do suporte bate no elevador"
    me = e.to_mesh()
    t = trimesh.Trimesh(np.asarray(me.vert_properties)[:, :3], np.asarray(me.tri_verts), process=True)
    assert t.is_watertight
    b = t.bounds
    print("elevador %.0f × %.0f × %.0f mm, volume %.0f cm3; furos das abas:" % (*(b[1] - b[0]), t.volume / 1000),
          [(round(x, 1), round(y, 1)) for x, y in furos_aba])
    t.export(f"{OUT}/E1_elevador_50mm_local.stl")   # nas coordenadas do suporte (para a imagem de montagem)
    t2 = t.copy()
    t2.apply_translation((20 - b[0][0], 20 - b[0][1], -b[0][2]))
    assert t2.bounds[1][0] <= 256 and t2.bounds[1][1] <= 256
    t2.export(f"{OUT}/E1_elevador_50mm.stl")
    v = "".join(f'<vertex x="{x:.4f}" y="{y:.4f}" z="{z:.4f}"/>' for x, y, z in t2.vertices)
    tr = "".join(f'<triangle v1="{a}" v2="{b_}" v3="{c}"/>' for a, b_, c in t2.faces)
    modelo = ('<?xml version="1.0" encoding="UTF-8"?>\n<model unit="millimeter" xml:lang="en-US" '
              'xmlns="http://schemas.microsoft.com/3dmanufacturing/core/2015/02">'
              f'<resources><object id="1" name="E1_elevador_50mm" type="model"><mesh><vertices>{v}</vertices>'
              f'<triangles>{tr}</triangles></mesh></object></resources><build><item objectid="1"/></build></model>')
    with zipfile.ZipFile(f"{OUT}/elevador_bancada_A1_PETG.3mf", "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("[Content_Types].xml", '<?xml version="1.0" encoding="UTF-8"?>\n<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
                   '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
                   '<Default Extension="model" ContentType="application/vnd.ms-package.3dmanufacturing-3dmodel+xml"/></Types>')
        z.writestr("_rels/.rels", '<?xml version="1.0" encoding="UTF-8"?>\n<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
                   '<Relationship Target="/3D/3dmodel.model" Id="rel0" Type="http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel"/></Relationships>')
        z.writestr("3D/3dmodel.model", modelo)
    print("gravado elevador_bancada_A1_PETG.3mf")
