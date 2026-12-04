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

def add(nome, t, rgba, spec_=0.3):
    mh = spec.add_mesh(name=nome)
    mh.uservert = (np.asarray(t.vertices, dtype=np.float64) / 1000.0).ravel().tolist()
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
add("bateria", bat_t, (0.32, 0.33, 0.36, 1), 0.4)
add("madeira", madeira_t, (0.72, 0.55, 0.36, 1))
add("botao", botao_t, (0.1, 0.1, 0.11, 1), 0.6)
add("leds", leds_t, (0.3, 0.9, 0.4, 1), 0.6)
model = spec.compile()
data = mujoco.MjData(model); mujoco.mj_forward(model, data)
CAM = dict(lookat=(0.0, -0.050, 0.040), dist=0.52, az=212.0, el=-27.0)

def projetar(pts):
    az, el = math.radians(CAM["az"]), math.radians(CAM["el"])
    fwd = np.array([math.cos(el) * math.cos(az), math.cos(el) * math.sin(az), math.sin(el)])
    pos = np.array(CAM["lookat"]) - CAM["dist"] * fwd
    right = np.cross(fwd, (0, 0, 1)); right /= np.linalg.norm(right); up = np.cross(right, fwd)
    f = (H / 2) / math.tan(math.radians(model.vis.global_.fovy) / 2)
    out = []
    for p in pts:
        v = np.array(p) / 1000.0 - pos
        out.append((W / 2 + f * (v @ right) / (v @ fwd), H / 2 - f * (v @ up) / (v @ fwd)))
    return out

r = mujoco.Renderer(model, H, W)
c = mujoco.MjvCamera(); c.lookat[:] = CAM["lookat"]; c.distance = CAM["dist"]; c.azimuth = CAM["az"]; c.elevation = CAM["el"]
r.update_scene(data, c); r.scene.flags[mujoco.mjtRndFlag.mjRND_SHADOW] = True
img = r.render()

# ------------------------------------------------------------------ figura
fig = plt.figure(figsize=(25, 15.2), dpi=90)
fig.text(0.012, 0.985, "Suporte de bancada: testar o mecanismo no botão da bateria fora do robô", fontsize=27,
         fontweight="bold", color=INK, va="top")
fig.text(0.012, 0.953, "Segura a cremalheira engrenada no pinhão (não cai mais). Arquivo: pecas_teste/suporte_bancada_A1_PETG.3mf "
         "(PETG, 0,20 mm, 15% de preenchimento, sem suporte, ~50 g). Manual oficial: fora do robô a bateria NÃO liga.",
         fontsize=13.5, color="#4b5563", va="top")
a = fig.add_axes([0.0, 0.03, 0.62, 0.90]); a.imshow(img); a.axis("off")
rot = [  # (ponto 3D em mm, texto, posição do rótulo em px, cor)
    ((G.BX1, 12, SERVO_Z1 - 3), "Servo de pé, eixo para CIMA\ne para a FRENTE (lado da bateria)", (1290, 730), INK),
    ((G.PIN_X + 18, -12, ZB + 8), "Pinhão já parafusado no horn", (1290, 330), LARANJA),
    ((1.5, 45, G.RB + G.H_CANAL + 2.5), "Ponte: não deixa a cremalheira\nlevantar (ela passa por baixo)", (1290, 470), INK),
    ((G.X_COSTAS - 1.5, -30, G.RB + G.H_CANAL + 1), "Régua no topo da parede de trás (risco a cada\n5 mm): marque um ponto na cremalheira e leia", (560, 70), INK),
    ((G.TIP_X, -64, G.Z_EIXO), "Cremalheira: dentes virados\npara o servo", (40, 600), LARANJA),
    ((0, O_RACK - 15, G.Z_EIXO), "Ponta (T5 ou T1)", (40, 470), VERDE),
    ((0, Y_BAT, G.Z_EIXO + 8), "Botão da bateria na altura do\neixo: 52,9 mm acima da mesa", (40, 330), INK),
    ((-40, Y_BAT - 35, 104), "Bateria FORA do robô\n(desenho genérico)", (40, 130), INK),
    ((45, Y_BAT + 3, 14), "Apoio de madeira, livros, papelão:\nNUNCA metal embaixo da bateria", (40, 1050), "#92400e"),
    ((G.PIN_X, G.BY1 - 1.5, G.BASE_Z + 1), "Calço embaixo do servo\n(se precisar: 1, 2 ou 4 mm)", (700, 1060), "#a16207"),
    ((G.PIN_X, G.SERVO_L - G.EIXO_DA_PONTA + 22, SERVO_Z0 + 5), "Cabo sai pelo vão de trás", (1290, 1050), VERM),
]
uv = projetar([p for p, *_ in rot])
if os.environ.get('DEBUG'):
    for k, (u, v) in enumerate(uv): a.plot(u, v, 'ro', ms=10); a.text(u + 8, v, str(k), color='red', fontsize=16, fontweight='bold')
for (p, txt, (lx, ly), cor), (u, v) in zip(rot, uv):
    a.annotate(txt, (u, v), (lx, ly), fontsize=12.5, color=cor, fontweight="bold", va="center",
               bbox=dict(boxstyle="round,pad=0.3", fc="white", ec=cor, lw=1.3),
               arrowprops=dict(arrowstyle="-|>", color=cor, lw=1.8, shrinkA=0, shrinkB=2))

