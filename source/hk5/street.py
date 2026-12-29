"""Side streets, retaining walls, playground, stepped pavement and connecting structure."""

import numpy as np
from math import pi
from tools.hk_pilot.alignment import frame, position, height
from tools.hk_pilot.street import MOUTHS
from .mesh import G, road, along, rect, tint
from .ground import path, mat
from .signs import street_name
from .shells import tower


def fence(g, a, b, y, level, top, cell=0.117):
    color = "46685b"
    length = b - a
    dx = np.linspace(a, b, round(length / 2.26) + 1)
    for x in dx:
        g.tube(
            (x, y, level - 0.05), (x, y, top + 0.07), 0.048, "Iron", "305948", 9, True
        )
        for z in [level + 0.108, top - 0.28]:
            g.tube((x, y, z), (x, y, z + 0.061), 0.061, "Iron", color, 8)
        g.box((x, y, level + 0.021), (0.161, 0.16, 0.061), "Steel", "43554a", 0.009)
    for z in (level + 0.067, (top + level) / 2, top):
        g.pipe([(x, y, z) for x in along(a, b, 0.58)], 0.032, "Iron", "4f7365", 7)
    # True chain-link: clipped diagonal lines woven through the galvanized frame.
    for u, v in zip(dx, dx[1:]):
        for slope in (-1, 1):
            for x in np.arange(u - top + level, v, cell):
                low = max(x, u)
                high = min(x + top - level, v)
                if high - low < 0.013:
                    continue
                z0 = level if slope == 1 else top
                y0 = y + 0.004 * slope
                g.tube(
                    (low, y0, z0 + (low - x) * slope),
                    (high, y0, z0 + (high - x) * slope),
                    0.0031,
                    "Iron",
                    color,
                    4,
                )


def divider_wall(g, a, b, y, top):
    ends = along(a, b, 1.32)
    for i, (left, r) in enumerate(zip(ends, ends[1:])):
        x = (left + r) / 2
        w = r - left
        g.box((x, y, top - 2.18), (w + 0.027, 0.458, 4.36), "Concrete", "857e70")
        g.box((x, y, top), (w - 0.01, 0.536, 0.142), "Kerb", "a7a294", 0.017)
        g.box((x, y - 0.241, top - 0.42), (w - 0.013, 0.046, 0.594), "Tile", "c5b8a5")
        g.box((x, y - 0.265, top - 0.109), (w + 0.005, 0.02, 0.064), "Grime", "6a645a")
        if i % 4 == 2:
            for k in [-1, 1]:
                g.box(
                    (x + k * 0.348, y - 0.265, 0.282),
                    (0.084, 0.052, 0.061),
                    "Shadow",
                    "544e43",
                )


def court():
    g = G(road)
    divider_wall(g, 137.86, 160.06, 9.17, 0.916)
    fence(g, 137.86, 160.06, 9.12, 0.974, 4.37)
    for i in [138.2, 159.7]:
        g.box([i, 21.111, -2.121], [0.684, 24, 4.48], "Concrete", "85816f")
        for y in np.arange(9.61, 32.8, 2.1):
            g.tube([i, y, -0.21], [i, y, 4.12], 0.062, "Iron", "4f6d63", 8, True)
            for z in np.arange(0.49, 4.12, 0.318):
                g.tube([i, y, z], [i, y + 2.105, z], 0.01, "Iron", "496054", 4)
    g.box([149.0, 32.4, -1.36], [23.4, 0.492, 4.11], "Concrete", "7d7366")
    g.box([149.0, 21.0, -3.556], [24, 24, 0.37], "Powder", "417770")
    for x in (141.5, 156.5, 149.0):
        g.box([x, 21.0, -3.351], [0.071, 21, 0.009], "Powder", "e8e1ca")
    for y in (10.5, 31.5):
        g.box([149.0, y, -3.351], [15.0, 0.071, 0.01], "Powder", "dfd8ba")
    for y, k in [(11.1, 1), (30.9, -1)]:
        g.tube([149.0, y, -3.48], [149.0, y, -0.13], 0.072, "Alloy", "c1c5bd", 8)
        g.box([149.0, y + 0.53 * k, -0.36], [1.62, 0.067, 1.04], "Enamel", "d5d3cb")
        t = np.arange(15) * pi / 7
        g.pipe(
            np.c_[
                149 + 0.229 * np.sin(t),
                y + 0.824 * k + 0.229 * np.cos(t),
                t * 0 - 0.684,
            ],
            0.023,
            "Enamel",
            "c44a23",
            7,
        )
        g.tube([155.2, y, -3.51], [155.2, y, 8.97], 0.14, "Iron", "8d8e88", 10)
        for j in range(3):
            g.box(
                [154.52 + j * 0.67, y, 8.71],
                [0.606, 0.58, 0.479],
                "Iron",
                "676761",
                0.06,
            )
            g.box(
                [154.52 + j * 0.67, y + 0.301 * k, 8.71],
                [0.536, 0.048, 0.39],
                "Glaze",
                "b5baac",
                0.012,
            )
    for i, (msg, en) in enumerate([("球場", "PLAYGROUND"), ("灣仔", "WAN CHAI")]):
        g.picture(
            rect([142 + 13 * i, 9.05, 2.16], 1.282, 0.39), street_name(msg, en), "Face"
        )
    return g


