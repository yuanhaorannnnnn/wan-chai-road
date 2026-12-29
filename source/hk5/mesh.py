"""Metre-scale procedural components. One source for flat GLBs, the sensor pass and the Cycles rig."""

from __future__ import annotations
from functools import lru_cache
from collections import defaultdict
from math import sin, cos
import json
import struct
import numpy as np
from PIL import Image
from tools.city_compiler.geometry import Mesh, glb, jpeg, normals
from tools.hk_pilot.alignment import frame, height, position, L

# Roughness, metallic in the portable GLB. Fine response and thin glass in pigment.py.
SURFACE = {
    "Wall": (0.83, 0.0),
    "Terrazzo": (0.58, 0.0),
    "Tile": (0.34, 0.01),
    "Concrete": (0.82, 0.0),
    "Stone": (0.77, 0.0),
    "Brick": (0.86, 0.0),
    "Kerb": (0.73, 0.0),
    "Grit": (0.88, 0.0),
    "Grime": (0.92, 0.0),
    "Bitumen": (0.52, 0.0),
    "Asphalt": (0.67, 0.0),
    "Repair": (0.61, 0.0),
    "Coal": (0.69, 0.0),
    "Tar": (0.55, 0.0),
    "Paint": (0.49, 0.01),
    "Puddle": (0.06, 0.0),
    "Drain": (0.49, 0.72),
    "Iron": (0.48, 0.64),
    "Steel": (0.34, 0.79),
    "Alloy": (0.29, 0.63),
    "Chrome": (0.18, 0.94),
    "Copper": (0.41, 0.73),
    "Enamel": (0.29, 0.31),
    "PVC": (0.41, 0.05),
    "Powder": (0.54, 0.21),
    "TimberHK": (0.63, 0.0),
    "Card": (0.86, 0.0),
    "Ink": (0.59, 0.02),
    "Glass": (0.075, 0.1),
    "Bottle": (0.18, 0.23),
    "Glaze": (0.23, 0.21),
    "Garage": (0.36, 0.58),
    "Paper": (0.55, 0.0),
    "Poster": (0.45, 0.0),
    "Face": (0.43, 0.1),
    "Sign": (0.27, 0.09),
    "Box": (0.26, 0.18),
    "Fluor": (0.18, 0.05),
    "Lit": (0.21, 0.02),
    "Cabinet": (0.35, 0.05),
    "Lens": (0.17, 0.36),
    "LED": (0.26, 0.13),
    "Canvas": (0.85, 0.0),
    "MeshScreen": (0.71, 0.0),
    "Lamplit": (0.53,0.0),
    "Cloth": (0.91, 0.0),
    "Curtain": (0.87, 0.0),
    "Roller": (0.47, 0.21),
    "Bark": (0.97, 0.0),
    "Leaf": (0.52, 0.02),
    "LeafDry": (0.87, 0.0),
    "Fruit": (0.42, 0.0),
    "Rubber": (0.78, 0.0),
    "Tyre": (0.72, 0.0),
    "Taxi": (0.205, 0.39),
    "Reflector": (0.23, 0.46),
    "Vinyl": (0.54, 0.0),
    "Decal": (0.22, 0.27),
    "Frit": (0.22, 0.55),
    "Mirror": (0.056, 0.94),
    "Shadow": (0.93, 0.0),
}
Q = np.array([[0, 1, 2], [0, 2, 3]], "i4")
E = np.eye(3)
Z = np.array([0.0, 0.0, 1.0])


def matz(deg):
    a = np.deg2rad(deg)
    return np.array([[cos(a), -sin(a), 0], [sin(a), cos(a), 0], [0, 0, 1]])


def matx(deg):
    a = np.deg2rad(deg)
    return np.array([[1, 0, 0], [0, cos(a), -sin(a)], [0, sin(a), cos(a)]])


def maty(deg):
    a = np.deg2rad(deg)
    return np.array([[cos(a), 0, sin(a)], [0, 1, 0], [-sin(a), 0, cos(a)]])


