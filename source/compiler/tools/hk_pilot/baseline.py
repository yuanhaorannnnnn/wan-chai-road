"""Roadworld CPU triangle path on native PlanD texture atlases, no inferred surfaces."""

import json
import cv2
import numpy as np
from roadworld.district import raster
from .source import arrays, groups, REV
from .alignment import shot, TILES


def raw(shots, folder):
    buffers = []
    for name, c in shots.items():
        h, w = c["height"], c["width"]
        rgb = np.zeros((h, w, 3), "f4")
        rgb[:] = np.linspace([156, 192, 219], [237, 239, 241], h)[:, None]
        buffers.append(
            (
                np.array(c["world_from_camera"]),
                np.array(c["K"], float),
                np.zeros((h, w), "f4"),
                rgb,
                np.zeros((h, w), "u1"),
            )
        )
    for tile in TILES:
        xyz, uv = arrays(tile)
        for i, f, path in groups(tile):
            image = cv2.cvtColor(cv2.imread(str(path)), cv2.COLOR_BGR2RGBA)
            a, b = f.reshape(-1, 2).T
            verts = np.column_stack((xyz[a], uv[b]))
            cols = np.ones((len(a), 3), "f4")
            faces = np.arange(len(a), dtype="i4").reshape(-1, 3)
            for args in buffers:
                raster.paint(verts, faces, cols, raster.PHOTO, image, *args, image)
            print(tile, i, flush=True)
    for (name, c), (_, _, iz, rgb, _) in zip(shots.items(), buffers):
        cv2.imwrite(str(folder / f"{name}.jpg"), np.clip(rgb[:, :, ::-1], 0, 255).astype("u1"), [1, 96])
        (folder / f"{name}.json").write_text(json.dumps(c, indent=2))
        np.savez_compressed(
            folder / f"{name}.npz", depth_m=np.divide(1, iz, out=np.zeros_like(iz), where=iz > 0)
        )


if __name__ == "__main__":
    from .camera import views

    folder = REV / "original"
    folder.mkdir(exist_ok=True)
    raw(views(1600), folder)
    raw({"first-drive": shot(132, width=960)}, REV)
