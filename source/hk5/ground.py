"""Pavement, infrastructure and lane surface. The fit and load-bearing terrain remain fixed."""

import numpy as np
from math import pi, sin, cos
from tools.hk_pilot.street import MOUTHS, mouth
from tools.hk_pilot.alignment import divider
from .mesh import G, road, matz, srgb, tint, along, norm
from .base import STOCK
from . import bays


def sections(side):
    p = -7.0
    for a, b, k in MOUTHS + [(315, 315, side)]:
        if k != side:
            continue
        if p < a:
            yield p, a
        p = b


def path(g, a, b, wide, col, surf="Paint", level=0.005, segments=0.21):
    a, b = np.array(a), np.array(b)
    v = norm(b - a)
    delta = v[::-1] * [-1, 1] * wide * 0.5
    r = np.linspace(a, b, max(2, int(np.ceil(np.linalg.norm(b - a) / segments)) + 1))
    t = np.stack([r - delta, r + delta], axis=0)
    verts = np.dstack([t, np.full(t.shape[:2], level)])
    # flip parametric grid to face upwards
    g.sheet(verts, surf, col, uv=lane_uv(verts))


def lane_uv(q):
    return np.stack([(q[..., 0] + 8) / 336, 1 - (q[..., 1] + 7) / 14], -1)


def mat(g, a, b, lo, hi, surf, colour, level=0.0, step=0.2):
    x, y = np.meshgrid(along(a, b, step), along(lo, hi, 0.45))
    q = np.stack([x, y, np.zeros_like(x) + level], axis=-1)
    uv = lane_uv(q)
    if lo >= 5.415 or hi <= -5.415:
        # cross streets use their own lane orientation, never wrap the longitudinal gutter.
        uv = lane_uv(
            np.stack(
                [0.5 * (a + b) + y, (x - 0.5 * (a + b)) * 0.27, np.zeros_like(x)],
                axis=-1,
            )
        )
    g.sheet(q, surf, colour, uv=uv)