@lru_cache(maxsize=4096)
def rgb(s):
    if len(s) != 6:
        raise ValueError(s)
    return np.array([int(s[k : k + 2], 16) for k in (0, 2, 4)], float)


def srgb(c):
    return rgb(c) if isinstance(c, str) else np.asarray(c, float)


def mix(c, e, f):
    return srgb(c) * (1 - f) + srgb(e) * f


def tint(c, p):
    return np.clip(srgb(c) * p, 0, 255)


def ink(c):
    a = np.asarray(c).clip(0, 255) / 255.0
    return np.round((a**2.2) * 255).astype("u1")


def norm(v):
    return v / np.maximum(1e-10, np.linalg.norm(v, axis=-1, keepdims=True))


def vector(v):
    return np.asarray(v, float)


def along(a, b, step, pad=0.0):
    return np.linspace(a + pad, b - pad, max(2, 1 + int(np.ceil((b - a) / step))))


def replicate(f, n, nv):
    return (np.arange(n, dtype="i4")[:, None, None] * nv + f[None, :, :]).reshape(-1, 3)


def ortho(n):
    # Right handed x,y for each direction of extrusion
    n = norm(n)
    u = norm(np.cross(n, np.where(np.abs(n[:, 2:3]) > 0.96, E[1], Z)))
    return u, np.cross(n, u)


def to_world(q):
    t = q[:, 0]
    s = t.clip(0, L)
    p, d, n = frame(s)
    return p + (t - s)[:, None] * d + q[:, 1:2] * n, d, n


def road_xyz(q):
    p, _, _ = to_world(q)
    return np.column_stack([p, q[:, 2] + height(q[:, 0].clip(0, 315))])


def road(q, normals):
    p, d, n = to_world(q)
    # gradients transformed by the inverse transpose of the road frame
    slope = height(q[:, 0].clip(0, 315), 1)
    a = normals[:, 0] - normals[:, 2] * slope
    world = np.column_stack([p, q[:, 2] + height(q[:, 0].clip(0, 315))])
    return world, norm(np.c_[d * a[:, None] + n * normals[:, 1:2], normals[:, 2]])


def rigid(pos, rotation=E, scale=None):
    r = np.array(rotation)
    p = np.array(pos)

    def transform(q, n):
        v = q @ r.T + p
        ns = n @ r.T
        return (v / scale, norm(ns * scale)) if scale is not None else (v, ns)

    return transform


def street(s, y, z=0, slope=False):
    _, d, n = frame(s)
    f = norm(np.r_[d, height(s, 1) if slope else 0.0])
    side = np.r_[n, 0.0]
    return rigid(
        [*position(s, y), height(s) + z], np.stack([f, side, np.cross(f, side)], 1)
    )


# Four vertices per side with separate normals. Eight clipped corner caps
# and twelve bevel strips share those vertices and interpolate normals.
def cube():
    points = []
    norms = []
    faces = []
    for axis in range(3):
        for d in [1, -1]:
            n = E[axis] * d
            u = E[(axis + 1) % 3]
            v = np.cross(n, u)
            faces.extend(len(points) + Q)
            points.extend([n - u - v, n + u - v, n + u + v, n - u + v])
            norms.extend([n] * 4)
    c = np.array(points)
    n = np.array(norms)

    def choose(i, j, sign):
        return np.flatnonzero(np.all(c == sign, 1) & (n[:, i] == j))[0]

    def add(ids):
        a, b, d = (c[ids] * 0.74 + n[ids] * 0.26)[:3]
        if np.dot(np.cross(b - a, d - a), a) < 0:
            ids = ids[::-1]
        if len(ids) == 3:
            faces.append(ids)
        else:
            faces.extend(np.array(ids)[Q])

    for s in np.unique(c, axis=0):
        add([choose(i, s[i], s) for i in range(3)])
        for axis in range(3):
            if s[axis] < 0:
                continue
            t = s.copy()
            t[axis] = -1
            a, b = (axis + 1) % 3, (axis + 2) % 3
            add(
                [
                    choose(a, s[a], s),
                    choose(b, s[b], s),
                    choose(b, t[b], t),
                    choose(a, t[a], t),
                ]
            )
    return c, n, np.array(faces, "i4")


