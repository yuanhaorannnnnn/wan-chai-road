"""Five street emblems at the scale of the surrounding signwriters' work.
All dimensions in metres. No floating decals; the lamps are backed, wired and bolted."""

from math import pi
import numpy as np
import mapbox_earcut
from .letters import paths
from .mesh import tint

DARK = "383834"
SILVER = "94928a"
COLD = "d9ece1"
CHERRY = "a92520"
GOLD = "d8a660"
JADE = "156258"


def ellipse(x, z, r, b=None, count=48, lo=0.0, hi=2 * pi):
    a = np.linspace(lo, hi, count)
    return np.c_[x + r * np.cos(a), z + (r if b is None else b) * np.sin(a)]


class Blade:
    def __init__(self, g, x, y, z):
        self.g, self.x, self.y, self.z = g, x, y, z

    def point(self, uv, k, depth):
        u, v = np.array(uv).T
        return np.stack([u * 0 + self.x + k * depth, self.y + u * k, self.z + v], -1)

    def curve(self, points, k=1, d=0.186, r=0.016, col=COLD, s="Lit", closed=False):
        v = self.point(points, k, d)
        if closed:
            v = np.vstack((v, v[0]))
        self.g.pipe(v, r, s, col, 7)

    def laminate(self, xy, front=0.133, back=0.114, col=JADE, s="Enamel"):
        a = np.ascontiguousarray(xy, dtype="f8")
        f = mapbox_earcut.triangulate_float64(a, np.array([len(a)], "u4")).reshape(
            -1, 3
        )
        for k in [-1, 1]:
            v = self.point(a, k, front)
            self.g.raw(v, f, s, col)
            w = np.roll(v, -1, 0)
            d = [-k * (front - back), 0, 0]
            self.g.quads(np.stack([v, w, w + d, v + d], 1), "Alloy", tint(col, 0.55))

    def lettering(
        self, text, x, z, size, col, d=0.149, style="ming", surface="Enamel", neon=None
    ):
        for i, c in enumerate(text):
            m = x + size * 1.053 * (i - (len(text) - 1) * 0.5)
            for p, f, rings in paths(c, style):
                for k in [-1, 1]:
                    v = self.point([m, z] + p * size, k, d)
                    self.g.raw(v, f, surface, col)
                    for ring in rings:
                        a = self.point([m, z] + ring * size, k, d)
                        b = np.roll(a, -1, 0)
                        offset = np.array([-0.026 * k, 0, 0])
                        self.g.quads(
                            np.stack([a, b, b + offset, a + offset], 1),
                            "Enamel",
                            tint(col, 0.61),
                        )
                        if neon:
                            q = [m, z] + ring * size
                            self.curve(q, k, d + 0.008, 0.0077, neon, "Lit", True)

    def beam(self, start, end, drop=0.0):
        g, x, y, z = self.g, self.x, self.y, self.z
        for t in [start, end]:
            g.box(
                (x, (y - 0.271) / 2, z + t),
                (0.101, 0.271 - y, 0.103),
                "Iron",
                DARK,
                0.006,
            )
            g.box((x, -0.19, z + t), (0.296, 0.46, 0.434), "Iron", "545950", 0.016)
            g.tube(
                [x, y - 0.268, z + t], [x, -0.319, z + t + 0.53], 0.017, "Iron", DARK, 8
            )
            for k in (-1, 1):
                g.tube(
                    (x + k * 0.062, -0.246, z + t - 0.143),
                    (x + k * 0.19, -0.246, z + t - 0.143),
                    0.028,
                    "Steel",
                    SILVER,
                    6,
                    True,
                )
                g.tube(
                    (x + k * 0.09, -0.242, z + t + 0.158),
                    (x + k * 0.13, -0.242, z + t + 0.158),
                    0.019,
                    "Steel",
                    SILVER,
                    6,
                    True,
                )
        g.tube(
            (x - 0.025, -0.226, z + end + 0.901),
            (x - 0.015, y - 0.128, z + start + 0.016),
            0.014,
            "Steel",
            "806b5e",
            7,
        )
        g.box(
            (x, y, z + 0.5 * (start + end)),
            (0.101, 0.106, end - start + 0.092),
            "Iron",
            DARK,
            0.008,
        )
        g.box(
            (x, -0.583, z + start - 0.167),
            (0.231, 0.367, 0.243),
            "Iron",
            "787561",
            0.018,
        )
        p = np.linspace(0, 1, 14)
        g.pipe(
            np.stack(
                [
                    x + 0.118 + 0.027 * np.sin(p * 6),
                    -0.51 + (y + 0.51) * p,
                    z + start - 0.241 - 0.353 * np.sin(pi * p),
                ],
                -1,
            ),
            0.016,
            "Rubber",
            "282624",
            7,
        )

    def coin(self, r, z, col, metal, inset=0.0):
        g, x, y, h = self.g, self.x, self.y, self.z + z
        g.tube(
            (x - 0.108 + inset, y, h),
            (x + 0.108 - inset, y, h),
            r,
            "Alloy",
            metal,
            64,
            True,
        )
        g.tube(
            (x - 0.128 + inset, y, h),
            (x + 0.128 - inset, y, h),
            r - 0.041,
            "Enamel",
            col,
            64,
            True,
        )
        for k in [-1, 1]:
            for rr in [r - 0.062, r - 0.086]:
                self.curve(ellipse(0, z, rr), k, 0.14 - inset, 0.009, metal, "Steel")
            for a in np.arange(16) * pi / 8:
                yy, zz = y + (r - 0.018) * np.cos(a), h + (r - 0.018) * np.sin(a)
                g.tube(
                    (x + k * (0.097 - inset), yy, zz),
                    (x + k * (0.119 - inset), yy, zz),
                    0.009,
                    "Steel",
                    "c0b59c",
                    6,
                    True,
                )