def lane_masks():
    import cv2

    # original route-specific material field with lateral track wear, aggregate and water.
    # Represented in UV space. R reflectance G chip depth B water retention, not an RGB view.
    rng = np.random.default_rng(78231)
    w, h = 13440, 560
    s = np.linspace(-8, 328, w, dtype="f4")
    y = np.linspace(7, -7, h, dtype="f4")[:, None]
    uv = divider(s).astype("f4")

    def noise(size, sy=0):
        r = rng.standard_normal(
            (round(14 / (sy or size)) + 1, round(336 / size) + 1)
        ).astype("f4")
        return cv2.resize(r, (w, h), interpolation=cv2.INTER_CUBIC)

    big = noise(5, 2)
    mid = noise(1.4, 0.6)
    grain = noise(0.19, 0.082)
    fine = noise(0.051, 0.038)
    tracks = np.zeros((h, w), "f4")
    for j in (-1, 1):
        for axle in (-0.79, 0.79):
            offset = (
                uv
                + j * 1.63
                + axle
                + 0.12 * np.sin(s * 0.15 + j)
                + 0.065 * np.sin(0.67 * s)
            )
            hit = y - offset
            tracks += np.exp(-12 * hit**2) * (0.77 + 0.10 * big + 0.12 * mid)
    # Nearly black tar trough in the gutter and a light edge of dusty aggregate.
    edge = np.abs(y)
    flow = np.clip((edge - 4.25) * 1.1 + 0.185 * mid + 0.08 * grain, 0, 1)
    dust = np.exp(-(((edge - 4.24) * 2.2) ** 2))
    patch = (
        0.771
        + big * 0.076
        + mid * 0.061
        + grain * 0.065
        + fine * 0.046
        - 0.197 * tracks
        - 0.35 * flow
        + 0.058 * dust
    )
    leak = (
        noise(0.79, 0.24) * 0.18 + noise(0.19, 0.07) * 0.08 + mid * 0.1 + grain * 0.085
    )
    wet = np.clip(
        0.132
        + leak * 0.28
        + flow * 0.82
        + tracks * 0.165
        + np.maximum(leak - 0.27, 0) * 0.67,
        0,
        1,
    )
    grit = np.clip(
        0.48 + fine * 0.13 + grain * 0.092 + tracks * 0.092 + mid * 0.05, 0, 1
    )

    def screen(x, y):
        return round((x + 8) * 40), round((7 - y) * 40)

    for i in range(650):
        x = rng.uniform(-5, 325)
        k = rng.choice([-1, 1])
        z = k * rng.uniform(4.26, 5.4) if i < 455 else rng.uniform(-3.45, 3.45)
        r = rng.uniform(0.025, 0.29) * (1.0 if i < 455 else 0.48)
        cv2.ellipse(
            wet,
            screen(x, z),
            (max(1, int(r * 55)), max(1, int(r * 21))),
            rng.uniform(-10, 10),
            0,
            360,
            rng.uniform(0.51, 0.91) if i < 455 else rng.uniform(0.23, 0.335),
            -1,
        )
    for i in range(74):
        x = rng.uniform(-4, 318)
        z = rng.uniform(-4.5, 4.5)
        dr = rng.uniform(-0.12, 0.12)
        for shift in (0, 1.55):
            for j in range(6):
                patch_length = rng.uniform(0.5, 3.5)
                k = shift + j * 0.019
                cv2.line(
                    patch,
                    screen(x, z + k),
                    screen(x + patch_length, z + k + dr * patch_length),
                    rng.uniform(0.53, 0.73),
                    1,
                )
    for a, b, k in MOUTHS:
        inside = (s[None, :] > a - 0.36) & (s[None, :] < b + 0.36) & (y * k > 1.4)
        wet = np.where(inside, np.minimum(wet, 0.21 + leak * 0.34), wet)
        patch = np.where(inside, np.maximum(patch, 0.638 + mid * 0.04), patch)
    wet = cv2.GaussianBlur(wet, (3, 3), 0.73) + grain * 0.015
    wet = np.minimum(wet, 0.283 + 0.73 * np.clip((edge - 3.17) * 0.79, 0, 1.0))
    patch = cv2.GaussianBlur(patch, (3, 3), 0.69)
    # Repeated delivery stops and gutters develop a patina independent of the patches.
    # The fields only control BSDF parameters, never the physics height or coefficients.
    ripples = noise(.34,.081)
    drift = noise(3.13,.40)
    pits = noise(.066)
    polish = .036*np.sin(s*.07)+.084*ripples+.097*drift+.055*big
    basin = np.clip((edge-3.22)*.461+polish,0,1)
    seam = np.exp(-np.square((edge-5.15+.061*drift)*5))
    thin = np.clip(noise(6.4,1.3)*.295+drift*.093+.29,0,1)
    wet = np.clip(wet*.76 + basin*.219 + thin*.321 + tracks*.046 + polish*.49 + basin*.06
                  + seam*.257 + noise(.075)*.04,0,1)
    patch = patch*(1.06+.108*ripples+.093*drift+.063*pits-.21*wet)+.022*tracks
    grit = grit+.049*drift+.082*basin+.049*pits
    # oil and a fine discoloured rim. Darken the core even if the vendor has left.
    stain=np.zeros_like(patch)
    for x0,x1,k,v in bays.BAYS:
        for _ in range(rng.integers(7,16)):
            x=rng.uniform(x0+.27,x1-.21)
            yy=k*rng.uniform(v+.24,5.02)
            n=rng.integers(3,11)
            for __ in range(n):
                cv2.ellipse(stain,screen(x+rng.normal(0,.081),yy+rng.normal(0,.049)),(int(rng.integers(1,8)),int(rng.integers(1,5))),rng.uniform(-18,18),0,360,rng.uniform(.19,.5),-1)
    stain = cv2.GaussianBlur(stain,(5,5),.932)
    wet += .57*stain
    patch -= .84*stain
    image = (np.stack([wet, grit, patch], axis=2).clip(0, 1) * 255).astype("u1")
    assert cv2.imwrite(
        str(STOCK / "lane-response.png"), image, [cv2.IMWRITE_PNG_COMPRESSION, 4]
    )


