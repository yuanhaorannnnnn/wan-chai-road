"""Public street kit in the transforms and physical support of the registered pilot."""

from math import pi, sin, cos
from functools import lru_cache
import numpy as np
from PIL import Image, ImageDraw
from roadworld.scene import RoadSurface
from .mesh import G, rigid, matx, maty, rect, road
from .base import A, STUDY, read
from .signs import typeset
from .retail import DARK, STEEL, ALU

DOC = read(A / "world/district.json")
SURFACE = RoadSurface(A / "world/coverage.npz")
BRASS = "9c835a"
CUP = "768473"
POST = "345748"
TRIM = "34464b"
RED = "c9231d"
CAPS = "20231f"
GLASS = "7c9b9b"


def local(ob):
    f = rigid([0, 0, 0], scale=ob["scale_m"])
    if "seated" not in ob["family"]:
        return f
    x, y, z = ob["base_m"]
    angle = ob["angle_rad"]
    r = np.array([[cos(angle), sin(angle)], [-sin(angle), cos(angle)]])

    def foot(p, n):
        low = p[:, 2] < 0.371
        if low.any():
            q = p[low, :2] @ r + [x, y]
            delta = SURFACE.heights(q)[0] - z
            assert np.isfinite(delta).all(), ob["id"]
            p[low, 2] += delta * np.clip(1 - p[low, 2] / 0.363, 0, 1)
        return f(p, n)

    return foot


STOP = (("克街", "Heard Street", "235"), ("天樂里", "Tin Lok Lane", "236"))


@lru_cache(maxsize=2)
def board(i):
    zh, en, stop = STOP[i]
    bus = next(v for v in read(STUDY / "stops.json")["records"] if v["stop_id"] == stop)
    im = Image.new("RGB", (498, 938), "#e6e0c9")
    d = ImageDraw.Draw(im)
    d.rectangle((0, 0, 498, 170), fill="#205447")
    typeset(im, (24, 18, 166, 73), zh, "f1dfb2", "sans", stretch=False)
    typeset(im, (19, 109, 284, 39), en, "ffffff", "en", stretch=False)
    typeset(im, (302, 30, 161, 38), "灣仔道", "ffdc86", "sans")
    typeset(im, (304, 84, 155, 22), "Wan Chai Rd", "e3dfcf", "en")
    keys = sorted(bus["services"], key=lambda t: (t[0] == "N", len(t), t))
    for j, key in enumerate(keys):
        y = 186 + j * 61
        d.rounded_rectangle(
            (14, y, 111, y + 48),
            radius=6,
            fill="#1e4478" if key.startswith("N") else "#a73526",
        )
        typeset(im, (21, y + 6, 84, 37), key, "ffffff", "en", stretch=False)
        text = bus["services"][key].replace(" ", "").split("(")[0].split("/")[0]
        target = bus["services"][key].split(" - ")[-1].split("(")[0].strip()
        typeset(
            im,
            (126, y + 5, 290, 25),
            text + " － " + target,
            "283634",
            "regular",
            stretch=False,
        )
        d.line([(12, y + 55), (476, y + 55)], fill="#9c9c8b", width=2)
        d.line([(137, y + 40), (453, y + 40)], fill="#877859", width=3)
        for u in [140, 452]:
            d.ellipse(
                (u - 4, y + 36, u + 4, y + 44),
                fill="#a23930" if u == 140 else "#254b42",
            )
    d.rectangle((0, 875, 498, 938), fill="#215249")
    typeset(im, (22, 891, 146, 32), "巴士路線", "eee2c1", "sans")
    typeset(im, (304, 893, 157, 31), "BUS ROUTES", "f9ebbf", "cond")
    return im


def topboard(i):
    im = Image.new("RGB", (984, 102), "#245244")
    d = ImageDraw.Draw(im)
    d.rectangle((0, 88, 984, 94), fill="#b2a069")
    d.rectangle((0, 96, 984, 100), fill="#e2d9a0")
    zh, en, n = STOP[i]
    typeset(im, (36, 10, 141, 63), zh, "fffbda", "sans", stretch=False)
    typeset(im, (217, 18, 329, 47), en.upper(), "fbf7dc", "cond", stretch=False)
    typeset(im, (774, 13, 153, 57), "灣仔道", "d3bc83", "ming")
    return im


