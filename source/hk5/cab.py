"""Hong Kong urban cab study. Surface lofts in vehicle coordinates, X forward, Y left, Z up."""

from math import pi, sin, cos
import numpy as np
from PIL import Image, ImageDraw
from tools.hk_pilot.alignment import frame, position, height
from tools.hk_pilot.street import TAXI_S, TAXI_Y
from .mesh import G, rigid, norm, rect, maty, matx, matz, along, tint
from .signs import typeset, chinese

RED = "bd131b"
PANEL = "b0191d"
SILVER = "c9c7be"
RUBBER = "1f2021"
TRIM = "333332"
CHROME = "c1c4be"
BLACK = "141516"
GLASS = "58656a"
AXLES = (-1.354, 1.364)
S = TAXI_S
Y = TAXI_Y
R = 0.312
WIDTH = 0.763


def place():
    s = S
    p, d, n = frame(s)
    gradient = (height(S + AXLES[1]) - height(S + AXLES[0])) / (AXLES[1] - AXLES[0])
    f = norm(np.r_[d, gradient])
    left = np.r_[n, 0.0]
    c = np.r_[position(s, Y), height(S + AXLES[0]) - gradient * AXLES[0]]
    return rigid(c, np.stack([f, left, np.cross(f, left)], 1))


def wheel(g, x, k):
    dy = k * WIDTH
    a = np.linspace(0, pi * 2, 81)

    def spin(profile, surface, c):
        q = np.array(
            [
                np.c_[
                    x + r * np.cos(a),
                    np.full(len(a), dy + k * y),
                    np.maximum(0.0017, 0.308 + r * np.sin(a)),
                ]
                for y, r in profile
            ]
        )
        g.sheet(q[::(-k)], surface, c)

    spin(
        [
            (-0.091, 0.192),
            (-0.104, 0.236),
            (-0.105, 0.268),
            (-0.101, 0.289),
            (-0.092, 0.302),
            (-0.073, R),
            (0.073, R),
            (0.092, 0.302),
            (0.101, 0.289),
            (0.105, 0.269),
            (0.104, 0.234),
            (0.097, 0.21),
            (0.087, 0.186),
        ],
        "Tyre",
        "262626",
    )
    spin(
        [
            (0.094, 0.188),
            (0.105, 0.205),
            (0.109, 0.239),
            (0.109, 0.251),
            (0.106, 0.273),
        ],
        "Tyre",
        "282727",
    )
    for r in (0.208, 0.221, 0.253, 0.267, 0.281):
        spin([(0.103, r - 0.002), (0.111, r), (0.103, r + 0.002)], "Rubber", "2e2c29")
    for y in (-0.061, -0.023, 0.023, 0.061):
        spin(
            [
                (y - 0.013, R - 0.003),
                (y - 0.011, R + 0.001),
                (y + 0.011, R + 0.001),
                (y + 0.013, R - 0.003),
            ],
            "Tyre",
            "393934",
        )
    spin(
        [
            (-0.087, 0.18),
            (0.087, 0.186),
            (0.099, 0.202),
            (0.108, 0.203),
            (0.111, 0.189),
            (0.102, 0.18),
            (0.093, 0.172),
            (0.072, 0.164),
            (0.058, 0.161),
            (-0.091, 0.156),
        ],
        "Alloy",
        "b3b2ae",
    )
    spin(
        [(0.086, 0.16), (0.09, 0.175), (0.106, 0.179), (0.109, 0.181)],
        "Steel",
        "7d7e79",
    )
    spin(
        [
            (0.094, 0.069),
            (0.103, 0.074),
            (0.112, 0.073),
            (0.116, 0.068),
            (0.114, 0.061),
            (0.098, 0.051),
            (0.118, 0.034),
            (0.121, 0.006),
        ],
        "Alloy",
        "c4c3bd",
    )
    spin(
        [(0.109, 0.19), (0.114, 0.191), (0.114, 0.195), (0.108, 0.196)],
        "Chrome",
        CHROME,
    )

    def disc(y0, y1, r, s, c, sides=24, dx=0, dz=0):
        g.tube(
            (x + dx, dy + k * y0, 0.308 + dz),
            (x + dx, dy + k * y1, 0.308 + dz),
            r,
            s,
            c,
            sides,
            True,
        )

    disc(-0.077, 0.011, 0.181, "Iron", "41433d", 46)
    disc(-0.008, 0.031, 0.137, "Steel", "6c6660", 48)
    for r in [0.079, 0.11, 0.124, 0.128]:
        spin([(0.031, r - 0.0006), (0.032, r + 0.0006)], "Iron", "4b463f")
    g.box(
        [x + 0.112, dy + k * 0.034, 0.348],
        [0.049, 0.042, 0.105],
        "Iron",
        "75584c",
        0.01,
        R=maty(-21),
    )
    disc(0.019, 0.1, 0.076, "Alloy", "a4a39c", 38)
    disc(0.115, 0.127, 0.032, "Chrome", "d3d3cc", 32)
    disc(0.124, 0.129, 0.027, "Enamel", "7d7d75", 28)
    disc(0.128, 0.13, 0.022, "Alloy", "b7b4aa", 24)
    # Swept alloy spokes, deep sockets and a separate brake rotor. The inner cup
    # does not fill the openings. Cross-section shoulders turn the reflection.
    for i in range(5):
        angle = 2 * pi * i / 5 + 0.11 + (x > 0) * 0.31
        ux, uz = cos(angle), sin(angle)
        for h0, h1, r, m, c, n in [
            (0.097, 0.119, 0.016, "Steel", "58564c", 16),
            (0.113, 0.121, 0.014, "Rubber", "232220", 16),
            (0.12, 0.131, 0.0092, "Chrome", "d6d2c7", 6),
            (0.129, 0.133, 0.0062, "Steel", "969188", 6),
        ]:
            disc(h0, h1, r, m, c, n, ux * 0.0526, uz * 0.0526)
        t = angle + pi / 5
        profile = np.array(
            [
                [-1.0, -0.034],
                [-1.0, -0.011],
                [-0.91, -0.005],
                [-0.61, -0.001],
                [0.0, 0.0],
                [0.73, -0.003],
                [0.934, -0.007],
                [1.0, -0.011],
                [1.0, -0.034],
                [-1.0, -0.034],
            ]
        )
        strip = []
        for r, b, h in [
            (0.058, 0.033, 0.108),
            (0.072, 0.035, 0.116),
            (0.082, 0.03, 0.12),
            (0.105, 0.024, 0.119),
            (0.135, 0.022, 0.113),
            (0.148, 0.024, 0.109),
            (0.161, 0.03, 0.104),
            (0.171, 0.035, 0.102),
            (0.181, 0.039, 0.102),
        ]:
            angle1 = t + (r - 0.07) * 0.8
            dx = cos(angle1) * r - sin(angle1) * profile[:, 0] * b
            dz = sin(angle1) * r + cos(angle1) * profile[:, 0] * b
            strip.append(
                np.stack([x + dx, dy + k * (h + profile[:, 1]), 0.308 + dz], -1)
            )
        g.sheet(np.array(strip)[::k], "Alloy", "bbb9b4")
    for j in range(22):
        t = pi * j / 11.0
        disc(0.03, 0.032, 0.0038, "Shadow", "2f302d", 8, 0.114 * cos(t), 0.114 * sin(t))
    a1 = 0.88 + (x > 0) * 1.68
    disc(0.101, 0.123, 0.006, "Rubber", "333230", 10, 0.167 * cos(a1), 0.167 * sin(a1))
    # Raised sidewall lettering cast directly onto the tyre.
    if k < 0 or x < 0:
        from .letters import paths

        for text, start in [("185/70 R14", 1.881), ("RADIAL", -1.698)]:
            for j, char in enumerate(text):
                if not char.strip():
                    continue
                angle = start + 0.261 * k - (j - (len(text) - 1) * 0.5) * 0.076 * k
                for xy, face, rings in paths(char, "en"):
                    r = 0.238 + xy[:, 1] * 0.019
                    u = angle - k * xy[:, 0] * 0.069
                    a0 = np.c_[
                        x + r * np.cos(u),
                        np.full(len(r), dy + k * 0.1101),
                        0.308 + r * np.sin(u),
                    ]
                    g.raw(a0, face, "Tyre", "474743")
    for i in range(59):
        a0 = 2 * pi * i / 59
        for side in [-1, 1]:
            q = np.array(
                [x + 0.311 * cos(a0), dy + side * 0.047, 0.308 + 0.311 * sin(a0)]
            )
            if q[2] < 0.011:
                continue
            g.box(
                q,
                (0.003, 0.088, 0.007),
                "Rubber",
                "272624",
                R=maty(-np.rad2deg(a0)) @ matx(side * 21),
            )
    # Side wall ribs and small raised legends without outside tyre assets.
    for i in range(90):
        a0 = 2 * pi * i / 90
        dx = 0.274 * cos(a0)
        dz = 0.274 * sin(a0)
        g.box(
            [x + dx, dy + k * 0.107, 0.308 + dz],
            [0.011, 0.002, 0.003],
            "Tyre",
            "33332d",
            R=maty(-np.rad2deg(a0)),
        )
    g.box(
        [x - 0.349, k * 0.747, 0.211], [0.024, 0.229, 0.192], "Rubber", "262624", 0.008
    )


