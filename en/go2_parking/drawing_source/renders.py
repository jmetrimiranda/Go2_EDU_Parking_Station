"""3D renders of the parking spot (folder ../images): r1_empty_spot, r2_robot_parked, r3_robot_lying_down, r4_arriving.

Scene: MDF board, blue centerline tape, yellow X, staging-point X on the floor, post foot and tag plate (the STLs in
../part1_apriltag_build/stl), batten post, AprilTag and the official Go2 posed by go2_pose.py. The renderer
(MuJoCo + Pillow labels) was copied from ../../go2_power_station/cad_source/assemble.py.
The measurements come from drawings.py.

usage: MUJOCO_GL=egl python3 -I renders.py <mujoco_menagerie>/unitree_go2/go2.xml <tag36_11_00000.png> <output_folder>
(no GPU: MUJOCO_GL=osmesa)
"""
import math
import os
import shutil
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)  # go2_pose.py and drawings.py sit next to this file (works with -I)
import numpy as np
import trimesh
import mujoco
from PIL import Image, ImageDraw, ImageFont
from go2_pose import posed_meshes
import drawings as D

XML, TAG_PNG, OUT = sys.argv[1:4]
STL = os.path.join(HERE, "..", "part1_apriltag_build", "stl")
STL_FOOT, STL_PLATE = "post_foot.stl", "apriltag_plate.stl"

# ------------------------------------------------------------------ scene (meters, z up, origin at the X, floor level)
M = 0.001
PT = 0.018                                       # MDF thickness (15–18 mm)
X0, X1 = -D.X_FROM_BACK * M, D.X_FROM_FRONT * M  # back and front edges
XC = (X0 + X1) / 2                               # board center
XP, XF = D.X_P * M, D.X_FACE * M                 # post center, tag face
TAG_Z = PT + D.TAG_Z * M
XS = -D.STAGING * M                              # staging point (on the floor)

C = {"mdf": (0.80, 0.66, 0.50, 1), "print": (0.93, 0.42, 0.18, 1), "wood": (0.79, 0.65, 0.48, 1),
     "white": (0.95, 0.95, 0.93, 1), "blue": (0.11, 0.30, 0.85, 1), "yellow": (0.95, 0.76, 0.08, 1)}
ROBOT_RGBA = {(0, 0, 0): (0.06, 0.06, 0.07, 1), (171, 176, 197): (0.80, 0.82, 0.86, 1),
              (229, 242, 242): (0.92, 0.94, 0.95, 1), (255, 255, 255): (0.97, 0.97, 0.97, 1)}

TXT = {
    "tag": "AprilTag 36h11 ID 0",
    "post": f"Post {D.mm(D.POST_H)}",
    "foot": "Post foot",
    "x": "X = center of the spot",
    "mdf": f"MDF {D.n(D.BOARD_LEN)} × {D.n(D.BOARD_WID)} mm ({D.n(D.BOARD_LEN / 10)} × {D.n(D.BOARD_WID / 10)} cm)",
    "line": "Centerline (tape)",
    "staging": "Staging point (on the floor)",
    "standing": "Go2 standing over the X",
    "lying": "Go2 lying down over the X",
    "r1": "The spot: MDF, centerline, X and post with the tag",
    "r2": "Robot parked standing, facing the tag",
    "r3": "After parking, the robot lies down",
    "r4": "Arriving: staging point → X",
}
FILES = {"r1": "r1_empty_spot.png", "r2": "r2_robot_parked.png", "r3": "r3_robot_lying_down.png", "r4": "r4_arriving.png"}


def box(ext, center, ang=0.0):
    b = trimesh.creation.box(extents=ext)
    b.apply_transform(trimesh.transformations.rotation_matrix(ang, (0, 0, 1)))
    b.apply_translation(center)
    return b


def tape_x(center, z, length=0.10):
    return [box((length, 0.019, 0.0008), (center, 0, z), a) for a in (math.pi / 4, -math.pi / 4)]


static = [("mdf", box((X1 - X0, D.BOARD_WID * M, PT), (XC, 0, PT / 2)), "mdf"),
          ("line", box((X1 - X0, 0.008, 0.0008), (XC, 0, PT + 0.0004)), "blue")]