CUBE, CN, CF = cube()


def bars(a, b, r, m=8, caps=False):
    a = np.atleast_2d(a)
    b = np.atleast_2d(b)
    n = norm(b - a)
    u, v = ortho(n)
    t = np.arange(m) * 2 * np.pi / m
    radial = (
        np.cos(t)[None, :, None] * u[:, None, :]
        + np.sin(t)[None, :, None] * v[:, None, :]
    )
    radius = np.array(r)
    if radius.ndim == 0:
        radius = np.full((len(a), 1), r)
    radius = radius.reshape(len(a), -1)
    start = radial * radius[:, None, :1] + a[:, None, :]
    end = radial * radius[:, None, -1:] + b[:, None, :]
    i = np.arange(m, dtype="i4")
    j = (i + 1) % m
    f = np.stack([i, j, j + m, i + m], 1)[:, Q].reshape(-1, 3)
    if caps:
        fan = np.column_stack([i[: m - 2] * 0, i[1:-1], i[2:]])
        f = np.vstack([f, fan[:, ::-1] + 2 * m, fan + 3 * m])
        top = np.repeat(n[:, None, :], m, 1)
        return (
            np.concatenate([start, end, start, end], 1),
            np.concatenate([radial, radial, -top, top], 1),
            f,
        )
    return np.concatenate([start, end], 1), np.concatenate([radial, radial], 1), f


def glb_rgb(parts):
    """Extend the compiler's layout by two optional core glTF attributes. No external URIs."""
    b = glb(parts)
    size = struct.unpack_from("<I", b, 12)[0]
    doc = json.loads(b[20 : 20 + size])
    data = bytearray(b[28 + size :])
    for part, entry, mat in zip(
        parts, doc["meshes"][0]["primitives"], doc["materials"]
    ):

        def attribute(key, a, coding, dims):
            doc["bufferViews"].append(
                dict(buffer=0, byteOffset=len(data), byteLength=a.nbytes)
            )
            doc["accessors"].append(
                dict(
                    bufferView=len(doc["bufferViews"]) - 1,
                    count=len(a),
                    normalized=(coding == 5121),
                    componentType=coding,
                    type=dims,
                )
            )
            entry["attributes"][key] = len(doc["accessors"]) - 1
            data.extend(a.tobytes())

        if getattr(part, "rgba", None) is not None:
            attribute("COLOR_0", part.rgba, 5121, "VEC4")
        if part.uv is not None and not part.photo:
            attribute("TEXCOORD_0", part.uv.astype("<f4"), 5126, "VEC2")
        if part.label in ("Glass", "Taxi", "Mirror"):
            mat["extras"] = {
                "surface_response": {
                    "Glass": "thin_sheet",
                    "Taxi": "paint_clearcoat",
                    "Mirror": "specular",
                }[part.label]
            }
        if part.label in ("LED", "Fluor", "Lit", "Box"):
            mat["emissiveFactor"] = (
                [0.4, 0.38, 0.34] if part.label != "Box" else [0.09, 0.09, 0.09]
            )
            if part.photo:
                mat["emissiveTexture"] = mat["pbrMetallicRoughness"]["baseColorTexture"]
    doc["buffers"][0]["byteLength"] = len(data)
    j = json.dumps(doc, separators=(",", ":"), allow_nan=False).encode()
    j += b" " * (-len(j) % 4)
    return (
        struct.pack("<4sIII4s", b"glTF", 2, 28 + len(j) + len(data), len(j), b"JSON")
        + j
        + struct.pack("<I4s", len(data), b"BIN\0")
        + data
    )


