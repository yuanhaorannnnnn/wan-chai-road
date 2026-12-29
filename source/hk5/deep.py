"""The approaches beyond the physical section. They serve parallax, shadows and reflections only."""

import numpy as np
from math import pi
from tools.hk_pilot.alignment import frame
from .mesh import G, road, road_xyz, rigid, tint, rect
from .ground import mat, path
from .signs import street_name
from .blocks import Lot
from .shells import core, tower
from .facades import facade
from . import signs as art


# A narrow continuation looking past the terminal yellow box; keep the cross street open.
def junction():
    g = G(road)
    for k in [-1, 1]:
        u = 300 if k < 0 else 302
        for sign, x in [(-1, u), (1, 319.0)]:
            for v, w in zip(np.arange(5.4, 39, 0.88), np.arange(6.28, 40, 0.88)):
                y = k * (v + w) * 0.5
                g.box(
                    [x + sign * 1.714, y, 0.06],
                    [3.42, 0.885, 0.181],
                    "Stone",
                    "8f8d86",
                    0.01,
                )
                g.box(
                    [x + sign * 0.079, y, 0.072],
                    [0.186, 0.867, 0.17],
                    "Kerb",
                    "b8b1a7",
                    0.014,
                )
            for d in (0.21, 0.44):
                path(
                    g,
                    (x - sign * d, k * 6.14),
                    (x - sign * d, k * 36.0),
                    0.103,
                    "e6b62d",
                    "Paint",
                    0.011,
                )
        for a, b in [(u, 316.0), (316.0, 319.0)]:
            for v, w in [(5.44, 22), (22, 42)]:
                if v < 10 and a < 315:
                    continue
                mat(
                    g,
                    a,
                    b,
                    min(k * v, k * w),
                    max(k * v, k * w),
                    "Asphalt",
                    "4f5451",
                    -0.004,
                )
        mat(
            g,
            319,
            382,
            min(k * 5.44, k * 32),
            max(k * 5.44, k * 32),
            "Stone",
            "918e82",
            0.09,
            step=0.54,
        )
        # Solid vertical backing also closes the 0.1 m reveal below the pavements.
        # A grazing ray from the downhill approach can reach this beyond the final arc.
        g.box([374.5, 5.488 * k, 0.018], [111.04, 0.176, 0.218], "Concrete", "807a73")
        for v in range(319, 418):
            g.box(
                [v + 0.5, 5.46 * k, 0.07],
                [0.994, 0.311, 0.173],
                "Kerb",
                "a39f95",
                0.018,
            )
            if v % 2 == 1:
                for j in (-1, 1):
                    x = v + j * 0.868
                    g.tube(
                        [x, 5.847 * k, 0.15],
                        [x, 5.847 * k, 1.249],
                        0.024,
                        "Steel",
                        "84887e",
                        7,
                    )
                for z in (0.26, 0.98, 1.22):
                    g.tube(
                        [v - 0.862, 5.847 * k, z],
                        [v + 0.863, 5.847 * k, z],
                        0.02,
                        "Steel",
                        "858b81",
                        7,
                    )
        path(g, (319, 5.16 * k), (412.0, 5.16 * k), 0.12, "e7ae36", "Paint", 0.008)
        for v in range(8, 37, 5):
            path(
                g,
                (310.0, v * k),
                (310.0, k * (v + 3.0)),
                0.151,
                "dadad1",
                "Paint",
                0.012,
            )
        # Two separate crossing arms follow the opposing carriageways. They meet at
        # the tram reserve, not as a single ribbon wrapped over the steep crest.
        for j in np.arange(7.6, 11.67, 0.784):
            for r, t in ((u + 0.06, 308.54), (310.78, 318.98)):
                path(g, (r, k * j), (t, k * j), 0.318, "e6b330", "Paint", 0.011, 0.133)
        for a in np.arange(u + 0.13, 318.86, 0.59):
            if 308.48 < a < 310.86:
                continue
            for v in (7.06, 12.11):
                g.box([a, v * k, 0.004], [0.11, 0.101, 0.015], "Steel", "bfb5a2", 0.004)
        for xx in (308.751, 310.568):
            path(g, (xx, 5.73 * k), (xx, 19.46 * k), 0.096, "e7b441", "Paint", 0.012)
        # Tactile dropped kerbs outside the calibrated route, kept clear of the road.
        for x in [u - 0.329, 319.334]:
            for v in np.arange(7.67, 11.91, 0.392):
                g.box((x, v * k, 0.169), (0.633, 0.381, 0.032), "Tile", "c59b5f", 0.008)
                for dd in [-0.181, 0, 0.181]:
                    for u0 in (-0.096, 0.096):
                        g.tube(
                            (x + dd, (v + u0) * k, 0.182),
                            (x + dd, (v + u0) * k, 0.197),
                            (0.027, 0.02),
                            "Terrazzo",
                            "d2aa69",
                            7,
                            True,
                        )
        for xx in (307.41, 307.478, 312.265, 312.333):
            path(g, (xx, 0.006 * k), (xx, 37.2 * k), 0.05, "6c6964", "Steel", 0.016)
        for xx in (307.445, 312.299):
            path(g, (xx, 0.006 * k), (xx, 37.2 * k), 0.028, "393737", "Iron", 0.017)
        path(
            g,
            (u + 0.13, 13.21 * k),
            (309.62, 13.21 * k),
            0.216,
            "e0ded3",
            "Paint",
            0.017,
        )
        for u0 in (u - 0.524, 319.56):
            g.tube(
                [u0, k * 6.52, 0.092],
                [u0, k * 6.52, 3.393],
                0.067,
                "Iron",
                "87928a",
                8,
                True,
            )
            g.box((u0, k * 6.518, 2.433), (1.875, 0.213, 0.55), "Steel", "536459", 0.02)
            im = (
                street_name("天樂里", "Tin Lok Lane")
                if k > 0
                else street_name("灣仔道", "Wan Chai Road")
            )
            g.picture(
                rect([u0, k * (6.396), 2.441], 1.826, 0.504, axis=(k, 0, 0)),
                im,
                "Poster",
            )
            for i in [1, -1]:
                g.tube(
                    [u0 + 0.87 * i, k * 6.507, 0.15],
                    [u0 + 0.87 * i, k * 6.507, 1.154],
                    0.091,
                    "Enamel",
                    "374c41",
                    8,
                    True,
                )
                g.box(
                    (u0 + 0.87 * i, k * 6.507, 0.874),
                    (0.19, 0.191, 0.091),
                    "Enamel",
                    "d7ae47",
                    0.018,
                )
        # Tram-line poles on the cross street, suspended conductor traces and insulators.
        for d in (18.0, 32.0):
            g.tube(
                [319.591, d * k, 0.15],
                [319.591, d * k, 9.72],
                (0.146, 0.069),
                "Iron",
                "585b50",
                10,
                True,
            )
            g.pipe(
                [
                    [319.591, d * k, 9.71],
                    [319.443, d * k, 10.09],
                    [318.931, d * k, 10.311],
                    [316.135, d * k, 10.5],
                ],
                0.052,
                "Steel",
                "8b9286",
                7,
            )
            g.box(
                (316.006, d * k, 10.465), (0.83, 0.353, 0.21), "Alloy", "b8bab3", 0.061
            )
            for j in (5.88, 6.163):
                p = np.linspace(299.0, 320, 28)
                g.pipe(
                    np.c_[p, p * 0 + k * d, j + 0.012 * (p - 310.0) ** 2],
                    0.011,
                    "Iron",
                    "383932",
                    5,
                )
        for x in [307.0, 312.91]:
            q = np.arange(0, 33, 0.74)
            g.pipe(
                np.c_[q * 0 + x, q * k, 5.989 - 0.172 * np.abs(np.sin(q * 0.18))],
                0.012,
                "Copper",
                "514437",
                6,
            )
    mat(g, 329, 437, -5.44, 5.44, "Asphalt", "535453", -0.009, step=0.41)
    # Continue the asphalt binder, below the wearing course and into the kerb wall.
    mat(g, 328.5, 437.3, -5.67, 5.67, "Bitumen", "514e49", -0.048, step=0.637)
    for x in np.arange(321.0, 376.0, 6.0):
        path(g, (x, 0), (x + 3.54, 0), 0.161, "e6e1d8", "Paint", 0.007)
    return g


