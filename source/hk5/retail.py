"""Individual storefront cross-sections. Only the street-visible depth, doors, displays and fixtures."""

import numpy as np
from math import pi
from .blocks import LOTS
from .goods import rack, save as save_goods
from .mesh import G, matx, matz, rect, mix, tint, srgb
from .facades import climate
from . import signs as art
from .base import STUDY, write

STEEL = "a6aaa6"
DARK = "373e3c"
WOOD = "986241"
ALU = "827d72"
REC = []


def downlight(g, b, x, y, z, w, d, level=24, c="fff1da"):
    g.box((x, y, z), (w + 0.08, d + 0.08, 0.071), "Alloy", "aaa99c", 0.014)
    g.box((x, y, z - 0.042), (w, d, 0.021), "Fluor", c, 0.008)
    xyz = b.matrix(np.array([[x, y, z - 0.065]]), np.array([[0, 0, 1]]))[0][0]
    REC.append(
        dict(
            pos=xyz.tolist(),
            width=w,
            depth=d,
            power=level,
            rgb=((srgb(c) / 255) ** 2.2).tolist(),
            yaw=float(np.arctan2(b.d[1], b.d[0])),
        )
    )


def fascia(g, b, x, w, sg, rng):
    base = b.lobby
    formal = sg.kind in ("hotel", "bank", "hall")
    festive = sg.kind in ("fruit", "food", "flower", "store", "tea")
    canopy = not formal and (festive or sg.id % 5 in (0, 2, 3))
    height = rng.uniform(0.71, 1.24) if not formal else 1.031
    awning = canopy and (
        sg.kind in ("fruit", "tea", "flower") or (festive and sg.id % 3 != 1)
    )
    depth = rng.uniform(1.51, 2.42) if canopy else (0.82 if formal else 0.36)
    z = base - 0.21 - height * 0.5
    # Store lintel, cut into aluminium/stone panels. Cabinet occasionally located on leading edge.
    g.box(
        (x, -0.119, base - 0.71),
        (w - 0.022, 0.425, 1.612),
        "Tile" if not formal else "Stone",
        b.wall,
        0.014,
    )
    y = -depth + 0.17 if canopy and not awning and sg.id % 2 else -0.542
    bx = w - 0.269
    g.box(
        (x, y + 0.126, z), (bx + 0.109, 0.31, height + 0.099), "Alloy", "4c4b43", 0.028
    )
    g.box(
        (x, y - 0.024, z),
        (bx + 0.05, 0.074, height + 0.047),
        "Enamel",
        tint(sg.bg, 0.87),
        0.012,
    )
    for k in [-1, 1]:
        g.box(
            (x, y - 0.054, z + k * 0.5 * height),
            (bx + 0.058, 0.054, 0.031),
            "Steel",
            ALU,
            0.006,
        )
        g.box(
            (x + k * bx * 0.5, y - 0.057, z),
            (0.027, 0.052, height + 0.018),
            "Steel",
            STEEL,
            0.005,
        )
    g.picture(
        rect((x, y - 0.069, z), bx - 0.023, height - 0.018),
        art.nameplate(sg, bx / height),
        "Sign" if formal or sg.id % 4 == 0 else "Box",
    )
    if formal:
        for k in range(3):
            u = x + (k - 1) * w * 0.283
            g.tube(
                (u, -0.28, base - 0.07),
                (u, -1.03, base - 0.13),
                0.024,
                "Steel",
                "675947",
                6,
            )
            g.tube(
                (u, -1.03, base - 0.065),
                (u, -1.03, base - 0.245),
                0.078,
                "Iron",
                "746d62",
                9,
                True,
            )
            g.tube(
                (u, -1.03, base - 0.251),
                (u, -1.03, base - 0.266),
                0.069,
                "Lit",
                "ffe389",
                9,
                True,
            )
        return
    z0 = base - 0.336 - height
    if canopy:
        if awning:
            fall = rng.uniform(0.37, 0.69)
            grey = sg.id % 3
            tone = rng.choice(
                ["92342a", "ad3923", "467064", "5c7156", "a16d42", "984839"]
            )
            n = max(3, round(w / 0.254))
            d = (w - 0.05) / n
            y0 = -depth + 0.018
            for i in range(n):
                u = x - w * 0.5 + 0.025 + (i + 0.5) * d
                colour = tint(
                    "e7dfbd" if grey == 2 and i % 2 else tone, rng.uniform(0.89, 1.14)
                )
                # Stripes are separate canvas geometry, with a suspended scalloped hem.
                a = np.linspace(-1.0, 1.0, 7)
                s = np.linspace(0, 1, 5)
                a, s = np.meshgrid(a, s)
                xx = u + d * 0.5 * a
                yy = -depth * s
                zz = z0 - fall * s - 0.068 * np.sin(pi * s) + 0.013 * np.cos(pi * a)
                g.sheet(np.stack([xx[::-1], yy[::-1], zz[::-1]], -1), "Canvas", colour)
                t = np.linspace(0, pi, 10)
                p = u - 0.5 * d * np.cos(t)
                h = z0 - fall - 0.176 - 0.081 * np.sin(t)
                g.sheet(
                    np.stack(
                        [
                            np.c_[p, np.full(10, -depth - 0.012), h],
                            np.c_[p, np.full(10, -depth), 0 * p + z0 - fall + 0.016],
                        ]
                    ),
                    "Canvas",
                    colour,
                )
            g.tube(
                (x - w * 0.49, y0, z0 - fall - 0.045),
                (x + w * 0.49, y0, z0 - fall - 0.045),
                0.035,
                "Alloy",
                STEEL,
                8,
            )
            for k in [-1, 1]:
                u = x + k * (w * 0.5 - 0.193)
                g.tube(
                    (u, 0, z0 - 0.93), (u, y0, z0 - fall - 0.07), 0.021, "Steel", ALU, 7
                )
                g.tube(
                    (u, 0, z0 - 0.109),
                    (u, y0, z0 - fall - 0.051),
                    0.021,
                    "Steel",
                    ALU,
                    7,
                )
            downlight(
                g, b, x, -0.78, z0 - 0.43, min(w * 0.56, 2.51), 0.118, 31, "ffe6c7"
            )
        else:
            tone = rng.choice(["c1b8a8", "6f7a7c", "6d746f", "b1b2a6", "646f75"])
            g.box(
                (x, -depth * 0.5, z0),
                (w - 0.01, depth + 0.15, 0.182),
                "Alloy",
                tone,
                0.021,
            )
            g.box(
                (x, -depth, z0),
                (w - 0.014, 0.184, 0.301),
                "Powder",
                mix(tone, sg.bg, 0.34),
                0.011,
            )
            for i in range(3):
                g.box(
                    (x, -depth - 0.1, z0 - 0.099 + 0.086 * i),
                    (w - 0.014, 0.053, 0.026),
                    "Steel",
                    ALU,
                    0.005,
                )
            for u in np.arange(x - w * 0.5 + 0.11, x + w * 0.5 - 0.02, 0.54):
                g.box(
                    (u, -depth * 0.51, z0 - 0.09),
                    (0.026, depth * 0.942, 0.032),
                    "Iron",
                    DARK,
                )
            for k in [-1, 1]:
                u = x + k * (w * 0.5 - 0.312)
                g.tube(
                    (u, -depth, z0 + 0.105),
                    (u, 0.014, base + 0.25),
                    0.018,
                    "Iron",
                    DARK,
                    6,
                )
                downlight(
                    g,
                    b,
                    u - k * 0.783,
                    -depth * 0.63,
                    z0 - 0.14,
                    0.866,
                    0.117,
                    23,
                    "ffefcf",
                )
    else:
        g.box((x, -0.315, z0), (w - 0.093, 0.71, 0.197), "Alloy", "68695e", 0.016)
    if sg.id % 4 in (0, 1):
        for t in range(1 if sg.id % 4 == 0 else 3):
            p = x - 0.343 * w + t * 0.342
            if p > x + w * 0.39:
                continue
            g.picture(
                rect([p, -0.334, z0 - 0.324], 0.27, 0.472),
                art.strip((sg.id + t) % 4),
                "Face",
            )
            g.tube(
                [p, -0.329, z0 - 0.11], [p, -0.329, z0 + 0.11], 0.006, "Steel", ALU, 4
            )
    if sg.id % 5 == 2:
        # Horizontal suspended double-faced service panel
        x1 = x - 0.24 * w
        for k in [-1, 1]:
            g.tube(
                (x1, -0.926 + k * 0.448, z0),
                (x1, -0.926 + k * 0.448, z0 - 0.56),
                0.009,
                "Steel",
                STEEL,
                5,
            )
        g.box((x1, -0.926, z0 - 0.71), (0.107, 1.17, 0.49), "Steel", "77756e", 0.025)
        label = art.blade(sg, 0.414)
        for k in [-1, 1]:
            g.picture(
                rect((x1 + k * 0.057, -0.926, z0 - 0.71), 1.10, 0.43, axis=(0, k, 0)),
                label,
                "Box",
            )