def width(x):
    return np.interp(
        x,
        [
            -2.29,
            -2.28,
            -2.26,
            -2.21,
            -2.12,
            -1.89,
            -1.4,
            -0.67,
            0.27,
            1.1,
            1.534,
            2,
            2.146,
            2.192,
            2.233,
        ],
        [
            0.65,
            0.721,
            0.778,
            0.818,
            0.839,
            0.853,
            0.868,
            0.861,
            0.863,
            0.875,
            0.869,
            0.846,
            0.829,
            0.798,
            0.723,
        ],
    )


def belt(x):
    return np.interp(
        x,
        [
            -2.28,
            -2.236,
            -2.21,
            -2.13,
            -1.693,
            -1.24,
            -0.5,
            0.5,
            1.00,
            1.68,
            2.14,
            2.241,
        ],
        [
            0.787,
            0.832,
            0.838,
            0.849,
            0.884,
            0.901,
            0.886,
            0.861,
            0.843,
            0.805,
            0.763,
            0.724,
        ],
    )


def side_skin(g, k):
    # The lower edge climbs over each actual wheel aperture. No solid slab behind the tyres.
    x = np.sort(
        np.unique(
            np.r_[
                np.linspace(-2.274, 2.213, 63),
                -2.26,
                -2.23,
                -2.21,
                -2.145,
                -2.244,
                2.18,
                2.206,
                *[u + 0.364 * np.cos(np.linspace(0, pi, 39)) for u in AXLES],
            ]
        )
    )
    w = width(x)
    z = belt(x)
    low = np.maximum(0.165, 0.184 + 0.018 * np.cos(x * 3.441))
    for t in AXLES:
        a = np.sqrt(np.maximum(0, 0.364**2 - (x - t) ** 2))
        low = np.where(abs(x - t) <= 0.3641, 0.309 + a, low)
    lip = np.minimum(0.655, low + 0.031)
    skin = np.stack(
        [
            np.c_[x, k * (w - 0.059), low],
            np.c_[x, k * (w - 0.014), low + 0.012],
            np.c_[x, k * w, (low * 0.72 + 0.28 * z)],
            np.c_[x, k * (w + 0.006), low * 0.51 + z * 0.49],
            np.c_[x, k * (w + 0.001), low * 0.23 + z * 0.77],
            np.c_[x, k * (w - 0.011), z - 0.029],
            np.c_[x, k * (w - 0.017), z - 0.011],
            np.c_[x, k * (w - 0.039), z + 0.005],
            np.c_[x, k * (w - 0.079), z + 0.009],
        ]
    )
    g.sheet(skin[::-k], "Taxi", RED)
    for t in AXLES:
        thetas = np.linspace(0, pi, 43)
        x0 = t + 0.364 * np.cos(thetas)
        z0 = 0.309 + 0.364 * np.sin(thetas)
        w0 = width(x0)
        lower = np.stack(
            [
                np.c_[x0, k * (w0 - 0.042), z0 - 0.001],
                np.c_[x0, k * (w0 - 0.22), z0 + 0.007],
            ]
        )
        g.sheet(lower, "Rubber", "191c1b")
        lip = []
        for r, d in [
            (0.353, -0.032),
            (0.356, -0.006),
            (0.363, 0.004),
            (0.373, 0.003),
            (0.385, -0.006),
            (0.407, -0.006),
        ]:
            p = t + r * np.cos(thetas)
            h = 0.309 + r * np.sin(thetas)
            lip.append(np.c_[p, k * (width(p) + d), h])
        g.sheet(np.array(lip)[::k], "Taxi", RED)
        for j in [-1, 1]:
            u = t + j * 0.357
            g.box(
                [u, k * (width(u) - 0.038), 0.265],
                [0.04, 0.062, 0.171],
                "Taxi",
                RED,
                0.014,
            )
    for a, b in [(-2.183, -1.752), (-0.968, 0.981), (1.75, 2.113)]:
        x1 = along(a, b, 0.076)
        z = 0.411 - 0.01 * x1
        for r, y, c, surf in [
            (0.057, 0.006, "2c2927", "Rubber"),
            (0.044, 0.01, "464340", "PVC"),
            (0.009, 0.026, "a29786", "Chrome"),
        ]:
            zz = z if r > 0.01 else z + 0.044
            grid = []
            for u, v in [(-0.99, -0.01), (-0.79, 0.001), (0.76, 0.001), (0.97, -0.01)]:
                grid.append(np.c_[x1, k * (width(x1) + v + y), zz + r * u])
            g.sheet(np.stack(grid)[::-k], surf, c)
    z0 = np.linspace(-1.431, 1.071, 27)
    g.pipe(
        np.c_[z0, k * (width(z0) - 0.019), belt(z0) - 0.005],
        0.014,
        "Chrome",
        "95968e",
        7,
    )
    g.pipe(
        np.c_[z0, k * (width(z0) - 0.038), belt(z0) + 0.014], 0.019, "Rubber", RUBBER, 7
    )
    for line in [
        [
            (-1.152, 0.906),
            (-1.077, 0.796),
            (-1.042, 0.742),
            (-0.845, 0.443),
            (-0.779, 0.236),
            (-0.71, 0.216),
            (0.829, 0.21),
            (0.897, 0.25),
            (0.966, 0.72),
            (0.937, 0.855),
        ],
        [(-0.127, 0.901), (-0.134, 0.745), (-0.154, 0.52), (-0.165, 0.211)],
    ]:
        coords = []
        for (x0, z0), (x1, z1) in zip(line, line[1:]):
            for t in np.linspace(0, 1, 13, endpoint=False):
                u = x0 + t * (x1 - x0)
                h = z0 + t * (z1 - z0)
                low = np.maximum(0.165, 0.184 + 0.018 * np.cos(u * 3.441))
                for axle in AXLES:
                    if abs(u - axle) < 0.364:
                        low = 0.309 + np.sqrt(0.364**2 - (u - axle) ** 2)
                top = belt(u)
                e = np.interp(
                    h,
                    [
                        low,
                        low + 0.012,
                        low * 0.72 + top * 0.28,
                        low * 0.51 + top * 0.49,
                        low * 0.23 + top * 0.77,
                        top - 0.029,
                        top - 0.011,
                        top + 0.005,
                    ],
                    [-0.059, -0.014, 0, 0.006, 0.001, -0.011, -0.017, -0.039],
                )
                coords.append([u, k * (width(u) + e + 0.0004), h])
        g.pipe(coords, 0.0034, "Rubber", "4b1211", 5)
    for x in [-0.908, -0.023]:
        y = k * (width(x) + 0.009)
        z = 0.765 - 0.02 * x
        g.box([x, y, z], [0.189, 0.023, 0.075], "Rubber", RUBBER, 0.009)
        g.box(
            [x, y + 0.012 * k, z + 0.009], [0.176, 0.03, 0.042], "Chrome", CHROME, 0.014
        )
        g.box([x, y + 0.029 * k, z + 0.006], [0.155, 0.006, 0.014], "Iron", "272a27")
        g.tube(
            (x + 0.059, y, z - 0.018),
            (x + 0.059, y + 0.023 * k, z - 0.018),
            0.009,
            "Chrome",
            CHROME,
            9,
            True,
        )
    if k == 1:
        g.box([-1.593, 0.867, 0.737], [0.214, 0.011, 0.158], "Rubber", "591e1a", 0.005)
        g.box([-1.593, 0.873, 0.737], [0.207, 0.012, 0.148], "Taxi", RED, 0.006)