def pillar():
    g = G(road)
    mat(g, -104, -7, -5.44, 5.44, "Asphalt", "555459", -0.006, step=0.346)
    for k in (-1, 1):
        mat(
            g,
            -101.0,
            -77.0,
            min(k * 5.441, k * 31),
            max(k * 5.441, k * 31),
            "Asphalt",
            "5d5a55",
            -0.004,
            step=0.381,
        )
    for k in [-1, 1]:
        mat(
            g,
            -77,
            -7,
            min(28 * k, 5.32 * k),
            max(28 * k, 5.32 * k),
            "Stone",
            "99958d",
            0.145,
            step=0.389,
        )
        for x in np.arange(-77, -7, 1.0):
            g.box(
                (x + 0.512, 5.36 * k, 0.069),
                (0.99, 0.34, 0.181),
                "Kerb",
                "aca594",
                0.01,
            )
        path(g, (-76, 5 * k), (-6, 5 * k), 0.128, "ebb544", "Paint", 0.008)
    for x in np.arange(-71, -9, 6):
        path(g, (x, -1.82), (x + 3.88, -1.82), 0.126, "dedfd1", "Paint", 0.008)
    path(g, (-70.13, -4.96), (-70.13, 5.22), 0.29, "ebe8e3", "Paint", 0.026)
    for x in np.arange(-75.8, -71.54, 0.796):
        path(g, (x, -4.68), (x, 4.82), 0.296, "d7aa45", "Paint", 0.028)
    for j, (v, k) in enumerate([(-77, 1), (-77, -1), (-93, 1), (-93, -1)]):
        g.tube(
            (v, k * 5.589, 0.01),
            (v, k * 5.589, 6.46),
            (0.102, 0.069),
            "Iron",
            "5e635e",
            8,
        )
        g.box((v, k * 5.589, 4.74), (0.258, 0.417, 1.424), "Powder", "292c2b", 0.041)
        for i in range(3):
            g.tube(
                (v + 0.121, k * 5.589, 4.39 + i * 0.363),
                (v + 0.163, k * 5.589, 4.39 + i * 0.363),
                0.138,
                "Lit" if i == 2 else "Rubber",
                "b1261c" if i == 2 else "282925",
                12,
                True,
            )
        g.box((v, k * 5.611, 0.021), (0.47, 0.64, 0.142), "Stone", "999179")
    for j in range(8):
        u = (j - 3.5) * 4.227
        x = -94.2 + 0.15 * u
        g.box((x, u, 2.4), (1.317, 4.344, 5.17), "Tile", "d6bc91")
        g.box((x + 0.681, u, 1.598), (0.142, 4.118, 2.932), "Glaze", "4b4d49")
        g.box((x + 1.442, u, 2.921), (1.974, 4.377, 0.272), "Powder", "416450")
        g.box((x + 1.419, u, 3.636), (0.455, 4.36, 1.127), "Steel", "585847")
        g.picture(
            rect((x + 1.66, u, 3.653), 4.131, 1.053, axis=(0, 1, 0)),
            art.nameplate(art.STORES[16 + j][0], 4.21),
            "Box",
        )
        for a in [-1.96, -0.878, 0.91, 1.967]:
            g.box((x + 0.837, u + a, 1.39), (0.179, 0.086, 2.81), "Alloy", "ae9e86")
            g.box((x + 1.173, u + a, 2.736), (0.135, 0.734, 0.051), "Fluor", "f3da9a")
        g.box((x + 1.671, u, 0.076), (2.273, 4.37, 0.17), "Kerb", "a49a86")
    return g