def signpost(g, b, x, w, sg, rng):
    if (
        sg.id % 3 == 0
        and sg.kind not in ("rx", "food", "hotel")
        or sg.kind == "shutter"
    ):
        return
    # Various sign formats follow the width of their own shop rather than a single repeated blade.
    u = x + w * rng.choice([-0.395, 0.355])
    if sg.kind in ("hall", "hotel") or sg.id % 6 == 4:
        w0, h0 = 0.985, 4.33
    elif sg.id % 4 == 1:
        w0, h0 = 1.64, 0.92
    elif sg.kind == "rx":
        w0, h0 = 0.917, 3.28
    elif sg.id % 5 == 3:
        w0, h0 = 0.94, 0.93
    else:
        w0 = rng.uniform(0.669, 1.012)
        h0 = w0 * rng.uniform(2.34, 3.7)
    z = b.lobby + 0.34 + h0 * 0.5 + rng.uniform(0.0, 1.24)
    depth = rng.uniform(1.87, 3.13)
    col = rng.choice(["424945", "505149", "7e7261", "5f6965"])
    for k in [-1, 1]:
        h = z + k * h0 * 0.39
        g.box((u, -depth * 0.5, h), (0.103, depth + 0.153, 0.114), "Iron", col, 0.008)
        g.box((u, -0.193, h), (0.328, 0.319, 0.32), "Iron", col, 0.008)
        g.tube(
            [u, -depth + 0.082, h + 0.076],
            [u, -0.319, h + 0.674],
            0.016,
            "Iron",
            col,
            7,
        )
        g.tube(
            [u - 0.051, -depth, h],
            [u + 0.032, -0.319, h + 0.287],
            0.012,
            "Steel",
            "88847b",
            6,
        )
    g.box((u, -depth, z), (0.241, w0 + 0.072, h0 + 0.091), "Alloy", "655e57", 0.024)
    image = art.blade(sg, h0 / w0)
    for k in [-1, 1]:
        g.box(
            (u + 0.109 * k, -depth, z),
            (0.068, w0 + 0.021, h0 + 0.018),
            "Powder",
            tint(sg.bg, 0.74),
            0.008,
        )
        g.picture(
            rect((u + k * 0.148, -depth, z), w0 - 0.037, h0 - 0.053, axis=(0, k, 0)),
            image,
            "Box" if sg.id % 4 else "Sign",
        )
        for d in [-1, 1]:
            for h in np.arange(-h0 * 0.5 + 0.069, h0 * 0.5, 0.45):
                g.tube(
                    (u + 0.134 * k, -depth + d * (w0 * 0.5 + 0.009), z + h),
                    (u + 0.164 * k, -depth + d * (w0 * 0.5 + 0.009), z + h),
                    0.012,
                    "Steel",
                    STEEL,
                    6,
                    True,
                )
    g.pipe(
        [
            (u, -depth + 0.42 * w0, z - 0.41 * h0),
            (u, -depth + 0.63 * w0, z - 0.497 * h0),
            (u, -depth * 0.44, z - 0.57 * h0),
            (u, -0.268, z - 0.497 * h0),
        ],
        0.013,
        "Rubber",
        "292620",
        6,
    )


