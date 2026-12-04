"""Imagem de montagem do suporte de bancada (render MuJoCo + vista de lado + passo a passo).
Rodar no contêiner claude-cad-render:1 com /pecas = software/estacao_go2/pecas_teste, /stl = parte3 .../stl, /out = imagens."""
import math, os, sys
os.environ.setdefault("MUJOCO_GL", "egl")
import numpy as np, trimesh, mujoco
from manifold3d import Manifold as M
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle, FancyBboxPatch

sys.path.insert(0, "/pecas")
import gerar_suporte_bancada as G
import gerar_elevador_bancada as E

INK, VERDE, LARANJA, AZUL, VERM, CINZA = "#1f2430", "#1f8a4c", "#d9622b", "#2563eb", "#c0392b", "#6b7280"

# ------------------------------------------------------------------ peças na posição de montagem (mm)
CALCO = 2.0            # na imagem: horn de 8 mm + calço de 2 mm = pinhão na altura de projeto
H_HORN_REAL = G.H_HORN - CALCO
SERVO_Z0 = G.BASE_Z + CALCO
SERVO_Z1 = SERVO_Z0 + G.SERVO_H
ZB = SERVO_Z1 + H_HORN_REAL                    # face do pinhão do lado do horn
O_RACK = -70.0                                 # origem da cremalheira (base do nariz) em y

def tm(m):
    me = m.to_mesh()
    return trimesh.Trimesh(np.asarray(me.vert_properties)[:, :3], np.asarray(me.tri_verts), process=True)

def de_trimesh(t):
    return M(mesh=__import__("manifold3d").Mesh(vert_properties=np.asarray(t.vertices, np.float32), tri_verts=np.asarray(t.faces, np.uint32)))

suporte = G.suporte()
rack_t = trimesh.load("/stl/02_cremalheira_dedo.stl")
rack_t.apply_translation((0, O_RACK, G.Z_EIXO))
pin_t0 = trimesh.load("/stl/03_pinhao_m1.5_z32.stl")
pin_t0.apply_transform(trimesh.transformations.rotation_matrix(math.pi, (1, 0, 0)))   # face do horn para baixo
pin_t0.apply_translation((0, 0, ZB + 8.0))
rack_m = de_trimesh(rack_t)
melhor = None
for k in range(46):                            # acha o ângulo em que os dentes encaixam (passo de 0,25°)
    ang = k * 0.25
    p = pin_t0.copy()
    p.apply_transform(trimesh.transformations.rotation_matrix(math.radians(ang), (0, 0, 1)))
    p.apply_translation((G.PIN_X, 0, 0))
    v = (de_trimesh(p) ^ rack_m).volume()
    if melhor is None or v < melhor[0]:
        melhor = (v, ang, p)
print("ângulo do pinhão %.2f°, sobreposição %.3f mm3" % (melhor[1], melhor[0]))
pin_t = melhor[2]
servo_t = tm(G.caixa(G.BX1 - G.SERVO_W, G.BX1, -G.EIXO_DA_PONTA, G.SERVO_L - G.EIXO_DA_PONTA, SERVO_Z0, SERVO_Z1))
horn_t = tm(G.cil_z(G.PIN_X, 0, SERVO_Z1, ZB, 10.0))
calco_t = tm(G.caixa(G.BX1 - G.SERVO_W + 0.2, G.BX1 - 0.2, -G.EIXO_DA_PONTA + 0.2, G.SERVO_L - G.EIXO_DA_PONTA - 0.2, G.BASE_Z, SERVO_Z0))
ponta_t = tm(M.cylinder(6.0, 3.0).rotate((90, 0, 0)).translate((0, O_RACK - 12.0, G.Z_EIXO)))   # T5 Ø6 na frente do nariz
Y_BAT = -100.0                                  # face da bateria virada para a ponta
bat_t = tm(G.caixa(-60, 60, Y_BAT - 70, Y_BAT, 14, 104))
madeira_t = tm(G.caixa(-70, 70, Y_BAT - 80, Y_BAT + 5, 0, 14))
botao_t = tm(G.caixa(-5.5, 5.5, Y_BAT - 0.01, Y_BAT + 1.0, G.Z_EIXO - 8.7, G.Z_EIXO + 8.7))
leds_t = tm(sum([G.caixa(-12 + 7 * k, -9 + 7 * k, Y_BAT - 0.01, Y_BAT + 0.6, G.Z_EIXO - 16, G.Z_EIXO - 13) for k in range(1, 4)],
                G.caixa(-12, -9, Y_BAT - 0.01, Y_BAT + 0.6, G.Z_EIXO - 16, G.Z_EIXO - 13)))
cabo_t = tm(G.caixa(G.PIN_X - 3, G.PIN_X + 3, G.SERVO_L - G.EIXO_DA_PONTA, G.SERVO_L - G.EIXO_DA_PONTA + 30, SERVO_Z0 + 4, SERVO_Z0 + 6))

