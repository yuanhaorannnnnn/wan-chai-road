"""Hypothetical frontage modules at measured block breaks. No store identity claims."""

import numpy as np
from .forms import Forms, face, end
from .alignment import height, divider, frame, position

SHOPS = [
    ("德安藥房", "TAK ON  DISPENSARY", "196154", "fffbe1"),
    ("海港茶餐廳", "HARBOUR CAFE", "962f21", "fff1bf"),
    ("恒昌五金", "HANG CHEONG", "ebdfbf", "1c384d"),
    ("新記麵家", "NOODLES", "ad2923", "fce5ac"),
    ("和興電器", "WO HING ELECTRIC", "16406a", "f9f1d9"),
    ("利民辦館", "LEE MAN STORE", "e5dad1", "9d2c22"),
    ("明光眼鏡", "MING KWONG OPTICAL", "214345", "f5d6aa"),
    ("永發冰室", "WING FAT CAFE", "16666d", "f9f1d9"),
    ("港島文具", "ISLAND STATIONERY", "203f74", "fffaf1"),
    ("榮記燒味", "ROAST MEAT", "892421", "ffdf93"),
    ("合益洗衣", "HOP YICK LAUNDRY", "e2e7e1", "275677"),
    ("文華書局", "MAN WAH BOOKS", "165451", "fff6db"),
]
RUNS = {1: [(-1, 36), (48, 103), (131, 138), (160, 302)], -1: [(-1, 79), (99, 153), (164, 300)]}
STEEL = "Trim:879194"
DARK = "Iron:334148"
BLACK = "252d31"