def stop_signs():
    g = G(road)
    for i, s in enumerate((22, 262)):
        x = s + 3.1
        y = 5.97
        g.tube((x, y, 0.145), (x, y, 3.07), 0.046, "Enamel", RED, 12, True)
        g.tube((x, y, 0.141), (x, y, 0.23), 0.093, "Drain", "564d43", 10, True)
        for z, r in [(2.76, 0.347), (2.74, 0.341)]:
            g.tube((x - 0.045, y, z), (x + 0.045, y, z), r, "Enamel", RED, 32, True)
        g.box([x, y, 1.834], [0.107, 0.587, 1.098], "Alloy", "625b51", 0.018)
        im = Image.new("RGB", (227, 122), "#b9211d")
        typeset(im, (13, 8, 201, 62), "巴士站", "fff1dc", "sans")
        typeset(im, (24, 80, 179, 34), "BUS STOP", "eee2b8", "cond")
        for k in [-1, 1]:
            t = np.linspace(0, pi * 2, 28)
            g.pipe(
                np.c_[
                    x + k * 0.05 + t * 0,
                    y + 0.315 * np.sin(t),
                    2.76 + 0.315 * np.cos(t),
                ],
                0.009,
                "Enamel",
                "f7dec4",
                6,
            )
            g.picture(
                rect([x + 0.055 * k, y, 2.76], 0.499, 0.271, axis=(0, k, 0)), im, "Face"
            )
            g.picture(
                rect([x + 0.055 * k, y, 1.834], 0.546, 1.039, axis=(0, k, 0)),
                board(i),
                "Poster",
            )
        for z in (0.46, 0.5, 1.197, 2.417):
            g.tube((x, y, z), (x, y, z + 0.031), 0.051, "Steel", "b09f83", 10)
    return g


def shelter(ob, lod):
    g = G(local(ob))
    i = int(ob["id"].split("-")[-1])

    def box(p, size, m, c, b=0.0):
        g.box(p, size, m, c, b if not lod else 0.0)

    for x in [-1.87, 0, 1.87]:
        box([x, 0.54, 1.191], [0.198, 0.198, 2.382], "Powder", TRIM, 0.027)
        box([x, 0.54, 0.061], [0.25, 0.25, 0.122], "Iron", DARK, 0.017)
        if not lod:
            box([x, 0.54, 0.245], [0.218, 0.223, 0.231], "Alloy", STEEL, 0.011)
            for z in (0.339, 1.03, 2.08, 2.16):
                box([x, 0.54, z], [0.213, 0.213, 0.027], "Steel", "908673", 0.012)
            for k in (-1, 1):
                g.tube([x, 0.438, 1.79], [x, -0.536, 2.36], 0.029, "Steel", STEEL, 9)
                g.tube(
                    [x + k * 0.086, 0.347, 0.389],
                    [x + k * 0.086, 0.347, 2.286],
                    0.014,
                    "Alloy",
                    ALU,
                    6,
                )
    # rolled roof has an actual rim, gutters, ribs and separate translucent returns.
    xs = np.linspace(-2.18, 2.18, 18)
    v = np.linspace(-0.87, 0.83, 16)
    x, y = np.meshgrid(xs, v)
    z = 2.454 + 0.046 * np.cos(y * 3.12)
    g.sheet(np.stack([x, y, z], -1), "Alloy", "aab4a8")
    for u in [-2.125, 2.125]:
        box([u, -0.028, 2.408], [0.106, 1.71, 0.17], "Powder", POST, 0.024)
    for u in [-0.831, 0.761]:
        box([0, u, 2.381], [4.35, 0.099, 0.247], "Alloy", "365e56", 0.021)
    for u in [-0.934, 0.934]:
        g.front(u, 0.535, 1.333, 1.685, 1.976, "Glass", GLASS)
        for z0 in [0.362, 2.308]:
            box([u, 0.532, z0], [1.741, 0.064, 0.064], "Steel", ALU, 0.004)
        box([u, 0.497, 1.283], [1.717, 0.018, 0.069], "Powder", "678c81")
        if not lod:
            box([u, 0.497, 1.345], [1.74, 0.022, 0.017], "Enamel", "d5c28a")
        box([u, -0.42, 2.349], [1.51, 0.137, 0.046], "Fluor", "ffefc8", 0.007)
    box([1.87, -0.073, 1.23], [0.117, 1.15, 1.93], "Alloy", "48635e", 0.027)
    for x0 in [-1.43, 0.69]:
        box([x0, 0.19, 0.219], [0.091, 0.22, 0.438], "Steel", STEEL, 0.012)
        box([x0, 0.19, 0.038], [0.171, 0.284, 0.065], "Drain", "747067", 0.008)
    for j in range(5):
        box(
            [-0.35, -0.011 + 0.099 * j, 0.451],
            [2.602, 0.087, 0.058],
            "TimberHK",
            "94613d",
            0.014,
        )
    for j in range(3):
        box(
            [-0.35, 0.431, 0.66 + 0.089 * j],
            [2.602, 0.052, 0.077],
            "TimberHK",
            "905e3e",
            0.012,
        )
    if lod < 2:
        for x0 in np.arange(-1.62, 2.0, 0.662):
            g.pipe(
                np.c_[x0 + v * 0, v, 2.411 + 0.031 * np.cos(v * 3.12)],
                0.021,
                "Steel",
                STEEL,
                6,
            )
        g.picture(rect((0, -0.885, 2.384), 2.762, 0.221), topboard(i), "Box")
        for k in [-1, 1]:
            g.picture(
                rect((1.87 + 0.064 * k, -0.147, 1.223), 0.912, 1.811, axis=(0, k, 0)),
                board(i),
                "Face",
            )
        for x0 in (-1.574, -0.699, 0.133, 0.923):
            g.pipe(
                [
                    [x0, 0.43, 0.46],
                    [x0, 0.43, 0.692],
                    [x0, 0.032, 0.684],
                    [x0, -0.028, 0.639],
                    [x0, -0.028, 0.469],
                ],
                0.015,
                "Alloy",
                STEEL,
                7,
            )
    return g


