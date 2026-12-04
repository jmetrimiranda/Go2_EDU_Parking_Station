"""Suporte de BANCADA do mecanismo (servo + pinhão + cremalheira), para testar o firmware antes da torre.

Segura o servo de pé (eixo para cima) e guia a cremalheira com a mesma distância entre centros da torre
(pinhão m1,5 z32, raio primitivo 24 mm). A frente fica livre: o "botão" do teste é o da própria bateria do Go2,
fora do robô, apoiada na frente do suporte (o manual da Unitree: fora do robô a bateria não liga; o toque curto só
mostra o nível). Régua gravada no topo da parede de trás e 3 calços (1, 2 e 4 mm) para acertar a altura do pinhão.

Rodar: python3 gerar_suporte_bancada.py <pasta_saida>
Gera S1..S4 (STL) e suporte_bancada_A1_PETG.3mf (tudo numa placa da Bambu Lab A1, já na posição de imprimir).

Coordenadas: x = atravessado, y = ao longo da cremalheira (frente = −y, lado do batente), z = para cima.
O eixo do pinhão fica em (PIN_X, 0); a face de cima da base em z = BASE_Z.
"""
import sys, zipfile
import numpy as np
import trimesh
from manifold3d import Manifold as M, CrossSection as CS, set_circular_segments

set_circular_segments(64)
OUT = sys.argv[1] if len(sys.argv) > 1 else "."

# ------------------------------------------------------------------ medidas (mm)
MOD, RP = 1.5, 24.0                          # pinhão m1,5 z32
RACK_HALF = 6.0                              # corpo da cremalheira 12 × 12
TIP_X = RACK_HALF + 2.25 * MOD               # ponta dos dentes da cremalheira (9,375)
PITCH_X = TIP_X - MOD                        # linha primitiva (7,875)
FOLGA_ENG = 0.2                              # folga extra entre centros (peças impressas engrenam sem travar)
PIN_X = PITCH_X + RP + FOLGA_ENG             # eixo do pinhão (32,075)
R_PINHAO = RP + MOD                          # raio externo (25,5)

SERVO_L, SERVO_W, SERVO_H = 45.43, 24.89, 34.86   # STS3215 medido pelo usuário
EIXO_DA_PONTA = 11.5                         # eixo a 11,5 mm da ponta do servo
H_HORN = 10.0                                # face do servo → face do pinhão do lado do horn: projeto no máximo
                                             # provável; horn mais baixo = calço embaixo do servo (1, 2, 4 mm)

BASE_Z = 4.0
ZB_PIN = BASE_Z + SERVO_H + H_HORN           # face de baixo do pinhão sem calço (46,86)
Z_EIXO = ZB_PIN + 4.0                        # meio do pinhão = eixo da cremalheira (50,86)
RB = Z_EIXO - RACK_HALF                      # cremalheira apoia aqui (44,86)

# canal da cremalheira
X_COSTAS = -RACK_HALF - 0.05                 # face interna da parede de trás (a cremalheira é empurrada contra ela)
X_FRENTE = TIP_X + 0.6                       # face interna das paredes do lado dos dentes
ESP_PAREDE = 3.0
Y_CANAL0, Y_CANAL1 = -55.0, 55.0
H_CANAL = 12.5                               # vão de 12,5 para a cremalheira de 12
Y_SEM_PAREDE = 20.0                          # sem parede do lado dos dentes em |y| < 20 (o pinhão passa ali)
Y_PONTE0 = 30.0                              # ponte por cima só no fim de trás (y 30..55)

# bolso do servo: encosta no lado de FORA (+x), que é para onde a força das engrenagens empurra
BX0 = PIN_X - SERVO_W / 2 - 0.6              # folga de 0,6 só do lado da cremalheira
BX1 = PIN_X + SERVO_W / 2
BY0 = -EIXO_DA_PONTA - 0.3
BY1 = SERVO_L - EIXO_DA_PONTA + 0.3
H_BOLSO = 26.0
VAO_CABO = 16.0                              # vão no meio das paredes das pontas (cabo e conectores)

