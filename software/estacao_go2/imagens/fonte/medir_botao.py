import numpy as np, mujoco, matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.collections import PolyCollection
from matplotlib.patches import Circle, FancyArrowPatch

plt.rcParams.update({"font.family": "DejaVu Sans"})
INK, MUTED, VERDE, LAR, AZUL, VERM = "#1f2430", "#5b6170", "#1f8a4c", "#d9661f", "#2f6db5", "#c0392b"
m = mujoco.MjModel.from_xml_path("/m/go2.xml"); d = mujoco.MjData(m)
d.qpos[:] = 0; d.qpos[3] = 1.0; d.qpos[7:19] = [0.0, 1.36, -2.65] * 4   # deitado (StandDown)
mujoco.mj_forward(m, d)
tris, cols = [], []
for g in range(m.ngeom):
    if m.geom_type[g] != mujoco.mjtGeom.mjGEOM_MESH or m.geom_contype[g] or m.geom_conaffinity[g]:
        continue
    mid = m.geom_dataid[g]
    v = m.mesh_vert[m.mesh_vertadr[mid]:m.mesh_vertadr[mid] + m.mesh_vertnum[mid]]
    f = m.mesh_face[m.mesh_faceadr[mid]:m.mesh_faceadr[mid] + m.mesh_facenum[mid]]
    vw = v @ d.geom_xmat[g].reshape(3, 3).T + d.geom_xpos[g]
    tris.append(vw[f])
    matid = m.geom_matid[g]
    rgba = m.mat_rgba[matid] if matid >= 0 else m.geom_rgba[g]
    cols.append(np.repeat([rgba], len(f), axis=0))
T = np.concatenate(tris); C = np.concatenate(cols)
zmin = T[:, :, 2].min()
T[:, :, 2] -= zmin                        # chão em z = 0
base = d.xpos[mujoco.mj_name2id(m, mujoco.mjtObj.mjOBJ_BODY, "base")].copy()
base[2] -= zmin
XB, ZB, YF = -0.070, 0.125, 0.097        # botão suposto (fonte_cad/assemble.py)
HIP = 0.1934

def sombrear(Tp, normal_axis):
    n = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0])
    n /= np.linalg.norm(n, axis=1, keepdims=True) + 1e-12
    luz = np.clip(np.abs(n[:, normal_axis]) * 0.55 + 0.45, 0, 1)
    c = C[:, :3] * luz[:, None]
    return np.clip(c, 0, 1)

fig = plt.figure(figsize=(21, 12.5), dpi=100)
fig.text(0.015, 0.975, "Como medir o botão da bateria do Go2 (robô DEITADO)", fontsize=27, fontweight="bold", color=INK, va="top")
fig.text(0.015, 0.935, "Os números em cinza são o que o projeto supõe (modelo 3D oficial). Meça no SEU robô e me mande os 4 valores + uma foto de lado com régua.",
         fontsize=14.5, color=MUTED, va="top")

# ---------------- vista de lado (observador do lado ESQUERDO do robô: a cabeça fica à esquerda) ----------------
a = fig.add_axes([0.01, 0.22, 0.62, 0.68]); a.set_aspect("equal"); a.axis("off")
a.set_title("1) De lado — você agachado ao lado ESQUERDO do robô", fontsize=15, fontweight="bold", color=INK, loc="left")
ordem = np.argsort(T[:, :, 1].mean(axis=1))              # do mais longe (y menor) para o mais perto (y maior)
P = np.stack([-T[ordem, :, 0], T[ordem, :, 2]], axis=2)  # x de tela = −x do robô
a.add_collection(PolyCollection(P, facecolors=sombrear(T, 1)[ordem], edgecolors="none", linewidths=0))
a.plot([-0.46, 0.46], [0, 0], color=INK, lw=3); a.text(0.44, -0.012, "chão (plano)", ha="right", va="top", fontsize=12, color=INK)
a.set_xlim(-0.48, 0.48); a.set_ylim(-0.09, 0.36)
for sx in (1, -1):   # motores de quadril/coxa visíveis do lado
    a.add_patch(Circle((-sx * HIP, base[2]), 0.016, fc="none", ec=AZUL, lw=2.5, zorder=5))
for xx, nome in ((-HIP, "motor da frente"), (HIP, "motor de trás")):
    a.annotate(nome, (xx, base[2] + 0.017), (xx, 0.225), ha="center", fontsize=11.5, color=AZUL, fontweight="bold",
               bbox=dict(boxstyle="round,pad=0.2", fc="white", ec=AZUL), arrowprops=dict(arrowstyle="-|>", color=AZUL, lw=1.5), zorder=9)
