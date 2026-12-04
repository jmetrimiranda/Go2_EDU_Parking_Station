"""Dimensioned drawings of the parking spot (folder ../images).

Generates the drawings that depend on the geometry of the spot:
  d0_top_overview.png, d2_spot_center.png, d3_post_position.png, d6_plate_on_post.png
The gray silhouettes are the official Go2 (MuJoCo Menagerie) lying down, posed by go2_pose.py.

usage: python3 -I drawings.py <mujoco_menagerie>/unitree_go2/go2.xml <output_folder>
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))  # go2_pose.py sits next to this file (works with -I)
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle, Circle
from matplotlib.collections import PolyCollection
from go2_pose import posed_meshes

# ------------------------------------------------------------------ geometry of the spot (mm)
BOARD_LEN, BOARD_WID = 1600, 840     # MDF board
X_FROM_BACK = 540                    # X (center of the spot) measured from the BACK edge
P_FROM_FRONT = 120                   # P (post center) measured from the FRONT edge
STAGING = 1100                       # staging point (on the floor), behind the X
FACE_BEFORE_P = 19                   # the tag face is 19 mm before the post center (5 mm plate + clip)
TAG_Z = 300                          # tag center above the top of the MDF
PLATE, PAPER, BLACK = 200, 180, 144  # plate, printed paper and black square of the tag
POST_H, POST_SIDE, FOOT_SIDE = 420, 20, 100
HIPS = 386                           # distance between the hip motors (step 2 text)

X_FROM_FRONT = BOARD_LEN - X_FROM_BACK           # 1060
X_P = X_FROM_FRONT - P_FROM_FRONT                # 940
X_FACE = X_P - FACE_BEFORE_P                     # 921

DEC = "."   # decimal separator


def n(v):
    s = f"{v:.1f}".rstrip("0").rstrip(".")
    return s.replace(".", DEC)


def mm(v):
    return f"{n(v)} mm ({n(v / 10)} cm)"


# ------------------------------------------------------------------ text
TXT = {
    "back": "◀ BACK (robot enters here)",
    "front": "FRONT (tag side) ▶",
    "d0": ("Top overview", "The parking spot",
           "Measurements in mm (and cm). The front of the spot is the tag side; the robot enters from the opposite side, "
           "walking forwards."),
    "d0_x": "X = center of the spot (the robot's center stops here)",
    "d0_post": "Post with the tag, facing the X",
    "d0_line": "Centerline (tape)",
    "d0_staging": "Staging point (on the floor)\nwhere the robot starts the approach",
    "d0_enters": "robot enters\nwalking forwards",
    "d0_face": f"{mm(X_FACE)} to the tag face",
    "d2": ("Step 2", "The X: center of the spot",
           f"Mark an X with tape on the centerline, {mm(X_FROM_BACK)} from the back edge. "
           "This is where the robot's center will stop."),
    "d2_x": f"X on the centerline\n({n(X_FROM_BACK)} mm / {n(X_FROM_BACK / 10)} cm from the BACK edge)",
    "d2_side": "Robot seen from the side (lying down). Front to the right.",
    "d2_hips": "between the hips",
    "d2_center": f"robot's center:\n{mm(HIPS / 2)}\nfrom each hip",
    "d2_right_title": "Where is the robot's center?",
    "d2_right_text": ("It is the point midway between the\nFRONT hip motor and the REAR hip\nmotor (the large round motors\n"
                      "on the side).\n\n"
                      f"They are ~{mm(HIPS)} apart:\nthe center is {n(HIPS / 2)} mm\n"
                      f"({n(HIPS / 20)} cm) from each one.\n\n"
                      "To park, the software only needs\nthis point to be roughly over the X\n"
                      "(± 20 mm / 2 cm) when you record\nthe reference position."),
    "d3": ("Step 3", "Post position", "Measure from the FRONT edge (the side opposite the robot's entrance)."),
    "d3_p": f"P = post center, on the centerline:\n{mm(P_FROM_FRONT)} from the FRONT edge",
    "d3_check": f"Check: from the X to P it must be {mm(X_P)}.",
    "d6": ("Step 6", "Plate on the post",
           f"Tag center {mm(TAG_Z)} above the MDF; tag facing the X; plate square to the centerline."),
    "d6_side": "Side view (heights measured from the top of the MDF)",
    "d6_dist": f"{mm(X_FACE)} from the X to the tag face",
    "d6_face": "Tag face, facing the X",
    "d6_center": "tag center",
    "d6_top": "Top view",
    "d6_to_x": "to the X",
    "d6_90": "Plate at 90° to the\ncenterline (use a square)",
}
FILES = {"d0": "d0_top_overview.png", "d2": "d2_spot_center.png", "d3": "d3_post_position.png",
         "d6": "d6_plate_on_post.png"}

# ------------------------------------------------------------------ style (same as the previous drawings)
W, H, DPI = 1760, 1012, 110
INK, DIM, MUTED = "#1d2430", "#c2410c", "#5b6573"
MDF, BLUE, YELLOW, PRINTED = "#e3c9a4", "#1d4ed8", "#d97706", "#e8692c"
WOOD, ROBOT = "#c9a77a", "#cfd4db"
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 12})


class View:
    """mm -> figure pixels (drawing y points up, figure y points down)."""

    def __init__(self, ox, oy, s):
        self.ox, self.oy, self.s = ox, oy, s

    def __call__(self, x, y=0.0):
        return self.ox + self.s * x, self.oy - self.s * y

    def x(self, x):
        return self.ox + self.s * x

    def y(self, y):
        return self.oy - self.s * y

    def pts(self, P):
        P = np.asarray(P, float)
        return np.column_stack([self.ox + self.s * P[:, 0], self.oy - self.s * P[:, 1]])

    def rect(self, x0, y0, x1, y1, **kw):
        return Rectangle((self.x(x0), self.y(y1)), self.s * (x1 - x0), self.s * (y1 - y0), **kw)


def canvas(kicker, title, sub):
    fig = plt.figure(figsize=(W / DPI, H / DPI), dpi=DPI)
    ax = fig.add_axes([0, 0, 1, 1])
    ax.set_xlim(0, W)
    ax.set_ylim(H, 0)
    ax.axis("off")
    ax.text(35, 52, kicker, fontsize=14, fontweight="bold", color=DIM, va="baseline")
    ax.text(35, 100, title, fontsize=20, fontweight="bold", color=INK, va="baseline")
    ax.text(35, 141, sub, fontsize=12.5, color=MUTED, va="baseline")
    return fig, ax


def save(fig, out, key):
    fig.savefig(os.path.join(out, FILES[key]), dpi=DPI, facecolor="white")
    plt.close(fig)
    print("ok", FILES[key])


def dim(ax, p1, p2, text, fs=12, rot=0, z=8, ms=12, at=0.5, dx=0):
    ax.annotate("", xy=p2, xytext=p1, zorder=z,
                arrowprops=dict(arrowstyle="<|-|>", color=DIM, lw=1.3, shrinkA=0, shrinkB=0, mutation_scale=ms))
    ax.text(p1[0] + at * (p2[0] - p1[0]) + dx, p1[1] + at * (p2[1] - p1[1]), text, color=DIM, fontsize=fs, fontweight="bold",
            ha="center", va="center", rotation=rot, zorder=z + 1,
            bbox=dict(boxstyle="round,pad=0.25", fc="white", ec="none", alpha=0.95))


def ext(ax, x0, y0, x1, y1, lw=0.9, ls=(0, (1, 2))):
    ax.plot([x0, x1], [y0, y1], color=DIM, lw=lw, ls=ls, zorder=4)


def callout(ax, xy, xytext, text, fs=12.5, ha="center", z=12):
    ax.annotate(text, xy=xy, xytext=xytext, fontsize=fs, color=INK, ha=ha, va="center", multialignment="left",
                zorder=z, arrowprops=dict(arrowstyle="-|>", color=INK, lw=1.0, shrinkA=0, shrinkB=1, mutation_scale=11),
                bbox=dict(boxstyle="round,pad=0.3", fc="white", ec=INK, lw=0.8))


def box(ax, xy, text, fs=12.5, ha="left"):
    ax.text(*xy, text, fontsize=fs, color=INK, ha=ha, va="center", zorder=12,
            bbox=dict(boxstyle="round,pad=0.3", fc="white", ec=INK, lw=0.8))


def x_mark(ax, c, r, lw=5, z=6):
    for sx in (-1, 1):
        ax.plot([c[0] - r, c[0] + r], [c[1] - sx * r, c[1] + sx * r], color=YELLOW, lw=lw, solid_capstyle="round", zorder=z)


def plus_mark(ax, c, r, lw=5, z=6):
    ax.plot([c[0] - r, c[0] + r], [c[1], c[1]], color=YELLOW, lw=lw, zorder=z)
    ax.plot([c[0], c[0]], [c[1] - r, c[1] + r], color=YELLOW, lw=lw, zorder=z)


def silhouette(ax, mesh, plane, view, x0, alpha=1.0, z=3):
    """projects the faces of the robot mesh (m) onto the xy plane (top) or xz plane (side); robot center at x0 (mm)."""
    v = mesh.vertices * 1000.0
    P = v[:, [0, 1]] if plane == "xy" else v[:, [0, 2]]
    P = P + [x0, 0]
    polys = view.pts(P)[mesh.faces]
    ax.add_collection(PolyCollection(polys, fc=ROBOT, ec=ROBOT, lw=0.3, alpha=alpha, zorder=z))


def post_top(ax, v, xp):
    """foot + post + plate seen from above; xp = post center (mm, along the board)."""
    h = FOOT_SIDE / 2
    ax.add_patch(v.rect(xp - h, -h, xp + h, h, fc=PRINTED, ec=INK, lw=1.0, zorder=5))
    q = POST_SIDE / 2
    ax.add_patch(v.rect(xp - q, -q, xp + q, q, fc=WOOD, ec=INK, lw=0.9, zorder=6))
    xf = xp - FACE_BEFORE_P
    ax.add_patch(v.rect(xf, -PLATE / 2, xf + 5, PLATE / 2, fc="white", ec=INK, lw=0.6, zorder=7))
    ax.plot([v.x(xf) - 1.5] * 2, [v.y(-PAPER / 2), v.y(PAPER / 2)], color="black", lw=3.2, solid_capstyle="butt", zorder=8)


# ================================================================== d0: top overview
def d0(rob, out):
    fig, ax = canvas(*TXT["d0"])
    x_left, x_right = 150.0, 1600.0          # staging point ... front edge (px)
    s = min(0.6706, (x_right - x_left) / (BOARD_LEN + STAGING - X_FROM_BACK))
    v = View(x_right - BOARD_LEN * s, 587, s)
    L2 = BOARD_WID / 2
    ax.add_patch(v.rect(0, -L2, BOARD_LEN, L2, fc=MDF, ec=INK, lw=1.5, zorder=1))
    ax.plot([v.x(0), v.x(BOARD_LEN)], [v.y(0)] * 2, color=BLUE, lw=2.6, zorder=2, solid_capstyle="butt")
    mesh, info = rob["lying"]
    silhouette(ax, mesh, "xy", v, X_FROM_BACK, alpha=0.9)
    xX, xP, xF = v.x(X_FROM_BACK), v.x(BOARD_LEN - P_FROM_FRONT), v.x(BOARD_LEN - P_FROM_FRONT - FACE_BEFORE_P)
    x_mark(ax, (xX, v.y(0)), 50 * s)
    post_top(ax, v, BOARD_LEN - P_FROM_FRONT)
    # staging point
    xs = v.x(X_FROM_BACK - STAGING)
    plus_mark(ax, (xs, v.y(0)), 50 * s)
    ax.annotate("", xy=(xs + 155, v.y(0)), xytext=(xs + 30, v.y(0)),
                arrowprops=dict(arrowstyle="-|>", color=INK, lw=2.0, mutation_scale=16), zorder=6)
    ax.text(xs + 93, v.y(0) + 46, TXT["d0_enters"], fontsize=11, color=INK, ha="center", va="center", linespacing=1.3)
    callout(ax, (xs, v.y(0) + 6), (48, 868), TXT["d0_staging"], ha="left")
    # dimensions
    yt, y1100, yface = v.y(300), v.y(-260), v.y(-340)
    dim(ax, (v.x(0), yt), (xX, yt), mm(X_FROM_BACK))
    dim(ax, (xX, yt), (xP, yt), mm(X_P))
    dim(ax, (xP, yt), (v.x(BOARD_LEN), yt), mm(P_FROM_FRONT), fs=10.5)
    ext(ax, xX, yt - 20, xX, yface + 14)
    ext(ax, xP, yt - 20, xP, v.y(PLATE / 2) - 4)
    ext(ax, xF, v.y(-PLATE / 2) + 4, xF, yface + 14)
    dim(ax, (xs, y1100), (xX, y1100), mm(STAGING), at=(v.x(0) - xs) / 2 / (xX - xs))
    dim(ax, (xX, yface), (xF, yface), TXT["d0_face"])
    yb, xr = v.y(-L2), v.x(BOARD_LEN)
    for xx in (v.x(0), xr):
        ext(ax, xx, yb + 3, xx, yb + 54, lw=0.8, ls="-")
    dim(ax, (v.x(0), yb + 47), (xr, yb + 47), mm(BOARD_LEN))
    for yy in (v.y(L2), yb):
        ext(ax, xr + 3, yy, xr + 68, yy, lw=0.8, ls="-")
    dim(ax, (xr + 60, v.y(L2)), (xr + 60, yb), mm(BOARD_WID), rot=90)
    # callouts
    callout(ax, (xX - 2, v.y(0) - 6), (xX - 112, 271), TXT["d0_x"])
    callout(ax, (xF + 3, v.y(PLATE / 2) + 2), (xP - 105, 271), TXT["d0_post"])
    nose = X_FROM_BACK + info["nose_x"] * 1000
    xl = v.x((nose + BOARD_LEN - P_FROM_FRONT - FACE_BEFORE_P) / 2)
    callout(ax, (xl + 40, v.y(0) - 5), (xl - 20, v.y(0) - 108), TXT["d0_line"])
    save(fig, out, "d0")


# ================================================================== d2: the X
def d2(rob, out):
    fig, ax = canvas(*TXT["d2"])
    s = 0.515
    v = View(169, 450, s)
    L2 = BOARD_WID / 2
    ax.add_patch(v.rect(0, -L2, BOARD_LEN, L2, fc=MDF, ec=INK, lw=1.5, zorder=1))
    ax.plot([v.x(0), v.x(BOARD_LEN)], [v.y(0)] * 2, color=BLUE, lw=2.6, zorder=2, solid_capstyle="butt")
    ax.text(v.x(0), 210, TXT["back"], fontsize=12.5, fontweight="bold", color=INK, ha="left", va="center")
    ax.text(v.x(BOARD_LEN), 210, TXT["front"], fontsize=12.5, fontweight="bold", color=INK, ha="right", va="center")
    xX = v.x(X_FROM_BACK)
    x_mark(ax, (xX, v.y(0)), 50 * s)
    yt = v.y(250)
    ext(ax, xX, yt - 16, xX, v.y(0) - 20)
    dim(ax, (v.x(0), yt), (xX, yt), mm(X_FROM_BACK))
    dim(ax, (xX, yt), (v.x(BOARD_LEN), yt), mm(X_FROM_FRONT))
    callout(ax, (xX + 6, v.y(0) + 16), (600, 605), TXT["d2_x"], ha="left")
    # robot seen from the side, center under the X on the board
    ax.text(161, 693, TXT["d2_side"], fontsize=11, color=MUTED, ha="left", va="center")
    s2 = 0.777
    mesh, info = rob["lying"]
    tail = xX + info["tail_x"] * 1000 * s2
    g = View(xX, 945, s2)
    ax.add_patch(Rectangle((min(145, tail - 25), 945), 1017 - min(145, tail - 25), 14, fc=MDF, ec=INK, lw=1.0, zorder=1))
    silhouette(ax, mesh, "xz", g, 0.0, z=2)
    hx, hz = info["hip_x"] * 1000, info["hip_z"] * 1000
    for sx in (-1, 1):
        ax.add_patch(Circle(g(sx * hx, hz), 35 * s2, fc="none", ec=DIM, lw=2.6, zorder=5))
        ext(ax, g.x(sx * hx), g.y(hz) - 40, g.x(sx * hx), 722)
    ax.plot([g.x(-hx), g.x(hx)], [g.y(hz)] * 2, color=DIM, lw=1.5, ls=(0, (4, 3)), zorder=5)
    ax.plot([xX, xX], [g.y(hz), 945], color=DIM, lw=1.5, ls=(0, (4, 3)), zorder=5)
    x_mark(ax, (xX, 952), 19, lw=4.5, z=6)
    dim(ax, (g.x(-hx), 730), (g.x(hx), 730), mm(HIPS), fs=10.5)
    ax.text(g.x(hx) + 10, 730, TXT["d2_hips"], fontsize=11, fontweight="bold", color=DIM, ha="left", va="center")
    callout(ax, (xX + 6, 898), (xX + 266, 898), TXT["d2_center"], fs=11, ha="left")
    # right column
    ax.text(1162, 233, TXT["d2_right_title"], fontsize=15, fontweight="bold", color=INK, ha="left", va="center")
    ax.text(1162, 281, TXT["d2_right_text"], fontsize=12.5, color=INK, ha="left", va="top", linespacing=1.5)
    save(fig, out, "d2")


# ================================================================== d3: post position
def d3(out):
    fig, ax = canvas(*TXT["d3"])
    s = 0.7225
    v = View(302, 587, s)
    L2 = BOARD_WID / 2
    ax.add_patch(v.rect(0, -L2, BOARD_LEN, L2, fc=MDF, ec=INK, lw=1.5, zorder=1))
    ax.plot([v.x(0), v.x(BOARD_LEN)], [v.y(0)] * 2, color=BLUE, lw=2.6, zorder=2, solid_capstyle="butt")
    ax.text(v.x(0), 254, TXT["back"], fontsize=12.5, fontweight="bold", color=INK, ha="left", va="center")
    ax.text(v.x(BOARD_LEN), 254, TXT["front"], fontsize=12.5, fontweight="bold", color=INK, ha="right", va="center")
    xX, xP = v.x(X_FROM_BACK), v.x(BOARD_LEN - P_FROM_FRONT)
    x_mark(ax, (xX, v.y(0)), 48 * s)
    ax.add_patch(Circle((xP, v.y(0)), 11, fc=DIM, ec=INK, lw=1.0, zorder=7))
    ax.text(xP, v.y(0) - 39, "P", fontsize=15, fontweight="bold", color=DIM, ha="center", va="center")
    yd, y120 = v.y(-250), v.y(252)
    ext(ax, xX, v.y(0) + 5, xX, yd + 22)
    ext(ax, xP, y120 - 20, xP, yd + 22)
    dim(ax, (xX, yd), (xP, yd), mm(X_P))
    dim(ax, (xP, y120), (v.x(BOARD_LEN), y120), mm(P_FROM_FRONT), fs=10.5)
    callout(ax, (xP - 4, v.y(0) - 4), (xP - 340, 334), TXT["d3_p"], ha="left")
    box(ax, (v.x(0) + 29, v.y(-L2) - 42), TXT["d3_check"])
    save(fig, out, "d3")


# ================================================================== d6: plate on the post
def d6(rob, out):
    fig, ax = canvas(*TXT["d6"])
    mesh, info = rob["lying"]
    ground, x_l, x_r = 761, 35, 1125         # MDF line (px)
    behind = -info["tail_x"] * 1000 + 40     # mm to the left of the X: robot tail + margin
    s = (x_r - x_l) / (behind + X_FACE + 190)  # 190 mm to the right of the face: foot and height dimensions
    v = View(x_l + behind * s, ground, s)    # x = 0 at the X
    ax.add_patch(Rectangle((x_l, ground), x_r - x_l, 15, fc=MDF, ec=INK, lw=1.0, zorder=1))
    silhouette(ax, mesh, "xz", v, 0.0, z=2)
    xX, xF, xP = v.x(0), v.x(X_FACE), v.x(X_P)
    # foot, post, plate and tag
    h, q = FOOT_SIDE / 2, POST_SIDE / 2
    ax.add_patch(v.rect(X_P - h, 0, X_P + h, 6, fc=PRINTED, ec=INK, lw=0.9, zorder=4))
    ax.add_patch(v.rect(X_P - 14.5, 0, X_P + 14.5, 46, fc=PRINTED, ec=INK, lw=0.9, zorder=4))
    ax.add_patch(v.rect(X_P - q, 3, X_P + q, 3 + POST_H, fc=WOOD, ec=INK, lw=0.9, zorder=5))
    ax.add_patch(v.rect(X_FACE, TAG_Z - PLATE / 2, X_FACE + 5, TAG_Z + PLATE / 2, fc="white", ec=INK, lw=0.8, zorder=5))
    xt = xF - 2.5
    ax.plot([xt, xt], [v.y(TAG_Z - PAPER / 2), v.y(TAG_Z + PAPER / 2)], color="#bbbbbb", lw=4.5, solid_capstyle="butt", zorder=6)
    ax.plot([xt, xt], [v.y(TAG_Z - BLACK / 2), v.y(TAG_Z + BLACK / 2)], color="black", lw=4.5, solid_capstyle="butt", zorder=7)
    ax.plot([xt], [v.y(TAG_Z)], marker="o", ms=9, mfc=DIM, mec=DIM, zorder=9)
    ax.text(xt - 16, v.y(TAG_Z), TXT["d6_center"], fontsize=11, fontweight="bold", color=DIM, ha="right", va="center", zorder=9)
    # height dimensions
    x300, x200 = v.x(X_P + h) + 22, v.x(X_P + h) + 68
    ext(ax, xt, v.y(TAG_Z), x300 + 8, v.y(TAG_Z))
    for zz in (TAG_Z - PLATE / 2, TAG_Z + PLATE / 2):
        ext(ax, v.x(X_FACE + 5), v.y(zz), x200 + 4, v.y(zz))
    dim(ax, (x300, v.y(0)), (x300, v.y(TAG_Z)), mm(TAG_Z), rot=90)
    dim(ax, (x200, v.y(TAG_Z - PLATE / 2)), (x200, v.y(TAG_Z + PLATE / 2)), mm(PLATE), fs=10.5, rot=90, dx=13)   # text beside: short dimension
    # distance X -> tag face
    yt = v.y(3 + POST_H) - 40
    ax.plot([xX, xX], [yt, ground], color=MUTED, lw=1.0, ls=(0, (5, 3)), zorder=3)
    ext(ax, xF, yt, xF, v.y(TAG_Z + PLATE / 2))
    dim(ax, (xX, yt), (xF, yt), TXT["d6_dist"])
    ax.text(44, yt - 26, TXT["d6_side"], fontsize=12, color=MUTED, ha="left", va="center")
    callout(ax, (xF - 8, v.y(TAG_Z + 40)), (xX + 190, yt + 57), TXT["d6_face"])
    x_mark(ax, (xX, ground + 7), 20, lw=4.5, z=6)
    ax.text(xX, ground + 36, "X", fontsize=13, fontweight="bold", color=YELLOW, ha="center", va="center")
    # top view (right)
    ax.add_patch(Rectangle((1162, 234), 537, 666, fc=MDF, ec="none", zorder=0))
    ax.text(1430, 253, TXT["d6_top"], fontsize=12, color=MUTED, ha="center", va="center")
    t = View(1545, 567, 1.28)   # x = 0 at the post center
    ax.plot([1162, 1699], [567, 567], color=BLUE, lw=2.6, zorder=1, solid_capstyle="butt")
    post_top(ax, t, 0.0)
    ax.annotate("", xy=(1280, 567), xytext=(1505, 567), zorder=9,
                arrowprops=dict(arrowstyle="-|>", color=INK, lw=2.0, mutation_scale=14))
    ax.text(1315, 612, TXT["d6_to_x"], fontsize=12, color=INK, ha="center", va="center")
    ax.plot([1467, 1467, t.x(-FACE_BEFORE_P) - 1.5], [567, 516, 516], color=INK, lw=2.0, zorder=9)
    ax.text(1437, 481, "90°", fontsize=13, fontweight="bold", color=INK, ha="center", va="center")
    ax.text(1187, 805, TXT["d6_90"], fontsize=12, color=INK, ha="left", va="center", linespacing=1.35)
    save(fig, out, "d6")


if __name__ == "__main__":
    xml, out = sys.argv[1], sys.argv[2]
    os.makedirs(out, exist_ok=True)
    # simplified mesh: the silhouettes are the projected faces, 14 thousand are enough
    rob = {pose: (mesh.simplify_quadric_decimation(face_count=14000), info)
           for pose, (mesh, info) in posed_meshes(xml).items()}
    d0(rob, out)
    d2(rob, out)
    d3(out)
    d6(rob, out)