class G:
    """Batch by physical surface. Inputs are sRGB byte triplets, unfitted metric local coordinates."""

    def __init__(self, transform=None):
        self.transform = transform
        self._b = defaultdict(list)
        self._q = defaultdict(list)
        self._pipes = defaultdict(list)
        self._art = defaultdict(list)
        self._parts = defaultdict(list)

    def box(self, p, size, surface, c="ffffff", bevel=0.0, R=None):
        self._b[surface, bool(bevel), R is not None].append(
            (p, size, srgb(c), bevel, R)
        )

    def boxes(self, p, size, surface, c, bevel=0.0, R=None):
        p = np.atleast_2d(p)
        shape = (len(p), 1, 3)
        half = np.broadcast_to(size, p.shape).reshape(shape) * 0.5
        if (half <= 0.0).any():
            raise ValueError((surface, "nonpositive size", np.min(half, axis=0)))
        v = half * CUBE
        n = np.broadcast_to(CN, v.shape)
        f = CF[:12]
        if np.any(bevel):
            b = np.minimum(
                np.asarray(bevel).reshape(-1, 1, 1),
                np.min(half, axis=-1, keepdims=True) * 0.86,
            )
            v -= b * (CUBE - CN)
            f = CF
        if R is not None:
            R = np.asarray(R)
            v = v @ R.swapaxes(-1, -2)
            n = n @ R.swapaxes(-1, -2)
        self.batch(v + p[:, None, :], f, surface, c, n)

    def tube(self, a, b, r, surface, c, m=8, cap=False):
        self._pipes[surface, m, cap].append(
            (a, b, (r, r) if np.ndim(r) == 0 else r, srgb(c))
        )

    def tubes(self, a, b, r, surface, c, m=8, cap=False):
        v, n, f = bars(a, b, r, m, cap)
        self.batch(v, f, surface, c, n)

    def pipe(self, line, r, surface, c, m=8, caps=False):
        p = np.asarray(line)
        self.tubes(p[:-1], p[1:], r, surface, c, m, caps)

    def quad(self, p, surface, c, uv=None):
        self._q[surface, uv is not None].append((p, srgb(c), uv))

    def quads(self, v, surface, c, uv=None, n=None):
        v = np.array(v)
        if n is None:
            out = norm(np.cross(v[:, 1] - v[:, 0], v[:, 3] - v[:, 0]))
            n = np.repeat(out[:, None, :], 4, 1)
        self.batch(v, Q, surface, c, n, uv)

    def front(self, x, y, z, w, h, surface, c):
        self.quad(rect((x, y, z), w, h), surface, c)

    def picture(self, points, im, surface="Sign"):
        self._art[surface].append((points, im))

    def sheet(self, grid, surface, c, uv=None, smooth=True):
        # rows in v, columns in u. Normals face u cross v.
        grid = np.array(grid)
        h, w = grid.shape[:2]
        i = np.arange(h * w).reshape(h, w)
        q = np.stack([i[:-1, :-1], i[:-1, 1:], i[1:, 1:], i[1:, :-1]], -1).reshape(
            -1, 4
        )
        if smooth:
            self.raw(grid.reshape(-1, 3), q[:, Q].reshape(-1, 3), surface, c, uv=uv)
        else:
            self.quads(
                grid.reshape(-1, 3)[q],
                surface,
                c,
                None if uv is None else uv.reshape(-1, 2)[q],
            )

    def batch(self, v, f, surface, c, n, uv=None):
        rgb0 = (
            np.broadcast_to(srgb(c), v.shape)
            if np.ndim(c) == 3
            else np.broadcast_to(
                np.broadcast_to(srgb(c), (len(v), 3))[:, None, :], v.shape
            )
        )
        self.raw(
            v.reshape(-1, 3),
            replicate(f, len(v), v.shape[1]),
            surface,
            rgb0.reshape(-1, 3),
            n.reshape(-1, 3),
            uv,
        )

    def raw(self, v, f, surface, c="ffffff", n=None, uv=None):
        v = np.asarray(v, dtype="f8")
        f = np.asarray(f, dtype="i4")
        if n is None:
            n = normals(v, f)
        colors = np.broadcast_to(srgb(c), v.shape)
        self._parts[surface, uv is not None].append(
            (v, f, colors, n, None if uv is None else np.array(uv).reshape(-1, 2))
        )

    def pack(self, v, f, c, n, surface, uv, photo=None):
        if self.transform:
            v, n = self.transform(v, n)
        v = np.ascontiguousarray(v, "f4")
        # Cull triangles collapsed by float32 storage. No inaccurate normal repairs.
        if f.min() < 0:
            raise ValueError(surface)
        a, b, d = v[f.T]
        ok = np.any(np.cross(b - a, d - a) != 0.0, axis=1)
        if not np.all(ok):
            f = f[ok]
            if len(f) == 0:
                return None
        r, m = SURFACE[surface]
        p = Mesh(
            v,
            f,
            surface,
            uv=uv,
            photo=photo,
            normals=n.astype("f4"),
            roughness=r,
            metallic=m,
        )
        if c is not None:
            p.rgba = np.column_stack([ink(c), np.full(len(v), 255, "u1")])
        return p

    def meshes(self):
        for (key, bev, rot), a in self._b.items():
            p, s, c, b, r = zip(*a)
            self.boxes(p, s, key, c, b if bev else 0, r if rot else None)
        self._b.clear()
        for (key, m, caps), a in self._pipes.items():
            p, q, r, c = zip(*a)
            self.tubes(p, q, r, key, c, m, caps)
        self._pipes.clear()
        for (key, tex), a in self._q.items():
            p, c, t = zip(*a)
            self.quads(p, key, c, t if tex else None)
        self._q.clear()
        for (key, textured), a in self._parts.items():
            v, f, c, n, uv = zip(*a)
            indices = np.concatenate(
                [
                    b + s
                    for b, s in zip(
                        f, np.r_[0, np.cumsum([len(p) for p in v])].astype("i4")
                    )
                ]
            )
            mesh = self.pack(
                np.concatenate(v),
                indices,
                np.concatenate(c),
                np.vstack(n),
                key,
                np.vstack(uv) if textured else None,
            )
            if mesh is not None:
                yield mesh
        self._parts.clear()
        for surface, labels in self._art.items():
            for v, f, uv, photo in atlases(labels):
                yield self.pack(v, f, None, normals(v, f), surface, uv, photo)
        self._art.clear()


