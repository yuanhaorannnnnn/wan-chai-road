"""The street-facing parts of use: delivery stock, house services, litter, notices and terrace planting."""

from math import cos, sin, pi
from functools import lru_cache
import numpy as np
from PIL import Image, ImageDraw
from tools.hk_pilot.alignment import height, frame, position
from tools.hk_pilot.street import mouth
from .base import A, STUDY, read, write
from .mesh import G, matz, Z, norm, tint, road, rect
from .blocks import LOTS
from .signs import STORES, typeset
from .retail import STEEL, DARK, ALU
from .survey import station


# Every solid ground prop emitted here has an explicit footprint, outside the registered driving strip.
def transform(s, y, theta):
    R = matz(theta)

    def map0(v, n):
        v0 = v @ R.T + [s, y, 0.151]
        return road(v0, n @ R.T)

    return map0


@lru_cache(maxsize=8)
def stencil(i):
    im = Image.new("RGB", (346, 202), "#dbb87c" if i % 2 else "#dfc69b")
    d = ImageDraw.Draw(im)
    d.rectangle((8, 7, 338, 193), outline="#624229", width=4)
    a, b = [
        ("精選鮮果", "FRESH FRUIT"),
        ("小心輕放", "HANDLE WITH CARE"),
        ("特級荔枝", "LYCHEE"),
        ("上等茗茶", "FINE TEA"),
    ][i % 4]
    typeset(im, (24, 23, 220, 75), a, "553725", "sans")
    typeset(im, (23, 111, 212, 36), b, "553725", "cond")
    typeset(
        im, (22, 164, 236, 17), "HK   24   •   12 x 1.5 kg       WCH", "553725", "en"
    )
    for x in (279, 309):
        d.line([(x, 74), (x, 124)], fill="#7a4e32", width=7)
        d.polygon([(x, 53), (x - 12, 80), (x + 12, 80)], fill="#7a4e32")
    d.line([(263, 130), (326, 130)], fill="#664128", width=3)
    return im


def crate(g, p, rng, kind):
    c = rng.choice(["9f4234", "47604c", "bba550", "48687c", "a85c37", "4c694f"])
    x, y, z = p
    if kind == "carton":
        c = rng.choice(["bb9969", "aa8554", "99744b", "b38a59", "c29f6c"])
        g.box((x, y, z + 0.145), (0.526, 0.39, 0.285), "Card", c, 0.006)
        for sign in [-1, 1]:
            g.box(
                (x + sign * 0.158, y, z + 0.145),
                (0.026, 0.396, 0.29),
                "PVC",
                tint(c, 0.771),
                0.002,
            )
        g.box([x, y, z + 0.286], [0.501, 0.057, 0.005], "PVC", "c6a574", 0.001)
        g.box([x, y - 0.203, z + 0.273], [0.398, 0.004, 0.012], "Grime", "725636")
        g.picture(
            rect([x, y - 0.199, z + 0.137], 0.242, 0.151),
            stencil(int(rng.integers(0, 4))),
            "Poster",
        )
        return 0.292
    g.box((x, y, z + 0.014), (0.529, 0.391, 0.026), "PVC", c, 0.005)
    g.box((x, y, z + 0.128), (0.493, 0.369, 0.212), "PVC", tint(c, 0.378))
    for j in range(3):
        u = z + 0.038 + j * 0.094
        for a in [-1, 1]:
            g.box((x, y + a * 0.197, u), (0.532, 0.024, 0.03), "PVC", c)
            g.box((x + a * 0.252, y, u), (0.026, 0.406, 0.026), "PVC", c)
    for sign in [-1, 1]:
        for a in np.linspace(-0.247, 0.247, 9):
            g.box([x + a, y + sign * 0.195, z + 0.135], [0.025, 0.029, 0.236], "PVC", c)
        for a in np.linspace(-0.136, 0.136, 4):
            g.box([x + sign * 0.252, y + a, z + 0.136], [0.027, 0.019, 0.239], "PVC", c)
    return 0.258


