"""Fenestration, curved spandrels, brackets, external services and signs of occupation."""

from math import pi, cos, sin
import numpy as np
from .mesh import G, matx, maty, rect, tint
from .blocks import LOTS
from . import homes

PALE = ["bcbcb1", "dbd6cb", "b4b5ac", "c3bc9f", "d5d4c6", "b3aea2", "a7aaa4"]
SKINS = [
    "e8d9bf",
    "a7816a",
    "dcdacd",
    "8f937f",
    "ad9382",
    "739294",
    "7c8384",
    "cbc096",
    "8790a4",
    "e9dddc",
]
WINDOWS = [
    "888e91",
    "485457",
    "8e9d98",
    "889e9c",
    "769297",
    "527076",
    "566768",
    "a4b7ba",
]
UNIT = ["bcc1b9", "dad5c8", "b1b4a7", "d2cab9", "c3c3b7", "babaa5"]
DARK = "393f3e"


def climate(g, x, y, z, w, rng, lod=0):
    """Window units and split condensers are different enclosures. Real fan, grille, feet and tubes."""
    s = rng.choice(UNIT)
    h = w * rng.uniform(0.6, 0.76)
    d = w * 0.495
    b = z - h * 0.5
    face = y - d
    split = rng.random() < 0.71
    g.box((x, y - d * 0.5, z), (w, d, h), "Powder", s, 0.021 if not lod else 0.0)
    g.box(
        (x, y - d * 0.5, z + h * 0.5),
        (w + 0.019, d + 0.021, 0.021),
        "Powder",
        tint(s, 0.94),
        0.006 if not lod else 0.0,
    )
    if lod > 1:
        g.box([x - w * 0.083, face, z], [w * 0.68, 0.021, h * 0.79], "Iron", "606560")
        return
    for k in [-1, 1]:
        t = x + w * k * 0.342
        g.box(
            [t, face * 0.5 + y * 0.5, b - 0.037],
            [0.041, d + 0.1, 0.044],
            "Iron",
            "575b58",
        )
        g.box([t, y, b + 0.02], [0.041, 0.068, h + 0.24], "Iron", "645c4d")
        g.tube(
            (t, face + 0.027, b - 0.064), (t, y, b - 0.28), 0.018, "Iron", "655d4f", 5
        )
        g.box([t, y - 0.085, b - 0.011], [0.078, 0.071, 0.024], "Rubber", "41413a")
    if split:
        r = min(w * 0.29, h * 0.418)
        t = x - w * 0.136
        g.tube(
            (t, face + 0.008, z),
            (t, face - 0.024, z),
            r * 1.11,
            "Alloy",
            "888e81",
            16,
            True,
        )
        g.tube((t, face - 0.026, z), (t, face - 0.03, z), r, "Iron", "373d3b", 16, True)
        if not lod:
            for i in range(5):
                a = i * pi * 0.4
                g.box(
                    (t + 0.53 * r * cos(a), face - 0.034, z + 0.53 * r * sin(a)),
                    (r * 0.76, 0.004, r * 0.29),
                    "Iron",
                    "62655b",
                    R=maty(-i * 72 + 18),
                )
            for z0 in np.linspace(-0.91, 0.91, 15):
                g.box(
                    (t, face - 0.044, z + r * z0),
                    (r * 2.08 * np.sqrt(1 - z0 * z0), 0.009, 0.009),
                    "Steel",
                    s,
                )
            for u in np.linspace(-0.78, 0.78, 5):
                g.box(
                    (t + r * u, face - 0.048, z),
                    (0.007, 0.011, 2 * r * np.sqrt(1 - u * u)),
                    "Steel",
                    s,
                )
        else:
            for z0 in np.linspace(-0.83, 0.83, 7):
                g.box(
                    (t, face - 0.034, z + r * z0),
                    (r * 2 * np.sqrt(1 - z0 * z0), 0.01, 0.015),
                    "Steel",
                    s,
                )
        g.tube(
            (t, face - 0.034, z), (t, face - 0.055, z), r * 0.185, "Powder", s, 9, True
        )
        g.box(
            (x + w * 0.321, face - 0.007, z + h * 0.28),
            (0.167, 0.022, 0.047),
            "Enamel",
            rng.choice(["396488", "8e493a", "627473"]),
        )
        g.box(
            (x + w * 0.284, face - 0.022, z + h * 0.28),
            (0.06, 0.006, 0.018),
            "Enamel",
            "e6e7d4",
        )
        for j in range(4 if not lod else 1):
            g.box(
                (x + w * 0.33, face - 0.002, b + 0.058 + j * 0.033),
                (0.14, 0.01, 0.013),
                "Iron",
                "6e7066",
            )
    else:
        g.box([x, face - 0.006, z], [w * 0.9, 0.025, h * 0.78], "Iron", "424945")
        for u in np.linspace(-0.362, 0.373, 11 if not lod else 6):
            g.box([x, face - 0.021, z + h * u], [w * 0.91, 0.022, 0.015], "Alloy", s)
        for u in [-0.27, 0, 0.27]:
            g.box([x + w * u, face - 0.034, z], [0.021, 0.011, h * 0.78], "Alloy", s)
    if not lod:
        for k in (-1, 1):
            q = x + (w * 0.5 + 0.038) * k
            g.pipe(
                np.array(
                    [
                        [q - 0.051 * k, y - 0.18, z],
                        [q, y - 0.16, z],
                        [q, y - 0.151, b - 0.18],
                        [q + 0.084 * k, y - 0.05, b - 0.241],
                        [q + 0.23 * k, y + 0.018, b - 0.241],
                    ]
                ),
                0.012 if k == 1 else 0.019,
                "PVC",
                rng.choice(["d0cec0", "9f927b", "747265"]),
                6,
            )
        g.box(
            (x + 0.5 * w + 0.011, y - d * 0.53, z),
            (0.012, d * 0.57, h * 0.66),
            "Iron",
            "5f655e",
        )
        for u in range(6):
            g.box(
                (x + 0.5 * w + 0.019, y - d * (0.26 + u * 0.107), z),
                (0.013, 0.012, h * 0.68),
                "Powder",
                s,
            )