static += [(f"x_{k}", t, "yellow") for k, t in enumerate(tape_x(0.0, PT + 0.0006))]
static += [(f"staging_{k}", t, "yellow") for k, t in enumerate(tape_x(XS, 0.0005, 0.14))]
foot = trimesh.load(os.path.join(STL, STL_FOOT))
foot.apply_scale(M)
foot.apply_translation((XP, 0, PT))
static.append(("foot", foot, "print"))
static.append(("post", box((D.POST_SIDE * M, D.POST_SIDE * M, D.POST_H * M), (XP, 0, PT + 0.003 + D.POST_H * M / 2)), "wood"))
plate = trimesh.load(os.path.join(STL, STL_PLATE))   # printed face down: face at z = 0, clip towards +z
plate.apply_scale(M)
R = np.eye(4)
R[:3, :3] = np.column_stack([(0, 1, 0), (0, 0, 1), (1, 0, 0)])  # STL x -> y, y -> z, z (thickness) -> x
plate.apply_transform(R)
plate.apply_translation((XF, 0, TAG_Z))
static.append(("plate", plate, "white"))

S = D.PAPER * M / 2
xq = XF - 0.0006
quad = trimesh.Trimesh(vertices=[[xq, S, TAG_Z - S], [xq, -S, TAG_Z - S], [xq, -S, TAG_Z + S], [xq, S, TAG_Z + S]],
                       faces=[[0, 1, 2], [0, 2, 3]], process=False)
TMP = tempfile.mkdtemp()
TAG_TEX = os.path.join(TMP, "apriltag36h11_id0.png")
Image.open(TAG_PNG).convert("RGB").resize((720, 720), Image.NEAREST).save(TAG_TEX)


def robot_groups(mesh, offset):
    m = mesh.copy()
    m.apply_translation(offset)
    fc = m.visual.face_colors
    out = []
    for col in np.unique(fc, axis=0):
        idx = np.where((fc == col).all(1))[0]
        out.append((tuple(int(c) for c in col), m.submesh([idx], append=True)))
    return out


ROBOT = {k: v[0] for k, v in posed_meshes(XML).items()}


