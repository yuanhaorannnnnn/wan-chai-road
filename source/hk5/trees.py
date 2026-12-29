"""Ficus microcarpa form study. Axial growth, skeletal forks, buttresses and folded leaf blades."""

import numpy as np
from math import pi, sin, cos
from .base import read, A, STUDY, write
from .mesh import G, norm, E, Z, rigid, road, tint, srgb

SCALE = (9.26, 7.76, 7.33)
ROOTS = ["6c5b47", "655849", "686451", "786d5c", "8b7961", "5f5245"]
BUDS = [
    "324e2c",
    "53692b",
    "31502c",
    "607536",
    "687a32",
    "426232",
    "7e8a34",
    "455c29",
    "3d6036",
]


def bough(g, pts, r, tint, m=9, wrinkle=0.09):
    d = norm(np.gradient(pts, axis=0))
    guide = np.broadcast_to(E[np.argmin(abs(d[0]))], d.shape)
    u = norm(np.cross(d, guide))
    v = np.cross(d, u)
    a = np.arange(m + 1) * 2 * pi / m
    radial = (
        u[:, None] * np.cos(a)[None, :, None] + v[:, None] * np.sin(a)[None, :, None]
    )
    irregular = 1 + wrinkle * (np.sin(a * 3) + 0.63 * np.cos(a * 5))
    path = (
        pts[:, None, :] + np.array(r)[:, None, None] * radial * irregular[None, :, None]
    )
    g.sheet(path, "Bark", tint)


def leaves(g, source, tip, span, rng, lod):
    count = len(tip)
    base = np.linspace(0.27, 1, 5 if lod == 0 else 3 if lod == 1 else 2)
    anchors = source[:, None, :] + (tip - source)[:, None, :] * base[None, :, None]
    repeats = 2 if lod == 0 else 1
    anchors = np.repeat(anchors.reshape(-1, 3), repeats, axis=0)
    a = rng.uniform(0, pi * 2, count)
    az = a[:, None] + np.arange(len(base) * repeats) * 2.391
    m = len(anchors)
    a = az.ravel() + rng.normal(0, 0.157, m)
    z = rng.uniform(-0.69, 0.44, m) + 0.1
    out = norm(np.c_[np.cos(a), np.sin(a), z])
    x = norm(np.cross(out, Z))
    v = np.cross(x, out)
    rot = rng.uniform(-0.86, 0.86, m)
    tang = x * np.cos(rot)[:, None] + v * np.sin(rot)[:, None]
    n = norm(np.cross(tang, out))
    scale = rng.uniform(0.106, 0.211, (m, 1)) * [1, 1.63, 2.71][lod] * span
    w = scale * rng.uniform(0.193, 0.324, (m, 1))
    a = anchors
    curl = scale * rng.uniform(0.056, 0.25, (m, 1))
    p = a + out * scale - curl * Z
    c = a + out * scale * 0.495
    d = tang * w
    e = c + n * (0.058 * scale)
    if lod == 0:
        q = np.stack(
            [
                a,
                c - d,
                e,
                c + d,
                p,
                c + 0.243 * scale * out - 0.821 * d - 0.24 * curl * Z,
                c + 0.243 * scale * out + 0.832 * d - 0.25 * curl * Z,
            ],
            1,
        )
        f = np.array(
            [[0, 2, 1], [0, 3, 2], [1, 2, 5], [2, 3, 6], [5, 2, 4], [2, 6, 4]], "i4"
        )
        normals = np.stack(
            [
                n,
                n - tang * 0.237,
                n,
                n + tang * 0.237,
                n + out * 0.421,
                n - tang * 0.263 + out * 0.196,
                n + tang * 0.263 + out * 0.196,
            ],
            1,
        )
    else:
        q = np.stack([a, c - d, c + d, p], 1)
        normals = np.stack([n, n - tang * 0.272, n + tang * 0.272, n + out * 0.41], 1)
        f = np.array([[0, 2, 1], [1, 2, 3]], "i4")
    # spring and older flushes share the same twig. Older growth darkens beneath the crown.
    arr = np.array([srgb(t) for t in BUDS])
    cl = arr[rng.integers(0, len(arr), count)]
    colors = np.repeat(cl, len(base) * repeats, axis=0)
    colors *= np.clip(0.75 + (a[:, 2:3] - 3.0) * 0.102, 0.6, 1.18) * rng.uniform(
        0.76, 1.29, (m, 1)
    )
    colors = colors[:, None, :] * np.linspace(0.859, 1.184, q.shape[1])[None, :, None]
    g.batch(q, f, "Leaf", colors, norm(normals))
    return m


