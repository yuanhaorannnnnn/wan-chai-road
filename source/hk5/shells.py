"""Tower massing, blind flank infill, rooftop equipment, secondary windows and setback slabs."""

import numpy as np
from .blocks import LOTS
from .mesh import G, rigid, matz, Z, mix, road_xyz, tint, rect
from tools.hk_pilot.alignment import frame


def core(b):
    rng = np.random.default_rng(b.seed + 871)
    g = G(b.matrix)
    w = b.width
    h = b.H
    d = max(16, b.left + b.radius + 1, b.right + b.radius + 1)
    left = b.radius if b.left else 0.29
    right = b.radius if b.right else 0.29
    color = tint(b.wall, 0.79)
    # Avoid an open edge where the tower steps back behind a radiused corner.
    g.box(
        ((w + left - right) / 2, (d + 0.45) / 2, 0.5 * (b.lobby + h)),
        (w - left - right, d - 0.45, h - b.lobby - 0.07),
        "Wall",
        color,
    )
    g.box(
        (w / 2, (d + max(left, right)) / 2, 0.5 * (b.lobby + h)),
        (w - 0.86, d - max(left, right), h - b.lobby - 0.035),
        "Wall",
        color,
    )
    g.box(
        (w / 2, (d + 3.27) / 2, 0.5 * (b.lobby - 2.62)),
        (w - 0.956, d - 3.27, b.lobby + 2.68),
        "Concrete",
        "686863",
    )
    for k, m, depth, side in [(1, w, b.right, right), (-1, 0, b.left, left)]:
        if depth:
            continue
        x = m - 0.131 * k
        g.box((x, d * 0.501, (h - 1.0) * 0.5), (0.278, d, h + 1.08), "Wall", color)
        for f in range(b.stories):
            z = b.lobby + f * b.h + 0.1
            g.box(
                (x + k * 0.135, d * 0.5, z),
                (0.18, d, 0.217),
                "Concrete",
                tint(b.wall, 0.715),
            )
            for j in range(1, 5):
                y = j * 3.25
                if (b.id + j) % 4 == 2:
                    continue
                g.box(
                    (x + k * 0.16, y, z + 1.55), (0.075, 1.38, 1.56), "Iron", "434744"
                )
                g.box(
                    (x + k * 0.211, y, z + 1.55),
                    (0.036, 1.27, 1.43),
                    "Glaze",
                    rng.choice(["597780", "718281", "656762", "485155"]),
                )
                g.box(
                    (x + k * 0.239, y, z + 1.73),
                    (0.048, 1.37, 0.067),
                    "Alloy",
                    "848a81",
                )
    g.box([w * 0.5, d * 0.61, h + 0.33], [w * 0.62, d * 0.47, 0.791], "Concrete", color)
    g.box(
        [w * 0.5, d * 0.58, h + 1.31],
        [w * 0.24, d * 0.31, 2.63],
        "Wall",
        tint(color, 1.12),
    )
    for i in range(3):
        x = w * 0.21 + w * 0.242 * i
        y = d * 0.22
        g.box([x, y, h + 0.42], [1.83, 1.36, 0.88], "Powder", "b7b8b0")
        for z in np.arange(0.14, 0.716, 0.074):
            g.box([x, y - 0.67, h + z], [1.71, 0.031, 0.039], "Iron", "575752")
        g.tube([x, y, h + 0.79], [x, y, h + 1.24], 0.57, "Steel", "7b7f7d", 10, True)
        for k in (-1, 1):
            g.tube(
                [x + k * 0.88, y + 0.91, h],
                [x + k * 0.88, y + 0.91, h + rng.uniform(1.6, 3.8)],
                0.048,
                "Iron",
                "6e6c61",
                6,
            )
    return g


