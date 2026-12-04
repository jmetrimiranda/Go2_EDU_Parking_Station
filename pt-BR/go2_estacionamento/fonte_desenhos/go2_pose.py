"""Põe o Go2 oficial (MuJoCo Menagerie, derivado do URDF da Unitree) deitado e em pé e devolve as malhas posadas.

Adaptado de ../../estacao_go2/fonte_cad/go2_pose.py. Usado por desenhos.py (silhuetas) e renders.py (renders 3D).
Unidades: metros, z para cima, robô olhando para +x. O centro do robô (meio entre os quadris) fica em x = y = 0
e o ponto mais baixo do robô em z = 0.

Uso direto (só imprime as medidas):  python3 go2_pose.py <mujoco_menagerie>/unitree_go2/go2.xml
"""
import sys
import numpy as np
import mujoco
import trimesh

POSES = {
    # ordem das juntas por perna: hip, thigh, calf  (FL, FR, RL, RR)
    "deitado": [0.0, 1.36, -2.65] * 4,   # StandDown (valores do go2_stand_example da Unitree)
    "em_pe": [0.0, 0.67, -1.30] * 4,     # em pé (mesmo exemplo)
}


def posed_meshes(xml):
    """{pose: (trimesh com face_colors, info)}; info tem a posição dos quadris, o x do nariz e da cauda etc."""
    m = mujoco.MjModel.from_xml_path(xml)
    d = mujoco.MjData(m)
    out = {}
    for name, q in POSES.items():
        d.qpos[:] = 0
        d.qpos[3] = 1.0
        d.qpos[7:19] = q
        mujoco.mj_forward(m, d)
        parts = []
        for g in range(m.ngeom):
            if m.geom_type[g] != mujoco.mjtGeom.mjGEOM_MESH:
                continue
            if m.geom_contype[g] != 0 or m.geom_conaffinity[g] != 0:  # só as geometrias visuais
                continue
            mid = m.geom_dataid[g]
            va, vn = m.mesh_vertadr[mid], m.mesh_vertnum[mid]
            fa, fn = m.mesh_faceadr[mid], m.mesh_facenum[mid]
            v = m.mesh_vert[va:va + vn].copy()
            f = m.mesh_face[fa:fa + fn].copy()
            R = d.geom_xmat[g].reshape(3, 3)
            vw = v @ R.T + d.geom_xpos[g]
            matid = m.geom_matid[g]
            rgba = m.mat_rgba[matid] if matid >= 0 else m.geom_rgba[g]
            tm = trimesh.Trimesh(vw, f, process=False)
            tm.visual.face_colors = (np.array(rgba) * 255).astype(np.uint8)
            parts.append(tm)
        allm = trimesh.util.concatenate(parts)
        zmin = allm.bounds[0][2]
        allm.apply_translation([0, 0, -zmin])
        hip = d.xpos[mujoco.mj_name2id(m, mujoco.mjtObj.mjOBJ_BODY, "FL_hip")]
        rhip = d.xpos[mujoco.mj_name2id(m, mujoco.mjtObj.mjOBJ_BODY, "RL_hip")]
        info = {"hip_x": float(hip[0]), "rear_hip_x": float(rhip[0]), "hip_z": float(hip[2] - zmin),
                "nose_x": float(allm.bounds[1][0]), "tail_x": float(allm.bounds[0][0]),
                "height": float(allm.bounds[1][2]), "half_width": float(max(-allm.bounds[0][1], allm.bounds[1][1]))}
        out[name] = (allm, info)
    return out


if __name__ == "__main__":
    for k, (mesh, info) in posed_meshes(sys.argv[1]).items():
        print(k, len(mesh.faces), {a: round(b, 4) for a, b in info.items()})