def corner(sequence, center, k, yo, width, floors, style, col, trim, depth, names):
    p = road_xyz(np.array([[center, yo, 0.01]], float))[0]
    _, d, n = frame(center)
    u = d if k == 1 else -d
    left = n if k == 1 else -n
    b = Lot(sequence + 50, k, 0, width, floors, 9.0, style, col, trim, depth, 0, 3.25)
    b.width = width
    # Lot initialized on the first straight; remap exactly into the terminal tangent frame.
    b.origin = p - np.r_[u, 0] * width / 2
    b.rotation = np.stack([np.r_[u, 0], np.r_[left, 0], [0, 0, 1]], 1)
    b.matrix = rigid(b.origin, b.rotation)
    b.xr = width + (pi * 0.5 - 1) * b.radius + b.right if b.right else width
    b.edges = [b.xl]
    if b.left:
        b.edges.extend([b.radius * (1 - pi * 0.5), b.radius])
    if b.right:
        b.edges.extend([width - b.radius, width + (pi * 0.5 - 1) * b.radius])
    b.edges.append(b.xr)
    g = G(b.bend)
    from .retail import rack, shutters

    rng = np.random.default_rng(81989 + sequence)
    for i, (a, d, arc, end) in enumerate(b.divisions(5.56)):
        w = d - a
        x = (d + a) / 2
        # The far corners are less dense than the hero shops but still have true returns.
        g.box(
            (x, 1.53, 1.2),
            (w + 0.085, 0.35, 6.43),
            "Wall",
            rng.choice(["9e9a83", "7a644f", "a58c6a"]),
        )
        g.box((x, 0.64, 2.994), (w + 0.12, 1.87, 0.121), "Concrete", "958d78")
        g.box((x, -0.16, 0.35), (w + 0.017, 0.44, 1.13), "Terrazzo", col)
        g.box((x, 0.03, 3.86), (w, 0.313, 1.634), "Tile", col)
        g.front(x, -0.059, 1.865, w - 0.082, 2.43, "Glass", "718893")
        for j in range(4):
            g.box(
                [x - w * 0.5 + w * j / 3, -0.125, 1.871],
                [0.072, 0.151, 2.417],
                "Alloy",
                "746f60",
            )
        g.box((x, -0.125, 2.56), (w, 0.171, 0.061), "Alloy", "8c846d")
        g.box((x, -0.132, 0.837), (w, 0.173, 0.078), "Alloy", "817258")
        g.box((x, -0.393, 0.934), (w, 0.207, 0.111), "Stone", "998f78")
        if i % 5 == 0 and not arc:
            shutters(g, x, -0.275, 0.195, w - 0.093, 2.72, "9a9993")
        else:
            rack(g, x, 0.716, 0.872, max(0.468, w - 0.29), rng, "store")
            for z in (1.07, 1.59, 2.42):
                g.box((x, 0.42, z), (w * 0.83, 0.026, 0.022), "Fluor", "f8d294")
            g.box((x, 0.369, 2.761), (w * 0.614, 0.133, 0.083), "Fluor", "fff2bb")
            if w > 2.3:
                for j in (0, 1):
                    g.picture(
                        rect(
                            (x + 0.219 * w * j - 0.109 * w, -0.212, 1.835 + 0.161 * j),
                            0.536,
                            0.69,
                        ),
                        art.notice(art.STORES[20 + sequence][0], j + 1),
                        "Poster",
                    )
                g.picture(
                    rect((x + w * 0.316, -0.218, 1.438), 0.32, 0.126),
                    art.address(213 + 4 * i + sequence),
                    "Poster",
                )
        if not arc and i % 2 == 0:
            g.box(
                (a + 0.417, -0.67, 0.571),
                (0.496, 0.667, 0.851),
                "Powder",
                "334a44",
                0.022,
            )
            g.box(
                (a + 0.416, -0.951, 0.905),
                (0.512, 0.171, 0.161),
                "Steel",
                "c09561",
                0.016,
            )
            g.picture(
                rect((a + 0.416, -1.039, 0.587), 0.401, 0.443),
                art.notice(art.STORES[sequence][0], 1),
                "Poster",
            )
        g.box((x, -0.494, 3.04), (w + 0.048, 1.807, 0.219), "Steel", trim, 0.011)
        g.box((x, -1.177, 2.91), (w * 0.694, 0.14, 0.066), "Fluor", "ffe4a5")
        g.box((x, -0.416, 3.707), (w - 0.012, 0.789, 1.003), "Powder", trim, 0.009)
        if w < 2.1:
            continue
        title, english, palette = names[i % len(names)]
        label = art.Brand(title, english, "store", palette, 300 + i + sequence * 51)
        g.picture(
            rect((x, -0.821, 3.711), w - 0.103, 0.953), art.nameplate(label, w), "Box"
        )
        if i % 2:
            u = x + 0.181 * w
            g.box([u, -2.457, 6.411], [0.265, 1.232, 3.185], "Alloy", "443e34", 0.036)
            for v in (5.001, 7.712):
                g.box((u, -1.321, v), (0.132, 2.671, 0.126), "Iron", "544e43")
            for j in [-1, 1]:
                g.picture(
                    rect((u + j * 0.14, -2.457, 6.413), 1.161, 3.09, axis=(0, j, 0)),
                    art.blade(label, 2.712),
                    "Box",
                )
    yield "buildings", f"expansion/return_{sequence}", g
    yield "buildings", f"expansion/storey_{sequence}", facade(b)
    yield "buildings", f"expansion/roof_{sequence}", core(b)