def return_base(b):
    g = G(b.bend)
    from .signs import STORES, notice
    from .letters import relief

    store = STORES[b.id]
    side_titles = {
        "rx": ["燕窩海味", "藥材參茸", "南北乾貨", "滋補禮品"],
        "food": ["早茶點心", "明爐燒味", "家常小菜", "宴會酒席"],
        "hall": ["商場入口", "升降機大堂", "辦公大樓"],
        "hard": ["承接工程", "零件批發"],
        "market": ["批發零售", "歡迎光臨"],
        "store": ["日用百貨", "批發零售", "南北乾貨", "副食糧油"],
        "tea": ["潮州工夫茶", "茶葉茶具", "茗茶專門店"],
        "bank": ["外幣兌換", "理財服務", "自助服務"],
        "office": ["顧客服務", "歡迎光臨"],
    }
    rng = np.random.default_rng(13091 + b.seed)
    angle_count = 0
    for index, (a, z, curve, side) in enumerate(b.divisions(2.34)):
        if not (side or curve):
            continue
        x = (a + z) * 0.5
        w = z - a
        # These outward-facing bays close the ends of corner retail units.
        first = store[0] if a < b.width / 2 else store[-1]
        g.box((x, 0.469, 1.64), (w + 0.02, 0.155, 5.71), "Wall", "7e7974")
        g.box((x, 0.052, 0.135), (w, 0.381, 1.62), "Terrazzo", tint(b.wall, 0.72))
        g.box((x, 0.061, b.lobby - 0.64), (w + 0.004, 0.49, 1.46), "Tile", b.wall)
        for i in range(2):
            x0 = x + (i - 0.5) * w / 2
            g.front(
                x0,
                0.332,
                1.942,
                w * 0.48,
                2.926,
                "Curtain",
                rng.choice(["6a5b4d", "5b5751", "48494a", "63635c"]),
            )
            from .goods import storefront_corner
            storefront_corner(g,b,first,x0,w*.48,2*index+i,curve)
            g.front(x0, -0.139, 1.989, w * 0.465, 2.075, "Glass", "60828c")
            g.box((x0,-.102,.94),(w*.506,.144,.072),"Enamel","786d58",.009)
            g.box((x0,-.122,.183),(w*.501,.093,.149),"Stone","555048",.006)
            g.box((x0,-.149,.835),(w*.51,.034,.042),"Steel","655141",.003)
            if b.id==23:
                g.box((x0,-.156,.537),(w*.48,.046,.56),"Tile","6f2b19",.008)
                for z0 in (.352,.614,.82):
                    g.box((x0,-.183,z0),(w*.478,.009,.009),"Copper","cb9251",.002)
            g.box(
                (x0 + w * 0.22, -0.121, 1.86), (0.057, 0.124, 2.998), "Alloy", "767673"
            )
            g.box((x0, -0.123, 2.59), (w * 0.495, 0.14, 0.062), "Alloy", "434641")
        g.box((x, -0.42, 3.33), (w + 0.055, 1.43, 0.181), "Concrete", "77756b")
        g.box((x, -1.09, 3.383), (w + 0.022, 0.16, 0.242), "Alloy", b.trim)
        g.box((x, -0.63, 3.204), (w * 0.707, 0.131, 0.018), "Fluor", "ffe6a8")
        g.box((x, -0.19, 3.817), (w + 0.012, 0.347, 0.702), "Enamel", first.bg)
        if not curve:
            titles = side_titles.get(first.kind, ["歡迎光臨", "顧客服務"])
            if angle_count % 3 == 0 and angle_count // 3 < len(titles):
                sign_title = titles[angle_count // 3]
                relief(
                    g,
                    sign_title,
                    x,
                    -0.366,
                    3.823,
                    w * 0.72 / len(sign_title),
                    min(0.358, w * 0.142),
                    first.fg,
                    first.font,
                    0.041,
                )
            if angle_count == 1:
                g.picture(
                    rect([x + 0.18 * w, -0.169, 1.94], 0.519, 0.817),
                    notice(first),
                    "Poster",
                )
            if angle_count % 3 == 2:
                g.box((x, -0.21, 2.126), (w * 0.684, 0.219, 2.361), "Garage", "6a6b61")
                for zz in np.arange(0.94, 3.177, 0.103):
                    g.box([x, -0.329, zz], [w * 0.701, 0.037, 0.019], "Steel", "929080")
            angle_count += 1
    for direction, depth, x0 in [(-1, b.left, 0), (1, b.right, b.width)]:
        if not depth:
            continue
        x = x0 - direction * b.radius * (1.0 - np.pi * 0.25)
        first = store[0 if direction < 0 else -1]
        arc = b.radius * 1.558
        relief(
            g,
            first.name,
            x,
            -0.382,
            3.815,
            arc / len(first.name) * 0.83,
            min(0.516, arc * 0.76 / len(first.name)),
            first.fg,
            first.font,
            0.077,
            "Face",
        )
        if b.id in {2, 6, 17, 23, 28, 36}:
            name = {
                2: "華安大樓",
                6: "聚興大廈",
                17: "康和大樓",
                23: "錦華大樓",
                28: "新光大樓",
                36: "天樂大廈",
            }[b.id]
            y0 = -0.244 if b.style == "arc" else -0.188
            relief(
                g,
                name,
                x,
                y0,
                b.lobby + b.h + 0.312,
                0.684,
                0.411,
                "efe2ad",
                "ming",
                0.058,
            )
    return g


# Elevation traces showing tall buildings behind the low blocks on the north side,
# and separate towers glimpsed along side streets. True untextured returns.
REAR = [
    (-6, 1, 27, 28, 53, 18, "d5cfc0", "958d82"),
    (52, 1, 24, 14, 52, 19, "c7c5bb", "5d6768"),
    (69, 1, 21, 23, 84, 19, "bbbeb6", "56565b"),
    (91, 1, 22, 22, 82, 17, "dad8cf", "495461"),
    (119, 1, 23, 27, 107, 22, "7893a1", "47626f"),
    (135, 1, 14, 12, 65, 17, "c8ae97", "766858"),
    (169, 1, 22, 14, 81, 17, "c27a74", "b3b6b2"),
    (227, 1, 19, 20, 89, 19, "a6806c", "695547"),
    (262, 1, 24, 29, 64, 27, "c3c9c7", "6a7271"),
    (268, -1, 21, 25, 84, 21, "d1b48e", "7b5d57"),
    (288, -1, 22, 16, 72, 16, "a7b6be", "415566"),
    (401, -1, 37, 36, 70, 32, "c7beb6", "56515b"),
    # Skyline liners aligned with the high surfaces that straddle a trimmed survey boundary.
    (95, -1, 28.1, 22, 51, 15, "bbb2a1", "74716a"),
    (161, 1, 31.7, 26, 37, 17, "b3ab9c", "626157"),
    (210, 1, 29, 24, 77, 13, "b89c8e", "425360"),
    (-62, -1, 18, 26, 69, 26, "c3d1ca", "84958c"),
]


def tower(x, y, z, w, d, h, angle, c, f, seed, cost=1, base=0.0):
    rng = np.random.default_rng(117319 + seed)
    rot = matz(angle)
    g = G(rigid([x, y, z], rot))
    g.box(
        [0, d * 0.5, (h + base - 1) * 0.5],
        [w - 0.18, d - 0.16, h - base + 1],
        "Wall",
        c,
    )
    g.box([0, d * 0.5, h + 1.16], [w * 0.54, d * 0.54, 2.61], "Wall", tint(c, 0.76))
    g.box(
        [0, d * 0.5, h + 0.024], [w + 0.29, d + 0.34, 0.34], "Concrete", tint(c, 0.87)
    )
    for k in range(3):
        g.tube(
            [-w * 0.216 + k * w * 0.2, d * 0.42, h],
            [-w * 0.216 + k * w * 0.2, d * 0.42, h + 3.7 + 2 * k],
            0.046,
            "Iron",
            f,
            5,
        )
    floors = max(1, round((h - base) / 3.185))
    story = (h - base) / floors
    for side in range(4):
        if side == 2 and cost < 1:
            continue
        r = matz(90 * side)
        width, depth = (w, d) if side % 2 == 0 else (d, w)

        def box(u, t, v, a, b, h, s, col):
            pt = r @ [u, t - depth / 2, v] + [0, d / 2, 0]
            g.box(pt, [a, b, h], s, col, R=r)

        n = max(2, round(width / (2.32 if side == 0 else 3.36)))
        for i in range(n + 1):
            u = -width * 0.5 + width * i / n
            box(
                u,
                0.013,
                (h + base) * 0.5,
                0.21 if seed % 3 else 0.47,
                0.455,
                h - base,
                "Wall",
                tint(c, 0.91),
            )
        for j in range(floors):
            floor = base + story * j
            box(0, 0.04, floor + 0.18, width, 0.34, 0.307, "Concrete", tint(c, 0.91))
            box(0, -0.06, floor + 0.62, width, 0.32, 0.136, "Powder", f)
            for i in range(n):
                u = -width * 0.5 + width * (i + 0.5) / n
                col = mix(
                    f,
                    rng.choice(["405558", "869192", "594f49", "6e7277", "3a474b"]),
                    0.42,
                )
                if j % 3 == 1 and i % 4 == 1:
                    col = tint(col, 1.28)
                y = -depth * 0.5 - 0.026
                p = np.array([0, d * 0.5, 0]) + r @ [u, y, floor + story * 0.56]
                a = r[:, 0] * (width / n * 0.426)
                b = Z * (story * 0.334)
                g.quad(
                    np.array([p - a - b, p + a - b, p + a + b, p - a + b]), "Glaze", col
                )
                if cost or side == 0:
                    box(
                        u,
                        -0.03,
                        floor + story * 0.56,
                        0.063,
                        0.089,
                        story * 0.699,
                        "Alloy",
                        tint(c, 0.76),
                    )
                    box(
                        u,
                        -0.051,
                        floor + story * 0.68,
                        width / n * 0.9,
                        0.12,
                        0.065,
                        "Alloy",
                        tint(c, 0.84),
                    )
                if cost and rng.random() < 0.18:
                    box(
                        u + 0.16,
                        -0.249,
                        floor + 0.31,
                        0.846,
                        0.537,
                        0.523,
                        "Powder",
                        "b8b7ae",
                    )
                    box(
                        u + 0.16,
                        -0.521,
                        floor + 0.31,
                        0.763,
                        0.02,
                        0.396,
                        "Alloy",
                        "5e6660",
                    )
    return g


def build():
    for b in LOTS:
        yield "buildings", f"blocks/roof_{b.id:02}", core(b)
        if b.left or b.right:
            yield "buildings", f"blocks/return_{b.id:02}", return_base(b)
    for i, (s, k, v, w, h, d, c, f) in enumerate(REAR):
        x, y, z = road_xyz(np.array([[s, v * k, 0.0]], "f8"))[0]
        t = frame(s)[1] * k
        yield (
            "buildings",
            f"blocks/setback_{i:02}",
            tower(x, y, z, w, d, h, np.rad2deg(np.arctan2(t[1], t[0])), c, f, i, 0),
        )