# ------------------------------------------------------------------ renderer (from the power station's assemble.py)
def build_model(robot=None):
    spec = mujoco.MjSpec()
    spec.compiler.degree = False
    g = spec.visual.global_
    g.offwidth, g.offheight = 1800, 1200
    g.fovy = 38
    q = spec.visual.quality
    q.shadowsize = 8192
    q.offsamples = 8
    hl = spec.visual.headlight
    hl.ambient = [0.30, 0.30, 0.32]
    hl.diffuse = [0.32, 0.32, 0.32]
    hl.specular = [0.1, 0.1, 0.1]
    spec.visual.rgba.haze = [0.93, 0.94, 0.96, 1]
    spec.add_texture(name="sky", type=mujoco.mjtTexture.mjTEXTURE_SKYBOX, builtin=mujoco.mjtBuiltin.mjBUILTIN_GRADIENT,
                     rgb1=[0.97, 0.97, 0.98], rgb2=[0.86, 0.88, 0.91], width=512, height=3072)
    spec.add_texture(name="floor", type=mujoco.mjtTexture.mjTEXTURE_2D, builtin=mujoco.mjtBuiltin.mjBUILTIN_CHECKER,
                     rgb1=[0.86, 0.86, 0.85], rgb2=[0.82, 0.82, 0.81], width=512, height=512)
    fm = spec.add_material(name="floor")
    fm.textures[mujoco.mjtTextureRole.mjTEXROLE_RGB] = "floor"
    fm.texrepeat = [6, 6]
    fm.reflectance = 0.0   # no reflection: the robot off the board showed up mirrored on the floor
    spec.add_texture(name="tag", type=mujoco.mjtTexture.mjTEXTURE_2D, file=TAG_TEX)
    tm = spec.add_material(name="tag")
    tm.textures[mujoco.mjtTextureRole.mjTEXROLE_RGB] = "tag"
    wb = spec.worldbody
    wb.add_geom(type=mujoco.mjtGeom.mjGEOM_PLANE, pos=[XC, 0, 0], size=[4, 4, 0.1], material="floor", contype=0, conaffinity=0)
    for pos, d, diff in [((-1.2, 1.4, 2.6), (0.4, -0.45, -1), 0.45), ((1.5, -1.0, 2.0), (-0.6, 0.4, -1), 0.22),
                         ((0.0, 0.0, 3.0), (0, 0, -1), 0.12)]:
        wb.add_light(pos=(pos[0] + XC, pos[1], pos[2]), dir=d, diffuse=[diff] * 3, specular=[0.15] * 3, castshadow=True)

    def add(name, mesh, rgba, texcoord=None, material=None, spec_=0.3, shin=0.4):
        mh = spec.add_mesh(name=name)
        mh.uservert = np.asarray(mesh.vertices, dtype=np.float64).ravel().tolist()
        mh.userface = np.asarray(mesh.faces, dtype=np.int32).ravel().tolist()
        if texcoord is not None:
            mh.usertexcoord = np.asarray(texcoord, dtype=np.float64).ravel().tolist()
        mh.inertia = mujoco.mjtMeshInertia.mjMESH_INERTIA_SHELL
        if material is None:
            mat = spec.add_material(name="m_" + name, rgba=list(rgba))
            mat.specular = spec_
            mat.shininess = shin
            material = "m_" + name
        wb.add_geom(type=mujoco.mjtGeom.mjGEOM_MESH, meshname=name, material=material, contype=0, conaffinity=0)

    for n, mesh, ck in static:
        add(n, mesh, C[ck], spec_=0.25)
    # in MuJoCo the texture v grows downwards: without flipping it, the tag would come out mirrored
    add("tag", quad, (1, 1, 1, 1), texcoord=[[0, 1], [1, 1], [1, 0], [0, 0]], material="tag")
    if robot:
        pose, offset = robot
        for col, sub in robot_groups(ROBOT[pose], offset):
            add(f"go2_{col[0]}_{col[1]}", sub, ROBOT_RGBA.get(col[:3], (0.8, 0.8, 0.8, 1)), spec_=0.5, shin=0.6)
    return spec.compile()


def cam_project(cam, W, H, fovy, pts):
    az, el = math.radians(cam["az"]), math.radians(cam["el"])
    fwd = np.array([math.cos(el) * math.cos(az), math.cos(el) * math.sin(az), math.sin(el)])
    pos = np.array(cam["lookat"]) - cam["dist"] * fwd
    right = np.cross(fwd, (0, 0, 1))
    right /= np.linalg.norm(right)
    up = np.cross(right, fwd)
    f = (H / 2) / math.tan(math.radians(fovy) / 2)
    out = []
    for p in pts:
        v = np.array(p) - pos
        x, y, z = v @ right, v @ up, v @ fwd
        out.append((W / 2 + f * x / z, H / 2 - f * y / z))
    return out


try:
    FONT = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 26)
    FONT_B = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 34)
except OSError:
    FONT = FONT_B = ImageFont.load_default()