def court_entrance():
    g = G(road)
    # The north setback by the blue tower, ramp edge and shaft of service access.
    for a, b in [(103.0, 110.0), (122.51, 131.28)]:
        divider_wall(g, a, b, 9.41, 0.76)
        fence(g, a, b, 9.36, 0.827, 2.389, 0.142)
    mat(g, 102, 131, 9.23, 20.61, "Concrete", "8c8981", 0.102)
    for along_s in np.arange(104.5, 131, 2.15):
        g.box([along_s, 21.0, 4.37], [2.279, 7.41, 11.74], "Tile", "c4c3be")
        g.box([along_s, 17.26, 6.44], [2.134, 0.177, 5.94], "Glaze", "536f76")
        for z in (3.41, 6.32, 9.58):
            g.box([along_s, 17.174, z], [2.18, 0.173, 0.134], "Alloy", "c2bcaa")
        g.box([along_s + 1.01, 17.16, 6.38], [0.106, 0.27, 6.02], "Alloy", "bcc3ba")
        g.box([along_s, 17.02, 1.719], [1.952, 0.681, 3.314], "Iron", "29312f")
        for j in range(23):
            g.box(
                [along_s, 16.63, 0.41 + 0.123 * j],
                [1.902, 0.101, 0.077],
                "Alloy",
                "555e5c",
            )
    for k in (-1, 1):
        s = 116 + 5.7 * k
        g.box([s, 12.92, 1.37], [0.72, 7.04, 3.626], "Tile", "b6b3a8")
        g.box([s, 9.32, 1.26], [0.401, 0.221, 2.161], "Stone", "8b8781")
        for x in np.arange(s - 1, s + 1.01, 1.0):
            g.tube(
                [x, 8.97, 0.141], [x, 8.97, 0.961], 0.099, "Steel", "84897f", 9, True
            )
            g.tube([x, 8.97, 0.492], [x, 8.97, 0.558], 0.102, "Enamel", "dca245", 9)
    g.box([116.0, 13.06, 3.545], [12.08, 8.49, 0.922], "Alloy", "626861")
    for j in range(5):
        g.box([116, 8.72, 3.212 + j * 0.173], [12.105, 0.138, 0.024], "Alloy", "81857d")
    g.picture(
        rect((116, 8.621, 3.512), 4.66, 0.59),
        street_name("車場入口", "CAR PARK"),
        "Poster",
    )
    g.box([116, 10.45, 2.854], [8.46, 0.212, 0.119], "Enamel", "eeb345")
    for x in np.arange(111.95, 120.15, 0.38):
        g.box((x, 10.334, 2.855), (0.121, 0.043, 0.122), "Iron", "292c2c")
    return g