# batente (o "botão" da bancada) e base
X_BASE0, X_BASE1, Y_BASE0, Y_BASE1 = -22.0, 54.0, -62.0, 55.0   # sem batente: a base acaba logo depois do canal


def caixa(x0, x1, y0, y1, z0, z1):
    return M.cube((x1 - x0, y1 - y0, z1 - z0)).translate((x0, y0, z0))


def cil_z(cx, cy, z0, z1, r):
    return M.cylinder(z1 - z0, r).translate((cx, cy, z0))


def suporte():
    s = caixa(X_BASE0, X_BASE1, Y_BASE0, Y_BASE1, 0, BASE_Z)
    # bloco que levanta a cremalheira + parede de trás + paredes do lado dos dentes + ponte no fim
    x0, x1 = X_COSTAS - ESP_PAREDE, X_FRENTE + ESP_PAREDE
    s += caixa(x0, x1, Y_CANAL0, Y_CANAL1, BASE_Z - 0.01, RB)
    s += caixa(x0, X_COSTAS, Y_CANAL0, Y_CANAL1, RB - 0.01, RB + H_CANAL + 1.0)
    for ya, yb in ((Y_CANAL0, -Y_SEM_PAREDE), (Y_SEM_PAREDE, Y_CANAL1)):
        s += caixa(X_FRENTE, x1, ya, yb, RB - 0.01, RB + H_CANAL + 1.0)
    s += caixa(x0, x1, Y_PONTE0, Y_CANAL1, RB + H_CANAL, RB + H_CANAL + 2.5)
    # bolso do servo (a parede do lado da cremalheira vai até o bloco do canal: fica uma peça só)
    p = caixa(x1 - 0.01, BX1 + 5.0, BY0 - 5.0, BY1 + 5.0, BASE_Z - 0.01, BASE_Z + H_BOLSO)
    p -= caixa(BX0, BX1, BY0, BY1, BASE_Z, BASE_Z + H_BOLSO + 1)
    p -= caixa(PIN_X - VAO_CABO / 2, PIN_X + VAO_CABO / 2, BY0 - 6, BY1 + 6, BASE_Z, BASE_Z + H_BOLSO + 1)
    s += p
    # régua no topo da parede de trás (fica rente à cremalheira: marque um ponto nela com caneta e leia ao lado):
    # risco a cada 5 mm, mais largo a cada 10 mm; o "0" é a boca do canal (frente)
    for k in range(0, int(Y_PONTE0 - Y_CANAL0) - 4, 5):
        y = Y_CANAL0 + k
        meia = 0.6 if k % 10 == 0 else 0.3
        s -= caixa(x0 - 1, X_COSTAS + 1, y - meia, y + meia, RB + H_CANAL + 0.4, RB + H_CANAL + 2)
    # furos para parafusar numa tábua (opcional; também dá para usar sargento ou fita dupla face)
    for cx, cy in ((-16.0, 48.0), (49.0, 48.0), (-16.0, -55.0), (49.0, -55.0)):
        s -= cil_z(cx, cy, -1, BASE_Z + 1, 2.25)
    return s


def calco(t):
    return caixa(0, SERVO_L - 0.4, 0, SERVO_W - 0.4, 0, t)


def malha(m):
    me = m.to_mesh()
    t = trimesh.Trimesh(np.asarray(me.vert_properties)[:, :3], np.asarray(me.tri_verts), process=True)
    if not t.is_watertight:
        print('  aviso: arestas abertas', len(trimesh.grouping.group_rows(t.edges_sorted, require_count=1)))
    return t