def trolley(g, rng):
    # conventional folding steel delivery truck with caster forks and a canvas strap
    g.box([0, 0.015, 0.167], [0.855, 0.479, 0.069], "PVC", "2a5c68", 0.018)
    for k in [-1, 1]:
        g.tube(
            [-0.389, k * 0.19, 0.15],
            [-0.389, k * 0.19, 1.06],
            0.016,
            "Chrome",
            STEEL,
            8,
        )
        g.tube(
            [-0.408, k * 0.19, 0.844],
            [-0.388, k * 0.19, 1.041],
            0.025,
            "Rubber",
            "3d3d37",
            7,
        )
        for i in [-1, 1]:
            x = i * 0.352
            y = k * 0.193
            g.tube(
                [x, y - 0.022, 0.069],
                [x, y + 0.022, 0.069],
                0.067,
                "Rubber",
                "313333",
                12,
                True,
            )
            g.tube(
                [x, y - 0.031, 0.069],
                [x, y + 0.031, 0.069],
                0.026,
                "Steel",
                "878576",
                8,
                True,
            )
            g.box([x, y, 0.124], [0.067, 0.067, 0.053], "Iron", "615b4d", 0.005)
    for z in [0.26, 0.613, 1.049]:
        g.tube([-0.389, -0.19, z], [-0.389, 0.19, z], 0.018, "Steel", STEEL, 8, True)
    caption = tint("bc6d4a", rng.uniform(0.82, 1.16))
    t = 0.202
    for i in range(int(rng.integers(1, 4))):
        t += crate(
            g, (-0.093 + (i % 2) * 0.036, 0, t), rng, rng.choice(["carton", "tote"])
        )
    g.box(
        [-0.11, 0, 0.101 + t * 0.5],
        [0.032, 0.439, t + 0.011 - 0.2],
        "PVC",
        caption,
        0.004,
    )


def bin0(g, rng):
    # Orange street litter bin, service door, split hood and front ashtray.
    color = rng.choice(["ca5926", "db6d2a", "c6612b"])
    g.tube([0, 0, 0], [0, 0, 0.101], (0.237, 0.266), "Rubber", "2a2d2b", 22, True)
    g.tube([0, 0, 0.06], [0, 0, 0.737], (0.239, 0.254), "Enamel", color, 28, True)
    for z in [0.136, 0.626, 0.685]:
        g.tube(
            [0, 0, z], [0, 0, z + 0.014], 0.258, "Powder", tint(color, 0.78), 27, True
        )
    for side in [-1, 1]:
        g.box([side * 0.196, 0, 0.797], [0.076, 0.154, 0.21], "Enamel", color, 0.037)
        g.box([0, side * 0.233, 0.423], [0.17, 0.059, 0.21], "Powder", "cfddc8", 0.016)
        for h, w in [(0.38, 0.058), (0.428, 0.032), (0.477, 0.071)]:
            g.box([0, side * 0.267, h], [w, 0.005, 0.025], "Enamel", "406557", 0.002)
    g.tube([0, 0, 0.731], [0, 0, 0.744], 0.221, "Rubber", "232421", 24, True)
    g.tube([0, 0, 0.894], [0, 0, 0.938], 0.263, "Enamel", color, 26, True)
    g.tube([0, 0, 0.937], [0, 0, 1.016], (0.263, 0.161), "Enamel", color, 26, True)
    g.tube([0, 0, 1.003], [0, 0, 1.027], 0.155, "Steel", STEEL, 23, True)
    g.tube([0, 0, 1.024], [0, 0, 1.029], 0.128, "Iron", "69604e", 20, True)


def hydrant(g, rng):
    red = rng.choice(["b72c20", "ad2018", "a73829"])
    for a, b, r in [
        (0, 0.128, 0.172),
        (0.123, 0.699, 0.119),
        (0.679, 0.779, 0.133),
        (0.77, 0.839, (0.131, 0.052)),
    ]:
        g.tube([0, 0, a], [0, 0, b], r, "Powder", red, 16, True)
    for z in [0.149, 0.189, 0.238, 0.661, 0.734]:
        g.tube([0, 0, z], [0, 0, z + 0.018], 0.147, "Iron", red, 19, True)
    for sign in [-1, 1]:
        g.tube(
            [0.027 * sign, 0, 0.536], [0.231 * sign, 0, 0.536], 0.083, "Enamel", red, 14
        )
        g.tube(
            [0.216 * sign, 0, 0.536],
            [0.273 * sign, 0, 0.536],
            0.113,
            "Powder",
            red,
            16,
            True,
        )
        g.tube(
            [0.268 * sign, 0, 0.536],
            [0.302 * sign, 0, 0.536],
            0.039,
            "Steel",
            ALU,
            6,
            True,
        )
        t = np.linspace(0, pi, 15)
        g.pipe(
            np.c_[
                sign * (0.26 - 0.142 * t / pi), t * 0 - 0.059, 0.509 - 0.161 * np.sin(t)
            ],
            0.007,
            "Steel",
            ALU,
            5,
        )
    g.box([0, 0, 0.862], [0.068, 0.068, 0.072], "Steel", red, 0.009)
    for t in np.arange(9) * pi / 4.5:
        p = [0.139 * sin(t), 0.139 * cos(t)]
        g.tube([*p, 0.118], [*p, 0.146], 0.014, "Iron", "735644", 6, True)