def shutters(g, x, y, z, w, h, metal="83928c"):
    g.box((x, y, z + h * 0.5), (w, 0.11, h), "Garage", metal)
    for i in np.arange(0.09, h, 0.081):
        g.box((x, y - 0.071, z + i), (w, 0.038, 0.022), "Alloy", tint(metal, 0.79))
        g.box((x, y - 0.067, z + i + 0.021), (w, 0.016, 0.019), "Iron", "48463f")
    for k in (-1, 1):
        g.box(
            (x + k * w * 0.49, y - 0.054, z + h * 0.5),
            (0.084, 0.092, h),
            "Steel",
            "44443c",
            0.009,
        )
    g.box((x, y - 0.07, z + 0.045), (w, 0.077, 0.09), "Iron", "41433e", 0.012)
    for u in (-0.54, 0.54):
        g.box((x + u, y - 0.13, z + 0.21), (0.179, 0.064, 0.046), "Steel", ALU, 0.009)


def counter(g, x, y, z, w, rng, slatted=True):
    g.box((x, y, z + 0.389), (w, 0.67, 0.77), "TimberHK", "8b6851", 0.024)
    g.box((x, y, z + 0.79), (w + 0.029, 0.709, 0.099), "Terrazzo", "d0c9b2", 0.021)
    g.box((x, y - 0.334, z + 0.11), (w, 0.027, 0.109), "Steel", "8e8b7e", 0.009)
    for a in np.arange(
        x - w * 0.5 + 0.06, x + w * 0.5 - 0.058, 0.12 if slatted else 0.42
    ):
        g.box(
            (a, y - 0.343, z + 0.45),
            (0.106 if slatted else 0.351, 0.028, 0.58),
            "TimberHK",
            tint("a47855", rng.uniform(0.81, 1.09)),
        )