def build():
    yield "buildings", "expansion/cross", junction()
    yield "buildings", "expansion/back", pillar()
    yield from corner(
        0,
        330,
        1,
        9.48,
        16.45,
        12,
        "arc",
        "dac199",
        "6b8b7c",
        17,
        [
            ("光明藥房", "BRIGHT DISPENSARY", 1),
            ("元昌書店", "YUEN CHEONG", 0),
            ("榮興粥麵", "WING HING", 8),
            ("德記珠寶", "TAK KEE", 5),
            ("香港洋行", "HONG KONG TRADING", 6),
        ],
    )
    yield from corner(
        1,
        331,
        -1,
        -9.84,
        18.46,
        9,
        "liner",
        "dbd4c2",
        "a14332",
        19,
        [
            ("萬里餅家", "MAN LEE BAKERY", 8),
            ("福昌押", "FOOK CHEONG", 5),
            ("南生茶樓", "NAM SANG", 3),
            ("大豐銀行", "TAI FUNG BANK", 0),
            ("卓越眼鏡", "VISION", 2),
        ],
    )
    for index, (x, y, d, w, h, c, f, turn) in enumerate(
        [
            (351, 9.21, 19, 26, 77, "a0988a", "627478", 0),
            (353, -9.13, 18, 27, 64, "a7aea6", "475962", 180),
            (369, -7.22, 19, 20, 49, "d5cab1", "6f706f", 180),
            (371, 9, 21, 22, 68, "c1a896", "657774", 0),
            (423, 7.62, 12, 31, 41, "caba97", "707570", -82),
            (400, -13.86, 17, 27, 44, "dec395", "475d69", 181),
            (405, 15.0, 18, 31, 76, "d8d3c3", "567782", 0),
            (-25, 9.22, 20, 30, 36, "cfb39a", "646663", 0),
            (-25, -9.55, 20, 30, 69, "ad9f8d", "454b4f", 180),
            (-57, -9.0, 20, 39, 51, "b7b9ad", "657575", 180),
            (-57, 10.0, 20, 37, 81, "e0d7b5", "6f5144", 0),
            (-96.0, -0.1, 17.0, 34.0, 38, "b6ab99", "5d696a", 99),
            (309, 43, 19, 39, 76, "bbb9a8", "728388", 22),
            (308, -43, 20, 34, 82, "b58f7d", "675552", 178),
            (424, -17.2, 22, 21.81, 67, "cbb298", "46575c", -94),
            (449, -29.4, 25, 34, 100, "a39d8e", "355579", -85),
            (442.0, 7.11, 19, 33, 82, "cac8c1", "4f6574", -91),
            (463.0, -6.41, 19, 38, 126, "928c7c", "464b50", -89),
            (-103.0, 19.31, 22.0, 21.0, 72, "b7a894", "657078", 87),
            (-115.0, -17.0, 24.0, 30.0, 54, "b8b3a0", "5c686c", 92),
            (-128.0, 9.0, 29.0, 44.0, 93, "a79178", "56616a", 81),
        ]
    ):
        xyz = road_xyz(np.array([[x, y, 0.0]], "f8"))[0]
        t = frame(x)[1]
        angle = np.rad2deg(np.arctan2(t[1], t[0])) + turn
        yield (
            "buildings",
            f"expansion/backdrop_{index}",
            tower(*xyz, w, d, h, angle, c, f, index + 67, 1),
        )
    yield from distant_lobbies()