def acacia(g, rng, p=(0.0, 0.0, 0.0), size=1.0):
    x, y, z = p
    r = 0.223 * size
    c = rng.choice(["88634c", "65594a", "915335", "725d49", "636562", "bdab91"])
    g.tube((x, y, z), (x, y, z + 0.364 * size), (0.689 * r, r), "Terrazzo", c, 14, True)
    g.tube(
        (x, y, z + 0.331 * size),
        (x, y, z + 0.396 * size),
        r * 1.064,
        "Terrazzo",
        tint(c, 1.112),
        14,
        True,
    )
    g.tube(
        (x, y, z + 0.395 * size),
        (x, y, z + 0.399 * size),
        r * 0.878,
        "Grime",
        "3a2b1b",
        14,
        True,
    )
    for i in range(22):
        a = rng.uniform(0, pi * 2)
        w = rng.uniform(0.09, 0.33)
        h = rng.uniform(0.15, 0.91)
        t = np.linspace(0, 1, 7)
        origin = np.array([x, y, z + 0.387 * size]) + size * rng.uniform(
            -0.074, 0.074, 3
        )
        direction = np.array([cos(a), sin(a), 0.0])
        pts = (
            origin
            + (t[:, None] * direction * w + np.sin(t * 1.92)[:, None] * Z * h) * size
        )
        g.pipe(pts, 0.0048 * size, "Bark", "596942", 4)
        for j in range(2, 7):
            p0 = pts[j]
            sign = (-1) ** j
            u = norm(
                direction
                + 0.69 * sign * np.cross(direction, Z)
                + Z * rng.uniform(-0.37, 1.17)
            )
            v = norm(np.cross(u, Z))
            length = rng.uniform(0.121, 0.277) * size
            center = p0 + u * length * 0.42
            tip = p0 + u * length - Z * length * 0.168
            half = v * rng.uniform(0.024, 0.05) * size
            g.raw(
                np.array([p0, center - half, center + 0.014 * Z, center + half, tip]),
                np.array([[0, 2, 1], [0, 3, 2], [2, 4, 1], [3, 4, 2]]),
                "Leaf",
                rng.choice(
                    ["547035", "435e29", "527337", "687931", "485928", "78982e"]
                ),
            )


def junction_box(g, rng):
    c = rng.choice(["768479", "5f7366", "6a7266", "777873"])
    g.box([0, 0, 0.093], [1.252, 0.593, 0.189], "Concrete", "8d8982", 0.013)
    g.box([0, 0, 0.812], [1.184, 0.511, 1.324], "Powder", c, 0.023)
    g.box([0, 0, 1.476], [1.232, 0.566, 0.063], "Powder", tint(c, 1.09), 0.014)
    for j in [-1, 1]:
        g.box(
            [j * 0.288, -0.268, 0.794],
            [0.567, 0.035, 1.207],
            "Powder",
            tint(c, 1.131),
            0.015,
        )
        g.box(
            [j * 0.061, -0.299, 0.837], [0.019, 0.051, 0.143], "Steel", "a3a69d", 0.01
        )
        for z in [0.342, 0.48, 0.62, 1.229, 1.263, 1.297]:
            g.box(
                [j * 0.288, -0.286, z],
                [0.319, 0.035, 0.021],
                "Iron",
                tint(c, 0.874),
                0.007,
            )
        for z in (0.421, 1.181):
            g.tube(
                (j * 0.558, -0.292, z - 0.063),
                (j * 0.558, -0.292, z + 0.063),
                0.014,
                "Steel",
                STEEL,
                7,
            )
        for y in np.arange(-0.21, 0.23, 0.043):
            g.box([j * 0.599, y, 0.549], [0.023, 0.02, 0.37], "Powder", tint(c, 0.882))
    g.box([-0.294, -0.288, 0.954], [0.293, 0.016, 0.17], "Enamel", "dec04b", 0.005)
    im = Image.new("RGB", (294, 172), "#dab942")
    typeset(im, (18, 21, 258, 72), "小心電力", "2d2d22", "sans")
    typeset(im, (18, 111, 258, 34), "ELECTRICAL", "27291c", "en")
    g.picture(rect((-0.294, -0.299, 0.952), 0.282, 0.163), im, "Poster")