def draw_labels(d, W, H, pts, labels):
    """labels go to left/right columns, sorted by anchor height, no overlaps."""
    items = []
    for (anchor, text, side), (u, v) in zip(labels, pts):
        bb = d.textbbox((0, 0), text, font=FONT)
        tw, th = bb[2] - bb[0], bb[3] - bb[1]
        side = side or ("L" if u < W / 2 else "R")
        items.append(dict(u=u, v=v, text=text, tw=tw, th=th, side=side))
    for side in ("L", "R"):
        col = sorted([it for it in items if it["side"] == side], key=lambda it: it["v"])
        y = 120
        for it in col:
            it["by"] = max(y, min(it["v"] - it["th"] / 2 - 8, H - 70))
            y = it["by"] + it["th"] + 16 + 18
        over = (col[-1]["by"] + col[-1]["th"] + 16 - (H - 30)) if col else 0
        if over > 0:
            for it in col:
                it["by"] -= over
    for it in items:
        bw, bh = it["tw"] + 24, it["th"] + 18
        bx = 36 if it["side"] == "L" else W - 36 - bw
        ex = bx + bw if it["side"] == "L" else bx
        ey = it["by"] + bh / 2
        mx = ex + (40 if it["side"] == "L" else -40)
        d.line([(ex, ey), (mx, ey), (it["u"], it["v"])], fill=(30, 30, 35), width=3, joint="curve")
        d.ellipse([it["u"] - 7, it["v"] - 7, it["u"] + 7, it["v"] + 7], fill=(240, 110, 40), outline=(30, 30, 35), width=2)
        d.rounded_rectangle([bx, it["by"], bx + bw, it["by"] + bh], radius=8, fill=(255, 255, 255), outline=(30, 30, 35), width=2)
        d.text((bx + 12, it["by"] + 6), it["text"], font=FONT, fill=(25, 25, 30))


def render(key, robot, cam, labels=(), W=1800, H=1200):
    model = build_model(robot)
    data = mujoco.MjData(model)
    mujoco.mj_forward(model, data)
    r = mujoco.Renderer(model, H, W)
    c = mujoco.MjvCamera()
    c.lookat[:] = cam["lookat"]
    c.distance = cam["dist"]
    c.azimuth = cam["az"]
    c.elevation = cam["el"]
    r.update_scene(data, c)
    r.scene.flags[mujoco.mjtRndFlag.mjRND_SHADOW] = True
    img = Image.fromarray(r.render())
    d = ImageDraw.Draw(img)
    if labels:
        pts = cam_project(cam, W, H, model.vis.global_.fovy, [lb[0] for lb in labels])
        draw_labels(d, W, H, pts, labels)
    title = TXT[key]
    bb = d.textbbox((0, 0), title, font=FONT_B)
    d.rounded_rectangle([30, 26, 30 + bb[2] + 30, 26 + bb[3] + 24], radius=10, fill=(25, 27, 32))
    d.text((45, 34), title, font=FONT_B, fill=(255, 255, 255))
    path = os.path.join(OUT, FILES[key])
    img.save(path)
    del r
    print("ok", FILES[key])


# ------------------------------------------------------------------ labels and cameras
LB = {
    "tag": ((XF - 0.002, 0.03, TAG_Z + 0.03), TXT["tag"], None),
    "post": ((XP - 0.010, 0.0, PT + 0.13), TXT["post"], None),
    "foot": ((XP - 0.040, 0.0, PT + 0.008), TXT["foot"], None),
    "x": ((0.0, 0.0, PT), TXT["x"], "L"),
    "mdf": ((XC - 0.05, -0.30, PT), TXT["mdf"], None),
    "line": ((X0 + 0.30, 0.0, PT), TXT["line"], None),
    "staging": ((XS, 0.0, 0.0), TXT["staging"], None),
    "standing": ((0.0, 0.10, PT + 0.30), TXT["standing"], None),
    "lying": ((0.02, 0.10, PT + 0.15), TXT["lying"], None),
}


def cam(lookat, dist, az, el):
    return {"lookat": lookat, "dist": dist, "az": az, "el": el}


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    render("r1", None, cam((XC - 0.30, -0.06, 0.05), 3.30, -38.1, -31.9),
           [LB["tag"], LB["post"], LB["foot"], LB["x"], LB["mdf"], LB["line"], LB["staging"]])
    render("r2", ("standing", (0, 0, PT)), cam((0.436, -0.274, 0.01), 2.90, -35.1, -20.1),
           [LB["tag"], LB["post"], LB["standing"], LB["line"]])
    render("r3", ("lying", (0, 0, PT)), cam((0.319, -0.177, 0.027), 2.43, -40.5, -24.3),
           [LB["tag"], LB["post"], LB["lying"]])
    render("r4", ("standing", (XS, 0, 0)), cam((-0.10, -0.50, 0.0), 4.15, -61.0, -23.6),
           [LB["tag"], LB["x"], LB["staging"]])
    shutil.rmtree(TMP, ignore_errors=True)