def housing(g, x, y, z, w, h, rng, style, curve=False, lod=0):
    contemporary = style in ("rib", "glass", "bank", "hotel")
    trim = rng.choice(
        ["606867", "93958c", "b3b6b2", "d3d5d4", "5a5b56", "c8c9bd"]
        if not contemporary
        else ["706863", "615c57", "716960"]
    )
    if style == "glass":
        trim = "a3aca9"
    iron = "Alloy" if contemporary or rng.random() < 0.65 else "Powder"
    glass = (
        rng.choice(WINDOWS)
        if not contemporary
        else rng.choice(["466870", "547278", "466976", "3e595f"])
    )
    split = not curve and style not in ("glass", "bank")
    g.box((x, y + 0.042, z), (w + 0.04, 0.082, h + 0.015), "Iron", "353e3e")
    # Real recess, sash, a semi-transparent pane, often a second depth and curtains.
    back = rng.choice(["313532", "4b4c44", "1e2423", "263238", "45443d", "323531"])
    g.front(x, y - 0.004, z, w, h, "Curtain", back)
    cols = max(1, round(w / (1.32 if contemporary else 0.85)))
    one = w / cols
    shade = rng.random()
    drape = rng.choice(SKINS)
    if lod < 2 and shade < 0.72:
        top = z + h * 0.49
        if contemporary or shade < 0.23:
            dy = h * rng.uniform(0.13, 0.95)
            g.front(
                x,
                y - 0.011,
                top - 0.5 * dy,
                w * 0.986,
                dy,
                "Roller" if contemporary else "Curtain",
                drape,
            )
            if not lod:
                for i in np.arange(0.045, dy, 0.071):
                    g.front(
                        x,
                        y - 0.019,
                        top - i,
                        w * 0.97,
                        0.014,
                        "Curtain",
                        tint(drape, 0.56),
                    )
        else:
            for sign in (-1, 1):
                size = w * rng.uniform(0.11, 0.496)
                mid = x + sign * 0.5 * (w - size)
                if not lod:
                    t = np.linspace(
                        mid - 0.49 * size, mid + 0.49 * size, max(4, int(size * 14))
                    )
                    d = y - 0.036 + 0.018 * np.sin(t * 31)
                    strips = np.stack(
                        [
                            np.c_[t, d, np.full_like(t, z + v * h * 0.49)]
                            for v in [-1, 1]
                        ]
                    )
                    g.sheet(strips, "Curtain", drape)
                else:
                    g.front(mid, y - 0.02, z, size, h * 0.96, "Curtain", drape)
    if rng.random() < 0.092 and not contemporary:
        g.front(x, y - 0.066, z + 0.21 * h, w * 0.85, 0.054, "Cabinet", "ecdcaa")
    glass_y = y - 0.111
    g.front(x, glass_y, z, w, h, "Glass", glass)
    if lod > 1:
        g.box((x, y - 0.16, z + 0.026), (w, 0.054, 0.039), iron, trim)
        return
    for j in range(cols + 1):
        u = x + one * j - w * 0.5
        g.box(
            [u, y - 0.165, z],
            [0.058 if j in (0, cols) else 0.042, 0.112, h + 0.03],
            iron,
            trim,
        )
    for v in (-1, 1):
        g.box(
            [x, y - 0.165, z + v * (h - 0.038) * 0.5],
            [w + 0.04, 0.119, 0.061],
            iron,
            trim,
        )
    if not contemporary or style == "hotel":
        g.box([x, y - 0.166, z + h * 0.248], [w, 0.094, 0.043], iron, trim)
        if rng.random() < 0.55:
            g.box([x, y - 0.149, z - h * 0.244], [w, 0.082, 0.033], iron, trim)
    if not lod and split:
        for i in range(cols):
            u = x - w * 0.5 + (i + 0.5) * one
            if not contemporary and rng.random() < 0.16:
                deg = rng.uniform(8, 29)
                r = matx(deg)
                f = np.array([u, y - 0.23, z + 0.47 * h])
                # awning pane pivots at its head
                r = matx(-deg)
                mid = f + r @ [0, 0, -0.108 * h]
                g.quad(
                    rect(mid, one * 0.91, h * 0.204, up=r[:, 2]),
                    "Glaze",
                    tint(glass, 0.76),
                )
                g.box(
                    f + r @ [0, 0, -0.22 * h],
                    [one - 0.035, 0.04, 0.038],
                    iron,
                    trim,
                    R=r,
                )
                for k in (-1, 1):
                    g.box(
                        mid + [k * (one - 0.061) / 2, 0, 0],
                        [0.03, 0.041, 0.241 * h],
                        iron,
                        trim,
                        R=r,
                    )
    if not lod and not contemporary and not curve and rng.random() < 0.211:
        # external cage, laundry poles and alternately dry and occupied rails
        for v in [-0.42, -0.26, 0.12]:
            g.tube(
                [x - w * 0.46, y - 0.46, z + h * v],
                [x + w * 0.46, y - 0.46, z + h * v],
                0.015,
                "Steel",
                "888986",
                7,
            )
        for u in np.arange(x - 0.45 * w, x + 0.46 * w, 0.105):
            g.tube(
                (u, y - 0.46, z - h * 0.416),
                (u, y - 0.46, z + h * 0.12),
                0.007,
                "Iron",
                "73766a",
                5,
            )
        for v in [-1, 1]:
            u = x + 0.46 * v * w
            g.box((u, y - 0.28, z - 0.42 * h), (0.024, 0.47, 0.037), "Iron", "8b8476")
        if rng.random() < 0.38:
            for i, k in enumerate((-0.22, 0.0, 0.23)):
                drop = rng.uniform(0.32, 0.72)
                a = x + k * w
                zz = z + 0.08 * h
                t = np.linspace(-0.22, 0.22, 9)
                y0 = y - 0.483 - 0.018 * np.sin(t * 35)
                g.sheet(
                    np.stack(
                        [
                            np.c_[a + t, y0, np.full_like(t, zz + r * drop)]
                            for r in (-1, 0)
                        ]
                    ),
                    "Cloth",
                    rng.choice(SKINS),
                )