def line(g, points, r, s, c, n=7):
    g.pipe(points, r, s, c, n)


def deck(g, k):
    # front bonnet or rear trunk lid. Tight rolling shoulder and stamped central crease.
    cuts = (
        (
            [
                -2.276,
                -2.268,
                -2.242,
                -2.209,
                -2.114,
                -1.981,
                -1.79,
                -1.611,
                -1.412,
                -1.255,
            ],
            [0.819, 0.857, 0.89, 0.917, 0.924, 0.93, 0.939, 0.944, 0.951, 0.945],
        )
        if k == -1
        else (
            [0.89, 1.074, 1.27, 1.52, 1.878, 2.107, 2.171, 2.201, 2.219],
            [0.888, 0.891, 0.883, 0.866, 0.839, 0.812, 0.806, 0.79, 0.739],
        )
    )
    x = np.array(cuts[0])
    h = np.array(cuts[1])
    w = width(x) - 0.038
    a = np.linspace(-1, 1, 31)
    z = belt(x)
    grid = []
    for val in a:
        v = (abs(val)) ** 5.9
        zz = (
            h
            - (h - z - 0.005) * v
            + 0.0016 * np.exp(-(((abs(val) - 0.71) / 0.041) ** 2))
        )
        grid.append(np.c_[x, w * val, zz])
    g.sheet(np.stack(grid), "Taxi", RED)
    for sign in (-1, 1):
        for d, r, c in [(0.826, 0.0037, "461916"), (0.849, 0.002, "ea5440")]:
            g.pipe(
                np.c_[x, w * d * sign, h - (h - z - 0.005) * d**5.9 + 0.001],
                r,
                "Taxi" if d > 0.84 else "Rubber",
                c,
                6,
            )
    if k == -1:
        g.tube(
            [-1.928, -0.188, 0.925],
            [-1.928, -0.188, 0.979],
            (0.022, 0.013),
            "Rubber",
            RUBBER,
            10,
            True,
        )
        g.tube(
            [-1.928, -0.188, 0.971],
            [-1.967, -0.187, 1.259],
            (0.0054, 0.0031),
            "Iron",
            "343234",
            7,
        )
        g.tube(
            [-1.967, -0.187, 1.259],
            [-2.047, -0.174, 1.757],
            (0.0031, 0.0016),
            "Iron",
            "353638",
            6,
        )


