"""Street walls from the measured elevation strip. Geometry of every bay is an inference."""

from dataclasses import dataclass
from math import pi
import numpy as np
from tools.hk_pilot.alignment import height
from .mesh import road_xyz, rigid, norm, Z

# S start, end; levels ABOVE shop; setbacks, topology, render and trim tones,
# return depth at low/high station, initial bay width and whether service space over shop.
# Numbers follow the PlanD height breaks rather than a repeated module count.
NORTH = [
    (-10, 6, 3, 9.25, "shops", "ded4b2", "568383", 0, 0, 3.68),
    (6, 21, 3, 9.42, "market", "d0ccbe", "ab5342", 0, 0, 3.25),
    (21, 36, 4, 9.33, "liner", "f1d4ac", "80584a", 0, 15, 3.62),
    (48, 58, 4, 9.45, "grid", "dfc4ac", "806755", 15, 0, 3.14),
    (58, 79, 4, 9.31, "bank", "dad0bd", "485459", 0, 0, 4.6),
    (79, 92, 4, 9.54, "bank", "c1b4a8", "536776", 0, 0, 4.2),
    (92, 103, 3, 9.21, "arc", "ede7d2", "98765a", 0, 12, 3.16),
    (131, 138, 6, 9.58, "grid", "dfcbb0", "938470", 6, 7, 2.74),
    (160, 177, 21, 9.62, "rib", "c98375", "f1ddd3", 14, 0, 3.4),
    (177, 189, 2, 9.12, "market", "cec4a8", "387474", 0, 0, 3.64),
    (189, 204, 8, 9.38, "liner", "ebe2ce", "b0684c", 0, 0, 3.36),
    (204, 218, 9, 9.18, "grid", "c9c8ad", "727c67", 0, 0, 2.91),
    (218, 235, 8, 9.31, "court", "e4d9ca", "647962", 0, 0, 3.35),
    (235, 253, 9, 9.41, "shops", "d8d3c9", "5d8392", 0, 0, 3.86),
    (253, 269, 15, 9.61, "glass", "bcc4bd", "425964", 0, 0, 3.09),
    (269, 284, 15, 9.61, "glass", "c1c6bb", "425b62", 0, 0, 3.09),
    (284, 293, 7, 9.20, "grid", "d9b998", "834c3f", 0, 0, 2.8),
    (293, 302, 17, 9.44, "arc", "f0debc", "539083", 0, 15, 3.41),
]
SOUTH = [
    (-10, 12, 18, 9.39, "rib", "b98e7a", "504e49", 0, 0, 3.65),
    (12, 25, 19, 9.77, "hotel", "e1c1a3", "af8971", 0, 0, 3.71),
    (25, 40, 19, 9.78, "hotel", "dbbda6", "af8971", 0, 0, 3.71),
    (40, 50, 5, 9.35, "market", "d5ccbc", "4b715c", 0, 0, 3.45),
    (50, 65, 8, 9.26, "shops", "dbd7c5", "9d957d", 0, 0, 3.31),
    (65, 79, 8, 9.46, "arc", "f2d7c9", "bd574c", 0, 17, 3.21),
    (99, 114, 22, 9.52, "rib", "cb8c82", "f3ded2", 16, 0, 3.13),
    (114, 128, 9, 9.31, "court", "e0daca", "71755f", 0, 0, 3.48),
    (128, 141, 9, 9.21, "shops", "cdcdbd", "6e8d82", 0, 0, 3.64),
    (141, 153, 9, 9.28, "liner", "ebddbb", "509194", 0, 10, 3.52),
    (164, 179, 15, 9.62, "arc", "f3e5c9", "b9493b", 12, 0, 3.73),
    (179, 195, 24, 9.55, "bank", "9b9790", "4d686a", 0, 0, 4.08),
    (195, 209, 8, 9.32, "shops", "ddcbb1", "658681", 0, 0, 3.28),
    (209, 222, 19, 9.56, "grid", "d5b3a3", "8f6a59", 0, 0, 3.24),
    (222, 239, 23, 9.72, "hotel", "e1cab0", "9b7955", 0, 0, 3.73),
    (239, 255, 23, 9.72, "hotel", "e1cab0", "9b7955", 0, 0, 3.73),
    (255, 268, 9, 9.55, "court", "cdc7c8", "8c6069", 0, 0, 3.18),
    (268, 284, 24, 9.56, "rib", "d5bc9c", "746465", 0, 0, 3.33),
    (284, 300, 5, 9.25, "liner", "d6d2ba", "627b75", 0, 14, 3.5),
]