def services(g, b, rng):
    for k in range(max(1, round(b.width / 11))):
        x = b.width * (k + 0.054) / (max(1, round(b.width / 11)))
        if x < b.radius and b.left:
            x = b.radius + 0.3
        modern = b.style in ("bank", "glass", "hotel")
        if modern:
            continue
        col = rng.choice(["adaea3", "c4b499", "70665c", "676d69", "908a79"])
        for j, r in enumerate((0.078, 0.036, 0.024, 0.015)):
            u = x + 0.111 * j
            q = -0.42 - 0.093 * (j % 2)
            c = col if j < 3 else "353933"
            g.tube((u, q, 3.3), (u, q, b.H + 0.37), r, "PVC", c, 10, True)
            for n in range(min(10, b.stories)):
                z = b.lobby + n * b.h
                g.tube(
                    (u, q, z + 0.03),
                    (u, q, z + 0.16),
                    r + 0.012,
                    "Iron",
                    tint(c, 0.91),
                    8,
                )
                if j == 0:
                    g.box((u, -0.205, z + 0.1), (0.044, 0.48, 0.051), "Iron", "4a413b")
                    g.pipe(
                        [
                            (u, q, z + 0.27),
                            (u + 0.16, q, z + 0.42),
                            (u + 0.39, q, z + 0.42),
                            (u + 0.64, q + 0.18, z + 0.42),
                            (u + 0.64, 0.16, z + 0.43),
                        ],
                        0.034,
                        "PVC",
                        c,
                        7,
                    )
    if b.style not in ("bank","glass","hotel"):
        homes.phone(g,b)