def cutthrough(a, b, k):
    g = G(road)
    mid = (a + b) / 2
    mat(
        g,
        a,
        b,
        min(k * 21.96, k * 39),
        max(k * 21.96, k * 39),
        "Asphalt",
        "4e4c48",
        -0.009,
    )
    for i, u in enumerate((a, b)):
        sign = 1 - i * 2
        for y0, y1 in zip(np.arange(5.421, 35, 0.682), np.arange(6.103, 36, 0.682)):
            y = k * (y0 + y1) / 2
            g.box(
                [u + sign * 0.891, y, 0.049],
                [1.796, y1 - y0 + 0.004, 0.181],
                "Stone",
                "96938b",
                0.008,
            )
            g.box(
                [u + sign * 1.844, y, 0.072],
                [0.214, y1 - y0 - 0.004, 0.168],
                "Kerb",
                "ada99e",
                0.012,
            )
        for x in (u + sign * 2.118, u + sign * 2.346):
            path(g, [x, 5.7 * k], [x, 37 * k], 0.104, "e3ad32", "Paint", 0.012)
        x = u + sign * 0.628
        # Hong Kong black-bordered white street plate, two uprights, clips.
        for j in [-1, 1]:
            g.tube(
                (x + j * 0.54, 7.545 * k, 0.134),
                (x + j * 0.54, 7.545 * k, 2.78),
                0.038,
                "Iron",
                "48544c",
                8,
                True,
            )
        g.box([x, 7.544 * k, 2.523], [1.471, 0.095, 0.454], "Alloy", "454846", 0.011)
        g.picture(
            rect((x, 7.487 * k, 2.523), 1.413, 0.406, axis=(k, 0, 0)),
            street_name("灣仔道", "Wan Chai Road"),
            "Poster",
        )
        # Same curb corner, facing inbound side traffic.
        post = u + sign * 1.21
        g.tube(
            [post, k * 6.343, 0.15],
            [post, k * 6.343, 2.94],
            0.033,
            "Alloy",
            "a19e93",
            8,
            True,
        )
        if i == 0:
            # give-way triangle and border
            q = np.array([[-0.412, 2.859], [0, 2.18], [0.412, 2.859]])
            for j, col in enumerate(["96332a", "f0f1e6"]):
                r = (q - q.mean(0)) * (1 - 0.24 * j) + q.mean(0)
                g.raw(
                    np.c_[post + r[:, 0], np.full(3, k * (6.339 - 0.022 * j)), r[:, 1]],
                    np.array([[2, 1, 0]]),
                    "Enamel",
                    col,
                )
        else:
            g.tube(
                (post, k * 6.36, 2.596),
                (post, k * 6.329, 2.596),
                0.352,
                "Enamel",
                "bb2e24",
                24,
                True,
            )
            g.box(
                (post, k * 6.315, 2.596),
                (0.494, 0.029, 0.113),
                "Enamel",
                "fff8e6",
                0.007,
            )
    for j in np.arange(6.61, 32.0, 4.31):
        path(g, (mid, k * j), (mid, k * (j + 2.3)), 0.117, "dbd9cc", "Paint", 0.009)
    for j in np.arange(a + 2.33, b - 2.2, 0.95):
        path(g, (j, k * 6.79), (j + 0.462, k * 6.79), 0.183, "e3e2d7", "Paint", 0.009)
    return g