# vista de lado: altura do pinhão x altura da cremalheira
b = fig.add_axes([0.635, 0.6, 0.355, 0.32]); b.set_aspect("equal"); b.axis("off")
b.set_title("Olhe DE LADO: o pinhão tem de ficar no meio da altura da cremalheira", fontsize=14.5, fontweight="bold", color=INK, loc="left")
b.set_xlim(-82, 70); b.set_ylim(-4, 66)
b.add_patch(Rectangle((-22, -4), 92, 4, fc="#c7d2e0", ec=CINZA))
b.add_patch(Rectangle((20, 0), 28, CALCO, fc="#f2d75c", ec="#a16207"))
b.add_patch(Rectangle((20, CALCO), 28, G.SERVO_H, fc="#25272b", ec=INK))
b.text(34, CALCO + 15, "servo", color="white", ha="center", fontsize=12, fontweight="bold")
b.add_patch(Rectangle((24, CALCO + G.SERVO_H), 20, H_HORN_REAL, fc="#c0c3c8", ec=CINZA))
b.text(46, CALCO + G.SERVO_H + H_HORN_REAL / 2, "horn", va="center", fontsize=11, color=CINZA)
zp = CALCO + G.SERVO_H + H_HORN_REAL - G.BASE_Z + G.BASE_Z  # base no zero do desenho
b.add_patch(Rectangle((8.5, zp), 51, 8, fc="#f0a35e", ec=LARANJA, lw=1.5))
b.text(34, zp + 4, "pinhão (8 mm)", ha="center", va="center", fontsize=11, fontweight="bold", color="#7c2d12")
rb = G.RB - G.BASE_Z
b.add_patch(Rectangle((-14, rb), 22.5, 12, fc="none", ec=LARANJA, lw=2.5, ls="--"))
b.add_patch(Rectangle((-17, 0), 25.5, rb, fc="#8fb0dc", ec=CINZA)); b.add_patch(Rectangle((-17, rb), 3, 13, fc="#8fb0dc", ec=CINZA))
b.text(-4, rb / 2, "suporte", ha="center", va="center", fontsize=11, color="#1e3a5f")
b.text(-16, rb + 13.5, "cremalheira (12 mm)", fontsize=11, fontweight="bold", color=LARANJA)
b.plot([-30, 62], [rb + 6, rb + 6], color=VERDE, lw=1.5, ls=":")
b.text(-38, rb + 6, "meio", va="center", fontsize=11, color=VERDE, fontweight="bold")
b.text(-81, 24, "Pinhão BAIXO (o meio dele\nabaixo do meio da cremalheira)?\n→ tire o servo e ponha calço\n    embaixo: 1, 2 ou 4 mm\n    (pode somar: 3, 5, 6, 7).\n"
       "Até 2 mm fora do meio\nainda funciona.", fontsize=11.5, color=INK, va="center")

txt = ("MONTAR (página http://estacao-go2.local)\n"
       "1. Prenda o suporte na mesa (sargento, fita dupla face ou parafusos).\n"
       "2. Servo no bolso, eixo para a FRENTE, cabo pelo vão de trás. Sem cremalheira.\n"
       "3. Sentido: Posicionar 400 e Jog +20. O lado do pinhão virado para o canal\n"
       "    andou para a frente? Certo. Para trás? 'Testar sentido' → '… recuou',\n"
       "    depois Posicionar 3700 e 'Posição atual = recolhido'.\n"
       "4. Posicionar 400 (ou 3700, se inverteu): o pinhão fica firme.\n"
       "5. Tire o servo do bolso SEM girar o pinhão. Passe a cremalheira (dentes para\n"
       "    o servo) por baixo da ponte, ponta uns 3 cm para fora da boca do canal.\n"
       "6. Desça o servo; se os dentes não encaixarem, mexa a cremalheira 1–2 mm.\n"
       "7. Olhe de lado (desenho acima) e acerte a altura com calço.\n\n"
       "BATERIA (manual Unitree)\n"
       "• Desligada e fora do robô; sobre madeira/papelão (nunca metal); nada de\n"
       "   metal perto do conector (parafusos, fios, ferramentas).\n"
       "• Botão de frente para a ponta, a ~3–4 cm dela, centro a 52,9 mm da mesa.\n\n"
       "TESTAR\n"
       "a) Jog +20 / −20: o ponto marcado anda 20 mm na régua e volta.\n"
       "b) Encostar: para ao tocar no botão → os LEDs acendem (nível) e recolhe.\n"
       "c) Calibrar contato: 3 encostadas, a menos de 2 mm uma da outra.\n"
       "d) Liga / desliga: toque curto + longo. Fora do robô a bateria não liga\n"
       "    (só mostra o nível). Confira: termina recolhido, tensão mín. ≥ 10,5 V.\n"
       "PARAR solta o torque a qualquer momento. Dedos longe do pinhão.")
fig.text(0.637, 0.565, txt, fontsize=12.2, color=INK, va="top", linespacing=1.42,
         bbox=dict(boxstyle="round,pad=0.6", fc="#f6f7f9", ec="#d1d5db"))
fig.savefig("/out/suporte_bancada_montagem.png", facecolor="white")
print("ok")