def markings():
    g = G(road)
    white = "e6e4d5"
    yellow = "fcbd26"

    def line(a, b, w, c=white, level=0.005):
        path(g, a, b, w, c, level=level)

    for k in [-1, 1]:
        for a, b in sections(k):
            if k > 0 and b == 37:
                a = 35.75

            def dbl(x0, x1):
                for lo,hi in bays.lengths(k,x0,x1):
                    for y in [4.78, 5.025]:
                        line((lo, y * k), (hi, y * k), 0.104, yellow)

            if k > 0 and a < 247 and b > 275:
                dbl(a + 0.24, 246)
                dbl(274.0, b - 0.22)
            elif b > a + 0.5:
                dbl(a + 0.24, b - 0.24)
    bays.corners(line)
    for s in np.arange(-5, 302, 6.0):
        if min(abs(s - j) for j in [80, 92, 165, 305]) > 5:
            line([s, divider(s)], [s + 3.9, divider(s + 3.9)], 0.132)
            if (s < 70 or 175 < s < 225 or 236 < s < 300) and not (231<s<244 or 274<s<284):
                line([s, divider(s) + 3.32], [s + 3.4, divider(s + 3.4) + 3.32], 0.123)
    for a, b, lo, hi in [(80, 99, -5.2, -1.22), (310, 317, -5.15, 5.15)]:
        for y in (lo, hi):
            line((a, y), (b, y), 0.14, yellow)
        for x in (a, b):
            line((x, lo), (x, hi), 0.14, yellow, 0.0055)
        for sign in (-1, 1):
            for x in np.arange(a - hi + lo, b, 3.1):
                u = max(a, x)
                v = min(b, x + hi - lo)
                if v - u < 0.02:
                    continue
                y = lo if sign == 1 else hi
                line(
                    [u, y + sign * (u - x)],
                    [v, y + sign * (v - x)],
                    0.127,
                    yellow,
                    0.0055 + sign * 0.0003,
                )
    for s in (76.0, 167.0, 306.0):
        line((s - 3.8, divider(s)), (s - 3.8, 5.13), 0.265)
        line((s + 3.8, -5.13), (s + 3.8, divider(s)), 0.265)
        for x in np.arange(s - 2.1, s + 2.2, 0.72):
            line((x, -5.02), (x, 5.02), 0.31, yellow, 0.0059)
        # two ranks of inset stud heads bordering the crossing
        for a in (-1, 1):
            for y in np.arange(-4.88, 4.99, 0.59):
                g.box(
                    (s + a * 2.65, y, 0.004),
                    (0.1, 0.098, 0.014),
                    "Steel",
                    "b4b7af",
                    0.005,
                )
    for x, d in [(59, 1), (130, -1), (183, -1), (203, -1), (289, 1)]:
        y = divider(x) + d * 1.63
        line([x - 1.8 * d, y], [x + 1.58 * d, y], 0.18)
        for sign in [-1, 1]:
            line(
                [x + 0.46 * d, y + sign * 0.49],
                [x + 1.9 * d, y],
                0.202,
                white,
                0.0055 + sign * 0.0003,
            )
    # BUS STOP uses actual independently visible, paintable strokes with the asphalt in between.
    from PIL import Image, ImageDraw, ImageFont

    zh = ImageFont.truetype(
        "/usr/share/fonts/opentype/noto/NotoSansCJK-Black.ttc", 114, index=4
    )
    en = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 114)
    pixels = []
    for ch in "巴士站BUSSTOP":
        im = Image.new("L", (144, 144))
        draw = ImageDraw.Draw(im)
        draw.text((72, 72), ch, font=zh if ord(ch) > 256 else en, fill=255, anchor="mm")
        im = im.crop(im.getbbox())
        ink = np.asarray(im) > 120
        h, w = ink.shape
        cells = []
        for r, row in enumerate(ink):
            left, r0 = (
                np.flatnonzero(np.diff(np.r_[False, row, False])).reshape(-1, 2).T
            )
            for i, j in zip(left, r0):
                cells.append(
                    [
                        (r / h, i / w),
                        ((r + 1) / h, i / w),
                        ((r + 1) / h, j / w),
                        (r / h, j / w),
                    ]
                )
        pixels.append(np.array(cells) - 0.5)
    for s in (17.0, 262.0):
        for j, a in enumerate(pixels):
            if j < 3:
                x, y, w, h = s + 4.4 - 1.82 * j, 3.68, 1.23, 1.47
            elif j < 6:
                x, y, w, h = s - 1.07, 3.67 + (4 - j) * 0.53, 0.435, 1.42
            else:
                x, y, w, h = s - 3.02, 3.67 + (7.5 - j) * 0.43, 0.36, 1.46
            q = np.empty((*a.shape[:2], 3))
            q[:, :, 0] = x - a[:, :, 0] * h
            q[:, :, 1] = y - a[:, :, 1] * w
            q[:, :, 2] = 0.0054
            g.quads(q, "Paint", white, lane_uv(q))
    return g