def bench(ob, lod):
    g = G(local(ob))
    for k in [-1, 1]:
        x = 0.748 * k
        for y in [-0.231, 0.244]:
            g.box(
                (x, y, 0.196),
                (0.073, 0.122, 0.392),
                "Iron",
                "46473c",
                0.014 if not lod else 0.0,
            )
            g.box(
                (x, y, 0.029),
                (0.187, 0.194, 0.058),
                "Iron",
                "44443b",
                0.012 if not lod else 0.0,
            )
        g.box((x, 0, 0.381), (0.123, 0.68, 0.088), "Iron", "555950")
        g.tube((x, 0.231, 0.18), (x, 0.342, 0.933), 0.041, "Iron", "4b5041", 7)
        g.pipe(
            [
                [x, 0.284, 0.61],
                [x, 0.201, 0.666],
                [x, -0.141, 0.648],
                [x, -0.242, 0.594],
                [x, -0.259, 0.426],
            ],
            0.029,
            "Powder",
            "555c50",
            7,
        )
    for j in range(6):
        g.box(
            (0, -0.262 + j * 0.105, 0.451),
            (1.91, 0.088, 0.049),
            "TimberHK",
            "8c5834",
            0.011 if not lod else 0.0,
        )
    for j in range(4):
        g.box(
            (0, 0.26 + j * 0.014, 0.613 + 0.092 * j),
            (1.91, 0.052, 0.078),
            "TimberHK",
            "925d3a",
            0.012 if not lod else 0.0,
            R=matx(-9),
        )
    return g


def bollard(ob, lod):
    g = G(local(ob))
    m = 14 if not lod else 8
    for a, b, r, c, s in [
        (0, 0.093, 0.137, "4e5249", "Iron"),
        (0.09, 0.21, (0.109, 0.085), "414740", "Iron"),
        (0.18, 0.714, (0.088, 0.079), "3a5144", "Powder"),
        (0.714, 0.91, 0.086, "40574a", "Powder"),
        (0.912, 0.972, (0.107, 0.086), "4b5849", "Powder"),
        (0.97, 1.032, (0.086, 0.042), "40574a", "Powder"),
        (0.783, 0.871, 0.089, "dba83d", "Reflector"),
    ]:
        g.tube((0, 0, a), (0, 0, b), r, s, c, m, True)
    for h in [0.097, 0.188, 0.717, 0.928]:
        g.tube((0, 0, h), (0, 0, h + 0.023), 0.115, "Steel", "757969", m, True)
    return g


