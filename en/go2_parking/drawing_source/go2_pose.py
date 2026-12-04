"""Poses the official Go2 (MuJoCo Menagerie, derived from the Unitree URDF) lying down and standing, and returns the posed meshes.

Adapted from ../../go2_power_station/cad_source/go2_pose.py. Used by drawings.py (silhouettes) and
renders.py (3D renders). Units: meters, z up, robot facing +x. The robot's center (midway between the hips) is at
x = y = 0 and the lowest point of the robot at z = 0.

Direct use (only prints the measurements):  python3 go2_pose.py <mujoco_menagerie>/unitree_go2/go2.xml
"""
import sys
import numpy as np
import mujoco
import trimesh

POSES = {
    # joint order per leg: hip, thigh, calf  (FL, FR, RL, RR)
    "lying": [0.0, 1.36, -2.65] * 4,      # StandDown (values from Unitree's go2_stand_example)
    "standing": [0.0, 0.67, -1.30] * 4,   # stand (same example)
}


def posed_meshes(xml):
    """{pose: (trimesh with face_colors, info)}; info has the hip positions, the x of the nose and tail, etc."""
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
            if m.geom_contype[g] != 0 or m.geom_conaffinity[g] != 0:  # visual geoms only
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