def ironwork(g, x, y, r, theta):
    # Five concentric collars recessed in a sawcut patch, opposed key slots and raised cast tread.
    def ring(a, b, h, metal, col, n=40):
        t = np.linspace(0, pi * 2, n + 1)
        v = np.empty((2, len(t), 3))
        for j, radius in enumerate([b, a]):
            v[j] = np.c_[
                x + radius * np.cos(t), y + radius * np.sin(t), np.full(len(t), h)
            ]
        if a > 0:
            g.sheet(v, metal, col)
        else:
            g.raw(
                np.vstack([v[0, :-1], [x, y, h]]),
                np.array([[n, j, (j + 1) % n] for j in range(n)]),
                metal,
                col,
            )

    ring(r * 1.17, r * 1.32, 0.0042, "Tar", "504e47")
    ring(0, r * 1.18, 0.0051, "Shadow", "241d19")
    ring(r * 1.05, r * 1.16, 0.008, "Drain", "766c5e")
    ring(0.93 * r, 0.993 * r, 0.0085, "Iron", "968370")
    ring(0, r * 0.93, 0.0075, "Drain", "4b463f")
    ring(0.24 * r, 0.28 * r, 0.009, "Drain", "807269")
    R = matz(theta)
    for i in range(-8, 9):
        for j in range(-8, 9):
            if not 2.8 < np.hypot(i, j) < 8 or (abs(j) < 2 and abs(i) > 5):
                continue
            p = np.array([x, y, 0.010]) + R @ np.array([i * r / 9, j * r / 9, 0])
            g.box(
                p,
                (r * 0.081, r * 0.026, 0.0045),
                "Drain",
                "8d8271",
                R=R @ matz(49 if (i + j) % 2 else -49),
            )
    for k in [-1, 1]:
        p = np.array([x, y, 0.01]) + R @ [k * r * 0.72, 0, 0]
        g.box(p, (0.039, 0.077, 0.003), "Shadow", "201b16", R=R)
        g.box([*p[:2], 0.012], (0.053, 0.013, 0.004), "Iron", "978b79", R=R)
    for t in [0.02, 0, -0.02]:
        g.box([x, y + t, 0.011], (0.064, 0.007, 0.004), "Drain", "aa977c", R=R)


