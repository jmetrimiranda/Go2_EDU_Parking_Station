# Source for the parking spot drawings

Python code that generates the dimensioned drawings and the 3D renders in [`../images`](../images). Use it when a measurement of the spot changes (for example, the distance from the X to the post).

| File | What it generates |
|---|---|
| `drawings.py` | The drawings that depend on the position of the X and the post: `d0_top_overview.png`, `d2_spot_center.png`, `d3_post_position.png` and `d6_plate_on_post.png`. The measurements are at the top of the file |
| `renders.py` | The 3D renders `r1_empty_spot.png`, `r2_robot_parked.png`, `r3_robot_lying_down.png` and `r4_arriving.png`. It uses the measurements in `drawings.py` and the STLs in `../part1_apriltag_build/stl` |
| `go2_pose.py` | The official Go2 model (MuJoCo Menagerie) lying down and standing, for the gray silhouettes and the renders |

The other drawings (`d1`, `d4`, `d4b`, `d5` and `d7`) do not depend on the position of the X and are not generated here.

## Measurements most likely to change (`drawings.py`)

| Parameter | Default | Meaning |
|---|---|---|
| `X_FROM_BACK` | 540 mm | X (center of the spot) from the back edge |
| `P_FROM_FRONT` | 120 mm | Post center (P) from the front edge |
| `STAGING` | 1100 mm | Staging point, on the floor, behind the X |
| `TAG_Z` | 300 mm | Tag center above the top of the MDF |
| `BOARD_LEN`, `BOARD_WID` | 1600 / 840 mm | MDF board |

The other measurements are computed: X to P = 1600 − 540 − 120 = 940 mm (94 cm); X to the tag face = 940 − 19 = 921 mm (92.1 cm), because the tag face is 19 mm (1.9 cm) closer to the X than the post center.

## How to run

```bash
pip install trimesh numpy mujoco matplotlib pillow fast-simplification
# needs the Go2 model from MuJoCo Menagerie and the AprilTag image (apriltag-imgs repository)
python3 drawings.py <mujoco_menagerie>/unitree_go2/go2.xml ./out
MUJOCO_GL=egl python3 renders.py <mujoco_menagerie>/unitree_go2/go2.xml <apriltag-imgs>/tag36h11/tag36_11_00000.png ./out
```

Without a GPU, use `MUJOCO_GL=osmesa`. Check the images in `./out` and copy them to `../images`.