def wheelbase(g, simple=False):
    g.box([0, 0, 0.265], [4.49, 1.16, 0.172], "Iron", "202226", 0.051)
    g.box([-0.082, 0, 0.518], [2.621, 1.357, 0.496], "Iron", "252424", 0.072)
    for x in AXLES:
        g.tube(
            [x, -0.861, 0.305], [x, 0.861, 0.305], 0.076, "Steel", "474742", 12, True
        )
        for k in [-1, 1]:
            if not simple:
                wheel(g, x, k)
            else:
                red_wheel(g, x, k, 28)
    for k in [-1, 1]:
        side_skin(g, k)
        deck(g, k)
        # moulded black bumpers returned into the body, with two raised edge beads
        x = 2.209 * k
        g.box([x, 0, 0.431], [0.211, 1.741, 0.217], "Rubber", "252525", 0.081)
        g.box([x, 0, 0.248], [0.151, 1.665, 0.18], "Taxi", "981318", 0.056)
        for j in [-1, 1]:
            g.box(
                [2.051 * k, j * 0.841, 0.443],
                [0.423, 0.092, 0.193],
                "Rubber",
                "292929",
                0.036,
            )
            g.box(
                [2.026 * k, j * 0.874, 0.418],
                [0.402, 0.024, 0.021],
                "Vinyl",
                "1a1a1b",
                0.007,
            )
        for z in [0.37, 0.503]:
            g.box([k * 2.314, 0, z], [0.012, 1.57, 0.011], "Vinyl", "1d1e1d", 0.005)
        g.box([2.147 * k, 0, 0.666], [0.202, 1.553, 0.296], "Taxi", PANEL, 0.057)
        g.box([0, k * 0.797, 0.203], [1.966, 0.098, 0.124], "Taxi", PANEL, 0.026)
        # The bumper wraps behind the wheel arch, exposing a strip of mud flap.
        g.box(
            [-1.959, k * 0.794, 0.242], [0.458, 0.108, 0.161], "Taxi", "99151b", 0.026
        )
        g.box(
            [-1.785, k * 0.772, 0.199], [0.047, 0.164, 0.237], "Rubber", "242321", 0.017
        )
        g.box([1.795, k * 0.798, 0.26], [0.086, 0.083, 0.155], "Taxi", PANEL, 0.021)
        g.box([0, k * 0.808, 0.156], [1.898, 0.089, 0.039], "Rubber", RUBBER, 0.012)
    g.tube([-2.038, 0.572, 0.201], [-2.357, 0.573, 0.165], 0.041, "Steel", "5f5e59", 14)
    g.tube(
        [-2.041, 0.572, 0.201],
        [-2.351, 0.573, 0.165],
        0.036,
        "Iron",
        "131314",
        14,
        True,
    )
    g.tube([-2.32, 0.572, 0.169], [-2.358, 0.573, 0.165], 0.043, "Chrome", "8d9087", 16)


def canopypoint(x, k, t):
    # Most cab windows tilt inwards with a mild convex roll. t=0 sill, t=1 rain gutter.
    z = (1 - t) * (belt(x) + 0.026) + t * (1.428 - 0.048 * (x + 0.174) ** 2)
    y = (0.801 - 0.012 * np.cos(x * pi)) * (1 - t) + 0.657 * t + 0.025 * np.sin(pi * t)
    return np.array([x, y * k, z])


