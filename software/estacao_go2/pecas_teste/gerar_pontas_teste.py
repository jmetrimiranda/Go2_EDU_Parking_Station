"""Kit de pontas de TESTE para o botão da bateria do Go2 (encaixam no furo de 5,2 mm do nariz da cremalheira).
Gera pontas_teste_A1_PETG.3mf (todas numa placa da Bambu Lab A1), já na posição de imprimir:
face de contato na mesa (lisa), pino para cima, sem suporte. Rodar: python3 gerar_pontas_teste.py <pasta_saida>"""
import sys, zipfile
import numpy as np
import trimesh
from manifold3d import Manifold as M, set_circular_segments

set_circular_segments(64)
OUT = sys.argv[1] if len(sys.argv) > 1 else "."
PINO_R, PINO_H, ESP = 2.5, 7.0, 6.0      # pino Ø5 × 7 mm (igual às pontas 04/04b); placa de 6 mm


def pino():
    return M.cylinder(PINO_H + 0.5, PINO_R).translate((0, 0, ESP - 0.5))


def barra(comp, alt):
    """Barra horizontal: comp = ao longo do robô (frente-trás), alt = cima-baixo. Cantos arredondados (r 2)."""
    r = 2.0
    corpo = M.cube((comp - 2 * r, alt, ESP)).translate((-(comp - 2 * r) / 2, -alt / 2, 0))
    corpo = corpo + M.cube((comp, alt - 2 * r, ESP)).translate((-comp / 2, -(alt - 2 * r) / 2, 0))
    for sx in (1, -1):
        for sy in (1, -1):
            corpo = corpo + M.cylinder(ESP, r).translate((sx * (comp / 2 - r), sy * (alt / 2 - r), 0))
    return corpo + pino()


def redonda(d):
    return M.cylinder(ESP, d / 2) + pino()


def marca(m, n):  # n riscos na face de cima da placa, para saber qual é qual depois de impresso
    for k in range(n):
        m = m - M.cube((0.8, 2.0, 0.6)).translate((-13 + 2.0 * k, -1.0, ESP - 0.6))   # longe do pino
    return m


pecas = {
    "T1_redonda_8mm": redonda(8.0),
    "T5_redonda_6mm": marca(redonda(6.0), 0),          # menor ainda (botão rente: tem de caber dentro dos 11 mm)          # cabe dentro do botão (11 mm de largura)
    "T2_barra_30x10mm": marca(barra(30.0, 10.0), 2),   # tolera ~±10 mm para frente/trás
    "T3_barra_50x10mm": marca(barra(50.0, 10.0), 3),   # tolera ~±20 mm para frente/trás
    "T4_barra_50x6mm": marca(barra(50.0, 6.0), 4),     # mais fina na vertical
}
pos = {"T5_redonda_6mm": (40, 90), "T1_redonda_8mm": (40, 40), "T2_barra_30x10mm": (100, 40), "T3_barra_50x10mm": (128, 90), "T4_barra_50x6mm": (128, 130)}
objs, itens = [], []
for i, (nome, m) in enumerate(pecas.items(), 1):
    me = m.to_mesh()
    t = trimesh.Trimesh(np.asarray(me.vert_properties)[:, :3], np.asarray(me.tri_verts), process=True)
    assert t.is_watertight, nome
    t.apply_translation((pos[nome][0], pos[nome][1], -t.bounds[0][2]))
    t.export(f"{OUT}/{nome}.stl")
    v = "".join(f'<vertex x="{x:.4f}" y="{y:.4f}" z="{z:.4f}"/>' for x, y, z in t.vertices)
    tr = "".join(f'<triangle v1="{a}" v2="{b}" v3="{c}"/>' for a, b, c in t.faces)
    objs.append(f'<object id="{i}" name="{nome}" type="model"><mesh><vertices>{v}</vertices><triangles>{tr}</triangles></mesh></object>')
    itens.append(f'<item objectid="{i}"/>')
    print(nome, (t.bounds[1] - t.bounds[0]).round(1), "volume cm3", round(t.volume / 1000, 2))
modelo = ('<?xml version="1.0" encoding="UTF-8"?>\n<model unit="millimeter" xml:lang="en-US" '
          'xmlns="http://schemas.microsoft.com/3dmanufacturing/core/2015/02">'
          f'<resources>{"".join(objs)}</resources><build>{"".join(itens)}</build></model>')
with zipfile.ZipFile(f"{OUT}/pontas_teste_A1_PETG.3mf", "w", zipfile.ZIP_DEFLATED) as z:
    z.writestr("[Content_Types].xml", '<?xml version="1.0" encoding="UTF-8"?>\n<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
               '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
               '<Default Extension="model" ContentType="application/vnd.ms-package.3dmanufacturing-3dmodel+xml"/></Types>')
    z.writestr("_rels/.rels", '<?xml version="1.0" encoding="UTF-8"?>\n<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
               '<Relationship Target="/3D/3dmodel.model" Id="rel0" Type="http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel"/></Relationships>')
    z.writestr("3D/3dmodel.model", modelo)
print("gravado pontas_teste_A1_PETG.3mf")