# ------------------------------------------------------------------ cena MuJoCo (em metros)
W, H = 1700, 1150
spec = mujoco.MjSpec()
spec.compiler.degree = False
g = spec.visual.global_; g.offwidth, g.offheight = W, H; g.fovy = 30
q = spec.visual.quality; q.shadowsize = 8192; q.offsamples = 8
hl = spec.visual.headlight; hl.ambient = [0.33, 0.33, 0.35]; hl.diffuse = [0.35, 0.35, 0.35]; hl.specular = [0.1, 0.1, 0.1]
spec.add_texture(name="sky", type=mujoco.mjtTexture.mjTEXTURE_SKYBOX, builtin=mujoco.mjtBuiltin.mjBUILTIN_GRADIENT,
                 rgb1=[0.98, 0.98, 0.99], rgb2=[0.9, 0.91, 0.93], width=512, height=3072)
spec.add_texture(name="floor", type=mujoco.mjtTexture.mjTEXTURE_2D, builtin=mujoco.mjtBuiltin.mjBUILTIN_CHECKER,
                 rgb1=[0.88, 0.87, 0.85], rgb2=[0.84, 0.83, 0.81], width=512, height=512)
fm = spec.add_material(name="floor"); fm.textures[mujoco.mjtTextureRole.mjTEXROLE_RGB] = "floor"; fm.texrepeat = [8, 8]
wb = spec.worldbody
wb.add_geom(type=mujoco.mjtGeom.mjGEOM_PLANE, size=[1, 1, 0.01], material="floor", contype=0, conaffinity=0)
for pos, d, diff in [((-0.5, -0.6, 0.9), (0.45, 0.5, -1), 0.5), ((0.6, -0.3, 0.7), (-0.6, 0.3, -1), 0.25), ((0, 0, 1.0), (0, 0, -1), 0.15)]:
    wb.add_light(pos=pos, dir=d, diffuse=[diff] * 3, specular=[0.15] * 3, castshadow=True)

def add(nome, t, rgba, spec_=0.3, dz=E.ALTURA):
    mh = spec.add_mesh(name=nome)
    mh.uservert = ((np.asarray(t.vertices, dtype=np.float64) + (0, 0, dz)) / 1000.0).ravel().tolist()
    mh.userface = np.asarray(t.faces, dtype=np.int32).ravel().tolist()
    mh.inertia = mujoco.mjtMeshInertia.mjMESH_INERTIA_SHELL
    mat = spec.add_material(name="m_" + nome, rgba=list(rgba)); mat.specular = spec_; mat.shininess = 0.4
    wb.add_geom(type=mujoco.mjtGeom.mjGEOM_MESH, meshname=nome, material="m_" + nome, contype=0, conaffinity=0)

add("suporte", tm(suporte), (0.55, 0.68, 0.86, 1))
add("calco", calco_t, (0.95, 0.85, 0.3, 1))
add("servo", servo_t, (0.13, 0.14, 0.16, 1), 0.5)
add("horn", horn_t, (0.75, 0.76, 0.78, 1), 0.8)
add("pinhao", pin_t, (0.94, 0.55, 0.22, 1))
add("rack", rack_t, (0.94, 0.55, 0.22, 1))
add("ponta", ponta_t, (0.18, 0.7, 0.32, 1))
add("cabo", cabo_t, (0.85, 0.2, 0.2, 1))

elev_t = trimesh.load("/pecas/E1_elevador_50mm_local.stl")
add("elevador", elev_t, (0.93, 0.93, 0.95, 1), 0.3, dz=0)
cab = []
for cx, cy in E.FUROS_SUPORTE:     # parafusos do suporte (cabeça panela Ø7) em cima da base do suporte
    cab.append(tm(G.cil_z(cx, cy, G.BASE_Z, G.BASE_Z + 2.6, 3.5)))
add("paraf_sup", trimesh.util.concatenate(cab), (0.85, 0.7, 0.2, 1), 0.9)
_, furos_aba = E.elevador()
cab = [tm(G.cil_z(x, y, E.ABA_ESP, E.ABA_ESP + 2.6, 3.5)) for x, y in furos_aba]
add("paraf_aba", trimesh.util.concatenate(cab), (0.85, 0.7, 0.2, 1), 0.9, dz=0)
model = spec.compile()
data = mujoco.MjData(model); mujoco.mj_forward(model, data)
CAM = dict(lookat=(0.016, -0.004, 0.060), dist=0.56, az=148.0, el=-30.0)

def projetar(pts):
    az, el = math.radians(CAM["az"]), math.radians(CAM["el"])
    fwd = np.array([math.cos(el) * math.cos(az), math.cos(el) * math.sin(az), math.sin(el)])
    pos = np.array(CAM["lookat"]) - CAM["dist"] * fwd
    right = np.cross(fwd, (0, 0, 1)); right /= np.linalg.norm(right); up = np.cross(right, fwd)
    f = (H / 2) / math.tan(math.radians(model.vis.global_.fovy) / 2)
    out = []
    for p in pts:
        v = np.array(p) / 1000.0 - pos  # pontos já em coordenadas do mundo (mm)
        out.append((W / 2 + f * (v @ right) / (v @ fwd), H / 2 - f * (v @ up) / (v @ fwd)))
    return out