def cabin(g):
    # thin steel roof, rounded longitudinal gutters and windscreen returns
    u = np.linspace(-1.013, 0.541, 23)
    v = np.array(
        [
            -1,
            -0.995,
            -0.98,
            -0.95,
            -0.84,
            -0.66,
            -0.4,
            0,
            0.4,
            0.66,
            0.84,
            0.95,
            0.98,
            0.995,
            1,
        ]
    )
    grid = []
    for s in v:
        z = 1.526 - (u + 0.166) ** 2 * 0.067 - 0.027 * s**2 - 0.077 * abs(s) ** 12
        grid.append(np.c_[u, s * (0.678 - 0.04 * (u + 0.183) ** 2), z])
    g.sheet(np.array(grid), "Taxi", SILVER)
    g.box([-0.219, 0, 1.428], [1.445, 1.267, 0.062], "Cloth", "817b6c", 0.028)
    for k in [-1, 1]:
        # crowned front and rear screens; long sloping C-pillars retain silver finish.
        def screen(v, t, k=k):
            a = -1.321 if k < 0 else 1.068
            b = -0.938 if k < 0 else 0.48
            x = a * (1 - t) + b * t + k * (1 - v * v) * (0.113 - 0.079 * t)
            z = (
                (0.937 if k < 0 else 0.881) * (1 - t)
                + 1.469 * t
                - 0.024 * v * v
                + 0.022 * np.sin(t * pi)
            )
            y = v * (0.731 - 0.127 * t)
            return np.array([x, y, z])

        us = np.linspace(-1, 1, 25)
        ts = np.linspace(0, 1, 13)
        q = np.array([[screen(v, t) for v in us] for t in ts])
        g.sheet(q[::k], "Glass", "5b6a6e")
        for j in (0, -1):
            g.pipe(q[j], 0.019, "Rubber", "292929", 7)
        for j in (-1, 1):
            edge = np.array([screen(j, t) for t in ts])
            xs = (-1.431, -0.994) if k < 0 else (1.091, 0.488)
            outer = np.array(
                [canopypoint(xs[0] * (1 - t) + xs[1] * t, j, t) for t in ts]
            )
            bridge = np.stack(
                [
                    edge,
                    edge + [0.013 * k, 0.018 * j, 0.009],
                    (edge + outer) / 2 + [0.014 * k, 0.023 * j, 0.013],
                    outer,
                ],
                1,
            )
            g.sheet(bridge[:: (j * k)], "Taxi", SILVER)
            g.pipe(edge, 0.018, "Rubber", "262427", 8)
            g.pipe(edge + [0.014 * k, 0.014 * j, -0.001], 0.007, "Chrome", "aba99e", 6)
            g.pipe(outer, 0.021 if k < 0 else 0.016, "Taxi", SILVER, 10, True)
            # Deep painted return under the gutters. Protect the cabin silhouette at grazing incidence.
            inside = outer.copy()
            inside[:, 2] -= 0.036
            inside[:, 1] -= j * 0.03
            g.sheet(np.stack([outer, inside]), "Taxi", SILVER)
            end = np.array([screen(v, 1) for v in np.linspace(-1, 1, 21)])
            top = end.copy()
            top[:, 0] = -1.012 if k < 0 else 0.54
            top[:, 2] = 1.489 - 0.028 * (top[:, 1] / 0.644) ** 4
            if j == 1:
                g.sheet(np.stack([end, top]), "Taxi", SILVER)
        if k == -1:
            for t in np.linspace(0.12, 0.821, 11):
                trace = np.array([screen(v, t) for v in np.linspace(-0.936, 0.936, 14)])
                g.pipe(trace + [-0.002, 0, 0], 0.00084, "Copper", "664734", 4)
        else:
            # Articulated blades follow the convex glass, parked above the scuttle.
            for v0, v1, root, dt in [
                (-0.937, -0.032, -0.161, 0.014),
                (-0.091, 0.847, 0.814, 0.0),
            ]:
                p = screen(root, 0.012)
                g.tube(
                    p + [0.0, 0.0, -0.026],
                    p + [0.01, 0.0, 0.021],
                    0.017,
                    "Iron",
                    "3c3a36",
                    9,
                    True,
                )

                def blade(s, h):
                    v = v0 + (v1 - v0) * s
                    return screen(v, 0.098 + dt + 0.046 * (1.0 - s)) + [
                        0.707 * h,
                        0.0,
                        0.707 * h,
                    ]

                u = np.linspace(0, 1, 17)
                g.pipe([blade(f, 0.0055) for f in u], 0.0059, "Rubber", "202323", 6)
                g.pipe([blade(f, 0.014) for f in u], 0.0052, "Steel", "333431", 7)
                for a in [0.0, 0.46]:
                    g.pipe(
                        [
                            blade(a + 0.02, 0.012),
                            blade(a + 0.12, 0.021),
                            blade(a + 0.336, 0.021),
                            blade(a + 0.48, 0.012),
                        ],
                        0.0036,
                        "Iron",
                        BLACK,
                        6,
                    )
                g.pipe(
                    [
                        blade(0.187, 0.023),
                        blade(0.336, 0.031),
                        blade(0.661, 0.031),
                        blade(0.774, 0.022),
                    ],
                    0.0046,
                    "Iron",
                    BLACK,
                    6,
                )
                g.pipe(
                    [
                        p + [0.009, 0, 0.023],
                        blade(0.815, 0.046),
                        blade(0.62, 0.043),
                        blade(0.512, 0.033),
                    ],
                    0.0067,
                    "Iron",
                    "302f2f",
                    7,
                )
            for v, colour in [
                (-0.792, "bed0d9"),
                (-0.576, "ddd4ae"),
                (-0.351, "d8ddca"),
            ]:
                q = np.array(
                    [
                        [
                            screen(v + xx, t) - [0.011, 0.0, 0.0]
                            for xx in (-0.095, 0.095)
                        ]
                        for t in (0.754, 0.875)
                    ]
                )
                g.sheet(q, "Paper", colour)
                for j in range(3):
                    p = screen(v - 0.064, 0.815 - 0.019 * j)
                    r = screen(v + 0.064, 0.815 - 0.019 * j)
                    g.tube(
                        p + [-0.009, 0.0, 0.0],
                        r + [-0.009, 0.0, 0.0],
                        0.00145,
                        "Ink",
                        "636964",
                        5,
                    )
                g.tube(
                    screen(v - 0.091, 0.856) - [0.009, 0.0, 0.0],
                    screen(v + 0.091, 0.856) - [0.009, 0.0, 0.0],
                    0.003,
                    "Ink",
                    "456481",
                    6,
                )
        # side windows with their own surround and quarter lights
        panes = [
            (-1.229, -0.898, -0.85, -0.796),
            (-0.821, -0.793, -0.192, -0.204),
            (-0.106, -0.115, 0.989, 0.405),
        ]
        for a, b, c, d in panes:
            q = []
            for t in np.linspace(0.0, 1.0, 11):
                row = np.linspace(a * (1 - t) + b * t, c * (1 - t) + d * t, 10)
                q.append(np.array([canopypoint(x, k, t) for x in row]))
            q = np.array(q)
            g.sheet(q[::-k], "Glass", GLASS)
            for j in [0, -1]:
                for r in (q[j], q[:, j]):
                    g.pipe(r, 0.017, "Rubber", "1c2123", 7)
                    g.pipe(r + [0.0, 0.012 * k, 0.005], 0.008, "Chrome", "989997", 7)
        for a, b, c, d in [
            (-1.451, -1.013, -1.222, -0.897),
            (-0.209, -0.224, -0.094, -0.105),
            (0.98, 0.396, 1.096, 0.521),
        ]:
            q = np.array(
                [
                    [
                        canopypoint(x, k, t)
                        for x in np.linspace(
                            a * (1 - t) + b * t, c * (1 - t) + d * t, 8
                        )
                    ]
                    for t in np.linspace(0, 1, 13)
                ]
            )
            g.sheet(q[::-k], "Taxi", SILVER)
        sill = np.array([canopypoint(x, k, 0) for x in np.linspace(-1.432, 1.035, 35)])
        g.pipe(sill, 0.027, "Rubber", "1b1c1c", 8)
        g.pipe(sill + [0, k * 0.023, 0.012], 0.009, "Chrome", CHROME, 7)
        line(
            g,
            [
                [
                    x,
                    k * (0.664 - 0.014 * (x + 0.256) ** 2),
                    1.436 - 0.052 * (x + 0.151) ** 2,
                ]
                for x in np.linspace(-0.992, 0.481, 30)
            ],
            0.019,
            "Taxi",
            SILVER,
            9,
        )
        g.tube(
            [0.834, k * 0.778, 0.934],
            [0.833, k * 0.919, 0.947],
            (0.038, 0.028),
            "Rubber",
            RUBBER,
            9,
            True,
        )
        g.box(
            [0.833, k * 0.916, 0.986],
            [0.136, 0.21, 0.129],
            "Vinyl",
            "242426",
            0.049,
            R=matz(13 * k),
        )
        g.box(
            [0.771, k * 0.898, 0.989],
            [0.013, 0.171, 0.097],
            "Mirror",
            "949c9f",
            0.005,
            R=matz(13 * k),
        )