def ficus(i, lod):
    rng = np.random.default_rng(129431 + i * 17)
    g = G(rigid([0, 0, 0], scale=SCALE))
    trunk = srgb(ROOTS[i])
    family = []
    z0 = 1.97 + i * 0.38
    t = np.linspace(0, 1, 16)
    p = np.c_[
        0.083 * np.sin(t * 3.8) + t * 0.14,
        0.033 * np.sin(t * 4.56) + t * 0.057,
        t * (z0 + 0.448) - 0.135,
    ]
    r = 0.173 + 0.17 * np.exp(-13 * t) + 0.058 * t**2 + 0.013 * np.sin(t * 6.0)
    bough(g, p, r, trunk, 19 if lod == 0 else 11, 0.119)
    for j in range(16):
        rot = j * 2 * pi / 16 + rng.normal(0, 0.13)
        t = np.linspace(0, 1, 9)
        radial = np.array([cos(rot), sin(rot), 0])
        rad = 0.12 * np.sin(t * 4.69) + 0.4 * t + 0.212
        u = t * rng.uniform(0.017, 0.096) * np.cos(t * 6)
        q = (
            rad[:, None] * radial
            + u[:, None] * np.cross(radial, Z)
            + Z[:, None].T
            * (rng.uniform(0.34, 1.11) * np.exp(-t * 4.31) - 0.041)[:, None]
        )
        bough(
            g,
            q,
            rng.uniform(0.062, 0.138) * (1 - 0.842 * t),
            tint(trunk, rng.uniform(0.84, 1.12)),
            7,
        )
    for j in range(10):
        t = np.linspace(0, 1, 18)
        r = j * pi / 5 + 0.48 * t + 0.165 * np.sin(7 * t + j)
        u = np.stack([np.cos(r), np.sin(r), 0 * r], 1)
        q = np.stack([np.interp(t, np.linspace(0, 1, len(p)), a) for a in p.T], 1)
        q += u * (0.182 + 0.038 * np.sin(t * 14 + j))[:, None]
        tone = tint(trunk, rng.uniform(0.74, 1.07))
        if lod < 2:
            bough(
                g,
                q,
                (0.042 + 0.019 * np.sin(t * 6 + j)) * (1 - 0.53 * t),
                tone,
                7,
                0.112,
            )
    # Eight asymmetric primary leaders. Growth is pruned toward the building side.
    starts = []
    ends = []
    for j in range(11):
        angle = pi * 0.44 + j * 2.411 + i * 0.73
        t = np.linspace(0, 1, 8)
        p0 = p[-rng.integers(2, 6)]
        direction = np.array([cos(angle), sin(angle), 0])
        zt = rng.uniform(2.947, 4.314) + 0.12 * i
        radius = rng.uniform(1.18, 2.44) if j < 8 else rng.uniform(0.51, 1.121)
        dst = direction * radius + Z * zt
        if j >= 8:
            dst[2] += 1.26
        curve = (
            p0 * (1 - t[:, None])
            + dst * t[:, None]
            + np.sin(t * pi)[:, None] * (direction * 0.312 - 0.252 * Z)
            + rng.normal(0, 0.056, (8, 3))
        )
        bough(
            g,
            curve,
            np.linspace(0.141, 0.041, 8),
            tint(trunk, rng.uniform(0.84, 1.124)),
            10 if lod == 0 else 7,
        )
        for k in (2, 4, 5, 7):
            starts.append(curve[k - 1])
            ends.append(curve[k])
        # Clusters of aerial roots, some dangling and some grown into the tree rim.
        if j in (1, 3, 5, 8):
            for a in range(9):
                start = curve[3] + rng.normal(0, 0.068, 3)
                z1 = rng.uniform(0.52, 2.15)
                bottom = start - Z * z1
                bottom[2] = max(bottom[2], 1.5)
                if j == 8 and a < 2:
                    bottom[:2] = np.clip(start[:2], -0.34, 0.34)
                    bottom[2] = -0.014
                path = start + t[:, None] * (bottom - start)
                path[:, 0] += np.sin(t * 7.2 + a) * 0.017
                path[:, 1] += np.cos(t * 6 + a) * 0.024
                c = rng.choice(ROOTS)
                if lod == 0 or (lod == 1 and a < 4):
                    bough(
                        g,
                        path,
                        np.linspace(0.018 if bottom[2] < 0 else 0.009, 0.004, 8),
                        c,
                        5,
                    )
    start, end = np.array(starts), np.array(ends)
    for level, (density, leaf_length, w) in enumerate(
        [(4, 1.47, 0.041), (3, 0.947, 0.018), (3, 0.549, 0.008), (2, 0.334, 0.0036)]
    ):
        if level == 3 and lod == 2:
            break
        base = np.repeat(end, density, 0)
        guide = norm(np.repeat(end - start, density, 0))
        n = len(base)
        drift = rng.normal(0.0, 0.71, (n, 3))
        drift[:, 2] *= 0.851
        bias = 0.56 if level == 0 else 0.102 if level < 2 else -0.143
        v = norm(drift + guide * 0.79 + Z * bias)
        span = rng.uniform(0.5, 1.303, (n, 1)) * leaf_length
        target = base + v * span
        target[:, 0] = np.tanh(target[:, 0] / (5.12 if i == 0 else 5.55)) * 5.46
        yextent = 1.93 if i == 2 else 2.65 if i == 1 else 3.11
        dist = np.where(target[:, 1] * (1 if i != 2 else -1) > 0, yextent, 3.44)
        target[:, 1] = np.tanh(target[:, 1] / dist) * dist
        target[:, 2] = np.minimum(
            np.maximum(2.77 + 0.276 * abs(target[:, 1]), target[:, 2]), 7.13
        )
        # Preserve a varied boundary instead of a clipped crown.
        target += rng.normal(0.0, 0.069, target.shape)
        mid = (base + target) / 2 + np.cross(norm(target - base), Z) * rng.uniform(
            -0.09, 0.09, (n, 1)
        )
        radii = rng.uniform(0.67, 1.23, n) * w
        if lod == 0 or level < 2:
            g.tubes(
                base,
                mid,
                np.stack([radii, radii * 0.737], 1),
                "Bark",
                "675c44",
                7 if level < 2 else 4,
            )
            g.tubes(
                mid,
                target,
                np.stack([radii * 0.756, radii * 0.442], 1),
                "Bark",
                "695c45",
                7 if level < 2 else 4,
            )
        if level >= 2:
            family.append((mid, target))
        start, end = base, target
    m = 0
    for x, y in family:
        m += leaves(g, x, y, 1, rng, lod)
    return g, m