def rect(p, w, h, axis=(1, 0, 0), up=(0, 0, 1)):
    x = vector(axis) * (w * 0.5)
    z = vector(up) * (h * 0.5)
    return np.array([p - x - z, p + x - z, p + x + z, p - x + z])


def atlases(labels):
    # Pack small surfaces with a light bleed margin. Each sign is actual geometry and has a back.
    pending = sorted(labels, key=lambda a: -a[1].height)
    while pending:
        atlas = Image.new("RGB", (3072, 3072), "#353332")
        x = y = row = 0
        coords = []
        tex = []
        span = 0
        for idx, (q, im) in enumerate(pending):
            w, h = im.size
            if x + w + 6 > 3072:
                x = 0
                y += row
                row = 0
            if y + h + 6 > 3072:
                break
            atlas.paste(im, (x + 3, y + 3))
            coords.append(q)
            tex.append(
                [
                    [x + 4, y + h + 2],
                    [x + w + 2, y + h + 2],
                    [x + w + 2, y + 4],
                    [x + 4, y + 4],
                ]
            )
            x += w + 6
            row = max(row, h + 6)
            span = max(x, span)
        if not coords:
            raise ValueError("sign exceeds atlas")
        pending = pending[len(coords) :]
        atlas = atlas.crop((0, 0, span, y + row))
        yield (
            np.vstack(coords),
            replicate(Q, len(coords), 4),
            np.vstack(tex) / atlas.size,
            jpeg(atlas),
        )
