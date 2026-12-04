"""Dimensioned drawings (top view of the base, side view of the AprilTag post) from layout2d.json.
usage: python3 -I drawings.py <layout2d.json> <outdir>"""
import sys, json, math
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Polygon, Rectangle, Circle
from matplotlib.collections import PolyCollection

L = json.load(open(sys.argv[1])); OUT = sys.argv[2]
C = L["const"]; PT = C["PT"] * 1000
INK = "#1d2430"; DIM = "#c2410c"; MUTED = "#5b6573"
COL = {"print": "#e8692c", "print_dark": "#3b4049", "servo": "#222326", "alu": "#aeb4bb", "white": "#f6f6f2",
       "ups": "#e9e9ee", "oled": "#1a1b1e", "mdf": "#e3c9a4", "term": "#3aa35a"}
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 11})


def dim(ax, p1, p2, off, text, side=1, fs=10.5, color=DIM, ext=True, rot=None, z=9):
    """aligned dimension between p1 and p2 (mm), offset perpendicular by off."""
    p1, p2 = np.array(p1, float), np.array(p2, float)
    d = p2 - p1; n = np.array([-d[1], d[0]]) / (np.linalg.norm(d) + 1e-9)
    a, b = p1 + n * off, p2 + n * off
    if ext:
        for p, q in ((p1, a), (p2, b)):
            ax.plot([p[0], q[0] + n[0] * 6 * np.sign(off or 1)], [p[1], q[1] + n[1] * 6 * np.sign(off or 1)], color=color, lw=0.8, alpha=0.8)
    ax.annotate("", xy=b, xytext=a, arrowprops=dict(arrowstyle="<|-|>", color=color, lw=1.2, shrinkA=0, shrinkB=0, mutation_scale=10), zorder=z)
    m = (a + b) / 2
    ang = math.degrees(math.atan2(d[1], d[0])) if rot is None else rot
    if ang > 90: ang -= 180
    if ang < -90: ang += 180
    ax.text(m[0] + n[0] * 9 * side, m[1] + n[1] * 9 * side, text, color=color, fontsize=fs, ha="center", va="center", rotation=ang,
            bbox=dict(boxstyle="round,pad=0.2", fc="white", ec="none", alpha=0.9), zorder=z + 1)


def note(ax, xy, xytext, text, fs=10.5, ha=None):
    ax.annotate(text, xy=xy, xytext=xytext, fontsize=fs, color=INK, ha=ha or ("left" if xytext[0] >= xy[0] else "right"), va="center", zorder=12,
                arrowprops=dict(arrowstyle="-", color=INK, lw=0.8, shrinkA=2, shrinkB=2),
                bbox=dict(boxstyle="round,pad=0.25", fc="white", ec=INK, lw=0.6))


def robot_patches(key, plane):
    v = np.array(L[key]["v"]) * 1000; f = np.array(L[key]["f"])
    if plane == "xy":
        P = v[:, [0, 1]]
    else:
        P = v[:, [0, 2]]; P[:, 1] -= PT
    return P[f]


# ================================================================ top view
fig, ax = plt.subplots(figsize=(21.6, 11), dpi=125)
ax.set_aspect("equal"); ax.set_xlim(-960, 1220); ax.set_ylim(-560, 690); ax.axis("off")
# MDF board 1860 x 840: rear (ramp) edge at x = -800, front edge at x = +1060 (post centre at 940)
ax.add_patch(Rectangle((-800, -420), 1860, 840, fc=COL["mdf"], ec=INK, lw=1.2, zorder=0))
ax.add_patch(Polygon([(-860, -420), (-800, -420), (-800, 420), (-860, 420)], fc="#d6b98f", ec=INK, lw=0.8, zorder=0))
ax.text(-830, 0, "ramp", rotation=90, ha="center", va="center", fontsize=9, color=MUTED)
skip = {"base_mdf", "ramp", "pcb", "esp32", "board_p4_jack", "green_terminal", "capacitor", "lid", "ups_led", "horn", "conex_terminal"}
for s in L["static"]:
    if s["name"] in skip:
        continue
    ck = s["ck"]; col = COL.get(ck, "#888")
    ax.add_patch(Polygon(np.array(s["hull"]) * 1000, closed=True, fc=col, ec=INK, lw=0.7, alpha=0.95, zorder=3 if ck != "print_dark" else 2))