def bicycle(g, rng):
    color = rng.choice(["813624", "475457", "48553d", "a16a31", "8b3d37"])
    T = np.linspace(0, pi * 2, 42)
    p = np.c_[np.cos(T), T * 0, np.sin(T)]
    for x in (-0.515, 0.513):
        c = np.array([x, 0, 0.332])
        g.pipe(c + 0.313 * p, 0.022, "Rubber", "222729", 7)
        g.pipe(c + 0.292 * p, 0.009, "Steel", STEEL, 6)
        g.tube(c + [0, -0.062, 0], c + [0, 0.063, 0], 0.036, "Steel", ALU, 10, True)
        for i, t in enumerate(T[:-1]):
            g.tube(
                c + [0, (-1) ** i * 0.04, 0],
                c + 0.289 * p[i],
                0.00194,
                "Steel",
                STEEL,
                4,
            )
        if x < 0:
            g.pipe(c + 0.349 * p[1:20], 0.019, "Powder", color, 6)
    g.pipe(
        [
            [-0.515, 0, 0.331],
            [-0.23, 0, 0.791],
            [0.352, 0, 0.774],
            [-0.084, 0, 0.327],
            [-0.515, 0, 0.331],
        ],
        0.015,
        "Enamel",
        color,
        8,
    )
    g.tube([-0.084, 0, 0.326], [-0.257, 0, 0.897], 0.018, "Enamel", color, 8)
    g.tube([-0.05, -0.139, 0.331], [-0.17, -0.139, 0.482], 0.012, "Steel", ALU, 6)
    g.box([-0.17, -0.145, 0.481], [0.106, 0.13, 0.02], "Rubber", DARK, 0.008)
    g.box([-0.263, 0, 0.899], [0.242, 0.144, 0.063], "Rubber", "492d21", 0.029)
    g.pipe(
        [[0.517, 0, 0.334], [0.407, 0, 0.546], [0.339, 0, 0.766], [0.328, 0, 1.047]],
        0.014,
        "Steel",
        STEEL,
        7,
    )
    g.pipe(
        [
            [0.176, -0.248, 1.043],
            [0.313, -0.143, 1.058],
            [0.322, 0.166, 1.057],
            [0.176, 0.244, 1.042],
        ],
        0.014,
        "Chrome",
        STEEL,
        7,
    )
    for k in [-1, 1]:
        g.tube(
            [0.297, k * 0.179, 1.054],
            [0.153, k * 0.252, 1.044],
            0.022,
            "Rubber",
            "352c24",
            8,
            True,
        )
        g.tube(
            [-0.084, k * 0.041, 0.334],
            [-0.514, k * 0.05, 0.334],
            0.01,
            "Alloy",
            color,
            7,
        )
        g.tube(
            [-0.543, 0.043, 0.321], [-0.367, k * 0.044, 0.748], 0.008, "Alloy", color, 7
        )
        g.box([-0.565, k * 0.081, 0.727], [0.413, 0.033, 0.028], "Alloy", ALU, 0.008)
    g.tube([-0.081, 0, 0.321], [-0.168, -0.159, 0], 0.009, "Steel", ALU, 6)
    g.tube(
        [-0.084, -0.077, 0.331],
        [-0.084, -0.084, 0.331],
        0.091,
        "Alloy",
        "8e8878",
        18,
        True,
    )
    for z in (0.779, 0.991):
        g.pipe(
            [
                [0.408, -0.138, z],
                [0.622, -0.138, z],
                [0.622, 0.138, z],
                [0.408, 0.138, z],
                [0.408, -0.138, z],
            ],
            0.006,
            "Steel",
            ALU,
            5,
        )
    for k in [-1, 1]:
        for j in range(10):
            g.tube(
                [0.433 + 0.02 * j, k * 0.128, 0.781],
                [0.429 + 0.02 * j, k * 0.138, 0.991],
                0.0027,
                "Steel",
                ALU,
                4,
            )
            g.tube(
                [0.603, (j - 5) * 0.024, 0.781],
                [0.622, (j - 5) * 0.027, 0.991],
                0.0027,
                "Steel",
                ALU,
                4,
            )
    g.box([-0.752, 0, 0.687], [0.032, 0.073, 0.046], "Lens", "b94032", 0.009)