def rain_grate(g, s, k):
    y = 5.160 * k
    g.box((s, y, 0), (0.614, 0.348, 0.019), "Drain", "615a51", 0.005)
    g.box((s, y, 0.0094), (0.578, 0.307, 0.007), "Shadow", "191a19")
    for w in (-1, 1):
        g.box(
            (s + w * 0.273, y, 0.015), (0.027, 0.306, 0.015), "Drain", "736858", 0.004
        )
        g.box((s, y + w * 0.141, 0.015), (0.56, 0.018, 0.013), "Iron", "796956", 0.003)
        for i in [-1, 1]:
            g.tube(
                [s + w * 0.273, y + i * 0.109, 0.019],
                [s + w * 0.273, y + i * 0.109, 0.026],
                0.009,
                "Steel",
                "988e7a",
                6,
                True,
            )
    for u in np.arange(-0.231, 0.242, 0.042):
        g.box((s + u, y, 0.013), (0.014, 0.275, 0.015), "Drain", "685e4e", 0.003)
    g.box((s, y, 0.014), (0.53, 0.016, 0.017), "Iron", "685d52", 0.003)
    g.box((s, 5.348 * k, 0.056), (0.611, 0.042, 0.109), "Drain", "403c35", 0.01)
    g.box((s, 5.321 * k, 0.05), (0.52, 0.012, 0.066), "Shadow", "161919")


def civil():
    rng = np.random.default_rng(332)
    g = G(road)
    for k in [-1, 1]:
        for a, b in sections(k):
            for x in np.arange(a + 2.7, b - 1, 9.25):
                rain_grate(g, x, k)
            for x in np.arange(a + 1.45, b - 0.52, 15.71):
                y = k * rng.uniform(6.55, 7.81)
                g.box((x, y, 0.147), (0.886, 0.558, 0.027), "Drain", "554e48", 0.011)
                for u in (-1, 1):
                    g.box(
                        (x + u * 0.206, y, 0.161),
                        (0.398, 0.508, 0.013),
                        "Drain",
                        "847e71",
                        0.005,
                    )
                    for i in np.arange(-0.215, 0.24, 0.04):
                        g.box(
                            (x + u * 0.206, y + i, 0.167),
                            (0.348, 0.012, 0.006),
                            "Iron",
                            "524d43",
                        )
    yield "details", "road/rainwater", g
    for a in range(0, 316, 80):
        g = G(road)
        for x in np.arange(a + 3, a + 78, 10.54):
            x = x + rng.uniform(-1, 1)
            y = rng.uniform(0.99, 3.9) * rng.choice([-1, 1])
            if min(abs(x - j) for j in [76, 89, 95, 167, 306, 262, 17]) < 5:
                continue
            if abs(y - divider(x)) < 0.67:
                y += 1.2
            ironwork(g, x, y, rng.uniform(0.255, 0.371), rng.uniform(-37, 37))
        yield "details", f"road/inspection_{a}", g