def pole(g, h, lod, signal):
    r = 1.0 if signal else 0.88
    m = [16, 10, 8][lod]
    g.tube([0, 0, 0], [0, 0, 0.081], 0.219 * r, "Drain", "716c60", m, True)
    g.tube(
        [0, 0, 0.069], [0, 0, 0.852], (0.166 * r, 0.142 * r), "Steel", "8b8c82", m, True
    )
    g.tube([0, 0, 0.785], [0, 0, h], (0.126 * r, 0.068 * r), "Steel", "939891", m, True)
    for z, w, d in [
        (0.104, 0.178, 0.036),
        (0.799, 0.151, 0.063),
        (0.886, 0.133, 0.048),
        (h - 0.134, 0.093, 0.125),
    ]:
        g.tube([0, 0, z], [0, 0, z + d], w * r, "Alloy", "7c8078", m, True)
    if lod < 2:
        g.box(
            [0, -0.149 * r, 0.478], [0.159 * r, 0.039, 0.397], "Iron", "56564e", 0.017
        )
        g.box(
            [0, -0.159 * r, 0.478], [0.141 * r, 0.034, 0.373], "Steel", "9c9b8f", 0.013
        )
        for z in (0.32, 0.626):
            g.tube(
                [0, -0.175 * r, z], [0, -0.19 * r, z], 0.012, "Steel", "4d4f4b", 6, True
            )
        for angle in np.linspace(0, 2 * pi, 9)[:-1]:
            p = 0.18 * r * np.array([cos(angle), sin(angle), 0])
            g.tube(
                p + [0, 0, 0.068], p + [0, 0, 0.113], 0.013, "Steel", "68665e", 6, True
            )
        for z in (1.18, 1.263):
            g.tube([0, 0, z], [0, 0, z + 0.056], 0.127 * r, "Powder", "424e49", m, True)
        g.box([0, -0.121 * r, 1.804], [0.132, 0.038, 0.163], "Enamel", "e8dfbd", 0.009)
        for z in np.arange(1.777, 1.877, 0.021):
            g.box([0, -0.143 * r, z], [0.104, 0.013, 0.009], "Ink", "45483c")


def streetlight(ob, lod):
    g = G(local(ob))
    pole(g, 8.206, lod, False)
    a = np.linspace(0, pi * 0.468, 12 if not lod else 7)
    xs = 1.12 * (1 - np.cos(a))
    z = 8.145 + 1.128 * np.sin(a)
    g.pipe(np.c_[xs, xs * 0, z], 0.061, "Steel", "83847a", 10 - lod * 2)
    g.tube([xs[-1], 0, z[-1]], [2.761, 0, 9.307], (0.057, 0.048), "Alloy", "818579", 9)
    g.tube([0, 0, 7.698], [1.59, 0, 9.303], 0.026, "Alloy", "777b78", 7)
    g.box([2.718, 0, 9.341], [0.941, 0.377, 0.18], "Alloy", "a4aaa7", 0.071)
    g.box([2.741, 0, 9.275], [0.962, 0.401, 0.068], "Powder", "697268", 0.023)
    g.box([2.857, 0, 9.225], [0.59, 0.337, 0.068], "Glaze", "c1c5c4", 0.021)
    if lod == 0:
        for x in np.arange(2.541, 3.14, 0.052):
            g.box([x, 0, 9.193], [0.011, 0.291, 0.018], "Steel", "878d88")
    return g


def masks(g, x, y, z, r, depth, lod):
    # Pressed black visors, trimmed at an angle, unobstructed lower segment.
    t = np.linspace(-0.25, np.pi + 0.25, 16 if not lod else 9)
    rim = np.c_[x + r * np.cos(t), t * 0 + y, z + r * np.sin(t)]
    front = rim.copy()
    front[:, 1] -= depth * (0.45 + np.sin(t) * 0.57)
    g.sheet(np.stack([rim, front]), "Vinyl", "1e2120")
    if not lod:
        g.pipe(front, 0.007, "Iron", "292b27", 5)