def inside(g):
    fabric = "373634"
    g.box([-0.848, 0, 0.802], [0.786, 1.438, 0.132], "Vinyl", "3f4141", 0.046)
    g.box([-0.21, 0, 0.523], [2.51, 1.467, 0.391], "Vinyl", "232427", 0.074)
    g.box([0.766, 0, 0.832], [0.634, 1.502, 0.141], "Vinyl", "43413d", 0.059)
    g.box([0.578, -0.319, 0.882], [0.461, 0.564, 0.14], "Vinyl", "302f2b", 0.067)
    # Side bolsters, grab handles and window cranks.
    for k in (-1, 1):
        g.box(
            [-0.117, k * 0.751, 0.77], [2.377, 0.084, 0.293], "Vinyl", "4e4c43", 0.021
        )
        g.box(
            [-0.146, k * 0.735, 1.148], [0.087, 0.069, 0.487], "Cloth", "5d5e59", 0.024
        )
        g.pipe(
            [
                [0.121, k * 0.617, 1.39],
                [0.121, k * 0.604, 1.348],
                [-0.036, k * 0.612, 1.348],
                [-0.036, k * 0.614, 1.393],
            ],
            0.012,
            "PVC",
            "a59d8e",
            6,
        )
        for i, x in enumerate([-0.836, 0.155]):
            y = k * 0.361
            g.box([x, y, 0.584], [0.518, 0.568, 0.241], "Cloth", fabric, 0.116)
            g.box(
                [x - 0.205, y, 0.842],
                [0.166, 0.588, 0.513],
                "Cloth",
                fabric,
                0.077,
                R=maty(-9.5),
            )
            for v in [-1, 1]:
                g.box(
                    [x - 0.16, y + v * 0.242, 0.854],
                    [0.164, 0.105, 0.494],
                    "Vinyl",
                    "363737",
                    0.047,
                    R=maty(-10),
                )
                g.tube(
                    (x - 0.231, y + v * 0.078, 0.998),
                    (x - 0.246, y + v * 0.078, 1.196),
                    0.009,
                    "Chrome",
                    CHROME,
                    8,
                )
            g.box(
                [x - 0.255, y, 1.161 - 0.039 * (1 - i)],
                [0.134, 0.274, 0.174],
                "Cloth",
                "343534",
                0.066,
                R=maty(-4),
            )
        g.tube(
            (-0.169, k * 0.717, 1.274),
            (0.03, k * 0.629, 0.673),
            0.017,
            "Rubber",
            "252426",
            6,
        )
    # Right-hand steering, meter, console, rear-view mirror.
    g.tube([0.665, -0.343, 0.686], [0.406, -0.344, 0.841], 0.057, "Rubber", TRIM, 9)
    ang = np.linspace(0, 2 * pi, 55)
    g.pipe(
        np.c_[
            0.411 + 0.059 * np.sin(ang),
            -0.344 + 0.183 * np.cos(ang),
            0.864 + 0.163 * np.sin(ang),
        ],
        0.018,
        "Vinyl",
        "252526",
        7,
    )
    g.box([0.419, -0.344, 0.86], [0.056, 0.139, 0.098], "Rubber", RUBBER, 0.019)
    for dy in (-0.166, 0.166):
        g.tube(
            (0.413, -0.344, 0.861),
            (0.411, -0.344 + dy, 0.855),
            0.016,
            "Iron",
            "55544e",
            6,
        )
    g.box([0.77, -0.038, 0.961], [0.087, 0.17, 0.095], "Vinyl", "333330", 0.009)
    g.box([0.715, -0.038, 0.963], [0.028, 0.124, 0.033], "Lens", "994031", 0.005)
    g.tube([0.521, 0, 1.415], [0.488, 0, 1.32], 0.012, "Iron", BLACK, 7)
    g.box([0.481, 0, 1.311], [0.064, 0.259, 0.083], "Vinyl", "1f201d", 0.024)
    g.box([0.451, 0, 1.315], [0.014, 0.246, 0.068], "Mirror", "a3a59f", 0.006)
    g.box([-1.236, 0, 0.909], [0.138, 0.247, 0.042], "Rubber", BLACK, 0.016)
    g.box([-1.308, 0, 0.913], [0.021, 0.215, 0.032], "Lens", "7e1e1a", 0.006)


def plate(g, k, x, z):
    col = "e7b532" if k == -1 else "ece9e1"
    w = 0.358 if k < 0 else 0.322
    g.box((x, 0, z), (0.036, w + 0.038, 0.25), "Rubber", "26221d", 0.015)
    g.box((x + k * 0.022, 0, z), (0.017, w + 0.013, 0.236), "Enamel", col, 0.007)
    im = Image.new("RGB", (344, 222), "#" + col)
    for text, rect0 in [("HK", (83, 13, 178, 90)), ("328", (46, 111, 253, 97))]:
        typeset(im, rect0, text, "181712", "en")
    g.picture(rect([x + k * 0.033, 0, z], w, 0.231, axis=[0, k, 0]), im, "Poster")
    for j in [-1, 1]:
        g.tube(
            (x, 0.145 * j, z + 0.071),
            (x + k * 0.04, 0.145 * j, z + 0.071),
            0.0082,
            "Steel",
            "5a5a48",
            7,
            True,
        )


def tail(g):
    # Stamped boot shutlines, garnish, undercut for two-line number plate and lamps.
    g.box([-2.237, 0, 0.694], [0.082, 1.247, 0.328], "Taxi", RED, 0.032)
    g.box([-2.247, 0, 0.836], [0.053, 1.319, 0.052], "Taxi", RED, 0.019)
    g.box([-2.276, 0, 0.678], [0.041, 0.454, 0.289], "Taxi", "931216", 0.016)
    for k in (-1, 1):
        g.box(
            [-2.239, k * 0.547, 0.682], [0.067, 0.111, 0.281], "Taxi", "af151a", 0.016
        )
        g.box([-2.283, k * 0.253, 0.698], [0.021, 0.031, 0.28], "Taxi", RED, 0.009)
        g.pipe(
            [
                [-2.281, k * 0.571, 0.532],
                [-2.283, k * 0.58, 0.766],
                [-2.243, k * 0.627, 0.852],
                [-2.138, k * 0.658, 0.879],
            ],
            0.0046,
            "Rubber",
            "401814",
            6,
        )
        # Refracting lens bands wrap from the rear into the rear quarter.
        for tag, z, r, c, d, offset in [
            ("Rubber", 0.68, 0.322, "231d1b", 0.156, 0.0),
            ("Lens", 0.61, 0.137, "991311", 0.165, -0.002),
            ("Reflector", 0.712, 0.069, "c4bdac", 0.166, -0.002),
            ("Lens", 0.783, 0.076, "bc5616", 0.166, 0.002),
        ]:
            yc = k * (0.717 + offset)
            g.box(
                [-2.209, yc, z],
                [d, 0.219, r],
                tag,
                c,
                0.023 if r > 0.1 else 0.013,
                R=matz(-k * 12),
            )
            if tag == "Rubber":
                continue
            for z0 in np.arange(z - r * 0.5 + 0.013, z + r * 0.5 - 0.006, 0.009):
                g.box(
                    [-2.291, yc + 0.013 * k, z0],
                    [0.004, 0.194, 0.0023],
                    tag,
                    tint(c, 0.68),
                    R=matz(-12 * k),
                )
            for u in np.arange(-0.078, 0.091, 0.012):
                g.box(
                    [-2.289 + 0.213 * u, yc + (u + 0.013) * k, z],
                    [0.005, 0.0024, r * 0.76],
                    tag,
                    tint(c, 1.13),
                )
        g.box(
            [-2.306, k * 0.708, 0.605],
            [0.009, 0.136, 0.046],
            "Reflector",
            "ad1816",
            0.003,
            R=matz(-12 * k),
        )
    plate(g, -1, -2.285, 0.664)
    g.box([-2.309, 0, 0.798], [0.046, 0.419, 0.033], "Chrome", CHROME, 0.014)
    g.tube([-2.291, 0, 0.795], [-2.339, 0, 0.795], 0.009, "Iron", "45463d", 8, True)
    a = np.linspace(0, 2 * pi, 31)
    g.pipe(
        np.c_[a * 0 - 2.281, 0.037 * np.cos(a), 0.853 + 0.018 * np.sin(a)],
        0.0031,
        "Chrome",
        CHROME,
        7,
    )
    g.tube([-2.285, 0.022, 0.855], [-2.285, -0.022, 0.855], 0.003, "Chrome", CHROME, 7)
    im = Image.new("RGB", (220, 141), "#ae1517")
    d = ImageDraw.Draw(im)
    d.pieslice((2, 4, 218, 259), 180, 360, fill="#086243", outline="#ddd9c4", width=5)
    typeset(im, (76, 23, 68, 22), "TAXI", "f2eedd", "en")
    typeset(im, (83, 50, 54, 50), "4", "f5f4ee", "en")
    typeset(im, (39, 104, 142, 22), "S E A T S", "f1eeea", "en")
    g.picture(rect((-2.282, 0.418, 0.638), 0.233, 0.139, axis=(0, -1, 0)), im, "Poster")
    im = Image.new("RGB", (167, 198), "#d5ddd7")
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((6, 5, 161, 190), radius=5, outline="#366084", width=7)
    typeset(im, (20, 24, 127, 38), "愛護環境", "2c5894", "sans")
    typeset(im, (18, 74, 130, 62), "LPG", "22648a", "en")
    typeset(im, (19, 144, 128, 26), "石 油 氣", "276d74", "sans")
    g.picture(
        rect((-2.283, -0.412, 0.676), 0.139, 0.177, axis=(0, -1, 0)), im, "Poster"
    )