def conferir(s):
    """O pinhão (girando) e a cremalheira (andando) não podem bater no suporte."""
    assert str(s.status()).endswith("NoError") and s.volume() > 40000, ("sólido inválido ou vazio", s.status(), s.volume())
    giro = cil_z(PIN_X, 0, ZB_PIN, ZB_PIN + 8, R_PINHAO + 0.3)
    horn = cil_z(PIN_X, 0, BASE_Z + SERVO_H, ZB_PIN, 10.5)
    anda = caixa(-RACK_HALF, TIP_X, Y_BASE0 - 50, Y_BASE1 + 50, RB + 0.01, RB + 2 * RACK_HALF)
    servo = caixa(BX1 - SERVO_W, BX1, -EIXO_DA_PONTA, SERVO_L - EIXO_DA_PONTA, BASE_Z + 0.01, BASE_Z + SERVO_H)
    for nome, v in (("pinhão", giro), ("horn", horn), ("servo", servo)):
        assert (s ^ v).volume() < 1e-6, nome
    # a cremalheira só pode tocar no batente (é para isso que ele existe): fora dele, nada no caminho
    assert (s ^ anda).volume() < 1e-6, "cremalheira"
    print("ok: pinhão, horn, servo e cremalheira livres; eixo da cremalheira a %.2f mm da mesa" % Z_EIXO)


if __name__ == "__main__":
    s = suporte()
    conferir(s)
    pecas = {"S1_suporte_bancada": s, "S2_calco_1mm": calco(1.0), "S3_calco_2mm": calco(2.0), "S4_calco_4mm": calco(4.0)}
    # posição na mesa da A1 (256 × 256): suporte deitado como está (base na mesa), calços ao lado
    pos = {"S1_suporte_bancada": (20, 30), "S2_calco_1mm": (110, 30), "S3_calco_2mm": (110, 90), "S4_calco_4mm": (110, 150)}
    objs, itens = [], []
    for i, (nome, m) in enumerate(pecas.items(), 1):
        t = malha(m)
        assert t.is_watertight, nome
        t.apply_translation((pos[nome][0] - t.bounds[0][0], pos[nome][1] - t.bounds[0][1], -t.bounds[0][2]))
        assert t.bounds[1][0] <= 256 and t.bounds[1][1] <= 256, (nome, t.bounds)
        t.export(f"{OUT}/{nome}.stl")
        v = "".join(f'<vertex x="{x:.4f}" y="{y:.4f}" z="{z:.4f}"/>' for x, y, z in t.vertices)
        tr = "".join(f'<triangle v1="{a}" v2="{b}" v3="{c}"/>' for a, b, c in t.faces)
        objs.append(f'<object id="{i}" name="{nome}" type="model"><mesh><vertices>{v}</vertices><triangles>{tr}</triangles></mesh></object>')
        itens.append(f'<item objectid="{i}"/>')
        print(nome, (t.bounds[1] - t.bounds[0]).round(1), "volume cm3", round(t.volume / 1000, 1))
    modelo = ('<?xml version="1.0" encoding="UTF-8"?>\n<model unit="millimeter" xml:lang="en-US" '
              'xmlns="http://schemas.microsoft.com/3dmanufacturing/core/2015/02">'
              f'<resources>{"".join(objs)}</resources><build>{"".join(itens)}</build></model>')
    with zipfile.ZipFile(f"{OUT}/suporte_bancada_A1_PETG.3mf", "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("[Content_Types].xml", '<?xml version="1.0" encoding="UTF-8"?>\n<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
                   '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
                   '<Default Extension="model" ContentType="application/vnd.ms-package.3dmanufacturing-3dmodel+xml"/></Types>')
        z.writestr("_rels/.rels", '<?xml version="1.0" encoding="UTF-8"?>\n<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
                   '<Relationship Target="/3D/3dmodel.model" Id="rel0" Type="http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel"/></Relationships>')
        z.writestr("3D/3dmodel.model", modelo)
    print("gravado suporte_bancada_A1_PETG.3mf")