pc = PolyCollection(robot_patches("robot_lying", "xy"), fc="#d3d7dd", ec="#d3d7dd", lw=0.3, alpha=0.8, zorder=4)
ax.add_collection(pc)
ax.text(470, -135, "Go2 lying down\n(gray silhouette)", ha="center", va="center", fontsize=10, color=MUTED, zorder=5)
# centre + axes
ax.plot([-800, 1060], [0, 0], color=MUTED, lw=0.8, ls=(0, (8, 4, 2, 4)), zorder=1)
ax.plot([0, 0], [-420, 420], color=MUTED, lw=0.8, ls=(0, (8, 4, 2, 4)), zorder=1)
ax.add_patch(Circle((0, 0), 9, fc="white", ec=DIM, lw=1.5, zorder=6)); ax.plot([-14, 14], [0, 0], color=DIM, lw=1.2, zorder=7); ax.plot([0, 0], [-14, 14], color=DIM, lw=1.2, zorder=7)
ax.annotate("", xy=(620, -525), xytext=(420, -525), arrowprops=dict(arrowstyle="-|>", color=INK, lw=1.5))
ax.text(400, -525, "robot front (x)", ha="right", va="center", fontsize=10, color=INK)
# plunger axis
xb = C["X_B"] * 1000
ax.plot([xb, xb], [97, 215], color=DIM, lw=1.2, ls="--", zorder=8)
# dimensions
dim(ax, (-800, -420), (1060, -420), -48, "1860 (MDF)")
dim(ax, (-800, -420), (-800, 420), 70, "840", rot=90)
dim(ax, (0, -360), (C["TAG_X0"] * 1000, -360), 0, "921 from center to tag face", ext=False)
dim(ax, (940, 270), (1060, 270), 0, "120", ext=False)
ax.plot([940, 940], [-60, 280], color=DIM, lw=0.8, ls=":")
dim(ax, (0, 470), (xb, 470), 0, "70", ext=False)
ax.plot([xb, xb], [215, 480], color=DIM, lw=0.8, ls=":"); ax.plot([0, 0], [420, 480], color=DIM, lw=0.8, ls=":")
note(ax, (xb, 160), (-560, 565), "Plunger axis: 70 mm behind center\n(= battery button position, to be confirmed)", ha="left")
dim(ax, (-210, 0), (-210, C["Y_T"] * 1000), 0, "205", ext=False, rot=90)
ax.plot([-230, -40], [205, 205], color=DIM, lw=0.8, ls=":")
dim(ax, (200, -175), (200, 175), 0, "350 between rails", ext=False, rot=90)
dim(ax, (-500, -255), (300, -255), 0, "800 (straight rails)", ext=False)
dim(ax, (-740, -325), (-740, 325), 0, "650 at funnel mouth", ext=False, rot=90)
note(ax, (-25, 118), (-330, 330), "Cradle (05 + 06): 200 × 248")
note(ax, (90, 248), (250, 500), "Electronics box (10/11)")
note(ax, (194, 242), (420, 470), "12 V → 5 V USB-C converter")
note(ax, (245, 292), (470, 410), "Conex P4 female + Y cable")
note(ax, (335, 340), (520, 350), "Qualitronix mini UPS")
note(ax, (-40, 250), (-470, 470), "Servo tower (01)", ha="left")
note(ax, (940, 40), (980, 180), "Post foot (09) + tag")
note(ax, (-600, 185), (-930, 470), "Rails 07 (10×) and 07b (2×)", ha="left")
ax.text(-940, 680, "Base plan — top view (dimensions in mm)", fontsize=17, fontweight="bold", color=INK, va="top")
ax.text(-940, 645, "⊕ = origin (0, 0): cradle center = center of the robot lying down. Rails and cradle are symmetric about the centerline.", fontsize=11, color=MUTED, va="top")
fig.savefig(f"{OUT}/base_plan_dimensions.png", bbox_inches="tight", facecolor="white"); plt.close(fig)