def face(g):
    g.box([2.242, 0, 0.675], [0.076, 0.917, 0.269], "Chrome", "a6a598", 0.024)
    g.box([2.282, 0, 0.677], [0.016, 0.873, 0.23], "Rubber", BLACK, 0.006)
    for i in range(11):
        g.box(
            [2.294, 0, 0.577 + i * 0.0197],
            [0.01, 0.852, 0.0072],
            "Steel",
            "615c53",
            0.002,
        )
        g.box(
            [2.2991, 0, 0.579 + i * 0.0197], [0.003, 0.852, 0.00186], "Chrome", "bbb7ac"
        )
    for j in (-1, 1):
        g.tube(
            [2.289, 0.429 * j, 0.557],
            [2.289, 0.438 * j, 0.793],
            0.014,
            "Chrome",
            CHROME,
            9,
        )
    for j in np.linspace(-0.378, 0.378, 9):
        g.box([2.292, j, 0.672], [0.008, 0.006, 0.206], "Rubber", "343331")
    angle = np.linspace(0, pi * 2, 51)
    # Small unbranded enamel medallion with a stainless bezel.
    g.tube([2.29, 0, 0.695], [2.304, 0, 0.695], 0.041, "Enamel", "2a383e", 32, True)
    for r, h in ((0.058, 0.038), (0.047, 0.03)):
        g.pipe(
            np.c_[angle * 0 + 2.311, r * np.cos(angle), 0.695 + h * np.sin(angle)],
            0.004,
            "Chrome",
            "e3e1d6",
            7,
        )
    g.pipe(
        [[2.313, -0.026, 0.703], [2.316, 0, 0.68], [2.313, 0.026, 0.703]],
        0.0042,
        "Chrome",
        "ede9dd",
        7,
    )
    # Four-passenger cab accreditation disc suspended from the grille.
    g.tube(
        (2.292, 0.297, 0.676),
        (2.314, 0.297, 0.676),
        0.098,
        "Chrome",
        "ababa7",
        42,
        True,
    )
    g.tube(
        (2.312, 0.297, 0.676),
        (2.322, 0.297, 0.676),
        0.094,
        "Enamel",
        "0b674c",
        42,
        True,
    )
    im = Image.new("RGB", (222, 210), "#10684c")
    typeset(im, (36, 10, 153, 42), "TAXI", "e6e2cc", "en")
    typeset(im, (72, 58, 71, 94), "4", "f9f9ef", "en")
    typeset(im, (21, 165, 178, 38), "SEATS", "eee8de", "en")
    g.picture(rect((2.325, 0.297, 0.676), 0.136, 0.128, axis=(0, 1, 0)), im, "Face")
    g.pipe(
        np.c_[
            angle * 0 + 2.32,
            0.297 + 0.089 * np.cos(angle),
            0.676 + 0.089 * np.sin(angle),
        ],
        0.0022,
        "Steel",
        "e6e7d5",
        6,
    )
    for i in np.arange(-0.401, 0.402, 0.091):
        g.box([2.282, i, 0.229], [0.011, 0.011, 0.117], "Steel", "343332")
    g.box([2.286, 0, 0.239], [0.018, 0.861, 0.121], "Rubber", "171916", 0.008)
    for i in np.arange(-0.356, 0.36, 0.067):
        g.box([2.296, i, 0.241], [0.008, 0.009, 0.117], "Steel", "423f3f")
    for i in (0.21, 0.263):
        g.box([2.299, 0, i], [0.011, 0.867, 0.011], "Rubber", "2e302e", 0.004)
    for i in (-0.357, 0.357):
        g.tube(
            (2.301, i, 0.428), (2.324, i, 0.428), 0.022, "Rubber", "292928", 14, True
        )
    g.box([2.286, 0, 0.803], [0.021, 0.908, 0.025], "Chrome", "d0cdc0", 0.01)
    for k in (-1, 1):
        g.box([2.217, k * 0.63, 0.669], [0.106, 0.392, 0.255], "Rubber", RUBBER, 0.034)
        g.box(
            [2.269, k * 0.585, 0.672], [0.042, 0.276, 0.205], "Chrome", "c2bfaf", 0.016
        )
        g.box(
            [2.289, k * 0.585, 0.671],
            [0.012, 0.251, 0.181],
            "Reflector",
            "e6e5dd",
            0.005,
        )
        a = np.linspace(0, pi * 2, 30)
        u, v = np.meshgrid(a, np.linspace(0.08, 1.0, 13))
        g.sheet(
            np.stack(
                [
                    2.298 + 0.022 * v**2,
                    k * 0.585 + 0.124 * v * np.cos(u),
                    0.671 + 0.089 * v * np.sin(u),
                ],
                -1,
            ),
            "Chrome",
            "ede9e2",
        )
        g.tube(
            (2.292, k * 0.585, 0.671),
            (2.316, k * 0.585, 0.671),
            0.024,
            "Reflector",
            "dbd8b7",
            14,
            True,
        )
        g.box(
            (2.319, k * 0.585, 0.671), (0.017, 0.255, 0.187), "Glass", "bfc2b5", 0.007
        )
        for j in range(31):
            g.tube(
                (2.328, k * (0.464 + 0.0081 * j), 0.59),
                (2.328, k * (0.464 + 0.0081 * j), 0.754),
                0.0015,
                "Glass",
                "eae7df",
                5,
            )
        for j in range(4):
            g.box(
                (2.33, k * 0.585, 0.613 + j * 0.041),
                (0.004, 0.25, 0.002),
                "Glaze",
                "909992",
            )
        g.box([2.228, k * 0.769, 0.67], [0.116, 0.088, 0.197], "Lens", "805733", 0.027)
        g.box(
            [2.286, k * 0.769, 0.65],
            [0.012, 0.066, 0.048],
            "Reflector",
            "de7920",
            0.006,
        )
        g.box(
            [2.283, k * 0.567, 0.244], [0.032, 0.231, 0.117], "Rubber", "292627", 0.019
        )
        g.box([2.301, k * 0.567, 0.245], [0.016, 0.18, 0.079], "Steel", "caa873", 0.007)
        g.box([2.307, k * 0.567, 0.244], [0.011, 0.165, 0.061], "Lens", "ac6523", 0.004)
        for j in range(11):
            g.box(
                [2.313, k * (0.499 + j * 0.013), 0.244],
                [0.003, 0.004, 0.058],
                "Lens",
                "dd9845",
            )
        # Rounded corner lamp and moulding above and beneath the headlight.
        for j in np.arange(0.577, 0.764, 0.009):
            g.box([2.287, k * 0.768, j], [0.004, 0.075, 0.003], "Lens", "b57538")
        for j in [-1, 1]:
            g.tube(
                [2.302, k * 0.449, 0.67 + j * 0.111],
                [2.287, k * 0.724, 0.67 + j * 0.108],
                0.0068,
                "Chrome",
                CHROME,
                8,
            )
        for j in np.arange(0.601, 0.755, 0.024):
            g.box((2.33, k * 0.585, j), (0.002, 0.242, 0.0021), "Reflector", "cec6ae")
    plate(g, 1, 2.309, 0.377)