def wells():
    g = G(road)
    rng = np.random.default_rng(612926)
    for ob in read(A / "review/tree_banyan_street.geojson")["features"]:
        p = ob["properties"]
        s, y = p["station"], p["lateral"]
        g.box([s, y, 0.148], [1.192, 1.033, 0.042], "Grime", "574c36", 0.013)
        for k in [-1, 1]:
            g.box(
                [s + 0.597 * k, y, 0.169],
                [0.058, 1.077, 0.056],
                "Kerb",
                "777568",
                0.013,
            )
            g.box(
                [s, y + 0.505 * k, 0.166],
                [1.153, 0.058, 0.054],
                "Kerb",
                "847961",
                0.016,
            )
            for j in [-1, 1]:
                for dx in np.arange(0.028, 0.553, 0.052):
                    gap = np.sqrt(max(0.0, 0.373**2 - dx**2))
                    g.box(
                        [s + k * dx, y + (0.46 + gap) * 0.5 * j, 0.174],
                        [0.023, 0.46 - gap, 0.028],
                        "Drain",
                        "605943",
                        0.004,
                    )
        for j in range(53):
            a = rng.uniform(0, 2 * pi)
            r = rng.uniform(0.231, 0.49)
            u, v = s + r * cos(a), y + r * sin(a)
            g.tube(
                (u, v, 0.162),
                (u, v, 0.179),
                rng.uniform(0.012, 0.031),
                "Stone",
                rng.choice(["847356", "574532", "a68959"]),
                5,
                True,
            )
    return g


def build():
    counts = []
    for i in range(3):
        for level in range(3):
            g, m = ficus(i, level)
            counts.append(dict(instance=f"ficus{i}", level=level, leaves=m))
            yield f"inst/ficus{i}/{level}", f"props/ficus{i}_{level}", g
    yield "buildings", "street/tree-grates", wells()
    write(STUDY / "growth.json", counts)