def frontages():
    rng = np.random.default_rng(82121)
    for side, runs in RUNS.items():
        for lo, hi in runs:
            ends = np.linspace(lo, hi, round((hi - lo) / 6.3) + 1)
            for j, (a, b) in enumerate(zip(ends, ends[1:])):
                g = Forms()
                w = b - a
                m = (a + b) / 2
                y = side * (8.8 + rng.uniform(0, 0.42))
                # Level floor lines on a sloping street. Step at each party wall.
                floor = height(m)

                def at(x, z):
                    return z + floor - height(x)

                def box(x, d, z, width, depth, h, color):
                    g.box([x, y - side * d, at(x, z)], (width, depth, h), color)

                def panel(x, d, z, width, h, color):
                    g.panel(face(x, y - side * d, at(x, z), width, h, side), color)

                stucco = rng.choice(
                    ["bcb7a6", "879691", "c7c3b8", "aca69b", "9b9993", "738589", "b3babc", "aa9380"]
                )
                trim = rng.choice([STEEL, DARK, "Trim:d5d3c7", "Trim:63584e"])
                name, eng, bg, fg = SHOPS[(j + (lo // 5) + 4 * side) % len(SHOPS)]
                # Deep shop recess, opaque display shelves and warm interior fixtures.
                box(m, -2.2, 1.7, w, 0.35, 4, "363a39")
                box(m, -1, 0.12, w, 2.5, 0.24, "83817c")
                box(m, -0.9, 3.1, w, 2.7, 0.24, "c1bca5")
                for x in [a + 0.15, b - 0.15]:
                    box(x, -0.7, 1.5, 0.31, 3.3, 4.4, stucco)
                    box(x, 0.97, 0.56, 0.37, 0.13, 1.2, "515656")
                    box(x, 0.98, 2.08, 0.27, 0.06, 1.7, trim)
                for x in [m - w * 0.26, m + w * 0.26]:
                    box(x, -1.4, 2.9, 1.7, 0.14, 0.08, "Lit:ffe6b0")
                    for lev in range(4):
                        box(x, -1.45, 0.67 + lev * 0.46, w * 0.41, 0.61, 0.055, trim)
                        for shift in [-0.75, -0.39, -0.04, 0.31, 0.66]:
                            box(
                                x + shift,
                                -1.26,
                                0.82 + lev * 0.46,
                                0.27,
                                0.24,
                                rng.uniform(0.2, 0.36),
                                rng.choice(["a98d61", "ad5541", "4c7264", "b3b2a5", "dfcb9c", "3f5768"]),
                            )
                    box(x, 0.01, 0.52, w * 0.36, 0.15, 0.72, "454849")
                    panel(x, 0.06, 2.55, w * 0.36, 0.57, "Glass:67818a")
                    for u in [-0.19, 0, 0.19]:
                        box(x + u * w, 0.1, 1.69, 0.045, 0.076, 2.55, STEEL)
                for k in (-1, 1):
                    box(m + k * 0.59, 0.06, 1.58, 0.055, 0.085, 2.88, trim)
                    box(m + k * 0.49, 0.18, 1.42, 0.03, 0.055, 0.48, STEEL)
                # Suspended canopy, frame, soffit lights and individual fascia boards.
                depth = rng.uniform(1.55, 2.48)
                box(m, depth / 2, 3.22, w - 0.04, depth, 0.18, "787970")
                box(m, depth, 3.26, w, 0.09, 0.26, trim)
                box(m, 0.16, 3.88, w - 0.12, 0.63, 1.14, BLACK)
                g.text(face(m, y - side * 0.49, 3.9, w - 0.3, 1.02, side), [name, eng], bg, fg)
                for x in (a + 0.5, b - 0.52):
                    g.bar([x, y - side * depth, at(x, 3.35)], [x, y, at(x, 4.72)], 0.026, DARK)
                    box(x, 1.01, 3.105, 0.4, 0.4, 0.039, "Lit:fff8d8")
                if j % 3:
                    x = a + 1
                    depth = 2.18
                    for z in [4.77, 7.1]:
                        box(x, 1.42, z, 0.12, 3, 0.08, DARK)
                    box(x, depth, 5.86, 0.25, 0.98, 2.73, "Trim:403f37")
                    g.text(end(x - 0.132, y - side * depth, at(x, 5.86), 0.91, 2.62), [name], bg, fg, True)
                    g.text(end(x + 0.132, y - side * depth, at(x, 5.86), -0.91, 2.62), [name], bg, fg, True)
                # Upper storeys with genuine setbacks, reveals and external AC brackets.
                top = int(rng.integers(4, 7)) + (5 if 160 < m < 238 else 0)
                box(m, -2.35, 4.52 + 1.51 * top, w + 0.1, 3.45, 3.03 * top, stucco)
                for k in range(top):
                    z = 4.58 + 3.02 * k
                    box(m, -0.1, z + 0.34, w + 0.05, 1.58, 0.8, stucco)
                    box(m, 0.66, z + 0.74, w + 0.15, 0.22, 0.11, trim)
                    box(m, -0.13, z + 2.87, w + 0.12, 1.52, 0.4, stucco)
                    for r in [-1, 1]:
                        box(m + r * (w / 2 - 0.17), 0.03, z + 1.65, 0.35, 1.24, 2.1, stucco)
                    for i in range(4):
                        x = a + 0.32 + (i + 0.5) * (w - 0.64) / 4
                        ww = (w - 0.64) / 4
                        panel(
                            x,
                            0.18,
                            z + 1.7,
                            ww,
                            1.98,
                            rng.choice(["Glass:40545b", "Glass:51676e", "Glass:273539", "Glass:6a8188"]),
                        )
                        box(x - ww / 2, 0.25, z + 1.71, 0.067, 0.15, 2.05, trim)
                        box(x, 0.24, z + 2.17, ww, 0.07, 0.062, trim)
                        if rng.random() < 0.31:
                            box(x, 0.91, z + 0.42, 0.93, 0.54, 0.63, "babdb5")
                            for u in range(5):
                                box(x, 1.193, z + 0.22 + 0.097 * u, 0.71, 0.028, 0.054, "535953")
                            for u in [-0.33, 0.33]:
                                box(x + u, 0.95, z + 0.08, 0.064, 0.69, 0.04, DARK)
                for x in [a + 0.04, a + 0.24]:
                    g.bar(
                        [x, y - 0.73 * side, 0.22],
                        [x, y - 0.73 * side, 4.58 + 3 * top],
                        0.046,
                        "Trim:65706b",
                    )
                    for k in range(top + 1):
                        box(x, 0.73, 2 + k * 3, 0.15, 0.16, 0.075, trim)
                yield g


# Junction intervals along the inferred road axis (only the road mouth is reconstructed).
MOUTHS = [(37, 47, 1), (79, 99, -1), (153, 164, -1), (302, 316, 1), (300, 316, -1)]


def mouth(s, side):
    return any(a <= s <= b and side == k for a, b, k in MOUTHS)


def road():
    g = Forms()

    def line(s0, l0, s1, l1, width, col, z=0.006):
        a, b = np.array([s0, l0]), np.array([s1, l1])
        v = (b - a) / np.linalg.norm(b - a)
        w = v[::-1] * [-1, 1] * width / 2
        n = max(1, int(np.ceil(np.linalg.norm(b - a) / 0.65)))
        p = np.linspace(a, b, n + 1)
        for x, y in zip(p, p[1:]):
            g.panel([(*u, z) for u in (x - w, y - w, y + w, x + w)], col)

    white = "Paint:deddd2"
    yellow = "Paint:f6bf36"
    for side in [1, -1]:
        for s in np.arange(0.5, 314.5, 1):
            if mouth(s, side) or (side == 1 and (s < 36 or 245 < s < 275)):
                continue
            for lateral in [4.86, 5.08]:
                line(s, lateral * side, s + 1, lateral * side, 0.108, yellow)
            if int(s) % 7 == 1:
                g.box((s, side * 5.25, 0.024), (0.69, 0.26, 0.026), DARK)
                for i in range(8):
                    g.box((s - 0.28 + 0.08 * i, side * 5.25, 0.044), (0.034, 0.23, 0.022), STEEL)
    for s in np.arange(1.0, 302.0, 6.0):
        if min(abs(s - j) for j in [80, 92, 165, 305]) > 5:
            line(s, divider(s), s + 3.9, divider(s + 3.9), 0.136, white)
            if s < 70 or 175 < s < 225 or 236 < s < 300:
                line(s, divider(s) + 3.32, s + 3.4, divider(s + 3.4) + 3.32, 0.128, white)
    for a, b, lo, hi in [(80, 99, -5.2, -1.22), (310, 315, -5.15, 5.15)]:
        for lateral in (lo, hi):
            line(a, lateral, b, lateral, 0.15, yellow)
        for x in (a, b):
            line(x, lo, x, hi, 0.15, yellow)
        for side in [-1, 1]:
            for x in np.arange(a - (hi - lo), b, 3.1):
                u = max(a, x)
                v = min(b, x + hi - lo)
                if v - u > 0.01:
                    y = lo if side == 1 else hi
                    line(u, y + side * (u - x), v, y + side * (v - x), 0.14, yellow)
    for a in (76, 167, 306):
        line(a - 3.8, divider(a), a - 3.8, 5.13, 0.26, white)
        line(a + 3.8, -5.13, a + 3.8, divider(a), 0.26, white)
        for x in np.arange(a - 2.1, a + 2.2, 0.72):
            line(x, -5.0, x, 5.0, 0.32, yellow)
    for x, d in [(59, 1), (130, -1), (183, -1), (203, -1), (289, 1)]:
        y0 = divider(x) + d * 1.63
        line(x - 1.8 * d, y0, x + 1.9 * d, y0, 0.18, white)
        for side in [-1, 1]:
            line(x + 0.46 * d, y0 + side * 0.49, x + 1.9 * d, y0, 0.21, white)
    # Paint only the letter strokes. Preserve the asphalt between Chinese and English glyphs.
    from PIL import Image, ImageDraw, ImageFont

    font = ImageFont.truetype("/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc", 49, index=4)
    for x in [17, 262]:
        for i, ch in enumerate(["巴", "士", "站", "B", "U", "S"]):
            a = x + 4.4 - 1.82 * i
            im = Image.new("L", (56, 56))
            ImageDraw.Draw(im).text((28, 25), ch, font=font, fill=255, anchor="mm")
            for r, row in enumerate(np.asarray(im) > 128):
                edges = np.flatnonzero(np.diff(np.r_[False, row, False]))
                for left, right in edges.reshape(-1, 2):
                    x0 = a + 0.8 - r * 0.028
                    y0 = 3.72 + 0.6 - left * 0.022
                    y1 = 3.72 + 0.6 - right * 0.022
                    g.panel(
                        [
                            (x0, y0, 0.008),
                            (x0 - 0.028, y0, 0.008),
                            (x0 - 0.028, y1, 0.008),
                            (x0, y1, 0.008),
                        ],
                        white,
                    )
    # Continuous edge stones follow the curve between sparse contact grid nodes.
    for k in [-1, 1]:
        for s in np.arange(0.38, 315, 0.75):
            if mouth(s, k):
                continue
            g.box((s, 5.35 * k, 0.073), (0.751, 0.38, 0.168), "a3a199")
            g.box((s, 5.53 * k, 0.131), (0.76, 0.235, 0.042), "8b8985")
    return g


def railings():
    g = Forms()
    records = []
    for side in (1, -1):
        for lo, hi in RUNS[side]:
            lo = max(1, lo)
            for a in np.arange(lo + 0.45, hi - 2.15, 2.0):
                m = a + 1
                if ((m < 31 or 246 < m < 274) and side == 1) or m % 26 < 5:
                    continue
                y = side * 5.87
                for k in [0, 1.93]:
                    g.bar((a + k, y, 0.14), (a + k, y, 1.27), 0.038, STEEL)
                    g.box([a + k, y, 0.183], [0.14, 0.14, 0.066], DARK)
                for h in [0.37, 1.1, 1.26]:
                    g.bar((a, y, h), (a + 1.93, y, h), 0.026, STEEL)
                for k in np.arange(0.14, 1.9, 0.146):
                    g.bar((a + k, y, 0.37), (a + k, y, 1.1), 0.013, STEEL, 5)
                records.append((a + 0.965, y, 0.7, 1.99, 0.1, 1.14))
    return g, records


TAXI_S, TAXI_Y = 141.4, 3.38
TAXI_HALF = (2.32, 0.89, 0.765)


def taxi():
    """Same saloon oracle as the Roadworld compound vehicle. Rigid orientation on grade."""
    from roadworld.composite import VehicleInstance, _surfaces
    from tools.city_compiler.geometry import Mesh

    x, y = TAXI_S, TAXI_Y
    p, d, n = frame(x)
    slope = (height(x + 1.47) - height(x - 1.47)) / 2.94
    f = np.r_[d, slope]
    f /= np.linalg.norm(f)
    r = np.r_[n, 0.0]
    up = np.cross(f, r)
    mat = np.eye(4)
    mat[:3, :3] = np.column_stack([f, r, up])
    mat[:3, 3] = np.r_[position(x, y), 0.5 * (height(x + 1.47) + height(x - 1.47))] + TAXI_HALF[2] * up
    tri, norm, kind = _surfaces(VehicleInstance(mat, TAXI_HALF, 1))
    colors = ["c3191c", "2a3e4a", "273239", "d32120", "ff9357", "16191b", "a9b0b3", "212123", "d0d7d9"]
    kind[(kind == 1) & (tri.mean(1)[:, 2] > mat[2, 3] + 0.667)] = 8
    for i, k in enumerate(colors):
        v = tri[kind == i].reshape(-1, 3)
        if not len(v):
            continue
        label = ["Taxi", "Glass", "Trim", "Lit", "Lit", "Trim", "Trim", "Rubber", "Taxi"][i]
        yield Mesh(
            v,
            np.arange(len(v)).reshape(-1, 3),
            label,
            tuple((int(k[j : j + 2], 16) / 255) ** 2.2 for j in [0, 2, 4]),
            normals=norm[kind == i].reshape(-1, 3),
            roughness=0.22 if i in (0, 1, 8) else 0.62,
            metallic=0.36 if i in (0, 6, 8) else 0.015,
        )
    g = Forms()
    g.box((x - 0.23, y, 1.6), (0.248, 0.57, 0.17), "Lit:f9edd1")
    g.text(end(x - 0.362, y, 1.6, 0.53, 0.158), ["TAXI"], "fffcde", "a40000")
    g.text(end(x - 2.389, y, 0.625, 0.54, 0.17), ["HK 328"], "eab32c", "171817")
    yield from g.meshes()


def junctions():
    """Bounded scenery outside the driving strip. No physical support implied off-road."""
    g = Forms()
    # Surface outside our reconstruction limits closes the transition to noisy PlanD.
    for s in range(-10, 337, 2):
        for lateral in range(-34, 34, 2):
            g.panel(
                [
                    (s, lateral, -0.24),
                    (s + 2, lateral, -0.24),
                    (s + 2, lateral + 2, -0.24),
                    (s, lateral + 2, -0.24),
                ],
                "525256",
            )
    # A low occlusion floor under the side-street horizon never enters support or LiDAR.
    for a in range(-60, 386, 5):
        for k in (-1, 1):
            for d in range(0, 84, 6):
                g.panel(
                    [
                        (a, k * d, -6.0),
                        (a + 5, k * d, -6.0),
                        (a + 5, k * (d + 6), -6.0),
                        (a, k * (d + 6), -6.0),
                    ],
                    "53595c",
                )
    # Framed windows on the visible ends of the corner blocks.
    for x, k, forward in [
        (36, 1, 1),
        (48, 1, -1),
        (79, -1, 1),
        (99, -1, -1),
        (153, -1, 1),
        (164, -1, -1),
        (103, 1, 1),
        (131, 1, -1),
        (138, 1, 1),
        (160, 1, -1),
        (300, -1, 1),
        (302, 1, 1),
    ]:
        for h in [5.6, 8.62, 11.64, 14.66]:
            g.box((x, 10.47 * k, h), (0.23, 3.38, 3.1), "aaa79c")
            for r in [9.6, 11.16]:
                g.box([x + 0.126 * forward, k * r, h], (0.13, 1.36, 1.98), "Glass:58686e")
                g.box([x + 0.24 * forward, k * r, h + 0.54], (0.1, 1.38, 0.062), STEEL)
        g.box([x, 9.68 * k, 2.22], (0.65, 1.93, 4.6), "7c8280")
        g.box([x + 0.37 * forward, 9.68 * k, 1.56], (0.08, 1.35, 2.78), DARK)
    for a, b, side in [(103.0, 131.0, 1), (138.0, 160.0, 1)]:
        g.box(((a + b) / 2, side * 17.4, 3.4), (b - a, 1.4, 9.7), "606563")
        for s in np.arange(a + 1.0, b, 2.0):
            for z in [1.9, 5.4]:
                g.box((s, 16.62 * side, z), (1.48, 0.22, 2.34), "Glass:273e4b")
    # Fenced drop to the lower court seen north of the road, with a stepped retaining wall.
    for a, b, y in [(138, 160, 7.95), (103, 131, 8.62)]:
        for s in np.arange(a, b, 1.0):
            g.box([s + 0.5, y, -1.88], (1.04, 0.53, 5.38), "8d8980")
            g.box([s + 0.5, y, 0.82], (1.03, 0.66, 0.14), "adaba2")
            g.bar((s, y, 0.79), (s, y, 3.91), 0.046, "Iron:29473f")
            for z in [1, 2.46, 3.9]:
                g.bar((s, y, z), (s + 1, y, z), 0.037, "Iron:435e50")
            for i in range(4):
                g.bar((s + i * 0.25, y, 0.9), (s + i * 0.25, y, 3.91), 0.009, "Iron:395045", 4)
        for s in np.arange(a, b, 1.0):
            g.box([s + 0.5, y + 8.6, -4.5], (1.05, 17, 0.2), "437568")
    # Side walls around real junction openings. Recessed doors and window bays return around corners.
    for a, b, side in MOUTHS:
        for wall, d in [(a, -1), (b, 1)]:
            if wall > 315:
                continue
            for j in range(4):
                lateral = side * (10.5 + 3 * j)
                x = wall + d * 0.65
                g.box([x, lateral, 6.8], (1.85, 3.1, 15.4), "91938d")
                g.box([wall - d * 0.31, lateral, 1.7], (0.13, 2.6, 3.16), "Glaze:3d4e50")
                g.box([wall - d * 0.9, lateral, 3.23], (1.54, 3.04, 0.23), "677471")
                for k in range(3):
                    z = 5.1 + 3.18 * k
                    g.box([wall - d * 0.32, lateral, z], (0.11, 2.46, 2.1), "Glass:49626c")
                    g.box([wall - d * 0.38, lateral, z - 1.08], (0.28, 2.65, 0.14), "bfc0b4")
                    g.box([wall - d * 0.41, lateral, z], (0.08, 0.05, 2.1), STEEL)
        for k in [-1, 1]:
            g.box(
                [(a + b) / 2 + ((b - a) * 0.5 - 1.54) * k, side * 13, 0.06],
                (2.2, 14, 0.19),
                "Sidewalk:aeada9",
            )
    # Street furniture weathering and shelter route boards. Fictional service, no route attribution.
    # End of the observed segment. Close the cropped edges behind the last crossing.
    for side in [-1, 1]:
        for a in [322, 332, 342]:
            g.box([a, side * 14.5, 7.8], (10, 9, 19), "9f9b8b")
            for k in range(5):
                for x in np.arange(a - 4, a + 5, 2):
                    g.box([x, side * 9.85, 2 + 3.2 * k], (1.7, 0.33, 2.1), "Glass:475764")
        for a, b in [(79, 99), (153, 164)] if side == 1 else []:
            g.box([(a + b) / 2, -25.0, 6.2], (b - a + 3, 2, 16), "8e9695")
            for k in range(5):
                for s in np.arange(a, b, 2.45):
                    g.box([s, -23.89, 1.6 + 3 * k], (1.8, 0.24, 2.16), "Glass:364449")
    # Return facade beyond the final measured driving station, never marked as traversable.
    for x, y, t in [(344, -4, 19), (348, 4, 13), (352, 12, 23), (351, -14, 24)]:
        g.box((x, y, t * 0.5 - 1), (4.0, 9.0, t + 4.0), "99988e")
        for row in range(int(t / 3)):
            z = 1.7 + row * 3.1
            g.box((x - 2.24, y, z - 1.21), (0.51, 9.1, 0.17), "b7b5a8")
            for u in [-3, -1, 1, 3]:
                g.box((x - 2.03, y + u, z), (0.17, 1.7, 1.94), "Glass:414c54")
                g.box((x - 2.19, y + u, z + 0.36), (0.13, 1.72, 0.08), STEEL)
    for s in [22.0, 262.0]:
        g.bar((s + 3.1, 5.97, 0.15), (s + 3.1, 5.97, 3.08), 0.048, "Paint:9a3229")
        g.box([s + 3.1, 5.97, 2.81], (0.125, 0.72, 0.7), "a7221f")
        g.text(end(s + 3.03, 5.97, 2.8, 0.665, 0.654), ["巴士站", "BUS STOP"], "b62624")
        g.text(end(s + 3.045, 5.97, 1.88, 0.52, 0.84), ["港島", "ISLAND"], "ede8da", "24405a")
        g.box([s + 3.1, 5.97, 1.88], (0.1, 0.54, 0.85), STEEL)
        # Small timetable with independent route panel and frame, aligned to the sheltered bench.
        g.text(end(s + 1.71, 7.16, 1.92, 0.95, 0.37), ["港島", "ISLAND"], "1a5755", "f1d4a1")
        for i in range(4):
            g.text(
                end(s + 1.71, 7.16, 1.57 - i * 0.245, 0.94, 0.216),
                [["灣仔", "金鐘", "中環", "銅鑼灣"][i]],
                "eee8cf",
                "25435c",
            )
        g.text(face(s, 6.32, 2.54, 2.5, 0.185, 1), ["灣仔   WAN CHAI"], "145957")
    return g
