"""Street-relative geometry. Offsets are positive to driver's left, units metres."""

from collections import defaultdict
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from tools.city_compiler.geometry import Mesh, jpeg
from .alignment import height, frame, L


def tint(hexval):
    return tuple((int(hexval[i : i + 2], 16) / 255) ** 2.2 for i in (0, 2, 4))


def road_xyz(a):
    s, y, z = a.T
    c, d, n = frame(s)
    return np.column_stack((c + n * y[:, None] + d * (s - s.clip(0, L))[:, None], z + height(s.clip(0, L))))


CORNERS = (
    np.array([[0, 0, 0], [1, 0, 0], [1, 1, 0], [0, 1, 0], [0, 0, 1], [1, 0, 1], [1, 1, 1], [0, 1, 1]]) - 0.5
)
FACES = np.array([[3, 2, 1, 0], [4, 5, 6, 7], [0, 1, 5, 4], [1, 2, 6, 5], [2, 3, 7, 6], [3, 0, 4, 7]])
QUAD = np.array([[0, 1, 2], [0, 2, 3]])


class Forms:
    def __init__(self):
        self.quads = defaultdict(list)
        self.labels = []

    def box(self, c, size, col):
        p = CORNERS * size + c
        self.quads[col].append(p[FACES])

    def panel(self, points, col):
        self.quads[col].append(np.array(points, float)[None])

    def bar(self, a, b, r, col, n=8):
        a, b = np.asarray(a, float), np.asarray(b, float)
        axis = b - a
        axis /= np.linalg.norm(axis)
        x = np.cross(axis, [0, 0, 1] if abs(axis[2]) < 0.99 else [1, 0, 0])
        x /= np.linalg.norm(x)
        theta = np.arange(n)[:, None] * (2 * np.pi / n)
        ring = r * (np.cos(theta) * x + np.sin(theta) * np.cross(axis, x))
        nxt = np.roll(ring, -1, axis=0)
        self.quads[col].append(np.stack([a + ring, a + nxt, b + nxt, b + ring], 1))

    def text(self, points, words, bg, fg="fff6e1", vertical=False):
        self.labels.append((points, words, bg, fg, vertical))

    def meshes(self):
        for key, rows in self.quads.items():
            q = np.concatenate(rows)
            xyz = road_xyz(q.reshape(-1, 3))
            faces = (np.arange(len(q))[:, None, None] * 4 + QUAD).reshape(-1, 3)
            name, _, col = key.partition(":")
            if not col:
                col, name = name, "Masonry"
            rough, metal = {
                "Glass": (0.18, 0.08),
                "Iron": (0.42, 0.66),
                "Trim": (0.35, 0.45),
                "Glaze": (0.21, 0.2),
                "Paint": (0.65, 0.04),
                "Rubber": (0.92, 0),
                "Taxi": (0.24, 0.48),
            }.get(name, (0.79, 0))
            yield Mesh(xyz, faces, name, tint(col), roughness=rough, metallic=metal)
        for start in range(0, len(self.labels), 48):
            batch = self.labels[start : start + 48]
            atlas = Image.new("RGB", (3072, 8 * 192))
            v, uv = [], []
            for i, (pts, words, bg, fg, vert) in enumerate(batch):
                x, y = (i % 6) * 512, (i // 6) * 192
                tile = Image.new("RGB", (512, 192), "#" + bg)
                if vert:
                    tile = tile.transpose(Image.Transpose.ROTATE_90)
                d = ImageDraw.Draw(tile)
                w, h = tile.size
                d.rectangle((5, 5, w - 6, h - 6), outline="#" + fg, width=2)

                def letter(s, c, size):
                    font = ImageFont.truetype(
                        "/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc", size, index=4
                    )
                    d.text(c, s, font=font, fill="#" + fg, anchor="mm")

                if vert:
                    for j, s in enumerate(words[0]):
                        letter(
                            s, (w / 2, (j + 0.5) * h / len(words[0])), min(113, int(440 / len(words[0])))
                        )
                    tile = tile.transpose(Image.Transpose.ROTATE_270)
                else:
                    letter(
                        words[0], (256, 70 if len(words) > 1 else 90), min(105, int(446 / len(words[0])))
                    )
                    if len(words) > 1:
                        letter(words[1], (256, 148), min(36, int(760 / len(words[1]))))
                atlas.paste(tile, (x, y))
                coords = np.array([[3, 189], [509, 189], [509, 3], [3, 3]])
                if vert:
                    coords = np.roll(coords, 1, axis=0)
                uv.extend((coords + [x, y]) / [3072, 1536])
                v.extend(pts)
            yield Mesh(
                road_xyz(np.asarray(v)),
                (np.arange(len(batch))[:, None, None] * 4 + QUAD).reshape(-1, 3),
                "Enamel",
                uv=np.array(uv),
                photo=jpeg(atlas),
                roughness=0.41,
            )


def face(x, y, z, width, h, side):
    a = width * 0.5 * side
    return [(x - a, y, z - h / 2), (x + a, y, z - h / 2), (x + a, y, z + h / 2), (x - a, y, z + h / 2)]


def end(x, y, z, width, h):
    return [
        (x, y + width / 2, z - h / 2),
        (x, y - width / 2, z - h / 2),
        (x, y - width / 2, z + h / 2),
        (x, y + width / 2, z + h / 2),
    ]


def canopy(spec):
    """Deterministic small-scale leaves on the shared banyan template for close views."""
    data = np.load(spec["lods"][0])
    f = data["triangles"]
    slots = data["pbr"][data["material_ids"]]
    faces = data["vertices"][f[slots[:, 1] > slots[:, 0]]] * spec["scale_m"]
    a, b, c = faces.transpose(1, 0, 2)
    area = np.linalg.norm(np.cross(b - a, c - a), axis=1)
    rng = np.random.default_rng(284)
    for rgb in ["2e5728", "4a6931", "345f20", "6e8335"]:
        n = 7800
        weights = rng.exponential(size=(n, 3))
        weights /= weights.sum(1, keepdims=True)
        middle = np.einsum("ijk,ij->ik", faces[rng.choice(len(faces), n, p=area / area.sum())], weights)
        middle += rng.normal(0, 0.064, size=middle.shape)
        angle = rng.uniform(-np.pi, np.pi, (n, 1))
        along = np.column_stack((np.cos(angle), np.sin(angle), rng.uniform(-1, 0.4, n))) * rng.uniform(
            0.065, 0.13, (n, 1)
        )
        across = np.column_stack((-np.sin(angle), np.cos(angle), rng.normal(0, 0.45, n))) * 0.048
        leaves = np.stack((middle - along, middle - across, middle + along, middle + across), 1)
        vertices = leaves.reshape(-1, 3) / spec["scale_m"]
        yield Mesh(
            np.clip(vertices, [-0.5, -0.5, 0], [0.5, 0.5, 1]),
            (np.arange(n)[:, None, None] * 4 + QUAD).reshape(-1, 3),
            "Banyan leaf",
            tint(rgb),
        )