def walk(g, a, b, k, rng):
    # Base pavement, a half-rounded granite nosing and segmented joints. Edge is on the contact survey.
    x = np.linspace(a, b, 1 + max(1, round((b - a) / 0.82)))
    if k == 1 and a < 138 and b > 160:
        for t, u, ymax in [(a, 138, 12), (138, 160, 9.24), (160, b, 12)]:
            mat(g, t, u, 5.52, ymax, "Concrete", "69675f", 0.134)
    else:
        mat(
            g,
            a,
            b,
            min(k * 5.52, k * 12),
            max(k * 5.52, k * 12),
            "Concrete",
            "69675f",
            0.134,
        )
    for i, (u, v) in enumerate(zip(x, x[1:])):
        p = (u + v) / 2
        c = tint("aba597", rng.uniform(0.76, 1.16))
        g.box((p, 5.47 * k, 0.067), (v - u - 0.006, 0.239, 0.177), "Kerb", c, 0.014)
        g.box((p, 5.491 * k, 0.063), (v - u + 0.003, 0.222, 0.156), "Grime", "49443a")
        g.box(
            (p, 5.322 * k, -0.007),
            (v - u - 0.002, 0.066, 0.024),
            "Stone",
            tint("8c8679", rng.uniform(0.81, 1.04)),
        )
        if i % 5 == 2:
            path(
                g,
                (p, 5.59 * k),
                (p, (9.11 if 138 < p < 160 else 9.9) * k),
                0.022,
                "645d51",
                "Grime",
                0.154,
            )
    for i, (u, v) in enumerate(zip(x[::2], x[2::2])):
        c = tint("a39a8a", rng.uniform(0.82, 1.07))
        g.box(
            ((u + v) / 2, k * 5.742, 0.136),
            (v - u - 0.007, 0.292, 0.036),
            "Stone",
            c,
            0.005,
        )
    # Brick bonds; small bevels are true facets on the exposed top, buried faces omitted.
    district = 0 if (k == 1 and b < 120) or (k == -1 and b > 180) else 1
    for j in range(25):
        y = (5.888 + (j + 0.5) * 0.139) * k
        s = np.arange(a - (j % 2) * 0.133, b, 0.271)
        v0 = s.clip(a, b) + 0.0023
        v1 = (s + 0.271).clip(a, b) - 0.0023
        sel = v1 - v0 > 0.045
        v0, v1 = v0[sel], v1[sel]
        if not len(v0):
            continue
        q = np.array([[-1.0, -1], [1, -1], [1, 1], [-1, 1]])
        size = np.stack([(v1 - v0) / 2, np.full(len(v0), 0.0675)], 1)
        centers = np.c_[(v0 + v1) * 0.5, np.full(len(v0), y)]
        t = centers[:, None, :] + q * (size[:, None, :] - 0.0038)
        top = np.concatenate([t, np.full((len(t), 4, 1), 0.151)], 2)
        mid = centers[:, None, :] + q * size[:, None, :]
        low = np.concatenate([mid, np.full((len(mid), 4, 1), 0.141)], 2)
        color = srgb(
            "a07562"
            if j in (1, 2, 11, 12) or (district == 1 and 3 <= j <= 10)
            else "99958c"
        )
        rgb = (
            color * rng.uniform(0.78, 1.13, size=(len(v0), 1))
            + rng.uniform(-4, 4, size=(len(v0), 3))
        ).clip(0, 255)
        g.quads(top, "Brick", rgb)
        for edge in range(4):
            r = (edge + 1) % 4
            g.quads(
                np.stack([low[:, edge], low[:, r], top[:, r], top[:, edge]], 1),
                "Brick",
                rgb * 0.91,
            )
    for j in range(2):
        i = (a + 0.17) if j == 0 else (b - 0.17)
        g.box((i, k * 7.45, 0.063), (0.33, 4.19, 0.165), "Kerb", "a39b8e", 0.016)
    for x0 in [a + 0.75, b - 0.75] + [
        s for s in (22, 76, 167, 262) if a + 2 < s < b - 2
    ]:
        for i in range(3):
            for j in range(2):
                xc = x0 + (i - 1) * 0.306
                y = (6.05 + j * 0.305) * k
                g.box([xc, y, 0.150], (0.30, 0.30, 0.012), "Tile", "cc9e3e", 0.005)
                for u in range(4):
                    for v in range(4):
                        x1 = xc + (u - 1.5) * 0.072
                        y1 = y + (v - 1.5) * 0.072
                        g.tube(
                            (x1, y1, 0.154),
                            (x1, y1, 0.162),
                            (0.021, 0.015),
                            "Terrazzo",
                            "d2ac60",
                            8,
                            True,
                        )


def pavements():
    rng = np.random.default_rng(5534)
    for k in (-1, 1):
        for j, (a, b) in enumerate(sections(k)):
            g = G(road)
            walk(g, a, b, k, rng)
            yield "ground", f"road/footway_{k}_{j}", g