def writing(g):
    # translucent roof light with painted dark red labels on separate front and rear faces
    x = -0.076
    g.box((x, 0, 1.529), (0.244, 0.454, 0.046), "Rubber", BLACK, 0.017)
    g.box((x, 0, 1.547), (0.249, 0.461, 0.023), "Chrome", CHROME, 0.011)
    g.box((x, 0, 1.617), (0.185, 0.433, 0.142), "Lit", "dbd5bd", 0.024)
    img = Image.new("RGB", (454, 144), "#e3dec8")
    typeset(img, (34, 16, 386, 112), "TAXI", "b62c24", "en")
    for k in (-1, 1):
        g.picture(
            rect([x + k * 0.094, 0, 1.617], 0.416, 0.129, axis=(0, k, 0)), img, "Face"
        )
        board = Image.new("RGB", (328, 271), "#bb151b")
        chinese(board, (25, 18, 284, 131), "的士", "ebe9de", "ming")
        typeset(board, (24, 158, 282, 98), "TAXI", "f3f0dd", "roman")
        g.picture(
            rect((-0.461, k * 0.873, 0.607), 0.313, 0.242, axis=(-k, 0, 0)),
            board,
            "Decal",
        )
        plate0 = Image.new("RGB", (194, 244), "#dacea6")
        typeset(plate0, (10, 11, 174, 51), "車 費", "7e281b", "sans")
        for i, txt in enumerate(("市區的士", "首兩公里", "每二百米", "等候時間")):
            typeset(plate0, (9, 72 + i * 38, 173, 26), txt, "332623", "regular")
        g.picture(
            rect((1.031, 0.879 * k, 0.596), 0.128, 0.158, axis=(-k, 0, 0)),
            plate0,
            "Decal",
        )


def build():
    g = G(place())
    wheelbase(g)
    cabin(g)
    inside(g)
    tail(g)
    face(g)
    writing(g)
    yield "obstruction", "models/taxi", g
    # Full, mid and far models all share the same origin and the axle contact heights.
    g = G(place())
    wheelbase(g, True)
    cabin(g)
    writing(g)
    for k in (-1, 1):
        g.box(
            [2.26, k * 0.615, 0.673], [0.08, 0.343, 0.236], "Reflector", "d5d5ce", 0.013
        )
        g.box([-2.251, k * 0.591, 0.675], [0.085, 0.413, 0.23], "Lens", "ac2816", 0.016)
        plate(g, k, 2.31 * k, 0.403)
    yield "inst/parked-red-cab/1", "models/taxi-1", g
    g = G(place())
    for x in AXLES:
        for k in (-1, 1):
            red_wheel(g, x, k, 13)
    g.box((0, 0, 0.546), (4.56, 1.685, 0.636), "Taxi", RED, 0.119)
    for k in (-1, 1):
        g.box([2.256 * k, 0, 0.366], [0.123, 1.69, 0.179], "Rubber", BLACK, 0.042)
        g.box([2.27, k * 0.621, 0.65], [0.06, 0.348, 0.231], "Reflector", "d5d5ce")
        g.box([-2.244, k * 0.614, 0.647], [0.085, 0.398, 0.22], "Lens", "ac2816")
        g.box([-0.151, k * 0.814, 0.82], [2.83, 0.064, 0.047], "Enamel", BLACK)
        g.tube(
            [0.26, k * 0.798, 0.849],
            [0.174, k * 0.664, 1.441],
            0.042,
            "Enamel",
            BLACK,
            6,
        )
    lower = np.array(
        [
            [1.182, -0.806, 0.843],
            [1.182, 0.806, 0.843],
            [-1.601, 0.806, 0.85],
            [-1.601, -0.806, 0.85],
            [1.182, -0.806, 0.843],
        ]
    )
    upper = np.array(
        [
            [0.511, -0.661, 1.45],
            [0.511, 0.661, 1.45],
            [-0.988, 0.661, 1.45],
            [-0.988, -0.661, 1.45],
            [0.511, -0.661, 1.45],
        ]
    )
    g.sheet(np.stack([lower, upper]), "Glaze", "445155")
    g.box([-0.239, 0, 1.469], [1.599, 1.384, 0.095], "Enamel", SILVER, 0.029)
    g.box([-0.076, 0, 1.604], [0.232, 0.454, 0.161], "Lit", "dfd0b9")
    yield "inst/parked-red-cab/2", "models/taxi-2", g


def red_wheel(g, x, k, n):
    for a, b, r, c, m in (
        (0.657, 0.861, 0.307, RUBBER, "Tyre"),
        (0.858, 0.869, 0.191, "908d88", "Alloy"),
        (0.867, 0.876, 0.106, "797a78", "Steel"),
    ):
        g.tube([x, a * k, 0.308], [x, b * k, 0.308], r, m, c, n, True)