def spill(g, rng):
    levels = rng.integers(1, 4)
    for x in [-0.283, 0.283]:
        z = 0.0
        kind = rng.choice(["carton", "tote"])
        for i in range(max(1, levels - int(rng.integers(0, 2)))):
            z += crate(g, (x, rng.uniform(-0.049, 0.049), z), rng, kind)


def item_plan():
    shapes = {
        "planter": (0.88, 0.86, acacia),
        "bicycle": (1.821, 0.579, bicycle),
        "bin": (0.576, 0.596, bin0),
        "fire": (0.677, 0.381, hydrant),
        "cabinet": (1.367, 0.639, junction_box),
        "stock": (1.133, 0.54, spill),
        "handcart": (0.931, 0.542, trolley),
    }
    # Positions of fixtures remain determined by the physical reference.
    objects = [p for p in read(A / "review/bodies.json") if p["kind"] != "guardrail"]
    xy = np.array([p["center_m"] for p in objects])
    s0, y0 = station(xy)
    avoid = []
    for u, v, p in zip(s0, y0, objects):
        if p["kind"] == "tree_banyan_street":
            w, d = (1.29, 1.16)
        elif p["kind"] == "bench":
            w, d = (1.95, 0.85)
        else:
            w, d = p["size_m"][:2]
        avoid.append([u, v, w, d])
    for x in (22, 262):
        avoid.append([x, 7.24, 4.43, 1.894])
    plan = []
    rng = np.random.default_rng(70131)

    def add(s, y, k, deg=0):
        w, d, fun = shapes[k]
        rot = matz(deg)
        u, v = np.abs(rot[:2, :2]) @ [w, d]
        if abs(y) - v * 0.5 < 6.011 or abs(y) + v * 0.5 > 8.732:
            return
        for a, b, m, n in avoid:
            if abs(a - s) < (m + u) * 0.5 + 0.17 and abs(b - y) < (n + v) * 0.5 + 0.092:
                return
        if any(mouth(s + shift, np.sign(y)) for shift in [-1, 0, 1]):
            return
        avoid.append([s, y, u, v])
        plan.append((k, s, y, deg, fun))

    for s, k, ty in [
        (10, -1, "bin"),
        (16, 1, "trolley"),
        (28, 1, "bin"),
        (33, -1, "fire"),
        (36, 1, "cabinet"),
        (50, 1, "bicycle"),
        (58, -1, "bin"),
        (72, 1, "cabinet"),
        (75, -1, "fire"),
        (100, 1, "fire"),
        (103, -1, "cabinet"),
        (125, -1, "bicycle"),
        (133, 1, "bin"),
        (135, -1, "fire"),
        (143.6, 1, "bin"),
        (151, 1, "bicycle"),
        (159.58, 1, "cabinet"),
        (165.6, -1, "fire"),
        (169, 1, "cabinet"),
        (178, -1, "bicycle"),
        (182.34, 1, "bin"),
        (197.24, -1, "fire"),
        (202, 1, "bicycle"),
        (215, 1, "cabinet"),
        (218.42, -1, "bin"),
        (228.93, 1, "fire"),
        (242.715, -1, "cabinet"),
        (254.2, 1, "bicycle"),
        (258.1, 1, "bin"),
        (277.5, -1, "fire"),
        (286.3, 1, "cabinet"),
        (291.6, -1, "bin"),
        (295.7, 1, "bicycle"),
        (298.33, -1, "cabinet"),
    ]:
        add(
            s,
            (7.86 if 137 < s < 160 else 6.497) * k,
            "handcart" if ty == "trolley" else ty,
            rng.uniform(-8.0, 8.0) if ty == "bicycle" else 0.0,
        )
    for b in LOTS:
        brands = STORES[b.id]
        a = b.radius if b.left else 0.0
        d = b.width - b.radius if b.right else b.width
        pts = np.linspace(a, d, len(brands) + 1)
        pts[1:-1] += np.random.default_rng(b.seed + 544).uniform(
            -0.277, 0.277, len(brands) - 1
        )
        for sg, u, v in zip(brands, pts, pts[1:]):
            if sg.kind in ("bank", "hotel", "hall", "office", "flower", "optic"):
                for t in [u + 0.709, v - 0.709]:
                    if rng.random() < 0.63:
                        add(b.at(t), 8.19 * b.side, "planter", rng.uniform(-8, 8))
            elif sg.kind in ("fruit", "store", "tea", "hard", "shutter", "rx", "food"):
                point = rng.choice([u + 0.804, v - 0.804])
                if rng.random() < 0.91:
                    add(
                        b.at(point),
                        (7.66 if sg.kind == "fruit" else 7.968) * b.side,
                        rng.choice(["handcart", "stock", "stock", "stock", "planter"]),
                        rng.uniform(-9, 9),
                    )
    return plan