def facade(b):
    rng = np.random.default_rng(b.seed)
    g = G(b.bend)
    modern = b.style in ("rib", "glass", "bank", "hotel")
    ribbon = b.style in ("arc", "liner", "glass", "shops", "market")
    coat = (
        "Terrazzo"
        if b.style == "hotel"
        else "Tile"
        if b.style in ("shops", "court", "market", "grid", "rib", "glass")
        else "Wall"
    )
    line_col = tint(b.wall, 0.87)

    def gstrip(y, z, d, h, m, c, bev=0):
        return b.strip(g, y, z, d, h, m, c, bev)

    gstrip(
        0.41,
        (b.lobby + b.H) * 0.5,
        0.16,
        b.H - b.lobby + 0.06,
        "Wall",
        tint(b.wall, 0.5),
    )
    gstrip(0.07, b.lobby - 0.087, 0.77, 0.242, coat, b.trim)
    for level in range(b.stories):
        z = b.lobby + b.h * level
        homes.flats(g,b,z,level)
        lod = 0 if level < 4 else 1 if level < 8 else 2
        sill = {
            "hotel": 0.78,
            "glass": 0.44,
            "rib": 0.70,
            "arc": 0.74,
            "bank": 0.37,
            "grid": 0.95,
        }.get(b.style, 0.81)
        head = b.h - (0.21 if ribbon else 0.36)
        if b.style == "bank":
            head = b.h - 0.22
        # sill band continuous over bay and around the corner. Extra return lips catch sunlight.
        width = 0.51 if ribbon else 0.385
        gstrip(
            0.14,
            z + sill / 2,
            width,
            sill + 0.025,
            coat,
            tint(b.wall, rng.uniform(0.95, 1.04)),
        )
        gstrip(0.13, z + (head + b.h) * 0.5, width, b.h - head + 0.02, coat, b.wall)
        if b.style == "arc":
            gstrip(-0.146, z + 0.23, 0.124, 0.45, "Tile", b.trim)
            gstrip(-0.228, z + 0.394, 0.055, 0.068, "Powder", tint(b.trim, 0.79))
            gstrip(-0.235, z - 0.018, 0.26, 0.079, "Terrazzo", tint(b.trim, 0.63))
            gstrip(-0.185, z - 0.135, 0.351, 0.055, "Iron", "68635b")
        elif b.style in ("glass", "bank"):
            gstrip(-0.141, z + 0.085, 0.464, 0.207, "Alloy", b.wall)
            gstrip(-0.11, z - 0.177, 0.21, 0.283, "Glaze", b.trim)
        elif b.style == "liner" or level == 0 or level == b.stories - 1:
            gstrip(-0.128, z + 0.103, 0.14, 0.184, coat, b.trim)
            gstrip(-0.205, z + 0.074, 0.073, 0.061, "Terrazzo", tint(b.wall, 0.78))
        if lod < 2 or ribbon:
            gstrip(-0.146, z + sill - 0.016, 0.221, 0.087, "Stone", line_col)
            if lod == 0:
                gstrip(-0.21, z + sill - 0.066, 0.067, 0.035, "Grime", "706758")
        for index, (a, d, arc, side) in enumerate(b.divisions()):
            center = (a + d) / 2
            full = d - a
            margin = (
                0.057
                if arc
                else {
                    "glass": 0.051,
                    "bank": 0.076,
                    "grid": 0.27,
                    "rib": 0.249,
                    "court": 0.28,
                    "hotel": 0.321,
                    "arc": 0.062,
                    "liner": 0.123,
                    "shops": 0.129,
                    "market": 0.191,
                }[b.style]
            )
            margin = min(margin, full * 0.22)
            n = (
                1
                if arc or ribbon or (b.style == "bank" and full < 4.4)
                else max(1, round(full / 1.62))
            )
            for u in range(n):
                x = a + (u + 0.5) * full / n
                span = full / n - 2 * margin
                y = 0.244 if ribbon else 0.277
                wcol = tint(b.wall, rng.uniform(0.90, 1.026))
                g.box(
                    (a + full * u / n, 0.08, z + (head + sill) * 0.5),
                    (margin * 2 + 0.016, 0.45, head - sill + 0.03),
                    coat,
                    wcol,
                )
                if b.style in ("rib", "hotel", "court"):
                    g.box(
                        [a + full * u / n, -0.171, z + b.h / 2],
                        [margin * 1.22, 0.298, b.h + 0.01],
                        coat,
                        b.trim if b.style == "rib" else wcol,
                    )
                    if b.style == "hotel" and not arc:
                        g.box(
                            [a + full * u / n, -0.268, z + b.h / 2],
                            [margin * 0.59, 0.18, b.h - 0.031],
                            "Terrazzo",
                            b.trim,
                        )
                        g.box(
                            [a + full * u / n, -0.24, z + 0.14],
                            [margin * 1.29, 0.234, 0.187],
                            "Stone",
                            b.trim,
                        )
                homes.bay(g,b,level,index,u,x,z+sill,z+head,span,arc,side)
                if not arc:
                    homes.tower_screen(g,b,level,u,index,x,z+sill,span,head-sill)
                housing(
                    g,
                    x,
                    y,
                    z + (sill + head) * 0.5,
                    span,
                    head - sill,
                    rng,
                    b.style,
                    arc,
                    lod,
                )
                if b.style in ("glass", "bank"):
                    g.box(
                        [a + full * u / n, -0.181, z + b.h / 2],
                        [0.087, 0.409, b.h + 0.012],
                        "Alloy",
                        b.wall,
                    )
                    if b.style == "bank" and lod != 2:
                        for i in range(1, 5):
                            g.box(
                                [
                                    a + full * (u + i / 5) / n,
                                    -0.01,
                                    z + (sill + head) * 0.5,
                                ],
                                [0.042, 0.144, head - sill],
                                "Alloy",
                                "757976",
                            )
            if (
                b.style == "court"
                and not arc
                and not side
                and level % 3 != 2
                and level < 7
            ):
                g.box(
                    (center, -0.38, z + 0.072),
                    (full - 0.08, 1.11, 0.224),
                    "Tile",
                    b.wall,
                )
                g.box(
                    (center, -0.876, z + 0.271),
                    (full - 0.094, 0.14, 0.327),
                    "Terrazzo",
                    b.wall,
                )
                g.tube(
                    (a + 0.11, -0.898, z + 1.16),
                    (d - 0.11, -0.898, z + 1.16),
                    0.033,
                    "Iron",
                    "54625f",
                    7,
                )
                for u in np.arange(a + 0.133, d - 0.11, 0.126):
                    g.tube(
                        (u, -0.898, z + 0.39),
                        (u, -0.898, z + 1.16),
                        0.012,
                        "Steel",
                        "6d756d",
                        5,
                    )
            if (
                b.style not in ("hotel", "glass", "bank")
                and not arc
                and rng.random() < (0.68 if not modern else 0.32)
                and level < 10
            ):
                scale = rng.uniform(0.714, 0.908)
                x = a + full * rng.uniform(0.24, 0.72)
                climate(g, x, -0.157, z + sill - 0.333, scale, rng, lod)
                if rng.random() < 0.23 and level < 6:
                    climate(
                        g,
                        x + 0.89 if x < center else x - 0.95,
                        -0.17,
                        z + sill - 0.34,
                        0.692,
                        rng,
                        lod,
                    )
    gstrip(0.06, b.H + 0.18, 0.58, 0.52, coat, b.wall)
    gstrip(0.054, b.H + 0.455, 0.726, 0.137, "Alloy", line_col)
    gstrip(-0.255, b.H - 0.074, 0.642, 0.188, "Concrete", tint(b.wall, 0.79))
    services(g, b, rng)
    return g


def build():
    for b in LOTS:
        yield "buildings", f"blocks/facade_{b.id:02}", facade(b)
    homes.save()