a.plot([0, 0], [0, 0.31], color=AZUL, lw=2, ls=(0, (6, 4)), zorder=6)
a.text(0, 0.315, "CENTRO do robô = meio entre os dois motores", ha="center", va="bottom", fontsize=12, color=AZUL, fontweight="bold")
a.annotate("", (-HIP, 0.27), (0, 0.27), arrowprops=dict(arrowstyle="<|-|>", color=AZUL, lw=1.5))
a.annotate("", (0, 0.27), (HIP, 0.27), arrowprops=dict(arrowstyle="<|-|>", color=AZUL, lw=1.5))
a.text(-HIP / 2, 0.275, "igual", ha="center", fontsize=11, color=AZUL); a.text(HIP / 2, 0.275, "igual", ha="center", fontsize=11, color=AZUL)
xb = -XB   # na tela
a.add_patch(Circle((xb, ZB), 0.011, fc=VERM, ec="white", lw=2, zorder=8))
a.annotate("BOTÃO da bateria", (xb + 0.01, ZB + 0.008), (0.285, 0.2), fontsize=13, color=VERM, fontweight="bold",
           arrowprops=dict(arrowstyle="-|>", color=VERM, lw=2), zorder=9)
# cota A: altura
a.annotate("", (xb + 0.055, 0), (xb + 0.055, ZB), arrowprops=dict(arrowstyle="<|-|>", color=VERDE, lw=2.5), zorder=9)
a.plot([xb + 0.012, xb + 0.07], [ZB, ZB], color=VERDE, lw=1.2, ls=":")
a.text(xb + 0.065, ZB / 2, "A = altura\nchão → centro\ndo botão\n(supõe 125 mm)", fontsize=12.5, color=VERDE, fontweight="bold", va="center",
       bbox=dict(boxstyle="round,pad=0.25", fc="white", ec=VERDE))
# cota B: horizontal centro → botão
a.annotate("", (0, -0.045), (xb, -0.045), arrowprops=dict(arrowstyle="<|-|>", color=LAR, lw=2.5))
a.plot([xb, xb], [-0.06, ZB - 0.012], color=LAR, lw=1.2, ls=":"); a.plot([0, 0], [-0.06, 0], color=LAR, lw=1.2, ls=":")
a.text(xb / 2, -0.055, "B = do centro até o botão, na horizontal (supõe 70 mm PARA TRÁS)", ha="center", va="top", fontsize=12.5,
       color=LAR, fontweight="bold", bbox=dict(boxstyle="round,pad=0.25", fc="white", ec=LAR))
a.text(-0.46, 0.33, "◀ FRENTE (cabeça)", fontsize=13, color=INK, fontweight="bold")
a.text(0.46, 0.33, "TRÁS ▶", fontsize=13, color=INK, fontweight="bold", ha="right")

# ---------------- vista de cima ----------------
b = fig.add_axes([0.64, 0.30, 0.35, 0.60]); b.set_aspect("equal"); b.axis("off")
b.set_title("2) De cima — de que LADO fica o botão", fontsize=15, fontweight="bold", color=INK, loc="left")
ordem = np.argsort(T[:, :, 2].mean(axis=1))
Q = np.stack([-T[ordem, :, 1], T[ordem, :, 0]], axis=2)  # cabeça para cima; esquerda do robô à esquerda da tela
b.add_collection(PolyCollection(Q, facecolors=sombrear(T, 2)[ordem], edgecolors="none", linewidths=0))
b.set_xlim(-0.30, 0.30); b.set_ylim(-0.48, 0.46)
b.add_patch(Circle((-YF, XB), 0.012, fc=VERM, ec="white", lw=2, zorder=8))
b.annotate("botão: lado ESQUERDO\n(supõe; confira)", (-YF - 0.01, XB), (-0.29, -0.24), fontsize=12, color=VERM, fontweight="bold",
           bbox=dict(boxstyle="round,pad=0.2", fc="white", ec=VERM), arrowprops=dict(arrowstyle="-|>", color=VERM, lw=2), zorder=9)
b.annotate("FRENTE", (0, 0.44), (0, 0.36), ha="center", fontsize=13, fontweight="bold", color=INK,
           arrowprops=dict(arrowstyle="-|>", color=INK, lw=2))
b.text(0, -0.40, "VOCÊ aqui, atrás do robô,\nolhando para a frente:\nESQUERDA = seu lado esquerdo", ha="center", va="top", fontsize=12, color=INK, fontweight="bold",
       bbox=dict(boxstyle="round,pad=0.25", fc="white", ec="#cccccc"))
b.text(-0.27, 0.40, "ESQ.", fontsize=13, color=MUTED, fontweight="bold"); b.text(0.27, 0.40, "DIR.", fontsize=13, color=MUTED, fontweight="bold", ha="right")

txt = ("COMO MEDIR (robô deitado pelo controle, no chão plano — ou desligado na posição de transporte)\n"
       "1. De que LADO fica o botão (olhando o robô por TRÁS)?   2. A = altura do chão até o CENTRO do botão: régua em pé, encostada no chão.\n"
       "3. B = ache os 2 motores redondos onde as pernas se prendem ao corpo, do mesmo lado; marque no chão (fita) o MEIO entre eles;\n"
       "     meça na horizontal desse meio até o centro do botão e diga se é para FRENTE ou para TRÁS.\n"
       "4. C = diâmetro do botão (paquímetro).   5. Foto de lado com a régua encostada, mostrando o botão e os dois motores.")
fig.text(0.015, 0.02, txt, fontsize=14, color=INK, va="bottom", linespacing=1.6, bbox=dict(boxstyle="round,pad=0.7", fc="#f6f7f9", ec="#cccccc"))
fig.savefig("/out/medir_botao_bateria.png", facecolor="white")
print("base z", round(float(base[2]), 3))