def leaf_litter(g):
    rng = np.random.default_rng(9156)
    for j in range(461):
        s = rng.uniform(1, 302)
        k = rng.choice([-1, 1])
        if mouth(s, k):
            continue
        y = k * rng.choice([5.193, 5.232, 5.261, 4.858, 5.94, 5.772, 6.186, 8.32])
        # Groups of wind-scattered leaves gather near drains. Curl and twist for a raking view.
        for i in range(int(rng.integers(2, 19))):
            a = s + rng.normal(0, 0.252)
            t = rng.uniform(0, 2 * pi)
            size = rng.uniform(0.036, 0.127)
            b = y + rng.normal(0, 0.057)
            p = np.array([a, b, 0.16 if abs(b) > 5.39 else 0.0068])
            if 5.275 < abs(b) < 5.68:
                continue
            u = np.array([cos(t), sin(t), 0]) * size
            v = np.array([-sin(t), cos(t), 0]) * size * rng.uniform(0.138, 0.31)
            c = rng.choice(
                [
                    "795a28",
                    "8e7440",
                    "91682a",
                    "5d472c",
                    "baa05e",
                    "9a813e",
                    "6e7034",
                    "685630",
                    "56503d",
                ]
            )
            g.raw(
                np.array(
                    [
                        p,
                        p + u * 0.445 + v + Z * 0.008,
                        p + u * 0.53 + Z * 0.003,
                        p + u * 0.41 - v + Z * 0.007,
                        p + u + 0.013 * Z,
                    ]
                ),
                np.array([[0, 2, 1], [0, 3, 2], [1, 2, 4], [2, 3, 4]]),
                "LeafDry",
                c,
            )
        if j % 5 == 1:
            g.box(
                [s, y, 0.162 if abs(y) > 5.4 else 0.009],
                (0.088, 0.041, 0.009),
                "Paper",
                rng.choice(["c9bca9", "dbd7c3", "655948", "8b4d39"]),
                R=matz(j * 19),
            )


def build():
    rng = np.random.default_rng(872)
    output = []
    for i, (kind, s, y, yaw, func) in enumerate(item_plan()):
        deg = yaw + (180 if y < 0 else 0)
        g = G(transform(s, y, deg))
        func(g, rng)
        parts = list(g.meshes())
        key = f"occupation/{kind}_{i:03}"
        yield "buildings", key, parts
        _, x, n = frame(s)
        angle = np.arctan2(x[1], x[0]) + np.deg2rad(deg)
        c = np.r_[position(s, y), height(s)]
        rot = matz(np.rad2deg(angle))
        points = (np.vstack([p.xyz for p in parts]) - c) @ rot
        low, high = points.min(0), points.max(0)
        output.append(
            dict(
                kind=kind,
                id=key + ".glb",
                s_m=s,
                lateral_m=y,
                center_m=(rot @ ((high + low) / 2) + c).tolist(),
                size_m=(high - low).tolist(),
                yaw_rad=angle,
            )
        )
    write(STUDY / "sidewalk-objects.json", output)
    g = G(road)
    leaf_litter(g)
    yield "details", "occupation/leaves", g
