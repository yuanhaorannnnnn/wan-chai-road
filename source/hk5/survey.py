"""Trace frontage breaks and upper envelopes in the two retained survey tiles."""

import numpy as np
from scipy.spatial import cKDTree
from roadworld.district.geometry import primitives
from tools.hk_pilot.alignment import frame, height, L, position
from .base import A, CACHE, STUDY, write, digest
from PIL import Image, ImageDraw

CURVE = np.arange(0.0, L, 0.15)
INDEX = cKDTree(position(CURVE))


def station(p):
    _, i = INDEX.query(p[:, :2], workers=4)
    s = CURVE[i]
    pt, x, y = frame(s)
    delta = p[:, :2] - pt
    return s + (x * delta).sum(1), (y * delta).sum(1)


def local(p):
    s, y = station(p)
    return np.column_stack([s, y, p[:, 2] - height(s.clip(0, 315))])


def scan():
    import cv2

    cv2.setNumThreads(2)
    # Orthographic lateral projections of source points, colours fetched from the source UVs.
    gathered = []
    for path in sorted((A / "world/city/survey").glob("*-PlanD.glb")):
        for p in primitives(path.read_bytes()):
            image = cv2.imdecode(np.frombuffer(p.photo, np.uint8), cv2.IMREAD_COLOR)
            h, w = image.shape[:2]
            x, y = np.minimum([w - 1, h - 1], (p.uv * [w, h]).astype(int)).T
            gathered.append(np.c_[local(p.xyz), image[y, x, ::-1]].astype("f4"))
    data = np.vstack(gathered)
    np.save(CACHE / "observations.npy", data)
    return data


def measure():
    path = CACHE / "observations.npy"
    data = np.load(path) if path.is_file() else scan()
    report = []
    canvas = Image.new("RGB", (1800, 990), "#20242a")
    draw = ImageDraw.Draw(canvas)
    for k, side in enumerate((1, -1)):
        u, d, h = data[:, :3].T
        d = d * side
        hit = (d > 5) & (d < 28) & (u >= -20) & (u < 340) & (h > 0) & (h < 85)
        offset = 448 + 480 * k
        for j in range(0, 321, 10):
            draw.line(
                [(100 + j * 5, offset - 425), (100 + j * 5, offset)], fill="#485052"
            )
            draw.text((95 + j * 5, offset + 5), str(j), fill="#ebe6dc")
        for j in range(0, 85, 10):
            draw.text((2, offset - 5 * j - 6), str(j), fill="#f8e0ac")
            draw.line([(20, offset - 5 * j), (1796, offset - 5 * j)], fill="#3b444a")
        for j in np.flatnonzero(hit)[np.argsort(-d[hit])]:
            x = 100 + u[j] * 5
            y = offset - h[j] * 5
            color = tuple(
                (data[j, 3:] * (1.1 if d[j] < 17 else 0.63)).clip(0, 255).astype("u1")
            )
            draw.rectangle((x - 1, y - 1, x + 1, y + 1), fill=color)
        # Two independent depth bins. Only the nearest faces constrain the rebuilt frontage.
        for s in range(-10, 331, 5):
            samples = hit & (u > s - 2.5) & (u < s + 2.5)

            def band(a, b):
                idx = samples & (d >= a) & (d < b)
                return (
                    [
                        int(idx.sum()),
                        *np.round(np.percentile(h[idx], [50, 92, 99]), 1).tolist(),
                    ]
                    if idx.any()
                    else [0] * 4
                )

            row = dict(side=side, station=s, near=band(5, 14.4), behind=band(14.4, 28))
            report.append(row)
    canvas.save(STUDY / "frontage-survey.png")
    write(
        STUDY / "measured.json",
        dict(indices=["vertices", "median_m", "p92_m", "p99_m"], samples=report),
    )


if __name__ == "__main__":
    measure()


def build():
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import connected_components
    from tools.city_compiler.geometry import Mesh

    report = []
    # Preserve source points and UV coordinates outside the envelope actually replaced.
    # At road ends and at the junction mouths cut back farther so torn inner faces
    # do not float in front of real openings or cast a second overhang shadow.
    for p in sorted((A / "world/city/survey").glob("*-PlanD.glb")):
        for tag in ("PlanD", "Capture"):
            src = p.with_name(p.name.replace("PlanD", tag))
            part = primitives(src.read_bytes())[0]
            xyz = part.xyz
            f = part.indices
            s, y, h = local(xyz[f].mean(1)).T
            d = abs(y)
            border = np.interp(
                s,
                [-55, -18, 0, 43, 79, 101, 140, 165, 198, 227, 275, 300, 348, 376],
                [26, 25, 24, 26, 28, 30, 34, 24, 23, 26, 24, 29, 37, 34],
            )
            valid = (d > border) & (h > -16)
            for x, k, hw in [
                (42, 1, 9),
                (90, -1, 15),
                (151, 1, 14),
                (158, -1, 8),
                (310, 1, 13),
                (310, -1, 13),
            ]:
                valid &= ~((abs(s - x) < hw) & (k * y > 0) & (d < 41) & (h < 24))
            ids = np.flatnonzero(valid)
            if not len(ids):
                continue
            # components based on quantized positions across duplicate UV seams
            v0, tri = np.unique(f[ids], return_inverse=True)
            tri = tri.reshape(-1, 3)
            cloud = np.rint(xyz[v0] * 2).astype("i8")
            _, vv = np.unique(
                cloud @ np.array([100000000, 10000, 1], dtype="i8"), return_inverse=True
            )
            u, v, w = vv[tri].T
            graph = coo_matrix(
                (np.ones(2 * len(u), dtype="i1"), (np.r_[u, v], np.r_[v, w])),
                shape=(vv.max() + 1,) * 2,
            )
            _, labels = connected_components(graph, directed=False)
            linked = labels[u]
            keep = np.bincount(linked)[linked] > (18 if tag == "Capture" else 55)
            ids = ids[keep]
            if not len(ids):
                continue
            sub, f2 = np.unique(f[ids], return_inverse=True)
            report.append(
                dict(
                    key=src.name,
                    sha256=digest(src),
                    input_triangles=len(f),
                    kept=len(ids),
                    dropped_near=int((~valid).sum()),
                    dropped_detached=int((~keep).sum()),
                )
            )
            np.savez_compressed(
                STUDY / ("mask-" + src.stem + ".npz"),
                retained_triangle_ids=ids.astype("u4"),
            )
            m = Mesh(
                xyz[sub],
                f2.reshape(-1, 3),
                tag,
                uv=part.uv[sub],
                photo=bytes(part.photo),
                normals=part.normal[sub],
            )
            yield "buildings" if tag == "PlanD" else "survey", "survey/" + src.stem, [m]
    write(STUDY / "recut.json", report)
