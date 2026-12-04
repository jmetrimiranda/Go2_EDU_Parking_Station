"""Monta uma placa da Bambu Lab A1 (256 x 256) com as peças do mecanismo que já podem ser impressas, orientadas."""
import math, zipfile, sys
import numpy as np
import trimesh

SRC, LANG = sys.argv[1], sys.argv[2]
N = {"pt": {"02": "02_cremalheira_dedo", "03": "03_pinhao_m1.5_z32", "04": "04_ponta_dedo_TPU", "04b": "04b_ponta_larga_20mm",
            "10": "10_caixa_eletronica", "11": "11_tampa_caixa_eletronica"},
     "en": {"02": "02_rack_plunger", "03": "03_pinion_m1.5_z32", "04": "04_plunger_tip_TPU", "04b": "04b_wide_tip_20mm",
            "10": "10_electronics_box", "11": "11_electronics_box_lid"}}[LANG]

def rot(m, eixo, graus):
    m.apply_transform(trimesh.transformations.rotation_matrix(math.radians(graus), eixo))
    return m

def por(m, x0, y0):
    b = m.bounds
    m.apply_translation([x0 - b[0][0], y0 - b[0][1], -b[0][2]])
    return m

pecas = {}
pecas["10"] = por(trimesh.load(f"{SRC}/{N['10']}.stl"), 8, 8)                         # aberta para cima
pecas["11"] = por(rot(trimesh.load(f"{SRC}/{N['11']}.stl"), [1, 0, 0], 180), 8, 84)   # face lisa para baixo
pecas["02"] = por(trimesh.load(f"{SRC}/{N['02']}.stl"), 138, 8)                         # deitada, 187 mm em y
pecas["03"] = por(rot(trimesh.load(f"{SRC}/{N['03']}.stl"), [1, 0, 0], 180), 165, 8)   # face do horn na mesa, rebaixo para cima
pecas["04b"] = por(rot(trimesh.load(f"{SRC}/{N['04b']}.stl"), [1, 0, 0], 90), 225, 8)   # disco embaixo, pino para cima
pecas["04"] = por(rot(trimesh.load(f"{SRC}/{N['04']}.stl"), [1, 0, 0], -90), 229, 40)   # pino embaixo, cúpula para cima
for k, m in pecas.items():
    b = m.bounds
    assert b[0][0] >= 0 and b[0][1] >= 0 and b[1][0] <= 256 and b[1][1] <= 256, (k, b)
    print(k, "x %.0f–%.0f  y %.0f–%.0f  z %.0f–%.0f" % (b[0][0], b[1][0], b[0][1], b[1][1], b[0][2], b[1][2]))
# sem sobreposição (caixas no plano)
ks = list(pecas)
for i in range(len(ks)):
    for j in range(i + 1, len(ks)):
        a, c = pecas[ks[i]].bounds, pecas[ks[j]].bounds
        sep = a[1][0] + 4 <= c[0][0] or c[1][0] + 4 <= a[0][0] or a[1][1] + 4 <= c[0][1] or c[1][1] + 4 <= a[0][1]
        assert sep, (ks[i], ks[j])

# 3MF simples (só geometria; cada peça um objeto separado, já na posição da mesa)
objs, itens = [], []
for i, (k, m) in enumerate(pecas.items(), 1):
    v = "".join(f'<vertex x="{x:.4f}" y="{y:.4f}" z="{z:.4f}"/>' for x, y, z in m.vertices)
    t = "".join(f'<triangle v1="{a}" v2="{b}" v3="{c}"/>' for a, b, c in m.faces)
    objs.append(f'<object id="{i}" name="{N[k]}" type="model"><mesh><vertices>{v}</vertices><triangles>{t}</triangles></mesh></object>')
    itens.append(f'<item objectid="{i}"/>')
modelo = ('<?xml version="1.0" encoding="UTF-8"?>\n<model unit="millimeter" xml:lang="en-US" '
          'xmlns="http://schemas.microsoft.com/3dmanufacturing/core/2015/02">'
          f'<resources>{"".join(objs)}</resources><build>{"".join(itens)}</build></model>')
tipos = ('<?xml version="1.0" encoding="UTF-8"?>\n<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
         '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
         '<Default Extension="model" ContentType="application/vnd.ms-package.3dmanufacturing-3dmodel+xml"/></Types>')
rels = ('<?xml version="1.0" encoding="UTF-8"?>\n<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
        '<Relationship Target="/3D/3dmodel.model" Id="rel0" Type="http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel"/></Relationships>')
nome = {"pt": "placa_A1_mecanismo_PETG.3mf", "en": "A1_plate_mechanism_PETG.3mf"}[LANG]
with zipfile.ZipFile(f"/out/{nome}", "w", zipfile.ZIP_DEFLATED) as z:
    z.writestr("[Content_Types].xml", tipos); z.writestr("_rels/.rels", rels); z.writestr("3D/3dmodel.model", modelo)
print("gravado", nome)

if LANG == "pt":   # figura de conferência (vista de cima)
    import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
    fig, ax = plt.subplots(figsize=(8, 8), dpi=100)
    ax.add_patch(plt.Rectangle((0, 0), 256, 256, fc="#f2f2f2", ec="k"))
    for k, m in pecas.items():
        p = m.vertices[:, :2]
        from scipy.spatial import ConvexHull
        h = ConvexHull(p); ax.fill(p[h.vertices, 0], p[h.vertices, 1], alpha=0.6)
        c = p.mean(axis=0); ax.text(c[0], c[1], N[k], ha="center", va="center", fontsize=8, rotation=90 if k == "02" else 0)
    ax.set_aspect("equal"); ax.set_xlim(-5, 261); ax.set_ylim(-5, 261); ax.set_title("Placa A1 256×256 (vista de cima)")
    fig.savefig("/out/placa_A1_vista.png")