@dataclass
class Lot:
    id: int
    side: int
    a: float
    b: float
    stories: int
    distance: float
    style: str
    wall: str
    trim: str
    ret0: float
    ret1: float
    bay: float

    def __post_init__(self):
        self.s = self.a if self.side == 1 else self.b
        self.m = (self.a + self.b) / 2
        self.seed = 291049 + self.id * 256
        u, v = road_xyz(
            np.array(
                [[s, self.side * self.distance, 0] for s in (self.a, self.b)][
                    :: self.side
                ],
                float,
            )
        )
        self.origin = u.copy()
        self.origin[2] = height(self.m)
        self.width = float(np.linalg.norm((v - u)[:2]))
        self.d = norm((v - u) * [1, 1, 0])
        self.l = np.cross(Z, self.d)
        self.rotation = np.stack([self.d, self.l, Z], 1)
        self.matrix = rigid(self.origin, self.rotation)
        self.lobby = (
            4.54 if self.style not in ("bank", "hotel", "glass", "rib") else 4.94
        )
        self.h = {"market": 2.94, "bank": 3.58, "glass": 3.52, "hotel": 3.17}.get(
            self.style, 3.087
        )
        self.H = self.h * self.stories + self.lobby
        self.left, self.right = [self.ret0, self.ret1][:: self.side]
        self.radius = 0.0
        if self.left or self.right:
            self.radius = min(
                self.width * 0.325, 2.86 if self.style in ("liner", "arc") else 1.43
            )
        self.xl = (1 - pi * 0.5) * self.radius - self.left if self.left else 0.0
        self.xr = (
            self.width + (pi * 0.5 - 1) * self.radius + self.right
            if self.right
            else self.width
        )
        self.edges = [self.xl]
        if self.left:
            self.edges.extend([self.radius * (1 - pi * 0.5), self.radius])
        if self.right:
            self.edges.extend(
                [self.width - self.radius, self.width + (pi * 0.5 - 1) * self.radius]
            )
        self.edges.append(self.xr)

    def at(self, x):
        return self.s + (self.b - self.a) * x / self.width * self.side

    def pavement(self, x):
        return height(np.clip(self.at(x), 0, 315)) - self.origin[2] + 0.15

    def bend(self, q, n):
        if not self.radius:
            return self.matrix(q, n)
        a = np.zeros(len(q))
        v = q.copy()
        r = self.radius
        # Unfolded corner arc, x increases as seen from the street. Tangency at each side return.
        for sign, depth, offset in [
            (-1, self.left, r),
            (1, self.right, self.width - r),
        ]:
            if not depth:
                continue
            ids = sign * (q[:, 0] - offset) > 0
            t = sign * (q[ids, 0] - offset)
            theta = np.minimum(t / r, np.pi / 2)
            a[ids] = sign * theta
            v[ids, 0] = offset + sign * (r - q[ids, 1]) * np.sin(theta)
            v[ids, 1] = (
                r - (r - q[ids, 1]) * np.cos(theta) + np.maximum(t - r * np.pi / 2, 0)
            )
        c, s = np.cos(a), np.sin(a)
        return self.matrix(
            v, np.c_[c * n[:, 0] - s * n[:, 1], s * n[:, 0] + c * n[:, 1], n[:, 2]]
        )

    def divisions(self, span=None, margin=0.0):
        span = span or self.bay
        for idx, (a, b) in enumerate(zip(self.edges, self.edges[1:])):
            if b - a < 0.04:
                continue
            curved = (self.left and idx == 1) or (
                self.right and idx == len(self.edges) - 3
            )
            n = max(1, round((b - a) / (1.22 if curved else span)))
            xs = np.linspace(a + margin, b - margin, n + 1)
            for t, u in zip(xs, xs[1:]):
                yield t, u, curved, t >= self.width or u <= 0

    def strip(self, g, y, z, d, h, kind, col, bev=0):
        for a, b, arc, _ in self.divisions(50):
            count = max(1, round((b - a) / 0.28)) if arc else 1
            dx = (b - a) / count
            for j in range(count):
                g.box(
                    (a + dx * (j + 0.5), y, z),
                    (dx + 0.001, d, h),
                    kind,
                    col,
                    bev if count == 1 else 0.0,
                )


LOTS = [
    Lot(i, side, *entry)
    for i, (side, entry) in enumerate(
        [(1, e) for e in NORTH] + [(-1, e) for e in SOUTH]
    )
]