# ================================================================ side view of the post
fig, ax = plt.subplots(figsize=(18.8, 8.6), dpi=125)
ax.set_aspect("equal"); ax.set_xlim(-470, 1270); ax.set_ylim(-70, 600); ax.axis("off")
ax.add_patch(Rectangle((-800, -15), 1860, 15, fc=COL["mdf"], ec=INK, lw=1))
ax.text(-440, -40, "MDF 15–18 mm (heights below are measured from the top of the MDF)", fontsize=10, color=MUTED)
pc = PolyCollection(robot_patches("robot_lying", "xz"), fc="#d3d7dd", ec="#d3d7dd", lw=0.4, alpha=1.0)
ax.add_collection(pc)
ax.text(-60, 110, "Go2 lying down", ha="center", fontsize=10, color=INK)
# foot, post, plate, tag
ax.add_patch(Rectangle((890, 0), 100, 6, fc=COL["print"], ec=INK, lw=0.8))
ax.add_patch(Rectangle((925.5, 0), 29, 46, fc=COL["print"], ec=INK, lw=0.8))
ax.add_patch(Rectangle((930, 3), 20, 420, fc=COL["alu"], ec=INK, lw=0.8))
ax.add_patch(Rectangle((921, 200), 5, 200, fc=COL["white"], ec=INK, lw=0.8))
ax.add_patch(Rectangle((926, 260), 24, 80, fc=COL["print"], ec=INK, lw=0.8, alpha=0.9))
ax.plot([919.5, 919.5], [210, 390], color="#bbbbbb", lw=4, solid_capstyle="butt")
ax.plot([919.5, 919.5], [228, 372], color="black", lw=4, solid_capstyle="butt")
for zz in (275, 325):
    ax.plot([928, 952], [zz, zz], color=INK, lw=1)
# camera marks (estimates)
ax.plot([327], [170], marker="o", ms=8, mfc=DIM, mec=INK)
ax.plot([327], [355], marker="o", ms=8, mfc="white", mec=DIM, mew=2)
ax.plot([327, 915], [355, 300], color=DIM, lw=0.9, ls="--")
ax.plot([327, 915], [170, 300], color=DIM, lw=0.9, ls="--")
note(ax, (327, 355), (60, 450), "Camera, robot standing ≈ 355 (estimated)")
note(ax, (327, 170), (40, 250), "Camera, robot lying down ≈ 170")
ax.plot([860, 960], [300, 300], color=DIM, lw=0.8, ls=":")
# dimensions
dim(ax, (1040, 0), (1040, 300), 0, "300 tag center", ext=False, rot=90)
ax.plot([960, 1050], [300, 300], color=DIM, lw=0.8, ls=":")
dim(ax, (1120, 200), (1120, 400), 0, "200 plate", ext=False, rot=90)
ax.plot([928, 1130], [200, 200], color=DIM, lw=0.8, ls=":"); ax.plot([928, 1130], [400, 400], color=DIM, lw=0.8, ls=":")
dim(ax, (1200, 3), (1200, 423), 0, "420 post", ext=False, rot=90)
ax.plot([952, 1210], [423, 423], color=DIM, lw=0.8, ls=":")
dim(ax, (880, 228), (880, 372), 0, "144", ext=False, rot=90, fs=9.5)
dim(ax, (0, 470), (921, 470), 0, "921 from robot center to tag face", ext=False)
ax.plot([0, 0], [0, 480], color=MUTED, lw=0.8, ls=(0, (8, 4, 2, 4)))
ax.plot([921, 921], [400, 480], color=DIM, lw=0.8, ls=":")
dim(ax, (330, 30), (921, 30), 0, "≈ 590 clearance", ext=False)
dim(ax, (890, -55), (990, -55), 0, "100", ext=False, fs=9.5)
note(ax, (940, 30), (1120, 70), "Post foot (09) or angle bracket")
note(ax, (938, 300), (980, 470), "Sliding clamp (2 × M4 screws)")
note(ax, (919, 330), (740, 400), "Tag 36h11 ID 0: black 144, paper 180")
ax.text(-460, 598, "AprilTag post — side view (dimensions in mm)", fontsize=17, fontweight="bold", color=INK, va="top")
ax.text(-460, 566, "The plate slides on the post: set its height while watching the camera image (see Part 1).", fontsize=11, color=MUTED, va="top")
fig.savefig(f"{OUT}/apriltag_post_dimensions.png", bbox_inches="tight", facecolor="white"); plt.close(fig)
print("ok")
