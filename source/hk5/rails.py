"""Pedestrian barriers follow the signed reference panel list, including intentional openings."""

import numpy as np
from tools.hk_pilot.street import RUNS
from .base import A, read
from .mesh import G, road, tint, rect, road_xyz
from . import signs


def spans():
    ids = []
    for k in (1, -1):
        for a, b in RUNS[k]:
            for x in np.arange(max(1, a) + 0.45, b - 2.15, 2.0):
                mid = x + 1
                if ((mid < 31 or 246 < mid < 274) and k == 1) or mid % 26 < 5:
                    continue
                ids.append([x + 0.965, 5.87 * k, 0.7])
    true = [
        p["center_m"]
        for p in read(A / "review/bodies.json")
        if p["kind"] == "guardrail"
    ]
    assert np.max(np.abs(road_xyz(np.array(ids)) - true)) < 1.0e-5
    return ids


def tie(g, x, y, h, col):
    t = np.linspace(0, np.pi * 2, 14)
    g.pipe(
        np.c_[t * 0 + x, y + 0.033 * np.cos(t), h + 0.033 * np.sin(t)],
        0.004,
        "Vinyl",
        col,
        6,
    )
    g.tube(
        [x, y - 0.018, h - 0.032],
        [x + 0.006, y - 0.018, h - 0.083],
        0.003,
        "Vinyl",
        col,
        5,
    )


def build():
    rows = spans()
    rng = np.random.default_rng(6829)
    for j in range(0, len(rows), 47):
        g = G(road)
        for index, (x, y, z) in enumerate(rows[j : j + 47], j):
            k = np.sign(y)
            green = 103 < x < 154 or 236 < x < 267
            palette = "546158" if green else "9b9d98"
            c = tint(palette, rng.uniform(0.91, 1.12))
            s = "Powder" if green else "Steel"
            for m in (-1, 1):
                u = x + 0.955 * m
                foot = "585a55"
                g.box([u, y, 0.169], [0.135, 0.138, 0.047], "Drain", foot, 0.017)
                g.tube([u, y, 0.16], [u, y, 1.273], 0.037, s, c, 10, True)
                g.tube([u, y, 0.169], [u, y, 0.234], 0.052, "Iron", "635e56", 10, True)
                g.tube([u, y, 1.263], [u, y, 1.292], (0.043, 0.029), s, c, 10, True)
                g.box([u, y, 1.064], [0.097, 0.084, 0.11], s, tint(c, 0.83), 0.011)
                for z0 in (0.34, 1.05, 1.239):
                    g.tube(
                        [u, y - 0.045 * k, z0],
                        [u, y - 0.064 * k, z0],
                        0.014,
                        "Chrome",
                        "a1a196",
                        6,
                        True,
                    )
                for sign in [-1, 1]:
                    g.tube(
                        [u + 0.041 * sign, y + 0.042, 0.189],
                        [u + 0.041 * sign, y + 0.042, 0.204],
                        0.011,
                        "Iron",
                        "6c6b62",
                        6,
                        True,
                    )
            for h, r in [(0.323, 0.022), (1.053, 0.024), (1.25, 0.029)]:
                g.tube(
                    [x - 0.961, y, h], [x + 0.961, y, h], r, s, c, 9 if h < 1.2 else 12
                )
                for u in (-0.916, 0.916):
                    g.tube(
                        [x + u - 0.032, y, h],
                        [x + u + 0.032, y, h],
                        r + 0.007,
                        s,
                        tint(c, 0.85),
                        9,
                    )
            for u in np.linspace(-0.833, 0.833, 13):
                g.tube([x + u, y, 0.332], [x + u, y, 1.049], 0.0127, s, c, 6)
                for h in [0.328, 1.041]:
                    g.tube(
                        [x + u, y, h],
                        [x + u, y, h + 0.017],
                        0.0165,
                        "Iron",
                        tint(c, 0.8),
                        6,
                    )
            if index % 4 in (1, 2):
                for h in (1.25, 1.053):
                    tie(
                        g,
                        x + rng.uniform(-0.814, 0.78),
                        y,
                        h,
                        rng.choice(["e0d4b1", "795e3c", "25251e", "df5f39"]),
                    )
            if index % 11 == 4:
                c0 = "3d594a" if k == 1 else "335579"
                im = signs.street_name("請勿攀爬", "Do not climb")
                g.box([x, y, 0.827], [0.542, 0.055, 0.18], "Enamel", c0, 0.014)
                g.picture(
                    rect([x, y - 0.029 * k, 0.827], 0.51, 0.144, axis=(k, 0, 0)),
                    im,
                    "Poster",
                )
            if (index + 2) % 6 == 0:
                for m in [-1, 1]:
                    g.box(
                        [x + m * 0.784, y - 0.023 * k, 1.065],
                        [0.126, 0.019, 0.049],
                        "Reflector",
                        "cf9e45",
                        0.005,
                    )
        yield "buildings", f"street/rail_{j}", g