from .market import market

PACKS = [
    "bd2e21",
    "d8caa8",
    "ede5d6",
    "244458",
    "d67932",
    "eac465",
    "582f28",
    "cba564",
    "376151",
    "7499a4",
    "e2d8c3",
]


def cafe(g, b, x, z, w, sg, rng):
    counter(g, x, 0.85, z, w - 0.316, rng)
    g.box((x, 0.861, z + 1.38), (w - 0.344, 0.054, 1.09), "Tile", "65554a")
    for j in range(3):
        u = x + (j - 1) * w * 0.263
        g.box((u, 0.623, z + 1.442), (0.039, 0.592, 1.148), "Chrome", STEEL)
    for j in range(3):
        g.box(
            (x, 0.616, z + 0.944 + 0.391 * j),
            (w - 0.406, 0.579, 0.03),
            "Chrome",
            "cdc6ae",
        )
        level = z + 0.968 + 0.391 * j
        if j < 2:
            g.box(
                (x, 0.423, level + 0.337), (w - 0.455, 0.052, 0.022), "Fluor", "ffdfac"
            )
        for i, u in enumerate(np.arange(x - 0.37 * w, x + 0.413 * w, 0.216)):
            v = rng.choice(["bf6f39", "d69a5c", "ac563e", "dfaf75", "a55f48"])
            size = rng.uniform(0.069, 0.123)
            if sg.name in (
                "新光冰廳",
                "金鳳茶餐廳",
                "新都冰室",
                "鴻運餅家",
                "蘭亭茶室",
            ):
                for layer in [0, 1]:
                    y = 0.452 + layer * 0.202
                    rad = 0.088 if j == 1 else 0.077
                    # Scalloped tart foil, a golden centre, glossy buns and individual trays.
                    t = np.linspace(0, 2 * pi, 19)

                    def trace(profile, kind, col, fluted=0.0):
                        strip = []
                        for f, h in profile:
                            a = rad * f * (1.0 + fluted * np.cos(9 * t))
                            strip.append(
                                np.stack(
                                    [
                                        u + np.cos(t) * a,
                                        y + np.sin(t) * a,
                                        t * 0 + level + h,
                                    ],
                                    1,
                                )
                            )
                        g.sheet(np.stack(strip), kind, col)

                    if j == 1:
                        trace(
                            [(0.76, 0.0), (0.821, 0.017), (1.0, 0.052), (0.911, 0.058)],
                            "Alloy",
                            "eee1c8",
                            0.05,
                        )
                        trace(
                            [
                                (0.936, 0.049),
                                (0.935, 0.061),
                                (0.868, 0.073),
                                (0.783, 0.069),
                                (0.691, 0.065),
                            ],
                            "Fruit",
                            "c18a49",
                            0.044,
                        )
                        trace(
                            [
                                (0.75, 0.065),
                                (0.539, 0.061),
                                (0.19, 0.063),
                                (0.001, 0.063),
                            ],
                            "Enamel",
                            "f7bd45",
                        )
                    else:
                        trace(
                            [
                                (0.82, 0.0),
                                (0.959, 0.017),
                                (0.984, 0.053),
                                (0.89, 0.087),
                                (0.704, 0.107),
                                (0.46, 0.117),
                                (0.002, 0.123),
                            ],
                            "Fruit",
                            v,
                        )
                        for k in (-1, 0, 1):
                            g.tube(
                                [u - 0.043, y + 0.031 * k, level + 0.106],
                                [
                                    u + 0.034,
                                    y + 0.031 * k,
                                    level + 0.117 - 0.009 * k * k,
                                ],
                                0.0041,
                                "Fruit",
                                "e2b574",
                                5,
                            )
                    g.tube(
                        (u, y, level - 0.004),
                        (u, y, level + 0.007),
                        rad * 1.088,
                        "Steel",
                        "958c7c",
                        16,
                        True,
                    )
                if i % 3 == 1:
                    g.box(
                        [u, 0.316, level + 0.008],
                        [0.176, 0.019, 0.072],
                        "Paper",
                        "e3cea0",
                        0.006,
                    )
                    g.picture(
                        rect([u, 0.304, level + 0.008], 0.142, 0.056),
                        art.ticket(i + j),
                        "Paper",
                    )
            else:
                g.box(
                    (u, 0.526, level + 0.052), (0.192, 0.255, size), "Fruit", v, 0.032
                )
    g.front(x, 0.298, z + 1.41, w - 0.434, 1.012, "Glass", "789397")
    g.box((x, 0.603, z + 1.953), (w - 0.271, 0.722, 0.114), "Steel", STEEL, 0.013)
    g.box((x, 0.479, z + 1.89), (w - 0.35, 0.049, 0.031), "Fluor", "ffdab4")
    g.picture(
        rect((x, 0.219, z + 0.446), w * 0.57, 0.39), art.nameplate(sg, w / 0.7), "Face"
    )
    for k in [-1, 1]:
        u = x + k * 0.321 * w
        g.box(
            [u, -0.218, z + 0.43],
            [0.371, 0.059, 0.61],
            "TimberHK",
            "503e2b",
            0.016,
            R=matx(-8),
        )
        g.picture(
            rect([u, -0.253, z + 0.437], 0.339, 0.569, up=matx(-8)[:, 2]),
            art.notice(sg),
            "Poster",
        )
        for m in [-1, 1]:
            g.box(
                [u + m * 0.139, -0.197, z + 0.226],
                [0.026, 0.056, 0.493],
                "TimberHK",
                WOOD,
                R=matx(-8),
            )