def build():
    yield "buildings", "lateral/playground", court()
    yield "buildings", "lateral/forecourt", court_entrance()
    for a, b, k in MOUTHS[:3]:
        yield "buildings", f"lateral/corner_{a}", cutthrough(a, b, k)
    g = G(road)
    # Continue the occluding base beyond the bounds of the contact sheet without
    # declaring the side streets drivable, or closing the gap under the playground.
    for a, b in [
        (-52, 0),
        (0, 60),
        (60, 130),
        (130, 195),
        (195, 260),
        (260, 314),
        (314, 408),
    ]:
        for y in (-1, 1):
            mat(
                g,
                a,
                b,
                min(0, 74 * y),
                max(0, 74 * y),
                "Concrete",
                "646965",
                -6.28,
                step=2.5,
            )
    yield "buildings", "lateral/datum", g
    for i, (s, k, y, w, h, c) in enumerate(
        [
            (43, 1, 39, 35, 48, "c7b89e"),
            (87, -1, 36, 35, 56, "cfbbac"),
            (156, -1, 37, 24, 61, "97877c"),
            (148, 1, 37, 36, 37, "d3cfbe"),
        ]
    ):
        p, d, n = frame(s)
        m = position(s, y * k)
        angle = np.rad2deg(np.arctan2(d[1] * k, d[0] * k))
        yield (
            "buildings",
            f"lateral/end_{s}",
            tower(*m, height(s), w, 18, h, angle, c, "63787c", 66 + i, 1, -3.0),
        )

    # Complete the blocks flanking each cross street. At this distance the
    # original captured ground is several metres below the observation plane.
    for i, (a, b, k) in enumerate(MOUTHS[:3] + [(302, 319, 1), (300, 319, -1)]):
        g = G(road)
        for u, sign in [(a, -1), (b, 1)]:
            rng = np.random.default_rng(int(u * 50 + k))
            c = rng.choice(["ccc0ae", "ba9e86", "c1b69b", "baa18e", "adafa5"])
            for j in range(11):
                y = k * (18.64 + 2.41 * j)
                x0 = u + sign * 2.09
                g.box((x0 + sign * 6.035, y, 5.8), (11.986, 2.461, 20.1), "Wall", c)
                g.box(
                    (x0 + sign * 5.11, y, 20.81), (10.001, 2.46, 18.21), "Concrete", c
                )
                for n in range(9):
                    z = 1.606 + 3.11 * n
                    xx = x0 + sign * (0.094 if n < 5 else 0.141)
                    tone = rng.choice(
                        ["646463", "393f3e", "5b6561", "556865", "848478"]
                    )
                    g.box((xx, y, z), (0.41, 2.183, 2.213), "Glaze", tone)
                    for v in [-0.41, 0.41]:
                        g.box(
                            (xx - sign * 0.209, y + v, z),
                            (0.093, 0.068, 2.24),
                            "Alloy",
                            "a29889",
                        )
                    g.box(
                        (xx - sign * 0.128, y, z - 1.19),
                        (0.424, 2.412, 0.176),
                        "Stone",
                        tint(c, 0.78),
                    )
                    g.box(
                        (xx - sign * 0.247, y, z + 0.442),
                        (0.091, 2.203, 0.057),
                        "Alloy",
                        "848271",
                    )
                g.box(
                    [x0 - sign * 0.428, y, 3.271],
                    (1.411, 2.436, 0.713),
                    "Powder",
                    rng.choice(["72372e", "35564b", "454f4e"]),
                )
                for q in np.arange(0.6, 2.71, 0.17):
                    g.box(
                        (x0 - sign * 0.204, y, q),
                        (0.151, 2.176, 0.045),
                        "Steel",
                        "8f8b78",
                    )
        rng = np.random.default_rng(i * 71 + 15)
        # A second run follows the road warp, spanning the chord at the blind returns.
        for t in np.arange(a - 9, b + 9, 2):
            y0 = (34.88 + 0.19 * np.sin(t * 0.96)) * k
            g.box([t, y0 + 1.51 * k, 6.11], [2.072, 3.177, 22.26], "Wall", "978d7e")
            for level in range(5):
                z = 1.67 + 3.267 * level
                g.box(
                    [t, y0 - 0.107 * k, z],
                    [1.809, 0.194, 2.126],
                    "Glaze",
                    rng.choice(["475351", "586968", "817f72"]),
                )
                g.box(
                    [t, y0 - 0.204 * k, z - 0.938],
                    [2.09, 0.406, 0.127],
                    "Concrete",
                    "a5978b",
                )
                g.box([t, y0 - 0.213 * k, z], [0.064, 0.046, 2.136], "Alloy", "8e9084")
                g.box(
                    [t, y0 - 0.214 * k, z + 0.381],
                    [1.914, 0.132, 0.063],
                    "Alloy",
                    "74776c",
                )
            g.box(
                [t, y0 - 0.403 * k, 3.162],
                [2.101, 1.19, 0.611],
                "Powder",
                "6d422e" if t % 6 < 3 else "527368",
            )
        yield "buildings", f"lateral/returns_{i}", g