def pawn(g, x, y, z, sg):
    a = Blade(g, x, y, z)
    a.beam(-0.486, 1.373)
    a.coin(0.982, -0.252, "90613d", "835439", 0.028)
    a.coin(0.865, -0.252, "155749", "d29a48")
    # Two mirrored copper wings and a crest cut from sheet metal above a round coin.
    outline = np.array(
        [
            [0.0, 1.517],
            [0.141, 1.692],
            [0.182, 1.453],
            [0.273, 1.316],
            [0.534, 1.583],
            [0.936, 1.729],
            [1.247, 1.695],
            [1.059, 1.502],
            [0.996, 1.299],
            [0.97, 1.162],
            [0.786, 1.178],
            [0.639, 1.114],
            [0.571, 0.949],
            [0.477, 0.934],
            [0.313, 0.792],
            [0.287, 0.642],
            [0.136, 0.697],
            [0.0, 0.512],
        ]
    )
    border = np.r_[outline, outline[-2:0:-1] * [-1, 1]]
    a.laminate(border, 0.123, -0.002, "98342b")
    a.laminate(border * [0.943, 0.914] + [0, 0.103], 0.136, 0.12, "ae402e")
    a.lettering("押", 0, -0.226, 1.189, "ffe0a2", 0.172, "ming", "Enamel", "f5c66d")
    a.lettering("信昌", 0, 1.228, 0.511, "e7c17d", 0.171, "kai")
    for k in (-1, 1):
        a.curve(ellipse(0, -0.252, 0.918, count=68), k, 0.149, 0.017, "f8844c")
        a.curve(ellipse(0, -0.252, 0.757, count=66), k, 0.15, 0.012, "e7ca81")
        a.curve(
            border * [0.97, 0.936] + [0, 0.077], k, 0.151, 0.017, "ff995c", "Lit", True
        )
        a.curve(ellipse(0, 0.884, 0.12, count=24), k, 0.157, 0.018, "e7c25e")
        for j in [-1, 1]:
            a.curve(
                np.array(
                    [[0.941, 1.498], [0.696, 1.386], [0.545, 1.233], [0.408, 1.123]]
                )
                * [j, 1],
                k,
                0.149,
                0.013,
                GOLD,
            )
            g.tube(
                [x + j * 0.041, y + j * 0.39, z + 1.653],
                [x + j * 0.041, y + j * 0.509, z + 1.236],
                0.018,
                "Copper",
                "9c8457",
                8,
            )
    g.box((x, y, z + 1.685), (0.151, 2.248, 0.127), "Iron", DARK, 0.011)