def distant_lobbies():
    rng = np.random.default_rng(82324)
    g = G(road)
    for k in (-1, 1):
        for start, stop in [(380.0, 434.0), (-123.0, -100.0)]:
            mat(
                g,
                start,
                stop,
                min(k * 5.42, k * 38),
                max(k * 5.42, k * 38),
                "Stone",
                "847965",
                0.107,
                step=0.829,
            )
        for start, stop in [(339.0, 392.0), (-69.0, -11.0)]:
            edges = np.linspace(start, stop, 10)
            for i, (a, b) in enumerate(zip(edges, edges[1:])):
                w = b - a
                x = (a + b) * 0.5
                brand = art.STORES[int(rng.integers(0, 35))][0]
                y = k * rng.uniform(7.93, 8.53)
                g.box(
                    [x, y, 3.08],
                    [w + 0.03, 0.158, 6.35],
                    "Concrete",
                    tint("aba494", rng.uniform(0.65, 1.02)),
                )
                g.box(
                    [x, y - k * 0.082, 1.372],
                    [w - 0.35, 0.221, 2.853],
                    "Glaze",
                    rng.choice(["3e5150", "584c42", "5f6c66"]),
                )
                for u in np.arange(a + 0.185, b, 0.943):
                    g.box(
                        [u, y - k * 0.178, 1.406],
                        [0.093, 0.2, 2.871],
                        "Alloy",
                        "9b9788",
                    )
                g.box(
                    [x, y - k * 0.747, 3.044],
                    [w - 0.017, 1.631, 0.32],
                    "Iron",
                    "626462",
                )
                g.box(
                    [x, y - k * 0.801, 3.749],
                    [w - 0.049, 0.242, 1.21],
                    "Enamel",
                    brand.bg,
                )
                g.picture(
                    rect((x, y - 0.928 * k, 3.748), w - 0.126, 1.096, axis=(k, 0, 0)),
                    art.nameplate(brand, w),
                    "Box",
                )
                for u in [-0.26, 0.26]:
                    g.box(
                        [x + w * u, y - 0.884 * k, 2.854],
                        [1.916, 0.17, 0.066],
                        "Fluor",
                        "ffe1ac",
                    )
                if i % 3 != 2:
                    g.box(
                        (a + 0.172, 6.771 * k, 5.476),
                        (0.344, 1.222, 3.443),
                        "Iron",
                        "777364",
                    )
                    for j in [-1, 1]:
                        g.picture(
                            rect(
                                (a + 0.172 + 0.177 * j, 6.771 * k, 5.477),
                                1.117,
                                3.369,
                                axis=(0, j, 0),
                            ),
                            art.blade(brand, 2.91),
                            "Face",
                        )
                    for v in (4.164, 6.941):
                        g.box(
                            [a + 0.172, k * 7.618, v],
                            [0.122, 2.141, 0.09],
                            "Iron",
                            "6e6861",
                        )
                g.box((x, k * 6.241, 0.082), (w, 0.646, 0.121), "Concrete", "aaaa94")
                for u in [a + 0.921, b - 0.92]:
                    g.tube(
                        [u, k * 6.052, 0.103],
                        [u, k * 6.052, 1.27],
                        0.052,
                        "Iron",
                        "53594f",
                        7,
                    )
        for x in (324.0, 347.0, 366.0, 386.0, -18.0, -41.0):
            g.tube(
                [x, 6.131 * k, 0.112],
                [x, 6.131 * k, 8.617],
                (0.109, 0.063),
                "Steel",
                "898979",
                9,
                True,
            )
            g.tube(
                [x, k * 6.131, 8.346], [x, k * 3.213, 9.273], 0.05, "Steel", "8e8a79", 9
            )
            g.box([x, 3.367 * k, 9.22], [0.342, 0.966, 0.204], "Alloy", "727971", 0.059)
        # throat of the side street beyond the principal signal
        for v in [8.571, 12.57, 16.0]:
            g.tube(
                (319.783, v * k, 0.09),
                (319.783, v * k, 1.186),
                0.043,
                "Steel",
                "818581",
                8,
            )
        for z in [0.349, 0.944, 1.176]:
            g.tube(
                [319.783, 8.571 * k, z],
                [319.783, 15.99 * k, z],
                0.027,
                "Steel",
                "82847c",
                7,
            )
    # An offset row of shops across the end of the distant T, visible only as background.
    for i in range(7):
        y = -13.8 + i * 4.39
        x = 419.0 - 0.115 * y
        tone = rng.choice(["a74324", "eee2c7", "40695b", "304b5c", "a38852"])
        g.box((x, y, 2.32), (1.931, 4.544, 4.88), "Wall", "c1b39a")
        g.box((x - 1.0, y, 1.51), (0.128, 4.241, 2.92), "Glaze", "3a4748")
        g.box((x - 1.403, y, 3.106), (1.14, 4.43, 0.22), "Steel", "b6a791")
        g.box((x - 1.518, y, 3.73), (0.391, 4.35, 1.042), "Enamel", tone)
        g.picture(
            rect((x - 1.722, y, 3.695), 4.24, 0.926, axis=(0, -1, 0)),
            art.nameplate(art.STORES[7 + i][0], 4.27),
            "Box",
        )
        for u in [-1.39, 0, 1.39]:
            g.box((x - 1.177, y + u, 1.527), (0.366, 0.105, 2.91), "Alloy", "bdb2a4")
            g.box((x - 1.471, y + u, 2.765), (0.117, 1.18, 0.091), "Fluor", "ffe6ae")
        g.box((x - 2.0, y, 0.077), (2.23, 4.649, 0.181), "Stone", "a4a196")
        g.box((x - 3.0, y, 0.08), (0.241, 4.649, 0.212), "Kerb", "bab29f")
    for x in [367.31, 368.22, 369.13, 370.04]:
        path(g, (x, -5.12), (x, 5.12), 0.379, "e6b348", "Paint", 0.007)
    # two sightline anchors with no component of the tested signal schedule
    for xx, k in [(359.0, 1), (393.0, -1)]:
        g.tube(
            [xx, k * 5.927, 0.12], [xx, k * 5.927, 7.293], 0.102, "Steel", "82867e", 9
        )
        g.tube(
            [xx, k * 5.927, 7.034], [xx, k * 0.619, 7.044], 0.082, "Steel", "878980", 9
        )
        g.box([xx, k * 1.522, 6.518], [0.129, 1.713, 0.562], "Powder", "315963")
        g.picture(
            rect((xx - 0.071, k * 1.522, 6.534), 1.604, 0.471, axis=(0, -1, 0)),
            art.street_name("灣仔", "Wan Chai"),
            "Sign",
        )
    for x, k in [
        (325.0, 1),
        (328.0, -1),
        (351.0, -1),
        (361.0, 1),
        (378.0, -1),
        (-23.0, 1),
        (-38.0, -1),
        (406.0, 1),
        (412.0, -1),
        (414.0, 1),
        (-68.0, 1),
        (-59.0, -1),
        (-39.0, 1),
        (-21.0, -1),
    ]:
        # secondary vegetation beyond the survey, with explicit fine silhouettes
        y = k * 6.911
        g.tube([x, y, 0.075], [x, y, 3.035], (0.25, 0.093), "Bark", "746453", 10)
        from .trees import leaves

        branches = []
        twigs = []
        for i in range(17):
            a = i * 2.392
            d = np.array([np.cos(a), np.sin(a), 0])
            b = (
                [x, y, 2.02]
                + d * rng.uniform(0.61, 1.76)
                + [0.0, 0.0, rng.uniform(1.12, 2.09)]
            )
            g.tube([x, y, 2.112], b, (0.093, 0.043), "Bark", "81705b", 7)
            for j in range(46):
                branches.append(b)
                twigs.append(
                    b + rng.normal(size=3) * [0.741, 0.619, 0.589] + [0, 0, 0.5]
                )
        leaves(g, np.array(branches), np.array(twigs), 1.79, rng, 1)
    yield "buildings", "expansion/upper_road", g