def shop(g, b, a, d, sg):
    rng = np.random.default_rng(sg.seed)
    w = d - a
    x = (a + d) * 0.5
    kind = sg.kind
    z = b.pavement(x) + 0.051
    formal = kind in ("bank", "hotel", "hall", "office", "optic")
    h = b.lobby - 1.22
    post = 0.36 if formal else 0.261
    skirting = "Terrazzo" if formal else "Tile"
    wall = rng.choice(["d6cdbc", "948d74", "b5ae96", "c4b591", "eee5d3", "c2c3c2"])
    cladding = rng.choice(
        ["766859", "405456", "734439", "504c45", "857458", "525653", "b4a879"]
    )
    framecol = (
        "afaa99"
        if formal
        else rng.choice(["969c9b", "5d6b69", "3d4947", "82755e", "906050", "61584d"])
    )
    g.box(
        (x, 2.87, 1.68), (w, 0.22, 5.117), "Wall", "6b655e" if not formal else cladding
    )
    g.box(
        (x, 1.412, z - 0.347),
        (w + 0.02, 3.64, 0.701),
        skirting,
        "928575" if not formal else "ae9e7e",
    )
    g.box((x, 1.16, h + 0.532), (w, 3.22, 1.18), "Wall", wall)
    for u in [a + post * 0.5, d - post * 0.5]:
        g.box((u, 1.41, 1.71), (post - 0.003, 3.17, 5.93), skirting, wall, 0.008)
        g.box((u, -0.179, 0.53), (post, 0.133, 1.62), skirting, cladding, 0.012)
        g.box((u, -0.123, 2.231), (post, 0.133, 1.781), skirting, wall, 0.013)
        g.box((u, -0.168, 1.365), (post, 0.084, 0.082), "Alloy", framecol, 0.008)
        if not formal:
            g.pipe(
                [
                    [u, -0.27, 0],
                    [u, -0.27, 2.26],
                    [u, -0.257, 2.469],
                    [u, -0.257, 3.462],
                ],
                0.035,
                "PVC",
                tint(wall, 0.69),
                7,
            )
            for t in (0.45, 1.26, 2.173, 3.02):
                g.tube([u, -0.272, t], [u, -0.272, t + 0.049], 0.046, "Steel", ALU, 7)
    g.picture(
        rect((a + post * 0.53, -0.318, z + 1.91), 0.176, 0.12),
        art.address(155 + b.id * 2 + sg.id % 3),
        "Poster",
    )
    f = 1.298 if not formal else min(2.04, w * 0.367)
    side = 1 if sg.id % 2 else -1
    door = x + side * (w / 2 - post - 0.079 - 0.5 * f) if not formal else x
    drink = rng.choice(["ffe1aa", "ffedcf", "fff1d9", "effbfb"])
    light = 49 if formal else 72
    downlight(g, b, x, 1.271, h - 0.132, w * 0.653, 0.23, light, drink)
    g.box((x, 0.263, h - 0.059), (w - post, 0.221, 0.122), "Steel", framecol)
    fascia(g, b, x, w, sg, rng)
    from .craft import special

    if not special(g, b, x, w, sg):
        signpost(g, b, x, w, sg, rng)
    spans = []
    if formal:
        spans = [
            (x - (w + f) / 4 + 0.5 * post, (w - f) * 0.5 - post - 0.065),
            (x + (w + f) / 4 - 0.5 * post, (w - f) * 0.5 - post - 0.065),
        ]
    else:
        spans = [(x - side * (f * 0.5 + 0.048), w - post * 2 - f - 0.171)]
    for k in [-1, 1]:
        u = door + k * f * 0.5
        g.box(
            (u, 0.115, (z + h) * 0.5),
            (0.064, 0.132, h - z + 0.08),
            "Alloy",
            framecol,
            0.008,
        )
    g.box((door, 0.086, z + 2.34), (f + 0.035, 0.14, 0.081), "Alloy", framecol, 0.006)
    g.box((door, -0.266, z + 0.007), (f + 0.02, 0.646, 0.031), "Steel", "918b7d", 0.007)
    g.front(door, 0.126, (h + z + 2.34) / 2, f, abs(h - z - 2.34), "Glass", "68858b")
    if kind == "shutter":
        shutters(g, x, 0.004, z, w - 0.486, h - z, "587073" if b.side > 0 else "747973")
        g.picture(rect((x, -0.102, z + 1.414), 0.44, 0.626), art.notice(sg), "Poster")
        return
    if formal or rng.random() < 0.46:
        for sign in (-1, 1):
            tilt = 0.0 if sign < 0 or formal or rng.random() < 0.37 else 58
            r = matz(tilt)
            p = np.array([door - sign * f * 0.476, 0.051, z + 1.178]) + r @ [
                sign * f * 0.234,
                0,
                0,
            ]
            g.quad(rect(p, f * 0.455, 2.257, axis=r[:, 0]), "Glass", "54767c")
            for k in [-1, 1]:
                g.box(
                    p + r @ [f * 0.231 * k, 0, 0],
                    (0.044, 0.063, 2.267),
                    "Alloy",
                    framecol,
                    0.005,
                    R=r,
                )
                g.box(
                    p + r @ [0, 0, k * 1.113],
                    (f * 0.454, 0.062, 0.068),
                    "Alloy",
                    framecol,
                    0.009,
                    R=r,
                )
            g.box(
                p + r @ [0, -0.025, 0.038],
                (f * 0.437, 0.028, 0.061),
                "Powder",
                sg.ac,
                R=r,
            )
            g.box(
                p + r @ [sign * 0.157 * f, -0.086, 0],
                (0.027, 0.04, 0.538),
                "Chrome",
                STEEL,
                0.009,
                R=r,
            )
    if formal:
        for u, ww in spans:
            g.box((u, 0.158, z + 1.267), (ww, 0.048, 2.551), "Glass", "6b8384")
            for i in (-1, 1):
                g.box(
                    (u + i * 0.494 * ww, 0.119, z + 1.48),
                    (0.077, 0.144, 2.91),
                    "Alloy",
                    framecol,
                    0.008,
                )
            for i in range(3):
                g.box(
                    (u, 0.108, z + 0.92 + 0.054 * i),
                    (ww, 0.015, 0.014),
                    "Glaze",
                    "c6d4cc",
                )
            g.box((u, 0.189, z + 0.161), (ww, 0.39, 0.311), skirting, cladding, 0.009)
            if kind in ("bank", "office"):
                g.picture(
                    rect((u, 0.102, z + 1.53), min(0.697, 0.74 * ww), 0.919),
                    art.notice(sg, int(u>x)),
                    "Face",
                )
            else:
                g.box(
                    (u, 1.418, z + 0.441), (ww, 0.386, 0.861), "TimberHK", WOOD, 0.024
                )
                for v in np.arange(u - 0.426 * ww, u + 0.43 * ww, 0.285):
                    g.box(
                        (v, 1.38, z + 0.98),
                        (0.233, 0.22, 0.068),
                        "Card",
                        rng.choice(PACKS),
                        0.018,
                    )
        g.box((x, 2.49, z + 1.478), (w - 0.163, 0.176, 2.899), "TimberHK", cladding)
        g.picture(
            rect((x, 2.368, z + 1.89), w * 0.553, 0.55),
            art.nameplate(sg, w * 0.97),
            "Face",
        )
        for u in np.arange(x - 0.4 * w, x + 0.41 * w, 1.318):
            g.box((u, 2.387, z + 1.48), (0.028, 0.056, 2.639), "Chrome", "c8a461")
            g.box((u, 0.951, h - 0.161), (0.272, 0.24, 0.033), "Lit", drink)
        if kind in ("hotel", "hall"):
            g.box(
                (door, -0.862, h - 0.338),
                (f * 1.628, 2.73, 0.217),
                "Terrazzo",
                cladding,
                0.019,
            )
            g.box(
                (door, -2.165, h - 0.351),
                (f * 1.646, 0.117, 0.259),
                "Copper",
                "ad8758",
                0.006,
            )
            for k in (-1, 1):
                g.tube(
                    (door + k * 0.721 * f, -1.99, h - 0.24),
                    (door + k * 0.721 * f, -0.24, h + 0.734),
                    0.033,
                    "Steel",
                    STEEL,
                    8,
                )
            for j in range(4):
                g.box(
                    (door + f * (j - 1.5) * 0.396, -1.834, h - 0.461),
                    (0.151, 0.152, 0.049),
                    "Fluor",
                    "ffe9b7",
                )
    else:
        u, ww = spans[0]
        for i in [1.972, -0.07]:
            g.box((u, 0.106, z + 0.571 + i), [ww, 0.094, 0.065], "Steel", framecol)
        if kind in ("food", "tea"):
            cafe(g, b, u, z, ww, sg, rng)
        elif kind in ("fruit", "flower"):
            market(g, u, -0.728, z, ww - 0.08, sg)
            rack(g, u, 1.18, z, ww, rng, kind)
            for j in np.arange(u - ww * 0.38, u + ww * 0.41, 0.812):
                g.tube(
                    (j, 0.261, z + 2.319),
                    (j, 0.261, h - 0.094),
                    0.011,
                    "Rubber",
                    DARK,
                    6,
                )
                g.tube(
                    (j, 0.261, z + 2.319),
                    (j, 0.261, z + 2.121),
                    (0.061, 0.21),
                    "Enamel",
                    "a6412b",
                    12,
                    True,
                )
                g.tube(
                    (j, 0.261, z + 2.159),
                    (j, 0.261, z + 2.044),
                    0.067,
                    "Fluor",
                    "ffdfab",
                    10,
                    True,
                )
        else:
            rack(g, u, 0.562, z, ww, rng, kind, True)
            g.front(u, 0.158, z + 1.323, ww, 2.58, "Glass", "869797")
            g.box([u, 0.063, z + 2.038], [ww, 0.12, 0.036], "Steel", STEEL)
            for j in np.arange(u - ww / 2 + 0.116, u + ww / 2 - 0.07, 0.931):
                g.box([j, 0.116, z + 1.362], [0.047, 0.094, 2.732], "Steel", framecol)
            g.picture(
                rect((u + ww * 0.25, 0.039, z + 1.433), 0.487, 0.643),
                art.notice(sg),
                "Poster",
            )
            if kind == "store":
                rack(g, u, -0.632, z, min(1.25, ww * 0.46), rng, kind, True)
        rack(g, x, 2.268, z, w * 0.817, rng, kind)
        if rng.random() < 0.45 and ww > 2.2:
            sx=u-ww*.25
            g.box((sx,-.216,z+2.192),(.375,.019,.541),"TimberHK","6c563b",.005)
            for k in (-1,1):
                g.tube((sx+k*.132,-.212,z+2.453),(sx+k*.132,-.196,h+.019),.0032,"Steel","64615c",5)
                g.box((sx+k*.132,-.225,z+2.453),(.032,.02,.029),"Alloy","ae9871",.004)
            g.picture(
                rect((u - ww * 0.25, -0.229, z + 2.192), 0.36, 0.526),
                art.notice(sg, 1),
                "Face",
            )
        if sg.id % 2 == 1:
            climate(g, a + 0.69, -0.17, b.lobby + 0.43, 0.842, rng, 0)
        for t in range(sg.id % 3):
            px = a + 0.236 + t * 0.078
            g.pipe(
                [
                    [px, -0.207, z + 0.132],
                    [px, -0.213, z + 0.98],
                    [px + 0.192, -0.179, z + 1.165],
                    [px + 0.192, -0.167, z + 2.763],
                ],
                0.018,
                "PVC",
                "978879",
                6,
            )
        if sg.id % 2 == 0:
            g.box(
                (d - 0.23, -0.292, z + 1.54),
                (0.26, 0.206, 0.408),
                "Alloy",
                "8d9182",
                0.012,
            )
            g.box(
                (d - 0.23, -0.403, z + 1.56),
                (0.179, 0.027, 0.193),
                "Enamel",
                "54564b",
                0.016,
            )
            g.box(
                (d - 0.23, -0.429, z + 1.592), (0.128, 0.017, 0.051), "Glaze", "192a2e"
            )
            g.picture(
                rect((d - 0.231, -0.436, z + 1.444), 0.122, 0.053),
                art.address(101 + sg.id),
                "Poster",
            )


def build():
    REC.clear()
    for b in LOTS:
        rng = np.random.default_rng(b.seed + 544)
        g = G(b.matrix)
        row = art.STORES[b.id]
        a = b.radius if b.left else 0.0
        d = b.width - b.radius if b.right else b.width
        pts = np.linspace(a, d, len(row) + 1)
        pts[1:-1] += rng.uniform(-0.277, 0.277, len(row) - 1)
        for k, (x, z) in enumerate(zip(pts, pts[1:])):
            shop(g, b, x, z, row[k])
        yield "buildings", f"retail/front_{b.id:02}", g
    save_goods()
    write(STUDY / "shop-lamps.json", REC)
    write(
        STUDY / "addresses.json",
        [
            dict(
                id=b.id,
                s=[b.a, b.b],
                side=b.side,
                profile=b.style,
                levels_above_retail=b.stories,
                shops=[
                    dict(id=t.id, kind=t.kind, zh=t.name, en=t.english)
                    for t in art.STORES[b.id]
                ],
            )
            for b in LOTS
        ],
    )