def restore(g, rng):
    for i in range(73):
        start = rng.uniform(0.5, 312)
        y = rng.uniform(-4.6, 4.65)
        r = min(rng.uniform(0.2, 1.05), 5.2 - abs(y))
        w = rng.uniform(0.48, 5.7)
        level = 0.00125 + 0.00016 * (i % 6)
        x = along(start, start + w, 0.104)
        a, c = rng.uniform(-0.066, 0.066, 2)
        drift = rng.normal(0, 0.009, len(x)) + (x - x.mean()) * a
        l1 = drift + y - r + rng.normal(0, 0.02, len(x))
        l2 = drift + y + r + rng.normal(0, 0.026, len(x))
        q = np.zeros((2, len(x), 3))
        q[:, :, 0] = x
        q[:, :, 1] = [l1, l2]
        q[:, :, 2] = level
        g.sheet(q, "Repair", tint("575552", rng.uniform(0.771, 1.111)), lane_uv(q))
        for j in (0, 1):
            for k in range(len(x) - 1):
                path(
                    g,
                    q[j, k, :2],
                    q[j, k + 1, :2],
                    rng.uniform(0.022, 0.046),
                    "3f3b39",
                    "Tar",
                    level + 0.00061,
                )
            path(g, q[0, -j, :2], q[1, -j, :2], 0.023, "393633", "Tar", level + 0.00051)
    # utility seams with secondary branching cracks
    for i in range(174):
        a = rng.uniform(-1, 312)
        y = rng.uniform(-4.83, 4.83)
        ang = rng.uniform(-0.97, 0.92)
        n = int(rng.integers(7, 44))
        scale = rng.uniform(0.52, 1.24)
        for k in range(n):
            ang = ang * 0.91 + rng.normal(0, 0.31)
            b = a + rng.uniform(0.042, 0.133) * cos(ang)
            r = y + rng.uniform(0.05, 0.175) * sin(ang)
            if abs(r) > 5.2:
                break
            path(
                g,
                [a, y],
                [b, r],
                rng.uniform(0.004, 0.015) * scale,
                "504d48",
                "Coal",
                0.00235,
            )
            path(
                g,
                [a, y],
                [b, r],
                rng.uniform(0.002, 0.006) * scale,
                "292928",
                "Tar",
                0.00278,
            )
            a, y = b, r
    for i in range(101):
        x = rng.uniform(0.6, 311.0)
        k = rng.choice([-1, 1])
        y = k * rng.uniform(4.47, 5.3)
        if mouth(x, k):
            continue
        length = rng.uniform(0.13, 1.67)
        width = rng.uniform(0.044, 0.221)
        s = along(x, x + length, 0.043)
        d = np.sqrt(np.maximum(0, 1 - ((s - s.mean()) / (length / 2)) ** 2))
        p = np.stack(
            [
                y - width * d * rng.uniform(0.46, 1.3, len(s)),
                y + width * d * rng.uniform(0.44, 1.18, len(s)),
            ]
        )
        q = np.stack([np.broadcast_to(s, p.shape), p, np.full_like(p, 0.0033)], -1)
        g.sheet(q, "Puddle", "393733", lane_uv(q))


def build():
    lane_masks()
    for j in range(7):
        g = G(road)
        a = -7 + 48 * j
        mat(g, a, a + 48, -5.44, 5.44, "Asphalt", "565453", step=0.125)
        yield "ground", f"road/lane_{j}", g
    g = G(road)
    for a, b, k in MOUTHS:
        mat(
            g,
            a,
            b,
            min(k * 5.44, k * 22),
            max(k * 5.44, k * 22),
            "Asphalt",
            "524f4b",
            step=0.125,
        )
    yield "ground", "road/mouths", g
    # asphalt binder below the wearing course, including the stitch to the side roads
    g = G(road)
    mat(g, -7, 329, -5.54, 5.54, "Bitumen", "4c4945", -0.037, step=0.356)
    for a, b, k in MOUTHS:
        mat(
            g,
            a - 0.033,
            b + 0.033,
            min(k * 5.28, k * 22),
            max(k * 5.28, k * 22),
            "Bitumen",
            "504b48",
            -0.038,
            step=0.278,
        )
    yield "ground", "road/basecourse", g
    g = G(road)
    restore(g, np.random.default_rng(61327))
    from .patina import loose, trenches
    trenches(g)
    yield "details", "road/patches", g
    yield "details", "road/gutters", loose()
    yield "details", "road/markings", markings()
    yield from civil()
    yield from pavements()