def glasses(g, x, y, z, sg):
    a = Blade(g, x, y, z)
    a.beam(-0.538, 0.385)
    for j in [-1, 1]:
        c = j * 0.579
        g.tube(
            [x - 0.079, y + c, z],
            [x + 0.079, y + c, z],
            0.488,
            "Glaze",
            "597e79",
            48,
            True,
        )
        for k in [-1, 1]:
            for r, d, t, m, col in (
                (0.501, 0.091, 0.051, "Alloy", GOLD),
                (0.498, 0.142, 0.022, "Lit", "ffd88b"),
                (0.425, 0.094, 0.014, "Enamel", "998351"),
            ):
                a.curve(ellipse(c, 0, r), k, d, t, col, m)
            a.curve(
                ellipse(c, 0, 0.379, count=20, lo=1.77, hi=2.64),
                k,
                0.109,
                0.012,
                "e6ece4",
            )
            a.curve(
                ellipse(c, 0, 0.347, count=12, lo=1.97, hi=2.49),
                k,
                0.11,
                0.006,
                "acbbbd",
            )
            a.curve(
                ellipse(0, 0, 0.136, 0.142, 14, 0, pi), k, 0.096, 0.041, GOLD, "Alloy"
            )
            a.curve(
                [(j * 0.996, 0.229), (j * 1.157, 0.309), (j * 1.197, 0.373)],
                k,
                0.07,
                0.046,
                GOLD,
                "Alloy",
            )
    g.box((x, y, z - 0.835), (0.205, 2.207, 0.494), "Powder", "164653", 0.083)
    a.lettering(sg.name, 0, -0.835, 0.412, "fbf1d7", 0.136, "sans", "Lit")


def clock(g, x, y, z, sg):
    a = Blade(g, x, y, z)
    a.beam(-0.474, 0.643)
    a.coin(0.881, 0.119, "efe6ce", "9f8548")
    for k in (-1, 1):
        for h in range(60):
            radial = np.array([np.sin(h * pi / 30), np.cos(h * pi / 30)])
            lines = [0, 0.119] + np.array([0.609 if h % 5 == 0 else 0.683, 0.726])[
                :, None
            ] * radial
            a.curve(lines, k, 0.135, 0.019 if h % 5 == 0 else 0.007, "393533", "Enamel")
        a.curve([(0, 0.119), (-0.331, 0.314)], k, 0.157, 0.033, "36362f", "Enamel")
        a.curve([(0, 0.119), (0.502, 0.411)], k, 0.171, 0.023, "353431", "Enamel")
        a.curve([(0.006, -0.453), (0, 0.223)], k, 0.185, 0.009, "b82315", "Enamel")
        g.tube(
            [x + k * 0.149, y, z + 0.119],
            [x + k * 0.19, y, z + 0.119],
            0.038,
            "Copper",
            "ac7242",
            12,
            True,
        )
    g.box((x, y, z - 1.09), (0.21, 2.04, 0.526), "Powder", "762823", 0.036)
    a.lettering(sg.name, 0, -1.09, 0.386, "ffcd73", 0.138, "ming", "Lit")


def cafe(g, x, y, z, sg):
    a = Blade(g, x, y, z)
    a.beam(-0.716, 0.554)
    body = ellipse(-0.039, 0.009, 0.711, 1.032, 61, 0.0, 2 * pi)[:-1]
    a.laminate(body, 0.11, -0.001, "78312b")
    for k in [-1, 1]:
        a.curve(ellipse(-0.039, 0.009, 0.677, 0.984), k, 0.124, 0.018, "eb8361")
        a.curve(
            [
                (-0.414, 0.483),
                (-0.327, 0.155),
                (-0.192, 0.056),
                (0.143, 0.056),
                (0.284, 0.157),
                (0.345, 0.483),
                (-0.414, 0.483),
            ],
            k,
            0.132,
            0.021,
            "f1d39f",
        )
        a.curve(
            ellipse(0.347, 0.335, 0.116, 0.115, 18, -1.67, 1.726),
            k,
            0.13,
            0.022,
            "e1b975",
        )
        a.curve(
            [(-0.51, 0), (-0.33, -0.034), (0.204, -0.034), (0.37, 0)],
            k,
            0.14,
            0.022,
            "f5d2a3",
        )
        for j in [-1, 0, 1]:
            a.curve(
                [
                    (j * 0.151 - 0.054, 0.558),
                    (j * 0.151 - 0.072, 0.623),
                    (j * 0.151 - 0.013, 0.689),
                    (j * 0.151 - 0.046, 0.752),
                ],
                k,
                0.139,
                0.014,
                "e89d69",
            )
    a.lettering(sg.name[:2], -0.039, -0.416, 0.431, "f4ce96", 0.149, "kai", "Lit")


def special(g, b, x, w, sg):
    spec = {
        "信昌押行": (pawn, 2.889, 9.507),
        "俊賢眼鏡": (glasses, 2.307, 6.613),
        "太平鐘錶": (clock, 2.569, 6.991),
        "金鳳茶餐廳": (cafe, 2.221, 6.306),
        "新都冰室": (cafe, 2.49, 6.464),
    }.get(sg.name)
    if not spec:
        return False
    f, depth, h = spec
    f(g, x + w * 0.121, -depth, h, sg)
    return True