r = mujoco.Renderer(model, H, W)
c = mujoco.MjvCamera(); c.lookat[:] = CAM["lookat"]; c.distance = CAM["dist"]; c.azimuth = CAM["az"]; c.elevation = CAM["el"]
r.update_scene(data, c); r.scene.flags[mujoco.mjtRndFlag.mjRND_SHADOW] = True
img = r.render()

# ------------------------------------------------------------------ figura
A = E.ALTURA
_, FA = E.elevador()
fig = plt.figure(figsize=(25, 14.5), dpi=90)
fig.text(0.012, 0.985, "Elevador de 50 mm para o suporte de bancada (oco, parafusado)", fontsize=27, fontweight="bold", color=INK, va="top")
fig.text(0.012, 0.952, "Arquivo: pecas_teste/elevador_bancada_A1_PETG.3mf (PETG, 0,20 mm, sem suporte de impressão, ~120 g). "
         "Eixo da cremalheira a %.1f mm do MDF (o botão medido está a 98 mm)." % (A + G.Z_EIXO), fontsize=13.5, color="#4b5563", va="top")
a = fig.add_axes([0.0, 0.03, 0.62, 0.90]); a.imshow(img); a.axis("off")
rot = [
    ((E.OX1 - 1, E.OY0 + 25, A + E.BORDA), "Borda de 4 mm: o suporte encaixa\ndentro e não escorrega", (1250, 380), INK),
    ((49, -55, A + G.BASE_Z + 2.6), "4 parafusos do suporte → torres\ndo elevador (furo-guia Ø2,8)", (1250, 560), "#a16207"),
    ((FA[3][0], FA[3][1], E.ABA_ESP + 2.6), "4 parafusos das abas → MDF", (1250, 760), "#a16207"),
    ((E.OX1 + 22, FA[2][1] - 12, E.ABA_ESP), "Abas só nas laterais: a frente\n(lado do robô) fica livre", (40, 900), INK),
    ((15, E.OY0, 25), "Elevador oco: 50 mm de altura,\nparedes de 2 mm e nervuras", (40, 640), INK),
    ((0, O_RACK - 15, A + G.Z_EIXO), "Ponta: %.0f mm acima do MDF" % (A + G.Z_EIXO), (40, 420), VERDE),
]
uv = projetar([p for p, *_ in rot])
for (p, txt, (lx, ly), cor), (u, v) in zip(rot, uv):
    a.annotate(txt, (u, v), (lx, ly), fontsize=12.5, color=cor, fontweight="bold", va="center",
               bbox=dict(boxstyle="round,pad=0.3", fc="white", ec=cor, lw=1.3),
               arrowprops=dict(arrowstyle="-|>", color=cor, lw=1.8, shrinkA=0, shrinkB=2))
if os.environ.get("DEBUG"):
    for k, (u, v) in enumerate(uv): a.plot(u, v, "ro", ms=10); a.text(u + 8, v, str(k), color="red", fontsize=16)
txt = ("PARAFUSO (o mesmo nos 8 furos)\n"
       "• Chipboard / aglomerado, cabeça PANELA, Phillips,\n"
       "   3,5 × 16 mm (zincado). 8 peças + umas de reserva.\n"
       "• Bit Phillips PH2 na parafusadeira, torque BAIXO\n"
       "   (embreagem nos primeiros números): em plástico,\n"
       "   aperto demais espana o furo.\n\n"
       "MONTAR\n"
       "1. Imprima o elevador (aberto para cima, como está no\n"
       "    arquivo). Sem suporte de impressão.\n"
       "2. Posicione no MDF ao lado do robô e marque os 4 furos\n"
       "    das abas. No MDF, faça um furo-guia de 2,5 mm (ou\n"
       "    parafuse devagar) e parafuse as 4 abas.\n"
       "3. Encaixe o suporte de bancada dentro da borda.\n"
       "4. Parafuse o suporte nas torres: os 2 furos do LADO DO\n"
       "    SERVO saem fácil com a parafusadeira; os 2 do LADO\n"
       "    DO CANAL ficam colados no bloco alto: use um bit longo\n"
       "    (extensor) ou chave manual. Só os 2 do lado do servo\n"
       "    já seguram (a borda trava o resto).\n\n"
       "ALTURA: com 50 mm o eixo fica a %.1f mm do MDF, ~%.0f mm\n"
       "acima do centro do botão medido (98 mm). A ponta Ø6 ainda\n"
       "cai dentro do botão (17 mm de altura). Se pegar na borda\n"
       "de cima, eu gero o elevador com 45 mm." % (A + G.Z_EIXO, A + G.Z_EIXO - 98))
fig.text(0.635, 0.90, txt, fontsize=12.6, color=INK, va="top", linespacing=1.42,
         bbox=dict(boxstyle="round,pad=0.6", fc="#f6f7f9", ec="#d1d5db"))
fig.savefig("/out/elevador_bancada_montagem.png", facecolor="white")
print("ok")