def mast(ob, lod, phase):
    g = G(local(ob))
    pole(g, 7.29, lod, True)
    g.tube([0, 0, 6.89], [6.889, 0, 6.91], (0.121, 0.073), "Steel", "989b96", 10, True)
    g.tube([0.0, 0, 5.836], [1.717, 0, 6.87], 0.058, "Alloy", "7e817b", 8)
    for x in [1.52, 4.62, 5.82, 6.824]:
        g.tube(
            [x - 0.036, 0, 6.902],
            [x + 0.045, 0, 6.902],
            0.112 if x < 5.6 else 0.088,
            "Iron",
            "717469",
            10,
            True,
        )
    for y in (-0.127, 0.037):
        g.tube([5.82, y, 6.438], [5.82, 0, 6.895], 0.062, "Steel", "898e88", 9)
    if not lod:
        g.pipe(
            [
                [0.12, -0.064, 6.93],
                [0.78, -0.069, 6.741],
                [4.93, -0.062, 6.799],
                [5.686, -0.069, 6.822],
                [5.807, -0.071, 6.57],
            ],
            0.014,
            "Iron",
            "474a41",
            6,
        )
    g.box([5.82, 0, 5.989], [0.518, 0.28, 1.282], "Enamel", "bd7928", 0.037)
    g.box([5.82, -0.131, 5.989], [0.484, 0.071, 1.234], "Rubber", "1e201f", 0.022)
    g.box([5.82, -0.161, 5.989], [0.454, 0.034, 1.211], "Iron", "272823", 0.012)
    for x0 in [-0.218, 0.218]:
        g.box([5.82 + x0, -0.18, 5.99], [0.021, 0.012, 1.18], "Enamel", "e6ab3b")
    for name, z, c in [
        ("green", 5.6, "35ffb1"),
        ("yellow", 5.99, "ffc12e"),
        ("red", 6.38, "ff3619"),
    ]:
        lit = name == phase
        g.tube([5.82, -0.152, z], [5.82, -0.21, z], 0.169, "Rubber", "1c201e", 22, True)
        g.tube(
            [5.82, -0.209, z],
            [5.82, -0.223, z],
            0.141,
            "Lit" if lit else "Glaze",
            c if lit else "202623",
            22,
            True,
        )
        masks(g, 5.82, -0.201, z, 0.156, 0.274, lod)
        if not lod:
            for u in np.arange(-0.122, 0.13, 0.022):
                for v in np.arange(-0.122, 0.13, 0.022):
                    if u * u + v * v > 0.128**2:
                        continue
                    g.tube(
                        [5.82 + u, -0.221, z + v],
                        [5.82 + u, -0.227, z + v],
                        0.0081,
                        "LED" if lit else "Glass",
                        c if lit else "1e201b",
                        6,
                        True,
                    )
    g.box([0.389, -0.01, 2.52], [0.548, 0.241, 0.588], "Enamel", "bd7822", 0.046)
    g.box([0.389, -0.144, 2.52], [0.519, 0.074, 0.528], "Vinyl", "1d211f", 0.033)
    g.tube([0.045, 0, 2.54], [0.389, 0, 2.54], 0.072, "Iron", "625b44", 8)
    if lod < 2:
        masks(g, 0.389, -0.193, 2.501, 0.231, 0.204, lod)
        for u in [-1, 1]:
            g.box(
                [0.389 + 0.051 * u, -0.206, 2.436],
                [0.038, 0.029, 0.143],
                "Lens",
                "dc3423",
                0.011,
                R=maty(-14 * u),
            )
            g.box(
                [0.389 + 0.068 * u, -0.206, 2.544],
                [0.031, 0.029, 0.124],
                "Lens",
                "db2c21",
                0.013,
            )
        g.box([0.389, -0.202, 2.536], [0.112, 0.027, 0.151], "Lens", "cf3021", 0.012)
        g.tube(
            [0.389, -0.203, 2.66],
            [0.389, -0.223, 2.66],
            0.049,
            "Lens",
            "cf2b1c",
            10,
            True,
        )
        g.box([0.135, -0.045, 1.034], [0.183, 0.174, 0.27], "Enamel", "d69b29", 0.024)
        g.tube(
            [0.214, -0.045, 1.05],
            [0.241, -0.045, 1.05],
            0.057,
            "Rubber",
            "343c36",
            10,
            True,
        )
    return g


def build():
    yield "buildings", "street/stops", stop_signs()
    originals = DOC["instances"]
    for family in (
        "streetlight_hk",
        "mast-red",
        "mast-green",
        "mast-yellow",
        "bollard",
        "bus_shelter-0-seated",
        "bus_shelter-1-seated",
        "bench-40-seated",
        "bench-41-seated",
    ):
        f = family.split("-")[0]
        ob = next(
            i
            for i in originals
            if i["family"] == family or (f == "mast" and i.get("signal_group_id"))
        )
        for lod in range(3):
            if f == "mast":
                g = mast(ob, lod, family.split("-")[1])
            else:
                g = {
                    "streetlight_hk": streetlight,
                    "bollard": bollard,
                    "bus_shelter": shelter,
                    "bench": bench,
                }[f](ob, lod)
            yield f"inst/{family}/{lod}", f"props/{family}_{lod}", g
