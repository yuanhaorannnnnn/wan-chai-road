"""Retain measured envelopes, tracing every removed face to its OBJ material group."""

import json
import cv2
import numpy as np
from scipy.spatial import cKDTree
from tools.city_compiler.geometry import Mesh, glb
from .alignment import TILES, position, height, L, frame
from .source import REV, S, arrays, groups, archive
from roadworld.scene import file_sha256


def project(xy):
    ref = np.arange(0, L, 0.5)
    dist, i = cKDTree(position(ref)).query(xy)
    a = ref[i]
    p, d, n = frame(a)
    return a + ((xy - p) * d).sum(1), ((xy - p) * n).sum(1), dist


def encode():
    report = {}
    for tile in TILES:
        v, uv = arrays(tile)
        key = archive(tile)
        report[tile] = dict(zip=key.name, sha256=file_sha256(key), groups=[])
        for i, f, path in groups(tile):
            centres = v[f[:, :, 0]].mean(1)
            u, lateral, r = project(centres[:, :2])
            h = centres[:, 2] - height(np.clip(u, 0, L))
            # Centroids outside local streetscape. Preserve perimeter and skyline.
            valid = (r < 73) & (u > -22) & (u < L + 45)
            corridor = (u >= -3) & (u <= L + 8)
            cut = corridor & (
                ((abs(lateral) < 10.7) & (h < 14.8))
                | ((abs(lateral) < 13) & (h < 5.4))
                | (abs(lateral) < 6.1)
            )
            # Inferred mouths of the three side roads, including distorted returns.
            for j, side, w in [(42, 1, 6), (89, -1, 11), (158, -1, 7), (310, -1, 11), (310, 1, 11)]:
                cut |= (abs(u - j) < w) & (lateral * side > 0) & (abs(lateral) < 27) & (h < 9.2)
            cut |= ((u > 298) & (u < 344) & (abs(lateral) < 16) & (h < 16)) | (
                (u > 303) & (u < 340) & (abs(lateral) < 7)
            )
            cut |= (u > 160) & (u < 238) & (abs(lateral) < 10.95) & (h < 30.0)
            mask = valid & ~cut
            flagged = cut & (h > 0.55) & (h < 4.5) & (abs(lateral) < 5.7)
            status = np.select([~valid, flagged, cut], [1, 3, 2], 0).astype("u1")
            np.savez_compressed(REV / f"mask-{tile}-{i}.npz", face_code=status)
            if not mask.any():
                report[tile]["groups"].append(dict(group=i, counts=[0, len(f), 0, 0]))
                continue
            # Native surface is unmodified outside the mask. UV duplicates at material seams.
            a, b = f[mask].reshape(-1, 2).T
            unique, indices = np.unique(a.astype("i8") * len(uv) + b, return_inverse=True)
            xyz = v[unique // len(uv)]
            tex = uv[unique % len(uv)]
            tri = indices.reshape(-1, 3)
            img = cv2.imread(str(path), cv2.IMREAD_REDUCED_COLOR_2)

            def store(name, points, faces, uv0, size):
                photo = cv2.imencode(
                    ".jpg", cv2.resize(img, (size, size), interpolation=cv2.INTER_AREA), [1, 93]
                )[1].tobytes()
                (S / f"{tile}-{i}-{name}.glb").write_bytes(
                    glb([Mesh(points, faces, name, uv=uv0, photo=photo)])
                )

            store("PlanD", xyz, tri, tex, 4096)
            # Subpixel edges collapse on a world-space grid only in the distant survey.
            fx = np.rint(xyz / 0.52) * 0.52
            a, b, c = fx[tri.T]
            keep = np.any(np.cross(b - a, c - a), 1)
            ids, idx = np.unique(tri[keep], return_inverse=True)
            store("Capture", fx[ids], idx.reshape(-1, 3), tex[ids], 1024)
            counts = np.bincount(status, minlength=4).tolist()
            print(tile, i, counts, flush=True)
            report[tile]["groups"].append(dict(group=i, counts=counts))
    (REV / "mask.json").write_text(
        json.dumps(
            dict(
                references=report,
                codes=[
                    "retained",
                    "outside AOI",
                    "near reconstruction",
                    "possible baked vehicle/person/debris in roadway",
                ],
                index="original OBJ triangle sequence per usemtl, zero based; candidates are not measured object identities",
            ),
            indent=2,
        )
    )


if __name__ == "__main__":
    encode()
